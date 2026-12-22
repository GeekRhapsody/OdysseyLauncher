namespace Launcher.Core.Launching;

// A Vita game's save folder's name (R11; A5 RomM, "Save sync", vita3k): its title id, unless its param.sfo names another
// title's (INSTALL_DIR_SAVEDATA: another region's edition, or an earlier game), as the console and Vita3K read it.
public static partial class TitleId
{
    /// <summary>
    /// The save folder's name of the Vita game at <paramref name="path"/>: from the <c>param.sfo</c> of the game as
    /// installed in <paramref name="storage"/> (Vita3K's, which holds <c>ux0</c>), else its package's or folder's; null
    /// when neither can be read, as the title id alone would name the wrong folder for some games. Does file I/O.
    /// </summary>
    public static string? ReadVitaSave(string path, string storage)
    {
        ArgumentNullException.ThrowIfNull(path);
        ArgumentNullException.ThrowIfNull(storage);
        try
        {
            var sfo = (Read(path) is { } title ? SfoIn(Path.Combine(storage, "ux0", "app", title)) : null)
                ?? (Directory.Exists(path) ? SfoIn(path) : new FileInfo(path) is { Exists: true, Length: > MaxTextFileSize } ? SfoFromArchive(path) : null);
            return sfo is null ? null : SfoValue(sfo, "INSTALL_DIR_SAVEDATA\0"u8) ?? FromParamSfo(sfo);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            return null;
        }
    }

    /// <summary>Whether <paramref name="value"/> can be a Vita game's save folder's name: a title id's shape, as Sony's are.</summary>
    public static bool IsVitaSaveId(string value)
    {
        ArgumentNullException.ThrowIfNull(value);
        return IsTitleId(value);
    }

    private static byte[]? SfoIn(string folder) =>
        new FileInfo(Path.Combine(folder, "sce_sys", "param.sfo")) is { Exists: true, Length: <= MaxSfoSize } sfo ? File.ReadAllBytes(sfo.FullName) : null;
}
