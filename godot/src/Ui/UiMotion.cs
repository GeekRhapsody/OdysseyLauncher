using System;

namespace Launcher.App.Ui;

/// <summary>
/// The tabbed screens' motion (spike: Ozone's, from RetroArch's <c>menu/drivers/ozone.c</c>): the focus highlight
/// gliding between rows, the list scrolling to it, and a page coming in, each in about a sixth of a second; positions
/// ease out quadratically, fades ease out circularly.
/// </summary>
public static class UiMotion
{
    /// <summary>Ozone's <c>ANIMATION_CURSOR_DURATION</c> and <c>ANIMATION_PUSH_ENTRY_DURATION</c>, 166.67 ms.</summary>
    public const double Duration = 1.0 / 6;

    /// <summary>A move's progress at <paramref name="t"/> (0 to 1, clamped).</summary>
    public static float EaseOutQuad(double t)
    {
        var x = Math.Clamp(t, 0, 1);
        return (float)(1 - ((1 - x) * (1 - x)));
    }

    /// <summary>A fade's progress at <paramref name="t"/> (0 to 1, clamped).</summary>
    public static float EaseOutCirc(double t)
    {
        var x = Math.Clamp(t, 0, 1);
        return (float)Math.Sqrt(1 - ((x - 1) * (x - 1)));
    }
}
