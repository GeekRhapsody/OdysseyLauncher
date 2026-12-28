using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;

namespace Launcher.Core.Tests.TestSupport;

/// <summary>
/// A Windows desktop of its own, never switched to: a program started on it gets its window in front and the keyboard
/// focus as it would for real, without being seen or touching the user's screen, mouse or focus.
/// </summary>
internal sealed partial class HiddenDesktop : IDisposable
{
    private const uint AllAccess = 0x10000000; // GENERIC_ALL

    private readonly string _name = $"OdysseyTests-{Guid.NewGuid():N}";
    private readonly nint _handle;

    public HiddenDesktop()
    {
        _handle = CreateDesktopW(_name, 0, 0, 0, AllAccess, 0);
        if (_handle == 0)
        {
            throw new Win32Exception(Marshal.GetLastPInvokeError());
        }
    }

    public void Dispose() => CloseDesktop(_handle);

    /// <summary>Starts <paramref name="program"/> on it. The arguments mustn't need more than quotes around them.</summary>
    public Process Start(string program, params IEnumerable<string> arguments)
    {
        var desktop = Marshal.StringToHGlobalUni(_name);
        try
        {
            var startup = new StartupInfo { Size = Marshal.SizeOf<StartupInfo>(), Desktop = desktop };
            var line = string.Join(' ', arguments.Prepend(program).Select(a => $"\"{a}\"")) + '\0';
            if (!CreateProcessW(program, line.ToCharArray(), 0, 0, false, 0, 0, null, startup, out var started))
            {
                throw new Win32Exception(Marshal.GetLastPInvokeError());
            }

            // Its exit code can only be read through a handle opened while it runs: Process opens its own here.
            var process = Process.GetProcessById(started.ProcessId);
            _ = process.SafeHandle;
            CloseHandle(started.Thread);
            CloseHandle(started.Process);
            return process;
        }
        finally
        {
            Marshal.FreeHGlobal(desktop);
        }
    }

    /// <summary>
    /// Asks the window of <paramref name="windowClass"/> to close, as Alt+F4 does: from a thread on the desktop, as
    /// windows take messages only from their own. A pad won't do here: no window of a desktop out of sight is Windows'
    /// foreground one. False when there's no such window.
    /// </summary>
    public bool Close(string windowClass)
    {
        const uint WmClose = 0x0010;
        var asked = false;
        var thread = new Thread(() => asked = SetThreadDesktop(_handle)
            && FindWindowW(windowClass, null) is not 0 and var window && PostMessageW(window, WmClose, 0, 0));
        thread.Start();
        thread.Join();
        return asked;
    }

    [LibraryImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static partial bool SetThreadDesktop(nint desktop);

    [LibraryImport("user32.dll", StringMarshalling = StringMarshalling.Utf16)]
    private static partial nint FindWindowW(string windowClass, string? title);

    [LibraryImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static partial bool PostMessageW(nint window, uint message, nint wParam, nint lParam);

    [LibraryImport("user32.dll", StringMarshalling = StringMarshalling.Utf16, SetLastError = true)]
    private static partial nint CreateDesktopW(string name, nint device, nint mode, uint flags, uint access, nint security);

    [LibraryImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static partial bool CloseDesktop(nint desktop);

    [LibraryImport("kernel32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static partial bool CloseHandle(nint handle);

    [LibraryImport("kernel32.dll", StringMarshalling = StringMarshalling.Utf16, SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static partial bool CreateProcessW(
        string program, [In, Out] char[] commandLine, nint processSecurity, nint threadSecurity, [MarshalAs(UnmanagedType.Bool)] bool inherit,
        uint flags, nint environment, string? folder, in StartupInfo startup, out ProcessInformation started);

    [StructLayout(LayoutKind.Sequential)]
    private struct StartupInfo
    {
        public int Size;
        public nint Reserved;
        public nint Desktop;
        public nint Title;
        public int X;
        public int Y;
        public int Width;
        public int Height;
        public int WidthInCharacters;
        public int HeightInCharacters;
        public int Fill;
        public int Flags;
        public short ShowWindow;
        public short ReservedSize;
        public nint ReservedData;
        public nint Input;
        public nint Output;
        public nint Error;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct ProcessInformation
    {
        public nint Process;
        public nint Thread;
        public int ProcessId;
        public int ThreadId;
    }
}
