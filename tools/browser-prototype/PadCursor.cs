using System.Runtime.InteropServices;
using static Launcher.Browser.NativeMethods;

namespace Launcher.Browser;

/// <summary>Where the cursor's moves and clicks go.</summary>
internal interface IPointer
{
    /// <summary>Puts it in the middle of the window, or out of the way in its corner.</summary>
    void Show(bool visible);

    void Move(int x, int y);

    void Button(bool left, bool down);

    /// <param name="delta">120 is one notch of a wheel, up positive.</param>
    void Wheel(int delta);
}

/// <summary>
/// The gamepad cursor: the left stick moves the mouse, A is its left button, X its right one, and the right stick its
/// wheel. Used only on the pad's thread, but for <see cref="IsOn"/>'s reads.
/// </summary>
internal sealed class PadCursor(IPointer pointer, int screenHeight)
{
    private const double DeadZone = 0.18;
    private const double ScreensPerSecond = 1.3;
    private const double NotchesPerSecond = 14;
    private const int WheelStep = 30;

    private volatile bool _isOn;
    private double _restX;
    private double _restY;
    private double _restWheel;
    private bool _left;
    private bool _right;

    public bool IsOn
    {
        get => _isOn;
        set
        {
            _isOn = value;
            pointer.Show(value);
        }
    }

    public void Update(in PadState pad, double seconds)
    {
        // Also when it's off, so turning it off with a button down lets go of it.
        Press(ref _left, IsOn && pad.A, left: true);
        Press(ref _right, IsOn && pad.X, left: false);
        if (!IsOn)
        {
            return;
        }

        var push = Math.Min(Math.Sqrt((pad.MoveX * pad.MoveX) + (pad.MoveY * pad.MoveY)), 1);
        if (push > DeadZone)
        {
            var step = Curve(push) / push * ScreensPerSecond * screenHeight * seconds;
            _restX += pad.MoveX * step;
            _restY -= pad.MoveY * step;
        }

        var (x, y) = ((int)_restX, (int)_restY);
        if (x != 0 || y != 0)
        {
            (_restX, _restY) = (_restX - x, _restY - y);
            pointer.Move(x, y);
        }

        if (Math.Abs(pad.Scroll) > DeadZone)
        {
            _restWheel += Math.CopySign(Curve(Math.Abs(pad.Scroll)), pad.Scroll) * NotchesPerSecond * 120 * seconds;
        }

        if (Math.Abs(_restWheel) >= WheelStep)
        {
            pointer.Wheel((int)_restWheel);
            _restWheel -= (int)_restWheel;
        }
    }

    /// <summary>From nothing at the dead zone's edge to 1, squared so that small pushes are precise.</summary>
    private static double Curve(double push) => Math.Pow((push - DeadZone) / (1 - DeadZone), 2);

    private void Press(ref bool isDown, bool wanted, bool left)
    {
        if (isDown != wanted)
        {
            isDown = wanted;
            pointer.Button(left, wanted);
        }
    }
}

/// <summary>
/// The real mouse pointer, moved as a mouse would move it. So hovering, dragging, the game's own pointers and mouse
/// look (pointer lock) all work, in every frame, and a click counts as the player's.
/// </summary>
internal sealed class SystemPointer(Rect window) : IPointer
{
    public void Show(bool visible) => SetCursorPos(
        visible ? (window.Left + window.Right) / 2 : window.Right - 1,
        visible ? (window.Top + window.Bottom) / 2 : window.Bottom - 1);

    public void Move(int x, int y) => Send(new MouseInput { X = x, Y = y, Flags = MouseMove });

    public void Button(bool left, bool down) =>
        Send(new MouseInput { Flags = left ? (down ? MouseLeftDown : MouseLeftUp) : (down ? MouseRightDown : MouseRightUp) });

    public void Wheel(int delta) => Send(new MouseInput { Data = delta, Flags = MouseWheel });

    private static void Send(MouseInput mouse)
    {
        if (SendInput(1, new Input { Type = InputMouse, Mouse = mouse }, Marshal.SizeOf<Input>()) != 1)
        {
            Log.Write($"Cursor: Windows refused a mouse event ({Marshal.GetLastPInvokeError()})");
        }
    }
}
