using Godot;

namespace Launcher.App.Ui;

/// <summary>
/// A square avatar tile (P1): the picker's, with the profile's name under it, or its + tile; the chooser's, without a
/// name. The avatar's corners are rounded (shaders/rounded_image.gdshader), and the focused tile is outlined in the
/// menus' accent colour. The pointer focuses a tile as it passes over it, as the pad does.
/// </summary>
public sealed partial class AvatarTile : Button
{
    private const int Padding = 8;
    private const int Outline = 4;

    private readonly TextureRect _image;

    /// <param name="side">The avatar's side, in the UI's units.</param>
    /// <param name="name">Shown under the avatar; null for none.</param>
    /// <param name="plus">The tile that adds a profile: a + where the avatar would be.</param>
    public AvatarTile(float side, string? name, bool plus = false)
    {
        FocusMode = FocusModeEnum.All;
        SizeFlagsVertical = SizeFlags.ShrinkBegin;
        var nameHeight = name is null ? 0 : UiStyle.RowSize + 14;
        CustomMinimumSize = new Vector2(side + (2 * Padding), side + (2 * Padding) + nameHeight);
        AddThemeStyleboxOverride("normal", new StyleBoxEmpty());
        AddThemeStyleboxOverride("hover", Box(UiStyle.Colour(Launcher.Core.Theming.MenuRole.RowHover), Colors.Transparent));
        AddThemeStyleboxOverride("pressed", Box(Colors.Transparent, UiStyle.Accent));
        AddThemeStyleboxOverride("focus", Box(Colors.Transparent, UiStyle.Accent));
        MouseEntered += GrabFocus;

        var column = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore, Position = new Vector2(Padding, Padding) };
        column.AddThemeConstantOverride("separation", 6);
        AddChild(column);

        var square = new PanelContainer { CustomMinimumSize = new Vector2(side, side), MouseFilter = MouseFilterEnum.Ignore };
        square.AddThemeStyleboxOverride("panel", plus ? Box(UiStyle.Colour(Launcher.Core.Theming.MenuRole.RowFocus), Colors.Transparent) : new StyleBoxEmpty());
        column.AddChild(square);
        _image = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            TextureFilter = TextureFilterEnum.LinearWithMipmaps,
            MouseFilter = MouseFilterEnum.Ignore,
        };
        square.AddChild(_image);
        if (plus)
        {
            var sign = UiStyle.Label("+", new LabelSettings { FontSize = (int)(side * 0.45f), FontColor = UiStyle.Text });
            sign.HorizontalAlignment = HorizontalAlignment.Center;
            sign.VerticalAlignment = VerticalAlignment.Center;
            square.AddChild(sign);
        }

        if (name is not null)
        {
            var label = UiStyle.Label(name, new LabelSettings { FontSize = UiStyle.RowSize, FontColor = UiStyle.Text });
            label.HorizontalAlignment = HorizontalAlignment.Center;
            label.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
            label.ClipText = true;
            label.CustomMinimumSize = new Vector2(side, 0);
            column.AddChild(label);
        }
    }

    /// <summary>Main thread: the avatar (the caller owns the texture), its corners rounded.</summary>
    public void SetTexture(Texture2D? texture)
    {
        _image.Texture = texture;
        _image.Material = AvatarTextures.Rounded;
    }

    /// <summary>A tile's box in one state: its background, and an outline round the whole tile.</summary>
    private static StyleBoxFlat Box(Color background, Color outline)
    {
        var box = new StyleBoxFlat { BgColor = background, BorderColor = outline, DrawCenter = background.A > 0 };
        box.SetBorderWidthAll(outline.A > 0 ? Outline : 0);
        box.SetCornerRadiusAll(14);
        return box;
    }
}
