using System.Globalization;

namespace Launcher.Core.Romm;

/// <summary>What the user types for a RomM server (A5 RomM): its address, a certificate's fingerprint and a pairing code.</summary>
public static class RommAddress
{
    /// <summary>
    /// An http or https address with a host, such as <c>http://192.168.0.10:8080</c>, ending in '/' so RomM's paths
    /// resolve under it (RomM can be served under a path); null for anything else, a query or fragment included.
    /// </summary>
    public static Uri? ParseUrl(string text)
    {
        ArgumentNullException.ThrowIfNull(text);
        if (!Uri.TryCreate(text.Trim(), UriKind.Absolute, out var uri)
            || uri.Scheme is not ("http" or "https")
            || string.IsNullOrEmpty(uri.Host)
            || uri.Query.Length > 0
            || uri.Fragment.Length > 0
            || uri.UserInfo.Length > 0)
        {
            return null;
        }

        var builder = new UriBuilder(uri);
        if (!builder.Path.EndsWith('/'))
        {
            builder.Path += "/";
        }

        return builder.Uri;
    }

    /// <summary>A SHA-256 fingerprint as 64 upper-case hex digits, from one written with or without ':' or spaces; null if it isn't one.</summary>
    public static string? ParseFingerprint(string text)
    {
        ArgumentNullException.ThrowIfNull(text);
        var digits = text.Replace(":", string.Empty, StringComparison.Ordinal).Replace(" ", string.Empty, StringComparison.Ordinal);
        return digits.Length == 64 && digits.All(char.IsAsciiHexDigit) ? digits.ToUpperInvariant() : null;
    }

    /// <summary>A fingerprint as people compare them: pairs of hex digits separated by ':'.</summary>
    public static string FormatFingerprint(string fingerprint)
    {
        ArgumentNullException.ThrowIfNull(fingerprint);
        return string.Join(':', fingerprint.Chunk(2).Select(pair => new string(pair)));
    }

    /// <summary>
    /// RomM's pairing code: 8 letters and digits, which RomM shows as "3F8N-5FKA" for a minute. Spaces and dashes typed
    /// between them are dropped and letters made capitals, as RomM itself does with the code it's sent.
    /// </summary>
    public static string? ParsePairingCode(string text)
    {
        ArgumentNullException.ThrowIfNull(text);
        var code = text.Replace(" ", string.Empty, StringComparison.Ordinal).Replace("-", string.Empty, StringComparison.Ordinal);
        return code.Length == 8 && code.All(char.IsAsciiLetterOrDigit) ? code.ToUpperInvariant() : null;
    }

    /// <summary>The leading version of RomM's <c>SYSTEM.VERSION</c> ("5.5.2"); null when it isn't one (a development build's).</summary>
    public static Version? ParseVersion(string? text)
    {
        if (string.IsNullOrWhiteSpace(text))
        {
            return null;
        }

        var end = 0;
        while (end < text.Length && (char.IsAsciiDigit(text[end]) || text[end] == '.'))
        {
            end++;
        }

        var parts = text[..end].Trim('.').Split('.');
        return parts.Length >= 2 && Version.TryParse(string.Join('.', parts.Take(3)), out var version)
            ? version
            : parts.Length == 1 && int.TryParse(parts[0], NumberStyles.None, CultureInfo.InvariantCulture, out var major) ? new Version(major, 0) : null;
    }
}
