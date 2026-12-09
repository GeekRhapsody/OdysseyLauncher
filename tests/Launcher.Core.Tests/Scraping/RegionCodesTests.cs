using Launcher.Core.Scraping;

namespace Launcher.Core.Tests.Scraping;

public sealed class RegionCodesTests
{
    [Theory]
    [InlineData("Japan", "jp")]
    [InlineData("USA, Europe", "us,eu")]
    [InlineData("Europe, Australia", "eu,au")]
    [InlineData("World", "wor")]
    [InlineData("North America", "us")]

    // RomM's regions are its codes or its names, as its scan found them (the owner's server has both).
    [InlineData("jp", "jp")]
    [InlineData("eu", "eu")]
    [InlineData("us, Japan", "us,jp")]

    // GoodTools' letters, one region or several.
    [InlineData("J", "jp")]
    [InlineData("U", "us")]
    [InlineData("JUE", "jp,us,eu")]
    [InlineData("UE", "us,eu")]

    // Each region once; tags that aren't regions (and regions ScreenScraper has no code for) are left out.
    [InlineData("USA, U", "us")]
    [InlineData("Korea, Unlicensed", "kr")]
    [InlineData("Hong Kong", null)]
    [InlineData("Unlicensed", null)]
    [InlineData("", null)]
    [InlineData(null, null)]
    public void A_region_tag_is_its_region_codes_in_order(string? tag, string? codes) =>
        Assert.Equal(codes, RegionCodes.Normalise(tag));

    [Fact]
    public void A_code_is_one_of_ScreenScrapers_and_a_name_has_one()
    {
        Assert.True(RegionCodes.IsCode("jp"));
        Assert.True(RegionCodes.IsCode("asi"));
        Assert.False(RegionCodes.IsCode("japan"));
        Assert.Equal("jp", RegionCodes.CodeOf(" Japan "));
        Assert.Equal("eu", RegionCodes.CodeOf("EU"));
        Assert.Null(RegionCodes.CodeOf("South America"));
    }
}
