using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Library;

/// <summary>The media clean-up through the library (A4, "Cleaning up the media folder"): what it judges, and what it won't.</summary>
public sealed class MediaCleanupServiceTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 1, 14, 32, 0, TimeSpan.Zero));
    private LibraryService _library = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _library = await LibraryService.OpenAsync(LoadConfig(), _dir.Combine("data"), _clock, Ct);
        _library.IndexMedia = true;
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private AppConfig LoadConfig(string? systems = null)
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n"),
            Systems = systems is null ? null : new ConfigFile("systems.toml", systems),
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
        return result.Config;
    }

    private void Rom(string relPath, string content = "rom") => _dir.File("ROMs/" + relPath, content);

    private void Media(string relPath) => _dir.File("data/media/" + relPath, "art");

    private bool InMedia(string relPath) => File.Exists(_dir.Combine(["data", "media", .. relPath.Split('/')]));

    private Task<MediaCleanupPlan> Plan(string? systemId = null) => _library.PlanMediaCleanupAsync(systemId, null, Ct);

    [Fact]
    public async Task It_finds_the_media_of_games_no_longer_in_the_rom_folders()
    {
        Rom("snes/Super Metroid (USA).sfc");
        Rom("psx/Final Fantasy VII.m3u", "Final Fantasy VII (Disc 1).chd\nFinal Fantasy VII (Disc 2).chd\n");
        Rom("psx/Final Fantasy VII (Disc 1).chd");
        Rom("psx/Final Fantasy VII (Disc 2).chd");
        Media("snes/covers/Super Metroid (USA).png");
        Media("snes/covers/Super Mario World (USA).png");
        Media("snes/videos/Super Mario World (USA).mp4");
        Media("snes/fanart/Super Mario World (USA).png");
        Media("psx/covers/Final Fantasy VII.png");
        Media("psx/covers/Final Fantasy VII (Disc 1).png");  // a disc the playlist hides: its file is still there
        Media("psx/covers/Crash Bandicoot.png");

        var plan = await Plan();

        Assert.Null(plan.SystemId);
        Assert.Equal(
            ["media/psx/covers/Crash Bandicoot.png", "media/snes/covers/Super Mario World (USA).png", "media/snes/videos/Super Mario World (USA).mp4"],
            plan.Files.Select(f => f.Path).Order(StringComparer.Ordinal));
        Assert.Equal(9, plan.Bytes);
        Assert.Empty(plan.SkippedSystems);
    }

    [Fact]
    public async Task One_systems_clean_up_looks_only_at_that_system()
    {
        Rom("snes/Super Metroid (USA).sfc");
        Rom("megadrive/Sonic.md");
        Media("snes/covers/Gone.png");
        Media("megadrive/covers/Gone Too.png");

        var plan = await Plan("snes");
        var result = await _library.CleanUpMediaAsync(plan, MediaCleanupAction.Archive, null, Ct);

        Assert.Equal("snes", plan.SystemId);
        Assert.Equal(["media/snes/covers/Gone.png"], plan.Files.Select(f => f.Path));
        Assert.Equal(1, result.Done);
        Assert.True(File.Exists(Path.Combine(result.ArchiveFolder!, "snes", "covers", "Gone.png")));
        Assert.True(InMedia("megadrive/covers/Gone Too.png"));
    }

    [Fact]
    public async Task A_system_that_isnt_enabled_is_refused() =>
        await Assert.ThrowsAsync<ArgumentException>(() => _library.PlanMediaCleanupAsync("nope", null, Ct));

    [Fact]
    public async Task A_system_whose_rom_folders_cant_all_be_reached_is_skipped_and_named()
    {
        _library.Config = LoadConfig(
            $"[systems.megadrive]\nrom_dirs = ['{_dir.Combine("Drive1")}', '{_dir.Combine("Unplugged")}']\n");
        _dir.File("Drive1/Sonic.md", "rom");
        Rom("snes/Super Metroid (USA).sfc");
        Media("megadrive/covers/Sonic.png");
        Media("megadrive/covers/Streets of Rage.png");
        Media("snes/covers/Gone.png");

        var plan = await Plan();

        Assert.Equal(["megadrive"], plan.SkippedSystems);
        Assert.Equal(["media/snes/covers/Gone.png"], plan.Files.Select(f => f.Path));
    }

    [Fact]
    public async Task A_system_with_no_rom_folder_at_all_is_skipped_but_named_only_when_it_has_media()
    {
        Media("nes/covers/Zelda.png");

        var plan = await Plan();

        Assert.Empty(plan.Files);
        Assert.Equal(["nes"], plan.SkippedSystems);
    }

    [Fact]
    public async Task A_drive_back_since_the_last_scan_brings_its_games_back_before_anything_is_judged()
    {
        Rom("snes/Super Metroid (USA).sfc");
        await _library.RescanAsync(null, null, Ct);
        Directory.Move(_dir.Combine("ROMs", "snes"), _dir.Combine("snes-away"));
        await _library.RescanAsync(null, null, Ct);
        Assert.Empty((await _library.GetGamesAsync("snes", Ct)).Games);
        Directory.Move(_dir.Combine("snes-away"), _dir.Combine("ROMs", "snes"));
        Media("snes/covers/Super Metroid (USA).png");

        var plan = await Plan();

        Assert.Empty(plan.Files);
    }

    [Fact]
    public async Task A_file_a_game_uses_by_the_time_of_the_clean_up_is_left_alone()
    {
        Rom("snes/Super Metroid (USA).sfc");
        Media("snes/covers/Super Mario World (USA).png");
        Media("snes/covers/Gone.png");
        var plan = await Plan();
        Rom("snes/Super Mario World (USA).sfc");
        await _library.RescanAsync(null, null, Ct);

        var result = await _library.CleanUpMediaAsync(plan, MediaCleanupAction.Delete, null, Ct);

        Assert.Equal((1, 1), (result.Done, result.Kept));
        Assert.True(InMedia("snes/covers/Super Mario World (USA).png"));
        Assert.False(InMedia("snes/covers/Gone.png"));
        var log = File.ReadAllText(_library.MediaCleanupLogPath());
        Assert.Contains("Deleting 1 unused file(s)", log, StringComparison.Ordinal);
        Assert.Contains("Deleted: media/snes/covers/Gone.png", log, StringComparison.Ordinal);
    }

    [Fact]
    public async Task The_archive_is_never_judged_by_a_later_clean_up()
    {
        Rom("snes/Super Metroid (USA).sfc");
        Media("snes/covers/Gone.png");
        await _library.CleanUpMediaAsync(await Plan(), MediaCleanupAction.Archive, null, Ct);

        var again = await Plan();

        Assert.Empty(again.Files);
        Assert.Empty(again.SkippedSystems);
    }
}
