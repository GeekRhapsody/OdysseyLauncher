namespace Launcher.Core.Theming;

/// <summary>Which of a system's templates a game shows by its regions (A6 <c>region_templates</c>, 2026-12-09).</summary>
public static class RegionTemplates
{
    /// <summary>
    /// The template a game of <paramref name="codes"/> (its region codes, <c>us,jp</c>) shows: the one all its regions
    /// have, when they have the same; else <paramref name="system"/>, the system's. A region <paramref name="byRegion"/>
    /// lacks has the system's, so a <c>(USA, Europe)</c> Dreamcast game, its <c>us</c> mapped and <c>eu</c> not, keeps the
    /// system's. Allocates nothing: the grid calls it for every game it binds.
    /// </summary>
    public static T Pick<T>(string? codes, Dictionary<string, T>? byRegion, T system)
        where T : IEquatable<T>
    {
        if (codes is null || byRegion is null || byRegion.Count == 0)
        {
            return system;
        }

        var lookup = byRegion.GetAlternateLookup<ReadOnlySpan<char>>();
        var span = codes.AsSpan();
        var picked = system;
        var first = true;
        foreach (var range in span.Split(','))
        {
            var template = lookup.TryGetValue(span[range], out var found) ? found : system;
            if (!first && !template.Equals(picked))
            {
                return system;
            }

            picked = template;
            first = false;
        }

        return picked;
    }
}
