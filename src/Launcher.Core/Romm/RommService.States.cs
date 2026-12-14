using System.Collections.Concurrent;

namespace Launcher.Core.Romm;

// R4: the ROM file a game's sync channel is keyed to, which its states are pushed against (docs/romm-api.md,
// "Savestates"). Found with the device's token, as a profile's can't read ROMs.
public sealed partial class RommService
{
    /// <summary>RomM's loader files of a disc set (<c>DESCRIPTOR_EXTENSIONS</c> and <c>toc</c>), ahead of its tracks.</summary>
    private static readonly HashSet<string> LoaderExtensions = new(StringComparer.OrdinalIgnoreCase) { "cue", "gdi", "ccd", "mds", "toc" };

    /// <summary>Each ROM's channel file this run: a ROM's files don't change under a game being played.</summary>
    private readonly ConcurrentDictionary<int, int> _syncFiles = new();

    /// <summary>
    /// The id of the file RomM keys a ROM's channels to (<see cref="RommSaveSync.SyncFile"/>): the catalogue's files for
    /// a ROM of several, else the server's (<c>GET /api/roms?rom_ids=</c>, with files). Null without a server or a token,
    /// or for a ROM with no game file. Throws <see cref="Scraping.ProviderException"/> when the server refuses or fails.
    /// </summary>
    public async Task<int?> SyncFileAsync(int romId, CancellationToken cancellationToken)
    {
        if (_syncFiles.TryGetValue(romId, out var known))
        {
            return known;
        }

        var token = _token();
        if (_library.Config.Settings.Romm.Url is not { } server || string.IsNullOrWhiteSpace(token))
        {
            return null;
        }

        var files = await LockedAsync(() => Task.Run(() => File.Exists(CataloguePath) ? FindRom(server, romId)?.Rom.Files : null, cancellationToken), cancellationToken)
            .ConfigureAwait(false);
        if (files is not { Count: > 0 })
        {
            using var http = _clients(_library.Config.Settings.Romm.Certificate, static _ => { });
            files = (await Client(server, token, http).GetRomsByIdAsync([romId], withFiles: true, cancellationToken).ConfigureAwait(false)).FirstOrDefault()?.Files;
        }

        if (SyncFile(files ?? []) is not { } file)
        {
            return null;
        }

        _syncFiles[romId] = file.Id;
        return file.Id;
    }

    /// <summary>RomM's <c>sync_file</c>: of the ROM's game files still on disk, its loader (a <c>.cue</c>), else the first by name.</summary>
    internal static RommFile? SyncFile(IReadOnlyList<RommFile> files)
    {
        var games = files
            .Where(f => f.Category is null or "game" && !f.MissingFromFs && f.FileName is not null)
            .OrderBy(f => f.FileName!.ToLowerInvariant(), StringComparer.Ordinal)
            .ToList();
        return games.FirstOrDefault(f => LoaderExtensions.Contains(Path.GetExtension(f.FileName!).TrimStart('.'))) ?? games.FirstOrDefault();
    }
}
