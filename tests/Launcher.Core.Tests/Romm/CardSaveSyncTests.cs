using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.Launching;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>Dreamcast and PS2 games' own memory cards end to end (R12): two computers and Batocera against RomM's save sync in memory.</summary>
public sealed class CardSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_ffff0000ffff0000ffff0000ffff0000ffff0000ffff0000ffff0000ffff0000";
    private const int Ana = 9;
    private const int Disc = 90;
    private const int Unknown = 91;
    private const int Ps2 = 92;
    private const string Vmu = "T-8111N.A1.bin";

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private Computer _a = null!;
    private Computer _b = null!;

    public CardSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
        var channels = new FakeRommStates(_handler, _server);
        foreach (var rom in (int[])[Disc, Unknown, Ps2])
        {
            channels.RomOf[rom + 1000] = rom;
        }
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await Computer.OpenAsync(_dir.Combine("a"), _handler);
        _b = await Computer.OpenAsync(_dir.Combine("b"), _handler);
        _a.Sync.SyncFile = _b.Sync.SyncFile = (rom, _) => Task.FromResult<int?>(rom + 1000); // Their channels say which core wrote a save.
    }

    public ValueTask DisposeAsync()
    {
        _a.Dispose();
        _b.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private static byte[] Card(string name) => MadeUpSaves.Card(name);

    [Fact]
    public async Task A_Dreamcast_save_carries_on_from_one_computer_to_the_other_and_back()
    {
        _a.Write("dreamcast", Vmu, Card("dreamcast-1.bin"));

        await _a.AfterGameAsync(Disc);
        var sent = _server.Current(Ana, Disc, SyncedSaves.Autosave)!;
        await _b.BeforeLaunchAsync(Disc);
        Assert.Equal(("vmu_A1.bin", "libretro", "flycast"), (SyncedSaves.WithoutTimeTag(sent.FileName), sent.Emulator, sent.Core));
        Assert.True(_b.Has("dreamcast", Vmu));
        Assert.Equal(0, (await _b.AfterGameAsync(Disc)).Uploaded);

        _b.Write("dreamcast", Vmu, Card("dreamcast-2.bin"));
        await _b.AfterGameAsync(Disc);
        await _a.BeforeLaunchAsync(Disc);

        var pass = await _a.Sync.PassAsync(null, Ct);
        Assert.Equal((0, 0, 0), (pass.Uploaded, pass.Downloaded, pass.Problems.Count));
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync(Disc)).State);
        Assert.Equal(new GameTitleId("T-8111N", GameTitleId.FromFile), await _a.TitleIdAsync(Disc));
    }

    [Fact]
    public async Task The_blank_cards_a_Dreamcast_game_starts_with_don_t_replace_the_server_s_save()
    {
        _a.Write("dreamcast", Vmu, Card("dreamcast-1.bin"));
        await _a.AfterGameAsync(Disc);

        // Its first launch here was without the server.
        _b.Write("dreamcast", Vmu, Card("dreamcast-empty.bin"));
        var after = await _b.AfterGameAsync(Disc);

        Assert.Equal((0, 1, 0), (after.Uploaded, after.Downloaded, after.Problems.Count));
        Assert.Equal(SigilHash(_a), SigilHash(_b));

        static string? SigilHash(Computer c) => SigilSaves.Collect(c.Folder("dreamcast"), SigilSaves.Save(SigilSaves.Game("dreamcast", "flycast", "Crazy Taxi.cdi")! with { SaveId = "T-8111N" }))?.Identity;
    }

    [Theory]
    [InlineData("libretro", "flycast")]
    [InlineData("flycast", null)]
    public async Task Batocera_s_Dreamcast_save_comes_down_from_either_Flycast(string emulator, string? core)
    {
        _server.Heads[(Ana, Disc, "autosave")] = new(_server.Put(Ana, Disc, "autosave", "vmu_A1.bin", Card("dreamcast-1.bin"), emulator, core: core));

        Assert.Equal((1, 0), await DownAsync(_a, Disc));
        Assert.True(_a.Has("dreamcast", Vmu));
    }

    [Fact]
    public async Task A_disc_whose_number_can_t_be_read_takes_Flycast_s_from_its_first_session()
    {
        var before = await _a.StatusAsync(Unknown);
        _a.Write("dreamcast", "HB-1.A1.bin", Card("dreamcast-1.bin"));

        var after = await _a.AfterGameAsync(Unknown);

        Assert.Contains("product number", before.Why, StringComparison.Ordinal);
        Assert.Equal((1, new GameTitleId("HB-1", GameTitleId.FromSession)), (after.Uploaded, await _a.TitleIdAsync(Unknown)));
    }

    [Theory]
    [InlineData("ps2-empty.ps2")]
    [InlineData(null)]
    public async Task The_blank_card_a_PS2_game_starts_with_doesn_t_replace_the_server_s_save(string? card)
    {
        _a.Write("ps2", "Okami.ps2", Card("ps2-1.ps2"));
        await _a.AfterGameAsync(Ps2);

        _b.Write("ps2", "Okami.ps2", card is null ? MadeUpSaves.Fill(8650752, 0xFF) : Card(card));
        var after = await _b.AfterGameAsync(Ps2);

        Assert.Equal((0, 1), (after.Uploaded, after.Downloaded));
        Assert.Equal(Card("ps2-1.ps2"), _b.Read("ps2", "Okami.ps2"));
        Assert.Equal(Card("ps2-1.ps2"), _server.Current(Ana, Ps2, SyncedSaves.Autosave)!.Bytes);
    }

    [Theory]
    [InlineData("pcsx2", "pcsx2")]
    [InlineData("libretro", "pcsx2")]
    public async Task Batocera_s_PS2_card_comes_down_from_either_PCSX2(string emulator, string core)
    {
        _server.Heads[(Ana, Ps2, "autosave")] = new(_server.Put(Ana, Ps2, "autosave", "Okami.ps2", Card("ps2-1.ps2"), emulator, core: core));

        Assert.Equal((1, 0), await DownAsync(_a, Ps2));
        Assert.Equal(Card("ps2-1.ps2"), _a.Read("ps2", "Okami.ps2"));
    }

    private static async Task<(int Downloaded, int Problems)> DownAsync(Computer computer, int rom)
    {
        var pull = await computer.BeforeLaunchAsync(rom);
        return (pull.Downloaded, pull.Problems.Count);
    }

    private sealed class Computer : IDisposable
    {
        private static readonly (string System, string Name, int Rom)[] Games =
            [("dreamcast", "Crazy Taxi.cdi", Disc), ("dreamcast", "Homebrew.cdi", Unknown), ("ps2", "Okami.iso", Ps2)];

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

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler)
        {
            var roms = Games.ToDictionary(g => $"{g.System}/{g.Name}", g => g.Rom == Disc ? MadeUpSaves.DreamcastDisc("T-8111N") : "rom"u8.ToArray());
            foreach (var (rom, bytes) in roms)
            {
                var path = Path.Combine(root, "ROMs", rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllBytes(path, bytes);
            }

            var library = await LibraryService.OpenAsync(Load(root), Path.Combine(root, "data"), null, Ct);
            foreach (var system in (string[])["dreamcast", "ps2"])
            {
                await library.RescanAsync(system, null, Ct);
            }

            foreach (var (system, name, rom) in Games)
            {
                await library.SetRommLinkAsync(new GameKey(system, name.ToLowerInvariant()), Server, rom, Ct);
            }

            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, CardSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            var computer = new Computer(root, handler, library);
            return computer;
        }

        public string Folder(string system) => Path.Combine(_root, "data", "saves", "ana", system);

        private string SavePath(string system, string relative) => Path.Combine(_root, "data", "saves", "ana", system, relative);

        public void Write(string system, string relative, byte[] bytes)
        {
            var path = SavePath(system, relative);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllBytes(path, bytes);
        }

        public byte[] Read(string system, string relative) => File.ReadAllBytes(SavePath(system, relative));

        public bool Has(string system, string relative) => File.Exists(SavePath(system, relative));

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
                    [systems.dreamcast]
                    emulator = "flycast"

                    [systems.ps2]
                    emulator = "pcsx2"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.flycast]
                    name = "RetroArch: Flycast"
                    executable = '{Path.Combine(root, "retroarch", "retroarch.exe")}'
                    core = '{Path.Combine(root, "retroarch", "cores", "flycast_libretro.dll")}'
                    args = ["{"{rom}"}"]
                    saves = "retroarch"

                    [emulators.pcsx2]
                    name = "PCSX2"
                    executable = '{Path.Combine(root, "pcsx2", "pcsx2-qt.exe")}'
                    args = ["{"{rom}"}"]
                    saves = "pcsx2"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
