using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using Launcher.Core.Diagnostics;

namespace Launcher.Core.Scraping;

/// <summary>Where a database published as one file comes from, and how the messages name it.</summary>
/// <param name="ProviderId">Its id, for the log and for <see cref="ProviderException"/>.</param>
/// <param name="Name">What it is, for messages: "LaunchBox's database".</param>
/// <param name="Server">Whose server sends it, for messages: "LaunchBox's server".</param>
internal sealed record DumpSource(string ProviderId, string Name, string Server, string Url);

/// <summary>A download: unchanged since the copy there is, or the file's ETag and date.</summary>
internal sealed record DumpDownloadResult(bool NotModified, string? ETag, DateTimeOffset? LastModified);

/// <summary>
/// Downloads a database published as one file (LaunchBox's dump, Ludusavi's manifest) to a local file: a conditional
/// request when there's a copy (<c>If-None-Match</c>, <c>If-Modified-Since</c>), streamed, abandoned after
/// <see cref="StallTimeout"/> without a byte, and tried <see cref="Attempts"/> times on network or server trouble.
/// </summary>
internal static class DumpDownload
{
    /// <summary>How long a download may go without a byte before the attempt is abandoned.</summary>
    public static readonly TimeSpan StallTimeout = TimeSpan.FromSeconds(60);

    public const int Attempts = 3;

    /// <param name="progress">The bytes so far and the total (0 when unknown), about once a megabyte.</param>
    /// <exception cref="ProviderException">Refused, or failing after every attempt.</exception>
    public static async Task<DumpDownloadResult> RunAsync(
        HttpClient client, DumpSource source, string path, string? etag, DateTimeOffset? since, Delay delay, ILog log,
        Action<long, long> progress, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(client);
        ArgumentNullException.ThrowIfNull(source);
        ArgumentNullException.ThrowIfNull(delay);
        ArgumentNullException.ThrowIfNull(log);
        for (var attempt = 1; ; attempt++)
        {
            try
            {
                return await DownloadAsync(client, source, path, etag, since, progress, token).ConfigureAwait(false);
            }
            catch (Exception e) when (attempt < Attempts && !token.IsCancellationRequested
                && e is HttpRequestException or IOException or TimeoutException or ProviderException { Failure: ProviderFailure.Transient })
            {
                var wait = TimeSpan.FromSeconds(10 * attempt);
                log.Write(LogLevel.Warning, string.Create(CultureInfo.InvariantCulture,
                    $"{source.ProviderId}: database download: {e.Message}; retrying in {wait.TotalSeconds:0} s (attempt {attempt + 1} of {Attempts})"));
                await delay(wait, token).ConfigureAwait(false);
            }
        }
    }

    private static async Task<DumpDownloadResult> DownloadAsync(
        HttpClient client, DumpSource source, string path, string? etag, DateTimeOffset? since, Action<long, long> progress, CancellationToken token)
    {
        using var request = new HttpRequestMessage(HttpMethod.Get, source.Url);
        if (etag is not null && EntityTagHeaderValue.TryParse(etag, out var tag))
        {
            request.Headers.IfNoneMatch.Add(tag);
        }

        if (since is not null)
        {
            request.Headers.IfModifiedSince = since;
        }

        using var stall = CancellationTokenSource.CreateLinkedTokenSource(token);
        stall.CancelAfter(StallTimeout);
        try
        {
            using var response = await client.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, stall.Token).ConfigureAwait(false);
            if (response.StatusCode == HttpStatusCode.NotModified)
            {
                return new DumpDownloadResult(true, null, null);
            }

            var status = (int)response.StatusCode;
            if (!response.IsSuccessStatusCode)
            {
                throw new ProviderException(source.ProviderId, status is 408 or 429 or >= 500 ? ProviderFailure.Transient : ProviderFailure.Rejected,
                    $"{source.Name} download was refused (HTTP {status})");
            }

            var total = response.Content.Headers.ContentLength ?? 0;
            var stream = await response.Content.ReadAsStreamAsync(stall.Token).ConfigureAwait(false);
            await using (stream.ConfigureAwait(false))
            {
                var file = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16, useAsync: true);
                await using (file.ConfigureAwait(false))
                {
                    var buffer = new byte[1 << 16];
                    long done = 0;
                    var reported = -1L;
                    int read;
                    while ((read = await stream.ReadAsync(buffer, stall.Token).ConfigureAwait(false)) > 0)
                    {
                        stall.CancelAfter(StallTimeout);
                        await file.WriteAsync(buffer.AsMemory(0, read), token).ConfigureAwait(false);
                        done += read;
                        if (done / (1024 * 1024) != reported)
                        {
                            reported = done / (1024 * 1024);
                            progress(done, total);
                        }
                    }
                }
            }

            return new DumpDownloadResult(false, response.Headers.ETag?.ToString(), response.Content.Headers.LastModified);
        }
        catch (OperationCanceledException) when (!token.IsCancellationRequested)
        {
            throw new TimeoutException($"{source.Server} sent nothing for {StallTimeout.TotalSeconds:0} seconds");
        }
    }
}
