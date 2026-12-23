using System.Runtime.InteropServices;
using System.Runtime.Versioning;

namespace Launcher.Core.Platform.Linux;

/// <summary>The launcher's window on an X server. Windows, pixmaps and graphics contexts are Xlib's; 0 is its <c>None</c>.</summary>
[SupportedOSPlatform("linux")]
internal static partial class X11Window
{
    private const string Xlib = "libX11.so.6";

    /// <summary>
    /// Makes the window's background what it shows now, so the X server paints it again by itself whenever the window is
    /// resized or a window manager takes it over. Otherwise it stays black until the launcher's next frame.
    /// </summary>
    public static void HoldPicture(nint display, nint window)
    {
        if (XGetGeometry(display, window, out _, out _, out _, out var width, out var height, out _, out var depth) == 0)
        {
            return;
        }

        var picture = XCreatePixmap(display, window, width, height, depth);
        var context = XCreateGC(display, window, 0, 0);
        _ = XCopyArea(display, window, picture, context, 0, 0, width, height, 0, 0);
        _ = XSetWindowBackgroundPixmap(display, window, picture);

        // The server keeps the pixmap for as long as it's the background.
        _ = XFreePixmap(display, picture);
        _ = XFreeGC(display, context);
        _ = XFlush(display);
    }

    /// <summary>No background again: the window's frames are all it shows.</summary>
    public static void ReleasePicture(nint display, nint window) => _ = XSetWindowBackgroundPixmap(display, window, 0);

    [LibraryImport(Xlib)]
    private static partial int XGetGeometry(nint display, nint drawable, out nint root, out int x, out int y, out uint width, out uint height, out uint border, out uint depth);

    [LibraryImport(Xlib)]
    private static partial nint XCreatePixmap(nint display, nint drawable, uint width, uint height, uint depth);

    [LibraryImport(Xlib)]
    private static partial nint XCreateGC(nint display, nint drawable, nuint mask, nint values);

    [LibraryImport(Xlib)]
    private static partial int XCopyArea(nint display, nint from, nint to, nint context, int fromX, int fromY, uint width, uint height, int toX, int toY);

    [LibraryImport(Xlib)]
    private static partial int XSetWindowBackgroundPixmap(nint display, nint window, nint pixmap);

    [LibraryImport(Xlib)]
    private static partial int XFreePixmap(nint display, nint pixmap);

    [LibraryImport(Xlib)]
    private static partial int XFreeGC(nint display, nint context);

    [LibraryImport(Xlib)]
    private static partial int XFlush(nint display);
}
