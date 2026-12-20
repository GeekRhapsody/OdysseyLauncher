using System.Globalization;
using Launcher.Core.Config;
using Launcher.Core.Files;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

/// <summary>
/// The catalogue's ROMs as the library's remote games (A5 RomM): each mapped platform's ROMs, at the path a scan of
/// the downloaded file would find, and only those a scan would show (the system's extensions and excludes, as
/// <see cref="RomScanner.GameFor"/> applies them), which leaves out what RomM takes for games but a scan wouldn't, such
/// as ES-DE's media folders, and its games with no file. Pure.
/// </summary>
public static class RommGames
{
    public static List<RemoteGame> From(RommSnapshot snapshot, RommPlatformMapping mapping)
    {
        ArgumentNullException.ThrowIfNull(snapshot);
        ArgumentNullException.ThrowIfNull(mapping);
        var platforms = snapshot.Platforms.ToDictionary(p => p.Id);
        var excludes = new Dictionary<string, GlobPattern[]>(StringComparer.Ordinal);
        var games = new List<RemoteGame>();
        var seen = new HashSet<(string, string)>();
        foreach (var rom in snapshot.Roms)
        {
            // A game with no file (RomM's physical games, which saving a game RomM didn't have makes) has nothing to download.
            if (rom.MissingFromFs
                || rom.IsPhysical
                || !mapping.Systems.TryGetValue(rom.PlatformId, out var system)
                || !platforms.TryGetValue(rom.PlatformId, out var platform))
            {
                continue;
            }

            if (!excludes.TryGetValue(system.Id, out var patterns))
            {
                patterns = [.. system.Exclude.Select(GlobPattern.Create)];
                excludes[system.Id] = patterns;
            }

            // Two ROMs at one path (a server with two of a platform's folders) are one game, as a scan keeps one.
            if (Predict(rom, platform, system, patterns) is { } game && seen.Add((game.SystemId, game.PathKey)))
            {
                games.Add(game);
            }
        }

        return games;
    }

    /// <summary>The game <paramref name="rom"/> would be in <paramref name="system"/>; null when a scan wouldn't show it.</summary>
    public static RemoteGame? Predict(RommRom rom, RommPlatform platform, SystemConfig system, GlobPattern[] excludes)
    {
        ArgumentNullException.ThrowIfNull(rom);
        ArgumentNullException.ThrowIfNull(platform);
        ArgumentNullException.ThrowIfNull(system);
        if (InPlatform(rom.FullPath, platform) is not { } root)
        {
            return null;
        }

        if (!rom.HasMultipleFiles && !rom.HasNestedSingleFile)
        {
            return RomScanner.GameFor(system, excludes, root) == root
                ? Make(rom, system, root, null, rom.CrcHash, rom.Md5Hash, rom.Sha1Hash)
                : null;
        }

        // A folder: a folder game as a whole (Game.ps3), else the file a scan would list, a playlist first.
        var folder = PathKeys.ToPathKey(root);
        if (RomScanner.GameFor(system, excludes, root) == root)
        {
            return Make(rom, system, root, folder, null, null, null);
        }

        var files = new List<(RommFile File, string Path)>();
        foreach (var file in rom.Files ?? [])
        {
            if (InPlatform(file.FullPath, platform) is { } path && RomScanner.GameFor(system, excludes, path) == path)
            {
                files.Add((file, path));
            }
        }

        if (files.Count == 0)
        {
            return null;
        }

        var (chosen, chosenPath) = files.OrderBy(f => Rank(f.Path)).ThenBy(f => f.Path, NaturalComparer.Instance).First();
        return Make(rom, system, chosenPath, folder, chosen.CrcHash, chosen.Md5Hash, chosen.Sha1Hash);
    }

    /// <summary>
    /// A path in RomM's library (<c>roms/&lt;platform folder&gt;/...</c>, or <c>&lt;platform folder&gt;/roms/...</c> in its
    /// other layout) relative to the platform's folder; null when it isn't in it.
    /// </summary>
    internal static string? InPlatform(string? fullPath, RommPlatform platform)
    {
        if (string.IsNullOrEmpty(fullPath) || string.IsNullOrEmpty(platform.FsSlug))
        {
            return null;
        }

        var segments = fullPath.Replace('\\', '/').Split('/', StringSplitOptions.RemoveEmptyEntries);
        var start = Array.IndexOf(segments, platform.FsSlug);
        if (start < 0)
        {
            return null;
        }

        start += start + 1 < segments.Length - 1 && segments[start + 1] == "roms" ? 2 : 1;
        return start < segments.Length ? PathKeys.ToRelPath(string.Join('/', segments, start, segments.Length - start)) : null;
    }

    private static RemoteGame Make(RommRom rom, SystemConfig system, string relPath, string? folder, string? crc, string? md5, string? sha1)
    {
        var metadatum = rom.Metadatum;
        var metadata = new RemoteMetadata(
            Blank(rom.Summary),
            metadatum?.FirstReleaseDate is { } ms ? DateTimeOffset.FromUnixTimeMilliseconds(ms).UtcDateTime.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) : null,
            Join(metadatum?.Developers),
            Join(metadatum?.Publishers),
            Join(metadatum?.Genres),
            Blank(metadatum?.PlayerCount),
            metadatum?.AverageRating is { } rating and >= 0 and <= 100 ? rating / 100 : null)
        {
            AgeRatings = RommScraper.AgeRatingsOf(rom) ?? [],
        };
        var updated = DateTimeOffset.TryParse(rom.UpdatedAt, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out var time)
            ? time.ToUnixTimeMilliseconds()
            : 0;
        // RomM's regions stand in when the file name has no region tag (A5 RomM): its themes' region_templates go by it.
        var region = TitleParser.Parse(LibraryStore.FileStemOf(relPath)).Region
            ?? Join(rom.Regions);
        return new RemoteGame(
            system.Id, relPath, PathKeys.ToPathKey(relPath), rom.Id, rom.FsSizeBytes, updated, folder, Blank(rom.Name),
            Blank(crc), Blank(md5), Blank(sha1), metadata, region);
    }

    /// <summary>An <c>.m3u</c> first (it lists the discs), then another playlist (a <c>.cue</c> or <c>.gdi</c>, which hides its tracks), then the rest.</summary>
    private static int Rank(string path)
    {
        var extension = System.IO.Path.GetExtension(path);
        return extension.Equals(".m3u", StringComparison.OrdinalIgnoreCase) ? 0 : PlaylistParser.IsPlaylist(extension) ? 1 : 2;
    }

    private static string? Join(IReadOnlyList<string>? values) =>
        values is { Count: > 0 } ? string.Join(", ", values.Where(v => !string.IsNullOrWhiteSpace(v))) is { Length: > 0 } joined ? joined : null : null;

    private static string? Blank(string? value) => string.IsNullOrWhiteSpace(value) ? null : value.Trim();
}
