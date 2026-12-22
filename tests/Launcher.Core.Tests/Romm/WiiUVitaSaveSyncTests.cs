using System.IO.Compression;
using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.Launching;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// Wii U and Vita saves end to end (R11; A5 RomM, "Save sync", cemu and vita3k): two computers whose Cemu accounts and
/// Vita3K users differ, against RomM's save sync as recorded, in memory. A save goes into each computer's own account's
/// or user's folder; a game's id is RomM's, else its file's, else its session's or the server's save's, kept once known,
/// and RomM is told one it lacks.
/// </summary>
public sealed class WiiUVitaSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_eeee0000eeee0000eeee0000eeee0000eeee0000eeee0000eeee0000eeee0000";
    private const int Ana = 9;
    private const int EightBit = 70;
    private const int Disc = 71;
    private const int Tearaway = 72;
    private const string Saves = "mlc01/usr/save/00050000";

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private Computer _a = null!;
    private Computer _b = null!;

    public WiiUVitaSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await Computer.OpenAsync(_dir.Combine("a"), _handler, account: "80000001", user: "00");
        _b = await Computer.OpenAsync(_dir.Combine("b"), _handler, account: "80000004", user: "03");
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
    public async Task A_Wii_U_save_carries_on_under_the_other_computer_s_account_and_back()
    {
        _a.Write("wiiu", $"{Saves}/101f2800/user/80000001/save.bin", [1]);
        _a.Write("wiiu", $"{Saves}/101f2800/user/common/shared.bin", [2]);
        _a.Write("wiiu", $"{Saves}/101f2800/meta/saveinfo.xml", [9]);

        await _a.AfterGameAsync(EightBit);
        var zip = _server.Current(Ana, EightBit, SyncedSaves.Autosave)!;
        await _b.BeforeLaunchAsync(EightBit);

        Assert.Equal(("00050000101F2800.zip", "cemu", null), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator, zip.Core));
        Assert.Equal(["101f2800/user/account/save.bin", "101f2800/user/common/shared.bin"], Entries(zip.Bytes));
        Assert.Equal([1], _b.Read("wiiu", $"{Saves}/101f2800/user/80000004/save.bin"));
        Assert.Equal([2], _b.Read("wiiu", $"{Saves}/101f2800/user/common/shared.bin"));

        _b.Write("wiiu", $"{Saves}/101f2800/user/80000004/save.bin", [3]);
        await _b.AfterGameAsync(EightBit);
        await _a.BeforeLaunchAsync(EightBit);

        Assert.Equal([3], _a.Read("wiiu", $"{Saves}/101f2800/user/80000001/save.bin"));
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync(EightBit)).State);
    }

    [Fact]
    public async Task A_Vita_save_goes_to_the_title_its_details_name_and_the_other_computer_s_user()
    {
        _a.Write("psvita", "ux0/user/00/savedata/PCSF00214/sce_sys/safemem.dat", [4]);
        _a.Write("psvita", "ux0/user/00/savedata/PCSF00476/other.bin", [8]);

        await _a.AfterGameAsync(Tearaway);
        await _b.BeforeLaunchAsync(Tearaway);

        var zip = _server.Current(Ana, Tearaway, SyncedSaves.Autosave)!;
        Assert.Equal(("PCSF00214.zip", "vita3k"), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator));
        Assert.Equal(["PCSF00214/sce_sys/safemem.dat"], Entries(zip.Bytes));
        Assert.Equal([4], _b.Read("psvita", "ux0/user/03/savedata/PCSF00214/sce_sys/safemem.dat"));
    }

    [Fact]
    public async Task RomM_is_told_the_ids_it_lacks_and_never_its_own_again()
    {
        var sent = _a.Sent();
        _a.Write("wiiu", $"{Saves}/101f2800/user/80000001/save.bin", [1]);
        _a.Write("psvita", "ux0/user/00/savedata/PCSF00214/data.bin", [4]);

        await _a.AfterGameAsync(EightBit);
        await _a.AfterGameAsync(Tearaway);
        _a.Sync.RommTitleId = (_, _) => Task.FromResult<string?>("PCSF00476");
        _a.Sync.RommSaveTarget = (_, _) => Task.FromResult<string?>("PCSF00214");
        await _a.AfterGameAsync(Tearaway);

        Assert.Equal(
            [(EightBit, new RommIdentity("101F2800", "00050000/101f2800", "folder-split")), (Tearaway, new RommIdentity("PCSF00476", "PCSF00214", "folder-exact"))],
            sent);
        Assert.Equal("PCSF00214", (await _a.TitleIdAsync(Tearaway))!.TitleId);
    }

    [Fact]
    public async Task RomM_is_told_a_played_game_s_id_though_its_saves_don_t_sync()
    {
        var sent = _a.Sent();
        await _a.UnlinkAsync();
        _a.Write("wiiu", $"{Saves}/10116100/user/80000001/st/game", [5]);

        var report = await _a.AfterGameAsync(EightBit);
        await _a.AfterGameAsync(Tearaway);
        await _a.AfterGameAsync(Disc);

        Assert.True(report.NothingToSync);
        Assert.Empty(_server.Saves);
        Assert.Equal(
            [
                (EightBit, new RommIdentity("101F2800", "00050000/101f2800", "folder-split")), (Tearaway, new RommIdentity("PCSF00476", "PCSF00214", "folder-exact")),
                (Disc, new RommIdentity("10116100", "00050000/10116100", "folder-split")),
            ],
            sent);
    }

    [Fact]
    public async Task A_game_RomM_has_an_id_for_isn_t_told_and_nothing_is_while_it_s_offline()
    {
        var sent = _a.Sent();
        _a.Sync.RommTitleId = (_, _) => Task.FromResult<string?>("PCSF00476");
        await _a.TellIdAsync(Tearaway);

        _a.Sync.RommTitleId = null;
        _a.Sync.ServerState = () => RommState.Offline;
        await _a.TellIdAsync(Tearaway);

        Assert.Empty(sent);
    }

    [Fact]
    public async Task A_Vita_game_whose_details_can_t_be_read_still_gives_RomM_the_id_in_its_name()
    {
        var sent = _a.Sent();
        File.WriteAllBytes((await _a.GameAsync(Tearaway)).RomPath, new byte[8192]);

        await _a.TellIdAsync(Tearaway);

        Assert.Equal([(Tearaway, new RommIdentity("PCSF00476"))], sent);
    }

    [Fact]
    public async Task RomM_s_save_target_wins_over_the_one_kept()
    {
        await _a.StatusAsync(Tearaway);
        _a.Sync.RommTitleId = (_, _) => Task.FromResult<string?>("PCSF00476");
        _a.Sync.RommSaveTarget = (_, _) => Task.FromResult<string?>("PCSF00999");

        await _a.StatusAsync(Tearaway);

        Assert.Equal(new GameTitleId("PCSF00999", GameTitleId.FromRomm), await _a.TitleIdAsync(Tearaway));
    }

    [Fact]
    public async Task An_encrypted_disc_says_so_until_its_session_teaches_it_and_RomM_is_told()
    {
        var sent = _a.Sent();
        var before = await _a.StatusAsync(Disc);
        _a.Write("wiiu", $"{Saves}/10116100/user/80000001/st/game", [5]);

        await _a.AfterGameAsync(Disc);

        Assert.Equal(SaveSyncState.NotSynced, before.State);
        Assert.Contains("title id isn't known", before.Why, StringComparison.Ordinal);
        Assert.Equal(new GameTitleId("00050000/10116100", GameTitleId.FromSession), await _a.TitleIdAsync(Disc));
        Assert.Equal(["10116100/user/account/st/game"], Entries(_server.Current(Ana, Disc, SyncedSaves.Autosave)!.Bytes));
        Assert.Equal([(Disc, new RommIdentity("10116100", "00050000/10116100", "folder-split"))], sent);
    }

    [Fact]
    public async Task The_server_s_save_names_an_encrypted_disc_s_title()
    {
        _server.Put(Ana, Disc, SyncedSaves.Autosave, "0005000010116100.zip", Zip(("10116100/user/account/st/game", [6]), ("10116100/meta/meta.xml", [7])), "cemu", zipped: true);

        await _b.BeforeLaunchAsync(Disc);
        var again = await _b.BeforeLaunchAsync(Disc);

        Assert.Equal(new GameTitleId("00050000/10116100", GameTitleId.FromServerSave), await _b.TitleIdAsync(Disc));
        Assert.Equal([6], _b.Read("wiiu", $"{Saves}/10116100/user/80000004/st/game"));
        Assert.False(_b.Has("wiiu", $"{Saves}/10116100/meta/meta.xml"));
        Assert.Equal((0, 0), (again.Downloaded, again.Conflicts.Count));
    }

    [Fact]
    public async Task A_change_on_both_sides_is_asked_before_the_launch()
    {
        _a.Write("psvita", "ux0/user/00/savedata/PCSF00214/data.bin", [1]);
        await _a.AfterGameAsync(Tearaway);
        await _b.BeforeLaunchAsync(Tearaway);
        _a.Write("psvita", "ux0/user/00/savedata/PCSF00214/data.bin", [2, 2]);
        await _a.AfterGameAsync(Tearaway);
        _b.Write("psvita", "ux0/user/03/savedata/PCSF00214/data.bin", [3, 3, 3]);

        var report = await _b.BeforeLaunchAsync(Tearaway);

        Assert.Equal("PCSF00214.zip", Assert.Single(report.Conflicts).Name);
        Assert.Equal([3, 3, 3], _b.Read("psvita", "ux0/user/03/savedata/PCSF00214/data.bin"));
    }

    [Fact]
    public async Task Vita3K_in_portable_mode_syncs_nothing_and_says_why()
    {
        _a.MakePortable();

        var status = await _a.StatusAsync(Tearaway);

        Assert.Equal(SaveSyncState.NotSynced, status.State);
        Assert.Contains("portable mode", status.Why, StringComparison.Ordinal);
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
        private static readonly (string System, string Name, int Rom)[] Games =
            [("wiiu", "8Bit Hero.wua", EightBit), ("wiiu", "Xenoblade.wux", Disc), ("psvita", "Tearaway [PCSF00476].vpk", Tearaway)];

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

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler, string account, string user)
        {
            var roms = new Dictionary<string, byte[]>
            {
                ["wiiu/8Bit Hero.wua"] = WiiUArchives.Wua("00050000101f2800_v0"),
                ["wiiu/Xenoblade.wux"] = "WUX0"u8.ToArray(),
                ["psvita/Tearaway [PCSF00476].vpk"] = TitleIdWiiUVitaTests.VitaPackage(("INSTALL_DIR_SAVEDATA", "PCSF00214"), ("TITLE_ID", "PCSF00476")),
            };
            foreach (var (rom, bytes) in roms)
            {
                var path = Path.Combine(root, "ROMs", rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, bytes);
            }

            var library = await LibraryService.OpenAsync(Load(root), Path.Combine(root, "data"), null, Ct);
            foreach (var system in (string[])["wiiu", "psvita"])
            {
                await library.RescanAsync(system, null, Ct);
            }

            foreach (var (system, name, rom) in Games)
            {
                await library.SetRommLinkAsync(new GameKey(system, name.ToLowerInvariant()), Server, rom, Ct);
            }

            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, WiiUVitaSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            var computer = new Computer(root, handler, library);
            computer.Write("wiiu", $"mlc01/usr/save/system/act/{account}/account.dat", [0]);
            computer.Write("psvita", $"ux0/user/{user}/user.xml", [0]);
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

        public byte[] Read(string system, string relative) => File.ReadAllBytes(SavePath(system, relative));

        public bool Has(string system, string relative) => File.Exists(SavePath(system, relative));

        public void MakePortable() => Directory.CreateDirectory(Path.Combine(_root, "vita3k", "portable"));

        public async Task<GameDetails> GameAsync(int rom)
        {
            var (system, name, _) = Games.Single(g => g.Rom == rom);
            return (await Library.GetGameAsync(new GameKey(system, name.ToLowerInvariant()), Ct))!;
        }

        public async Task<GameTitleId?> TitleIdAsync(int rom) => await Library.GetTitleIdAsync((await GameAsync(rom)).Key, Ct);

        public async Task<SaveSyncReport> BeforeLaunchAsync(int rom) => await Sync.BeforeLaunchAsync(await GameAsync(rom), Ana, Ct);

        public async Task<SaveSyncReport> AfterGameAsync(int rom) => await Sync.AfterGameAsync(await GameAsync(rom), Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.Zero, Ct);

        public async Task TellIdAsync(int rom) => await Sync.TellIdAsync(await GameAsync(rom), Ana, DateTimeOffset.UtcNow.AddHours(-1), Ct);

        public async Task UnlinkAsync() => await Library.WriteAsync(c =>
        {
            RommSaveStore.DeleteAccount(c, "ana");
            return true;
        }, Ct);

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
                    [systems.wiiu]
                    emulator = "cemu"

                    [systems.psvita]
                    emulator = "vita3k"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.cemu]
                    name = "Cemu"
                    executable = '{Path.Combine(root, "cemu", "Cemu.exe")}'
                    args = ["{"{rom}"}"]
                    saves = "cemu"

                    [emulators.vita3k]
                    name = "Vita3K"
                    executable = '{Path.Combine(root, "vita3k", "Vita3K.exe")}'
                    args = ["{"{title_id}"}"]
                    saves = "vita3k"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
