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

    /// <summary>Its current came from RetroAchievements' hardcore mode: RomM leaves plain uploads and states out of it.</summary>
    public bool IsHardcore { get; init; }

    public int? CurrentSnapshotId { get; init; }

    public RommSnapshotInfo? Current { get; init; }

    /// <summary>Whether it's the user's channel a save's slot files into: <c>autosave</c>'s is <see cref="DefaultLabel"/>, another's its name.</summary>
    public bool IsOf(string slot) =>
        IsOwn && string.Equals(Label, slot == Launching.Saves.SyncedSaves.Autosave ? DefaultLabel : slot, StringComparison.OrdinalIgnoreCase);
}

/// <summary>A snapshot: its save, its bank of states, core → slot → state, and the device that sent it.</summary>
public sealed record RommSnapshotInfo
{
    public int Id { get; init; }

    public string? CreatedAt { get; init; }

    public RommSnapshotSave? Save { get; init; }

    public RommSnapshotDevice? Device { get; init; }

    public IReadOnlyDictionary<string, IReadOnlyDictionary<string, RommSnapshotState>>? States { get; init; }
}

/// <summary>The save in a snapshot: its hash, as RomM's saves give it, and the libretro core that wrote it when the client said.</summary>
public sealed record RommSnapshotSave
{
    public int Id { get; init; }

    public string FileName { get; init; } = string.Empty;

    public string? ContentHash { get; init; }

    public string? Core { get; init; }
}

/// <summary>The device a snapshot came from, by the name it registered with.</summary>
public sealed record RommSnapshotDevice
{
    public string? Id { get; init; }

    public string? Name { get; init; }
}

/// <summary>One state in a snapshot's bank.</summary>
public sealed record RommSnapshotState
{
    public int Id { get; init; }

    public string FileName { get; init; } = string.Empty;

    public long FileSizeBytes { get; init; }

    /// <summary>The state's MD5.</summary>
    public string? ContentHash { get; init; }

    /// <summary>The picture sent with the state; null when it had none.</summary>
    public RommStateScreenshot? Screenshot { get; init; }
}

/// <summary>A state's screenshot on the server.</summary>
public sealed record RommStateScreenshot
{
    public int Id { get; init; }
}

/// <summary>
/// A 409's body: the push was stale, and this is the channel's current (the push is kept as a branch); or it would have
/// replaced a hardcore save (<see cref="HardcoreDowngrade"/>, with nothing else in it).
/// </summary>
public sealed record RommSnapshotConflict
{
    public bool HardcoreDowngrade { get; init; }

    public RommSnapshotInfo? Current { get; init; }
}

/// <summary>
/// One push of a game's states into its channel (<c>POST /api/snapshots</c>): its core's whole bank (a slot left out
/// would be deleted), the save left out so the channel's is carried, and the files RomM lacks.
/// </summary>
/// <param name="ChannelId">The channel, or null to make the <see cref="RommChannel.DefaultLabel"/> one.</param>
/// <param name="ExpectedCurrentId">The snapshot the push expects to be the current; null for an empty channel.</param>
/// <param name="Core">The core whose bank it is; null for a save's copy of an emulator with no core.</param>
/// <param name="Bank">Every slot of <paramref name="Core"/>, with its state's MD5: none deletes them all, but in a save's copy, which carries the channel's.</param>
/// <param name="Files">The states RomM lacks: slot, file name, bytes, and RetroArch's thumbnail when there is one.</param>
public sealed record RommSnapshotPush(
    int RomFileId, string? ChannelId, int? ExpectedCurrentId, string Emulator, string? Core, IReadOnlyDictionary<string, string> Bank,
    IReadOnlyList<RommStateFile> Files, string DeviceId)
{
    /// <summary>One of the user's own saves, by id, for the snapshot to hold a copy of (<c>copy_of</c>) instead of the channel's.</summary>
    public int? CopyOfSave { get; init; }

    /// <summary>The other names the bank goes under: the same states, whose bytes RomM takes once.</summary>
    public IReadOnlyList<string> AlsoBanks { get; init; } = [];
}

/// <summary>
/// A state going up in a push: its slot, its name and bytes, and its thumbnail's bytes or null, sent under its own name
/// (RetroArch's <c>.png</c>, PPSSPP's <c>.jpg</c>: RomM keeps the extension it's given).
/// </summary>
public sealed record RommStateFile(string Slot, string FileName, byte[] Bytes, byte[]? Thumbnail, string ThumbnailName);

/// <summary>A push's outcome: the snapshot it made, or, when it was stale (409), the channel's current.</summary>
public sealed record RommPushResult(RommSnapshotInfo? Snapshot, RommSnapshotInfo? Current)
{
    /// <summary>The push would have replaced a hardcore save, so RomM didn't take it (409).</summary>
    public bool HardcoreDowngrade { get; init; }
}
