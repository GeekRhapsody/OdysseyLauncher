using System;
using Godot;

namespace Launcher.App.Tools;

/// <summary>
/// A generated model's plain colours as one palette texture on its <c>case</c> material, a 16-pixel swatch each, four to
/// a row: each part's UVs sit in the middle of its colour's swatch, so it's one colour at any distance (A7, the arcade
/// cabinet). A palette keeps a model's materials few, and its colours are sRGB pixels.
/// </summary>
public static class CasePalette
{
    private const int Swatch = 16;
    private const int Columns = 4;

    /// <summary>The middle of colour <paramref name="index"/>'s swatch.</summary>
    public static Vector2 Uv(int index) =>
        new((index % Columns + 0.5f) / Columns, (index / Columns + 0.5f) / Columns);

    /// <summary>The palette texture: the colours in order, the first again in every swatch past them.</summary>
    public static Image Image(ReadOnlySpan<Color> colours)
    {
        const int Side = Swatch * Columns;
        var image = Godot.Image.CreateEmpty(Side, Side, false, Godot.Image.Format.Rgb8);
        for (var y = 0; y < Side; y++)
        {
            for (var x = 0; x < Side; x++)
            {
                var i = y / Swatch * Columns + x / Swatch;
                image.SetPixel(x, y, i < colours.Length ? colours[i] : colours[0]);
            }
        }

        return image;
    }
}
