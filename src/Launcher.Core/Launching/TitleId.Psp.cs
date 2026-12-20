using Launcher.Core.Launching.Discs;

namespace Launcher.Core.Launching;

// A PSP game's id (R2: the save folders PPSSPP names after it, SAVEDATA/<id>... in its PSP folder): its name's tag, else the
// DISC_ID of PSP_GAME/PARAM.SFO in a plain ISO 9660 image. A CSO or CHD isn't read: its saves are the folders the game
// writes in a session (Saves.SyncedSaves.Learn).
public static partial class TitleId
{
    /// <summary>The PSP game's id, from its file name's tag or its ISO's <c>PARAM.SFO</c>; null when neither has one. Does file I/O.</summary>
    public static string? ReadPsp(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        if (FromName(path) is { } named)
        {
            return named;
        }

        if (!path.EndsWith(".iso", StringComparison.OrdinalIgnoreCase) || !File.Exists(path))
        {
            return null;
        }

        try
        {
            using var iso = DiscImage.Open(path);
            return iso is not null && Iso9660.ReadFile(iso, "PSP_GAME/PARAM.SFO", MaxSfoSize) is { } sfo ? SfoValue(sfo, "DISC_ID\0"u8) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            return null;
        }
    }
}
