using System.Text.RegularExpressions;

namespace Launcher.Core.Tests.Theming;

/// <summary>
/// The item shader's colours on Godot's OpenGL fallback (docs/ARCHITECTURE.md A3): that renderer samples textures and takes
/// colours as sRGB, where the others are linear. A conversion left out shows only there, so these read the shader's text.
/// </summary>
public sealed partial class ItemShaderTests
{
    private static string[] Lines { get; } =
        File.ReadAllLines(Path.Combine(ThemeFixtures.RepoRoot, "godot", "shaders", "item.gdshaderinc"));

    [GeneratedRegex(@"^uniform sampler2D(?:Array)? (\w+) : source_color")]
    private static partial Regex ColourTexture { get; }

    [GeneratedRegex(@"\btexture(?:Lod)?\((\w+)")]
    private static partial Regex Sample { get; }

    [GeneratedRegex(@"^\s*(?:ALBEDO|EMISSION) = ")]
    private static partial Regex Output { get; }

    [Fact]
    public void Every_sample_of_a_colour_texture_is_made_linear()
    {
        var textures = Lines.Select(line => ColourTexture.Match(line)).Where(match => match.Success)
            .Select(match => match.Groups[1].Value).ToHashSet(StringComparer.Ordinal);
        var samples = Lines.Where(line => Sample.Matches(line).Any(match => textures.Contains(match.Groups[1].Value))).ToList();

        Assert.Equal(textures.Order(StringComparer.Ordinal), samples
            .SelectMany(line => Sample.Matches(line)).Select(match => match.Groups[1].Value).Distinct().Order(StringComparer.Ordinal));
        Assert.All(samples, line => Assert.Contains("linear_texel(", line, StringComparison.Ordinal));
    }

    [Fact]
    public void The_colours_handed_to_the_renderer_are_converted_for_it()
    {
        var outputs = Lines.Where(line => Output.IsMatch(line)).ToList();

        Assert.Equal(2, outputs.Count);
        Assert.All(outputs, line => Assert.Contains("= output_colour(", line, StringComparison.Ordinal));
    }
}
