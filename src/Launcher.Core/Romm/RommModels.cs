using System.Text.Json.Nodes;
using System.Text.Json.Serialization;

namespace Launcher.Core.Romm;

// RomM's answers (docs/romm-api.md), with only the fields the launcher reads. RomM's url_* fields are deliberately
// absent: url_cover, url_manual and the provider blobs' *_url carry the ScreenScraper credentials RomM used, so they
// must never be kept, logged or saved, and a type without them can't.

/// <summary><c>GET /api/heartbeat</c>: only its version.</summary>
public sealed record RommHeartbeat
{
    [JsonPropertyName("SYSTEM")]
    public RommSystemInfo? System { get; init; }
}

public sealed record RommSystemInfo
{
    [JsonPropertyName("VERSION")]
    public string? Version { get; init; }
}

/// <summary>A platform (<c>GET /api/platforms</c>). <see cref="FsSlug"/> is its folder's name on disk; <see cref="Slug"/> is RomM's id for it.</summary>
public sealed record RommPlatform
{
    public int Id { get; init; }

    public string? Slug { get; init; }

    public string? FsSlug { get; init; }

    public string? Name { get; init; }

    public int RomCount { get; init; }

    public int? IgdbId { get; init; }

    public int? SsId { get; init; }

    public int? LaunchboxId { get; init; }

    public string? UpdatedAt { get; init; }
}

/// <summary>A page of <c>GET /api/roms</c>.</summary>
public sealed record RommRomPage
{
    public IReadOnlyList<RommRom> Items { get; init; } = [];

    public int? Total { get; init; }

    /// <summary>Every ROM id the query matches, not only this page's: what a sync compares to find the ones deleted.</summary>
    public IReadOnlyList<int>? RomIdIndex { get; init; }
}

/// <summary>A ROM: one game on the server, a single file or a folder of them.</summary>
public sealed record RommRom
{
    public int Id { get; init; }

    public int PlatformId { get; init; }

    public string? FsName { get; init; }

    public long FsSizeBytes { get; init; }

    /// <summary>Its path in RomM's library: <c>roms/&lt;platform folder&gt;/&lt;path&gt;</c>.</summary>
    public string? FullPath { get; init; }

    public bool HasSimpleSingleFile { get; init; }

    public bool HasNestedSingleFile { get; init; }

    public bool HasMultipleFiles { get; init; }

    public bool MissingFromFs { get; init; }

    /// <summary>A game with no file (RomM's "physical" games, <c>POST /api/roms/physical</c>): what saving a game RomM doesn't have makes.</summary>
    public bool IsPhysical { get; init; }

    public string? Name { get; init; }

    public string? Summary { get; init; }

    public string? CrcHash { get; init; }

    [JsonPropertyName("md5_hash")]
    public string? Md5Hash { get; init; }

    [JsonPropertyName("sha1_hash")]
    public string? Sha1Hash { get; init; }

    public string? UpdatedAt { get; init; }

    /// <summary>Its regions, as RomM has them: ScreenScraper's codes (<c>jp</c>) or names (<c>Japan</c>), and tags such as <c>Unlicensed</c>.</summary>
    public IReadOnlyList<string>? Regions { get; init; }

    public int? IgdbId { get; init; }

    public int? SsId { get; init; }

    public int? LaunchboxId { get; init; }

    public int? SgdbId { get; init; }

    /// <summary>The RetroAchievements game RomM matched the ROM to (A5 "RetroAchievements").</summary>
    public int? RaId { get; init; }

    /// <summary>
    /// The game's id on its own platform (a Switch game's <c>0100ABCD12340000</c>), which RomM reads from a file it can
    /// read (never an encrypted Switch dump) or a client tells it (<see cref="RommClient.SetTitleIdAsync"/>); null when
    /// it has none (A5 RomM, "Title ids").
    /// </summary>
    public string? TitleId { get; init; }

    /// <summary>
    /// Where the game's saves are, as RomM's sigil names them (a GameCube game's code, a Wii game's
    /// <c>&lt;category&gt;/&lt;code in hex&gt;</c>: docs/romm-api.md, "GameCube and Wii"); null or empty when it has none.
    /// </summary>
    public string? SaveTarget { get; init; }

    public RommMetadatum? Metadatum { get; init; }

    /// <summary>Starts with <c>/assets/romm/resources/</c> and ends in a <c>?ts=</c> cache-buster.</summary>
    public string? PathCoverLarge { get; init; }

    /// <summary>Each starts with <c>/assets/romm/resources/</c>.</summary>
    public IReadOnlyList<string>? MergedScreenshots { get; init; }

    /// <summary>Relative to <c>/assets/romm/resources/</c>.</summary>
    public string? PathManual { get; init; }

    /// <inheritdoc cref="PathManual"/>
    public string? PathVideo { get; init; }

    public RommMediaPaths? SsMetadata { get; init; }

    public RommMediaPaths? LaunchboxMetadata { get; init; }

    /// <summary>Only its age ratings are read: its art is in <see cref="PathCoverLarge"/> and <see cref="MergedScreenshots"/>.</summary>
    public RommMediaPaths? IgdbMetadata { get; init; }

    /// <summary>Only with <c>with_files=true</c>.</summary>
    public IReadOnlyList<RommFile>? Files { get; init; }
}

/// <summary>A ROM's metadata. <see cref="Companies"/> holds developers and publishers together (RomM's own lists were empty on 5.5.2).</summary>
public sealed record RommMetadatum
{
    public IReadOnlyList<string>? Genres { get; init; }

    public IReadOnlyList<string>? Companies { get; init; }

    public IReadOnlyList<string>? Developers { get; init; }

    public IReadOnlyList<string>? Publishers { get; init; }

    /// <summary>"1", "1-2", "4+".</summary>
    public string? PlayerCount { get; init; }

    /// <summary>Unix milliseconds.</summary>
    public long? FirstReleaseDate { get; init; }

    /// <summary>Out of 100.</summary>
    public double? AverageRating { get; init; }
}

/// <summary>
/// A provider's blob (<c>ss_metadata</c>, <c>launchbox_metadata</c>, <c>igdb_metadata</c>): the art it has on the
/// server, relative to <c>/assets/romm/resources/</c>, and its age ratings.
/// </summary>
public sealed record RommMediaPaths
{
    /// <summary>ScreenScraper's and IGDB's, with their boards (<c>metadatum</c>'s are the ratings alone, so not read).</summary>
    public IReadOnlyList<RommAgeRating>? AgeRatings { get; init; }

    /// <summary>LaunchBox's, as it writes it (<c>M - Mature</c>, <c>Not Rated</c>).</summary>
    public string? Esrb { get; init; }

    /// <summary>The box's front, whatever RomM's cover art is (its <c>cover_priority</c> may make that a 3D box or a mix image).</summary>
    [JsonPropertyName("box2d_path")]
    public string? Box2dPath { get; init; }

    [JsonPropertyName("box2d_back_path")]
    public string? Box2dBackPath { get; init; }

    [JsonPropertyName("box2d_side_path")]
    public string? Box2dSidePath { get; init; }

    public string? PhysicalPath { get; init; }

    public string? LogoPath { get; init; }

    public string? FanartPath { get; init; }
}

/// <summary>An age rating in a provider's blob: <c>{"rating": "12", "category": "PEGI"}</c>.</summary>
public sealed record RommAgeRating
{
    public string? Rating { get; init; }

    public string? Category { get; init; }
}

/// <summary>One file of a ROM.</summary>
public sealed record RommFile
{
    public int Id { get; init; }

    public string? FileName { get; init; }

    public long FileSizeBytes { get; init; }

    public string? FullPath { get; init; }

    public bool IsTopLevel { get; init; }

    /// <summary>RomM's kind of file (<c>game</c>, or a DLC, an update, a manual…); null in a catalogue written before R4.</summary>
    public string? Category { get; init; }

    public bool MissingFromFs { get; init; }

    public string? CrcHash { get; init; }

    [JsonPropertyName("md5_hash")]
    public string? Md5Hash { get; init; }

    [JsonPropertyName("sha1_hash")]
    public string? Sha1Hash { get; init; }
}

/// <summary>
/// What pairing gave: a client API token (<c>POST /api/client-tokens/exchange</c>). <see cref="ToString"/> never shows
/// the token; <see cref="Id"/> is what revoking it takes.
/// </summary>
public sealed class RommPairing
{
    public int Id { get; init; }

    public string? Name { get; init; }

    public string? RawToken { get; init; }

    public IReadOnlyList<string>? Scopes { get; init; }

    public override string ToString() => $"RommPairing (token {Id}, '{Name}', redacted)";
}

internal sealed record RommExchangeRequest(string Code);

/// <summary>
/// The parts of one ROM (<c>GET /api/roms/{id}</c>, and what <c>POST /api/roms/physical</c> made) a save needs: its id,
/// and its manual metadata, which a save's own fields are merged into so the rest of it stays.
/// </summary>
public sealed record RommRomEdit
{
    public int Id { get; init; }

    public JsonObject? ManualMetadata { get; init; }
}

internal sealed record RommPhysicalRequest(int PlatformId, string Name);

/// <summary><c>PUT /api/roms/{id}/identity</c>'s body: the title id alone, from which RomM works out a Switch game's save target.</summary>
internal sealed record RommIdentityRequest(string TitleId);

/// <summary><c>PUT /api/roms/{id}/identity</c>'s body with a save target and its layout (a GameCube or Wii game's, R7).</summary>
internal sealed record RommTargetIdentityRequest(string TitleId, string SaveTarget, string SaveTargetLayout);

/// <summary>
/// What a client tells RomM of a ROM's identity (A5 RomM, "Title ids"): its title id, and for a GameCube or Wii game its
/// save target and layout (<c>file-prefix</c>, <c>folder-split</c>), which RomM's save conversion needs (R7).
/// </summary>
public sealed record RommIdentity(string TitleId, string? SaveTarget = null, string? Layout = null);

/// <summary>
/// A firmware file on the server (<c>GET /api/firmware</c>, F1; docs/romm-api.md, "Firmware"): RomM's hashes are of the
/// file as stored, a zip's of the zip. <see cref="IsVerified"/> is RomM's own check, against its own list.
/// </summary>
public sealed record RommFirmware
{
    public int Id { get; init; }

    public int PlatformId { get; init; }

    public string FileName { get; init; } = string.Empty;

    public long FileSizeBytes { get; init; }

    public string? Md5Hash { get; init; }

    public string? Sha1Hash { get; init; }

    public string? CrcHash { get; init; }

    public bool IsVerified { get; init; }

    public bool MissingFromFs { get; init; }
}

[JsonSourceGenerationOptions(PropertyNamingPolicy = JsonKnownNamingPolicy.SnakeCaseLower)]
[JsonSerializable(typeof(RommHeartbeat))]
[JsonSerializable(typeof(RommPlatform))]
[JsonSerializable(typeof(RommRom))]
[JsonSerializable(typeof(RommTargetIdentityRequest))]
[JsonSerializable(typeof(List<RommPlatform>))]
[JsonSerializable(typeof(RommRomPage))]
[JsonSerializable(typeof(RommPairing))]
[JsonSerializable(typeof(RommExchangeRequest))]
[JsonSerializable(typeof(RommRomEdit))]
[JsonSerializable(typeof(RommPhysicalRequest))]
[JsonSerializable(typeof(RommIdentityRequest))]
[JsonSerializable(typeof(JsonObject))]
[JsonSerializable(typeof(List<RommFirmware>))]
[JsonSerializable(typeof(RommUser))]
[JsonSerializable(typeof(RommAccessToken))]
[JsonSerializable(typeof(RommTokenRequest))]
[JsonSerializable(typeof(RommDeviceRequest))]
[JsonSerializable(typeof(RommDevice))]
[JsonSerializable(typeof(RommNegotiateRequest))]
[JsonSerializable(typeof(RommNegotiation))]
[JsonSerializable(typeof(RommSave))]
[JsonSerializable(typeof(List<RommSave>))]
[JsonSerializable(typeof(RommCompleteRequest))]
[JsonSerializable(typeof(RommCompleteReply))]
[JsonSerializable(typeof(RommPlaySessionsRequest))]
[JsonSerializable(typeof(RommPlaySessionIngest))]
[JsonSerializable(typeof(List<RommPlayRecord>))]
[JsonSerializable(typeof(RommDeleteSavesRequest))]
[JsonSerializable(typeof(List<RommChannel>))]
[JsonSerializable(typeof(List<RommSave>))]
[JsonSerializable(typeof(RommSnapshotInfo))]
[JsonSerializable(typeof(RommSnapshotConflict))]
internal sealed partial class RommJsonContext : JsonSerializerContext;
