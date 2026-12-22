using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// Standalone PCSX2's savestates end to end (R6; A5 RomM, "Save sync", "Standalone PCSX2's savestates"): two computers
/// with Ana's profile linked to her RomM user, against RomM's snapshots as recorded, in memory. A PS2 game's states are
/// found by its serial (kept, RomM's, its disc's, or its session's) and travel in a bank of their own.
/// </summary>
public sealed class Pcsx2StateSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000";
    private const int Ana = 5;
    private const int Disc = 21;
    private const int DiscFile = 121;
    private const int Unreadable = 22;
    private const int UnreadableFile = 122;
    private const string Serial = "SLUS-20946";
    private const string Bank = SyncedStates.Pcsx2Bank;

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _saves;
    private readonly FakeRommStates _server;
    private Computer _a = null!;
    private Computer _b = null!;

    public Pcsx2StateSyncTests()
    {
        _saves = new FakeRommSaves(_handler);
        _saves.UserOf[AnaToken] = Ana;
        _server = new FakeRommStates(_handler, _saves);
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await Computer.OpenAsync(_dir.Combine("a"), _handler);
        _b = await Computer.OpenAsync(_dir.Combine("b"), _handler);
    }

    public ValueTask DisposeAsync()
    {
        _a.Dispose();
        _b.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private static string State(string slot, string crc = "1A2B3C4D") => $"{Serial} ({crc}).{slot}.p2s";

    [Fact]
    public async Task Slots_and_the_resume_state_go_up_in_PCSX2_s_bank_with_their_screenshots_and_come_down_on_the_other_computer()
    {
        var sent = _a.RecordSentTitleIds();
        _a.WriteState(State("01"), Pcsx2States.State(1));
        _a.WriteState(State("10"), Pcsx2States.State(10));
        _a.WriteState(State("resume"), Pcsx2States.State(2));
        _a.WriteState(State("01") + ".backup", Pcsx2States.State(3));
        _a.WriteState("SLUS-99999 (0BADF00D).01.p2s", Pcsx2States.State(4), new DateTime(2025, 1, 1, 0, 0, 0, DateTimeKind.Utc));

        await _a.AfterGameAsync(Disc);

        Assert.Equal(["1", "10", "auto"], _server.Slots(Ana, DiscFile, Bank));
        Assert.Empty(_server.Slots(Ana, DiscFile, "pcsx2"));
        Assert.Equal([State("01") + ".png", State("10") + ".png", State("resume") + ".png"], _server.Screenshots.Order(StringComparer.Ordinal));
        Assert.Equal(new GameTitleId(Serial, GameTitleId.FromFile), await _a.TitleIdAsync(Disc));
        Assert.Equal([(Disc, Serial)], sent);

        await _b.BeforeLaunchAsync(Disc);

        Assert.Equal(Pcsx2States.State(1), File.ReadAllBytes(_b.StatePath(State("01"))));
        Assert.Equal(Pcsx2States.State(2), File.ReadAllBytes(_b.StatePath(State("resume"))));
        Assert.False(File.Exists(_b.StatePath(State("01") + ".png")));
        Assert.Equal(0, _handler.Count("/api/screenshots/"));
        Assert.False(File.Exists(_b.StatePath(State("01") + ".backup")));
        Assert.False(File.Exists(_b.StatePath("SLUS-99999 (0BADF00D).01.p2s")));
    }

    [Fact]
    public async Task A_zstd_state_hashes_as_RomM_has_it_so_it_isn_t_sent_again()
    {
        _a.WriteState(State("01"), Pcsx2States.State(5, zstd: true));
        await _a.AfterGameAsync(Disc);
        var pushes = _server.Pushes;

        var report = await _a.AfterGameAsync(Disc);

        Assert.Equal(pushes, _server.Pushes);
        Assert.Equal(0, report.Uploaded);
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync(Disc)).State);
    }

    [Fact]
    public async Task RomM_s_serial_finds_states_made_before_and_isn_t_told_again()
    {
        var sent = _a.RecordSentTitleIds();
        _a.Sync.RommTitleId = (rom, _) => Task.FromResult<string?>(rom == Unreadable ? Serial : null);
        _a.WriteState(State("03"), Pcsx2States.State(6), new DateTime(2025, 1, 1, 0, 0, 0, DateTimeKind.Utc));

        await _a.Sync.PassAsync(null, Ct);

        Assert.Equal(Pcsx2States.State(6), _server.Current(Ana, UnreadableFile, Bank, "3")?.Bytes);
        Assert.Equal(new GameTitleId(Serial, GameTitleId.FromRomm), await _a.TitleIdAsync(Unreadable));
        Assert.DoesNotContain(sent, s => s.Rom == Unreadable);
    }

    [Fact]
    public async Task A_disc_that_can_t_be_read_learns_its_serial_from_the_states_its_session_wrote_and_tells_RomM()
    {
        var sent = _a.RecordSentTitleIds();
        _a.WriteState(State("02"), Pcsx2States.State(7));

        await _a.AfterGameAsync(Unreadable);

        Assert.Equal(Pcsx2States.State(7), _server.Current(Ana, UnreadableFile, Bank, "2")?.Bytes);
        Assert.Equal(new GameTitleId(Serial, GameTitleId.FromSession), await _a.TitleIdAsync(Unreadable));
        Assert.Equal([(Unreadable, Serial)], sent);
    }

    [Fact]
    public async Task The_Saves_page_lists_PCSX2_s_states_after_the_memory_card()
    {
        _a.WriteState(State("resume"), Pcsx2States.State(1));
        _a.WriteState(State("01"), Pcsx2States.State(2));
        await _a.AfterGameAsync(Disc);

        var status = await _a.StatusAsync(Disc);

        Assert.Equal(
            [("state:pcsx2-standalone:auto", State("resume"), SaveSyncState.UpToDate), ("state:pcsx2-standalone:1", State("01"), SaveSyncState.UpToDate)],
            status.Saves.Select(s => (s.Slot, s.Name, s.State)));
    }

    [Fact]
    public async Task A_state_changed_on_both_sides_is_asked_about_before_the_launch()
    {
        _a.WriteState(State("01"), Pcsx2States.State(1));
        await _a.AfterGameAsync(Disc);
        await _b.BeforeLaunchAsync(Disc);
        _a.WriteState(State("01"), Pcsx2States.State(2));
        await _a.AfterGameAsync(Disc);
        _b.WriteState(State("01"), Pcsx2States.State(3));

        var report = await _b.BeforeLaunchAsync(Disc);

        Assert.Equal(["state:pcsx2-standalone:1"], report.Conflicts.Select(c => c.Slot));
        Assert.Equal(Pcsx2States.State(3), File.ReadAllBytes(_b.StatePath(State("01"))));
    }

    [Fact]
    public async Task A_game_on_RetroArch_s_PCSX2_core_keeps_its_states_in_the_core_s_bank()
    {
        _a.Use(emulator: "ra-ps2");
        _a.WriteSave("Disc Game (USA).state", Pcsx2States.State(1));
        _a.WriteState(State("01"), Pcsx2States.State(2));

        await _a.AfterGameAsync(Disc);

        Assert.Equal(["0"], _server.Slots(Ana, DiscFile, "pcsx2"));
        Assert.Empty(_server.Slots(Ana, DiscFile, Bank));
    }

    [Fact]
    public async Task A_game_on_the_shared_folder_cards_syncs_no_states()
    {
        _a.Use(card: "folder");
        _a.WriteState(State("01"), Pcsx2States.State(1));

        await _a.AfterGameAsync(Disc);

        Assert.Equal(SaveSyncState.NotSynced, (await _a.StatusAsync(Disc)).State);
        Assert.Equal(0, _server.Pushes);
    }

    private sealed class Computer : IDisposable
    {
        private readonly string _root;

        private Computer(string root, FakeHttpHandler handler, LibraryService library)
        {
            _root = root;
            Library = library;
            Sync = new RommSaveSync(library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false))
            {
                SyncFile = (romId, _) => Task.FromResult<int?>(romId switch { Disc => DiscFile, Unreadable => UnreadableFile, _ => null }),
            };
        }

        public LibraryService Library { get; }

        public RommSaveSync Sync { get; }

        public Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        private string Folder => Path.Combine(_root, "data", "saves", "ana", "ps2");

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler)
        {
            var roms = Path.Combine(root, "ROMs", "ps2");
            Directory.CreateDirectory(roms);
            File.Copy(Path.Combine(AppContext.BaseDirectory, "Launching", "Discs", "game.iso"), Path.Combine(roms, "Disc Game (USA).iso"));
            File.WriteAllText(Path.Combine(roms, "Unreadable (USA).chd"), "not a disc");
            File.WriteAllText(Path.Combine(root, "emu.exe"), "exe");
            var library = await LibraryService.OpenAsync(Load(root, "pcsx2", "file"), Path.Combine(root, "data"), null, Ct);
            await library.RescanAsync("ps2", null, Ct);
            await library.SetRommLinkAsync(new GameKey("ps2", "disc game (usa).iso"), Server, Disc, Ct);
            await library.SetRommLinkAsync(new GameKey("ps2", "unreadable (usa).chd"), Server, Unreadable, Ct);
            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, Pcsx2StateSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            return new Computer(root, handler, library);
        }

        public void Use(string emulator = "pcsx2", string card = "file") => Library.Config = Load(_root, emulator, card);

        /// <summary>The title ids the sync tells RomM, as they're sent.</summary>
        public List<(int Rom, string TitleId)> RecordSentTitleIds()
        {
            var sent = new List<(int, string)>();
            Sync.SendTitleId = (rom, id, _) =>
            {
                sent.Add((rom, id.TitleId));
                return Task.CompletedTask;
            };
            return sent;
        }

        public string StatePath(string name) => Path.Combine(Folder, ProfileSaves.StatesFolder, name);

        public void WriteState(string name, byte[] bytes, DateTime? written = null)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(StatePath(name))!);
            File.WriteAllBytes(StatePath(name), bytes);
            File.SetLastWriteTimeUtc(StatePath(name), written ?? DateTime.UtcNow);
        }

        public void WriteSave(string name, byte[] bytes)
        {
            Directory.CreateDirectory(Folder);
            File.WriteAllBytes(Path.Combine(Folder, name), bytes);
        }

        public async Task<GameDetails> GameAsync(int rom) =>
            (await Library.GetGameAsync(new GameKey("ps2", rom == Disc ? "disc game (usa).iso" : "unreadable (usa).chd"), Ct))!;

        public async Task<GameTitleId?> TitleIdAsync(int rom) => await Library.GetTitleIdAsync((await GameAsync(rom)).Key, Ct);

        public async Task<SaveSyncReport> BeforeLaunchAsync(int rom) => await Sync.BeforeLaunchAsync(await GameAsync(rom), Ana, Ct);

        public async Task<SaveSyncReport> AfterGameAsync(int rom) => await Sync.AfterGameAsync(await GameAsync(rom), Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.Zero, Ct);

        public async Task<GameSaveStatus> StatusAsync(int rom) => await Sync.StatusAsync(await GameAsync(rom), Ana, Ct);

        public void Dispose()
        {
            Sync.Dispose();
            Library.Dispose();
        }

        private static AppConfig Load(string root, string emulator, string card)
        {
            var exe = Path.Combine(root, "emu.exe");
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
                    [systems.ps2]
                    emulator = "{emulator}"
                    memory_card = "{card}"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.pcsx2]
                    name = "PCSX2"
                    executable = '{exe}'
                    args = ["{"{rom}"}"]
                    saves = "pcsx2"

                    [emulators.ra-ps2]
                    name = "RetroArch: LRPS2"
                    executable = '{exe}'
                    core = '{Path.Combine(root, "cores", "pcsx2_libretro.dll")}'
                    args = ["{"{rom}"}"]
                    saves = "retroarch"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
