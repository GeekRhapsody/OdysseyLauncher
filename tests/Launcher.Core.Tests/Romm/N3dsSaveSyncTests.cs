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
/// 3DS saves end to end (R8; A5 RomM, "Save sync", azahar): one computer on RetroArch's Azahar core, the other on
/// standalone Azahar, against RomM's save sync as recorded, in memory. A save and its extdata carry on from one Azahar to
/// the other; the game's title id is RomM's, else its ROM's, else its session's or the server's save's, kept once known,
/// and RomM is told one it lacks with its save target. The core kept in Azahar's own folder syncs nothing, and says why.
/// </summary>
public sealed class N3dsSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_dddd0000dddd0000dddd0000dddd0000dddd0000dddd0000dddd0000dddd0000";
    private const int Ana = 9;
    private const int MahJongg = 60;
    private const int Moon = 61;
    private const int Archived = 62;
    private static readonly string Card = "sdmc/Nintendo 3DS/" + new string('0', 32) + "/" + new string('0', 32);
    private static readonly string MahJonggData = $"{Card}/title/00040000/0008b600/data";
    private static readonly string MahJonggExtdata = $"{Card}/extdata/00000000/000008B6";

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private Computer _core = null!;
    private Computer _standalone = null!;

    public N3dsSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _core = await Computer.OpenAsync(_dir.Combine("core"), _handler, core: true);
        _standalone = await Computer.OpenAsync(_dir.Combine("standalone"), _handler, core: false);
    }

    public ValueTask DisposeAsync()
    {
        _core.Dispose();
        _standalone.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    [Fact]
    public async Task A_save_and_its_extdata_carry_on_from_the_core_to_standalone_Azahar_and_back()
    {
        _core.Write($"Azahar/{MahJonggData}/00000001/main.dat", [1]);
        _core.Write($"Azahar/{MahJonggData}/00000001.metadata", [9]);
        _core.Write($"Azahar/{MahJonggExtdata}/user/town.dat", [2]);

        await _core.AfterGameAsync(MahJongg);
        var zip = _server.Current(Ana, MahJongg, SyncedSaves.Autosave)!;
        await _standalone.BeforeLaunchAsync(MahJongg);

        Assert.Equal(("000400000008B600.zip", "azahar", null), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator, zip.Core));
        Assert.Equal(
            ["00040000/0008b600/data/00000001.metadata", "00040000/0008b600/data/00000001/main.dat", "00040000/0008b600/extdata/user/town.dat"],
            Entries(zip.Bytes));
        Assert.Equal([1], _standalone.Read($"{MahJonggData}/00000001/main.dat"));
        Assert.Equal([2], _standalone.Read($"{MahJonggExtdata}/user/town.dat"));

        _standalone.Write($"{MahJonggData}/00000001/main.dat", [3]);
        await _standalone.AfterGameAsync(MahJongg);
        await _core.BeforeLaunchAsync(MahJongg);

        Assert.Equal([3], _core.Read($"Azahar/{MahJonggData}/00000001/main.dat"));
        Assert.Equal([2], _core.Read($"Azahar/{MahJonggExtdata}/user/town.dat"));
        Assert.Equal(SaveSyncState.UpToDate, (await _core.StatusAsync(MahJongg)).State);
    }

    [Fact]
    public async Task The_ROM_s_title_is_kept_and_told_to_RomM_with_its_save_target()
    {
        var sent = new List<(int, RommIdentity)>();
        _core.Sync.SendTitleId = (rom, identity, _) =>
        {
            sent.Add((rom, identity));
            return Task.CompletedTask;
        };
        _core.Write($"Azahar/{MahJonggData}/00000001/main.dat", [1]);

        await _core.AfterGameAsync(MahJongg);

        Assert.Equal(new GameTitleId("000400000008B600", GameTitleId.FromFile), await _core.TitleIdAsync(MahJongg));
        Assert.Equal([(MahJongg, new RommIdentity("000400000008B600", "00040000/0008b600", "folder-split"))], sent);
    }

    [Fact]
    public async Task RomM_s_title_wins_and_isn_t_told_again()
    {
        var sent = 0;
        _standalone.Sync.RommTitleId = (rom, _) => Task.FromResult<string?>(rom == Moon ? "0004000000033500" : null);
        _standalone.Sync.SendTitleId = (_, _, _) =>
        {
            sent++;
            return Task.CompletedTask;
        };
        _standalone.Write($"{Card}/title/00040000/00033500/data/00000001/moon.dat", [4]);

        await _standalone.AfterGameAsync(Moon);

        Assert.Equal(new GameTitleId("0004000000033500", GameTitleId.FromRomm), await _standalone.TitleIdAsync(Moon));
        Assert.Equal("0004000000033500.zip", SyncedSaves.WithoutTimeTag(_server.Current(Ana, Moon, SyncedSaves.Autosave)!.FileName));
        Assert.Equal(0, sent);
    }

    [Fact]
    public async Task A_game_whose_title_isn_t_known_says_so_until_its_session_teaches_it()
    {
        var before = await _standalone.StatusAsync(Archived);
        _standalone.Write($"{Card}/title/00040000/00077700/data/00000001/save.dat", [5]);

        await _standalone.AfterGameAsync(Archived);

        Assert.Equal(SaveSyncState.NotSynced, before.State);
        Assert.Contains("title id isn't known", before.Why, StringComparison.Ordinal);
        Assert.Equal(new GameTitleId("0004000000077700", GameTitleId.FromSession), await _standalone.TitleIdAsync(Archived));
        Assert.Equal(["00040000/00077700/data/00000001/save.dat"], Entries(_server.Current(Ana, Archived, SyncedSaves.Autosave)!.Bytes));
    }

    [Fact]
    public async Task The_server_s_save_names_the_title_of_a_game_whose_ROM_can_t_be_read()
    {
        _server.Put(Ana, Archived, SyncedSaves.Autosave, "0004000000077700.zip", Zip(("00040000/00077700/data/00000001/save.dat", [6])), "azahar", zipped: true);

        await _core.BeforeLaunchAsync(Archived);

        Assert.Equal(new GameTitleId("0004000000077700", GameTitleId.FromServerSave), await _core.TitleIdAsync(Archived));
        Assert.Equal([6], _core.Read($"Azahar/{Card}/title/00040000/00077700/data/00000001/save.dat"));
    }

    [Fact]
    public async Task The_core_kept_in_Azahar_s_own_folder_syncs_nothing_and_says_why()
    {
        _core.WriteRetroArch("retroarch-core-options.cfg", "citra_use_libretro_save_path = \"Azahar Default\"\n");
        _core.Write($"Azahar/{MahJonggData}/00000001/main.dat", [1]);

        var status = await _core.StatusAsync(MahJongg);
        await _core.AfterGameAsync(MahJongg);

        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.Contains("Azahar Default", status.Why, StringComparison.Ordinal);
        Assert.Null(_server.Current(Ana, MahJongg, SyncedSaves.Autosave));
    }

    [Fact]
    public async Task A_change_on_both_sides_is_asked_before_the_launch()
    {
        _core.Write($"Azahar/{MahJonggData}/00000001/main.dat", [1]);
        await _core.AfterGameAsync(MahJongg);
        await _standalone.BeforeLaunchAsync(MahJongg);
        _core.Write($"Azahar/{MahJonggData}/00000001/main.dat", [2]);
        await _core.AfterGameAsync(MahJongg);
        _standalone.Write($"{MahJonggData}/00000001/main.dat", [3]);

        var report = await _standalone.BeforeLaunchAsync(MahJongg);

        var conflict = Assert.Single(report.Conflicts);
        Assert.Equal("000400000008B600.zip", conflict.Name);
        Assert.Equal([3], _standalone.Read($"{MahJonggData}/00000001/main.dat"));
    }

    private static byte[] Zip(params (string Name, byte[] Bytes)[] files)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, content) in files)
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write(content);
            }
        }

        return bytes.ToArray();
    }

    private static string[] Entries(byte[] zip)
    {
        using var archive = new ZipArchive(new MemoryStream(zip));
        return [.. archive.Entries.Select(e => e.FullName).Order(StringComparer.Ordinal)];
    }

    private sealed class Computer : IDisposable
    {
        private static readonly (string Name, int Rom)[] Games = [("Mahjongg.zcci", MahJongg), ("Moon.cxi", Moon), ("Archived.7z", Archived)];

        private readonly string _root;

        private Computer(string root, FakeHttpHandler handler, LibraryService library)
        {
            _root = root;
            Library = library;
            Sync = new RommSaveSync(Library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false))
            {
                ApplicationData = Path.Combine(root, "appdata"),
                LocalApplicationData = Path.Combine(root, "localappdata"),
                HomeDir = root,
            };
        }

        public LibraryService Library { get; }

        public RommSaveSync Sync { get; }

        public Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler, bool core)
        {
            var roms = new Dictionary<string, byte[]>
            {
                ["Mahjongg.zcci"] = N3dsRoms.Z3ds(N3dsRoms.Ncsd(0x000400000008B600), "NCSD"),
                ["Moon.cxi"] = "not a rom"u8.ToArray(),
                ["Archived.7z"] = "7z"u8.ToArray(),
            };
            foreach (var (rom, bytes) in roms)
            {
                var path = Path.Combine(root, "ROMs", "n3ds", rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, bytes);
            }

            // RetroArch portable, its config beside its program, so nothing reads this machine's own.
            Directory.CreateDirectory(Path.Combine(root, "retroarch"));
            File.WriteAllText(Path.Combine(root, "retroarch", "retroarch.cfg"), "config_save_on_exit = \"false\"\n");

            var library = await LibraryService.OpenAsync(Load(root, core), Path.Combine(root, "data"), null, Ct);
            await library.RescanAsync("n3ds", null, Ct);
            foreach (var (name, rom) in Games)
            {
                await library.SetRommLinkAsync(new GameKey("n3ds", name.ToLowerInvariant()), Server, rom, Ct);
            }

            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, N3dsSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            return new Computer(root, handler, library);
        }

        private string SavePath(string relative) => Path.Combine(_root, "data", "saves", "ana", "n3ds", relative);

        public void Write(string relative, byte[] bytes)
        {
            var path = SavePath(relative);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllBytes(path, bytes);
        }

        public byte[] Read(string relative) => File.ReadAllBytes(SavePath(relative));

        public void WriteRetroArch(string name, string text) => File.WriteAllText(Path.Combine(_root, "retroarch", name), text);

        public async Task<GameDetails> GameAsync(int rom)
        {
            var name = Games.Single(g => g.Rom == rom).Name;
            return (await Library.GetGameAsync(new GameKey("n3ds", name.ToLowerInvariant()), Ct))!;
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
                    [systems.n3ds]
                    emulator = "{(core ? "retroarch-azahar" : "azahar")}"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.azahar]
                    name = "Azahar"
                    executable = '{Path.Combine(root, "azahar", "azahar.exe")}'
                    args = ["{"{rom}"}"]
                    saves = "azahar"

                    [emulators.retroarch-azahar]
                    name = "RetroArch: Azahar"
                    executable = '{Path.Combine(root, "retroarch", "retroarch.exe")}'
                    core = '{Path.Combine(root, "retroarch", "cores", "azahar_libretro.dll")}'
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
