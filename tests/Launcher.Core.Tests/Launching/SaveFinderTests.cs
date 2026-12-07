using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>Finding where a PC game Ludusavi's list doesn't place saved, after it has run (A5 Profiles, "PC games").</summary>
public sealed class SaveFinderTests : IDisposable
{
    private static readonly DateTime Before = new(2026, 1, 1, 0, 0, 0, DateTimeKind.Utc);
    private static readonly DateTimeOffset Since = new(2026, 12, 5, 10, 0, 0, TimeSpan.Zero);
    private static readonly DateTime During = Since.UtcDateTime.AddMinutes(5);

    private readonly TempDir _dir = new();
    private readonly SaveRoots _roots;

    public SaveFinderTests()
    {
        var home = _dir.Combine("home");
        _roots = new SaveRoots(home, Path.Combine(home, "AppData", "Roaming"), Path.Combine(home, "AppData", "Local"), Path.Combine(home, "Documents"),
            string.Empty, string.Empty, string.Empty, Path.Combine(home, ".local", "share"), Path.Combine(home, ".config"), "claudio");
    }

    public void Dispose() => _dir.Dispose();

    /// <summary>Where games save on this OS, under the test's home: AppData's LocalLow (Windows) or XDG data (Linux).</summary>
    private string Place => OperatingSystem.IsWindows() ? "home/AppData/LocalLow" : "home/.local/share";

    /// <summary>Another place: Roaming AppData (Windows) or XDG config (Linux).</summary>
    private string Other => OperatingSystem.IsWindows() ? "home/AppData/Roaming" : "home/.config";

    private List<FoundSave> Find(string title, string? gameFolder = null, params string[] leaveOut) =>
        SaveFinder.Find([title, "keeper", "Lighthouse"], gameFolder, Since, _roots, leaveOut, TestContext.Current.CancellationToken);

    private string Folder(string relative) => _dir.Combine(relative.Split('/'));

    [Fact]
    public void The_folder_named_as_the_game_it_wrote_to_is_found()
    {
        _dir.File($"{Place}/mintrocket/DAVE THE DIVER/76561198/GameSave_00.sav", "save", During);
        _dir.File($"{Place}/mintrocket/DAVE THE DIVER/76561198/GameSave_01.sav", "save", During);
        _dir.File($"{Place}/mintrocket/DAVE THE DIVER/Player.log", "log", During);

        Assert.Equal([new FoundSave(Folder($"{Place}/mintrocket/DAVE THE DIVER"), 2, false)], Find("DAVE THE DIVER"));
    }

    [Fact]
    public void A_folder_named_by_the_game_s_initials_is_found()
    {
        _dir.File($"{Other}/GCCS/Local Store/gcsave.dat", "save", During);

        Assert.Equal([new FoundSave(Folder($"{Other}/GCCS"), 1, false)], Find("GemCraft: Chasing Shadows"));
    }

    [Fact]
    public void Old_files_noise_and_other_programs_folders_aren_t_found()
    {
        _dir.File($"{Place}/Studio/Celestial Drift/save.dat", "from before", Before);
        _dir.File($"{Place}/NVIDIA/Celestial Drift/cache.bin", "a cache", During);
        _dir.File($"{Place}/Some Browser/Profile/history", "another program", During);
        _dir.File($"{Other}/OdysseyLauncher/Celestial Drift/x", "the launcher's own", During);

        Assert.Empty(Find("Celestial Drift", null, Folder($"{Other}/OdysseyLauncher")));
    }

    [Fact]
    public void In_the_game_s_own_folder_it_s_the_folder_its_writes_share()
    {
        var game = Folder("Games/VALKYRIE DRIVE -BHIKKHUNI-");
        _dir.File("Games/VALKYRIE DRIVE -BHIKKHUNI-/DeploymentRoot/VD_BHIKKHUNI.exe", "the game", Before);
        _dir.File("Games/VALKYRIE DRIVE -BHIKKHUNI-/DeploymentRoot/savedata/slot1.bin", "save", During);
        _dir.File("Games/VALKYRIE DRIVE -BHIKKHUNI-/DeploymentRoot/savedata/system.bin", "save", During);
        _dir.File("Games/VALKYRIE DRIVE -BHIKKHUNI-/DeploymentRoot/output.log", "a log", During);

        Assert.Equal([new FoundSave(Path.Combine(game, "DeploymentRoot", "savedata"), 2, false)], Find("Valkyrie Drive", game));
    }

    [Fact]
    public void A_file_written_straight_into_the_game_s_folder_is_offered_on_its_own_never_the_folder()
    {
        var game = Folder("Games/Dungeon Warfare 3");
        _dir.File("Games/Dungeon Warfare 3/Dungeon Warfare 3.exe", "the game", Before);
        _dir.File("Games/Dungeon Warfare 3/backup/SaveData_0_202612062252.dat", "an old save copied, its time kept", Before);
        _dir.File("Games/Dungeon Warfare 3/SaveData_0.dat", "save", During);
        _dir.File("Games/Dungeon Warfare 3/Player.log", "a log", During);

        Assert.Equal([new FoundSave(Path.Combine(game, "SaveData_0.dat"), 1, true)], Find("Dungeon Warfare 3", game));
    }

    [Fact]
    public void Files_straight_in_the_game_s_folder_don_t_hide_the_folder_below_it_that_was_written()
    {
        var game = Folder("Games/Lighthouse");
        _dir.File("Games/Lighthouse/settings.ini", "beside the program", During);
        _dir.File("Games/Lighthouse/Saves/slot1.sav", "save", During);
        _dir.File("Games/Lighthouse/Saves/slot2.sav", "save", During);

        Assert.Equal(
            [new FoundSave(Path.Combine(game, "Saves"), 2, false), new FoundSave(Path.Combine(game, "settings.ini"), 1, true)],
            Find("Lighthouse Keeper", game));
    }
}
