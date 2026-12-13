using System.Globalization;
using System.Net;
using System.Text;
using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Romm;

/// <summary>
/// <c>core-bench &lt;work&gt; --launch-pull &lt;FakeEmulator.exe&gt;</c> (R2): a launch's own time to the emulator (from
/// <see cref="LaunchService.LaunchAsync(GameDetails, string?, CancellationToken)"/> to the process started, the log's "ms to prepare")
/// with the player's saves pulled from RomM first, against a RomM on this machine (an HttpListener answering as RomM
/// 5.5.2 did, at once or 5 s late) or a closed port. Medians of 11 launches of the fake emulator, on the export's runtime.
/// </summary>
internal static class LaunchPullBench
{
    private const string Token = "rmm_0000000000000000000000000000000000000000000000000000000000000000";
    private const int Runs = 11;
    private static readonly byte[] Save = [.. Enumerable.Repeat((byte)7, 8192)];
    private static readonly string SaveMd5 = Convert.ToHexStringLower(System.Security.Cryptography.MD5.HashData(Save));

    public static async Task<int> RunAsync(string work, string fakeEmulator)
    {
        using var server = new FakeRomm();
        var closed = new Uri($"http://127.0.0.1:{FakeRomm.FreePort()}/");
        Console.WriteLine($"Launch with a pull from RomM: medians of {Runs} launches of the fake emulator, ms from LaunchAsync to the process started.");
        await MeasureAsync("no save sync (before R2)", work, fakeEmulator, server.Address, linked: false, sync: false, server);
        await MeasureAsync("save sync, profile not linked", work, fakeEmulator, server.Address, linked: false, sync: true, server);
        await MeasureAsync("online, saves up to date", work, fakeEmulator, server.Address, linked: true, sync: true, server);
        server.Mode = FakeRomm.Answer.NewerSave;
        await MeasureAsync("online, a newer 8 KB save to bring", work, fakeEmulator, server.Address, linked: true, sync: true, server);
        server.Mode = FakeRomm.Answer.UpToDate;
        await MeasureAsync("offline (the port refuses)", work, fakeEmulator, closed, linked: true, sync: true, server);
        await MeasureAsync("offline, known from the last check", work, fakeEmulator, closed, linked: true, sync: true, server, RommState.Offline);
        server.Delay = TimeSpan.FromSeconds(5);
        await MeasureAsync("slow server (answers after 5 s)", work, fakeEmulator, server.Address, linked: true, sync: true, server);
        return 0;
    }

    private static async Task MeasureAsync(
        string label, string work, string fakeEmulator, Uri romm, bool linked, bool sync, FakeRomm server, RommState state = RommState.Unknown)
    {
        var folder = Path.Combine(work, "launch-pull", label.Replace(' ', '-').Replace(',', '-').Replace('(', '-').Replace(')', '-'));
        Directory.CreateDirectory(Path.Combine(folder, "ROMs", "snes"));
        await File.WriteAllTextAsync(Path.Combine(folder, "ROMs", "snes", "Game (World).sfc"), "rom");
        var config = Config(folder, fakeEmulator, romm);
        using var library = await LibraryService.OpenAsync(config, Path.Combine(folder, "data"), null, default);
        await library.RescanAsync("snes", null, default);
        var key = new GameKey("snes", "game (world).sfc");
        await library.SetRommLinkAsync(key, romm, 1, default);
        if (linked)
        {
            await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", romm.AbsoluteUri, 1, "ana", 1, "device-1"), Token), default);
        }

        using var saves = new RommSaveSync(library, id => linked && id == "ana" ? Token : null) { ServerState = () => state };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), library)
        {
            DataDir = Path.Combine(folder, "data"), ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder, SaveSync = sync ? saves : null,
        };
        var prepared = new List<double>();
        launcher.Running += (_, e) => prepared.Add(e.Prepared.TotalMilliseconds);
        var game = (await library.GetGameAsync(key, default))!;
        for (var run = 0; run < Runs; run++)
        {
            // Each launch finds the server's newer save again: this one is taken back to what the server had before.
            var save = Path.Combine(folder, "data", "saves", "ana", "snes", "Game (World).srm");
            if (File.Exists(save))
            {
                File.Delete(save);
            }

            var outcome = await launcher.LaunchAsync(game, null, default);
            if (outcome.Status != LaunchStatus.Exited)
            {
                Console.WriteLine($"  {label}: the launch failed: {outcome.Reason}");
                return;
            }

            if (launcher.LastPush is { } push)
            {
                await push;
            }
        }

        prepared.Sort();
        Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"  {label}: {prepared[prepared.Count / 2]:F0} (min {prepared[0]:F0}, max {prepared[^1]:F0})"));
    }

    private static AppConfig Config(string folder, string fakeEmulator, Uri romm)
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = folder,
            ConfigDir = Path.Combine(folder, "config"),
            Settings = new ConfigFile("settings.toml", $"""
                [paths]
                rom_root = '{Path.Combine(folder, "ROMs")}'

                [romm]
                url = '{romm}'

                [profiles]
                current = "ana"

                [profiles.ana]
                name = "Ana"
                role = "admin"
                """),
            Systems = new ConfigFile("systems.toml", "[systems.snes]\nemulator = \"fake\"\n"),
            Emulators = new ConfigFile("emulators.toml", $"""
                [emulators.fake]
                name = "Fake Emu"
                executable = '{fakeEmulator}'
                args = ["--fake-sleep=0", "{"{rom}"}"]
                saves = "retroarch"
                """),
            FileExists = null,
        });
        return result.Config;
    }

    /// <summary>RomM's save-sync routes on this machine, answering as RomM 5.5.2 did (docs/romm-api.md, "Save sync").</summary>
    private sealed class FakeRomm : IDisposable
    {
        private readonly HttpListener _listener = new();
        private readonly CancellationTokenSource _stop = new();

        public FakeRomm()
        {
            Address = new Uri($"http://localhost:{FreePort()}/");
            _listener.Prefixes.Add(Address.AbsoluteUri);
            _listener.Start();
            _ = Task.Run(ServeAsync);
        }

        public enum Answer
        {
            /// <summary>The server has no save of the game: the negotiation alone.</summary>
            UpToDate,

            /// <summary>The server has a save the device lacks: the negotiation, then its download.</summary>
            NewerSave,
        }

        public Uri Address { get; }

        public Answer Mode { get; set; }

        public TimeSpan Delay { get; set; }

        public static int FreePort()
        {
            var probe = new System.Net.Sockets.TcpListener(IPAddress.Loopback, 0);
            probe.Start();
            var port = ((IPEndPoint)probe.LocalEndpoint).Port;
            probe.Stop();
            return port;
        }

        public void Dispose()
        {
            _stop.Cancel();
            _listener.Close();
        }

        private async Task ServeAsync()
        {
            while (!_stop.IsCancellationRequested)
            {
                HttpListenerContext context;
                try
                {
                    context = await _listener.GetContextAsync();
                }
                catch (Exception e) when (e is HttpListenerException or ObjectDisposedException)
                {
                    return;
                }

                _ = Task.Run(() => RespondAsync(context));
            }
        }

        private async Task RespondAsync(HttpListenerContext context)
        {
            try
            {
                if (Delay > TimeSpan.Zero)
                {
                    await Task.Delay(Delay, _stop.Token);
                }

                var path = context.Request.Url!.AbsolutePath;
                var (status, type, body) = path switch
                {
                    "/api/sync/negotiate" => (200, "application/json", Encoding.UTF8.GetBytes(Negotiation())),
                    "/api/saves/9/content" => (200, "application/octet-stream", Save),
                    "/api/devices" => (200, "application/json", Encoding.UTF8.GetBytes("""{"device_id": "device-1", "name": "x"}""")),
                    _ when path.StartsWith("/api/sync/sessions/", StringComparison.Ordinal) => (200, "application/json", Encoding.UTF8.GetBytes("""{"session": {"id": 1}}""")),
                    "/api/play-sessions" => (200, "application/json", Encoding.UTF8.GetBytes("""{"created_count": 0, "skipped_count": 0}""")),
                    _ => (404, "application/json", Encoding.UTF8.GetBytes("""{"detail": "not found"}""")),
                };
                context.Response.StatusCode = status;
                context.Response.ContentType = type;
                await context.Response.OutputStream.WriteAsync(body);
                context.Response.Close();
            }
            catch (Exception e) when (e is HttpListenerException or OperationCanceledException or ObjectDisposedException)
            {
                // The client gave up (a slow answer past its limit), or the bench is over.
            }
        }

        private string Negotiation() => Mode == Answer.UpToDate
            ? """{"session_id": 1, "operations": []}"""
            : $$"""{"session_id": 1, "operations": [{"action": "download", "rom_id": 1, "save_id": 9, "file_name": "Game (World) [2026-12-13_22-08-14-872].srm", "slot": "autosave", "emulator": "retroarch", "reason": "x", "server_content_hash": "{{SaveMd5}}"}]}""";
    }
}
