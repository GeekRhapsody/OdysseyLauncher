using System.Collections.Concurrent;
using Launcher.Core.Platform;

namespace Launcher.Core.Launching.Saves;

// A PS2 game's own memory card (A5 Profiles, "PS2 memory cards") goes to RomM as it is, which Batocera's sigil takes the
// game's saves from (R12, 2026-12-27). PCSX2 makes the card as the game starts, so one with no save on it isn't a save:
// sent, it would replace the good one on RomM, and Batocera refuses it.
public static unsafe partial class SigilSaves
{
    /// <summary>The cards looked at in this run, by path, size and time.</summary>
    private static readonly ConcurrentDictionary<(string Path, long Size, DateTime Written), bool> BlankCards = new();

    /// <summary>
    /// Whether a PCSX2 file card has no game's save: never formatted, or with nothing but the console's own folders. One
    /// that can't be read as a card, or without the library, is taken to have one. File I/O.
    /// </summary>
    public static bool IsBlankPs2Card(string path)
    {
        var file = new FileInfo(path);
        return BlankCards.GetOrAdd((path, file.Length, file.LastWriteTimeUtc), static key => IsErased(key.Path) || (Problem() is null && HoldsNoSave(key.Path)));
    }

    /// <summary>Every byte 0xFF, as PCSX2 makes a new card.</summary>
    private static bool IsErased(string path)
    {
        using var file = File.OpenRead(path);
        var buffer = new byte[64 * 1024];
        while (file.Read(buffer) is > 0 and var read)
        {
            if (buffer.AsSpan(0, read).ContainsAnyExcept((byte)0xFF))
            {
                return false;
            }
        }

        return true;
    }

    private static bool HoldsNoSave(string path)
    {
        var file = SigilNativeMethods.OpenFile(path);
        if (file is null)
        {
            return false;
        }

        SigilNativeMethods.CardListing* listing = null;
        try
        {
            // A damaged save is one all the same.
            if (SigilNativeMethods.ListCard(file, &listing) != SigilNativeMethods.Ok || listing->CorruptCount > 0)
            {
                return false;
            }

            for (nuint i = 0; i < listing->EntryCount; i++)
            {
                var name = Text(listing->Entries[i].Name, SigilNativeMethods.CardNameLength);
                if (!name.Contains("DATA-SYSTEM", StringComparison.Ordinal) && !name.Contains("BWNETCNF", StringComparison.Ordinal))
                {
                    return false;
                }
            }

            return true;
        }
        finally
        {
            SigilNativeMethods.FreeListing(listing);
            SigilNativeMethods.CloseFile(file);
        }
    }
}
