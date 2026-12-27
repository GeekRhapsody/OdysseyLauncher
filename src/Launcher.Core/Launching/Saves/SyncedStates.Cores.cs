using System.IO.Compression;

namespace Launcher.Core.Launching.Saves;

// Which core wrote a RetroArch state, by its bytes (docs/ARCHITECTURE.md A5 RomM, "A state's core"): every core of a
// system shares a game's state files, so one left by the core the game ran before isn't its core's now.
public static partial class SyncedStates
{
    /// <summary>
    /// How the cores that sign their states start them, each checked in the core's source (2026-12-27), with every core
    /// that writes the same. A core that isn't here signs nothing we know, so its states are never told apart.
    /// </summary>
    private static readonly (byte[] Mark, string[] Cores)[] CoreMarks =
    [
        ([.. "MST"u8], ["mesen"]),
        ([.. "FCS"u8], ["fceumm"]),
        ([.. "NST\u001a"u8], ["nestopia"]),
        ([.. "#!s9xsnp"u8], ["snes9x", "snes9x2010", "snes9x2005", "snes9x2005_plus"]),
        ([.. "GENPLUS-GX"u8], ["genesis_plus_gx", "genesis_plus_gx_wide"]),
        ([.. "PicoSEXT"u8], ["picodrive"]),
    ];

    /// <summary>RetroArch's compressed file (<c>#RZIP</c>): its header and the first chunk's size, then that chunk, zlib's.</summary>
    private const int RzipChunkAt = 24;

    /// <summary>RetroArch's state container: <c>RASTATE</c> and a version, then the <c>MEM </c> block's name and size, then the core's own bytes.</summary>
    private const int CoreBytesAt = 16;

    /// <summary>
    /// Whether the state's bytes say a core other than <paramref name="core"/> wrote it; false when they don't say.
    /// Reads its start only.
    /// </summary>
    /// <exception cref="InvalidDataException">A compressed state is corrupt.</exception>
    public static bool IsFromAnotherCore(Stream state, string core)
    {
        ArgumentNullException.ThrowIfNull(state);
        var head = new byte[64];
        state.ReadAtLeast(head, head.Length, throwOnEndOfStream: false);
        if (head.AsSpan().StartsWith("#RZIP"u8))
        {
            state.Position = RzipChunkAt;
            using var chunk = new ZLibStream(state, CompressionMode.Decompress, leaveOpen: true);
            Array.Clear(head);
            chunk.ReadAtLeast(head, head.Length, throwOnEndOfStream: false);
        }

        var inContainer = head.AsSpan().StartsWith("RASTATE"u8) && head.AsSpan(8).StartsWith("MEM "u8);
        var own = head[(inContainer ? CoreBytesAt : 0)..];
        return Array.Find(CoreMarks, m => own.AsSpan().StartsWith(m.Mark)).Cores is { } cores && !cores.Contains(core, StringComparer.OrdinalIgnoreCase);
    }
}
