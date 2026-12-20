using System.Text;
using System.Text.RegularExpressions;
using Launcher.Core.Launching.Discs;

namespace Launcher.Core.Launching;

// A PS2 game's serial (R6: PCSX2 names its states after it, "<serial> (<CRC>).<slot>.p2s"): the BOOT2 line of the disc's
// SYSTEM.CNF, made a serial as PCSX2 makes it (pcsx2/CDVD/CDVD.cpp, ExecutablePathToSerial), from an ISO, BIN/CUE, gzip,
// CSO, ZSO or CHD image (Discs.DiscImage).
public static partial class TitleId
{
    /// <summary>A <c>SYSTEM.CNF</c> is a few lines, but some discs pad it (PCSX2 reads it whole).</summary>
    private const int MaxSystemCnfSize = 64 * 1024;

    /// <summary>The PS2 game's serial in PCSX2's form (<c>SLUS-20946</c>), or null when its image can't be read or has none. Does file I/O.</summary>
    public static string? ReadPs2(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        if (!File.Exists(path))
        {
            return null;
        }

        try
        {
            using var image = DiscImage.Open(path);
            return image is not null && Iso9660.ReadFile(image, "SYSTEM.CNF", MaxSystemCnfSize) is { } cnf ? Ps2SerialOfSystemCnf(Encoding.ASCII.GetString(cnf)) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            return null;
        }
    }

    /// <summary>The serial a <c>SYSTEM.CNF</c>'s <c>BOOT2</c> line names, as PCSX2 reads it; null without one.</summary>
    public static string? Ps2SerialOfSystemCnf(string systemCnf)
    {
        ArgumentNullException.ThrowIfNull(systemCnf);
        foreach (var line in systemCnf.Split('\n'))
        {
            var equals = line.IndexOf('=', StringComparison.Ordinal);
            if (equals > 0 && line[..equals].Trim() == "BOOT2")
            {
                return Ps2SerialOfBoot(line[(equals + 1)..].Trim());
            }
        }

        return null;
    }

    /// <summary>
    /// PCSX2's serial of a boot path (<c>cdrom0:\SLUS_209.46;1</c> is <c>SLUS-20946</c>): the name after the last <c>\</c>
    /// (else the last <c>:</c>), its <c>;</c> version dropped, shaped <c>????_???.??*</c> or <c>????-???.??*</c>, its dots
    /// dropped, <c>_</c> made <c>-</c>, upper-cased; null for a name of another shape.
    /// </summary>
    public static string? Ps2SerialOfBoot(string boot)
    {
        ArgumentNullException.ThrowIfNull(boot);
        var cut = boot.LastIndexOf('\\');
        var name = boot[((cut >= 0 ? cut : boot.LastIndexOf(':')) + 1)..];
        if (name.LastIndexOf(';') is var version and >= 0)
        {
            name = name[..version];
        }

        return Ps2BootShape().IsMatch(name) ? name.Replace(".", string.Empty, StringComparison.Ordinal).Replace('_', '-').ToUpperInvariant() : null;
    }

    /// <summary>
    /// A PS2 serial reduced to its letters and digits, upper-cased, for comparing: PCSX2's <c>SLUS-20946</c>, RomM's, and a
    /// boot file's <c>SLUS_209.46</c> are the same.
    /// </summary>
    public static string Ps2Key(string serial)
    {
        ArgumentNullException.ThrowIfNull(serial);
        return string.Concat(serial.Where(char.IsAsciiLetterOrDigit)).ToUpperInvariant();
    }

    [GeneratedRegex(@"^.{4}[_-].{3}\..{2}", RegexOptions.CultureInvariant | RegexOptions.Singleline)]
    private static partial Regex Ps2BootShape();
}
