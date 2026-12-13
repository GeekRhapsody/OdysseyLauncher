using Godot;

namespace Launcher.App.Ui;

/// <summary>
/// A square avatar tile (P1): the picker's, with the profile's name under it, or its + tile; the chooser's, without a
/// name. The avatar's corners are rounded (shaders/rounded_image.gdshader), and the focused tile is outlined in the
/// menus' accent colour. The pointer focuses a tile as it passes over it, as the pad does. Its size can change
/// (<see cref="Resize"/>): the picker makes its tiles smaller to fit the screen.
/// </summary>
public sealed partial class AvatarTile : Button
{
    /// <summary>Room round the avatar, each side, for the outline: a tile is this twice wider than its avatar.</summary>
    public const int Padding = 8;

    private const int Outline = 4;

    private readonly PanelContainer _square;
    private readonly TextureRect _image;
    private readonly Label? _name;
    private readonly LabelSettings? _sign;

    /// <param name="side">The avatar's side, in the UI's units.</param>
    /// <param name="name">Shown under the avatar; null for none.</param>
    /// <param name="plus">The tile that adds a profile: a + where the avatar would be.</param>
    public AvatarTile(float side, string? name, bool plus = false)
    {
        FocusMode = FocusModeEnum.All;
        SizeFlagsVertical = SizeFlags.ShrinkBegin;
        AddThemeStyleboxOverride("normal", new StyleBoxEmpty());
        AddThemeStyleboxOverride("hover", Box(UiStyle.Colour(Launcher.Core.Theming.MenuRole.RowHover), Colors.Transparent));
        AddThemeStyleboxOverride("pressed", Box(Colors.Transparent, UiStyle.Accent));
        AddThemeStyleboxOverride("focus", Box(Colors.Transparent, UiStyle.Accent));
        MouseEntered += GrabFocus;

        var column = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore, Position = new Vector2(Padding, Padding) };
        column.AddThemeConstantOverride("separation", 6);
        AddChild(column);

        _square = new PanelContainer { MouseFilter = MouseFilterEnum.Ignore };
        _square.AddThemeStyleboxOverride("panel", plus ? Box(UiStyle.Colour(Launcher.Core.Theming.MenuRole.RowFocus), Colors.Transparent) : new StyleBoxEmpty());
        column.AddChild(_square);
        _image = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.Scale,
            TextureFilter = TextureFilterEnum.LinearWithMipmaps,
            MouseFilter = MouseFilterEnum.Ignore,
        };
        _square.AddChild(_image);
        if (plus)
        {
            _sign = new LabelSettings { FontColor = UiStyle.Text };
            var sign = UiStyle.Label("+", _sign);
            sign.HorizontalAlignment = HorizontalAlignment.Center;
            sign.VerticalAlignment = VerticalAlignment.Center;
            _square.AddChild(sign);
        }

        if (name is not null)
        {
            _name = UiStyle.Label(name, new LabelSettings { FontSize = UiStyle.RowSize, FontColor = UiStyle.Text });
            _name.HorizontalAlignment = HorizontalAlignment.Center;
            _name.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
            _name.ClipText = true;
            column.AddChild(_name);
        }

        Resize(side);
    }

    /// <summary>Main thread: the avatar's side, in the UI's units; the tile and its name follow.</summary>
    public void Resize(float side)
    {
        var nameHeight = _name is null ? 0 : UiStyle.RowSize + 14;
        CustomMinimumSize = new Vector2(side + (2 * Padding), side + (2 * Padding) + nameHeight);
        _square.CustomMinimumSize = new Vector2(side, side);
        if (_name is not null)
        {
            _name.CustomMinimumSize = new Vector2(side, 0);
        }

        if (_sign is not null)
        {
            _sign.FontSize = (int)(side * 0.45f);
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
