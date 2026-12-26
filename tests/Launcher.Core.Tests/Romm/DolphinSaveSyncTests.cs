using System.IO.Compression;
using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.Launching;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// GameCube and Wii saves end to end (R7; A5 RomM, "Save sync", dolphin): one computer on standalone Dolphin, the other
/// on RetroArch's Dolphin core, against RomM's save sync as recorded, in memory. A save carries on from one Dolphin to
/// the other; the game's save target is RomM's, else its disc's, kept once known; RomM is told the disc's over the
/// CISO it reads from a <c>.ciso</c>. A raw memory card's and a Citra core's saves don't sync, and their status says why.
/// </summary>
public sealed class DolphinSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000";
    private const int Ana = 9;
    private const int IceRink = 40;
    private const int Reef = 41;
    private const int TidePool = 42;
    private const int Broken = 43;
    private const int Moon = 44;

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private Computer _standalone = null!;
    private Computer _core = null!;

    public DolphinSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _standalone = await Computer.OpenAsync(_dir.Combine("standalone"), _handler, core: false);
        _core = await Computer.OpenAsync(_dir.Combine("core"), _handler, core: true);
    }

    public ValueTask DisposeAsync()
    {
        _standalone.Dispose();
        _core.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    [Fact]
    public async Task A_GameCube_save_carries_on_from_standalone_Dolphin_to_the_core_and_back()
    {
        _standalone.Write("gc", "Card A/51-GILE-season.gci", NintendoDiscs.Gci("GILE", "season", 1, "51"));
        _standalone.Write("gc", "Card A/01-GTEE-other game.gci", NintendoDiscs.Gci("GTEE", "other", 2));

        await _standalone.AfterGameAsync(IceRink);
        var zip = _server.Current(Ana, IceRink, SyncedSaves.Autosave)!;
        await _core.BeforeLaunchAsync(IceRink);

        Assert.Equal(("51-GILE-season.gci", "dolphin", null), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator, zip.Core));
        Assert.Equal(NintendoDiscs.Gci("GILE", "season", 1, "51"), zip.Bytes);
        Assert.Equal(1, _core.Read("gc", "User/GC/USA/Card A/51-GILE-season.gci")[0x40]);

        _core.Write("gc", "User/GC/USA/Card A/51-GILE-season.gci", NintendoDiscs.Gci("GILE", "season", 7, "51"));
        await _core.AfterGameAsync(IceRink);
        await _standalone.BeforeLaunchAsync(IceRink);

        Assert.Equal(7, _standalone.Read("gc", "Card A/51-GILE-season.gci")[0x40]);
        Assert.Equal(2, _standalone.Read("gc", "Card A/01-GTEE-other game.gci")[0x40]);
        Assert.Equal(SaveSyncState.UpToDate, (await _standalone.StatusAsync(IceRink)).State);
    }

    [Fact]
    public async Task A_GameCube_game_s_second_save_makes_it_a_zip_and_deleting_it_a_file_again()
    {
        const string Season = "Card A/51-GILE-season.gci", Ghost = "Card A/51-GILE-ghost.gci", Core = "User/GC/USA/";
        _standalone.Write("gc", Season, NintendoDiscs.Gci("GILE", "season", 1, "51"));
        await _standalone.AfterGameAsync(IceRink);
        await _core.BeforeLaunchAsync(IceRink);

        _core.Write("gc", Core + Ghost, NintendoDiscs.Gci("GILE", "ghost", 2, "51"));
        await _core.AfterGameAsync(IceRink);
        var both = _server.Current(Ana, IceRink, SyncedSaves.Autosave)!;
        await _standalone.BeforeLaunchAsync(IceRink);
        Assert.Equal("GILE.zip", SyncedSaves.WithoutTimeTag(both.FileName));
        Assert.Equal(["51-GILE-ghost.gci", "51-GILE-season.gci"], Entries(both.Bytes));
        Assert.Equal(2, _standalone.Read("gc", Ghost)[0x40]);

        File.Delete(_standalone.SavePath("gc", Season));
        await _standalone.AfterGameAsync(IceRink);
        await _core.BeforeLaunchAsync(IceRink);

        Assert.Equal("51-GILE-ghost.gci", SyncedSaves.WithoutTimeTag(_server.Current(Ana, IceRink, SyncedSaves.Autosave)!.FileName));
        Assert.False(File.Exists(_core.SavePath("gc", Core + Season)));
        Assert.Equal(2, _core.Read("gc", Core + Ghost)[0x40]);
        Assert.Equal((0, 0), (await _core.Sync.PassAsync(null, Ct)) is var pass ? (pass.Uploaded, pass.Downloaded) : default);
    }

    [Fact]
    public async Task A_Wii_save_lands_in_the_category_RomM_names_on_both_Dolphins()
    {
        foreach (var computer in (Computer[])[_standalone, _core])
        {
            computer.Sync.RommSaveTarget = (rom, _) => Task.FromResult<string?>(rom == Reef ? "00010004/534d3250" : null);
        }

        _standalone.Write("wii", "nand/title/00010004/534d3250/data/banner.bin", "WIBN"u8.ToArray());
        _standalone.Write("wii", "nand/title/00010004/534d3250/data/sub/lap.bin", [1, 2]);

        await _standalone.AfterGameAsync(Reef);
        await _core.BeforeLaunchAsync(Reef);

        Assert.Equal(["534d3250/data/banner.bin", "534d3250/data/sub/lap.bin"], Entries(_server.Current(Ana, Reef, SyncedSaves.Autosave)!.Bytes));
        Assert.Equal([1, 2], _core.Read("wii", "User/Wii/title/00010004/534d3250/data/sub/lap.bin"));
        Assert.Equal(new GameTitleId("00010004/534d3250", GameTitleId.FromRomm), await _core.TitleIdAsync(Reef));
    }

    [Fact]
    public async Task A_ciso_s_title_is_read_from_its_disc_and_sent_over_RomM_s_CISO()
    {
        _standalone.Sync.RommTitleId = (rom, _) => Task.FromResult<string?>(rom == TidePool ? "4349534F" : null);
        var sent = new List<(int, RommIdentity)>();
        _standalone.Sync.SendTitleId = (rom, identity, _) =>
        {
            sent.Add((rom, identity));
            return Task.CompletedTask;
        };
        _standalone.Write("wii", "nand/title/00010000/53424c45/data/blob.bin", [5]);

        await _standalone.AfterGameAsync(TidePool);

        Assert.Equal(new GameTitleId("00010000/53424c45", GameTitleId.FromFile), await _standalone.TitleIdAsync(TidePool));
        Assert.Equal([(TidePool, new RommIdentity("53424C45", "00010000/53424c45", "folder-split"))], sent);
        Assert.Equal(["53424c45/data/blob.bin"], Entries(_server.Current(Ana, TidePool, SyncedSaves.Autosave)!.Bytes));
    }

    [Fact]
    public async Task RomM_s_own_target_wins_and_isn_t_told_again()
    {
        var sent = 0;
        _standalone.Sync.RommTitleId = (rom, _) => Task.FromResult<string?>(rom == IceRink ? "47494C50" : null);
        _standalone.Sync.SendTitleId = (_, _, _) =>
        {
            sent++;
            return Task.CompletedTask;
        };
        _standalone.Write("gc", "Card A/51-GILP-season.gci", NintendoDiscs.Gci("GILP", "season", 1, "51"));

        await _standalone.AfterGameAsync(IceRink);

        Assert.Equal(new GameTitleId("GILP", GameTitleId.FromRomm), await _standalone.TitleIdAsync(IceRink));
        Assert.Equal("51-GILP-season.gci", SyncedSaves.WithoutTimeTag(_server.Current(Ana, IceRink, SyncedSaves.Autosave)!.FileName));
        Assert.Equal(0, sent);
    }

    [Fact]
    public async Task A_game_whose_code_nothing_gives_says_so()
    {
        var status = await _standalone.StatusAsync(Broken);

        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.Contains("game code", status.Why, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Standalone_Dolphin_with_a_raw_card_syncs_nothing_and_says_why()
    {
        _standalone.WriteDolphinIni("[Core]\nSlotA = 1\n");
        _standalone.Write("gc", "Card A/51-GILE-season.gci", NintendoDiscs.Gci("GILE", "season", 1, "51"));

        var status = await _standalone.StatusAsync(IceRink);
        await _standalone.AfterGameAsync(IceRink);

        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.Contains("single file every game shares", status.Why, StringComparison.Ordinal);
        Assert.Null(_server.Current(Ana, IceRink, SyncedSaves.Autosave));
    }

    [Fact]
    public async Task The_core_with_a_raw_card_syncs_only_its_states_and_says_so()
    {
        _core.Write("gc", "User/Config/Dolphin.ini", "[Core]\nSlotA = 1\n"u8.ToArray());
        _core.Write("gc", "User/GC/USA/Card A/51-GILE-season.gci", NintendoDiscs.Gci("GILE", "season", 1, "51"));
        _core.Write("gc", "Ice Rink.state", [1, 2, 3]);
        _core.Sync.SyncFile = (_, _) => Task.FromResult<int?>(1);

        var status = await _core.StatusAsync(IceRink);
        await _core.AfterGameAsync(IceRink);

        Assert.Contains("single file every game shares", status.Note, StringComparison.Ordinal);
        Assert.Contains(status.Saves, s => SyncedStates.IsState(s.Slot));
        Assert.DoesNotContain(status.Saves, s => !SyncedStates.IsState(s.Slot));
        Assert.Null(_server.Current(Ana, IceRink, SyncedSaves.Autosave));
    }

    [Fact]
    public async Task A_Citra_core_s_saves_don_t_sync_and_its_status_says_so()
    {
        var status = await _core.StatusAsync(Moon);

        Assert.Equal(SaveSyncState.NoSave, status.State);
        Assert.Equal("RetroArch: Citra keeps its saves in a folder of its own, which doesn't sync yet.", status.Note);
    }

    [Fact]
    public async Task A_Wii_game_on_the_core_with_a_raw_card_still_syncs()
    {
        _core.Write("wii", "User/Config/Dolphin.ini", "[Core]\nSlotA = 1\n"u8.ToArray());
        _core.Write("wii", "User/Wii/title/00010000/534d3250/data/lap.bin", [4]);

        await _core.AfterGameAsync(Reef);

        Assert.NotNull(_server.Current(Ana, Reef, SyncedSaves.Autosave));
    }

    private static string[] Entries(byte[] zip)
    {
        using var archive = new ZipArchive(new MemoryStream(zip));
        return [.. archive.Entries.Select(e => e.FullName).Order(StringComparer.Ordinal)];
    }

    private sealed class Computer : IDisposable
    {
        private static readonly (string System, string Name, int Rom)[] Games =
            [("gc", "Ice Rink.rvz", IceRink), ("wii", "Reef.rvz", Reef), ("wii", "Tide Pool.ciso", TidePool), ("gc", "Broken.iso", Broken), ("n3ds", "Moon.3ds", Moon)];

        private readonly string _root;

        private Computer(string root, FakeHttpHandler handler, LibraryService library)
        {
            _root = root;
            Library = library;
            Sync = new RommSaveSync(Library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false));
        }

        public LibraryService Library { get; }

        public RommSaveSync Sync { get; }

        public Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler, bool core)
        {
            var roms = new Dictionary<string, byte[]>
            {
                ["gc/Ice Rink.rvz"] = NintendoDiscs.Rvz(NintendoDiscs.GameCube("GILE51")),
                ["wii/Reef.rvz"] = NintendoDiscs.Rvz(NintendoDiscs.Wii("SM2P01")),
                ["wii/Tide Pool.ciso"] = NintendoDiscs.Ciso(NintendoDiscs.Wii("SBLE5G")),
                ["gc/Broken.iso"] = "not a disc"u8.ToArray(),
                ["n3ds/Moon.3ds"] = "rom"u8.ToArray(),
            };
            foreach (var (rom, bytes) in roms)
            {
                var path = Path.Combine(root, "ROMs", rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, bytes);
            }

            var library = await LibraryService.OpenAsync(Load(root, core), Path.Combine(root, "data"), null, Ct);
            await library.RescanAsync("gc", null, Ct);
            await library.RescanAsync("wii", null, Ct);
            await library.RescanAsync("n3ds", null, Ct);
            foreach (var (system, name, rom) in Games)
            {
                await library.SetRommLinkAsync(new GameKey(system, name.ToLowerInvariant()), Server, rom, Ct);
            }

            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, DolphinSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            return new Computer(root, handler, library);
        }

        public string SavePath(string system, string relative) => Path.Combine(_root, "data", "saves", "ana", system, relative);

        public void Write(string system, string relative, byte[] bytes)
        {
            var path = SavePath(system, relative);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllBytes(path, bytes);
        }

        public byte[] Read(string system, string relative) => File.ReadAllBytes(SavePath(system, relative));

        /// <summary>Standalone Dolphin's config, portable: its User folder beside its program.</summary>
        public void WriteDolphinIni(string text)
        {
            var program = Path.Combine(_root, "dolphin");
            Directory.CreateDirectory(Path.Combine(program, "User", "Config"));
            File.WriteAllText(Path.Combine(program, "Dolphin.exe"), "exe");
            File.WriteAllText(Path.Combine(program, "portable.txt"), string.Empty);
            File.WriteAllText(Path.Combine(program, "User", "Config", "Dolphin.ini"), text);
        }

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

        private static AppConfig Load(string root, bool core)
        {
            var emulator = core ? "retroarch-dolphin" : "dolphin";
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
                Systems = new ConfigFile("systems.toml", $"""
                    [systems.gc]
                    emulator = "{emulator}"

                    [systems.wii]
                    emulator = "{emulator}"

                    [systems.n3ds]
                    emulator = "retroarch-citra"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.dolphin]
                    name = "Dolphin"
                    executable = '{Path.Combine(root, "dolphin", "Dolphin.exe")}'
                    args = ["-e", "{"{rom}"}"]
                    saves = "dolphin"

                    [emulators.retroarch-dolphin]
                    name = "RetroArch: Dolphin"
                    executable = '{Path.Combine(root, "retroarch", "retroarch.exe")}'
                    core = '{Path.Combine(root, "retroarch", "cores", "dolphin_libretro.dll")}'
                    args = ["-L", "{"{core}"}", "{"{rom}"}"]
                    saves = "retroarch"

                    [emulators.retroarch-citra]
                    name = "RetroArch: Citra"
                    executable = '{Path.Combine(root, "retroarch", "retroarch.exe")}'
                    core = '{Path.Combine(root, "retroarch", "cores", "citra_libretro.dll")}'
                    args = ["-L", "{"{core}"}", "{"{rom}"}"]
                    saves = "retroarch"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
