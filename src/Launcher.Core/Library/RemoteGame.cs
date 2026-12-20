namespace Launcher.Core.Library;

/// <summary>
/// A game on the RomM server (A5 RomM), as it would be in the library once downloaded: its system, and the
/// <c>rel_path</c> a scan would find it at, so its identity doesn't change when it's downloaded.
/// </summary>
/// <param name="Folder">
/// For a ROM that is a folder of files, that folder's <c>path_key</c>: any local game inside it is this ROM; null for a
/// single file.
/// </param>
/// <param name="UpdatedMs">When RomM last changed it (unix ms), as its row's <c>mtime_ms</c>.</param>
/// <param name="Title">RomM's name for it; null when it has none (the file name's title is used).</param>
/// <param name="Region">
/// Its row's <c>region</c>: its file name's region tag as written, else RomM's <c>regions</c> joined (<c>jp</c>,
/// <c>Japan</c>); null for neither.
/// </param>
public sealed record RemoteGame(
    string SystemId,
    string RelPath,
    string PathKey,
    int RommId,
    long SizeBytes,
    long UpdatedMs,
    string? Folder,
    string? Title,
    string? Crc32,
    string? Md5,
    string? Sha1,
    RemoteMetadata Metadata,
    string? Region = null);

/// <summary>A remote game's metadata, as the library stores a scrape's (release date ISO 8601, rating 0 to 1).</summary>
public sealed record RemoteMetadata(
    string? Description, string? ReleaseDate, string? Developer, string? Publisher, string? Genre, string? Players, double? Rating)
{
    public IReadOnlyList<AgeRating> AgeRatings { get; init; } = [];
}

/// <summary>What applying the RomM catalogue to the library did.</summary>
/// <param name="Linked">Local games found to be a server's ROM.</param>
/// <param name="Changed">The games whose rows were added or changed, for the grids to read again.</param>
/// <param name="Written">
/// The remote games added or changed, whose media is indexed again: only they can match other files now. A link doesn't
/// change which files match, and a removed game's media rows go with it.
/// </param>
public sealed record RemoteApplyResult(int Added, int Updated, int Removed, int Linked, IReadOnlyList<GameKey> Changed, IReadOnlyList<GameKey> Written);
