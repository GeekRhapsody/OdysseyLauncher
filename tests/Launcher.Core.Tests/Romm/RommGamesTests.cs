using Launcher.Core.Config;
using Launcher.Core.Romm;
using Launcher.Core.Scanning;

namespace Launcher.Core.Tests.Romm;

/// <summary>RomM's platforms as systems, and its ROMs as the games a scan of their downloaded files would find (A5 RomM).</summary>
public class RommGamesTests
{
    private static AppConfig Config(string settings = "", string systems = "") =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = Path.Combine(Path.GetTempPath(), "odyssey-home"),
            ConfigDir = Path.Combine(Path.GetTempPath(), "odyssey-home", "config"),
            Settings = new ConfigFile("user/settings.toml", settings),
            Systems = new ConfigFile("user/systems.toml", systems),
            DefaultEmulators = BuiltInDefaults.Read(BuiltInDefaults.WindowsEmulatorsFileName),
            FileExists = _ => true,
        }).Config;

    private static RommPlatform Platform(int id, string slug, string folder, int? igdb = null, int? ss = null) =>
        new() { Id = id, Slug = slug, FsSlug = folder, Name = folder, IgdbId = igdb, SsId = ss };

    private static string? SystemOf(RommPlatform platform, AppConfig? config = null) =>
        RommPlatformMap.Map([platform], config ?? Config()).Systems.TryGetValue(platform.Id, out var system) ? system.Id : null;

    // ---- Platforms -----------------------------------------------------------------------------

    [Fact]
    public void A_platform_is_matched_by_its_slug_or_folder_as_a_systems_id_or_alias()
    {
        Assert.Equal("dreamcast", SystemOf(Platform(1, "dc", "Sega Dreamcast")));
        Assert.Equal("mastersystem", SystemOf(Platform(2, "sms", "Sega Master System")));
        Assert.Equal("ps2", SystemOf(Platform(3, "playstation-2", "ps2")));
    }

    [Fact]
    public void Else_by_its_IGDB_then_its_ScreenScraper_id()
    {
        Assert.Equal("atarilynx", SystemOf(Platform(1, "lynx", "Atari Lynx", igdb: 61, ss: 28)));
        Assert.Equal("windows3x", SystemOf(Platform(2, "win3x", "Microsoft Windows 3.x", ss: 136)));
    }

    [Fact]
    public void A_regional_variant_gives_way_to_the_system_it_varies_which_shares_its_ids()
    {
        // Dreamcast's IGDB id is dreamcastnajp's too.
        Assert.Equal("dreamcast", SystemOf(Platform(1, "segadc", "Sega DC", igdb: 23)));
    }

    [Fact]
    public void Romm_platforms_in_settings_choose_a_system_or_leave_a_platform_out()
    {
        var config = Config("""
            [romm.platforms]
            gp32 = "gb"
            dc = ""
            browser = "nothing"
            """);

        var mapping = RommPlatformMap.Map(
            [Platform(1, "gp32", "GamePark GP32", ss: 101), Platform(2, "dc", "Sega Dreamcast"), Platform(3, "browser", "Browser")], config);

        Assert.Equal("gb", mapping.Systems[1].Id);
        Assert.Equal(["left out in [romm.platforms]", "[romm.platforms] names 'nothing', which isn't an enabled system"], mapping.Unmapped.Select(u => u.Why));
    }

    [Fact]
    public void A_platform_no_system_has_isnt_shown_and_says_where_to_choose_one()
    {
        var mapping = RommPlatformMap.Map([Platform(1, "pippin", "Apple Pippin")], Config());

        Assert.Empty(mapping.Systems);
        Assert.Contains("Settings > Library > RomM", Assert.Single(mapping.Unmapped).Why, StringComparison.Ordinal);
    }

    [Fact]
    public void RomMs_GP32_is_the_GP32_and_its_Browser_platform_is_Flash()
    {
        // As the owner's server has them (2026-12-09): Browser by IGDB's "Web browser" platform, 82.
        Assert.Equal("gp32", SystemOf(Platform(1, "gp32", "GamePark GP32", ss: 101)));
        Assert.Equal("flash", SystemOf(Platform(2, "browser", "Adobe Flash", igdb: 82)));
    }

    [Fact]
    public void RomMs_Windows_and_Steam_platforms_are_Windows_and_Steam_whatever_their_folders()
    {
        // Their IGDB and ScreenScraper ids are Desktop Apps' too, so only the slug tells them apart.
        Assert.Equal("windows", SystemOf(Platform(1, "win", "PC Games", igdb: 6, ss: 138)));
        Assert.Equal("steam", SystemOf(Platform(2, "steam", "Steam Library", igdb: 6, ss: 138)));
    }

    [Theory]
    [InlineData("atari-xegs", null, 43, "atarixe")]
    [InlineData("dragon-32-slash-64", 153, 91, "dragon32")]
    [InlineData("thomson-mo5", 156, 141, "moto")]
    [InlineData("thomson-to", null, 141, "moto")]
    [InlineData("win9x", null, 138, "windows9x")]
    [InlineData("apple-iigs", 115, 51, "apple2gs")]
    [InlineData("zx-spectrum-next", null, null, "zxnext")]
    [InlineData("handheld-electronic-lcd", 411, null, "lcdgames")]
    [InlineData("msx2plus", null, 117, "msx2")]
    public void RomMs_platforms_whose_ids_fit_several_systems_or_none_match_by_their_slug(string slug, int? igdb, int? ss, string system)
    {
        // RomM 5.5.2's slugs and ids (its IGDB and ScreenScraper platform lists): without the alias, each is unmatched.
        Assert.Equal(system, SystemOf(Platform(1, slug, "Some Folder", igdb, ss)));
    }

    [Fact]
    public void RomMs_Sega_Pico_and_PET_are_ours_and_its_pico_slug_stays_PICO_8()
    {
        // RomM's ids for them (2026-12-13). Its slug "pico" is PICO-8, which is why the Sega Pico's id isn't Batocera's "pico".
        Assert.Equal("segapico", SystemOf(Platform(1, "sega-pico", "Sega Pico", igdb: 339, ss: 250)));
        Assert.Equal("pet", SystemOf(Platform(2, "cpet", "Commodore PET", igdb: 90, ss: 240)));
        Assert.Equal("pico8", SystemOf(Platform(3, "pico", "PICO-8", ss: 234)));
    }

    // ---- ROMs as games -----------------------------------------------------------------------------

    private static (RommPlatform Platform, SystemConfig System, GlobPattern[] Excludes) Dreamcast(AppConfig? config = null)
    {
        var system = (config ?? Config()).FindSystem("dreamcast")!;
        return (Platform(16, "dc", "Sega Dreamcast"), system, [.. system.Exclude.Select(GlobPattern.Create)]);
    }

    private static RommRom Folder(string name, params string[] files) => new()
    {
        Id = 1,
        PlatformId = 16,
        FsName = name,
        FullPath = "roms/Sega Dreamcast/" + name,
        HasMultipleFiles = true,
        Files = [.. files.Select((f, i) => new RommFile { Id = i, FileName = f, FullPath = $"roms/Sega Dreamcast/{name}/{f}", Sha1Hash = "sha1-" + f })],
    };

    [Fact]
    public void A_single_file_is_a_game_at_its_path_under_the_platforms_folder_with_its_hashes_and_metadata()
    {
        var (platform, system, excludes) = Dreamcast();
        var rom = new RommRom
        {
            Id = 7, PlatformId = 16, FsName = "Rez (Japan).chd", FullPath = "roms/Sega Dreamcast/Japan/Rez (Japan).chd", HasSimpleSingleFile = true,
            FsSizeBytes = 123, Name = "Rez", CrcHash = "0badf00d", UpdatedAt = "2026-12-08T22:17:50+00:00",
            Metadatum = new RommMetadatum { Genres = ["Shooter", "Music"], FirstReleaseDate = 974246400000, AverageRating = 85, PlayerCount = "1" },
        };

        var game = RommGames.Predict(rom, platform, system, excludes)!;

        Assert.Equal(("Japan/Rez (Japan).chd", "japan/rez (japan).chd", 7, 123L, "Rez", "0badf00d"), (game.RelPath, game.PathKey, game.RommId, game.SizeBytes, game.Title, game.Crc32));
        Assert.Null(game.Folder);
        Assert.Equal(("2000-11-15", "Shooter, Music", 0.85, "1"), (game.Metadata.ReleaseDate, game.Metadata.Genre, game.Metadata.Rating, game.Metadata.Players));
        Assert.Equal(DateTimeOffset.Parse("2026-12-08T22:17:50+00:00", System.Globalization.CultureInfo.InvariantCulture).ToUnixTimeMilliseconds(), game.UpdatedMs);
    }

    [Fact]
    public void A_folder_is_the_file_a_scan_would_list_its_playlist_first()
    {
        var (platform, system, excludes) = Dreamcast();

        var game = RommGames.Predict(Folder("Shenmue (Europe)", "Shenmue (Europe) (Disc 1).chd", "Shenmue (Europe) (Disc 2).chd", "Shenmue (Europe).m3u"), platform, system, excludes)!;

        Assert.Equal(("Shenmue (Europe)/Shenmue (Europe).m3u", "shenmue (europe)", "sha1-Shenmue (Europe).m3u"), (game.RelPath, game.Folder, game.Sha1));
    }

    [Fact]
    public void Folders_a_scan_wouldnt_list_are_left_out_as_ES_DEs_media_folders_are()
    {
        var (platform, system, excludes) = Dreamcast();

        Assert.Null(RommGames.Predict(Folder("videos", "Rez-video.mp4"), platform, system, excludes));
        Assert.Null(RommGames.Predict(Folder("images", "Rez-image.png"), platform, system, excludes));
    }

    [Fact]
    public void A_ROM_missing_from_RomMs_disk_or_on_a_platform_no_system_takes_isnt_a_game()
    {
        var (platform, _, _) = Dreamcast();
        var missing = new RommRom { Id = 1, PlatformId = 16, FsName = "Rez.chd", FullPath = "roms/Sega Dreamcast/Rez.chd", HasSimpleSingleFile = true, MissingFromFs = true };
        var elsewhere = missing with { Id = 2, PlatformId = 99, MissingFromFs = false };
        var snapshot = new RommSnapshot([platform, Platform(99, "pippin", "Apple Pippin")], [missing, elsewhere]);

        Assert.Empty(RommGames.From(snapshot, RommPlatformMap.Map(snapshot.Platforms, Config())));
    }

    [Fact]
    public void RomMs_other_layout_has_the_platform_folder_before_roms()
    {
        var (platform, system, excludes) = Dreamcast();
        var rom = new RommRom { Id = 1, PlatformId = 16, FsName = "Rez.chd", FullPath = "Sega Dreamcast/roms/Rez.chd", HasSimpleSingleFile = true };

        Assert.Equal("Rez.chd", RommGames.Predict(rom, platform, system, excludes)!.RelPath);
    }

    [Theory]
    [InlineData("Game.ps3/PS3_GAME/USRDIR/EBOOT.BIN", "Game.ps3")]
    [InlineData("Sub/Game.iso", "Sub/Game.iso")]
    [InlineData("Game.txt", null)]
    [InlineData("images/Game.iso", null)]
    public void A_scan_lists_a_file_or_the_folder_game_holding_it(string path, string? expected)
    {
        var system = Config().FindSystem("ps3")! with { Extensions = [".ps3", ".iso"] };

        Assert.Equal(expected, RomScanner.GameFor(system, [.. system.Exclude.Select(GlobPattern.Create)], path));
    }

    [Fact]
    public void A_system_that_isnt_scanned_recursively_lists_only_its_top_level()
    {
        var system = Config("", "[systems.dreamcast]\nrecursive = false\n").FindSystem("dreamcast")!;

        Assert.Null(RomScanner.GameFor(system, [], "Japan/Rez.chd"));
        Assert.Equal("Rez.chd", RomScanner.GameFor(system, [], "Rez.chd"));
    }
}
