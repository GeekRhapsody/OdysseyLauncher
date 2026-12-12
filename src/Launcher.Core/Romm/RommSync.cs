using System.Globalization;
using Launcher.Core.Library;

namespace Launcher.Core.Romm;

/// <summary>What a sync fetched and dropped.</summary>
/// <param name="Fetched">ROMs new or changed since the last sync, written again.</param>
/// <param name="Removed">ROMs the server no longer has.</param>
public sealed record RommSyncResult(int Platforms, int Roms, int Fetched, int Removed);

/// <summary>
/// Brings the catalogue up to date with the server (A5 RomM): its platforms; every ROM's id (one small request,
/// <c>rom_id_index</c>), which finds the ones deleted, since RomM keeps no record of them; the ROMs changed since the
/// newest the catalogue has (all of them the first time), a page of 1,000 at a time; any id the catalogue still
/// lacks, by id; and the files of the multi-file ROMs among them, which decide what a scan of them would find
/// (reported as "files", <see cref="RommClient.FilesPerRequest"/> at a time).
/// </summary>
public static class RommSync
{
    /// <summary>Asked for a second before the catalogue's newest change, so a change made in the same second as it isn't missed.</summary>
    private static readonly TimeSpan Overlap = TimeSpan.FromSeconds(1);

    public static async Task<RommSyncResult> RunAsync(
        RommClient client, RommCatalogue catalogue, IProgress<JobProgress>? progress, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(client);
        ArgumentNullException.ThrowIfNull(catalogue);
        var platforms = await client.GetPlatformsAsync(cancellationToken).ConfigureAwait(false);
        var ids = (await client.GetRomIdsAsync(cancellationToken).ConfigureAwait(false)).ToHashSet();
        var stored = catalogue.RomIds();
        var since = stored.Count == 0 ? null : Before(catalogue.Newest());

        var changed = new Dictionary<int, RommRom>();
        for (var offset = 0; ; offset += RommClient.PageSize)
        {
            progress?.Report(new JobProgress("romm", changed.Count, ids.Count));
            var page = await client.GetRomsAsync(offset, since, cancellationToken).ConfigureAwait(false);
            foreach (var rom in page.Items)
            {
                changed[rom.Id] = rom;
            }

            if (page.Items.Count < RommClient.PageSize)
            {
                break;
            }
        }

        var missing = ids.Where(id => !stored.Contains(id) && !changed.ContainsKey(id)).ToList();
        foreach (var rom in await client.GetRomsByIdAsync(missing, withFiles: false, cancellationToken).ConfigureAwait(false))
        {
            changed[rom.Id] = rom;
        }

        var multi = changed.Values.Where(r => r.HasMultipleFiles || r.HasNestedSingleFile).Select(r => r.Id).ToList();
        for (var done = 0; done < multi.Count; done += RommClient.FilesPerRequest)
        {
            progress?.Report(new JobProgress("files", done, multi.Count));
            var chunk = multi.GetRange(done, Math.Min(RommClient.FilesPerRequest, multi.Count - done));
            foreach (var rom in await client.GetRomsByIdAsync(chunk, withFiles: true, cancellationToken).ConfigureAwait(false))
            {
                changed[rom.Id] = rom;
            }
        }

        var removed = stored.Where(id => !ids.Contains(id) && !changed.ContainsKey(id)).ToList();
        catalogue.Write(platforms, [.. changed.Values], removed);
        progress?.Report(new JobProgress("romm", ids.Count, ids.Count));
        return new RommSyncResult(platforms.Count, ids.Count, changed.Count, removed.Count);
    }

    private static string? Before(string? newest) =>
        DateTimeOffset.TryParse(newest, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out var time)
            ? (time - Overlap).ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture)
            : null;
}
