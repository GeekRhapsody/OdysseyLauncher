using System.Text;

namespace Launcher.Core.Launching;

/// <summary>An internet shortcut (<c>.url</c>): a Steam game's (<see cref="SteamShortcut"/>) or a page's (A5 "Browser games").</summary>
public static class InternetShortcut
{
    public const string Extension = ".url";

    /// <summary>Bigger than any shortcut; a bigger file isn't read.</summary>
    private const long MaxBytes = 64 * 1024;

    /// <summary>The address in a shortcut's text, from its <c>[InternetShortcut]</c> section's <c>URL</c>, whatever its scheme; null for none.</summary>
    public static string? Url(string text)
    {
        ArgumentNullException.ThrowIfNull(text);
        var inSection = false;
        foreach (var raw in text.Split('\n'))
        {
            var line = raw.Trim();
            if (line.StartsWith('['))
            {
                inSection = line.Equals("[InternetShortcut]", StringComparison.OrdinalIgnoreCase);
                continue;
            }

            var equals = line.IndexOf('=', StringComparison.Ordinal);
            if (inSection && equals > 0 && line.AsSpan(0, equals).Trim().Equals("URL", StringComparison.OrdinalIgnoreCase))
            {
                return line[(equals + 1)..].Trim();
            }
        }

        return null;
    }

    /// <summary>
    /// The web page the shortcut at <paramref name="path"/> opens; null for another scheme, another kind of file, or one
    /// that can't be read. Reads the file: not on the main thread.
    /// </summary>
    public static Uri? ReadWebAddress(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        if (!Path.GetExtension(path).Equals(Extension, StringComparison.OrdinalIgnoreCase))
        {
            return null;
        }

        try
        {
            var file = new FileInfo(path);
            return file.Exists && file.Length <= MaxBytes && Url(File.ReadAllText(path)) is { } url
                && Uri.TryCreate(url, UriKind.Absolute, out var address) && IsWeb(address) ? address : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    public static bool IsWeb(Uri address)
    {
        ArgumentNullException.ThrowIfNull(address);
        return address.IsAbsoluteUri && (address.Scheme == Uri.UriSchemeHttps || address.Scheme == Uri.UriSchemeHttp);
    }

    /// <summary>Writes a shortcut to a page, as Windows writes one. Never over a file.</summary>
    /// <exception cref="IOException">There's a file of that name, or it couldn't be written.</exception>
    public static void Write(string path, Uri address)
    {
        ArgumentNullException.ThrowIfNull(address);
        using var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write);
        using var writer = new StreamWriter(stream, new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
        writer.Write($"[InternetShortcut]\r\nURL={address.AbsoluteUri}\r\n");
    }
}
