using System.Globalization;
using System.Text;
using Launcher.Core.Config;
using Launcher.Core.Data;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>A RomM server's games in the library (A5 RomM): remote rows, scans that keep them, and the online switch.</summary>
public sealed class RommLibraryTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private static readonly RommPlatform Snes = new() { Id = 1, Slug = "snes", FsSlug = "Nintendo SNES", Name = "SNES" };
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 8, 10, 0, 0, TimeSpan.Zero));
    private LibraryService _library = null!;

    private string DataDir => _dir.Combine("data");

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _library = await LibraryService.OpenAsync(LoadConfig(), DataDir, _clock, Ct);
        _library.IndexMedia = true;
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private AppConfig LoadConfig(string systems = "") =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Systems = new ConfigFile("systems.toml", systems),
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n[romm]\nurl = '{Server}'\n"),
        }).Config;

    private string Rom(string relPath) => _dir.File("ROMs/" + relPath, "rom");

    private static RommRom File(int id, string name, string updated = "2026-12-01T10:00:00+00:00") => new()
    {
        Id = id, PlatformId = 1, FsName = name, FullPath = "roms/Nintendo SNES/" + name, HasSimpleSingleFile = true, FsSizeBytes = 512,
        UpdatedAt = updated, Name = Path.GetFileNameWithoutExtension(name).Split(" (")[0], CrcHash = "cafef00d", Md5Hash = "md5", Sha1Hash = "sha1",
        Summary = "About " + name,
    };

    private static RommRom Folder(int id, string name, params string[] files) => new()
    {
        Id = id, PlatformId = 1, FsName = name, FullPath = "roms/Nintendo SNES/" + name, HasMultipleFiles = true, UpdatedAt = "2026-12-01T10:00:00+00:00",
        Files = [.. files.Select((f, i) => new RommFile { Id = (id * 10) + i, FileName = f, FullPath = $"roms/Nintendo SNES/{name}/{f}" })],
    };

    private Task<RommApplyResult> Apply(params RommRom[] roms) => _library.ApplyRommAsync(new RommSnapshot([Snes], roms), null, Ct);

    private async Task<string[]> Titles(string system = "snes") =>
        (await _library.GetGamesAsync(system, Ct)).Games.Select(g => g.Title).ToArray();

    private async Task<GameDetails> Details(string pathKey) => (await _library.GetGameAsync(new GameKey("snes", pathKey), Ct))!;

    [Fact]
    public async Task The_servers_games_show_only_while_it_is_online()
    {
        Rom("snes/Super Mario World (USA).sfc");
        await _library.RescanAsync(null, null, Ct);

        var result = await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc"));

        Assert.Equal((2, 0, 0), (result.Library.Added, result.Library.Updated, result.Library.Removed));
        Assert.Equal(["Super Mario World"], await Titles());
        Assert.Equal(1, (await _library.GetSystemsAsync(Ct)).Single(s => s.SystemId == "snes").GameCount);

        _library.ShowRemote = true;
        Assert.Equal(["F-Zero", "Pilotwings", "Super Mario World"], await Titles());
        Assert.Equal(3, (await _library.GetSystemsAsync(Ct)).Single(s => s.SystemId == "snes").GameCount);
        Assert.Equal(3, (await _library.GetAllGamesAsync(default, Ct)).Count);
    }

    [Fact]
    public async Task A_remote_game_has_RomMs_title_metadata_hashes_and_where_it_would_be_downloaded()
    {
        await Apply(File(1, "F-Zero (USA).sfc"));

        var game = await Details("f-zero (usa).sfc");

        Assert.True(game.Remote);
        Assert.Equal((1L, "F-Zero", "About F-Zero (USA).sfc", "romm", 512L), (game.RommId, game.Title, game.Metadata!.Description, game.Metadata.Source, game.SizeBytes));
        Assert.Equal(Path.Combine(_dir.Path, "ROMs", "snes", "F-Zero (USA).sfc"), game.RomPath);
        Assert.Equal("USA", game.Region);
    }

    [Fact]
    public async Task A_remote_games_region_is_its_file_names_tag_else_RomMs_and_the_grid_reads_it_as_codes()
    {
        // A6 region_templates go by it: RomM keeps a Japanese Saturn game in its one Saturn platform, and its region
        // gives it the jewel case.
        _library.ShowRemote = true;
        await Apply(File(1, "F-Zero (Japan).sfc") with { Regions = ["us"] }, File(2, "Pilotwings.sfc") with { Regions = ["jp", "Unlicensed"] }, File(3, "Mario Paint.sfc"));

        Assert.Equal("Japan", (await Details("f-zero (japan).sfc")).Region);
        Assert.Equal("jp, Unlicensed", (await Details("pilotwings.sfc")).Region);
        Assert.Null((await Details("mario paint.sfc")).Region);
        var codes = (await _library.GetGamesAsync("snes", Ct)).Games.ToDictionary(g => g.Title, g => g.Regions);
        Assert.Equal(new Dictionary<string, string?> { ["F-Zero"] = "jp", ["Pilotwings"] = "jp", ["Mario Paint"] = null }, codes);
        Assert.All(await _library.GetAllGamesAsync(default, Ct), r => Assert.Equal(codes[r.Game.Title], r.Game.Regions));

        // RomM's regions changing changes the row, though nothing else did.
        var result = await Apply(File(1, "F-Zero (Japan).sfc") with { Regions = ["us"] }, File(2, "Pilotwings.sfc") with { Regions = ["eu"] }, File(3, "Mario Paint.sfc"));
        Assert.Equal((0, 1), (result.Library.Added, result.Library.Updated));
        Assert.Equal("eu", (await Details("pilotwings.sfc")).Region);
    }

    [Fact]
    public async Task Every_list_says_which_games_are_only_on_the_server()
    {
        Rom("snes/Super Mario World (USA).sfc");
        Rom("nes/Metroid (USA).nes");
        await _library.RescanAsync(null, null, Ct);
        _library.ShowRemote = true;
        await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Super Mario World (USA).sfc"));
        foreach (var path in (string[])["f-zero (usa).sfc", "super mario world (usa).sfc"])
        {
            var key = new GameKey("snes", path);
            await _library.SetFavouriteAsync(key, true, Ct);
            var session = await _library.BeginSessionAsync(key, "retroarch", string.Empty, _clock.GetUtcNow(), Ct);
            await _library.EndSessionAsync(new PlaySessionEnd(session, key, _clock.GetUtcNow(), TimeSpan.FromMinutes(5), 0, true), Ct);
        }

        (string, bool)[] snes = [("F-Zero", true), ("Super Mario World", false)];
        Assert.Equal(snes, (await _library.GetGamesAsync("snes", Ct)).Games.Select(g => (g.Title, g.Remote)));
        Assert.Equal(snes, Remote(await _library.GetFavouritesAsync(default, Ct)));
        Assert.Equal(snes, Remote(await _library.GetRecentlyPlayedAsync(10, Ct)));
        (string, bool)[] all = [snes[0], ("Metroid", false), snes[1]];
        Assert.Equal(all, Remote(await _library.GetAllGamesAsync(default, Ct)));
        Assert.Equal(all, Remote(await _library.GetGamesAsync(["snes", "nes"], default, Ct)));

        static IEnumerable<(string, bool)> Remote(IReadOnlyList<VirtualGameRow> rows) =>
            rows.Select(r => (r.Game.Title, r.Game.Remote)).Order();
    }

    [Fact]
    public async Task A_game_already_local_is_linked_and_not_shown_twice()
    {
        Rom("snes/F-Zero (USA).sfc");
        Rom("snes/Chrono Trigger (USA)/Chrono Trigger (USA).sfc");
        await _library.RescanAsync(null, null, Ct);
        _library.ShowRemote = true;

        var result = await Apply(File(1, "F-Zero (USA).sfc"), Folder(2, "Chrono Trigger (USA)", "Chrono Trigger (USA).sfc", "readme.txt"));

        Assert.Equal((0, 2), (result.Library.Added, result.Library.Linked));
        Assert.Equal(2, (await _library.GetGamesAsync("snes", Ct)).Games.Count);
        Assert.Equal(1L, (await Details("f-zero (usa).sfc")).RommId);
        Assert.False((await Details("f-zero (usa).sfc")).Remote);
        Assert.Equal(2L, (await Details("chrono trigger (usa)/chrono trigger (usa).sfc")).RommId);
    }

    [Fact]
    public async Task A_rescan_keeps_remote_games_and_a_file_found_at_one_makes_it_local_keeping_its_id_and_favourite()
    {
        await Apply(File(1, "F-Zero (USA).sfc"));
        var before = await Details("f-zero (usa).sfc");
        await _library.SetFavouriteAsync(before.Key, true, Ct);

        await _library.RescanAsync(null, null, Ct);
        Assert.True((await Details("f-zero (usa).sfc")).Remote);

        Rom("snes/F-Zero (USA).sfc");
        var summary = await _library.RescanAsync(null, null, Ct);

        var after = await Details("f-zero (usa).sfc");
        Assert.Equal((before.GameId, false, true, 1L), (after.GameId, after.Remote, after.IsFavourite, after.RommId));
        Assert.Equal((0, 1), (summary.Added, summary.Updated));
        Assert.Equal(["F-Zero"], await Titles());
    }

    [Fact]
    public async Task A_remote_game_the_server_dropped_goes_and_a_local_one_loses_its_link()
    {
        Rom("snes/F-Zero (USA).sfc");
        await _library.RescanAsync(null, null, Ct);
        await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc"));

        var result = await Apply();

        Assert.Equal(1, result.Library.Removed);
        Assert.Null(await _library.GetGameAsync(new GameKey("snes", "pilotwings (usa).sfc"), Ct));
        Assert.Null((await Details("f-zero (usa).sfc")).RommId);
    }

    [Fact]
    public async Task A_changed_ROM_is_written_again_and_an_unchanged_one_isnt()
    {
        await Apply(File(1, "F-Zero (USA).sfc"));

        Assert.Equal(0, (await Apply(File(1, "F-Zero (USA).sfc"))).Library.Updated);
        Assert.Equal(1, (await Apply(File(1, "F-Zero (USA).sfc", "2026-12-08T09:00:00+00:00"))).Library.Updated);
    }

    [Fact]
    public async Task A_remote_games_age_ratings_are_stored_even_when_they_come_with_no_change_to_the_ROM()
    {
        // A catalogue from before RomFields 4 had none; the ROM's next copy has them, with the same time.
        await Apply(File(1, "F-Zero (USA).sfc"));
        Assert.Empty((await Details("f-zero (usa).sfc")).Metadata!.AgeRatings);
        var rated = File(1, "F-Zero (USA).sfc") with
        {
            IgdbMetadata = new RommMediaPaths { AgeRatings = [new RommAgeRating { Category = "ESRB", Rating = "E" }] },
            LaunchboxMetadata = new RommMediaPaths { Esrb = "T - Teen" },
        };

        Assert.Equal(1, (await Apply(rated)).Library.Updated);
        Assert.Equal([new AgeRating("esrb", "E")], (await Details("f-zero (usa).sfc")).Metadata!.AgeRatings);   // IGDB's before LaunchBox's
        Assert.Equal(0, (await Apply(rated)).Library.Updated);
    }

    [Fact]
    public async Task A_system_with_show_remote_off_shows_none_of_the_servers_games_but_keeps_its_own_linked()
    {
        Rom("snes/F-Zero (USA).sfc");
        await _library.RescanAsync(null, null, Ct);
        _library.ShowRemote = true;
        _library.Config = LoadConfig("[systems.snes]\nshow_remote = false\n");

        var hidden = await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc"));

        Assert.Equal((0, 1), (hidden.Library.Added, hidden.Library.Linked));
        Assert.Equal(["F-Zero"], await Titles());
        Assert.Equal(1L, (await Details("f-zero (usa).sfc")).RommId);

        _library.Config = LoadConfig();
        var shown = await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc"));

        Assert.Equal(1, shown.Library.Added);
        Assert.Equal(["F-Zero", "Pilotwings"], await Titles());

        _library.Config = LoadConfig("[systems.snes]\nshow_remote = false\n");
        Assert.Equal(1, (await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc"))).Library.Removed);
    }

    [Fact]
    public async Task A_remote_games_art_in_the_media_folder_is_indexed_and_survives_a_rescan()
    {
        _dir.File("data/media/snes/covers/F-Zero (USA).png");
        System.IO.File.WriteAllBytes(_dir.Combine("data", "media", "snes", "covers", "F-Zero (USA).png"), TestImages.Png(64, 64));
        await Apply(File(1, "F-Zero (USA).sfc"));
        _library.ShowRemote = true;
        Assert.NotNull((await _library.GetGamesAsync("snes", Ct)).Games.Single().CoverPath);

        await _library.RescanAsync(null, null, Ct);

        Assert.NotNull((await _library.GetGamesAsync("snes", Ct)).Games.Single().CoverPath);
    }

    [Fact]
    public async Task Only_remote_games_added_or_changed_have_their_media_indexed_again()
    {
        Rom("snes/F-Zero (USA).sfc");
        await _library.RescanAsync(null, null, Ct);

        var added = await Apply(File(2, "Pilotwings (USA).sfc"));
        var linked = await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc"));
        var changed = await Apply(File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc", "2026-12-08T09:00:00+00:00"));

        Assert.Equal([new GameKey("snes", "pilotwings (usa).sfc")], added.Library.Written);
        Assert.Equal(1, linked.Library.Linked);
        Assert.Empty(linked.Library.Written);
        Assert.Equal([new GameKey("snes", "pilotwings (usa).sfc")], changed.Library.Written);
    }

    [Theory]
    [InlineData(1)]
    [InlineData(17)]
    public async Task A_syncs_remote_games_get_their_art_whether_looked_up_by_name_or_by_listing_the_folder(int games)
    {
        // Up to 16 of a system's games are looked up by name; more list its media folders.
        _dir.File("data/media/snes/covers/Game 0 (USA).png");
        System.IO.File.WriteAllBytes(_dir.Combine("data", "media", "snes", "covers", "Game 0 (USA).png"), TestImages.Png(64, 64));
        _library.ShowRemote = true;

        var result = await Apply([.. Enumerable.Range(0, games).Select(i => File(i + 1, $"Game {i} (USA).sfc"))]);

        Assert.Equal(games, result.Library.Written.Count);
        Assert.NotNull((await _library.GetGamesAsync("snes", Ct)).Games.Single(g => g.Title == "Game 0").CoverPath);
    }

    [Fact]
    public async Task Scrape_all_missing_leaves_remote_games_to_RomMs_art()
    {
        await Apply(File(1, "F-Zero (USA).sfc"));

        using var connection = Sqlite.Open(Path.Combine(DataDir, LibraryService.LibraryFileName));
        Assert.Empty(Launcher.Core.Scraping.ScrapeStore.MissingGames(connection, _library.Config));
    }

    [Fact]
    public async Task A_rebuild_brings_the_remote_games_back_from_the_catalogue_as_they_were()
    {
        Rom("snes/Super Mario World (USA).sfc");
        Rom("snes/F-Zero (USA).sfc");
        await _library.RescanAsync(null, null, Ct);
        var snapshot = new RommSnapshot([Snes], [File(1, "F-Zero (USA).sfc"), File(2, "Pilotwings (USA).sfc"), Folder(3, "Chrono Trigger (USA)", "Chrono Trigger (USA).sfc")]);
        using (var catalogue = RommCatalogue.Open(RommCatalogue.PathIn(DataDir), Server))
        {
            catalogue.Write(snapshot.Platforms, snapshot.Roms, []);
        }

        await _library.ApplyRommAsync(snapshot, null, Ct);
        var incremental = Dump();

        await _library.RebuildAsync(null, Ct);

        Assert.Equal(incremental, Dump());
    }

    /// <summary>The library's games and systems, with what RomM put there, without ids.</summary>
    private string Dump()
    {
        using var connection = Sqlite.Open(Path.Combine(DataDir, LibraryService.LibraryFileName));
        var dump = new StringBuilder();
        foreach (var sql in (ReadOnlySpan<string>)
        [
            "SELECT system_id, game_count, remote_count FROM systems ORDER BY system_id",
            """
            SELECT g.system_id, d.path, d.position, g.rel_path, g.size_bytes, g.title, g.remote, g.romm_id, g.crc32, mt.description, mt.source
            FROM games g JOIN rom_dirs d ON d.dir_id = g.dir_id LEFT JOIN metadata mt ON mt.game_id = g.game_id
            ORDER BY g.system_id, g.path_key
            """,
        ])
        {
            using var command = connection.CreateCommand();
            command.CommandText = sql;
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                for (var i = 0; i < reader.FieldCount; i++)
                {
                    dump.Append(reader.IsDBNull(i) ? "NULL" : Convert.ToString(reader.GetValue(i), CultureInfo.InvariantCulture)).Append('|');
                }

                dump.Append('\n');
            }
        }

        return dump.ToString();
    }
}
