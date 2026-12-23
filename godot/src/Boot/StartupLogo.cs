using Godot;

namespace Launcher.App.Boot;

/// <summary>
/// The launcher's logo, shown from the first frame until the systems grid's first one (A3 boot path): that frame compiles
/// every pipeline, which takes seconds without a GPU, and the window was black meanwhile. It's drawn just as Godot's
/// boot splash draws <c>boot_splash.png</c> before it, so nothing moves when one takes over from the other.
/// </summary>
public partial class StartupLogo : Control
{
    /// <summary>The logo's share of the window's shorter side: <c>SPLASH_SHARE</c> in tools/app-icon/make_icon.py.</summary>
    private const float LogoShare = 0.5f;

    private Texture2D _logo = null!;
    private Color _background;

    public override void _Ready()
    {
        _logo = GD.Load<Texture2D>("res://icon.svg");
        _background = ProjectSettings.GetSetting("application/boot_splash/bg_color").AsColor();
        MouseFilter = MouseFilterEnum.Ignore;
        SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect);
    }

    /// <summary>What <see cref="_Draw"/> draws, as an image of the window's size.</summary>
    public static Image Picture(Vector2I size)
    {
        var side = Mathf.RoundToInt(Mathf.Min(size.X, size.Y) * LogoShare);
        using var logo = GD.Load<Texture2D>("res://icon.svg").GetImage();
        logo.Convert(Image.Format.Rgba8);
        logo.Resize(side, side, Image.Interpolation.Lanczos);
        var picture = Image.CreateEmpty(size.X, size.Y, false, Image.Format.Rgba8);
        picture.Fill(ProjectSettings.GetSetting("application/boot_splash/bg_color").AsColor());
        picture.BlendRect(logo, new Rect2I(0, 0, side, side), (size - new Vector2I(side, side)) / 2);
        return picture;
    }

    public override void _Draw()
    {
        var side = Mathf.Min(Size.X, Size.Y) * LogoShare;
        DrawRect(new Rect2(Vector2.Zero, Size), _background);
        DrawTextureRect(_logo, new Rect2((Size - new Vector2(side, side)) / 2, side, side), tile: false);
    }
}
