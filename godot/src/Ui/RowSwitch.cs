using Godot;

namespace Launcher.App.Ui;

/// <summary>
/// The switch at the right of an on-or-off <see cref="SettingRow"/> (spike: the settings screen in mkw-recomp's layout):
/// a rounded track, the accent colour when on, with its knob at that end. Drawn in the menus' colours as they are when
/// it's drawn, so it follows a theme switch. It shows the row's state and takes no input: the row does.
/// </summary>
public sealed partial class RowSwitch : Control
{
    private const float Width = 44;
    private const float Height = 24;
    private const float KnobInset = 4;

    private bool _on;
    private bool _disabled;

    public RowSwitch()
    {
        CustomMinimumSize = new Vector2(Width, Height);
        SizeFlagsVertical = SizeFlags.ShrinkCenter;
        MouseFilter = MouseFilterEnum.Ignore;
    }

    public bool On
    {
        get => _on;
        set
        {
            if (_on != value)
            {
                _on = value;
                QueueRedraw();
            }
        }
    }

    public bool Disabled
    {
        set
        {
            if (_disabled != value)
            {
                _disabled = value;
                QueueRedraw();
            }
        }
    }

    public override void _Draw()
    {
        var radius = Size.Y / 2;
        var track = _on ? UiStyle.Accent : UiStyle.Faint;
        var knob = KnobOn(track);
        if (_disabled)
        {
            track.A *= 0.45f;
            knob.A *= 0.45f;
        }

        DrawCircle(new Vector2(radius, radius), radius, track, antialiased: true);
        DrawCircle(new Vector2(Size.X - radius, radius), radius, track, antialiased: true);
        DrawRect(new Rect2(radius, 0, Size.X - (2 * radius), Size.Y), track);
        var knobX = _on ? Size.X - radius : radius;
        DrawCircle(new Vector2(knobX, radius), radius - KnobInset, knob, antialiased: true);
    }

    /// <summary>
    /// A knob that stands out on <paramref name="track"/>: the menus' text on a dark track, their background on a light
    /// one (a theme's accent can be either, as Slab's light grey is). Also <see cref="RowSlider"/>'s.
    /// </summary>
    public static Color KnobOn(Color track) => track.Luminance > 0.5f ? new Color(UiStyle.PanelColour, 1) : UiStyle.Text;
}
