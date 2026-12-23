using System.Runtime.InteropServices;
using System.Runtime.Versioning;

namespace Launcher.Core.Platform.Linux;

/// <summary>The launcher's window on an X server. Windows, pixmaps and graphics contexts are Xlib's; 0 is its <c>None</c>.</summary>
[SupportedOSPlatform("linux")]
internal static partial class X11Window
{
    private const string Xlib = "libX11.so.6";

    private const int ZPixmap = 2;

    /// <summary>
    /// Makes an opaque picture the window's background and shows it, so the X server paints it again by itself whenever the
    /// window is resized or a window manager takes it over. Otherwise it stays black until the launcher's next frame.
    /// </summary>
    /// <param name="bgra">The picture's rows, four bytes a pixel, blue first: a true-colour window's own layout.</param>
    public static unsafe void HoldPicture(nint display, nint window, ReadOnlySpan<byte> bgra, int width, int height)
    {
        if (XGetGeometry(display, window, out _, out _, out _, out _, out _, out _, out var depth) == 0 || depth is not (24 or 32))
        {
            return;
        }

        fixed (byte* pixels = bgra)
        {
            var image = XCreateImage(display, 0, depth, ZPixmap, 0, (nint)pixels, (uint)width, (uint)height, 32, width * 4);
            if (image == 0)
            {
                return;
            }

            var picture = XCreatePixmap(display, window, (uint)width, (uint)height, depth);
            var context = XCreateGC(display, window, 0, 0);
            _ = XPutImage(display, picture, context, image, 0, 0, 0, 0, (uint)width, (uint)height);
            _ = XSetWindowBackgroundPixmap(display, window, picture);
            _ = XClearWindow(display, window);

            // The server keeps the pixmap for as long as it's the background. XFree leaves the pixels, which are ours, alone.
            _ = XFreePixmap(display, picture);
            _ = XFreeGC(display, context);
            _ = XFree(image);
            _ = XFlush(display);
        }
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
    private static partial nint XCreateImage(nint display, nint visual, uint depth, int format, int offset, nint data, uint width, uint height, int rowPadding, int rowBytes);

    [LibraryImport(Xlib)]
    private static partial int XPutImage(nint display, nint to, nint context, nint image, int fromX, int fromY, int toX, int toY, uint width, uint height);

    [LibraryImport(Xlib)]
    private static partial int XClearWindow(nint display, nint window);

    [LibraryImport(Xlib)]
    private static partial int XFree(nint data);

    [LibraryImport(Xlib)]
    private static partial int XSetWindowBackgroundPixmap(nint display, nint window, nint pixmap);

    [LibraryImport(Xlib)]
    private static partial int XFreePixmap(nint display, nint pixmap);

    [LibraryImport(Xlib)]
    private static partial int XFreeGC(nint display, nint context);

    [LibraryImport(Xlib)]
    private static partial int XFlush(nint display);
}
