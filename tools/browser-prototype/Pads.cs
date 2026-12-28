using static Launcher.Browser.NativeMethods;

namespace Launcher.Browser;

/// <summary>What the hotkeys and the cursor use of a pad. Sticks run from -1 to 1, right and up positive.</summary>
internal readonly record struct PadState(
    bool View, bool Menu, bool LeftStick, bool RightStick, bool A, bool X, float MoveX, float MoveY, float Scroll);

/// <summary>
/// The connected Xbox-style pads read through XInput, as one: any pad's buttons, and the stick pushed furthest. Other
/// pads (PlayStation, Switch) work in the games, which read them through the browser, but not here yet.
/// </summary>
internal sealed class XInputPads
{
    private const int Slots = 4;
    private const long LookAgainMs = 2000;
    private readonly long[] _nextLook = new long[Slots];

    public PadState Read()
    {
        var all = default(PadState);
        for (var slot = 0; slot < Slots; slot++)
        {
            // Asking for a pad that isn't there is slow, so an empty slot is looked at only now and then.
            if (Environment.TickCount64 < _nextLook[slot])
            {
                continue;
            }

            if (XInputGetState((uint)slot, out var pad) != 0)
            {
                _nextLook[slot] = Environment.TickCount64 + LookAgainMs;
                continue;
            }

            all = Merge(all, pad);
        }

        return all;
    }

    private static PadState Merge(in PadState all, in XInputState pad)
    {
        var buttons = pad.Buttons;
        return new PadState(
            all.View || (buttons & 0x0020) != 0,
            all.Menu || (buttons & 0x0010) != 0,
            all.LeftStick || (buttons & 0x0040) != 0,
            all.RightStick || (buttons & 0x0080) != 0,
            all.A || (buttons & 0x1000) != 0,
            all.X || (buttons & 0x4000) != 0,
            Furthest(all.MoveX, pad.LeftX),
            Furthest(all.MoveY, pad.LeftY),
            Furthest(all.Scroll, pad.RightY));
    }

    private static float Furthest(float soFar, short raw)
    {
        var value = Math.Max(raw / 32767f, -1f);
        return Math.Abs(value) > Math.Abs(soFar) ? value : soFar;
    }
}

/// <summary>
/// Testing: a made-up pad, as steps like <c>wait:2000;view+r3:200;right:600;a:100</c> (what's held, and for how many
/// milliseconds), played from <see cref="Start"/>.
/// </summary>
internal sealed class PadScript
{
    private readonly (PadState State, long EndMs)[] _steps;
    private long _started = -1;

    private PadScript((PadState State, long EndMs)[] steps) => _steps = steps;

    public static PadScript Parse(string text)
    {
        var end = 0L;
        return new PadScript([.. text.Split(';', StringSplitOptions.RemoveEmptyEntries).Select(step =>
        {
            var parts = step.Split(':');
            var held = parts[0].Split('+');
            end += long.Parse(parts[1], System.Globalization.CultureInfo.InvariantCulture);
            return (new PadState(
                held.Contains("view"), held.Contains("menu"), held.Contains("l3"), held.Contains("r3"), held.Contains("a"), held.Contains("x"),
                held.Contains("right") ? 1 : held.Contains("left") ? -1 : 0,
                held.Contains("up") ? 1 : held.Contains("down") ? -1 : 0,
                held.Contains("scrollup") ? 1 : held.Contains("scrolldown") ? -1 : 0), end);
        })]);
    }

    public void Start() => Interlocked.CompareExchange(ref _started, Environment.TickCount64, -1);

    public PadState Read()
    {
        var started = Interlocked.Read(ref _started);
        var now = Environment.TickCount64 - started;
        return started < 0 ? default : _steps.FirstOrDefault(step => now < step.EndMs).State;
    }
}
