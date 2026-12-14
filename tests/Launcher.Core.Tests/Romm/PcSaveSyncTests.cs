using System.IO.Compression;
using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// R3: a PC game's saves synced with RomM (ROADMAP.md R3; A5 Profiles, "PC games"): the profile's copy of them as one
/// zip on the game's RomM entry, added once, between two computers (two data folders) with Ana linked to her RomM user,
/// against RomM's save sync as recorded, in memory.
/// </summary>
public sealed class PcSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000";
    private const int Ana = 7;
    private const int Lighthouse = 40;

    // The Windows and Steam systems' extensions are each OS's own (systems.linux.toml): a batch file on Windows, a script on Linux.
    private static readonly string Extension = OperatingSystem.IsWindows() ? ".bat" : ".sh";

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private readonly Lock _romm = new();
    private bool _onRomm;
    private int _added;
    private PcComputer _a = null!;
    private PcComputer _b = null!;

    public PcSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await PcComputer.OpenAsync(_dir.Combine("a"), _handler, EntryAsync);
        _b = await PcComputer.OpenAsync(_dir.Combine("b"), _handler, EntryAsync);
    }

    public ValueTask DisposeAsync()
    {
        _a.Dispose();
        _b.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    /// <summary>As <see cref="RommService.EntryForSavesAsync"/> does: the one RomM has, else added when asked, and remembered.</summary>
    private async Task<int?> EntryAsync(LibraryService library, GameDetails game, bool add)
    {
        lock (_romm)
        {
            if (!_onRomm && !add)
            {
                return null;
            }

            _added += _onRomm ? 0 : 1;
            _onRomm = true;
        }

        await library.SetRommLinkAsync(game.Key, Server, Lighthouse, CancellationToken.None);
        return Lighthouse;
    }

    private FakeRommSaves.Stored? OnServer() => _server.Current(Ana, Lighthouse, SyncedSaves.Autosave);

    private static byte[] Zip(params (string Name, string Text)[] files)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, text) in files)
            {
                using var writer = new StreamWriter(zip.CreateEntry(name).Open());
                writer.Write(text);
            }
        }

        return bytes.ToArray();
    }

    [Fact]
    public async Task A_pc_game_s_saves_go_up_as_one_zip_on_the_entry_added_for_them()
    {
        await _a.PlayAsync(live => File.WriteAllText(Path.Combine(live, "slot1.sav"), "A's first save"));

        var stored = OnServer()!;
        Assert.Equal(("Lighthouse.zip", SyncedSaves.Pc), (SyncedSaves.WithoutTimeTag(stored.FileName), stored.Emulator));
        using var zip = new ZipArchive(new MemoryStream(stored.Bytes));
        Assert.Equal(["Saves/slot1.sav"], zip.Entries.Select(e => e.FullName));
        Assert.Equal(1, _added);
        Assert.Single(_server.Plays);
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync()).State);
    }

    [Fact]
    public async Task A_pc_game_carries_on_on_another_computer_and_its_entry_is_added_once()
    {
        await _a.PlayAsync(live => File.WriteAllText(Path.Combine(live, "slot1.sav"), "A's first save"));

        await _b.PlayAsync(live =>
        {
            Assert.Equal("A's first save", File.ReadAllText(Path.Combine(live, "slot1.sav")));
            File.WriteAllText(Path.Combine(live, "slot1.sav"), "carried on on B");
        });
        await _a.PlayAsync(live => Assert.Equal("carried on on B", File.ReadAllText(Path.Combine(live, "slot1.sav"))));

        Assert.Equal(1, _added);
    }

    [Fact]
    public async Task A_zip_from_the_server_replaces_the_game_s_saves_whole_with_this_computer_s_kept()
    {
        await _a.PlayAsync(live =>
        {
            File.WriteAllText(Path.Combine(live, "slot1.sav"), "A's");
            File.WriteAllText(Path.Combine(live, "slot2.sav"), "a slot deleted elsewhere since");
        });
        _server.Put(Ana, Lighthouse, SyncedSaves.Autosave, "Lighthouse.zip", Zip(("Saves/slot1.sav", "played elsewhere")), SyncedSaves.Pc, zipped: true);

        await _a.PlayAsync(live =>
        {
            Assert.Equal(["slot1.sav"], Directory.GetFiles(live).Select(Path.GetFileName));
            Assert.Equal("played elsewhere", File.ReadAllText(Path.Combine(live, "slot1.sav")));
        });

        Assert.Contains(SaveBackups.List(_a.Backups, "windows", "Lighthouse.zip"), c => c.From == KeptFrom.Here);
    }

    [Fact]
    public async Task A_pass_leaves_the_server_s_save_for_the_launch_when_the_game_s_folders_hold_the_profile_s_saves()
    {
        await _a.PlayAsync(live => File.WriteAllText(Path.Combine(live, "slot1.sav"), "A's"));

        var report = await _b.Sync.PassAsync(null, Ct);

        Assert.Equal(0, report.Downloaded);
        Assert.Equal(SaveSyncState.ToFetch, (await _b.StatusAsync()).State);
        Assert.False(Directory.Exists(_b.Live));
        await _b.PlayAsync(live => Assert.Equal("A's", File.ReadAllText(Path.Combine(live, "slot1.sav"))));
    }

    [Fact]
    public async Task A_pass_adds_a_pc_game_with_saves_but_leaves_one_being_played_alone()
    {
        _a.WriteLive("slot1.sav", "played before R3");
        var game = await _a.GameAsync();

        using (_a.Sync.Playing(game.Key))
        {
            var during = await _a.Sync.PassAsync(null, Ct);
            Assert.Equal(0, during.Uploaded);
            Assert.Equal(0, _added);
        }

        var after = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal(1, after.Uploaded);
        Assert.Equal(1, _added);
        Assert.NotNull(OnServer());
    }

    [Fact]
    public async Task A_steam_game_s_saves_are_steam_s()
    {
        var status = await _a.Sync.StatusAsync(await _a.GameAsync("steam"), _a.Ana, Ct);

        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.Equal("Steam keeps its games' saves.", status.Why);
    }

    [Fact]
    public async Task A_pc_game_whose_saves_aren_t_known_doesn_t_sync_and_isn_t_added()
    {
        var game = await _a.GameAsync();
        await _a.Saves.SetSettingsAsync(game.Key, GameSaveSettings.None, Ct);

        var status = await _a.Sync.StatusAsync(game, _a.Ana, Ct);
        await _a.Sync.AfterGameAsync(game, _a.Ana, DateTimeOffset.UtcNow.AddMinutes(-5), TimeSpan.FromMinutes(5), Ct);

        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.NotNull(status.Why);
        Assert.Equal(0, _added);
    }

    [Fact]
    public void A_zip_for_a_pc_game_never_writes_outside_its_copy()
    {
        var folder = _dir.Combine("x");
        var save = SyncedSaves.PcGame("Lighthouse");

        Assert.Throws<SaveFileException>(() => SaveFiles.Write(folder, save, Zip(("../escaped.sav", "x"))));

        Assert.False(File.Exists(Path.Combine(folder, "escaped.sav")));
        Assert.False(Directory.Exists(Path.Combine(folder, "Lighthouse")));
    }

    /// <summary>A computer with Ana's profile, a Windows game whose saves are in its own folder, and a Steam game.</summary>
    private sealed class PcComputer : IDisposable
    {
        private readonly string _root;

        private PcComputer(string root, LibraryService library, PcSaves saves, RommSaveSync sync, string live)
        {
            _root = root;
            Library = library;
            Saves = saves;
            Sync = sync;
            Live = live;
        }

        public LibraryService Library { get; }

        public PcSaves Saves { get; }

        public RommSaveSync Sync { get; }

        /// <summary>The Windows game's own save folder.</summary>
        public string Live { get; }

        public Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        public string Backups => SaveBackups.Root(SaveRoot, "ana");

        private string SaveRoot => Path.Combine(_root, "data", "saves");

        public static async Task<PcComputer> OpenAsync(string root, FakeHttpHandler handler, Func<LibraryService, GameDetails, bool, Task<int?>> entry)
        {
            foreach (var game in (string[])[$"windows/Lighthouse{Extension}", $"steam/Valley{Extension}"])
            {
                var path = Path.Combine(root, "ROMs", game);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllText(path, "echo");
            }

            var library = await LibraryService.OpenAsync(Load(root), Path.Combine(root, "data"), null, Ct);
            await library.RescanAsync("windows", null, Ct);
            await library.RescanAsync("steam", null, Ct);
            await new RommAccounts(library, _ => null).SaveAsync(
                new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, PcSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);

            var home = Path.Combine(root, "home");
            var roots = new SaveRoots(home, Path.Combine(home, "AppData", "Roaming"), Path.Combine(home, "AppData", "Local"), Path.Combine(home, "Documents"),
                string.Empty, string.Empty, string.Empty, Path.Combine(home, ".local", "share"), Path.Combine(home, ".config"), "ana");
            var live = Path.Combine(roots.AppData, "Lighthouse", "Saves");
            var saves = new PcSaves(library, new SaveLocations(null, null, roots));
            foreach (var key in (GameKey[])[new("windows", $"lighthouse{Extension}"), new("steam", $"valley{Extension}")])
            {
                await saves.SetSettingsAsync(key, new GameSaveSettings([SavePaths.Placeholderise(live, folder: true, roots)], null, false), Ct);
            }

            var sync = new RommSaveSync(library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false))
            {
                PcSaves = saves,
                AddEntry = (game, add, _) => entry(library, game, add),
            };
            return new PcComputer(root, library, saves, sync, live);
        }

        public async Task<GameDetails> GameAsync(string system = "windows") =>
            (await Library.GetGameAsync(new GameKey(system, (system == "windows" ? "lighthouse" : "valley") + Extension), Ct))!;

        public async Task<GameSaveStatus> StatusAsync() => await Sync.StatusAsync(await GameAsync(), Ana, Ct);

        public void WriteLive(string name, string text)
        {
            Directory.CreateDirectory(Live);
            File.WriteAllText(Path.Combine(Live, name), text);
        }

        /// <summary>A launch of the Windows game as Ana, as <c>LaunchService</c> does it: made ready, pulled, put in place, played, copied back, pushed.</summary>
        public async Task PlayAsync(Action<string> play)
        {
            var game = await GameAsync();
            var profiles = Library.Config.Settings.Profiles;
            var (prepared, _) = await Saves.PrepareAsync(game, profiles, Ana, SaveRoot, Ct);
            var pulled = await Sync.BeforeLaunchAsync(game, Ana, Ct);
            Assert.Empty(pulled.Problems);
            var swap = await Saves.PutInPlaceAsync(prepared!);
            Directory.CreateDirectory(Live);
            play(Live);
            Assert.Null(await Saves.EndAsync(swap));
            var pushed = await Sync.AfterGameAsync(game, Ana, DateTimeOffset.UtcNow.AddMinutes(-5), TimeSpan.FromMinutes(5), Ct);
            Assert.Empty(pushed.Problems);
        }

        public void Dispose()
        {
            Sync.Dispose();
            Library.Dispose();
        }

        private static AppConfig Load(string root) =>
            new ConfigLoader().Load(new ConfigSources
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

                    [profiles.ben]
                    name = "Ben"
                    """),
            }).Config;
    }
}
