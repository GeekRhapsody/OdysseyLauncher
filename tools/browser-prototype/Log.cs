using System.Globalization;

namespace Launcher.Browser;

/// <summary>A log file, started afresh on each run. Never pass it a page's full address: use <see cref="Address"/>.</summary>
internal static class Log
{
    private static readonly Lock Gate = new();
    private static StreamWriter? _writer;

    public static void Open(string file)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(file)!);
        _writer = new StreamWriter(file) { AutoFlush = true };
    }

    public static void Write(string line)
    {
        lock (Gate)
        {
            _writer?.WriteLine(DateTime.Now.ToString("HH:mm:ss.fff ", CultureInfo.InvariantCulture) + line);
        }
    }

    /// <summary>An address without its query and fragment, which can hold passes and tokens.</summary>
    public static string Address(string url) =>
        Uri.TryCreate(url, UriKind.Absolute, out var uri) ? uri.GetLeftPart(UriPartial.Path) : "(not an address)";
}
