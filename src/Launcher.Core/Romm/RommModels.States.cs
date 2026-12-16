namespace Launcher.Core.Romm;

// RomM 5.5's savestates (R4; docs/romm-api.md, "Savestates"), as recorded from the owner's RomM 5.5.2: a game's sync
// channel, its current snapshot's bank of states (core, then slot), and a push. Only the fields the launcher reads or
// sends.

/// <summary>A sync channel on a ROM file (<c>GET /api/channels</c>): R2's <c>autosave</c> saves file into <c>default</c>.</summary>
public sealed record RommChannel
{
    /// <summary>The label of the channel a game's own saves and states go in.</summary>
    public const string DefaultLabel = "default";

    public string Id { get; init; } = string.Empty;

    public string? Label { get; init; }

    public bool IsOwn { get; init; }

    public int? CurrentSnapshotId { get; init; }

    public RommSnapshotInfo? Current { get; init; }
}

/// <summary>A snapshot: its id and its bank of states, core → slot → state (its save isn't read here).</summary>
public sealed record RommSnapshotInfo
{
    public int Id { get; init; }

    public IReadOnlyDictionary<string, IReadOnlyDictionary<string, RommSnapshotState>>? States { get; init; }
}

/// <summary>One state in a snapshot's bank.</summary>
public sealed record RommSnapshotState
{
    public int Id { get; init; }

    public string FileName { get; init; } = string.Empty;

    public long FileSizeBytes { get; init; }

    /// <summary>The state's MD5.</summary>
    public string? ContentHash { get; init; }
}

/// <summary>A 409's body: the push was stale, and this is the channel's current (the push is kept as a branch).</summary>
public sealed record RommSnapshotConflict
{
    public RommSnapshotInfo? Current { get; init; }
}

/// <summary>
/// One push of a game's states into its channel (<c>POST /api/snapshots</c>): its core's whole bank (a slot left out
/// would be deleted), the save left out so the channel's is carried, and the files RomM lacks.
/// </summary>
/// <param name="ChannelId">The channel, or null to make the <see cref="RommChannel.DefaultLabel"/> one.</param>
/// <param name="ExpectedCurrentId">The snapshot the push expects to be the current; null for an empty channel.</param>
/// <param name="Bank">Every slot of <paramref name="Core"/>, with its state's MD5.</param>
/// <param name="Files">The states RomM lacks: slot, file name, bytes, and RetroArch's thumbnail when there is one.</param>
public sealed record RommSnapshotPush(
    int RomFileId, string? ChannelId, int? ExpectedCurrentId, string Emulator, string Core, IReadOnlyDictionary<string, string> Bank,
    IReadOnlyList<RommStateFile> Files, string DeviceId);

/// <summary>
/// A state going up in a push: its slot, its name and bytes, and its thumbnail's bytes or null, sent under its own name
/// (RetroArch's <c>.png</c>, PPSSPP's <c>.jpg</c>: RomM keeps the extension it's given).
/// </summary>
public sealed record RommStateFile(string Slot, string FileName, byte[] Bytes, byte[]? Thumbnail, string ThumbnailName);

/// <summary>A push's outcome: the snapshot it made, or, when it was stale (409), the channel's current.</summary>
public sealed record RommPushResult(RommSnapshotInfo? Snapshot, RommSnapshotInfo? Current);
