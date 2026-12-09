using System.Collections.Concurrent;

namespace Launcher.Core.Scraping;

/// <summary>
/// Region names and codes as ScreenScraper's region codes (<see cref="ScreenScraperScraper.KnownRegions"/>), the codes
/// <c>[scraping] regions</c> and a theme's <c>region_templates</c> use: LaunchBox's region names, No-Intro's and
/// Redump's file name tags, GoodTools' letters, and RomM's <c>regions</c>, which hold either codes or names.
/// </summary>
public static class RegionCodes
{
    private static readonly Dictionary<string, string> Names = new(StringComparer.OrdinalIgnoreCase)
    {
        // LaunchBox's names.
        ["World"] = "wor", ["North America"] = "us", ["United States"] = "us", ["Canada"] = "ca", ["Europe"] = "eu",
        ["United Kingdom"] = "uk", ["Germany"] = "de", ["France"] = "fr", ["Spain"] = "sp", ["Italy"] = "it",
        ["The Netherlands"] = "nl", ["Sweden"] = "se", ["Finland"] = "fi", ["Norway"] = "no", ["Greece"] = "gr",
        ["Russia"] = "ru", ["Japan"] = "jp", ["Asia"] = "asi", ["China"] = "cn", ["Korea"] = "kr",
        ["Australia"] = "au", ["Oceania"] = "oce", ["Brazil"] = "br",

        // No-Intro's and Redump's, where they differ.
        ["USA"] = "us", ["UK"] = "uk", ["Netherlands"] = "nl", ["Taiwan"] = "tw", ["Portugal"] = "pt", ["New Zealand"] = "nz",
        ["Denmark"] = "dk", ["Poland"] = "pl",

        // GoodTools' letters.
        ["U"] = "us", ["E"] = "eu", ["J"] = "jp", ["W"] = "wor", ["K"] = "kr", ["F"] = "fr", ["G"] = "de", ["S"] = "sp",
        ["I"] = "it", ["NL"] = "nl", ["SW"] = "se", ["B"] = "br", ["Ch"] = "cn",
    };

    /// <summary>GoodTools' tags for several regions. "EU" isn't one: it's ScreenScraper's (and RomM's) code for Europe.</summary>
    private static readonly Dictionary<string, string> Several = new(StringComparer.OrdinalIgnoreCase)
    {
        ["UE"] = "us,eu", ["JU"] = "jp,us", ["UJ"] = "us,jp", ["JE"] = "jp,eu", ["JUE"] = "jp,us,eu",
    };

    private static readonly HashSet<string> Codes = new(
        ScreenScraperScraper.KnownRegions.Select(r => r.Code).Concat(Names.Values), StringComparer.OrdinalIgnoreCase);

    // A library has few distinct tags, and the grid queries normalise one a game, so each is worked out once.
    private static readonly ConcurrentDictionary<string, string?> Normalised = new(StringComparer.Ordinal);

    /// <summary>Whether <paramref name="code"/> is one of ScreenScraper's region codes this knows.</summary>
    public static bool IsCode(string code) => Codes.Contains(code);

    /// <summary>A region's code: <paramref name="region"/> is a name or a code; null when it's neither (a tag such as "Unlicensed").</summary>
    public static string? CodeOf(string region)
    {
        ArgumentNullException.ThrowIfNull(region);
        var trimmed = region.Trim();
        return Names.TryGetValue(trimmed, out var code) ? code
            : Codes.Contains(trimmed) ? trimmed.ToLowerInvariant()
            : null;
    }

    /// <summary>
    /// A region tag as written (a file name's <c>USA, Europe</c>, RomM's <c>jp</c> or <c>Japan</c>) as its codes, in
    /// order, each once, separated by commas (<c>us,eu</c>); null when it names no region.
    /// </summary>
    public static string? Normalise(string? tag) =>
        string.IsNullOrWhiteSpace(tag) ? null : Normalised.GetOrAdd(tag, Work);

    private static string? Work(string tag)
    {
        var codes = new List<string>();
        foreach (var part in tag.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries))
        {
            var found = Several.TryGetValue(part, out var several) ? several.Split(',') : CodeOf(part) is { } code ? [code] : [];
            foreach (var one in found)
            {
                if (!codes.Contains(one))
                {
                    codes.Add(one);
                }
            }
        }

        return codes.Count == 0 ? null : string.Join(',', codes);
    }
}
