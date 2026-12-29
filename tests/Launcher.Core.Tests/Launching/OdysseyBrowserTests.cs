using Launcher.Browser;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>The browser's own classes (<c>src/Launcher.Browser</c>): its arguments, and what it makes of a pad.</summary>
public sealed class OdysseyBrowserTests : IDisposable
{
    private const double Tick = 0.01;
    private static readonly PadState Quit = new(View: true, Menu: true, false, false, false, false, 0, 0, 0);
    private static readonly PadState Toggle = new(View: true, false, false, RightStick: true, false, false, 0, 0, 0);
    private static readonly PadState Reload = new(View: true, false, LeftStick: true, false, false, false, 0, 0, 0);

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    // ---- Arguments ----

    [Theory]
    [InlineData("[InternetShortcut]\r\nURL=https://example.com/play?x=1\r\n", "https://example.com/play?x=1")]
    [InlineData("[{000214A0}]\r\nURL=https://wrong.example/\r\n[InternetShortcut]\r\nIDList=\r\nurl=http://example.com\r\n", "http://example.com/")]
    [InlineData("[InternetShortcut]\r\nURL=steam://rungameid/10\r\n", null)]
    [InlineData("[InternetShortcut]\r\nURL=file:///C:/Windows/win.ini\r\n", null)]
    [InlineData("[InternetShortcut]\r\n", null)]
    [InlineData("", null)]
    public void A_shortcut_s_web_address_is_opened_and_no_other(string text, string? url)
    {
        var file = _dir.File("Game.url", text);

        Assert.Equal(url is not null, Options.TryParse([$"--profile={_dir.Path}", file], out var options, out _));
        Assert.Equal(url, options?.Url);
    }

    [Fact]
    public void The_log_never_has_what_follows_an_address_s_path() =>
        Assert.Equal("https://example.com/play", Browser.Log.Address("https://example.com/play?pass=secret#token"));

    // ---- The pad ----

    [Fact]
    public void Quitting_and_reloading_take_a_second_and_happen_once_a_hold()
    {
        var (loop, _) = NewLoop();
        var (quits, reloads) = (0, 0);
        loop.QuitAsked += () => quits++;
        loop.ReloadAsked += () => reloads++;

        Hold(loop, Quit, 0.9);
        Hold(loop, default, 0.1);
        Hold(loop, Quit, 0.9);
        Assert.Equal(0, quits); // let go in between, so it counts from the start again
        Hold(loop, Quit, 2);
        Hold(loop, Reload, 2);

        Assert.Equal((1, 1), (quits, reloads));
    }

    [Fact]
    public void The_cursor_is_turned_on_and_off_and_lets_go_of_a_button_it_held()
    {
        var (loop, pointer) = NewLoop();
        var states = new List<bool>();
        loop.CursorToggled += states.Add;

        Hold(loop, new PadState { A = true, MoveX = 1 }, 1);
        Assert.Empty(pointer.Did); // off: the pad is the game's

        Hold(loop, Toggle, 0.5);
        Hold(loop, new PadState { A = true }, 0.1);
        Hold(loop, Toggle with { A = true }, 0.1);

        Assert.Equal([true, false], states);
        Assert.Equal(["show", "left down", "hide", "left up"], pointer.Did);
    }

    [Fact]
    public void The_stick_moves_the_cursor_by_how_far_it_s_pushed_and_not_in_its_dead_zone()
    {
        Assert.Equal((0, 0), Moved(new PadState { MoveX = 0.15f, MoveY = -0.05f }));

        var (full, _) = Moved(new PadState { MoveX = 1 });
        Assert.InRange(full, 1390, 1410); // 1.3 screen heights a second, 1080 high
        Assert.InRange(Moved(new PadState { MoveX = 0.5f }).X, 150, full / 4); // precise near the middle

        var (x, y) = Moved(new PadState { MoveX = -0.7071f, MoveY = 0.7071f });
        Assert.InRange(x, -1000, -980); // no faster diagonally
        Assert.Equal(x, y);
    }

    [Fact]
    public void The_right_stick_turns_the_wheel()
    {
        var (loop, pointer) = NewLoop();
        Hold(loop, Toggle, Tick);
        Hold(loop, new PadState { Scroll = -1 }, 1);

        Assert.InRange(pointer.Wheeled, -14 * 120, -13 * 120);
    }

    private static (PadLoop Loop, FakePointer Pointer) NewLoop()
    {
        var pointer = new FakePointer();
        return (new PadLoop(() => default, () => true, new PadCursor(pointer, 1080)), pointer);
    }

    private static void Hold(PadLoop loop, PadState pad, double seconds)
    {
        for (var tick = 0; tick < Math.Round(seconds / Tick); tick++)
        {
            loop.Step(pad, Tick);
        }
    }

    /// <summary>How far a second of <paramref name="pad"/> takes the cursor.</summary>
    private static (int X, int Y) Moved(PadState pad)
    {
        var (loop, pointer) = NewLoop();
        Hold(loop, Toggle, Tick);
        Hold(loop, pad, 1);
        return (pointer.X, pointer.Y);
    }

    private sealed class FakePointer : IPointer
    {
        public List<string> Did { get; } = [];

        public int X { get; private set; }

        public int Y { get; private set; }

        public int Wheeled { get; private set; }

        public void Show(bool visible) => Did.Add(visible ? "show" : "hide");

        public void Move(int x, int y) => (X, Y) = (X + x, Y + y);

        public void Button(bool left, bool down) => Did.Add($"{(left ? "left" : "right")} {(down ? "down" : "up")}");

        public void Wheel(int delta) => Wheeled += delta;
    }
}
