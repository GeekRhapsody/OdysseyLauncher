using System.Collections.Concurrent;
using System.ComponentModel;
using System.Runtime.InteropServices;
using static Launcher.Browser.NativeMethods;

namespace Launcher.Browser;

/// <summary>
/// The borderless black window the browser fills, on the screen that has the foreground window (the launcher's), and
/// its message loop. Awaits on its thread come back to it: it's also the thread's synchronisation context.
/// Plain Win32: WinForms would need a Windows-only project, and the solution builds on Linux too.
/// </summary>
internal sealed unsafe class HostWindow : SynchronizationContext
{
    private const string ClassName = "OdysseyBrowser";
    private static HostWindow? _instance;

    private readonly ConcurrentQueue<(SendOrPostCallback Callback, object? State)> _posted = new();
    private readonly bool _offscreen;

    public HostWindow((int Width, int Height)? offscreen)
    {
        _instance = this;
        _offscreen = offscreen is not null;
        var instance = GetModuleHandleW(null);
        fixed (char* name = ClassName)
        {
            var windowClass = new WindowClass
            {
                Size = (uint)sizeof(WindowClass),
                Procedure = &Procedure,
                Instance = instance,
                Background = GetStockObject(BlackBrush),
                ClassName = name,
            };
            if (RegisterClassExW(windowClass) == 0)
            {
                throw new Win32Exception(Marshal.GetLastPInvokeError());
            }
        }

        // Far outside any screen, so a test is never seen.
        Bounds = offscreen is var (width, height)
            ? new Rect { Left = -30000, Top = -30000, Right = -30000 + width, Bottom = -30000 + height }
            : ForegroundScreen();
        Handle = CreateWindowExW(
            _offscreen ? WsExNoActivate | WsExToolWindow : WsExAppWindow, ClassName, "Odyssey Browser", WsPopup | WsClipChildren,
            Bounds.Left, Bounds.Top, Width, Height, 0, 0, instance, 0);
        if (Handle == 0)
        {
            throw new Win32Exception(Marshal.GetLastPInvokeError());
        }
    }

    /// <summary>The window got the keyboard focus, which the page should have.</summary>
    public event Action? Focused;

    /// <summary>Windows asked it to close (Alt+F4, the taskbar).</summary>
    public event Action? CloseAsked;

    public nint Handle { get; }

    public Rect Bounds { get; }

    public int Width => Bounds.Right - Bounds.Left;

    public int Height => Bounds.Bottom - Bounds.Top;

    /// <summary>The player is in this window, so the pad is meant for it. Always true for a test out of sight.</summary>
    public bool IsActive => _offscreen || GetForegroundWindow() == Handle;

    public void Show()
    {
        ShowWindow(Handle, _offscreen ? SwShowNoActivate : SwShow);
        if (!_offscreen)
        {
            SetForegroundWindow(Handle);
        }
    }

    /// <summary>Runs the message loop until <see cref="Close"/>.</summary>
    public static int RunLoop()
    {
        while (GetMessageW(out var message, 0, 0, 0) > 0)
        {
            TranslateMessage(message);
            DispatchMessageW(message);
        }

        return 0;
    }

    public void Close() => DestroyWindow(Handle);

    public override void Post(SendOrPostCallback d, object? state)
    {
        _posted.Enqueue((d, state));
        PostMessageW(Handle, WmApp, 0, 0);
    }

    private static Rect ForegroundScreen()
    {
        var info = new MonitorInfo { Size = (uint)sizeof(MonitorInfo) };
        return GetMonitorInfoW(MonitorFromWindow(GetForegroundWindow(), MonitorDefaultToPrimary), ref info)
            ? info.Monitor
            : throw new InvalidOperationException("Windows gave no screen to open on");
    }

    [UnmanagedCallersOnly]
    private static nint Procedure(nint window, uint message, nint wParam, nint lParam)
    {
        switch (message)
        {
            case WmApp:
                while (_instance!._posted.TryDequeue(out var posted))
                {
                    posted.Callback(posted.State);
                }

                return 0;
            case WmSetFocus:
                _instance!.Focused?.Invoke();
                return 0;
            case WmClose:
                _instance!.CloseAsked?.Invoke();
                return 0;
            case WmDestroy:
                PostQuitMessage(0);
                return 0;
            default:
                return DefWindowProcW(window, message, wParam, lParam);
        }
    }
}
