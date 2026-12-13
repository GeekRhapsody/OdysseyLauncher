using Launcher.Core.Config;
using Launcher.Core.Data;
using Launcher.Core.Library;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Library;

/// <summary>Favourites and play history belong to the current profile (A5 Profiles); with none, they're as before profiles.</summary>
public sealed class ProfileUserDataTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 3, 10, 0, 0, TimeSpan.Zero));
    private readonly GameKey _alpha = new("snes", "alpha.sfc");
    private readonly GameKey _beta = new("snes", "beta.sfc");
    private LibraryService _library = null!;

    private string DataDir => _dir.Combine("data");

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _library = await LibraryService.OpenAsync(Config(null), DataDir, _clock, Ct);
        _dir.File("ROMs/snes/Alpha.sfc", "rom");
        _dir.File("ROMs/snes/Beta.sfc", "rom");
        await _library.RescanAsync(null, null, Ct);
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    /// <summary>Two profiles with <paramref name="current"/> current, or none when it's null.</summary>
    private AppConfig Config(string? current)
    {
        var profiles = current is null
            ? string.Empty
            : $"[profiles]\ncurrent = \"{current}\"\n\n[profiles.claudio]\nname = \"Claudio\"\n\n[profiles.anna]\nname = \"Anna\"\n";
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n{profiles}"),
        });
        Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
        return result.Config;
    }

    private async Task<string[]> Favourites() => [.. (await _library.GetFavouritesAsync(default, Ct)).Select(r => r.Game.Title)];

    private async Task<string[]> Recent() => [.. (await _library.GetRecentlyPlayedAsync(10, Ct)).Select(r => r.Game.Title)];

    private async Task Play(GameKey game, TimeSpan duration)
    {
        var started = _clock.GetUtcNow();
        var id = await _library.BeginSessionAsync(game, "fake", _library.Config.Settings.Profiles.Current?.Id ?? string.Empty, started, Ct);
        await _library.EndSessionAsync(new PlaySessionEnd(id, game, started, duration, 0, true), Ct);
    }

    [Fact]
    public async Task Each_profile_has_its_own_favourites_and_play_history()
    {
        _library.Config = Config("claudio");
        await _library.SetFavouriteAsync(_alpha, true, Ct);
        await Play(_alpha, TimeSpan.FromMinutes(5));

        _library.Config = Config("anna");
        Assert.Empty(await Favourites());
        Assert.Empty(await Recent());
        Assert.Null(await _library.GetPlayStatsAsync(_alpha, Ct));
        Assert.False((await _library.GetGameAsync(_alpha, Ct))!.IsFavourite);
        Assert.All((await _library.GetGamesAsync("snes", Ct)).Games, g => Assert.False(g.IsFavourite));
        await _library.SetFavouriteAsync(_beta, true, Ct);

        _library.Config = Config("claudio");
        Assert.Equal(["Alpha"], await Favourites());
        Assert.Equal(["Alpha"], await Recent());
        Assert.Equal(TimeSpan.FromMinutes(5), (await _library.GetPlayStatsAsync(_alpha, Ct))!.TotalPlayTime);

        // Taking a favourite away takes only this profile's.
        _library.Config = Config("anna");
        await _library.SetFavouriteAsync(_beta, false, Ct);
        _library.Config = Config("claudio");
        await _library.SetFavouriteAsync(_beta, true, Ct);
        _library.Config = Config("anna");
        Assert.Empty(await Favourites());
    }

    [Fact]
    public async Task A_game_s_play_counts_for_the_profile_it_was_played_as_not_the_current_one()
    {
        // P1: a game played as another profile (the picker before a launch) while Anna is current.
        _library.Config = Config("anna");
        var started = _clock.GetUtcNow();
        var id = await _library.BeginSessionAsync(_alpha, "fake", "claudio", started, Ct);
        await _library.EndSessionAsync(new PlaySessionEnd(id, _alpha, started, TimeSpan.FromMinutes(1), 0, true), Ct);

        Assert.Empty(await Recent());
        Assert.Null(await _library.GetPlayStatsAsync(_alpha, Ct));
        _library.Config = Config("claudio");
        Assert.Equal(["Alpha"], await Recent());
        Assert.Equal(1, (await _library.GetPlayStatsAsync(_alpha, Ct))!.PlayCount);
    }

    [Fact]
    public async Task The_first_profile_gets_what_there_was_before_profiles_and_gives_it_back_when_removed()
    {
        await _library.SetFavouriteAsync(_alpha, true, Ct);
        await Play(_beta, TimeSpan.FromMinutes(2));

        _library.Config = Config("claudio");
        Assert.Empty(await Favourites());
        await _library.MoveUserDataAsync(string.Empty, "claudio", Ct);
        Assert.Equal(["Alpha"], await Favourites());
        Assert.Equal(["Beta"], await Recent());

        _library.Config = Config(null);
        Assert.Empty(await Favourites());
        await _library.MoveUserDataAsync("claudio", string.Empty, Ct);
        Assert.Equal(["Alpha"], await Favourites());
        Assert.Equal(["Beta"], await Recent());
    }

    [Fact]
    public void Upgrading_gives_the_rows_there_were_to_no_profile()
    {
        var path = Path.Combine(_dir.Path, "old", "userdata.db");
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        UserDatabase.Prepare(path, [.. MigrationRunner.User.Take(5)], _clock);
        using (var connection = Sqlite.Open(path))
        {
            MigrationRunner.Execute(connection, """
                INSERT INTO favourites (system_id, path_key, added_at) VALUES ('snes', 'alpha.sfc', 1);
                INSERT INTO play_stats VALUES ('snes', 'alpha.sfc', 2, 60, 100);
                INSERT INTO play_sessions (system_id, path_key, emulator, started_at) VALUES ('snes', 'alpha.sfc', 'fake', 1);
                """);
        }

        UserDatabase.Prepare(path, _clock);

        using var check = Sqlite.Open(path);
        using var command = check.CreateCommand();
        command.CommandText = """
            SELECT (SELECT profile FROM favourites) || '|' || (SELECT profile || play_count FROM play_stats)
                || '|' || (SELECT profile FROM play_sessions)
            """;
        Assert.Equal("|2|", command.ExecuteScalar());
    }
}
