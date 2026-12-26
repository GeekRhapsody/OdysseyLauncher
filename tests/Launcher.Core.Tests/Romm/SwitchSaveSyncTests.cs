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
/// Switch saves end to end (A5 RomM, "Save sync", eden, and "Title ids"): two computers, each with its own Eden user,
/// against RomM's save sync as recorded, in memory. A save travels as its title folder's zip and lands in each
/// computer's own user's folder; the title id is kept once known, and RomM told it when it has none.
/// </summary>
public sealed class SwitchSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000";
    private const int Ana = 9;
    private const int Tagged = 11;
    private const int Untagged = 12;
    private const string MoonGarden = "0100ABCD12340000";
    private const string StarField = "04001234ABCD0000";

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private Computer _a = null!;
    private Computer _b = null!;

    public SwitchSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await Computer.OpenAsync(_dir.Combine("a"), _handler, (0x1111111111111111UL, 0xAAAAAAAAAAAAAAAAUL));
        _b = await Computer.OpenAsync(_dir.Combine("b"), _handler, (0x2222222222222222UL, 0xBBBBBBBBBBBBBBBBUL));
    }

    public ValueTask DisposeAsync()
    {
        _a.Dispose();
        _b.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    [Fact]
    public async Task A_save_goes_up_as_its_title_folder_s_zip_and_comes_down_into_the_other_computer_s_user()
    {
        _a.WriteTitle(MoonGarden, "data_008_0000.bin", "day 12");
        _a.WriteTitle(MoonGarden, "meta/index.bin", "index");

        await _a.AfterGameAsync(Tagged);
        var zip = _server.Current(Ana, Tagged, "autosave")!;
        await _b.BeforeLaunchAsync(Tagged);

        Assert.Equal(("0100ABCD12340000.zip", "eden", null), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator, zip.Core));
        using (var archive = new ZipArchive(new MemoryStream(zip.Bytes)))
        {
            Assert.Equal(["0100ABCD12340000/data_008_0000.bin", "0100ABCD12340000/meta/index.bin"], archive.Entries.Select(e => e.FullName).Order(StringComparer.Ordinal));
        }

        Assert.Equal("day 12", File.ReadAllText(_b.TitlePath(MoonGarden, "data_008_0000.bin")));
        Assert.Equal(SaveSyncState.UpToDate, (await _b.StatusAsync(Tagged)).State);
        Assert.Equal(new GameTitleId(MoonGarden, GameTitleId.FromName), await _a.TitleIdAsync(Tagged));
    }

    [Fact]
    public async Task A_save_from_the_server_replaces_the_title_folder_whole()
    {
        _a.WriteTitle(MoonGarden, "data_008_0000.bin", "day 12");
        await _a.AfterGameAsync(Tagged);
        _b.WriteTitle(MoonGarden, "data_009_0000.bin", "stale");

        await _b.Sync.ResolveAsync(await _b.GameAsync(Tagged), _b.Ana, SaveSide.Server, Ct);

        Assert.True(File.Exists(_b.TitlePath(MoonGarden, "data_008_0000.bin")));
        Assert.False(File.Exists(_b.TitlePath(MoonGarden, "data_009_0000.bin")));
        var userFolder = Path.GetDirectoryName(Path.GetDirectoryName(_b.TitlePath(MoonGarden, "x")))!;
        Assert.Equal([MoonGarden], Directory.GetDirectories(userFolder).Select(Path.GetFileName));
    }

    [Theory]
    [InlineData("eden-emu")]
    [InlineData("citron-emu")]
    [InlineData("ryujinx-emu")]
    public async Task Batocera_s_save_comes_down_whichever_emulator_wrote_it_and_goes_back_up(string emulator)
    {
        using var zip = new MemoryStream();
        using (var archive = new ZipArchive(zip, ZipArchiveMode.Create, leaveOpen: true))
        {
            using var writer = new StreamWriter(archive.CreateEntry($"{MoonGarden}/data.bin").Open());
            writer.Write("from Batocera");
        }

        _server.Put(Ana, Tagged, "autosave", MoonGarden + ".zip", zip.ToArray(), emulator, zipped: true, core: emulator);

        var pull = await _a.BeforeLaunchAsync(Tagged);
        Assert.Equal((1, 0), (pull.Downloaded, pull.Problems.Count));
        Assert.Equal("from Batocera", File.ReadAllText(_a.TitlePath(MoonGarden, "data.bin")));
        _a.WriteTitle(MoonGarden, "data.bin", "further on");
        var push = await _a.AfterGameAsync(Tagged);

        Assert.Equal((1, 0), (push.Uploaded, push.Problems.Count));
        Assert.Equal(0, (await _a.BeforeLaunchAsync(Tagged)).Downloaded);
    }

    [Fact]
    public async Task An_untagged_game_s_id_is_read_from_its_file_with_the_user_s_keys_and_told_to_RomM()
    {
        _a.WriteKeys();
        var sent = new List<(int, string)>();
        _a.Sync.SendTitleId = (rom, id, _) =>
        {
            sent.Add((rom, id.TitleId));
            return Task.CompletedTask;
        };
        _a.WriteTitle(StarField, "data.bin", "a");

        await _a.AfterGameAsync(Untagged);

        Assert.Equal("04001234ABCD0000.zip", SyncedSaves.WithoutTimeTag(_server.Current(Ana, Untagged, "autosave")!.FileName));
        Assert.Equal(new GameTitleId(StarField, GameTitleId.FromFile), await _a.TitleIdAsync(Untagged));
        Assert.Equal([(Untagged, StarField)], sent);
        Assert.Contains(_a.Log.Lines, l => l.Contains(StarField, StringComparison.Ordinal));
        Assert.DoesNotContain(_a.Log.Lines, l => l.Contains(Convert.ToHexString(SwitchPackages.Key), StringComparison.OrdinalIgnoreCase));
    }

    [Fact]
    public async Task RomM_s_own_title_id_wins_and_isn_t_told_again()
    {
        var sent = 0;
        _a.Sync.RommTitleId = (rom, _) => Task.FromResult<string?>(rom == Tagged ? "0100ABCD12350000" : null);
        _a.Sync.SendTitleId = (_, _, _) =>
        {
            sent++;
            return Task.CompletedTask;
        };
        _a.WriteTitle("0100ABCD12350000", "data.bin", "a");

        await _a.AfterGameAsync(Tagged);

        Assert.Equal(new GameTitleId("0100ABCD12350000", GameTitleId.FromRomm), await _a.TitleIdAsync(Tagged));
        Assert.Equal("0100ABCD12350000.zip", SyncedSaves.WithoutTimeTag(_server.Current(Ana, Tagged, "autosave")!.FileName));
        Assert.Equal(0, sent);
    }

    [Fact]
    public async Task Without_keys_an_untagged_game_s_id_is_learned_from_the_folder_its_session_wrote()
    {
        Assert.Equal(SaveSyncState.NoSave, (await _a.StatusAsync(Untagged)).State);
        _a.WriteTitle(StarField, "data.bin", "a");

        await _a.AfterGameAsync(Untagged);

        Assert.Equal(new GameTitleId(StarField, GameTitleId.FromSession), await _a.TitleIdAsync(Untagged));
        Assert.Equal("04001234ABCD0000.zip", SyncedSaves.WithoutTimeTag(_server.Current(Ana, Untagged, "autosave")!.FileName));
    }

    [Fact]
    public async Task An_untagged_game_never_played_here_takes_its_id_from_the_server_s_save()
    {
        _a.WriteTitle(StarField, "data.bin", "from a");
        await _a.AfterGameAsync(Untagged);

        await _b.BeforeLaunchAsync(Untagged);

        Assert.Equal("from a", File.ReadAllText(_b.TitlePath(StarField, "data.bin")));
        Assert.Equal(new GameTitleId(StarField, GameTitleId.FromServerSave), await _b.TitleIdAsync(Untagged));
    }

    [Fact]
    public async Task A_profile_whose_NAND_has_no_Eden_user_says_so()
    {
        File.Delete(_a.ProfilesFile);

        var status = await _a.StatusAsync(Tagged);

        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.Contains("no user", status.Why, StringComparison.Ordinal);
    }

    private sealed class Computer : IDisposable
    {
        private readonly string _root;
        private readonly string _user;

        private Computer(string root, FakeHttpHandler handler, LibraryService library, string user)
        {
            _root = root;
            _user = user;
            Library = library;
            Sync = new RommSaveSync(Library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false), log: Log)
            {
                ApplicationData = Path.Combine(root, "appdata"),
                LocalApplicationData = Path.Combine(root, "localappdata"),
                HomeDir = root,
            };
        }

        public LibraryService Library { get; }

        public RommSaveSync Sync { get; }

        public ListLog Log { get; } = new();

        public Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        private string Nand => Path.Combine(_root, "data", "saves", "ana", "switch", "nand");

        public string ProfilesFile => Path.Combine(Nand, "system", "save", "8000000000000010", "su", "avators", "profiles.dat");

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler, (ulong Low, ulong High) user)
        {
            var starField = SwitchPackages.Nsp(("3333.nca", SwitchPackages.NcaHeader(0x04001234ABCD0000UL)));
            foreach (var (rom, bytes) in (IEnumerable<(string, byte[])>)[("switch/Moon Garden [0100ABCD12340000].nsp", "rom"u8.ToArray()), ("switch/Star Field.nsp", starField)])
            {
                var path = Path.Combine(root, "ROMs", rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, bytes);
            }

            // Eden, portable: its config and keys are in the user folder beside it.
            Directory.CreateDirectory(Path.Combine(root, "eden", "user", "config"));
            File.WriteAllText(Path.Combine(root, "eden", "eden.exe"), "exe");
            var library = await LibraryService.OpenAsync(Load(root), Path.Combine(root, "data"), null, Ct);
            await library.RescanAsync("switch", null, Ct);
            await library.SetRommLinkAsync(new GameKey("switch", "moon garden [0100abcd12340000].nsp"), Server, Tagged, Ct);
            await library.SetRommLinkAsync(new GameKey("switch", "star field.nsp"), Server, Untagged, Ct);
            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, SwitchSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            var nand = Path.Combine(root, "data", "saves", "ana", "switch", "nand");
            EdenSavesTests.WriteProfiles(nand, user);
            return new Computer(root, handler, library, $"{user.High:X16}{user.Low:X16}");
        }

        public void WriteKeys()
        {
            var keys = Path.Combine(_root, "eden", "user", "keys", "prod.keys");
            Directory.CreateDirectory(Path.GetDirectoryName(keys)!);
            File.WriteAllText(keys, SwitchPackages.KeysFile());
        }

        public string TitlePath(string title, string name) => Path.Combine(Nand, "user", "save", "0000000000000000", _user, title, name);

        public void WriteTitle(string title, string name, string content)
        {
            var path = TitlePath(title, name);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllText(path, content);
        }

        public async Task<GameDetails> GameAsync(int rom) =>
            (await Library.GetGameAsync(new GameKey("switch", rom == Tagged ? "moon garden [0100abcd12340000].nsp" : "star field.nsp"), Ct))!;

        public async Task<GameTitleId?> TitleIdAsync(int rom) => await Library.GetTitleIdAsync((await GameAsync(rom)).Key, Ct);

        public async Task<SaveSyncReport> BeforeLaunchAsync(int rom) => await Sync.BeforeLaunchAsync(await GameAsync(rom), Ana, Ct);

        public async Task<SaveSyncReport> AfterGameAsync(int rom) => await Sync.AfterGameAsync(await GameAsync(rom), Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.Zero, Ct);

        public async Task<GameSaveStatus> StatusAsync(int rom) => await Sync.StatusAsync(await GameAsync(rom), Ana, Ct);

        public void Dispose()
        {
            Sync.Dispose();
            Library.Dispose();
        }

        private static AppConfig Load(string root)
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
                    [systems.switch]
                    emulator = "eden"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.eden]
                    name = "Eden"
                    executable = '{Path.Combine(root, "eden", "eden.exe")}'
                    args = ["{"{rom}"}"]
                    saves = "eden"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
