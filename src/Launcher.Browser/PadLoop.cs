using System.Diagnostics;
using static Launcher.Browser.NativeMethods;

namespace Launcher.Browser;

/// <summary>
/// Reads the pads on a thread of its own, so a busy page can't hold up quitting, and turns them into the hotkeys (View
/// held with another button) and, while it's on, the cursor. Its events are raised on that thread.
/// </summary>
internal sealed class PadLoop(Func<PadState> read, Func<bool> isActive, PadCursor cursor) : IDisposable
{
    private const double HoldSeconds = 1;
    private const int IdleMs = 16;
    private const int CursorMs = 4;

    private readonly ManualResetEventSlim _stop = new();
    private Thread? _thread;
    private double _quitHeld;
    private double _reloadHeld;
    private bool _toggleDown;

    /// <summary>View and Menu, held for a second.</summary>
    public event Action? QuitAsked;

    /// <summary>View and the left stick's click, held for a second.</summary>
    public event Action? ReloadAsked;

    /// <summary>View and the right stick's click: whether the cursor is on now.</summary>
    public event Action<bool>? CursorToggled;

    public void Start()
    {
        _thread = new Thread(Run) { Name = "Pads", IsBackground = true };
        _thread.Start();
    }

    public void Dispose()
    {
        _stop.Set();
        _thread?.Join();
        _stop.Dispose();
    }

    private void Run()
    {
        // The default 15.6 ms timer makes the cursor stutter.
        _ = timeBeginPeriod(1);
        var last = Stopwatch.GetTimestamp();
        while (!_stop.Wait(cursor.IsOn ? CursorMs : IdleMs))
        {
            var now = Stopwatch.GetTimestamp();
            var seconds = Stopwatch.GetElapsedTime(last, now).TotalSeconds;
            last = now;

            // Nothing is held while the player is in another window, which also lets go of the mouse's buttons.
            Step(isActive() ? read() : default, seconds);
        }

        cursor.Update(default, 0);
        _ = timeEndPeriod(1);
    }

    /// <summary>One reading of the pad, held for <paramref name="seconds"/> since the last.</summary>
    internal void Step(in PadState pad, double seconds)
    {
        Hotkeys(pad, seconds);
        cursor.Update(pad, seconds);
    }

    private void Hotkeys(in PadState pad, double seconds)
    {
        if (Held(ref _quitHeld, pad.View && pad.Menu, seconds))
        {
            QuitAsked?.Invoke();
        }

        if (Held(ref _reloadHeld, pad.View && pad.LeftStick, seconds))
        {
            ReloadAsked?.Invoke();
        }

        var toggle = pad.View && pad.RightStick;
        if (toggle && !_toggleDown)
        {
            cursor.IsOn = !cursor.IsOn;
            CursorToggled?.Invoke(cursor.IsOn);
        }

        _toggleDown = toggle;
    }

    /// <summary>True once per hold, when it has lasted long enough.</summary>
    private static bool Held(ref double heldFor, bool isDown, double seconds)
    {
        var before = heldFor;
        heldFor = isDown ? heldFor + seconds : 0;
        return before < HoldSeconds && heldFor >= HoldSeconds;
    }
}
