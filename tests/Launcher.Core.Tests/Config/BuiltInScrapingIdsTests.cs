using Launcher.Core.Config;

namespace Launcher.Core.Tests.Config;

/// <summary>The built-in systems' scraping ids (systems.toml), checked against each other.</summary>
public class BuiltInScrapingIdsTests
{
    // Systems that share their IGDB platform by design: IGDB files every PC game under Windows, and every arcade
    // board under Arcade.
    // The Mega-CD and the Sega CD are one console, sold in two regions as two systems (A5 Regions).
    private static readonly string[][] SharedIgdbPlatforms = [["desktop", "steam", "windows"], ["arcade", "fbneo", "mame"], ["megacd", "segacd"]];

    private static IReadOnlyList<SystemConfig> BuiltInSystems() =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = Path.Combine(Path.GetTempPath(), "odyssey-home"),
            ConfigDir = Path.Combine(Path.GetTempPath(), "odyssey-home", "config"),
            DefaultEmulators = BuiltInDefaults.Read(BuiltInDefaults.WindowsEmulatorsFileName),
            FileExists = _ => true,
        }).Config.Systems;

    [Fact]
    public void No_two_consoles_share_an_IGDB_platform()
    {
        // ColecoVision had the Mega Drive's 29 and Intellivision the 32X's 30 (written from memory; found against
        // RomM's IGDB table on 2026-12-08), so IGDB lookups for their games searched the wrong console.
        var byPlatform = BuiltInSystems()
            .SelectMany(s => (s.IgdbPlatforms ?? []).Select(platform => (Platform: platform, Console: s.Id)))
            .GroupBy(p => p.Platform);

        foreach (var platform in byPlatform)
        {
            var consoles = platform.Select(p => p.Console).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToArray();
            Assert.True(
                consoles.Length == 1 || SharedIgdbPlatforms.Any(shared => shared.SequenceEqual(consoles)),
                $"IGDB platform {platform.Key} is on {string.Join(", ", consoles)}");
        }
    }

    [Fact]
    public void ColecoVision_and_Intellivision_have_their_own_IGDB_platforms()
    {
        var systems = BuiltInSystems().ToDictionary(s => s.Id);

        Assert.Equal([68], systems["colecovision"].IgdbPlatforms);
        Assert.Equal([67], systems["intellivision"].IgdbPlatforms);
    }
}
