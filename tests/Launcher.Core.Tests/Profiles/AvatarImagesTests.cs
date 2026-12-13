using Launcher.Core.Media;
using Launcher.Core.Platform;
using Launcher.Core.Profiles;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Profiles;

/// <summary>An image from disk made a profile's avatar (P1, A5 Profiles): its middle square, 512 pixels, in DataDir/avatars.</summary>
public sealed class AvatarImagesTests : IDisposable
{
    private static readonly (byte, byte, byte, byte) Red = (220, 30, 30, 255);
    private static readonly (byte, byte, byte, byte) Green = (30, 200, 30, 255);
    private static readonly (byte, byte, byte, byte) Blue = (30, 30, 220, 255);

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string DataDir => _dir.Combine("data");

    private string Avatars => Path.Combine(DataDir, Launcher.Core.Profiles.Avatars.FolderName);

    /// <summary>The platform's decoder (WIC on Windows); the test is skipped where there's none, as DerivativeTests are.</summary>
    private static IImageDecoder Decoder()
    {
        var decoder = PlatformServices.CreateImageDecoder();
        Assert.SkipWhen(decoder is null, "no image decoder on this platform");
        return decoder;
    }

    /// <summary>An image in thirds along its longer side: red, green, then blue.</summary>
    private string Thirds(string name, int width, int height)
    {
        var path = _dir.Combine(name);
        File.WriteAllBytes(path, TestImages.RealPng(width, height, (x, y) =>
        {
            var along = width >= height ? x * 3 / width : y * 3 / height;
            return along switch { 0 => Red, 1 => Green, _ => Blue };
        }));
        return path;
    }

    private string Import(string source, string profile = "anna")
    {
        var name = AvatarImages.TryImport(source, DataDir, profile, Decoder(), out var error);
        Assert.True(name is not null, error);
        return name;
    }

    /// <summary>The avatar's pixels, decoded again.</summary>
    private static (int R, int G, int B)[] Pixels(string file, params (int X, int Y)[] at)
    {
        var size = AvatarImages.Size;
        var rgba = new byte[size * size * 4];
        Assert.True(ImageHeaders.TryReadSize(file, out var width, out var height));
        Assert.Equal((size, size), (width, height));
        Assert.True(Decoder().TryDecodeScaled(file, size, size, rgba, out var error), error);
        return [.. at.Select(p => ((int)rgba[((p.Y * size) + p.X) * 4], (int)rgba[((p.Y * size) + p.X) * 4 + 1], (int)rgba[((p.Y * size) + p.X) * 4 + 2]))];
    }

    [Theory]
    [InlineData(1200, 400)]
    [InlineData(300, 900)]
    public void A_wide_or_tall_image_becomes_its_middle_square(int width, int height)
    {
        var name = Import(Thirds("picture.png", width, height));

        Assert.Matches("^anna-[0-9a-f]{8}\\.png$", name);
        var green = (30, 200, 30);
        Assert.All(Pixels(Path.Combine(Avatars, name), (20, 20), (256, 256), (490, 490), (20, 490), (490, 20)), p => Assert.Equal(green, p));
        Assert.Equal([name], Directory.GetFiles(Avatars).Select(Path.GetFileName));
    }

    [Fact]
    public void Another_image_is_another_file_and_the_same_one_is_the_same()
    {
        var first = Import(Thirds("one.png", 1200, 400));
        var again = Import(Thirds("one-copy.png", 1200, 400));
        var other = Import(Thirds("two.png", 300, 300));

        Assert.Equal(first, again);
        Assert.NotEqual(first, other);
    }

    [Fact]
    public void Only_the_profile_s_other_images_are_deleted()
    {
        var old = Import(Thirds("one.png", 1200, 400));
        var kept = Import(Thirds("two.png", 300, 300));
        var others = Import(Thirds("three.png", 400, 1200), "anna-2");
        var someone = _dir.File("data/avatars/anna-photo.png", "not one of the launcher's");

        AvatarImages.DeleteOthers(DataDir, "anna", kept);

        Assert.False(File.Exists(Path.Combine(Avatars, old)));
        Assert.True(File.Exists(Path.Combine(Avatars, kept)));
        Assert.True(File.Exists(Path.Combine(Avatars, others)));
        Assert.True(File.Exists(someone));
    }

    [Fact]
    public void A_file_that_isn_t_an_image_is_refused_and_nothing_is_written()
    {
        var source = _dir.File("not-an-image.png", "<html>error</html>");

        Assert.Null(AvatarImages.TryImport(source, DataDir, "anna", Decoder(), out var error));

        Assert.Contains("isn't a PNG, JPEG or WebP", error, StringComparison.Ordinal);
        Assert.False(Directory.Exists(Avatars));
    }

    [Fact]
    public void An_image_too_long_and_thin_is_refused_before_it_s_decoded()
    {
        var source = _dir.Combine("banner.png");
        File.WriteAllBytes(source, TestImages.Png(2000, 100));

        Assert.Null(AvatarImages.TryImport(source, DataDir, "anna", Decoder(), out var error));

        Assert.Contains("too long and thin", error, StringComparison.Ordinal);
        Assert.False(Directory.Exists(Avatars));
    }
}
