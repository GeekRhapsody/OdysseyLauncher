using System.Drawing;
using System.Globalization;
using System.Text.Json;
using Microsoft.Web.WebView2.Core;

namespace Launcher.Browser;

/// <summary>
/// The browser filling the window, and its side of the talk with <c>game-page.js</c>, which finds the game on the page.
/// Only on the window's thread, which every await comes back to.
/// </summary>
internal sealed class GameView(HostWindow window, Options options)
{
    private const double MinZoom = 1;
    private const double MaxZoom = 5;
    private const int MaxPageLogLines = 200;
    private const string Hint = "View + Menu (hold): quit      View + right stick (press): cursor on or off";
    private static readonly TimeSpan CloseWait = TimeSpan.FromSeconds(1);

    private CoreWebView2Controller? _controller;
    private int _pageLogLines;
    private bool _cursorOn;
    private bool _hinted;

    public event Action<string>? QuitAsked;

    public event Action<string>? Failed;

    /// <summary>The first time the page shows the game, or itself.</summary>
    public event Action? GameShown;

    /// <summary>The game is at its place and size, or the page is shown as it is.</summary>
    public event Action? GameSettled;

    public double Zoom => _controller?.ZoomFactor ?? 1;

    /// <exception cref="WebView2RuntimeNotFoundException">WebView2 isn't on this computer.</exception>
    public async Task OpenAsync()
    {
        var environment = await CoreWebView2Environment.CreateAsync(
            null, options.Profile, new CoreWebView2EnvironmentOptions { AdditionalBrowserArguments = BrowserArguments() }).ConfigureAwait(true);
        Log.Write("WebView2 " + environment.BrowserVersionString);
        _controller = await environment.CreateCoreWebView2ControllerAsync(window.Handle).ConfigureAwait(true);
        _controller.DefaultBackgroundColor = Color.Black;
        _controller.Bounds = new Rectangle(0, 0, window.Width, window.Height);
        _controller.AcceleratorKeyPressed += OnKey;

        var core = _controller.CoreWebView2;
        core.IsMuted = options.Offscreen is not null;
        Configure(core.Settings);
        Guard(core);
        core.WebMessageReceived += (_, e) => OnPageMessage(e.WebMessageAsJson);
        core.DOMContentLoaded += (_, _) => SendCursor();
        core.NavigationCompleted += (_, e) =>
        {
            Log.Write(e.IsSuccess ? "Page loaded" : $"Page not loaded: {e.WebErrorStatus}");
            if (!e.IsSuccess)
            {
                // The browser's own error page is up: nothing to look for on it.
                core.PostWebMessageAsJson("""{"kind":"show"}""");
            }
        };
        await core.AddScriptToExecuteOnDocumentCreatedAsync(PageScript()).ConfigureAwait(true);

        Log.Write("Opening " + Log.Address(options.Url));
        core.Navigate(options.Url);
        Focus();
    }

    public void Focus()
    {
        if (options.Offscreen is null)
        {
            _controller?.MoveFocus(CoreWebView2MoveFocusReason.Programmatic);
        }
    }

    public void Reload()
    {
        Log.Write("Reload");
        _controller?.CoreWebView2.Reload();
    }

    /// <param name="say">Say so on the screen.</param>
    public void CursorChanged(bool on, bool say)
    {
        Log.Write("Cursor " + (on ? "on" : "off"));
        _cursorOn = on;
        SendCursor();
        if (say)
        {
            Toast(on ? "Cursor on: A clicks, X right-clicks, right stick scrolls" : "Cursor off", 2500);
        }
    }

    /// <summary>Sends the page a mouse event the browser treats as the player's own. At the page's own coordinates.</summary>
    public Task MouseAsync(string type, double x, double y, string button = "none", double wheel = 0) =>
        _controller!.CoreWebView2.CallDevToolsProtocolMethodAsync("Input.dispatchMouseEvent", string.Create(
            CultureInfo.InvariantCulture,
            $$"""{"type":"{{type}}","x":{{x}},"y":{{y}},"button":"{{button}}","clickCount":1,"deltaX":0,"deltaY":{{-wheel}}}"""));

    /// <summary>Leaves the page, so a game that saves as it's closed can, then closes the browser.</summary>
    public async Task CloseAsync()
    {
        if (_controller is null)
        {
            return;
        }

        var left = new TaskCompletionSource();
        _controller.CoreWebView2.NavigationCompleted += (_, _) => left.TrySetResult();
        _controller.CoreWebView2.Navigate("about:blank");
        await Task.WhenAny(left.Task, Task.Delay(CloseWait)).ConfigureAwait(true);

        // As it closes, Windows gives the keyboard focus back to the window, which passes it to the page (Focus): by then
        // there must be none, as a closed one throws, and an exception in a window's procedure ends the program.
        var closing = _controller;
        _controller = null;
        closing.Close();
    }

    private static void Configure(CoreWebView2Settings settings)
    {
        settings.AreBrowserAcceleratorKeysEnabled = false;
        settings.AreDefaultContextMenusEnabled = false;
        settings.AreDevToolsEnabled = false;
        settings.AreHostObjectsAllowed = false;
        settings.IsGeneralAutofillEnabled = false;
        settings.IsPasswordAutosaveEnabled = false;
        settings.IsPinchZoomEnabled = false;
        settings.IsStatusBarEnabled = false;
        settings.IsSwipeNavigationEnabled = false;
        settings.IsZoomControlEnabled = false;
    }

    /// <summary>A game's page may use the web and nothing else: no windows, downloads, other programs or devices.</summary>
    private void Guard(CoreWebView2 core)
    {
        core.NewWindowRequested += (_, e) =>
        {
            Log.Write("Blocked a new window: " + Log.Address(e.Uri));
            e.Handled = true;
        };
        core.DownloadStarting += (_, e) =>
        {
            Log.Write("Blocked a download");
            e.Cancel = true;
        };
        core.LaunchingExternalUriScheme += (_, e) =>
        {
            Log.Write("Blocked opening another program");
            e.Cancel = true;
        };
        core.NavigationStarting += (_, e) =>
        {
            // The zoom that fitted the last page's game is remembered for its site.
            _controller!.ZoomFactor = MinZoom;
            if (!e.Uri.StartsWith("http", StringComparison.OrdinalIgnoreCase) && e.Uri != "about:blank")
            {
                Log.Write("Blocked leaving the web");
                e.Cancel = true;
            }
        };
        core.PermissionRequested += (_, e) => Decide(e);
        core.WindowCloseRequested += (_, _) => QuitAsked?.Invoke("the page");
        core.ProcessFailed += (_, e) =>
        {
            Log.Write($"Browser process failed: {e.ProcessFailedKind}, {e.Reason}");
            if (e.ProcessFailedKind == CoreWebView2ProcessFailedKind.BrowserProcessExited)
            {
                Failed?.Invoke("the browser stopped");
            }
        };
    }

    private static void Decide(CoreWebView2PermissionRequestedEventArgs e)
    {
        var allow = e.PermissionKind is CoreWebView2PermissionKind.Autoplay or CoreWebView2PermissionKind.PersistentStorage;
        Log.Write($"Permission {e.PermissionKind}: {(allow ? "allowed" : "denied")}");
        e.State = allow ? CoreWebView2PermissionState.Allow : CoreWebView2PermissionState.Deny;
    }

    private static string ReadPageScript()
    {
        using var reader = new StreamReader(typeof(GameView).Assembly.GetManifestResourceStream("game-page.js")!);
        return reader.ReadToEnd();
    }

    private string PageScript() => $"({ReadPageScript()})({(options.WholePage ? "true" : "false")});";

    private string BrowserArguments()
    {
        var arguments = new List<string>();
        if (!options.BrowserAutoplay)
        {
            arguments.Add("--autoplay-policy=no-user-gesture-required");
        }

        if (options.Offscreen is not null)
        {
            // A window nobody sees is slowed to a frame a second.
            arguments.Add("--disable-backgrounding-occluded-windows --disable-renderer-backgrounding --disable-background-timer-throttling");
        }

        if (options.DebugPort != 0)
        {
            arguments.Add(string.Create(CultureInfo.InvariantCulture, $"--remote-debugging-port={options.DebugPort}"));
        }

        return string.Join(' ', arguments);
    }

    /// <summary>To the page only, which passes it to the frames on it: what the host sends a frame didn't arrive there.</summary>
    private void SendCursor() => _controller?.CoreWebView2.PostWebMessageAsJson(
        _cursorOn ? """{"kind":"cursor","on":true}""" : """{"kind":"cursor","on":false}""");

    private void Toast(string text, int milliseconds) => _controller?.CoreWebView2.PostWebMessageAsJson(string.Create(
        CultureInfo.InvariantCulture, $$"""{"kind":"toast","text":"{{JsonEncodedText.Encode(text)}}","ms":{{milliseconds}}}"""));

    /// <summary>From <c>game-page.js</c>, or from the page faking it, so nothing here can do more than the page could.</summary>
    private async void OnPageMessage(string json)
    {
        try
        {
            using var message = JsonDocument.Parse(json);
            var root = message.RootElement;
            switch (root.GetProperty("kind").GetString())
            {
                case "click":
                    var (x, y) = (root.GetProperty("x").GetDouble(), root.GetProperty("y").GetDouble());
                    await MouseAsync("mouseMoved", x, y).ConfigureAwait(true);
                    await MouseAsync("mousePressed", x, y, "left").ConfigureAwait(true);
                    await MouseAsync("mouseReleased", x, y, "left").ConfigureAwait(true);
                    break;
                case "zoom":
                    _controller!.ZoomFactor = Math.Clamp(root.GetProperty("factor").GetDouble(), MinZoom, MaxZoom);
                    break;
                case "shown" when !_hinted:
                    _hinted = true;
                    GameShown?.Invoke();
                    Toast(Hint, 6000);
                    break;
                case "settled":
                    GameSettled?.Invoke();
                    break;
                case "log" when _pageLogLines++ < MaxPageLogLines:
                    var text = root.GetProperty("text").GetString() ?? string.Empty;
                    Log.Write("Page: " + text.ReplaceLineEndings(" ")[..Math.Min(text.Length, 200)]);
                    break;
            }
        }
        catch (Exception e)
        {
            Log.Write($"A message from the page failed: {e.GetType().Name}: {e.Message}");
        }
    }

    private void OnKey(object? sender, CoreWebView2AcceleratorKeyPressedEventArgs e)
    {
        const uint F4 = 0x73;
        if (e.KeyEventKind == CoreWebView2KeyEventKind.SystemKeyDown && e.VirtualKey == F4)
        {
            e.Handled = true;
            QuitAsked?.Invoke("Alt+F4");
        }
    }
}

/// <summary>Testing: a cursor inside the page only, for a run out of sight, which mustn't move the real mouse.</summary>
internal sealed class PagePointer(HostWindow window, GameView view) : IPointer
{
    private double _x;
    private double _y;

    public void Show(bool visible) => (_x, _y) = (window.Width / 2.0, window.Height / 2.0);

    public void Move(int x, int y)
    {
        (_x, _y) = (Math.Clamp(_x + x, 0, window.Width - 1), Math.Clamp(_y + y, 0, window.Height - 1));
        Send("mouseMoved");
    }

    public void Button(bool left, bool down)
    {
        Log.Write(FormattableString.Invariant($"Cursor: {(left ? "left" : "right")} {(down ? "down" : "up")} at {_x:0},{_y:0}"));
        Send(down ? "mousePressed" : "mouseReleased", left ? "left" : "right");
    }

    public void Wheel(int delta) => Send("mouseWheel", wheel: delta);

    private void Send(string type, string button = "none", double wheel = 0)
    {
        var (x, y) = (_x, _y);
        window.Post(_ => _ = view.MouseAsync(type, x / view.Zoom, y / view.Zoom, button, wheel), null);
    }
}
