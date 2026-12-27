using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.Launching;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// PS3 and Xbox 360 saves end to end (R12): two computers whose RPCS3 users and Xenia profiles differ, one on Xenia Edge
/// and one on Canary, and Batocera, against RomM's save sync in memory.
/// </summary>
public sealed class ConsoleSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_ffff0000ffff0000ffff0000ffff0000ffff0000ffff0000ffff0000ffff0000";
    private const int Ana = 9;
    private const int Flower = 80;
    private const int Unknown = 81;
    private const int Halo = 82;
    private const string Title = "4D5307DC";
    private const string XuidA = "E030000043414231";
    private const string XuidB = "E0300000AAAABBBB";

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private Computer _a = null!;
    private Computer _b = null!;

    public ConsoleSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await Computer.OpenAsync(_dir.Combine("a"), _handler, "00000001", XuidA, "xenia_edge.exe");
        _b = await Computer.OpenAsync(_dir.Combine("b"), _handler, "00000003", XuidB, "xenia_canary.exe");
        _a.Sync.RommTitleId = _b.Sync.RommTitleId = (rom, _) => Task.FromResult<string?>(rom == Halo ? Title : null);
    }

    public ValueTask DisposeAsync()
    {
        _a.Dispose();
        _b.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private static string Ps3Save(string user, string folder = "NPUA80083-SAVE") => $"dev_hdd0/home/{user}/savedata/{folder}/DATA.BIN";

    private static string XboxSave(string xuid) => $"content/{xuid}/{Title}/00000001/SAVE01/data.bin";

    private static string XboxHeader(string xuid) => $"content/{xuid}/{Title}/Headers/00000001/SAVE01.header";

    [Fact]
    public async Task A_PS3_save_carries_on_under_the_other_computer_s_user_and_back()
    {
        var told = _a.Sent();
        _a.Write("ps3", Ps3Save("00000001"), [1]);

        await _a.AfterGameAsync(Flower);
        var zip = _server.Current(Ana, Flower, SyncedSaves.Autosave)!;
        await _b.BeforeLaunchAsync(Flower);
        Assert.Equal(("NPUA80083.zip", "rpcs3", null), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator, zip.Core));
        Assert.Equal([1], _b.Read("ps3", Ps3Save("00000003")));
        Assert.Equal([(Flower, new RommIdentity("NPUA80083", "NPUA80083", "folder-prefix"))], told);

        _b.Write("ps3", Ps3Save("00000003"), [2]);
        await _b.AfterGameAsync(Flower);
        await _a.BeforeLaunchAsync(Flower);

        Assert.Equal([2], _a.Read("ps3", Ps3Save("00000001")));
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync(Flower)).State);
        var pass = await _b.Sync.PassAsync(null, Ct);
        Assert.Equal((0, 0, 0), (pass.Uploaded, pass.Downloaded, pass.Problems.Count));
    }

    [Fact]
    public async Task An_Xbox_360_save_carries_on_from_Edge_to_Canary_and_back()
    {
        _a.Write("xbox360", XboxSave(XuidA), [1]);
        _a.Write("xbox360", XboxHeader(XuidA), ConsoleSavesTests.EdgeHeader("SAVE01"));

        await _a.AfterGameAsync(Halo);
        await _b.BeforeLaunchAsync(Halo);
        Assert.Equal((Title + ".zip", "xenia"), (SyncedSaves.WithoutTimeTag(_server.Current(Ana, Halo, SyncedSaves.Autosave)!.FileName), _server.Current(Ana, Halo, SyncedSaves.Autosave)!.Emulator));
        Assert.Equal([1], _b.Read("xbox360", XboxSave(XuidB)));
        Assert.Equal(0xA000, _b.Read("xbox360", XboxHeader(XuidB)).Length);
        Assert.Equal(0, (await _b.AfterGameAsync(Halo)).Uploaded); // The header's other form isn't a change.

        _b.Write("xbox360", XboxSave(XuidB), [2]);
        await _b.AfterGameAsync(Halo);
        await _a.BeforeLaunchAsync(Halo);

        Assert.Equal([2], _a.Read("xbox360", XboxSave(XuidA)));
    }

    [Theory]
    [InlineData("xenia-canary")]
    [InlineData("xenia-edge")]
    [InlineData("xenia")]
    public async Task Batocera_s_Xbox_360_save_comes_down_whichever_Xenia_wrote_it(string emulator)
    {
        _server.Put(Ana, Halo, "autosave", Title + ".zip", MadeUpSaves.Zip(($"{Title}/00000001/SAVE01/data.bin", [5])), emulator, zipped: true, core: emulator);

        var pull = await _a.BeforeLaunchAsync(Halo);

        Assert.Equal((1, 0), (pull.Downloaded, pull.Problems.Count));
        Assert.Equal([5], _a.Read("xbox360", XboxSave(XuidA)));
    }

    [Fact]
    public async Task Without_a_Xenia_profile_nothing_syncs_and_it_s_said_until_there_s_one()
    {
        using var c = await Computer.OpenAsync(_dir.Combine("c"), _handler, "00000001", null, "xenia_canary.exe");
        c.Sync.RommTitleId = _a.Sync.RommTitleId;
        _a.Write("xbox360", XboxSave(XuidA), [1]);
        await _a.AfterGameAsync(Halo);

        var before = await c.BeforeLaunchAsync(Halo);
        var status = await c.StatusAsync(Halo);
        c.MakeProfile(XuidB);
        var after = await c.BeforeLaunchAsync(Halo);

        Assert.Equal((0, 1), (before.Downloaded, after.Downloaded));
        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.Contains("profile", status.Why, StringComparison.Ordinal);
        Assert.Equal([1], c.Read("xbox360", XboxSave(XuidB)));
    }

    [Fact]
    public async Task A_save_made_with_a_new_Xenia_profile_doesn_t_replace_the_server_s()
    {
        using var c = await Computer.OpenAsync(_dir.Combine("c"), _handler, "00000001", null, "xenia_canary.exe");
        c.Sync.RommTitleId = _a.Sync.RommTitleId;
        _a.Write("xbox360", XboxSave(XuidA), [1]);
        await _a.AfterGameAsync(Halo);
        var before = _server.Current(Ana, Halo, SyncedSaves.Autosave)!.Id;

        await c.BeforeLaunchAsync(Halo);
        c.MakeProfile(XuidB);
        c.Write("xbox360", XboxSave(XuidB), [9]);
        var after = await c.AfterGameAsync(Halo);

        Assert.Equal((0, before), (after.Uploaded, _server.Current(Ana, Halo, SyncedSaves.Autosave)!.Id));
        Assert.Single((await c.BeforeLaunchAsync(Halo)).Conflicts);
        Assert.Equal([9], c.Read("xbox360", XboxSave(XuidB)));
    }

    [Fact]
    public async Task A_game_whose_id_nothing_says_takes_it_from_its_session_and_elsewhere_from_the_server()
    {
        Assert.Null(await _a.TitleIdAsync(Unknown));
        _a.Write("ps3", Ps3Save("00000001", "BLES00001AUTO"), [1]);

        await _a.AfterGameAsync(Unknown);
        await _b.BeforeLaunchAsync(Unknown);

        Assert.Equal(new GameTitleId("BLES00001", GameTitleId.FromSession), await _a.TitleIdAsync(Unknown));
        Assert.Equal(new GameTitleId("BLES00001", GameTitleId.FromServerSave), await _b.TitleIdAsync(Unknown));
        Assert.Equal([1], _b.Read("ps3", Ps3Save("00000003", "BLES00001AUTO")));
    }

    [Fact]
    public async Task A_save_the_game_deleted_doesn_t_come_back_and_a_conflict_is_asked()
    {
        _a.Write("ps3", Ps3Save("00000001"), [1]);
        _a.Write("ps3", Ps3Save("00000001", "NPUA80083-OLD"), [1]);
        await _a.AfterGameAsync(Flower);
        await _b.BeforeLaunchAsync(Flower);
        _a.Delete("ps3", "dev_hdd0/home/00000001/savedata/NPUA80083-OLD");
        await _a.AfterGameAsync(Flower);
        await _b.BeforeLaunchAsync(Flower);
        Assert.False(_b.Has("ps3", Ps3Save("00000003", "NPUA80083-OLD")));

        _a.Write("ps3", Ps3Save("00000001"), [2]);
        await _a.AfterGameAsync(Flower);
        _b.Write("ps3", Ps3Save("00000003"), [3]);
        Assert.Single((await _b.BeforeLaunchAsync(Flower)).Conflicts);
        Assert.Equal([3], _b.Read("ps3", Ps3Save("00000003")));
    }

    private sealed class Computer : IDisposable
    {
        private static readonly (string System, string Name, int Rom)[] Games =
            [("ps3", "Flower [NPUA80083].iso", Flower), ("ps3", "Unknown.iso", Unknown), ("xbox360", "Halo.iso", Halo)];

        private readonly string _root;

        private Computer(string root, FakeHttpHandler handler, LibraryService library)
        {
            _root = root;
            Library = library;
            Sync = new RommSaveSync(Library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false))
            {
                ApplicationData = Path.Combine(root, "appdata"), LocalApplicationData = Path.Combine(root, "localappdata"), HomeDir = root,
            };
        }

        public LibraryService Library { get; }

        public RommSaveSync Sync { get; }

        private Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler, string ps3User, string? xuid, string xenia)
        {
            var roms = Games.ToDictionary(g => $"{g.System}/{g.Name}", _ => "rom"u8.ToArray());
            foreach (var (rom, bytes) in roms)
            {
                var path = Path.Combine(root, "ROMs", rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, bytes);
            }

            var library = await LibraryService.OpenAsync(Load(root, xenia), Path.Combine(root, "data"), null, Ct);
            foreach (var system in (string[])["ps3", "xbox360"])
            {
                await library.RescanAsync(system, null, Ct);
            }

            foreach (var (system, name, rom) in Games)
            {
                await library.SetRommLinkAsync(new GameKey(system, name.ToLowerInvariant()), Server, rom, Ct);
            }

            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, ConsoleSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            var computer = new Computer(root, handler, library);
            var settings = Path.Combine(root, OperatingSystem.IsWindows() ? "rpcs3" : "appdata/rpcs3", "GuiConfigs", "persistent_settings.dat");
            Directory.CreateDirectory(Path.GetDirectoryName(settings)!);
            File.WriteAllText(settings, $"[Users]\nactive_user={ps3User}\n");
            if (xuid is not null)
            {
                computer.MakeProfile(xuid);
            }

            return computer;
        }

        /// <summary>What RomM is told of its ROMs' ids, as it's told.</summary>
        public List<(int Rom, RommIdentity Identity)> Sent()
        {
            var sent = new List<(int, RommIdentity)>();
            Sync.SendTitleId = (rom, identity, _) =>
            {
                sent.Add((rom, identity));
                return Task.CompletedTask;
            };
            return sent;
        }

        private string SavePath(string system, string relative) => Path.Combine(_root, "data", "saves", "ana", system, relative);

        public void Write(string system, string relative, byte[] bytes)
        {
            var path = SavePath(system, relative);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllBytes(path, bytes);
        }

        public void Delete(string system, string relative) => Directory.Delete(SavePath(system, relative), recursive: true);

        public byte[] Read(string system, string relative) => File.ReadAllBytes(SavePath(system, relative));

        public bool Has(string system, string relative) => File.Exists(SavePath(system, relative));

        /// <summary>A Xenia profile in the storage of Ana's, as Xenia makes one.</summary>
        public void MakeProfile(string xuid) => Write("xbox360", $"content/{xuid}/FFFE07D1/00010000/{xuid}/Account", [0]);

        public async Task<GameDetails> GameAsync(int rom)
        {
            var (system, name, _) = Games.Single(g => g.Rom == rom);
            return (await Library.GetGameAsync(new GameKey(system, name.ToLowerInvariant()), Ct))!;
        }

        public async Task<GameTitleId?> TitleIdAsync(int rom) => await Library.GetTitleIdAsync((await GameAsync(rom)).Key, Ct);

        public async Task<SaveSyncReport> BeforeLaunchAsync(int rom) => await Sync.BeforeLaunchAsync(await GameAsync(rom), Ana, Ct);

        public async Task<SaveSyncReport> AfterGameAsync(int rom) => await Sync.AfterGameAsync(await GameAsync(rom), Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.Zero, Ct);

        public async Task<GameSaveStatus> StatusAsync(int rom) => await Sync.StatusAsync(await GameAsync(rom), Ana, Ct);

        public void Dispose()
        {
            Sync.Dispose();
            Library.Dispose();
        }

        private static AppConfig Load(string root, string xenia)
        {
            var result = new ConfigLoader().Load(new ConfigSources
            {
                HomeDir = root,
                ConfigDir = Path.Combine(root, "config"),
                Settings = new ConfigFile("settings.toml", $"""
                    [paths]
                    rom_root = '{Path.Combine(root, "ROMs")}'

                    [romm]
                    url = '{Server}'

                    [profiles]
                    current = "ana"

                    [profiles.ana]
                    name = "Ana"
                    role = "admin"
                    """),
                Systems = new ConfigFile("systems.toml", """
                    [systems.ps3]
                    emulator = "rpcs3"

                    [systems.xbox360]
                    emulator = "xenia"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.rpcs3]
                    name = "RPCS3"
                    executable = '{Path.Combine(root, "rpcs3", "rpcs3.exe")}'
                    args = ["{"{rom}"}"]
                    saves = "rpcs3"

                    [emulators.xenia]
                    name = "Xenia"
                    executable = '{Path.Combine(root, "xenia", xenia)}'
                    args = ["{"{rom}"}"]
                    saves = "xenia"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
