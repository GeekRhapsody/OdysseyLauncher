using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.Launching;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// R12's second phase end to end: two computers and Batocera carrying the saves RomM's sigil translates, against RomM's
/// save sync in memory and the real library.
/// </summary>
public sealed class SigilSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000";
    private const int Ana = 7;
    private const string Cart = "4Mbit_cart.brm";

    /// <summary>Each system's core, disc or ROM, and its ROM's id on the server; its file's is a hundred more.</summary>
    private static readonly (string System, string Core, string Rom, byte[] Bytes)[] Games =
    [
        ("gbc", "mgba", "Game.gbc", MadeUpSaves.GameBoyRom(MadeUpSaves.Clock)),
        ("gba", "mgba", "Game.gba", MadeUpSaves.GbaRom("SRAM_V113", clock: false)),
        ("n64", "mupen64plus_next", "Game.z64", new byte[16]),
        ("saturn", "mednafen_saturn", "Game.cue", new byte[16]),
        ("nds", "melondsds", "Game.nds", new byte[16]),
        ("megacd", "genesis_plus_gx", "Game.iso", MadeUpSaves.SegaCdDisc("T-99999")),
        ("snes", "snes9x", "Game.sfc", new byte[16]),
    ];

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private readonly FakeRommStates _states;
    private Computer _a = null!;
    private Computer _b = null!;

    public SigilSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
        _states = new FakeRommStates(_handler, _server);
        for (var i = 0; i < Games.Length; i++)
        {
            _states.RomOf[101 + i] = i + 1;
        }
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await Computer.OpenAsync(_dir.Combine("a"), _handler, null);
        _b = await Computer.OpenAsync(_dir.Combine("b"), _handler, null);
    }

    public ValueTask DisposeAsync()
    {
        _a.Dispose();
        _b.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    /// <summary>Two saves of each system in its core's own files, and the name each goes up by.</summary>
    private static (string File, byte[] First, byte[] Second, string Sent) SavesOf(string system) => system switch
    {
        "gbc" or "gba" or "nds" => ("Game.srm", MadeUpSaves.Fill(0x8000, 1), MadeUpSaves.Fill(0x8000, 2), "Game.srm"),
        "n64" => ("Game.srm", MadeUpSaves.N64(eeprom: 1), MadeUpSaves.N64(eeprom: 2, sram: 3), "Game.srm"),
        "saturn" => ("Game.srm", MadeUpSaves.Card("saturn-1.bkr"), MadeUpSaves.Card("saturn-2.bkr"), "backup.ram"),
        _ => ("Game.brm", MadeUpSaves.Card("segacd-1.brm"), MadeUpSaves.Card("segacd-2.brm"), "backup.ram"),
    };

    [Theory]
    [InlineData("gbc")]
    [InlineData("gba")]
    [InlineData("n64")]
    [InlineData("saturn")]
    [InlineData("nds")]
    [InlineData("megacd")]
    public async Task A_save_goes_there_and_back_and_then_nothing_moves(string system)
    {
        var (file, first, second, sent) = SavesOf(system);
        _a.Write(system, file, first);
        await _a.PlayedAsync(system);
        Assert.Equal(sent, SyncedSaves.WithoutTimeTag(Head(system)!.Save.FileName));
        Assert.Equal(("libretro", Games.Single(g => g.System == system).Core), (Head(system)!.Save.Emulator, Head(system)!.Save.Core));

        await _b.LaunchAsync(system);
        Assert.Equal(first, _b.Read(system, file));
        _b.Write(system, file, second);
        await _b.PlayedAsync(system);
        await _a.LaunchAsync(system);
        Assert.Equal(second, _a.Read(system, file));

        var (pull, pass, other) = (await _a.LaunchAsync(system), await _a.Sync.PassAsync(null, Ct), await _b.Sync.PassAsync(null, Ct));
        Assert.All((SaveSyncReport[])[pull, pass, other], r => Assert.Equal((0, 0, 0, 0), (r.Uploaded, r.Downloaded, r.Conflicts.Count, r.Problems.Count)));
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync(system)).State);
    }

    [Theory]
    [InlineData("gbc")]
    [InlineData("n64")]
    [InlineData("saturn")]
    [InlineData("megacd")]
    public async Task The_same_save_on_both_sides_with_no_record_isn_t_asked_about(string system)
    {
        var (file, first, second, _) = SavesOf(system);
        _a.Write(system, file, first);
        await _a.PlayedAsync(system);
        _b.Write(system, file, first);

        var same = await _b.LaunchAsync(system);
        Assert.Equal((0, 0), (same.Conflicts.Count, same.Downloaded));

        _b.Forget(system);
        _b.Write(system, file, second);
        Assert.Single((await _b.LaunchAsync(system)).Conflicts);
        Assert.Equal(second, _b.Read(system, file));
    }

    [Fact]
    public async Task A_clock_that_only_ticked_sends_nothing_and_a_real_save_takes_its_clock_along()
    {
        _a.Write("gbc", "Game.srm", MadeUpSaves.Fill(0x8000, 1));
        _a.Write("gbc", "Game.rtc", MadeUpSaves.VbaClock(1, 1_790_000_000));
        await _a.PlayedAsync("gbc");
        Assert.Equal("Game.zip", SyncedSaves.WithoutTimeTag(Head("gbc")!.Save.FileName));
        Assert.DoesNotContain(_server.Saves, s => s.Slot == "autosave.rtc");

        _a.Write("gbc", "Game.rtc", MadeUpSaves.VbaClock(4, 1_790_010_000));
        var ticked = await _a.PlayedAsync("gbc");
        _a.Write("gbc", "Game.srm", MadeUpSaves.Fill(0x8000, 2));
        _a.Write("gbc", "Game.rtc", MadeUpSaves.VbaClock(5, 1_790_020_000));
        var saved = await _a.PlayedAsync("gbc");
        await _b.LaunchAsync("gbc");

        Assert.Equal((0, 1), (ticked.Uploaded, saved.Uploaded));
        Assert.Equal(MadeUpSaves.Fill(0x8000, 2), _b.Read("gbc", "Game.srm"));
        Assert.Equal(1_790_020_000, BitConverter.ToInt64(_b.Read("gbc", "Game.rtc"), 40));
    }

    [Fact]
    public async Task Batocera_s_saves_come_down_whatever_it_calls_their_core()
    {
        Batocera("n64", "Game.zip", MadeUpSaves.Zip(("eeprom", MadeUpSaves.Fill(0x200, 5))), "mupen64plus_next_gles3");
        Batocera("saturn", "backup.ram", MadeUpSaves.Card("saturn-2.bkr"), "mednafen_saturn_hw");
        Batocera("megacd", "backup.ram", MadeUpSaves.Card("segacd-2.brm"), "genesis_plus_gx");
        Batocera("gbc", "Game.zip", MadeUpSaves.Zip(("save.sram", MadeUpSaves.Fill(0x8000, 5))), "mgba"); // A clock cartridge with no clock yet.

        var pass = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal((4, 0), (pass.Downloaded, pass.Problems.Count));
        Assert.Equal(MadeUpSaves.Fill(0x200, 5), _a.Read("n64", "Game.srm")[..0x200]);
        Assert.Equal(MadeUpSaves.Card("saturn-2.bkr"), _a.Read("saturn", "Game.srm"));
        Assert.Equal(MadeUpSaves.Card("segacd-2.brm"), _a.Read("megacd", "Game.brm"));
        Assert.Equal(MadeUpSaves.Fill(0x8000, 5), _a.Read("gbc", "Game.srm"));
        Assert.Equal((0, 0), (await _a.Sync.PassAsync(null, Ct)) is var again ? (again.Uploaded, again.Downloaded) : default);
    }

    [Theory]
    [InlineData("saturn", "kronos", "kronos/saturn/Game.ram")]
    [InlineData("saturn", "yabasanshiro", "yabasanshiro/backup.bin")]
    [InlineData("nds", "desmume", "Game.dsv")]
    [InlineData("gbc", "gambatte", "Game.srm")]
    public async Task A_save_carries_on_in_another_core_and_back(string system, string core, string file)
    {
        using var c = await Computer.OpenAsync(_dir.Combine("c"), _handler, null, (system, core));
        var (mine, first, second, _) = SavesOf(system);
        _a.Write(system, mine, first);
        await _a.PlayedAsync(system);

        var brought = await c.LaunchAsync(system);
        Assert.Equal((1, 0), (brought.Downloaded, brought.Problems.Count));
        Assert.True(File.Exists(c.PathOf(system, file)));

        await c.StartAsync(system);
        c.PlayOn(system, core, second);
        var sent = await c.PlayedAsync(system);
        var back = await _a.LaunchAsync(system);

        Assert.Equal((1, 0, 1, 0), (sent.Uploaded, sent.Problems.Count, back.Downloaded, back.Problems.Count));
        Assert.Equal(second, _a.Read(system, mine));
        Assert.Equal(core, Head(system)!.Save.Core);
        var (again, there) = (await _a.Sync.PassAsync(null, Ct), await c.Sync.PassAsync(null, Ct));
        Assert.Equal((0, 0, 0, 0), (again.Uploaded, again.Downloaded, there.Uploaded, there.Downloaded));
    }

    [Theory]
    [InlineData("nds", "desmume", "Game.dsv", true)]
    [InlineData("nds", "desmume", "Game.dsv", false)]
    [InlineData("saturn", "kronos", "kronos/saturn/Game.ram", true)]
    [InlineData("saturn", "yabasanshiro", "yabasanshiro/backup.bin", true)]
    [InlineData("saturn", "yabasanshiro", "yabasanshiro/backup.bin", false)]
    public async Task A_game_moved_to_another_core_and_back_never_goes_back_to_the_file_the_first_left(string system, string core, string file, bool online)
    {
        var (mine, first, second, _) = SavesOf(system);
        _a.Write(system, mine, first);
        await _a.StartAsync(system);
        await _a.PlayedAsync(system);
        _handler.Offline = !online;

        _a.UseCore(system, core);
        await _a.LaunchAsync(system);
        await _a.StartAsync(system);
        Assert.True(File.Exists(_a.PathOf(system, file)));
        _a.PlayOn(system, core, second);
        await _a.PlayedAsync(system);

        _a.UseCore(system, null);
        Assert.Equal(first, _a.Read(system, mine));
        var back = await _a.LaunchAsync(system);
        await _a.StartAsync(system);

        Assert.Equal(second, _a.Read(system, mine));
        Assert.Equal((0, online ? 0 : 1), (back.Conflicts.Count, back.Problems.Count)); // Offline, that the server didn't answer.
        Assert.NotNull(_a.Kept(system, SaveFiles.HashOf(first, zipped: false)));
        _handler.Offline = false;
        await _a.Sync.PassAsync(null, Ct);
        await _b.LaunchAsync(system);
        Assert.Equal(second, _b.Read(system, mine));
    }

    [Fact]
    public async Task Sync_all_saves_after_a_change_of_core_sends_the_newest_save_not_the_file_left_behind()
    {
        var (mine, first, second, _) = SavesOf("nds");
        _a.UseCore("nds", "desmume");
        _a.PlayOn("nds", "desmume", first);
        File.SetLastWriteTimeUtc(_a.PathOf("nds", "Game.dsv"), DateTime.UtcNow.AddDays(-3));
        _a.UseCore("nds", null);
        _a.Write("nds", mine, second);
        _a.UseCore("nds", "desmume");

        var pass = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal((1, 0), (pass.Uploaded, pass.Problems.Count));
        Assert.Equal(second, Head("nds")!.Save.Bytes);
        Assert.Equal(second, _a.Read("nds", "Game.dsv")[..second.Length]);
    }

    [Fact]
    public async Task A_save_here_replaces_Batocera_s_with_that_one_kept_as_it_was()
    {
        _a.Write("saturn", "Game.srm", MadeUpSaves.Card("saturn-1.bkr"));
        await _a.PlayedAsync("saturn");
        var theirs = MadeUpSaves.Zip(("backup.ram", MadeUpSaves.Card("saturn-2.bkr")), ("cart.ram", MadeUpSaves.Card("saturn-cart-1.bcr")));
        Batocera("saturn", "Game.zip", theirs, "mednafen_saturn_hw");
        _a.Write("saturn", "Game.srm", new byte[4]);
        _a.Write("saturn", "Game.srm", MadeUpSaves.Card("saturn-1.bkr"));
        _a.Forget("saturn");

        var played = await _a.PlayedAsync("saturn");

        Assert.Equal((1, 0), (played.Uploaded, played.Problems.Count));
        Assert.Equal(SaveFiles.HashOf(MadeUpSaves.Card("saturn-1.bkr"), zipped: false), Head("saturn")!.Save.Md5);
        Assert.Equal(theirs, File.ReadAllBytes(_a.Kept("saturn", SaveFiles.HashOf(theirs, zipped: true))!.Path));
    }

    [Fact]
    public async Task A_save_on_the_shared_cart_goes_there_and_back_beside_another_game_s()
    {
        _a.Write("megacd", Cart, MadeUpSaves.Card("segacd-cart-other.brm"));
        _b.Write("megacd", Cart, MadeUpSaves.Card("segacd-cart-other.brm"));

        await _a.StartAsync("megacd");
        _a.Write("megacd", Cart, MadeUpSaves.Card("segacd-cart-other-1.brm"));
        var sent = await _a.PlayedAsync("megacd");
        var brought = await _b.LaunchAsync("megacd");
        Assert.Equal((1, 1), (sent.Uploaded, brought.Downloaded));
        Assert.Equal("Game.zip", SyncedSaves.WithoutTimeTag(Head("megacd")!.Save.FileName));
        Assert.Equal(MadeUpSaves.Card("segacd-cart-other-1.brm"), _b.Read("megacd", Cart));

        await _b.StartAsync("megacd");
        _b.Write("megacd", Cart, MadeUpSaves.Card("segacd-cart-other-2.brm"));
        await _b.PlayedAsync("megacd");
        await _a.LaunchAsync("megacd");

        Assert.Equal(MadeUpSaves.Card("segacd-cart-other-2.brm"), _a.Read("megacd", Cart));
        Assert.Equal(0, (await _b.Sync.PassAsync(null, Ct)).Uploaded);
    }

    [Fact]
    public async Task Another_game_s_save_on_the_cart_is_nobody_s_and_isn_t_sent()
    {
        await _a.StartAsync("megacd");
        await _a.PlayedAsync("megacd");
        _a.Write("megacd", Cart, MadeUpSaves.Card("segacd-cart-other.brm"));

        var pass = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal((0, 0), (pass.Uploaded, pass.Problems.Count));
        Assert.Empty(_server.Saves);
    }

    [Fact]
    public async Task A_save_that_can_t_be_used_is_a_problem_and_the_one_here_stays()
    {
        _a.Write("n64", "Game.srm", MadeUpSaves.N64(eeprom: 1));
        await _a.PlayedAsync("n64");
        Batocera("n64", "Game.zip", MadeUpSaves.Zip(("somebody.txt", [1, 2])), "mupen64plus_next");

        var pull = await _a.LaunchAsync("n64");

        Assert.Equal((0, 1), (pull.Downloaded, pull.Problems.Count));
        Assert.Equal(MadeUpSaves.N64(eeprom: 1), _a.Read("n64", "Game.srm"));
    }

    [Fact]
    public async Task Without_the_library_nothing_is_sent_or_changed_it_s_said_and_other_games_go_on()
    {
        using var c = await Computer.OpenAsync(_dir.Combine("c"), _handler, "sigil isn't here");
        c.Write("gbc", "Game.srm", MadeUpSaves.Fill(0x8000, 1));
        c.Write("snes", "Game.srm", MadeUpSaves.Fill(64, 1));
        Batocera("saturn", "backup.ram", MadeUpSaves.Card("saturn-2.bkr"), "mednafen_saturn_hw");

        var played = await c.PlayedAsync("gbc");
        var pull = await c.LaunchAsync("saturn");
        var snes = await c.PlayedAsync("snes");

        Assert.Contains("sigil isn't here", Assert.Single(played.Problems), StringComparison.Ordinal);
        Assert.Contains("sigil isn't here", Assert.Single(pull.Problems), StringComparison.Ordinal);
        Assert.Equal((0, 0, 1), (played.Uploaded, pull.Downloaded, snes.Uploaded));
        Assert.False(File.Exists(c.PathOf("saturn", "Game.srm")));
        Assert.Equal(SaveSyncState.NotSynced, (await c.StatusAsync("gbc")).State);
    }

    private static int RomOf(string system) => Array.FindIndex(Games, g => g.System == system) + 1;

    private FakeRommSaves.Head? Head(string system) => _server.Heads.GetValueOrDefault((Ana, RomOf(system), "autosave"));

    /// <summary>Batocera's push of a save: its slot's current.</summary>
    private void Batocera(string system, string name, byte[] bytes, string core) =>
        _server.Heads[(Ana, RomOf(system), "autosave")] =
            new(_server.Put(Ana, RomOf(system), "autosave", name, bytes, "libretro", zipped: name.EndsWith(".zip", StringComparison.Ordinal), core: core));

    /// <summary>One computer: its data folder, library and sync, with Ana linked and every system's game on RomM.</summary>
    /// <summary>Another client's upload of the GBA game's save, which RomM files as a version and never as the channel's current.</summary>
    private FakeRommSaves.Stored Elsewhere(string emulator, byte[] bytes) => _server.Put(Ana, 2, "autosave", "Game.srm", bytes, emulator);

    private static readonly byte[] Old = MadeUpSaves.Fill(0x8000, 1);
    private static readonly byte[] Newer = MadeUpSaves.Fill(0x8000, 2);

    /// <summary>The owner's report of 2026-12-27: Avalon's newer save wasn't offered, and the older one here went over it.</summary>
    [Theory]
    [InlineData("retroarch-mgba")]
    [InlineData("libretro")]
    [InlineData("a launcher we don't know")]
    public async Task A_save_RomM_doesn_t_offer_is_asked_about_before_an_older_one_here_goes_over_it(string emulator)
    {
        Elsewhere(emulator, Newer);
        _a.Write("gba", "Game.srm", Old);

        var pull = await _a.LaunchAsync("gba");
        var pass = await _a.Sync.PassAsync(null, Ct);
        await _a.ResolveAsync("gba", SaveSide.Server);

        Assert.Single(pull.Conflicts);
        Assert.Equal(0, pass.Uploaded);
        Assert.Equal(Newer, _a.Read("gba", "Game.srm"));
    }

    [Fact]
    public async Task Another_client_s_save_comes_down_and_so_does_its_next_one_that_RomM_keeps_out_of_the_channel()
    {
        Elsewhere("retroarch-mgba", Old);
        await _a.LaunchAsync("gba");
        Assert.Equal(Old, _a.Read("gba", "Game.srm"));

        var mine = MadeUpSaves.Fill(0x8000, 3);
        _a.Write("gba", "Game.srm", mine);
        await _a.PlayedAsync("gba");
        Assert.Equal(mine, Head("gba")!.Save.Bytes);
        Elsewhere("retroarch-mgba", Newer);
        var pull = await _a.LaunchAsync("gba");
        var again = await _a.LaunchAsync("gba");

        Assert.Equal((1, 0), (pull.Downloaded, pull.Conflicts.Count));
        Assert.Equal((0, 0), (again.Downloaded, again.Conflicts.Count));
        Assert.Equal(Newer, _a.Read("gba", "Game.srm"));
    }

    [Theory]
    [InlineData("retroarch-snes9x")]
    [InlineData("dolphin")]
    [InlineData("libretro")]
    [InlineData("a launcher we don't know")]
    public async Task A_save_that_may_not_be_the_game_s_core_s_is_never_brought_unasked(string emulator)
    {
        Elsewhere(emulator, Newer);

        var pull = await _a.LaunchAsync("gba");

        Assert.Equal((0, 0), (pull.Downloaded, pull.Conflicts.Count));
        Assert.False(File.Exists(_a.PathOf("gba", "Game.srm")));
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public async Task A_version_older_than_the_channel_s_current_or_left_out_by_a_hardcore_one_isn_t_used(bool hardcore)
    {
        if (!hardcore)
        {
            Elsewhere("retroarch-mgba", Newer);
        }

        // Another core's current, which RomM doesn't offer the game.
        _server.Heads[(Ana, 2, "autosave")] = new(_server.Put(Ana, 2, "autosave", "Game.srm", MadeUpSaves.Fill(0x8000, 4), "snes9x", core: "snes9x"), hardcore);
        if (hardcore)
        {
            Elsewhere("retroarch-mgba", Newer);
        }

        _a.Write("gba", "Game.srm", Old);
        var pull = await _a.LaunchAsync("gba");

        Assert.Equal((0, 0), (pull.Downloaded, pull.Conflicts.Count));
        Assert.Equal(Old, _a.Read("gba", "Game.srm"));
    }

    private sealed class Computer : IDisposable
    {
        private readonly string _root;
        private readonly LibraryService _library;

        private Computer(string root, FakeHttpHandler handler, LibraryService library, string? problem)
        {
            _root = root;
            _library = library;
            Sync = new RommSaveSync(library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false))
            {
                SyncFile = (romId, _) => Task.FromResult<int?>(romId + 100),
                SigilProblem = () => problem ?? SigilSaves.Problem(),
            };
        }

        public RommSaveSync Sync { get; }

        private Profile Ana => _library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        private static GameKey Key(string system) => new(system, Games.Single(g => g.System == system).Rom.ToLowerInvariant());

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler, string? problem, (string System, string Core)? core = null)
        {
            foreach (var game in Games)
            {
                var path = Path.Combine(root, "ROMs", game.System, game.Rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, game.Bytes);
            }

            File.WriteAllText(Path.Combine(root, "emu.exe"), "exe");
            var library = await LibraryService.OpenAsync(Load(root, core), Path.Combine(root, "data"), null, Ct);
            foreach (var (system, _, _, _) in Games)
            {
                await library.RescanAsync(system, null, Ct);
                await library.SetRommLinkAsync(Key(system), Server, RomOf(system), Ct);
            }

            await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, SigilSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            return new Computer(root, handler, library, problem);
        }

        private async Task<GameDetails> GameAsync(string system) => (await _library.GetGameAsync(Key(system), Ct))!;

        /// <summary>The pull before a launch.</summary>
        public async Task<SaveSyncReport> LaunchAsync(string system) => await Sync.BeforeLaunchAsync(await GameAsync(system), Ana, Ct);

        /// <summary>The game starting, once the pull is done.</summary>
        public async Task StartAsync(string system) => await Sync.StartingAsync(await GameAsync(system), Ana);

        /// <summary>The push after it.</summary>
        public async Task<SaveSyncReport> PlayedAsync(string system) =>
            await Sync.AfterGameAsync(await GameAsync(system), Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.Zero, Ct);

        public async Task<SaveSyncReport> ResolveAsync(string system, SaveSide keep) => await Sync.ResolveAsync(await GameAsync(system), Ana, keep, Ct);

        public async Task<GameSaveStatus> StatusAsync(string system) => await Sync.StatusAsync(await GameAsync(system), Ana, Ct);

        /// <summary>The system's emulator changed to one with another core, or back to the first (null).</summary>
        public void UseCore(string system, string? core) => _library.Config = Load(_root, core is null ? null : (system, core));

        /// <summary>The game played on in <paramref name="core"/>: its own file now has <paramref name="save"/>, written as that core would, elsewhere first.</summary>
        public void PlayOn(string system, string core, byte[] save)
        {
            var elsewhere = Path.Combine(_root, "elsewhere", Guid.NewGuid().ToString("N"), system);
            SigilSaves.Restore(elsewhere, new SyncedSave("autosave", "Game.srm", ["Game.srm"], Zipped: false) { Sigil = SigilSaves.Game(system, core, RomPath(system)) }, save, null);
            foreach (var file in Directory.GetFiles(elsewhere, "*", SearchOption.AllDirectories))
            {
                Write(system, Path.GetRelativePath(elsewhere, file), File.ReadAllBytes(file));
            }
        }

        public string RomPath(string system) => Path.Combine(_root, "ROMs", system, Games.Single(g => g.System == system).Rom);

        public string PathOf(string system, string file) => Path.Combine(_root, "data", "saves", "ana", system, file);

        public void Write(string system, string file, byte[] bytes)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(PathOf(system, file))!);
            File.WriteAllBytes(PathOf(system, file), bytes);
        }

        public byte[] Read(string system, string file) => File.ReadAllBytes(PathOf(system, file));

        /// <summary>The game's sync record gone, as on a computer that never synced it.</summary>
        public void Forget(string system)
        {
            using var connection = new SqliteConnection($"Data Source={Path.Combine(_root, "data", "userdata.db")}");
            connection.Open();
            using var command = connection.CreateCommand();
            command.CommandText = "DELETE FROM save_sync WHERE system_id = $system";
            command.Parameters.AddWithValue("$system", system);
            command.ExecuteNonQuery();
        }

        public KeptCopy? Kept(string system, string md5) =>
            SaveBackups.Find(SaveBackups.Root(Path.Combine(_root, "data", "saves"), "ana"), system, system == "megacd" ? "Game.brm" : "Game.srm", md5);

        public void Dispose()
        {
            Sync.Dispose();
            _library.Dispose();
        }

        private static AppConfig Load(string root, (string System, string Core)? core)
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
                    sync_saves = true

                    [profiles]
                    current = "ana"

                    [profiles.ana]
                    name = "Ana"
                    role = "admin"
                    """),
                Systems = new ConfigFile("systems.toml", string.Join('\n', Games.Select(g => $"""
                    [systems.{g.System}]
                    emulator = "ra-{g.System}"
                    """))),
                Emulators = new ConfigFile("emulators.toml", string.Join('\n', Games.Select(g => $"""
                    [emulators.ra-{g.System}]
                    name = "RetroArch"
                    executable = '{exe}'
                    core = '{Path.Combine(root, "cores", (core is { } other && other.System == g.System ? other.Core : g.Core) + "_libretro.dll")}'
                    args = ["{"{rom}"}"]
                    saves = "retroarch"
                    """))),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
