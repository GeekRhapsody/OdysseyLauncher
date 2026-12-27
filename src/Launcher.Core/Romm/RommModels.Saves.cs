namespace Launcher.Core.Romm;

// RomM 5.5's save sync (R2; docs/romm-api.md, "Save sync"), as recorded from the owner's RomM 5.5.2: only the fields
// the launcher reads or sends.

/// <summary>The user a token belongs to (<c>GET /api/users/me</c>): never more than its id and name.</summary>
public sealed record RommUser
{
    public int Id { get; init; }

    public string Username { get; init; } = string.Empty;
}

/// <summary><c>POST /api/token</c>'s answer to a username and password: an access token, used once and never kept.</summary>
internal sealed record RommAccessToken
{
    public string? AccessToken { get; init; }

    public override string ToString() => "RommAccessToken (redacted)";
}

internal sealed record RommTokenRequest(string Name, IReadOnlyList<string> Scopes, string? ExpiresIn);

/// <summary><c>POST /api/devices</c>'s body. RomM finds an existing device by its hostname and platform (<c>allow_existing</c>).</summary>
public sealed record RommDeviceRequest(
    string Name, string Platform, string Client, string ClientVersion, string Hostname, string SyncMode = "api", bool AllowExisting = true);

/// <summary><c>POST /api/devices</c>'s answer: 201 for a new device, 200 for the one it already had.</summary>
public sealed record RommDevice
{
    public string DeviceId { get; init; } = string.Empty;

    public string? Name { get; init; }
}

/// <summary>One save as the device has it, for a negotiation.</summary>
public sealed record RommClientSave(
    int RomId, string FileName, string? Slot, string? Emulator, string? ContentHash, DateTimeOffset UpdatedAt, long FileSizeBytes);

/// <summary>
/// <c>POST /api/sync/negotiate</c>'s body. <see cref="RomIds"/> scopes it to these ROMs (never a deletion signal). Without
/// <see cref="RestoreUnlisted"/>, RomM leaves out a save this device held and doesn't list, taking it as deleted here.
/// </summary>
public sealed record RommNegotiateRequest(
    string DeviceId, IReadOnlyList<RommClientSave> Saves, IReadOnlyList<int>? RomIds, IReadOnlyList<string>? Emulators, bool RestoreUnlisted = false);

/// <summary>A negotiation: its session, and one operation for each save on either side.</summary>
public sealed record RommNegotiation
{
    public int SessionId { get; init; }

    public IReadOnlyList<RommSyncOperation> Operations { get; init; } = [];
}

/// <summary>
/// One save's operation. The launcher reads only the server's side of it (<see cref="SaveId"/>,
/// <see cref="ServerContentHash"/>, <see cref="FileName"/>, and <see cref="ServerUpdatedAt"/> to show a conflict):
/// RomM 5.5.2 decides <see cref="Action"/> by the times when the device has no record of the slot's current save,
/// which would replace another device's save (docs/romm-api.md, "Save sync"), so the launcher decides by its own MD5s.
/// </summary>
public sealed record RommSyncOperation
{
    public string Action { get; init; } = string.Empty;

    public int RomId { get; init; }

    public int? SaveId { get; init; }

    public string FileName { get; init; } = string.Empty;

    public string? Slot { get; init; }

    public string? Emulator { get; init; }

    public string? Reason { get; init; }

    public string? ServerContentHash { get; init; }

    /// <summary>When the server's save was stored: ISO 8601 with an offset (<c>2026-12-13T22:08:35+00:00</c>), read leniently.</summary>
    public string? ServerUpdatedAt { get; init; }
}

/// <summary>A save on the server (<c>POST /api/saves</c>'s answer, <c>GET /api/saves</c>'s items).</summary>
public sealed record RommSave
{
    public int Id { get; init; }

    public int RomId { get; init; }

    /// <summary>With RomM's time tag for a save in a slot: <c>Game [2026-12-13_22-08-14-872].srm</c>.</summary>
    public string FileName { get; init; } = string.Empty;

    public string? Slot { get; init; }

    public string? Emulator { get; init; }

    public string? ContentHash { get; init; }

    /// <summary>The channel its slot files it in, whose current it may not be (docs/romm-api.md, "Uploads RomM leaves out").</summary>
    public string? ChannelId { get; init; }

    public long FileSizeBytes { get; init; }

    /// <summary>The device that uploaded it; null when its client didn't say.</summary>
    public string? OriginDeviceId { get; init; }

    public string? UpdatedAt { get; init; }
}

internal sealed record RommCompleteRequest(int OperationsCompleted, int OperationsFailed, IReadOnlyList<RommPlaySession>? PlaySessions);

/// <summary>A play session sent to RomM (R2 phase 5), in UTC.</summary>
public sealed record RommPlaySession(int? RomId, string? SaveSlot, DateTimeOffset StartTime, DateTimeOffset EndTime, long DurationMs);

internal sealed record RommPlaySessionsRequest(string? DeviceId, IReadOnlyList<RommPlaySession> Sessions);

/// <summary>What RomM made of the play sessions sent: one result each, <c>created</c> or <c>duplicate</c> (sent before).</summary>
public sealed record RommPlaySessionIngest
{
    public int CreatedCount { get; init; }

    public int SkippedCount { get; init; }
}

internal sealed record RommCompleteReply
{
    public RommPlaySessionIngest? PlaySessionIngest { get; init; }
}

/// <summary>A play session on the server (<c>GET /api/play-sessions</c>); its times have no offset, and are UTC.</summary>
public sealed record RommPlayRecord
{
    public int Id { get; init; }

    public string? DeviceId { get; init; }

    public int? RomId { get; init; }

    public long DurationMs { get; init; }
}

internal sealed record RommDeleteSavesRequest(IReadOnlyList<int> Saves);
