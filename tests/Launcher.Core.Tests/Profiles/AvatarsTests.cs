using Launcher.Core.Profiles;
using Launcher.Core.Tests.Theming;

namespace Launcher.Core.Tests.Profiles;

/// <summary>The built-in avatars (P1): Core's ids and tools/avatars/'s drawings in godot/avatars/ are the same set.</summary>
public sealed class AvatarsTests
{
    private static string Folder => Path.Combine(ThemeFixtures.RepoRoot, "godot", "avatars");

    [Fact]
    public void Every_built_in_avatar_has_its_drawing_imported_and_every_drawing_is_one()
    {
        var drawn = Directory.GetFiles(Folder, "*.svg").Select(Path.GetFileNameWithoutExtension).Order(StringComparer.Ordinal);

        Assert.Equal(Avatars.BuiltIn.Order(StringComparer.Ordinal), drawn);
        Assert.All(Avatars.BuiltIn, id =>
        {
            var import = File.ReadAllText(Path.Combine(Folder, id + ".svg.import"));
            Assert.Contains("mipmaps/generate=true", import, StringComparison.Ordinal);
        });
    }

    [Fact]
    public void Built_in_ids_are_ids_and_never_look_like_an_image()
    {
        Assert.Equal(Avatars.BuiltIn.Count, Avatars.BuiltIn.Distinct().Count());
        Assert.All(Avatars.BuiltIn, id =>
        {
            Assert.Matches("^[a-z][a-z-]*$", id);
            Assert.False(Avatars.IsImage(id));
        });
    }
}
