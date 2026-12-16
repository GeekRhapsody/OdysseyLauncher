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
/// Then the same for a PC game (R3): a Windows game's batch file that starts the fake emulator, its saves swapped for
/// the profile and synced as one zip. Then savestates (R4, R5): the same launches of a RetroArch game and a standalone
/// PPSSPP game with states off (as before them) and on, up to date or with a newer state to bring.
/// </summary>
internal static class LaunchPullBench
{
    private const string Token = "rmm_0000000000000000000000000000000000000000000000000000000000000000";
    private const int Runs = 11;
    private static readonly byte[] Save = [.. Enumerable.Repeat((byte)7, 8192)];
    // Two versions of the server's newer save and PC zip, which it moves between before each launch (FakeRomm.Version).
    private static readonly byte[][] Saves = [Save, [.. Enumerable.Repeat((byte)8, 8192)]];
    private static readonly string[] SaveMd5s = [.. Saves.Select(s => Convert.ToHexStringLower(System.Security.Cryptography.MD5.HashData(s)))];
    private static readonly byte[][] PcZips = [.. Saves.Select(s => ZipOf("Saves/slot1.sav", s))];
    private static readonly string[] PcZipHashes = [.. PcZips.Select(z => Launcher.Core.Launching.Saves.SaveFiles.HashOf(z, zipped: true))];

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

        server.Delay = TimeSpan.Zero;
        Console.WriteLine("A PC game (R3), its saves swapped for the profile and synced as one zip:");
        await MeasurePcAsync("PC, no save sync", work, fakeEmulator, server, server.Address, sync: false);
        await MeasurePcAsync("PC, online, saves up to date", work, fakeEmulator, server, server.Address, sync: true);
        server.Mode = FakeRomm.Answer.NewerPcZip;
        await MeasurePcAsync("PC, online, a newer zip to bring", work, fakeEmulator, server, server.Address, sync: true);
        server.Mode = FakeRomm.Answer.UpToDate;
        await MeasurePcAsync("PC, offline (the port refuses)", work, fakeEmulator, server, closed, sync: true);
        await MeasurePcAsync("PC, offline, known from the last check", work, fakeEmulator, server, closed, sync: true, RommState.Offline);
        server.Delay = TimeSpan.FromSeconds(5);
        await MeasurePcAsync("PC, slow server (answers after 5 s)", work, fakeEmulator, server, server.Address, sync: true);

        server.Delay = TimeSpan.Zero;
        Console.WriteLine("Savestates (R4, R5), online, saves up to date: states off (before them), then on:");
        foreach (var game in (StatesGame[])[RetroArchGame, PpssppGame])
        {
            var megabytes = game.State.Length / 1024 / 1024;
            await MeasureStatesAsync($"{game.Name}, states off (before)", work, fakeEmulator, server, game, states: false, newer: false);
            await MeasureStatesAsync($"{game.Name}, states on, the same {megabytes} MB state on both sides", work, fakeEmulator, server, game, states: true, newer: false);
            await MeasureStatesAsync($"{game.Name}, states on, a newer {megabytes} MB state to bring", work, fakeEmulator, server, game, states: true, newer: true);
        }

        return 0;
    }

    /// <summary>A game whose states a launch pulls: its system, file, emulator, where its state is, and RomM's bank and name for it.</summary>
    private sealed record StatesGame(string Name, string System, string Rom, string Saves, string? Core, string StatePath, string Bank, string ServerName, byte[] State)
    {
        /// <summary>The state's MD5, worked out once: the fake server answers with it at every launch, which isn't the launcher's time.</summary>
        public string Md5 { get; } = Convert.ToHexStringLower(global::System.Security.Cryptography.MD5.HashData(State));
    }

    private static readonly StatesGame RetroArchGame = new(
        "RetroArch", "snes", "Game (World).sfc", "retroarch", "snes9x_libretro.dll", "snes/Game (World).state", "snes9x",
        "Game (World) [2026-12-16_16-37-36-616].state", [.. Enumerable.Repeat((byte)3, 1024 * 1024)]);

    // A PSP state is tens of MB before PPSSPP compresses it; 16 MB stands for a large one.
    private static readonly StatesGame PpssppGame = new(
        "standalone PPSSPP", "psp", "Game [ULUS10041].iso", "ppsspp", null, "psp/PPSSPP_STATE/ULUS10041_1.00_0.ppst", "ppsspp-standalone",
        "ULUS10041_1.00_0 [2026-12-16_16-37-36-616].ppst", [.. Enumerable.Repeat((byte)5, 16 * 1024 * 1024)]);

    /// <summary>
    /// A game's launches with its states: the same state on both sides (the channel read, the state hashed); a newer one
    /// on the server at each launch, brought each time; or states off, as before R4 and R5.
    /// </summary>
    private static async Task MeasureStatesAsync(string label, string work, string fakeEmulator, FakeRomm server, StatesGame game, bool states, bool newer)
    {
        var folder = Path.Combine(work, "launch-pull", label.Replace(' ', '-').Replace(',', '-'));
        Directory.CreateDirectory(Path.Combine(folder, "ROMs", game.System));
        await File.WriteAllTextAsync(Path.Combine(folder, "ROMs", game.System, game.Rom), "rom");

        // PPSSPP's launch writes installed.txt beside its program, so each case runs its own copy of the fake emulator.
        var emulator = Path.Combine(folder, "emu", Path.GetFileName(fakeEmulator));
        Directory.CreateDirectory(Path.GetDirectoryName(emulator)!);
        foreach (var file in Directory.EnumerateFiles(Path.GetDirectoryName(fakeEmulator)!))
        {
            File.Copy(file, Path.Combine(folder, "emu", Path.GetFileName(file)), overwrite: true);
        }

        var core = game.Core is { } name ? Path.Combine(folder, "cores", name) : null;
        if (core is not null)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(core)!);
            await File.WriteAllTextAsync(core, "core");
        }

        var config = Config(folder, server.Address, $"[systems.{game.System}]\nemulator = \"fake\"\n", $"""
            [emulators.fake]
            name = "Fake Emu"
            executable = '{emulator}'
            {(core is null ? string.Empty : $"core = '{core}'")}
            args = ["--fake-sleep=0", "{"{rom}"}"]
            saves = "{game.Saves}"
            """);
        using var library = await LibraryService.OpenAsync(config, Path.Combine(folder, "data"), null, default);
        await library.RescanAsync(game.System, null, default);
        var key = new GameKey(game.System, game.Rom.ToLowerInvariant());
        await library.SetRommLinkAsync(key, server.Address, 1, default);
        await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", server.Address.AbsoluteUri, 1, "ana", 1, "device-1"), Token), default);

        server.Mode = FakeRomm.Answer.UpToDate;
        server.States = states ? game : null;
        var state = Path.Combine(folder, "data", "saves", "ana", game.StatePath);
        Directory.CreateDirectory(Path.GetDirectoryName(state)!);
        using var saves = new RommSaveSync(library, id => id == "ana" ? Token : null)
        {
            ServerState = () => RommState.Unknown,
            SyncFile = states ? (_, _) => Task.FromResult<int?>(1) : null,
        };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), library)
        {
            DataDir = Path.Combine(folder, "data"), ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder, SaveSync = saves,
        };

        // Newer: the server's state changes before each launch (two versions in turn), so each launch brings it; a state
        // deleted here instead would be brought only once, as a sync never brings back what one side deleted.
        StatesGame[] versions = [game, new(game.Name, game.System, game.Rom, game.Saves, game.Core, game.StatePath, game.Bank, game.ServerName, [.. game.State.Select(b => (byte)(b + 1))])];
        var launch = 0;
        await TimeLaunchesAsync(label, launcher, (await library.GetGameAsync(key, default))!, () =>
        {
            if (newer)
            {
                server.States = versions[launch++ % 2];
            }
            else if (!File.Exists(state))
            {
                File.WriteAllBytes(state, game.State);
            }
        });
        server.States = null;
    }

    /// <summary>The game's launch <see cref="Runs"/> times, <paramref name="reset"/> before each, then the median of its time to the emulator.</summary>
    private static async Task TimeLaunchesAsync(string label, LaunchService launcher, GameDetails game, Action reset)
    {
        var prepared = new List<double>();
        launcher.Running += (_, e) => prepared.Add(e.Prepared.TotalMilliseconds);
        for (var run = 0; run < Runs; run++)
        {
            reset();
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

    private static async Task MeasurePcAsync(string label, string work, string fakeEmulator, FakeRomm server, Uri romm, bool sync, RommState state = RommState.Unknown)
    {
        var folder = Path.Combine(work, "launch-pull", label.Replace(' ', '-').Replace(',', '-').Replace('(', '-').Replace(')', '-'));
        Directory.CreateDirectory(Path.Combine(folder, "ROMs", "windows"));
        await File.WriteAllTextAsync(Path.Combine(folder, "ROMs", "windows", "Game.bat"), $"@\"{fakeEmulator}\" --fake-sleep=0\r\n");
        var config = Config(folder, fakeEmulator, romm);
        using var library = await LibraryService.OpenAsync(config, Path.Combine(folder, "data"), null, default);
        await library.RescanAsync("windows", null, default);
        var key = new GameKey("windows", "game.bat");
        await library.SetRommLinkAsync(key, romm, 1, default);
        await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", romm.AbsoluteUri, 1, "ana", 1, "device-1"), Token), default);

        var home = Path.Combine(folder, "home");
        var roots = new Launcher.Core.Launching.Saves.SaveRoots(home, Path.Combine(home, "AppData", "Roaming"), Path.Combine(home, "AppData", "Local"),
            Path.Combine(home, "Documents"), string.Empty, string.Empty, string.Empty, Path.Combine(home, ".local", "share"), Path.Combine(home, ".config"), "ana");
        var live = Path.Combine(roots.AppData, "Game", "Saves");
        Directory.CreateDirectory(live);
        await File.WriteAllBytesAsync(Path.Combine(live, "slot1.sav"), Save);
        var pcSaves = new Launcher.Core.Launching.Saves.PcSaves(library, new Launcher.Core.Launching.Saves.SaveLocations(null, null, roots));
        await pcSaves.SetSettingsAsync(key, new Launcher.Core.Launching.Saves.GameSaveSettings(
            [Launcher.Core.Launching.Saves.SavePaths.Placeholderise(live, folder: true, roots)], null, false), default);

        using var saves = new RommSaveSync(library, id => id == "ana" ? Token : null) { ServerState = () => state, PcSaves = pcSaves };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), library)
        {
            DataDir = Path.Combine(folder, "data"), ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder, SaveSync = sync ? saves : null,
            PcSaves = pcSaves,
        };
        // A newer zip: the server's moves on before each launch, so each launch brings one (the copy taken back to none
        // instead would bring it once, as a sync never brings back what one side deleted). Else the copy goes back to none.
        var copy = Path.Combine(folder, "data", "saves", "ana", "windows", "Game");
        await TimeLaunchesAsync(label, launcher, (await library.GetGameAsync(key, default))!, () =>
        {
            if (server.Mode == FakeRomm.Answer.NewerPcZip)
            {
                server.Version++;
            }
            else if (Directory.Exists(copy))
            {
                Directory.Delete(copy, recursive: true);
            }
        });
    }

    private static byte[] ZipOf(string name, byte[] content)
    {
        using var bytes = new MemoryStream();
        using (var zip = new System.IO.Compression.ZipArchive(bytes, System.IO.Compression.ZipArchiveMode.Create, leaveOpen: true))
        {
            using var entry = zip.CreateEntry(name).Open();
            entry.Write(content);
        }

        return bytes.ToArray();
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
        // A newer save: the server's moves on before each launch, so each launch brings one (the save deleted instead
        // would bring it once, as a sync never brings back what one side deleted). Else the save goes back to none.
        var save = Path.Combine(folder, "data", "saves", "ana", "snes", "Game (World).srm");
        await TimeLaunchesAsync(label, launcher, (await library.GetGameAsync(key, default))!, () =>
        {
            if (server.Mode == FakeRomm.Answer.NewerSave)
            {
                server.Version++;
            }
            else if (File.Exists(save))
            {
                File.Delete(save);
            }
        });
    }

    private static AppConfig Config(string folder, string fakeEmulator, Uri romm) => Config(folder, romm, "[systems.snes]\nemulator = \"fake\"\n", $"""
        [emulators.fake]
        name = "Fake Emu"
        executable = '{fakeEmulator}'
        args = ["--fake-sleep=0", "{"{rom}"}"]
        saves = "retroarch"
        """);

    private static AppConfig Config(string folder, Uri romm, string systems, string emulators)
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
            Systems = new ConfigFile("systems.toml", systems),
            Emulators = new ConfigFile("emulators.toml", emulators),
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

            /// <summary>The server has a PC game's zip the device lacks: the negotiation, then its download.</summary>
            NewerPcZip,
        }

        public Uri Address { get; }

        public Answer Mode { get; set; }

        public TimeSpan Delay { get; set; }

        /// <summary>Which of the two versions of the newer save or PC zip the server has: moved on before each launch.</summary>
        public int Version { get; set; }

        /// <summary>The game whose state the channel's bank holds (R4, R5); null for no channel.</summary>
        public StatesGame? States { get; set; }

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
                    "/api/saves/9/content" => (200, "application/octet-stream", Mode == Answer.NewerPcZip ? PcZips[Version % 2] : Saves[Version % 2]),
                    "/api/devices" => (200, "application/json", Encoding.UTF8.GetBytes("""{"device_id": "device-1", "name": "x"}""")),
                    _ when path.StartsWith("/api/sync/sessions/", StringComparison.Ordinal) => (200, "application/json", Encoding.UTF8.GetBytes("""{"session": {"id": 1}}""")),
                    "/api/play-sessions" => (200, "application/json", Encoding.UTF8.GetBytes("""{"created_count": 0, "skipped_count": 0}""")),
                    "/api/channels" => (200, "application/json", Encoding.UTF8.GetBytes(Channels())),
                    "/api/states/5/content" => (200, "application/octet-stream", States?.State ?? []),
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

        /// <summary>The game's default channel, its bank holding the state in slot 0 (docs/romm-api.md, "Savestates"); none without one.</summary>
        private string Channels()
        {
            if (States is not { } game)
            {
                return "[]";
            }

            var state = new System.Text.Json.Nodes.JsonObject
            {
                ["id"] = 5, ["file_name"] = game.ServerName, ["file_size_bytes"] = game.State.Length,
                ["content_hash"] = game.Md5,
            };
            var bank = new System.Text.Json.Nodes.JsonObject { [game.Bank] = new System.Text.Json.Nodes.JsonObject { ["0"] = state } };
            var channel = new System.Text.Json.Nodes.JsonObject
            {
                ["id"] = "channel-1", ["label"] = "default", ["is_own"] = true, ["current_snapshot_id"] = 7,
                ["current"] = new System.Text.Json.Nodes.JsonObject { ["id"] = 7, ["states"] = bank },
            };
            return new System.Text.Json.Nodes.JsonArray(channel).ToJsonString();
        }

        private string Negotiation() => Mode switch
        {
            Answer.UpToDate => """{"session_id": 1, "operations": []}""",
            Answer.NewerPcZip => $$"""{"session_id": 1, "operations": [{"action": "download", "rom_id": 1, "save_id": 9, "file_name": "Game [2026-12-13_22-08-14-872].zip", "slot": "autosave", "emulator": "pc", "reason": "x", "server_content_hash": "{{PcZipHashes[Version % 2]}}"}]}""",
            _ => $$"""{"session_id": 1, "operations": [{"action": "download", "rom_id": 1, "save_id": 9, "file_name": "Game (World) [2026-12-13_22-08-14-872].srm", "slot": "autosave", "emulator": "retroarch", "reason": "x", "server_content_hash": "{{SaveMd5s[Version % 2]}}"}]}""",
        };
    }
}
