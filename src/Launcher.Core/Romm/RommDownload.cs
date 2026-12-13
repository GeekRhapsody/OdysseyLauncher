using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Scanning;

namespace Launcher.Core.Romm;

/// <summary>A file of a RomM game to download: the request's path (relative to the server) and where it goes.</summary>
/// <param name="Hash">RomM's strongest hash of it (SHA-1, else MD5, else CRC-32), checked once it has arrived; null when RomM has none.</param>
public sealed record RommDownloadFile(string Url, string Target, long Size, RommHash? Hash)
{
    /// <summary>Where it's written until it has all arrived and its hash matched.</summary>
    public string Part => Target + RommDownloader.PartSuffix;

    /// <summary>The <c>ETag</c> the part's bytes came with, for resuming it only from the same file (<c>If-Range</c>).</summary>
    public string Tag => Target + RommDownloader.TagSuffix;
}

/// <summary>A hash RomM gave, in hex.</summary>
public sealed record RommHash(HashAlgorithmName Algorithm, string Hex);

/// <summary>
/// What downloading a remote game takes (<see cref="RommDownloader.Plan"/>): its files, the bytes already here (files
/// done, parts to resume), and the free space where they go; or why it can't be downloaded.
/// </summary>
/// <param name="Folder">The ROM folder the game goes in.</param>
/// <param name="FreeBytes">Free space there; null when the system can't tell (a <c>\\server\share</c> path on Windows).</param>
/// <param name="Refusal">Why it can't be downloaded, for the user; null when it can.</param>
public sealed record RommDownloadPlan(
    GameDetails Game, string Folder, IReadOnlyList<RommDownloadFile> Files, long TotalBytes, long DoneBytes, long? FreeBytes, string? Refusal)
{
    /// <summary>The bytes still to come.</summary>
    public long RemainingBytes => TotalBytes - DoneBytes;
}

/// <summary>A download's progress: the game's bytes here so far (parts resumed included) of all of them.</summary>
public readonly record struct RommDownloadProgress(long Received, long Total);

/// <summary>A download that failed, with why, for the user.</summary>
public sealed class RommDownloadException(string message, Exception? inner = null) : Exception(message, inner);

/// <summary>
/// Downloads a remote game from the RomM server into its system's ROM folder (A5 RomM, "Downloading"): each file on its
/// own (<c>GET /api/roms/{id}/content/{name}</c>, with <c>file_ids</c> for a file of a folder ROM, so RomM serves it
/// as it is, never as a zip made on the fly), streamed into a <see cref="PartSuffix"/> file beside where it goes,
/// resumed with <c>Range</c> and <c>If-Range</c> after a cancel or a break, checked against RomM's hash, then moved into
/// place. A file already there is never replaced: one of the same size counts as downloaded. File and network I/O:
/// never on the main thread.
/// </summary>
public static class RommDownloader
{
    public const string PartSuffix = ".odyssey-part";

    public const string TagSuffix = ".odyssey-etag";

    /// <summary>How long the server may take to answer, and a download to send its next bytes.</summary>
    public static readonly TimeSpan Timeout = TimeSpan.FromSeconds(30);

    /// <summary>The share of the remaining bytes kept free beyond them, so a download never fills a disk to the last byte.</summary>
    private const double SpaceMargin = 1.01;

    /// <summary>
    /// The files <paramref name="game"/> (a remote game, its <see cref="GameDetails.RomDir"/> where it goes) is on the
    /// server, from the catalogue's <paramref name="rom"/>, and whether they can be downloaded: the folder (or the nearest
    /// one above it that exists) takes a file, has room, and has no other file where one would go. Reads the disk.
    /// </summary>
    public static RommDownloadPlan Plan(GameDetails game, RommRom rom, RommPlatform platform, ILog? log = null)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(rom);
        ArgumentNullException.ThrowIfNull(platform);
        var files = Files(game, rom, platform, out var refusal);
        if (refusal is not null)
        {
            return new RommDownloadPlan(game, game.RomDir, files, 0, 0, null, refusal);
        }

        long total = 0, done = 0;
        foreach (var file in files)
        {
            total += file.Size;
            if (File.Exists(file.Target))
            {
                if (new FileInfo(file.Target).Length != file.Size)
                {
                    return new RommDownloadPlan(game, game.RomDir, files, total, done, null,
                        $"{file.Target} is already there, and it isn't the server's copy. The launcher never replaces a file: move it away, or rescan if it's this game.");
                }

                done += file.Size;
            }
            else if (File.Exists(file.Part))
            {
                done += Math.Min(new FileInfo(file.Part).Length, file.Size);
            }
        }

        var existing = Existing(game.RomDir);
        var free = existing is null ? null : FreeSpace(existing, log ?? new NullLog());
        refusal = existing is null ? $"{game.RomDir} can't be made: the drive or share it's on isn't there."
            : Unwritable(existing) is { } why ? $"The launcher can't save files in {game.RomDir} ({why}). Give the system a ROM folder it can write to."
            : free is { } bytes && bytes < (long)((total - done) * SpaceMargin) ? $"There isn't room for it in {game.RomDir}."
            : null;
        return new RommDownloadPlan(game, game.RomDir, files, total, done, free, refusal);
    }

    /// <summary>
    /// Downloads <paramref name="plan"/>'s files (a plan without a <see cref="RommDownloadPlan.Refusal"/>), reporting
    /// progress about ten times a second. Cancelling keeps each part, so the next download of the game resumes it.
    /// Throws <see cref="RommDownloadException"/> with the reason when the server, the network or the disk fails, or a
    /// file isn't what RomM says it is (its part is then deleted).
    /// </summary>
    /// <param name="http">A client that doesn't follow redirects (<see cref="RommClient.CreateHttpClient"/>).</param>
    public static async Task DownloadAsync(
        RommDownloadPlan plan, HttpClient http, Uri server, string token, TimeProvider clock, IProgress<RommDownloadProgress>? progress,
        CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(plan);
        ArgumentNullException.ThrowIfNull(http);
        ArgumentNullException.ThrowIfNull(server);
        ArgumentNullException.ThrowIfNull(token);
        ArgumentNullException.ThrowIfNull(clock);
        if (plan.Refusal is not null)
        {
            throw new InvalidOperationException("A refused plan can't be downloaded.");
        }

        await DownloadFilesAsync(plan.Files, http, server, token, clock, progress, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// Downloads <paramref name="files"/> as <see cref="DownloadAsync"/> does a game's (a firmware file's, F1): each
    /// into a part, resumed, checked against its hash, then moved into place; a file already there is never replaced.
    /// </summary>
    public static async Task DownloadFilesAsync(
        IReadOnlyList<RommDownloadFile> files, HttpClient http, Uri server, string token, TimeProvider clock, IProgress<RommDownloadProgress>? progress,
        CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(files);
        var total = files.Sum(f => f.Size);
        var transfer = new Transfer(http, server, token, clock, progress, total);
        foreach (var file in files)
        {
            await transfer.FetchAsync(file, cancellationToken).ConfigureAwait(false);
        }

        progress?.Report(new RommDownloadProgress(total, total));
    }

    /// <summary>
    /// The files of <paramref name="rom"/>: the file itself, or each file of a folder ROM where a scan of the platform's
    /// folder would find it, under <see cref="GameDetails.RomDir"/>. <paramref name="refusal"/> says why there are none
    /// to download, or why a path the server gave can't be used (one leading out of the folder).
    /// </summary>
    private static List<RommDownloadFile> Files(GameDetails game, RommRom rom, RommPlatform platform, out string? refusal)
    {
        refusal = null;
        var files = new List<RommDownloadFile>();
        if (!rom.HasMultipleFiles && !rom.HasNestedSingleFile)
        {
            var name = rom.FsName ?? Path.GetFileName(game.RelPath);
            files.Add(new RommDownloadFile(Content(rom.Id, name, null), game.RomPath, rom.FsSizeBytes, Hash(rom.Sha1Hash, rom.Md5Hash, rom.CrcHash)));
        }
        else
        {
            foreach (var file in rom.Files ?? [])
            {
                if (RommGames.InPlatform(file.FullPath, platform) is { } relPath)
                {
                    files.Add(new RommDownloadFile(
                        Content(rom.Id, file.FileName ?? Path.GetFileName(relPath), file.Id), Path.Combine(game.RomDir, relPath), file.FileSizeBytes,
                        Hash(file.Sha1Hash, file.Md5Hash, file.CrcHash)));
                }
            }
        }

        var root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(game.RomDir)) + Path.DirectorySeparatorChar;
        if (files.Count == 0)
        {
            refusal = "The server didn't list its files. Sync with it (Settings > Library > RomM server), then try again.";
        }
        else if (files.Any(f => !Path.GetFullPath(f.Target).StartsWith(root, StringComparison.OrdinalIgnoreCase)))
        {
            refusal = "The server gave a path for it that leads out of its ROM folder, so it isn't downloaded.";
        }

        return files;
    }

    private static string Content(int romId, string name, int? fileId) =>
        string.Create(CultureInfo.InvariantCulture, $"api/roms/{romId}/content/{Uri.EscapeDataString(name)}{(fileId is { } id ? $"?file_ids={id}" : string.Empty)}");

    private static RommHash? Hash(string? sha1, string? md5, string? crc) =>
        !string.IsNullOrWhiteSpace(sha1) ? new RommHash(HashAlgorithmName.SHA1, sha1.Trim())
        : !string.IsNullOrWhiteSpace(md5) ? new RommHash(HashAlgorithmName.MD5, md5.Trim())
        : !string.IsNullOrWhiteSpace(crc) ? new RommHash(new HashAlgorithmName("CRC32"), crc.Trim())
        : null;

    /// <summary>The folder, or the nearest one above it that exists (a folder made by the download); null when none does.</summary>
    private static string? Existing(string folder)
    {
        for (var directory = new DirectoryInfo(folder); directory is not null; directory = directory.Parent)
        {
            if (directory.Exists)
            {
                return directory.FullName;
            }
        }

        return null;
    }

    /// <summary>Why a file can't be made in <paramref name="folder"/> (a read-only share, no permission); null when one can.</summary>
    private static string? Unwritable(string folder)
    {
        try
        {
            using (File.Create(Path.Combine(folder, $".odyssey-write-check-{Guid.NewGuid():N}"), 1, FileOptions.DeleteOnClose))
            {
            }

            return null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return e.Message;
        }
    }

    private static long? FreeSpace(string folder, ILog log)
    {
        try
        {
            return new DriveInfo(folder).AvailableFreeSpace;
        }
        catch (Exception e) when (e is ArgumentException or IOException or UnauthorizedAccessException)
        {
            log.Write(LogLevel.Info, $"RomM: the free space in {folder} can't be told ({e.Message}), so it isn't checked before downloading.");
            return null;
        }
    }

    /// <summary>One download's files, one after another, with the progress across them.</summary>
    private sealed class Transfer(HttpClient http, Uri server, string token, TimeProvider clock, IProgress<RommDownloadProgress>? progress, long total)
    {
        private const int BufferSize = 1 << 16;
        private static readonly TimeSpan ReportEvery = TimeSpan.FromMilliseconds(100);
        private long _completed;
        private long _received;
        private long _reportedAt = long.MinValue;

        public async Task FetchAsync(RommDownloadFile file, CancellationToken cancellationToken)
        {
            if (File.Exists(file.Target))
            {
                _completed += file.Size;
                return;
            }

            Directory.CreateDirectory(Path.GetDirectoryName(file.Target)!);
            using var check = new FileCheck(file.Hash);
            var resumeAt = await PrepareResumeAsync(file, check, cancellationToken).ConfigureAwait(false);
            if (resumeAt < file.Size || file.Size == 0)
            {
                resumeAt = await ReceiveAsync(file, resumeAt, check, cancellationToken).ConfigureAwait(false);
            }

            Finish(file, resumeAt, check);
            _completed += file.Size;
        }

        /// <summary>
        /// The bytes of the part that can be kept: all of it when it came with an <c>ETag</c> to resume it from, after
        /// reading them into the hash; none otherwise (the part is started again).
        /// </summary>
        private static async Task<long> PrepareResumeAsync(RommDownloadFile file, FileCheck check, CancellationToken cancellationToken)
        {
            var length = File.Exists(file.Part) ? new FileInfo(file.Part).Length : 0;
            if (length == 0 || length > file.Size || !File.Exists(file.Tag) || new FileInfo(file.Tag).Length == 0)
            {
                return 0;
            }

            var stream = new FileStream(file.Part, FileMode.Open, FileAccess.Read, FileShare.Read, BufferSize, useAsync: true);
            await using (stream.ConfigureAwait(false))
            {
                var buffer = new byte[BufferSize];
                int read;
                while ((read = await stream.ReadAsync(buffer, cancellationToken).ConfigureAwait(false)) > 0)
                {
                    check.Append(buffer.AsSpan(0, read));
                }
            }

            return length;
        }

        /// <summary>Asks for the file from <paramref name="resumeAt"/> and writes what comes; returns the part's length.</summary>
        private async Task<long> ReceiveAsync(RommDownloadFile file, long resumeAt, FileCheck check, CancellationToken cancellationToken)
        {
            var tag = resumeAt > 0 ? await File.ReadAllTextAsync(file.Tag, cancellationToken).ConfigureAwait(false) : null;
            using var response = await SendAsync(file, resumeAt, tag, cancellationToken).ConfigureAwait(false);
            if (response.StatusCode != HttpStatusCode.PartialContent || response.Content.Headers.ContentRange?.From != resumeAt)
            {
                // The whole file came instead (it changed, or the server doesn't resume): start the part again.
                resumeAt = 0;
                check.Reset();
                await File.WriteAllTextAsync(file.Tag, response.Headers.ETag?.ToString() ?? string.Empty, cancellationToken).ConfigureAwait(false);
            }

            _received = _completed + resumeAt;
            var body = await response.Content.ReadAsStreamAsync(cancellationToken).ConfigureAwait(false);
            var part = new FileStream(file.Part, resumeAt > 0 ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.None, BufferSize, useAsync: true);
            await using (body.ConfigureAwait(false))
            await using (part.ConfigureAwait(false))
            {
                await CopyAsync(body, part, check, file.Part, cancellationToken).ConfigureAwait(false);
                return part.Length;
            }
        }

        private async Task CopyAsync(Stream body, FileStream part, FileCheck check, string path, CancellationToken cancellationToken)
        {
            var buffer = new byte[BufferSize];
            using var stall = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
            while (true)
            {
                // Each read gets the timeout afresh: a slow download is fine, a stalled one isn't.
                stall.CancelAfter(Timeout);
                int read;
                try
                {
                    read = await body.ReadAsync(buffer, stall.Token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
                {
                    throw new RommDownloadException($"The download stopped arriving for {Timeout.TotalSeconds:0} seconds. Check the network, then try again: it carries on from where it stopped.");
                }
                catch (IOException e)
                {
                    throw new RommDownloadException($"The download broke off ({e.Message}). Try again: it carries on from where it stopped.", e);
                }

                if (read == 0)
                {
                    return;
                }

                check.Append(buffer.AsSpan(0, read));
                try
                {
                    await part.WriteAsync(buffer.AsMemory(0, read), cancellationToken).ConfigureAwait(false);
                }
                catch (IOException e)
                {
                    throw new RommDownloadException($"{path} couldn't be written ({e.Message}).", e);
                }

                _received += read;
                Report();
            }
        }

        private async Task<HttpResponseMessage> SendAsync(RommDownloadFile file, long resumeAt, string? tag, CancellationToken cancellationToken)
        {
            using var request = new HttpRequestMessage(HttpMethod.Get, new Uri(server, file.Url));
            request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
            if (resumeAt > 0 && EntityTagHeaderValue.TryParse(tag, out var etag))
            {
                request.Headers.Range = new RangeHeaderValue(resumeAt, null);
                request.Headers.IfRange = new RangeConditionHeaderValue(etag);
            }

            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
            timeout.CancelAfter(Timeout);
            HttpResponseMessage response;
            try
            {
                response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, timeout.Token).ConfigureAwait(false);
            }
            catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
            {
                throw new RommDownloadException($"The server didn't answer within {Timeout.TotalSeconds:0} seconds. Check the network, then try again.");
            }
            catch (HttpRequestException e)
            {
                throw new RommDownloadException($"The server couldn't be reached ({e.Message}). Check the network, then try again.", e);
            }

            if (response.IsSuccessStatusCode)
            {
                return response;
            }

            using (response)
            {
                throw new RommDownloadException(response.StatusCode switch
                {
                    HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden => "RomM refused the token: pair again, or type a new token (Settings > Library > RomM server).",
                    HttpStatusCode.NotFound => "The server no longer has this file. Sync with it (Settings > Library > RomM server), then try again.",
                    _ => string.Create(CultureInfo.InvariantCulture, $"The server answered HTTP {(int)response.StatusCode} ({response.ReasonPhrase}). Try again later."),
                });
            }
        }

        /// <summary>Checks the part's length and hash, then moves it into place, never over a file.</summary>
        private static void Finish(RommDownloadFile file, long length, FileCheck check)
        {
            string? wrong = file.Size > 0 && length != file.Size
                ? string.Create(CultureInfo.InvariantCulture, $"{length:N0} bytes came of the {file.Size:N0} RomM says it has")
                : !check.Matches() ? $"its {check.Name} isn't the one RomM has" : null;
            if (wrong is not null)
            {
                File.Delete(file.Part);
                File.Delete(file.Tag);
                throw new RommDownloadException($"{Path.GetFileName(file.Target)} didn't arrive whole: {wrong}. Try again; if it happens again, the file on the server may be damaged.");
            }

            try
            {
                File.Move(file.Part, file.Target, overwrite: false);
            }
            catch (IOException e)
            {
                throw new RommDownloadException($"{file.Target} couldn't be put in place ({e.Message}). The launcher never replaces a file.", e);
            }

            File.Delete(file.Tag);
        }

        private void Report()
        {
            var now = clock.GetTimestamp();
            if (progress is null || (_reportedAt != long.MinValue && clock.GetElapsedTime(_reportedAt, now) < ReportEvery))
            {
                return;
            }

            _reportedAt = now;
            progress.Report(new RommDownloadProgress(_received, total));
        }
    }

    /// <summary>The hash RomM gave for a file, computed as it arrives.</summary>
    /// <remarks>
    /// RomM hashes an archive's largest file, not the archive (docs/romm-api.md, "Downloads"), so an archive, known as
    /// RomM knows it by its first bytes, is checked by its size alone.
    /// </remarks>
    private sealed class FileCheck(RommHash? expected) : IDisposable
    {
        /// <summary>Enough of the start of a file for its signature: tar's is at byte 257.</summary>
        private const int HeadLength = 262;

        private readonly byte[] _head = new byte[HeadLength];
        private int _headLength;
        private IncrementalHash? _hash = Create(expected);
        private uint _crc = 0xFFFF_FFFFu;

        public string Name => expected?.Algorithm.Name ?? "hash";

        public void Append(ReadOnlySpan<byte> data)
        {
            if (_headLength < HeadLength)
            {
                var take = Math.Min(HeadLength - _headLength, data.Length);
                data[..take].CopyTo(_head.AsSpan(_headLength));
                _headLength += take;
            }

            if (_hash is not null)
            {
                _hash.AppendData(data);
            }
            else if (expected is not null)
            {
                _crc = RomHasher.UpdateCrc(_crc, data);
            }
        }

        public void Reset()
        {
            _hash?.Dispose();
            _hash = Create(expected);
            _crc = 0xFFFF_FFFFu;
            _headLength = 0;
        }

        public bool Matches()
        {
            if (expected is null || IsArchive(_head.AsSpan(0, _headLength)))
            {
                return true;
            }

            if (_hash is not null)
            {
                return string.Equals(Convert.ToHexString(_hash.GetHashAndReset()), expected.Hex, StringComparison.OrdinalIgnoreCase);
            }

            return uint.TryParse(expected.Hex, NumberStyles.HexNumber, CultureInfo.InvariantCulture, out var crc) && crc == ~_crc;
        }

        public void Dispose() => _hash?.Dispose();

        /// <summary>Zip, 7-Zip, RAR, gzip, bzip2, xz or tar: the archives RomM reads inside (libmagic's signatures).</summary>
        private static bool IsArchive(ReadOnlySpan<byte> head) =>
            head.StartsWith("PK"u8) && head.Length >= 4 && head[2] is 3 or 5 or 7
            || head.StartsWith((ReadOnlySpan<byte>)[0x37, 0x7A, 0xBC, 0xAF, 0x27, 0x1C])
            || head.StartsWith((ReadOnlySpan<byte>)[0x52, 0x61, 0x72, 0x21, 0x1A, 0x07])
            || head.StartsWith((ReadOnlySpan<byte>)[0x1F, 0x8B])
            || head.StartsWith("BZh"u8)
            || head.StartsWith((ReadOnlySpan<byte>)[0xFD, 0x37, 0x7A, 0x58, 0x5A, 0x00])
            || head.Length >= 262 && head[257..262].SequenceEqual("ustar"u8);

        private static IncrementalHash? Create(RommHash? hash) =>
            hash?.Algorithm == HashAlgorithmName.SHA1 || hash?.Algorithm == HashAlgorithmName.MD5 ? IncrementalHash.CreateHash(hash.Algorithm) : null;
    }
}
