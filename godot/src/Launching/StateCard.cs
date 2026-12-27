using Godot;
using Launcher.App.Ui;
using Launcher.Core.Theming;

namespace Launcher.App.Launching;

/// <summary>
/// One savestate in the <see cref="StatePicker"/>: its screenshot, or that it has none, over its slot as the emulator's
/// menu names it, the emulator that made it, and when. The pointer focuses a card as it passes over it, as the pad does.
/// </summary>
public sealed partial class StateCard : Button
{
    /// <summary>The screenshot's room, 4:3 as most consoles' are: another shape is fitted inside it.</summary>
    public static readonly Vector2 Picture = new(192, 144);

    private const int Padding = 10;

    /// <summary>The emulator's name, a size below the slot's.</summary>
    private static readonly LabelSettings EmulatorText = UiStyle.Keep(new LabelSettings { FontSize = UiStyle.DetailSize, FontColor = UiStyle.Accent });

    private readonly TextureRect _image;
    private readonly Label _none;

    /// <param name="emulator">The emulator's name; null when it isn't known.</param>
    public StateCard(string slot, string? emulator, string when)
    {
        FocusMode = FocusModeEnum.All;
        CustomMinimumSize = Picture + new Vector2(2 * Padding, (2 * Padding) + 58);
        MouseEntered += GrabFocus;

        var column = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        column.SetAnchorsAndOffsetsPreset(LayoutPreset.FullRect, LayoutPresetMode.Minsize, Padding);
        column.AddThemeConstantOverride("separation", 2);
        AddChild(column);

        var frame = new ColorRect { Color = UiStyle.Colour(MenuRole.Frame), CustomMinimumSize = Picture, MouseFilter = MouseFilterEnum.Ignore };
        column.AddChild(frame);
        _none = UiStyle.Label("No screenshot", UiStyle.Detail);
        _none.HorizontalAlignment = HorizontalAlignment.Center;
        _none.VerticalAlignment = VerticalAlignment.Center;
        _none.SetAnchorsPreset(LayoutPreset.FullRect);
        _none.Visible = false;
        frame.AddChild(_none);
        _image = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
            MouseFilter = MouseFilterEnum.Ignore,
        };
        _image.SetAnchorsPreset(LayoutPreset.FullRect);
        frame.AddChild(_image);

        var names = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        names.AddThemeConstantOverride("separation", 8);
        column.AddChild(names);
        names.AddChild(UiStyle.Label(slot, UiStyle.Body));
        var made = UiStyle.Label(emulator ?? string.Empty, EmulatorText);
        made.SizeFlagsHorizontal = SizeFlags.ExpandFill;
        made.HorizontalAlignment = HorizontalAlignment.Right;
        made.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        made.ClipText = true;
        names.AddChild(made);
        column.AddChild(UiStyle.Label(when, UiStyle.Detail));
    }

    /// <summary>Main thread: the screenshot (the caller owns the texture), or null: it has none.</summary>
    public void SetPicture(Texture2D? texture)
    {
        _image.Texture = texture;
        _none.Visible = texture is null;
    }
}
