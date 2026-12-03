using System.Buffers.Binary;
using System.Text;

namespace Launcher.Core.Launching;

/// <summary>
/// The local path a Windows shortcut (<c>.lnk</c>) leads to, read from the file itself as Microsoft's [MS-SHLLINK]
/// describes it: the header, the optional ID list (skipped), then the link info's local base path (Unicode when the
/// shortcut has it) and common path suffix. A shortcut to a network share or a shell folder has none. For finding a
/// PC game's folder (A5 Profiles, "PC games").
/// </summary>
public static class ShellLink
{
    private const int HeaderSize = 0x4C;
    private const uint HasLinkTargetIdList = 0x1;
    private const uint HasLinkInfo = 0x2;
    private const uint VolumeIdAndLocalBasePath = 0x1;

    /// <summary>Bigger than any shortcut; a bigger file isn't read.</summary>
    private const long MaxBytes = 1024 * 1024;

    /// <summary>The shortcut's target, or null when it has no local one or can't be read.</summary>
    public static string? TargetOf(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        try
        {
            var file = new FileInfo(path);
            return file.Exists && file.Length <= MaxBytes ? Parse(File.ReadAllBytes(path)) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    /// <summary>A shortcut's target from its bytes, or null.</summary>
    public static string? Parse(ReadOnlySpan<byte> link)
    {
        if (link.Length < HeaderSize || BinaryPrimitives.ReadUInt32LittleEndian(link) != HeaderSize)
        {
            return null;
        }

        var flags = BinaryPrimitives.ReadUInt32LittleEndian(link[20..]);
        var at = HeaderSize;
        if ((flags & HasLinkTargetIdList) != 0)
        {
            if (at + 2 > link.Length)
            {
                return null;
            }

            at += 2 + BinaryPrimitives.ReadUInt16LittleEndian(link[at..]);
        }

        if ((flags & HasLinkInfo) == 0 || at + 28 > link.Length)
        {
            return null;
        }

        var info = link[at..];
        var size = (int)BinaryPrimitives.ReadUInt32LittleEndian(info);
        var headerSize = BinaryPrimitives.ReadUInt32LittleEndian(info[4..]);
        if (size > info.Length || (BinaryPrimitives.ReadUInt32LittleEndian(info[8..]) & VolumeIdAndLocalBasePath) == 0)
        {
            return null;
        }

        info = info[..size];
        string? basePath;
        string? suffix;
        if (headerSize >= 0x24 && info.Length >= 0x24)
        {
            basePath = Unicode(info, (int)BinaryPrimitives.ReadUInt32LittleEndian(info[28..]));
            suffix = Unicode(info, (int)BinaryPrimitives.ReadUInt32LittleEndian(info[32..]));
        }
        else
        {
            basePath = Ansi(info, (int)BinaryPrimitives.ReadUInt32LittleEndian(info[16..]));
            suffix = Ansi(info, (int)BinaryPrimitives.ReadUInt32LittleEndian(info[24..]));
        }

        return string.IsNullOrEmpty(basePath) ? null : basePath + suffix;
    }

    private static string? Ansi(ReadOnlySpan<byte> info, int offset)
    {
        if (offset <= 0 || offset >= info.Length)
        {
            return null;
        }

        var text = info[offset..];
        var end = text.IndexOf((byte)0);
        return Encoding.Latin1.GetString(end < 0 ? text : text[..end]);
    }

    private static string? Unicode(ReadOnlySpan<byte> info, int offset)
    {
        if (offset <= 0 || offset >= info.Length)
        {
            return null;
        }

        var text = info[offset..];
        var end = 0;
        while (end + 1 < text.Length && (text[end] != 0 || text[end + 1] != 0))
        {
            end += 2;
        }

        return Encoding.Unicode.GetString(text[..end]);
    }
}
