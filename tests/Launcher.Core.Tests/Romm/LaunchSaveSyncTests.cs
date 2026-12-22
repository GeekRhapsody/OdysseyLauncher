using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// R2 in a launch (A5 RomM, "Save sync"): the player's saves pulled before the emulator starts, a save changed on both
/// sides asked about first, and the saves pushed after the game, with the fake emulator and RomM's sync in memory.
/// </summary>
public sealed class LaunchSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string Token = "rmm_bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000bbbb0000";
    private const int User = 9;
    private const int RomId = 1;

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private readonly GameKey _key = new("snes", "f-zero (usa).sfc");
    private LibraryService _library = null!;
    private RommSaveSync _sync = null!;
    private LaunchService _launcher = null!;

    public LaunchSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[Token] = User;
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Log => _dir.Combine("fake-log.json");

    private string SavePath => _dir.Combine("data", "saves", "ana", "snes", "F-Zero (USA).srm");

    public async ValueTask InitializeAsync()
    {
        var exe = FakeEmulator.InstallAt(_dir.Combine("Emulators", "Fake"));
        _dir.File("ROMs/snes/F-Zero (USA).sfc", "rom");
        var config = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\n[profiles]\ncurrent = 'ana'\n[profiles.ana]\nname = 'Ana'\nrole = 'admin'\n"),
            Systems = new ConfigFile("systems.toml", "[systems.snes]\nemulator = \"fake\"\n"),
            Emulators = new ConfigFile("emulators.toml", $"""
                [emulators.fake]
                name = "Fake Emu"
                executable = '{exe}'
                args = ['--fake-log={Template.Escape(Log)}', "{"{rom}"}"]
                saves = "retroarch"
                """),
        }).Config;
        _library = await LibraryService.OpenAsync(config, _dir.Combine("data"), null, Ct);
        await _library.RescanAsync("snes", null, Ct);
        await _library.SetRommLinkAsync(_key, Server, RomId, Ct);
        await new RommAccounts(_library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, User, "ana", 1, null), Token), Ct);
        _sync = new RommSaveSync(_library, id => id == "ana" ? Token : null, (_, _) => new HttpClient(_handler, disposeHandler: false));
        _launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), _library)
        {
            DataDir = _dir.Combine("data"), ApplicationData = _dir.Combine("roaming"), HomeDir = _dir.Path, SaveSync = _sync,
        };
    }

    public ValueTask DisposeAsync()
    {
        _sync.Dispose();
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private async Task<LaunchOutcome> LaunchAsync() => await _launcher.LaunchAsync((await _library.GetGameAsync(_key, Ct))!, null, Ct);

    private void WriteSave(byte value)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(SavePath)!);
        File.WriteAllBytes(SavePath, [value, value]);
    }

    [Fact]
    public async Task The_server_s_save_is_here_before_the_game_and_the_game_s_goes_up_after()
    {
        _server.Put(User, RomId, "autosave", "F-Zero (USA).srm", [3, 3]);

        var outcome = await LaunchAsync();
        var push = await _launcher.LastPush!;

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Equal([3, 3], File.ReadAllBytes(SavePath));
        Assert.Equal((0, 0), (push.Uploaded, push.Downloaded));
        Assert.True(File.Exists(Log));
    }

    [Fact]
    public async Task A_save_made_during_the_game_goes_up_after_it()
    {
        WriteSave(4);

        await LaunchAsync();
        var push = await _launcher.LastPush!;

        Assert.Equal(1, push.Uploaded);
        Assert.Equal([4, 4], _server.Current(User, RomId, "autosave")!.Bytes);
    }

    [Fact]
    public async Task With_save_sync_off_RomM_is_still_told_the_id_of_the_game_played()
    {
        _dir.File("ROMs/psp/Lumines [ULUS10041].iso", "rom");
        var config = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\nsync_saves = false\n[profiles]\ncurrent = 'ana'\n[profiles.ana]\nname = 'Ana'\nrole = 'admin'\n"),
            Systems = new ConfigFile("systems.toml", "[systems.psp]\nemulator = \"fake\"\n"),
            Emulators = new ConfigFile("emulators.toml", $"[emulators.fake]\nname = \"Fake Emu\"\nexecutable = '{FakeEmulator.InstallAt(_dir.Combine("Emulators", "Fake"))}'\nargs = ['--fake-log={Template.Escape(Log)}', '{"{rom}"}']\n"),
        }).Config;
        _library.Config = config;
        await _library.RescanAsync("psp", null, Ct);
        var key = new GameKey("psp", "lumines [ulus10041].iso");
        await _library.SetRommLinkAsync(key, Server, 5, Ct);
        var sent = new List<(int, RommIdentity)>();
        _sync.SendTitleId = (rom, identity, _) =>
        {
            sent.Add((rom, identity));
            return Task.CompletedTask;
        };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), _library)
        {
            DataDir = _dir.Combine("data"), ApplicationData = _dir.Combine("roaming"), HomeDir = _dir.Path, SaveSync = _sync,
        };

        var outcome = await launcher.LaunchAsync((await _library.GetGameAsync(key, Ct))!, null, Ct);
        await launcher.LastTold!;

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Null(launcher.LastPush);
        Assert.Equal([(5, new RommIdentity("ULUS10041"))], sent);
    }

    [Fact]
    public async Task A_game_is_marked_unsent_before_it_starts()
    {
        var game = (await _library.GetGameAsync(_key, Ct))!;
        HashSet<GameKey>? unsent = null;
        _launcher.Running += (_, _) => unsent = _library.ReadAsync(c => RommSaveStore.UnsentGames(c, "ana"), Ct).GetAwaiter().GetResult();

        await _launcher.LaunchAsync(game, null, Ct);
        await _launcher.LastPush!;

        Assert.Contains(game.Key, unsent!);
        Assert.Empty(await _library.ReadAsync(c => RommSaveStore.UnsentGames(c, "ana"), Ct));
    }

    [Fact]
    public async Task Asked_about_a_conflict_the_player_may_not_start_the_game()
    {
        WriteSave(5);
        _server.Put(User, RomId, "autosave", "F-Zero (USA).srm", [6, 6]);
        IReadOnlyList<SaveConflict>? asked = null;
        _launcher.AskConflict = (_, conflicts, _) =>
        {
            asked = conflicts;
            return Task.FromResult<SaveSide?>(null);
        };

        var outcome = await LaunchAsync();

        Assert.Equal((LaunchStatus.Failed, LaunchFailure.Saves), (outcome.Status, outcome.Failure));
        Assert.Equal("F-Zero (USA).srm", Assert.Single(asked!).Name);
        Assert.False(File.Exists(Log));
        Assert.Equal([5, 5], File.ReadAllBytes(SavePath));
        Assert.Null(_launcher.LastPush);
    }

    [Fact]
    public async Task Asked_about_a_conflict_the_player_s_choice_is_used_before_the_game()
    {
        WriteSave(5);
        _server.Put(User, RomId, "autosave", "F-Zero (USA).srm", [6, 6]);
        _launcher.AskConflict = (_, _, _) => Task.FromResult<SaveSide?>(SaveSide.Server);

        var outcome = await LaunchAsync();
        await _launcher.LastPush!;

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.Equal([6, 6], File.ReadAllBytes(SavePath));
        Assert.Equal([6, 6], _server.Current(User, RomId, "autosave")!.Bytes);
    }

    [Fact]
    public async Task Offline_the_game_starts_with_the_saves_here()
    {
        WriteSave(7);
        _handler.Offline = true;

        var outcome = await LaunchAsync();
        var push = await _launcher.LastPush!;

        Assert.Equal(LaunchStatus.Exited, outcome.Status);
        Assert.False(push.Reached);
        Assert.Equal([7, 7], File.ReadAllBytes(SavePath));
    }
}
