using Launcher.Core.Config;

namespace Launcher.Core.Romm;

/// <summary>A platform no system takes, and why, for the settings page and the log.</summary>
public sealed record RommUnmapped(RommPlatform Platform, string Why);

/// <summary>Which system each RomM platform's games go in, by platform id; and the platforms none does.</summary>
public sealed record RommPlatformMapping(IReadOnlyDictionary<int, SystemConfig> Systems, IReadOnlyList<RommUnmapped> Unmapped);

/// <summary>
/// Matches RomM's platforms to the enabled systems (A5 RomM), in order: <c>[romm.platforms]</c> by the platform's slug;
/// its slug, then its folder's name, as a system's id or alias (RomM's slugs and ES-DE's names mostly agree); its IGDB
/// id in one system's <c>igdb_platforms</c>; its ScreenScraper id as one system's <c>screenscraper_id</c>. Where an id
/// fits several systems, a regional variant gives way to the system it varies (it shares its ids); still several,
/// the next way is tried. Nothing matched: the platform's games aren't shown. Pure.
/// </summary>
public static class RommPlatformMap
{
    public static RommPlatformMapping Map(IReadOnlyList<RommPlatform> platforms, AppConfig config)
    {
        ArgumentNullException.ThrowIfNull(platforms);
        ArgumentNullException.ThrowIfNull(config);
        var names = new Dictionary<string, SystemConfig>(StringComparer.OrdinalIgnoreCase);
        foreach (var system in config.Systems)
        {
            names.TryAdd(system.Id, system);
            foreach (var alias in system.Aliases)
            {
                names.TryAdd(alias, system);
            }
        }

        var systems = new Dictionary<int, SystemConfig>();
        var unmapped = new List<RommUnmapped>();
        foreach (var platform in platforms)
        {
            var (system, why) = Match(platform, config, names);
            if (system is null)
            {
                unmapped.Add(new RommUnmapped(platform, why));
            }
            else
            {
                systems[platform.Id] = system;
            }
        }

        return new RommPlatformMapping(systems, unmapped);
    }

    private static (SystemConfig? System, string Why) Match(RommPlatform platform, AppConfig config, Dictionary<string, SystemConfig> names)
    {
        if (platform.Slug is { } slug && config.Settings.Romm.Platforms.TryGetValue(slug, out var chosen))
        {
            return chosen.Length == 0 ? (null, "left out in [romm.platforms]")
                : config.FindSystem(chosen) is { } system ? (system, string.Empty)
                : (null, $"[romm.platforms] names '{chosen}', which isn't an enabled system");
        }

        if ((platform.Slug is { } name && names.TryGetValue(name, out var named)) || (platform.FsSlug is { } folder && names.TryGetValue(folder, out named)))
        {
            return (named, string.Empty);
        }

        var byIgdb = platform.IgdbId is { } igdb ? One(config.Systems.Where(s => s.IgdbPlatforms?.Contains(igdb) == true)) : null;
        if (byIgdb is not null)
        {
            return (byIgdb, string.Empty);
        }

        var byScreenScraper = platform.SsId is { } ss ? One(config.Systems.Where(s => s.ScreenScraperId == ss)) : null;
        return byScreenScraper is not null
            ? (byScreenScraper, string.Empty)
            : (null, "no system has its name or ids: choose one in Settings > Library > RomM > Platforms");
    }

    /// <summary>The one system among <paramref name="candidates"/>, a regional variant giving way to the rest; null for none, or several.</summary>
    private static SystemConfig? One(IEnumerable<SystemConfig> candidates)
    {
        var list = candidates.ToList();
        if (list.Count > 1)
        {
            list = list.FindAll(s => s.DefaultGroup is null);
        }

        return list.Count == 1 ? list[0] : null;
    }
}
