using System.Globalization;
using System.Text.Json.Nodes;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Media;

namespace Launcher.Core.Romm;

/// <summary>Where saving a game to RomM goes, worked out from the catalogue without the network.</summary>
/// <param name="RomId">The ROM it changes; null when it adds one to <paramref name="Platform"/>.</param>
/// <param name="RomName">That ROM's name on the server, when the catalogue has it.</param>
/// <param name="Problem">Why it can't be saved; null when it can.</param>
public sealed record RommSaveTarget(int? RomId, string? RomName, RommPlatform? Platform, string? Problem);

/// <summary>What a save did.</summary>
/// <param name="Added">The server didn't have the game: it was added, with no file.</param>
/// <param name="Fields">The fields sent, as the launcher names them ("title", "release date").</param>
/// <param name="Media">The media kinds sent: the cover, the manual, or neither.</param>
/// <param name="FieldsLeft">The fields the game has that RomM's API doesn't take ("players"): RomM gets them from its own scrapers.</param>
/// <param name="MediaLeft">The media kinds the game has that RomM's API doesn't take (screenshots, say).</param>
public sealed record RommSaveOutcome(
    int RomId, bool Added, IReadOnlyList<string> Fields, IReadOnlyList<string> Media, IReadOnlyList<string> FieldsLeft, IReadOnlyList<string> MediaLeft);

/// <summary>
/// Saving a game to RomM (A5 RomM, "Saving to RomM"), what needs no network: which ROM it goes to, and what of the
/// game is sent. Everything the launcher shows for the game goes (the owner's choice, 2026-12-09), scraped or the
/// user's, as far as RomM has a place for it. Pure.
/// </summary>
public static class RommSaving
{
    /// <summary>RomM's manual file types (<c>ALLOWED_MANUAL_EXTENSIONS</c>).</summary>
    private static readonly string[] ManualExtensions = [".pdf", ".md", ".txt"];

    private static readonly string[] DateFormats = ["yyyy-MM-dd", "yyyy-MM", "yyyy"];

    /// <summary>
    /// The ROM <paramref name="game"/> is, in order: its link from a sync (a remote game, or a local one at the same
    /// path); the one it was saved to before (<paramref name="linked"/>); a ROM of its system's platforms with its
    /// file's name; a game with no file there with its title (one an earlier save added). Else a new one goes on the
    /// system's platform (the one with the most ROMs, when several are), and without one it can't be saved.
    /// </summary>
    public static RommSaveTarget Target(GameDetails game, int? linked, RommSnapshot snapshot, AppConfig config)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(snapshot);
        ArgumentNullException.ThrowIfNull(config);
        if ((game.RommId is { } own ? (int)own : linked) is { } id)
        {
            return new RommSaveTarget(id, snapshot.Roms.FirstOrDefault(r => r.Id == id)?.Name, null, null);
        }

        var mapping = RommPlatformMap.Map(snapshot.Platforms, config);
        var platforms = snapshot.Platforms
            .Where(p => mapping.Systems.TryGetValue(p.Id, out var system) && system.Id == game.Key.SystemId)
            .OrderByDescending(p => p.RomCount)
            .ThenBy(p => p.Id)
            .ToList();
        var ids = platforms.Select(p => p.Id).ToHashSet();
        var fileName = Path.GetFileName(game.RelPath);
        var rom = snapshot.Roms.FirstOrDefault(r => ids.Contains(r.PlatformId) && !r.IsPhysical && !r.MissingFromFs && Same(r.FsName, fileName))
            ?? snapshot.Roms.FirstOrDefault(r => ids.Contains(r.PlatformId) && r.IsPhysical && (Same(r.FsName, game.Title) || Same(r.Name, game.Title)));
        if (rom is not null)
        {
            return new RommSaveTarget(rom.Id, rom.Name, null, null);
        }

        return platforms.Count > 0
            ? new RommSaveTarget(null, null, platforms[0], null)
            : new RommSaveTarget(null, null, null,
                $"Your RomM server has no platform for {config.FindSystem(game.Key.SystemId)?.Name ?? game.Key.SystemId}, or it's set to Not shown (Settings > Library > RomM > Platforms)");
    }

    /// <summary>
    /// The form <c>PUT /api/roms/{id}</c> takes for the game's title and metadata: the name, the description, and
    /// the genres, developer, publisher and release date in RomM's manual metadata (<paramref name="manual"/>, the
    /// ROM's as it is, so what the launcher doesn't set stays), which win over its providers'. Fields the game has no
    /// value for keep RomM's. RomM's API takes no players or rating: its own come from its scrapers.
    /// </summary>
    public static (List<KeyValuePair<string, string>> Fields, List<string> Saved, List<string> Left) Metadata(GameDetails game, JsonObject? manual)
    {
        ArgumentNullException.ThrowIfNull(game);
        var metadata = game.Metadata;
        var fields = new List<KeyValuePair<string, string>> { new("name", game.Title) };
        var saved = new List<string> { "title" };
        if (Blank(metadata?.Description) is { } description)
        {
            fields.Add(new("summary", description));
            saved.Add("description");
        }

        var merged = manual?.DeepClone().AsObject() ?? [];
        Set(merged, "genres", metadata?.Genre?.Split(',', StringSplitOptions.TrimEntries | StringSplitOptions.RemoveEmptyEntries), "genre", saved);

        // A developer or publisher stays whole: a company's name can have a comma ("Capcom Co., Ltd.").
        Set(merged, "developers", Blank(metadata?.Developer) is { } developer ? [developer] : null, "developer", saved);
        Set(merged, "publishers", Blank(metadata?.Publisher) is { } publisher ? [publisher] : null, "publisher", saved);
        if (DateTime.TryParseExact(metadata?.ReleaseDate, DateFormats, CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out var date))
        {
            merged["first_release_date"] = new DateTimeOffset(date, TimeSpan.Zero).ToUnixTimeMilliseconds();
            saved.Add("release date");
        }

        fields.Add(new("raw_manual_metadata", merged.ToJsonString()));
        var left = new List<string>();
        if (Blank(metadata?.Players) is not null)
        {
            left.Add("players");
        }

        if (metadata?.Rating is not null)
        {
            left.Add("rating");
        }

        return (fields, saved, left);
    }

    /// <summary>
    /// The game's media RomM's API takes, as their stored paths in the media folder: its cover, and its manual when
    /// it's a PDF, Markdown or text file; and the kinds it has that it doesn't. RomM stores logos, spines, videos and
    /// the rest only from its own scrapers' URLs (and drops a media URL a client sends that they didn't give it); its
    /// one screenshot upload puts the file in the ROM's own folder, moving a single-file ROM into a folder of its own,
    /// and doesn't make it the game's screenshot.
    /// </summary>
    public static (string? Cover, string? Manual, List<string> Left) Media(IReadOnlyList<GameMediaInfo> media)
    {
        ArgumentNullException.ThrowIfNull(media);
        string? cover = null;
        string? manual = null;
        var left = new List<string>();
        foreach (var item in media)
        {
            if (item.Kind == MediaKinds.Cover)
            {
                cover ??= item.Media.Path;
            }
            else if (item.Kind == MediaKinds.Manual && ManualExtensions.Contains(Path.GetExtension(item.Media.Path).ToLowerInvariant()))
            {
                manual ??= item.Media.Path;
            }
            else if (item.Kind != MediaKinds.Model && !left.Contains(item.Kind))
            {
                left.Add(item.Kind);
            }
        }

        return (cover, manual, left);
    }

    private static void Set(JsonObject merged, string key, string[]? values, string name, List<string> saved)
    {
        if (values is not { Length: > 0 })
        {
            return;
        }

        merged[key] = new JsonArray([.. values.Select(v => (JsonNode)v)]);
        saved.Add(name);
    }

    private static bool Same(string? a, string? b) => a is not null && string.Equals(a, b, StringComparison.OrdinalIgnoreCase);

    private static string? Blank(string? value) => string.IsNullOrWhiteSpace(value) ? null : value.Trim();
}
