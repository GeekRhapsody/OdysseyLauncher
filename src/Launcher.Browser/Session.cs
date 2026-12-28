using Microsoft.Web.WebView2.Core;
using static Launcher.Browser.NativeMethods;

namespace Launcher.Browser;

/// <summary>One play: the window, the page and the pad, until the player quits.</summary>
internal sealed class Session
{
    private readonly HostWindow _window;
    private readonly GameView _view;
    private readonly PadLoop _pads;
    private int _exitCode;
    private bool _quitting;

    private Session(Options options)
    {
        _window = new HostWindow(options.Offscreen);
        SynchronizationContext.SetSynchronizationContext(_window);
        _view = new GameView(_window, options);
        IPointer pointer = options.Offscreen is null ? new SystemPointer(_window.Bounds) : new PagePointer(_window, _view);
        var cursor = new PadCursor(pointer, _window.Height);
        _pads = new PadLoop(
            options.PadScript is { } script ? script.Read : new XInputPads().Read,
            () => _window.IsActive, cursor);

        // From the pad's thread to this one, which the browser belongs to.
        _pads.QuitAsked += () => OnWindow(() => Quit("the pad"));
        _pads.ReloadAsked += () => OnWindow(_view.Reload);
        _pads.CursorToggled += on => OnWindow(() => _view.CursorChanged(on, say: true));
        _window.Focused += _view.Focus;
        _window.CloseAsked += () => Quit("Windows");
        _view.QuitAsked += Quit;
        _view.Failed += reason => Fail(reason);
        _view.GameSettled += () => options.PadScript?.Start();
        if (options.CursorOn)
        {
            _view.GameShown += () =>
            {
                cursor.IsOn = true;
                _view.CursorChanged(true, say: false);
            };
        }

        if (options.Offscreen is null)
        {
            pointer.Show(false);
        }
    }

    /// <summary>Runs until the player quits, on this thread; the exit code.</summary>
    public static int Run(Options options)
    {
        try
        {
            var session = new Session(options);
            session._window.Show();
            session.Start();
            HostWindow.RunLoop();
            session._pads.Dispose();
            return session._exitCode;
        }
        catch (Exception e)
        {
            Log.Write("Failed: " + e);
            return ExitCode.Failed;
        }
    }

    private async void Start()
    {
        try
        {
            // A pad isn't input to Windows, which would turn the screen off or start the screen saver mid-game.
            SetThreadExecutionState(EsContinuous | EsDisplayRequired | EsSystemRequired);
            _pads.Start();
            await _view.OpenAsync().ConfigureAwait(true);
        }
        catch (WebView2RuntimeNotFoundException)
        {
            Fail("WebView2 isn't on this computer", ExitCode.NoWebView2);
        }
        catch (Exception e)
        {
            Fail(e.ToString());
        }
    }

    private void OnWindow(Action action) => _window.Post(static state => ((Action)state!)(), action);

    private void Fail(string reason, int exitCode = ExitCode.Failed)
    {
        Log.Write("Failed: " + reason);
        _exitCode = exitCode;
        _window.Close();
    }

    private async void Quit(string by)
    {
        if (_quitting)
        {
            return;
        }

        _quitting = true;
        Log.Write("Quit, asked by " + by);
        try
        {
            await _view.CloseAsync().ConfigureAwait(true);
        }
        catch (Exception e)
        {
            Log.Write("Closing the page failed: " + e);
        }

        _window.Close();
    }
}
