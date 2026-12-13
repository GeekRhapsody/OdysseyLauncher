using System.Globalization;
using System.Security.Cryptography;
using Launcher.Core.Diagnostics;
using Launcher.Core.Firmware;

namespace Launcher.Core.Romm;

/// <summary>How a file on the RomM server answers a missing one of the list's (F1).</summary>
public enum RommFirmwareMatchKind
{
    /// <summary>One of the dumps the list knows, by its MD5 (whatever RomM calls it): saved under the list's name.</summary>
    SameDump,

    /// <summary>The list's name, and the list knows no MD5 for it, so any file of that name counts.</summary>
    SameName,

    /// <summary>The list's name, but not a dump it knows: offered as another version, after any of the above.</summary>
    AnotherVersion,

    /// <summary>A dump's size, for a folder the emulator searches whatever the names: saved under RomM's name.</summary>
    AnyDump,
}

/// <summary>A file on the server that can be downloaded for a missing one, and where it would go.</summary>
public sealed record RommFirmwareMatch(RommFirmware File, RommFirmwareMatchKind Kind, string Target);

/// <summary>Pairs the server's firmware with a missing file of the list's (F1; ARCHITECTURE.md A5, "Firmware"). Pure.</summary>
public static class RommFirmwareMatcher
{
    /// <summary>
    /// The server's files that answer <paramref name="status"/>, best first: by MD5, then by name (another version
    /// last), or for a folder by size, RomM's verified ones first. A file missing from the server's disk, or whose
    /// name isn't a plain file name, is never offered.
    /// </summary>
    public static IReadOnlyList<RommFirmwareMatch> Match(FirmwareStatus status, IEnumerable<RommFirmware> files)
    {
        ArgumentNullException.ThrowIfNull(status);
        ArgumentNullException.ThrowIfNull(files);
        var usable = files.Where(f => !f.MissingFromFs && IsPlainName(f.FileName)).ToList();
        var file = status.File;
        if (file.Folder)
        {
            return [.. usable.Where(f => file.Fits(f.FileSizeBytes))
                .OrderByDescending(f => f.IsVerified).ThenBy(f => f.FileName, StringComparer.OrdinalIgnoreCase)
                .Select(f => new RommFirmwareMatch(f, RommFirmwareMatchKind.AnyDump, Path.Combine(status.Target, f.FileName)))];
        }

        var matches = new List<RommFirmwareMatch>();
        foreach (var candidate in usable)
        {
            var md5 = candidate.Md5Hash?.ToLowerInvariant();
            var named = string.Equals(candidate.FileName, file.FileName, StringComparison.OrdinalIgnoreCase);
            RommFirmwareMatchKind? kind = md5 is not null && file.Md5.Contains(md5) ? RommFirmwareMatchKind.SameDump
                : !named ? null
                : file.Md5.Count == 0 ? RommFirmwareMatchKind.SameName
                : RommFirmwareMatchKind.AnotherVersion;
            if (kind is { } found)
            {
                matches.Add(new RommFirmwareMatch(candidate, found, status.Target));
            }
        }

        return [.. matches.OrderBy(m => m.Kind).ThenByDescending(m => m.File.IsVerified).ThenBy(m => m.File.Id)];
    }

    private static bool IsPlainName(string name) =>
        name.Length > 0 && name is not ("." or "..") && name.IndexOfAny(['/', '\\', ':']) < 0 && name.IndexOfAny(Path.GetInvalidFileNameChars()) < 0;
}

// Firmware from the server (F1; ARCHITECTURE.md A5, "Firmware"; docs/romm-api.md, "Firmware").
public sealed partial class RommService
{
    /// <summary>The suffix of a firmware file an Admin replaced, kept beside it.</summary>
    public const string BackupSuffix = ".odyssey-backup";

    /// <summary>
    /// The server's firmware for <paramref name="systemId"/>: the files of the platforms it maps to
    /// (<see cref="RommPlatformMap"/>), none missing from the server's disk. Asks the server (platforms, then firmware).
    /// </summary>
    public async Task<IReadOnlyList<RommFirmware>> GetFirmwareAsync(string systemId, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(systemId);
        var (server, token, certificate) = Connected();
        using var http = _clients(certificate, static _ => { });
        var client = Client(server, token, http);
        var platforms = await client.GetPlatformsAsync(cancellationToken).ConfigureAwait(false);
        var mapping = RommPlatformMap.Map(platforms, _library.Config);
        var ids = mapping.Systems.Where(p => p.Value.Id == systemId).Select(p => p.Key).ToHashSet();
        if (ids.Count == 0)
        {
            return [];
        }

        var firmware = await client.GetFirmwareAsync(null, cancellationToken).ConfigureAwait(false);
        return [.. firmware.Where(f => ids.Contains(f.PlatformId) && !f.MissingFromFs)];
    }

    /// <summary>
    /// Downloads <paramref name="match"/> to its target, checked against RomM's hash of it; a file already there is
    /// never replaced (<see cref="RommDownloadException"/> says so). Throws <see cref="RommDownloadException"/> when
    /// the server, the network or the disk fails.
    /// </summary>
    public async Task DownloadFirmwareAsync(RommFirmwareMatch match, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(match);
        if (File.Exists(match.Target))
        {
            throw new RommDownloadException($"{match.Target} is there already, and a firmware file is never replaced unasked.");
        }

        var (server, token, certificate) = Connected();
        var url = string.Create(CultureInfo.InvariantCulture, $"api/firmware/{match.File.Id}/content/{Uri.EscapeDataString(match.File.FileName)}");
        var hash = !string.IsNullOrWhiteSpace(match.File.Md5Hash) ? new RommHash(HashAlgorithmName.MD5, match.File.Md5Hash.Trim())
            : !string.IsNullOrWhiteSpace(match.File.Sha1Hash) ? new RommHash(HashAlgorithmName.SHA1, match.File.Sha1Hash.Trim())
            : null;
        using (var http = _clients(certificate, static _ => { }))
        {
            await Task.Run(() => RommDownloader.DownloadFilesAsync(
                [new RommDownloadFile(url, match.Target, match.File.FileSizeBytes, hash)], http, server, token, _clock, null, cancellationToken), cancellationToken)
                .ConfigureAwait(false);
        }

        _log.Write(LogLevel.Info, $"RomM: downloaded the firmware {match.File.FileName} into {match.Target}.");
    }

    /// <summary>
    /// An Admin's replacing of another version (F1): the file there is moved aside to <see cref="BackupSuffix"/> (a
    /// number added if a backup is there already), then <paramref name="match"/> is downloaded; if that fails, the file
    /// is put back. Returns the backup's path.
    /// </summary>
    public async Task<string> ReplaceFirmwareAsync(RommFirmwareMatch match, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(match);
        var backup = match.Target + BackupSuffix;
        for (var n = 2; File.Exists(backup); n++)
        {
            backup = string.Create(CultureInfo.InvariantCulture, $"{match.Target}{BackupSuffix}-{n}");
        }

        File.Move(match.Target, backup);
        try
        {
            await DownloadFirmwareAsync(match, cancellationToken).ConfigureAwait(false);
        }
        catch (Exception e) when (e is RommDownloadException or OperationCanceledException or InvalidOperationException)
        {
            File.Move(backup, match.Target);
            throw;
        }

        _log.Write(LogLevel.Info, $"RomM: the firmware there before is kept as {backup}.");
        return backup;
    }

    /// <summary>The server, the token and the trusted certificate; throws <see cref="InvalidOperationException"/> without the server or a token.</summary>
    private (Uri Server, string Token, string? Certificate) Connected()
    {
        var settings = _library.Config.Settings.Romm;
        var token = _token();
        return settings.Url is { } server && !string.IsNullOrWhiteSpace(token)
            ? (server, token, settings.Certificate)
            : throw new InvalidOperationException("RomM needs the server's address and a token.");
    }
}
