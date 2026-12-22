using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>A PC game's saves swapped between profiles around its launches (A5 Profiles, "PC games").</summary>
public sealed class PcSavesTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 3, 10, 0, 0, TimeSpan.Zero));
    /// <summary>A game file the Windows system takes on this OS (Linux's has no .bat).</summary>
    private static readonly string GameFile = OperatingSystem.IsWindows() ? "Lighthouse.bat" : "Lighthouse.sh";

    private readonly GameKey _key = new("windows", GameFile.ToLowerInvariant());
    private LibraryService _library = null!;
    private PcSaves _saves = null!;
    private SaveRoots _roots = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Live => Path.Combine(_roots.AppData, "Lighthouse", "Saves");

    private string SaveRoot => _dir.Combine("saves");

    public async ValueTask InitializeAsync()
    {
        var home = _dir.Combine("home");
        _roots = new SaveRoots(home, Path.Combine(home, "AppData", "Roaming"), Path.Combine(home, "AppData", "Local"), Path.Combine(home, "Documents"),
            string.Empty, string.Empty, string.Empty, Path.Combine(home, ".local", "share"), Path.Combine(home, ".config"), "claudio");
        _dir.File($"ROMs/windows/{GameFile}", "echo");
        _library = await LibraryService.OpenAsync(Config(), _dir.Combine("data"), _clock, Ct);
        await _library.RescanAsync("windows", null, Ct);
        _saves = new PcSaves(_library, new SaveLocations(null, null, _roots));
        await _saves.SetSettingsAsync(_key, new GameSaveSettings([SavePaths.Placeholderise(Live, folder: true, _roots)], null, false), Ct);
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private AppConfig Config()
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n"),
        });
        return result.Config;
    }

    private static ProfileSettings Profiles(string current) =>
        new([new Profile("claudio", "Claudio"), new Profile("anna", "Anna")], new Profile(current, current == "anna" ? "Anna" : "Claudio"), null);

    /// <summary>The same two, but the saves of <paramref name="unmanaged"/> aren't managed (P5).</summary>
    private static ProfileSettings Unmanaged(string current, params string[] unmanaged)
    {
        List<Profile> list = [.. Profiles(current).List.Select(p => p with { ManageSaves = !unmanaged.Contains(p.Id) })];
        return new ProfileSettings(list, list.Single(p => p.Id == current), null);
    }

    private async Task<PcPrepared?> PrepareUnmanaged(string current, params string[] unmanaged)
    {
        var profiles = Unmanaged(current, unmanaged);
        return (await _saves.PrepareAsync((await _library.GetGameAsync(_key, Ct))!, profiles, profiles.Current!, SaveRoot, Ct)).Prepared;
    }

    /// <summary>Puts <paramref name="profile"/>'s saves in place, as the current profile, as a launch does with nothing pulled between.</summary>
    private async Task<(PcSwap? Swap, SaveRule? Rule)> BeginAsync(GameDetails game, string profile)
    {
        var (prepared, rule) = await PrepareAsync(game, profile);
        return (prepared is null ? null : await _saves.PutInPlaceAsync(prepared), rule);
    }

    private Task<(PcPrepared? Prepared, SaveRule? Rule)> PrepareAsync(GameDetails game, string profile) =>
        _saves.PrepareAsync(game, Profiles(profile), Profiles(profile).Current!, SaveRoot, Ct);

    private async Task<PcSwap?> Begin(string profile)
    {
        var game = (await _library.GetGameAsync(_key, Ct))!;
        var (swap, rule) = await BeginAsync(game, profile);
        Assert.Null(rule?.Shared);
        return swap;
    }

    private string[] LiveFiles() => Directory.Exists(Live)
        ? [.. Directory.EnumerateFiles(Live, "*", SearchOption.AllDirectories).Select(f => Path.GetRelativePath(Live, f).Replace('\\', '/')).Order(StringComparer.Ordinal)]
        : [];

    /// <summary>Removes the copy's last version that the game's end kept, so a test sees whether a step keeps another.</summary>
    private void DeletePrevious() => Directory.Delete(Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse.previous"), recursive: true);

    /// <summary>A file of the game's saves in a profile's copy: in the save folder's own name, wherever it is.</summary>
    private string Copied(string profile, string file) => Path.Combine(SaveRoot, profile, "windows", "Lighthouse", "Saves", file);

    [Fact]
    public async Task Each_player_gets_their_own_saves_and_the_first_keeps_the_ones_there_were()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "Claudio's, from before profiles");

        // Anna plays first: the saves there were are the first profile's, and Anna starts fresh.
        var anna = (await Begin("anna"))!;
        Assert.Empty(LiveFiles());
        Assert.Equal("Claudio's, from before profiles", File.ReadAllText(Copied("claudio", "slot1.sav")));
        File.WriteAllText(Path.Combine(Directory.CreateDirectory(Live).FullName, "slot2.sav"), "Anna's");
        Assert.Null(await _saves.EndAsync(anna));
        Assert.Equal("Anna's", File.ReadAllText(Copied("anna", "slot2.sav")));

        // Claudio's turn: Anna's go back into her copy, his come back.
        var claudio = (await Begin("claudio"))!;
        Assert.Equal(["slot1.sav"], LiveFiles());
        File.WriteAllText(Path.Combine(Live, "slot1.sav"), "Claudio's, played on");
        await _saves.EndAsync(claudio);

        // And Anna's again, with Claudio's latest kept in his copy.
        await Begin("anna");
        Assert.Equal(["slot2.sav"], LiveFiles());
        Assert.Equal("Claudio's, played on", File.ReadAllText(Copied("claudio", "slot1.sav")));
        Assert.True(Directory.Exists(Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse.previous")));
    }

    [Fact]
    public async Task Saves_that_aren_t_managed_stay_where_they_are_until_a_managed_player_needs_the_folders()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "Claudio's");

        // Claudio's saves aren't managed, and they're in the folders: nothing moves, and nothing is copied.
        Assert.Null(await PrepareUnmanaged("claudio", "claudio"));
        Assert.Equal(["slot1.sav"], LiveFiles());
        Assert.False(Directory.Exists(SaveRoot));

        // Anna's are: Claudio's are put away for her game, and hers copied after it.
        var anna = await _saves.PutInPlaceAsync((await PrepareUnmanaged("anna", "claudio"))!);
        Assert.Empty(LiveFiles());
        File.WriteAllText(Path.Combine(Live, "slot2.sav"), "Anna's");
        await _saves.EndAsync(anna);

        // Claudio's come back for his, which isn't copied after it, and Anna's copy is hers.
        await _saves.PutInPlaceAsync((await PrepareUnmanaged("claudio", "claudio"))!);
        Assert.Equal(["slot1.sav"], LiveFiles());
        File.WriteAllText(Path.Combine(Live, "slot1.sav"), "Claudio's, played on");
        Assert.Null(await PrepareUnmanaged("claudio", "claudio"));

        // What he played since is his when Anna's go back in, and his again after.
        await _saves.EndAsync(await _saves.PutInPlaceAsync((await PrepareUnmanaged("anna", "claudio"))!));
        Assert.Equal(["slot2.sav"], LiveFiles());
        Assert.Equal("Anna's", File.ReadAllText(Copied("anna", "slot2.sav")));
        Assert.False(File.Exists(Copied("anna", "slot1.sav")));
        Assert.Equal("Claudio's, played on", File.ReadAllText(Copied("claudio", "slot1.sav")));
        await _saves.PutInPlaceAsync((await PrepareUnmanaged("claudio", "claudio"))!);
        Assert.Equal("Claudio's, played on", File.ReadAllText(Path.Combine(Live, "slot1.sav")));
    }

    [Fact]
    public async Task Saves_managed_again_take_what_was_played_meanwhile()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "Claudio's");
        await _saves.EndAsync((await Begin("claudio"))!);
        Assert.Null(await PrepareUnmanaged("claudio", "claudio"));
        File.WriteAllText(Path.Combine(Live, "slot1.sav"), "Claudio's, played while they weren't managed");

        await Begin("claudio");

        Assert.Equal("Claudio's, played while they weren't managed", File.ReadAllText(Path.Combine(Live, "slot1.sav")));
        Assert.Equal("Claudio's, played while they weren't managed", File.ReadAllText(Copied("claudio", "slot1.sav")));
    }

    [Fact]
    public async Task The_manifest_s_locations_are_kept_by_their_own_name_and_an_old_copy_s_folder_is_left_as_it_is()
    {
        using var http = new FakeHttpHandler().On("GET", u => u.AbsoluteUri == SaveManifest.ManifestUrl, _ => FakeHttpHandler.Text("""
            Lighthouse:
              files:
                <home>/Studio/Lighthouse/Saves/*:
                  tags:
                    - save
                <home>/slot*.sav:
                  tags:
                    - save
                <home>/Other/Saves:
                  tags:
                    - save
            """, System.Net.HttpStatusCode.OK));
        using var manifest = new SaveManifest(_dir.Combine("ludusavi"), http, TimeProvider.System, (_, _) => Task.CompletedTask, null);
        await manifest.UpdateAsync(force: true, null, Ct);
        _saves = new PcSaves(_library, new SaveLocations(manifest, null, _roots));
        await _saves.SetSettingsAsync(_key, GameSaveSettings.None, Ct);
        _dir.File("home/Studio/Lighthouse/Saves/a/game.sav", "Claudio's");
        _dir.File("home/slot1.sav", "Claudio's slot");
        _dir.File("home/Other/Saves/x.sav", "Claudio's other");
        var claudio = Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse");
        _dir.File("saves/claudio/windows/Lighthouse/home/old.sav", "an older layout's");

        var anna = (await Begin("anna"))!;
        Assert.Equal("Claudio's", File.ReadAllText(Path.Combine(claudio, "Saves", "a", "game.sav")));
        Assert.Equal("Claudio's slot", File.ReadAllText(Path.Combine(claudio, "slot1.sav")));
        Assert.Equal("Claudio's other", File.ReadAllText(Path.Combine(claudio, "Saves (2)", "Saves", "x.sav")));
        Assert.Equal("an older layout's", File.ReadAllText(Path.Combine(claudio, "home", "old.sav")));
        Assert.False(File.Exists(_dir.Combine("home", "Studio", "Lighthouse", "Saves", "a", "game.sav")));
        _dir.File("home/Studio/Lighthouse/Saves/b/game.sav", "Anna's");
        await _saves.EndAsync(anna);

        await Begin("claudio");
        Assert.Equal("Claudio's", File.ReadAllText(_dir.Combine("home", "Studio", "Lighthouse", "Saves", "a", "game.sav")));
        Assert.Equal("Claudio's slot", File.ReadAllText(_dir.Combine("home", "slot1.sav")));
        Assert.Equal("Claudio's other", File.ReadAllText(_dir.Combine("home", "Other", "Saves", "x.sav")));
        Assert.False(File.Exists(_dir.Combine("home", "Studio", "Lighthouse", "Saves", "b", "game.sav")));
        Assert.Equal("Anna's", File.ReadAllText(Path.Combine(SaveRoot, "anna", "windows", "Lighthouse", "Saves", "b", "game.sav")));
    }

    [Fact]
    public async Task A_save_file_of_the_player_s_own_is_kept_straight_in_the_copy()
    {
        var save = _dir.File("home/AppData/Roaming/Lighthouse/keeper.sav", "Claudio's");
        await _saves.SetSettingsAsync(_key, new GameSaveSettings([SavePaths.Placeholderise(save, folder: false, _roots)], null, false), Ct);

        var anna = (await Begin("anna"))!;
        Assert.False(File.Exists(save));
        Assert.Equal("Claudio's", File.ReadAllText(Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse", "keeper.sav")));
        File.WriteAllText(save, "Anna's");
        await _saves.EndAsync(anna);

        await Begin("claudio");
        Assert.Equal("Claudio's", File.ReadAllText(save));
        Assert.Equal("Anna's", File.ReadAllText(Path.Combine(SaveRoot, "anna", "windows", "Lighthouse", "keeper.sav")));
    }

    [Fact]
    public async Task A_folder_found_after_the_game_is_offered_and_once_used_holds_the_saves_of_who_was_playing()
    {
        await _saves.SetSettingsAsync(_key, GameSaveSettings.None, Ct);
        var game = (await _library.GetGameAsync(_key, Ct))!;
        var folder = Path.Combine(OperatingSystem.IsWindows() ? _roots.LocalAppData : _roots.XdgConfig, "Lighthouse");
        var since = DateTimeOffset.UtcNow.AddMinutes(-1);
        File.WriteAllText(Path.Combine(Directory.CreateDirectory(folder).FullName, "slot.sav"), "Anna's first save");
        var done = new TaskCompletionSource<PcSavesFoundEventArgs>();
        _saves.Found += (_, e) => done.TrySetResult(e);

        _saves.FindAfter(game, "anna", since, []);
        var result = await done.Task.WaitAsync(TimeSpan.FromSeconds(30), Ct);

        Assert.Null(result.Problem);
        var found = Assert.Single(await _saves.FoundAsync(_key, Ct));
        Assert.Equal(new FoundFolder(folder, 1, false, "anna"), found);

        await _saves.UseFoundAsync(_key, found, Ct);
        Assert.Empty(await _saves.FoundAsync(_key, Ct));
        Assert.Single((await _saves.SettingsAsync(_key, Ct)).OwnPaths);

        // Claudio plays next: what's there is Anna's, so it goes into her copy and he starts fresh.
        var (swap, _) = await BeginAsync(game, "claudio");
        Assert.NotNull(swap);
        Assert.False(File.Exists(Path.Combine(folder, "slot.sav")));
        Assert.Equal("Anna's first save", File.ReadAllText(Path.Combine(SaveRoot, "anna", "windows", "Lighthouse", "Lighthouse", "slot.sav")));
    }

    [Fact]
    public async Task A_file_found_after_the_game_once_used_is_a_save_file_holding_the_saves_of_who_was_playing()
    {
        await _saves.SetSettingsAsync(_key, GameSaveSettings.None, Ct);
        var game = (await _library.GetGameAsync(_key, Ct))!;
        var save = _dir.File("Games/Lighthouse/SaveData_0.dat", "Anna's first save");
        await _library.WriteAsync(c =>
        {
            PcSaveStore.AddFound(c, _key, [new FoundSave(save, 1, true)], "anna", 1);
            return true;
        }, Ct);

        var found = Assert.Single(await _saves.FoundAsync(_key, Ct));
        Assert.Equal(new FoundFolder(save, 1, true, "anna"), found);
        await _saves.UseFoundAsync(_key, found, Ct);
        Assert.Equal([SavePaths.Placeholderise(save, folder: false, _roots)], (await _saves.SettingsAsync(_key, Ct)).OwnPaths);

        // Claudio plays next: the file is Anna's, so it goes into her copy and he starts fresh.
        var (swap, _) = await BeginAsync(game, "claudio");
        Assert.NotNull(swap);
        Assert.False(File.Exists(save));
        Assert.Equal("Anna's first save", File.ReadAllText(Path.Combine(SaveRoot, "anna", "windows", "Lighthouse", "SaveData_0.dat")));
    }

    [Fact]
    public async Task The_same_player_again_changes_nothing_before_the_game()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "mine");
        await _saves.EndAsync((await Begin("claudio"))!);
        DeletePrevious();

        await Begin("claudio");

        Assert.Equal(["slot1.sav"], LiveFiles());
        Assert.False(Directory.Exists(Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse.previous")));
    }

    [Fact]
    public async Task A_copy_changed_before_the_launch_replaces_the_player_s_own_saves_in_the_game_s_folders()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "played here");
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot2.sav", "an old slot");
        await _saves.EndAsync((await Begin("claudio"))!);
        var game = (await _library.GetGameAsync(_key, Ct))!;

        // As a pull from RomM does between the two steps: the copy replaced whole, with no slot2.
        var (prepared, _) = await PrepareAsync(game, "claudio");
        File.WriteAllText(Copied("claudio", "slot1.sav"), "played elsewhere, from RomM");
        File.Delete(Copied("claudio", "slot2.sav"));
        await _saves.PutInPlaceAsync(prepared!);

        Assert.Equal(["slot1.sav"], LiveFiles());
        Assert.Equal("played elsewhere, from RomM", File.ReadAllText(Path.Combine(Live, "slot1.sav")));
    }

    [Fact]
    public async Task A_game_played_outside_the_launcher_is_in_the_player_s_copy_before_a_pull()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "mine");
        await _saves.EndAsync((await Begin("claudio"))!);
        File.WriteAllText(Path.Combine(Live, "slot1.sav"), "played outside the launcher");
        var game = (await _library.GetGameAsync(_key, Ct))!;

        var (prepared, _) = await PrepareAsync(game, "claudio");

        Assert.Equal("played outside the launcher", File.ReadAllText(Copied("claudio", "slot1.sav")));
        await _saves.PutInPlaceAsync(prepared!);
        Assert.Equal("played outside the launcher", File.ReadAllText(Path.Combine(Live, "slot1.sav")));
    }

    [Fact]
    public async Task On_a_new_computer_the_player_s_copy_goes_into_the_game_s_empty_folders()
    {
        _dir.File("saves/claudio/windows/Lighthouse/Saves/slot1.sav", "from RomM");

        await Begin("claudio");

        Assert.Equal(["slot1.sav"], LiveFiles());
        Assert.Equal("from RomM", File.ReadAllText(Path.Combine(Live, "slot1.sav")));
        Assert.Equal("from RomM", File.ReadAllText(Copied("claudio", "slot1.sav")));
    }

    [Fact]
    public async Task Folders_with_no_save_never_empty_the_player_s_copy()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "mine");
        await _saves.EndAsync((await Begin("claudio"))!);
        Directory.Delete(Live, recursive: true);
        DeletePrevious();
        var game = (await _library.GetGameAsync(_key, Ct))!;

        await PrepareAsync(game, "claudio");

        Assert.Equal("mine", File.ReadAllText(Copied("claudio", "slot1.sav")));
        Assert.False(Directory.Exists(Path.Combine(SaveRoot, "claudio", "windows", "Lighthouse.previous")));
    }

    [Fact]
    public async Task Saves_the_game_wrote_while_they_were_made_ready_are_left_as_they_are()
    {
        _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "mine");
        await _saves.EndAsync((await Begin("claudio"))!);
        var game = (await _library.GetGameAsync(_key, Ct))!;
        var (prepared, _) = await PrepareAsync(game, "claudio");
        File.WriteAllText(Copied("claudio", "slot1.sav"), "from RomM");
        File.WriteAllText(Path.Combine(Live, "slot2.sav"), "written meanwhile");

        await Assert.ThrowsAsync<PcSaveException>(() => _saves.PutInPlaceAsync(prepared!));

        Assert.Equal(["slot1.sav", "slot2.sav"], LiveFiles());
        Assert.Equal("mine", File.ReadAllText(Path.Combine(Live, "slot1.sav")));
    }

    [Fact]
    public async Task A_save_that_can_t_be_copied_stops_the_swap_and_nothing_is_deleted()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Only Windows refuses to read a file another program has open.");
        var save = _dir.File("home/AppData/Roaming/Lighthouse/Saves/slot1.sav", "Claudio's");
        var game = (await _library.GetGameAsync(_key, Ct))!;

        using (new FileStream(save, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
        {
            await Assert.ThrowsAsync<PcSaveException>(() => BeginAsync(game, "anna"));
        }

        Assert.Equal("Claudio's", File.ReadAllText(save));
        var (swap, _) = await BeginAsync(game, "anna");
        Assert.NotNull(swap);
        Assert.Empty(LiveFiles());
    }

    [Fact]
    public async Task A_game_with_no_location_is_shared_and_says_why()
    {
        await _saves.SetSettingsAsync(_key, GameSaveSettings.None, Ct);
        var game = (await _library.GetGameAsync(_key, Ct))!;

        var (swap, rule) = await BeginAsync(game, "anna");

        Assert.Null(swap);
        Assert.Contains("isn't downloaded", rule!.Shared, StringComparison.Ordinal);
        Assert.True(rule.Unknown);
        Assert.Equal(GameSaveSettings.None.OwnPaths, (await _saves.SettingsAsync(_key, Ct)).OwnPaths);
    }
}
