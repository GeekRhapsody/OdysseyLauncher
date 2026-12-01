using Godot;

namespace Launcher.App.Navigation;

/// <summary>
/// The mouse pointer, hidden until the mouse is used (docs/ARCHITECTURE.md decisions log, 2026-12-01): a move of more
/// than <see cref="MoveThreshold"/> pixels or a held button shows it; <see cref="IdleSeconds"/> without moving, a new
/// command (<see cref="Hide"/>) or a running game hides it again. Polled once a frame, not <c>_Input</c>: every event
/// reaching C# allocates. While hidden, Godot still delivers clicks and the wheel, and hides the pointer over its own
/// window only.
/// </summary>
public static class MousePointer
{
    private const double IdleSeconds = 3;

    /// <summary>In screen pixels: ignores a mouse's jitter and the move Windows sends when the window takes the focus.</summary>
    private const int MoveThreshold = 4;

    private static bool _visible;
    private static double _idleFor;

    /// <summary>Where the pointer was when it last showed or hid: moves are measured from there.</summary>
    private static Vector2I _rest;

    /// <summary>Main thread, once at boot: hides the pointer.</summary>
    public static void Start()
    {
        Input.MouseMode = Input.MouseModeEnum.Hidden;
        _rest = DisplayServer.MouseGetPosition();
    }

    /// <summary>Main thread, once per frame. Allocates nothing.</summary>
    /// <param name="gameRunning">A game runs (or has just ended): the pointer stays hidden, and moves over the emulator don't count.</param>
    public static void Tick(double delta, bool gameRunning)
    {
        var at = DisplayServer.MouseGetPosition();
        if (gameRunning)
        {
            Hide();
            _rest = at;
            return;
        }

        var moved = Mathf.Abs(at.X - _rest.X) > MoveThreshold || Mathf.Abs(at.Y - _rest.Y) > MoveThreshold;
        if (moved || Input.IsMouseButtonPressed(MouseButton.Left) || Input.IsMouseButtonPressed(MouseButton.Right) ||
            Input.IsMouseButtonPressed(MouseButton.Middle))
        {
            _rest = at;
            _idleFor = 0;
            if (!_visible)
            {
                _visible = true;
                Input.MouseMode = Input.MouseModeEnum.Visible;
            }

            return;
        }

        if (!_visible)
        {
            return;
        }

        _idleFor += delta;
        if (_idleFor >= IdleSeconds)
        {
            Hide();
        }
    }

    /// <summary>Main thread: hides the pointer now, on a command from a pad or the keyboard.</summary>
    public static void Hide()
    {
        if (!_visible)
        {
            return;
        }

        _visible = false;
        _rest = DisplayServer.MouseGetPosition();
        Input.MouseMode = Input.MouseModeEnum.Hidden;
    }
}
