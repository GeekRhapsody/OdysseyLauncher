namespace Launcher.Core.Library;

/// <summary>One board's age rating for a game (ARCHITECTURE.md A4, "Age ratings").</summary>
/// <param name="Board">One of <see cref="AgeRatings.Boards"/>.</param>
/// <param name="Rating">The rating as its board writes it, of <see cref="AgeRatings.RatingsOf"/>.</param>
public sealed record AgeRating(string Board, string Rating);

/// <summary>
/// The age rating boards the library knows, each provider's spelling of their ratings read into one form, and the
/// <c>metadata.age_ratings</c> column (<c>pegi:12;esrb:T</c>). A rating of another board, or one a board doesn't have
/// ("Not Rated", "RP"), is dropped: providers' answers are outside input.
/// </summary>
public static class AgeRatings
{
    public const string Pegi = "pegi";
    public const string Esrb = "esrb";
    public const string Cero = "cero";
    public const string Usk = "usk";
    public const string Acb = "acb";
    public const string ClassInd = "classind";
    public const string Grac = "grac";

    /// <summary>Every board, in the order a game's ratings are kept.</summary>
    public static readonly IReadOnlyList<string> Boards = [Pegi, Esrb, Cero, Usk, Acb, ClassInd, Grac];

    /// <summary>Each board's ratings, mildest first, as the board writes them.</summary>
    private static readonly Dictionary<string, string[]> Ratings = new(StringComparer.Ordinal)
    {
        [Pegi] = ["3", "7", "12", "16", "18"],
        [Esrb] = ["EC", "E", "E10", "T", "M", "AO"],
        [Cero] = ["A", "B", "C", "D", "Z"],
        [Usk] = ["0", "6", "12", "16", "18"],
        [Acb] = ["G", "PG", "M", "MA15", "R18", "RC"],
        [ClassInd] = ["L", "10", "12", "14", "16", "18"],
        [Grac] = ["ALL", "12", "15", "18"],
    };

    /// <summary>
    /// Providers' names for the boards, compacted (<see cref="Compact"/>): IGDB's <c>CLASS_IND</c>, and Steam's
    /// <c>DEJUS</c> and the older DJCTQ for Brazil's.
    /// </summary>
    private static readonly Dictionary<string, string> BoardNames = new(StringComparer.Ordinal)
    {
        ["PEGI"] = Pegi, ["ESRB"] = Esrb, ["CERO"] = Cero, ["USK"] = Usk, ["ACB"] = Acb,
        ["CLASSIND"] = ClassInd, ["DEJUS"] = ClassInd, ["DJCTQ"] = ClassInd, ["GRAC"] = Grac,
    };

    /// <summary>IGDB's rating names (<c>Twelve</c>, <c>CLASS_IND_Ten</c>) as the boards write them.</summary>
    private static readonly Dictionary<string, string> Words = new(StringComparer.Ordinal)
    {
        ["THREE"] = "3", ["SEVEN"] = "7", ["TEN"] = "10", ["TWELVE"] = "12", ["FOURTEEN"] = "14", ["FIFTEEN"] = "15",
        ["SIXTEEN"] = "16", ["EIGHTEEN"] = "18",
    };

    /// <summary>
    /// The board each scraping region (<c>[scraping] regions</c>, ScreenScraper's codes) rates games by. Germany has its
    /// own board; the other European regions are PEGI's.
    /// </summary>
    private static readonly Dictionary<string, string> RegionBoards = new(StringComparer.OrdinalIgnoreCase)
    {
        ["eu"] = Pegi, ["uk"] = Pegi, ["fr"] = Pegi, ["sp"] = Pegi, ["it"] = Pegi, ["nl"] = Pegi, ["pt"] = Pegi, ["se"] = Pegi,
        ["de"] = Usk, ["us"] = Esrb, ["ca"] = Esrb, ["jp"] = Cero, ["au"] = Acb, ["br"] = ClassInd, ["kr"] = Grac,
    };

    /// <summary>A board's ratings, mildest first; empty for a board the library doesn't know.</summary>
    public static IReadOnlyList<string> RatingsOf(string board) => Ratings.TryGetValue(board, out var ratings) ? ratings : [];

    /// <summary>
    /// A provider's board and rating in the library's form; null when either isn't one the library knows. Takes the
    /// board's name in any case and with or without separators (<c>PEGI</c>, <c>class_ind</c>), and the rating with
    /// its board's name before it (<c>CERO_A</c>), as a word (<c>Twelve</c>), with a plus (<c>MA15+</c>), or as
    /// LaunchBox writes ESRB's (<c>E10+ - Everyone 10+</c>).
    /// </summary>
    public static AgeRating? Normalise(string? board, string? rating)
    {
        if (board is null || rating is null || !BoardNames.TryGetValue(Compact(board), out var id))
        {
            return null;
        }

        var text = rating;
        var dash = text.IndexOf(" - ", StringComparison.Ordinal);
        if (dash > 0)
        {
            text = text[..dash];
        }

        text = Compact(text);
        foreach (var (name, nameId) in BoardNames)
        {
            if (nameId == id && text.Length > name.Length && text.StartsWith(name, StringComparison.Ordinal))
            {
                text = text[name.Length..];
                break;
            }
        }

        text = Words.GetValueOrDefault(text, text);

        // ESRB's Kids to Adults became Everyone in 1998: the same rating.
        if (id == Esrb && text == "KA")
        {
            text = "E";
        }

        return Array.IndexOf(Ratings[id], text) >= 0 ? new AgeRating(id, text) : null;
    }

    /// <summary>
    /// A provider's ratings (<see cref="Normalise"/> each), the first of each board kept, in <see cref="Boards"/>' order;
    /// null when none is one the library knows.
    /// </summary>
    public static IReadOnlyList<AgeRating>? From(IEnumerable<(string? Board, string? Rating)> ratings)
    {
        ArgumentNullException.ThrowIfNull(ratings);
        var byBoard = new Dictionary<string, AgeRating>(StringComparer.Ordinal);
        foreach (var (board, rating) in ratings)
        {
            if (Normalise(board, rating) is { } known)
            {
                byBoard.TryAdd(known.Board, known);
            }
        }

        return byBoard.Count == 0 ? null : [.. Boards.Where(byBoard.ContainsKey).Select(b => byBoard[b])];
    }

    /// <summary>The column's text: null for none.</summary>
    public static string? Format(IReadOnlyList<AgeRating>? ratings) =>
        ratings is null || ratings.Count == 0 ? null : string.Join(';', ratings.Select(r => r.Board + ":" + r.Rating));

    /// <summary>The column read back; an entry that isn't a known board's rating is skipped.</summary>
    public static IReadOnlyList<AgeRating> Parse(string? text)
    {
        if (string.IsNullOrEmpty(text))
        {
            return [];
        }

        var ratings = new List<AgeRating>();
        foreach (var entry in text.Split(';', StringSplitOptions.RemoveEmptyEntries))
        {
            var parts = entry.Split(':');
            if (parts.Length == 2 && Ratings.TryGetValue(parts[0], out var known) && Array.IndexOf(known, parts[1]) >= 0)
            {
                ratings.Add(new AgeRating(parts[0], parts[1]));
            }
        }

        return ratings.Count == 0 ? [] : ratings;
    }

    /// <summary>
    /// The ratings to show for <paramref name="regions"/> (the owner's choice, 2026-12-20): the boards of those regions,
    /// in their order; when the game has none of them, every rating it has.
    /// </summary>
    public static IReadOnlyList<AgeRating> ForRegions(IReadOnlyList<AgeRating> ratings, IEnumerable<string> regions)
    {
        ArgumentNullException.ThrowIfNull(ratings);
        ArgumentNullException.ThrowIfNull(regions);
        var shown = new List<AgeRating>();
        foreach (var region in regions)
        {
            if (RegionBoards.TryGetValue(region, out var board)
                && ratings.FirstOrDefault(r => r.Board == board) is { } rating
                && !shown.Contains(rating))
            {
                shown.Add(rating);
            }
        }

        return shown.Count > 0 ? shown : ratings;
    }

    /// <summary>Upper case, with spaces, underscores, hyphens and plus signs taken out.</summary>
    private static string Compact(string text)
    {
        var chars = new List<char>(text.Length);
        foreach (var c in text)
        {
            if (c is not (' ' or '_' or '-' or '+'))
            {
                chars.Add(char.ToUpperInvariant(c));
            }
        }

        return new string([.. chars]);
    }
}
