using Godot;

namespace Launcher.App.Ui;

/// <summary>
/// The slider in an ordered-choice <see cref="SettingRow"/> (spike: the settings screen in mkw-recomp's layout): a thin
/// track, filled in the accent colour up to a knob at the value's step. Drawn in the menus' colours as they are when it's
/// drawn, so it follows a theme switch. It shows the row's value and takes no input: left and right on the row step it.
/// </summary>
public sealed partial class RowSlider : Control
{
    private const float Width = 190;
    private const float Height = 22;
    private const float TrackThickness = 4;
    private const float KnobRadius = 9;
    private const float KnobRing = 3;

    private int _step;
    private int _steps = 2;

    public RowSlider()
    {
        CustomMinimumSize = new Vector2(Width, Height);
        SizeFlagsVertical = SizeFlags.ShrinkCenter;
        MouseFilter = MouseFilterEnum.Ignore;
    }

    /// <summary>The knob at <paramref name="step"/> of <paramref name="steps"/> (the first at the left end, the last at the right).</summary>
    public void Show(int step, int steps)
    {
        if (step == _step && steps == _steps)
        {
            return;
        }

        _step = step;
        _steps = steps;
        QueueRedraw();
    }

    public override void _Draw()
    {
        var y = Size.Y / 2;
        var left = KnobRadius;
        var right = Size.X - KnobRadius;
        var fraction = _steps > 1 ? Mathf.Clamp(_step / (float)(_steps - 1), 0, 1) : 0;
        var knob = Mathf.Lerp(left, right, fraction);
        var half = TrackThickness / 2;

        var empty = UiStyle.Faint;
        DrawRect(new Rect2(left, y - half, right - left, TrackThickness), empty);
        DrawRect(new Rect2(left, y - half, knob - left, TrackThickness), UiStyle.Accent);
        DrawCircle(new Vector2(knob, y), KnobRadius, UiStyle.Accent, antialiased: true);
        DrawCircle(new Vector2(knob, y), KnobRadius - KnobRing, RowSwitch.KnobOn(UiStyle.Accent), antialiased: true);
    }
}
