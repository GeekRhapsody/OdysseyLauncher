using System.Diagnostics.CodeAnalysis;
using System.Globalization;

namespace Launcher.Browser;

/// <param name="Url">The page to open.</param>
/// <param name="Profile">The browser's own folder: saves, cookies and cache.</param>
/// <param name="WholePage">Show the page as it is, without looking for the game on it.</param>
/// <param name="CursorOn">Turn the cursor on once the game has settled.</param>
/// <param name="BrowserAutoplay">Leave sound to the browser's own rule: none until the player presses something.</param>
/// <param name="Offscreen">Testing: run out of sight at this size, muted, never touching the real mouse or the focus.</param>
/// <param name="DebugPort">Testing, in Debug builds only, as other programs can drive the page through it: the DevTools protocol's port, or 0.</param>
/// <param name="PadScript">Testing: a <see cref="Browser.PadScript"/> played instead of the real pads, once the game has settled.</param>
internal sealed record Options(
    string Url, string Profile, string LogFile, bool WholePage, bool CursorOn, bool BrowserAutoplay, (int Width, int Height)? Offscreen,
    int DebugPort, PadScript? PadScript)
{
    /// <summary>For a run by hand: the launcher gives both of them (Launcher.Core's <c>OdysseyBrowser.Prepare</c>).</summary>
    private static readonly string DataFolder =
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "OdysseyLauncher");

    public static string LogFileOf(string[] args) => Path.GetFullPath(Value(args, "--log") ?? Path.Combine(DataFolder, "logs", "browser.log"));

    public static bool TryParse(string[] args, [NotNullWhen(true)] out Options? options, out string error)
    {
        options = null;
        try
        {
            var target = args.SingleOrDefault(arg => !arg.StartsWith("--", StringComparison.Ordinal))
                ?? throw new FormatException("give a .url file or an address");
            var size = Value(args, "--offscreen")?.Split('x').Select(part => int.Parse(part, CultureInfo.InvariantCulture)).ToArray();
            options = new Options(
                ReadTarget(target),
                Path.GetFullPath(Value(args, "--profile") ?? Path.Combine(DataFolder, "browser", "shared")),
                LogFileOf(args),
                args.Contains("--whole-page"),
                args.Contains("--cursor"),
                args.Contains("--browser-autoplay"),
                size is null ? null : (size[0], size[1]),
#if DEBUG
                int.Parse(Value(args, "--debug-port") ?? "0", CultureInfo.InvariantCulture),
#else
                0,
#endif
                Value(args, "--pad-script") is { } script ? PadScript.Parse(script) : null);
            error = string.Empty;
            return true;
        }
        catch (Exception e) when (e is FormatException or OverflowException or InvalidOperationException or IndexOutOfRangeException or IOException or UnauthorizedAccessException)
        {
            error = e.Message;
            return false;
        }
    }

    private static string? Value(string[] args, string name) =>
        args.LastOrDefault(arg => arg.StartsWith(name + "=", StringComparison.Ordinal))?[(name.Length + 1)..];

    /// <summary>The address itself, or the one in an internet shortcut. Web addresses only: a shortcut can hold any scheme.</summary>
    private static string ReadTarget(string target)
    {
        var url = target.EndsWith(".url", StringComparison.OrdinalIgnoreCase) && File.Exists(target) ? ReadShortcut(target) : target;
        return Uri.TryCreate(url, UriKind.Absolute, out var uri) && (uri.Scheme == Uri.UriSchemeHttps || uri.Scheme == Uri.UriSchemeHttp)
            ? uri.AbsoluteUri
            : throw new FormatException("not a web address (http or https)");
    }

    private static string ReadShortcut(string file)
    {
        var inSection = false;
        foreach (var line in File.ReadLines(file).Select(line => line.Trim()))
        {
            if (line.StartsWith('['))
            {
                inSection = line.Equals("[InternetShortcut]", StringComparison.OrdinalIgnoreCase);
            }
            else if (inSection && line.StartsWith("URL=", StringComparison.OrdinalIgnoreCase))
            {
                return line[4..].Trim();
            }
        }

        throw new FormatException("the shortcut has no URL");
    }
}
