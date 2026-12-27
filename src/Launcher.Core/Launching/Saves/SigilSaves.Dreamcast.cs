using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

// Dreamcast games on RetroArch's Flycast (R12, 2026-12-27; docs/ARCHITECTURE.md A5 RomM, "Saves sigil translates"): the
// memory cards (VMUs) of the game's own that its launch sets (ProfileSaves.SegaCd.cs), named after its disc's product
// number, one a port. sigil leaves out those with no save on them, as Flycast makes every port's as a game starts.
public static partial class SigilSaves
{
    internal const string Dreamcast = "dreamcast";

    /// <summary>sigil's name for the first port's memory card, the one it takes a card alone in its file for.</summary>
    private const string FirstVmu = "vmu_A1.bin";

    private static readonly string[] VmuPorts = ["A1", "A2", "B1", "B2", "C1", "C2", "D1", "D2"];

    /// <summary>The product number of a Dreamcast game's disc (<c>T-8111N</c>), which Flycast names its cards by, or null when sigil can't read it. File I/O, once a run: a disc without one (an unlicensed game's) takes seconds to look through.</summary>
    public static string? ReadProductNumber(SigilGame game)
    {
        ArgumentNullException.ThrowIfNull(game);
        try
        {
            return game.Problem is null && Problem() is null ? FactsOf(game).Ids.Select(ProductNumber).FirstOrDefault(id => id is not null) : null;
        }
        catch (SaveFileException)
        {
            return null; // The file can't be read now.
        }
    }

    /// <summary><paramref name="id"/> when it's a disc's product number, or null.</summary>
    internal static string? ProductNumber(string? id) => id?.Trim() is { } trimmed && ProductNumberText().IsMatch(trimmed) ? trimmed : null;

    /// <summary>The first port's cards written in <paramref name="folder"/> since <paramref name="since"/>: a game's, by the name Flycast gave it.</summary>
    internal static List<string> VmusWritten(string folder, DateTimeOffset since) =>
        !Directory.Exists(folder) ? [] : [.. new DirectoryInfo(folder).EnumerateFiles("*.A1.bin").Where(f => f.LastWriteTimeUtc >= since.UtcDateTime).Select(f => f.Name)];

    /// <summary>The product number in the name of a first port's card, as Flycast wrote it there; null for another file.</summary>
    internal static string? ProductNumberOf(string file) => file.EndsWith(".A1.bin", StringComparison.Ordinal) ? ProductNumber(file[..^".A1.bin".Length]) : null;

    /// <summary>The game's cards, and those Flycast used to name after the game's file, which it still reads.</summary>
    private static IEnumerable<string> VmuFiles(SigilGame game) =>
        game.SaveId is not { } id ? [] : [.. VmuPorts.Select(p => VmuFile(id, p)), .. VmuPorts.Select(p => $"{Stem(game)}.{p}.bin")];

    /// <summary>Flycast's name for a port's card of a game (its libretro <c>oslib.cpp</c>, <c>getVmuPath</c>).</summary>
    private static string VmuFile(string id, string port) => string.Concat(id.Select(c => " /\\:*?|<>".Contains(c, StringComparison.Ordinal) ? '_' : c)) + $".{port}.bin";

    /// <summary>Whether a name is a port's memory card, sigil's or Flycast's.</summary>
    private static bool IsVmu(string name) => VmuName().IsMatch(name);

    [GeneratedRegex(@"^(vmu_|.*\.)[A-D][12]\.bin$", RegexOptions.CultureInvariant | RegexOptions.IgnoreCase)]
    private static partial Regex VmuName();

    /// <summary>The header has ten characters for it (<c>T-8111N</c>, <c>MK-51035</c>, <c>HDR-0038</c>).</summary>
    [GeneratedRegex(@"^[!-~](?:[ -~]{0,8}[!-~])?$", RegexOptions.CultureInvariant)]
    private static partial Regex ProductNumberText();
}
