using Launcher.Core.Library;
using Launcher.Core.Tests.Theming;

namespace Launcher.Core.Tests.Library;

public sealed class AgeRatingsTests
{
    [Theory]
    [InlineData("PEGI", "12", "pegi", "12")]                        // ScreenScraper's type and text
    [InlineData("pegi", "Three", "pegi", "3")]                      // IGDB's rating names
    [InlineData("ESRB", "E10+ - Everyone 10+", "esrb", "E10")]      // LaunchBox's
    [InlineData("ESRB", "M - Mature", "esrb", "M")]
    [InlineData("ESRB", "m", "esrb", "M")]                          // Steam's
    [InlineData("ESRB", "KA", "esrb", "E")]                         // Kids to Adults, Everyone before 1998
    [InlineData("CERO", "CERO_A", "cero", "A")]
    [InlineData("CERO", "d", "cero", "D")]
    [InlineData("USK", "USK_16", "usk", "16")]
    [InlineData("ACB", "MA15+", "acb", "MA15")]
    [InlineData("ACB", "R18+", "acb", "R18")]
    [InlineData("CLASS_IND", "CLASS_IND_Ten", "classind", "10")]
    [InlineData("class_ind", "L", "classind", "L")]
    [InlineData("DEJUS", "16", "classind", "16")]                   // Steam's image folder for Brazil's board
    [InlineData("GRAC", "All", "grac", "ALL")]
    [InlineData("GRAC", "Fifteen", "grac", "15")]
    public void Every_providers_spelling_reads_as_the_board_writes_it(string board, string rating, string id, string expected) =>
        Assert.Equal(new AgeRating(id, expected), AgeRatings.Normalise(board, rating));

    [Theory]
    [InlineData("ESRB", "Not Rated")]
    [InlineData("ESRB", "RP - Rating Pending")]
    [InlineData("PEGI", "15")]                                      // not one of PEGI's
    [InlineData("GRAC", "Testing")]
    [InlineData("ELSPA", "3")]                                      // a board the library doesn't know
    [InlineData("SS", "3")]
    [InlineData("PEGI", "")]
    [InlineData(null, "12")]
    [InlineData("PEGI", null)]
    public void An_unknown_board_or_rating_is_dropped(string? board, string? rating) =>
        Assert.Null(AgeRatings.Normalise(board, rating));

    [Fact]
    public void A_providers_ratings_keep_the_first_of_each_board_in_the_boards_order()
    {
        var ratings = AgeRatings.From([("USK", "12"), ("PEGI", "12"), ("PEGI", "16"), ("ESRB", "Not Rated"), ("ESRB", "T")]);

        Assert.Equal([new AgeRating("pegi", "12"), new AgeRating("esrb", "T"), new AgeRating("usk", "12")], ratings);
        Assert.Null(AgeRatings.From([("ESRB", "Not Rated"), ("SS", "3")]));
        Assert.Null(AgeRatings.From([]));
    }

    [Fact]
    public void The_column_reads_back_what_it_wrote_and_skips_what_it_does_not_know()
    {
        IReadOnlyList<AgeRating> ratings = [new("pegi", "12"), new("esrb", "T")];

        Assert.Equal("pegi:12;esrb:T", AgeRatings.Format(ratings));
        Assert.Equal(ratings, AgeRatings.Parse("pegi:12;esrb:T"));
        Assert.Null(AgeRatings.Format([]));
        Assert.Null(AgeRatings.Format(null));
        Assert.Empty(AgeRatings.Parse(null));
        Assert.Empty(AgeRatings.Parse(""));
        Assert.Equal([new AgeRating("cero", "B")], AgeRatings.Parse("cero:B;pegi:15;nope:3;usk;:;esrb:T:x;"));
    }

    [Fact]
    public void Every_boards_rating_has_its_mark_imported_with_mipmaps_and_every_mark_is_one()
    {
        // tools/age-ratings/prepare.py writes them; the game's screen loads <board>/<rating>.png.
        var folder = Path.Combine(ThemeFixtures.RepoRoot, "godot", "ratings");
        var expected = AgeRatings.Boards.SelectMany(b => AgeRatings.RatingsOf(b).Select(r => $"{b}/{r}.png")).Order(StringComparer.Ordinal);
        var marks = Directory.GetFiles(folder, "*.png", SearchOption.AllDirectories)
            .Select(f => Path.GetRelativePath(folder, f).Replace('\\', '/')).Order(StringComparer.Ordinal);

        Assert.Equal(expected, marks);
        Assert.All(marks, mark => Assert.Contains("mipmaps/generate=true", File.ReadAllText(Path.Combine(folder, mark + ".import")), StringComparison.Ordinal));
    }

    [Fact]
    public void The_regions_boards_are_shown_in_their_order_else_every_rating()
    {
        IReadOnlyList<AgeRating> ratings = [new("pegi", "12"), new("esrb", "T"), new("usk", "12"), new("cero", "B")];

        Assert.Equal([new AgeRating("pegi", "12")], AgeRatings.ForRegions(ratings, ["eu", "wor", "uk", "ss"]));   // eu and uk: PEGI once
        Assert.Equal([new AgeRating("esrb", "T"), new AgeRating("cero", "B")], AgeRatings.ForRegions(ratings, ["us", "jp"]));
        Assert.Equal([new AgeRating("usk", "12"), new AgeRating("pegi", "12")], AgeRatings.ForRegions(ratings, ["de", "fr"]));
        Assert.Equal(ratings, AgeRatings.ForRegions(ratings, ["au", "wor"]));                                    // no ACB rating: all of them
        Assert.Equal(ratings, AgeRatings.ForRegions(ratings, []));
        Assert.Empty(AgeRatings.ForRegions([], ["eu"]));
    }
}
