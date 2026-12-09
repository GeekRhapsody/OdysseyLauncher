using Launcher.Core.Theming;

namespace Launcher.Core.Tests.Theming;

public sealed class RegionTemplatesTests
{
    // memory-card's Dreamcast: the PAL case (0), the CD jewel case for North America and Japan (1).
    private static readonly Dictionary<string, int> Dreamcast = new(StringComparer.Ordinal) { ["us"] = 1, ["jp"] = 1 };

    // memory-card's Mega-CD: the PAL case (0), Japan's jewel case (1), North America's long box (2).
    private static readonly Dictionary<string, int> MegaCd = new(StringComparer.Ordinal) { ["jp"] = 1, ["us"] = 2 };

    [Theory]
    [InlineData("jp", 1)]
    [InlineData("us", 1)]
    [InlineData("us,jp", 1)]        // both regions' games are in the jewel case
    [InlineData("eu", 0)]
    [InlineData("us,eu", 0)]        // Europe's games aren't: the system's
    [InlineData("wor", 0)]
    [InlineData(null, 0)]           // no region tag
    public void A_game_has_its_regions_template_when_all_its_regions_have_the_same(string? codes, int template) =>
        Assert.Equal(template, RegionTemplates.Pick(codes, Dreamcast, 0));

    [Theory]
    [InlineData("jp", 1)]
    [InlineData("us", 2)]
    [InlineData("us,jp", 0)]        // the regions' templates differ: the system's
    [InlineData("jp,us", 0)]
    public void A_game_whose_regions_have_different_templates_has_the_systems(string codes, int template) =>
        Assert.Equal(template, RegionTemplates.Pick(codes, MegaCd, 0));

    [Fact]
    public void A_system_with_no_region_templates_gives_every_game_its_own()
    {
        Assert.Equal(3, RegionTemplates.Pick("jp", null, 3));
        Assert.Equal(3, RegionTemplates.Pick("jp", new Dictionary<string, int>(StringComparer.Ordinal), 3));
    }
}
