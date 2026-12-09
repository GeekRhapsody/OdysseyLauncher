using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Scraping;

namespace Launcher.Core.Romm;

/// <summary>Where the launcher stands with its RomM server (A5 RomM). Only <see cref="Online"/> shows the server's games.</summary>
public enum RommState
{
    /// <summary>No server is set (<c>[romm] url</c>).</summary>
    Off,

    /// <summary>Not checked yet: the server's games stay hidden until a check says it's online.</summary>
    Unknown,

    /// <summary>The server didn't answer, or didn't answer as RomM.</summary>
    Offline,

    /// <summary>Its certificate isn't one the system trusts, nor the one the user chose (<see cref="RommStatus.Certificate"/> is it).</summary>
    Untrusted,

    /// <summary>It answers from another address than its own (<see cref="RommStatus.MovedTo"/> is it): see <see cref="RommClient.MovedTo"/>.</summary>
    Moved,

    /// <summary>It answers, but it's older than <see cref="RommConnection.MinimumVersion"/>.</summary>
    TooOld,

    /// <summary>It answers, but there's no token.</summary>
    NoToken,

    /// <summary>It answers, but refused the token.</summary>
    Refused,

    /// <summary>It answers and accepts the token.</summary>
    Online,
}

/// <summary>A check's outcome.</summary>
/// <param name="Version">RomM's version, once it answered.</param>
/// <param name="Message">Why it isn't online, written for the user.</param>
/// <param name="Certificate">For <see cref="RommState.Untrusted"/>: the certificate's SHA-256, for the "trust this server?" question.</param>
/// <param name="Platforms">Online: the server's platforms.</param>
/// <param name="Games">Online: its ROMs, across every platform.</param>
/// <param name="MovedTo">For <see cref="RommState.Moved"/>: the address it answers at, for the "use this address?" question.</param>
public sealed record RommStatus(
    RommState State, string? Version = null, string? Message = null, string? Certificate = null, int Platforms = 0, int Games = 0, Uri? MovedTo = null)
{
    public static readonly RommStatus Off = new(RommState.Off);

    public static readonly RommStatus Unknown = new(RommState.Unknown);
}

/// <summary>
/// Checks the RomM server (A5 RomM): <c>GET /api/heartbeat</c> (does it answer, and is it new enough?), then
/// <c>GET /api/platforms</c> (does it take the token?). Each check makes a client of its own, so a new token or a
/// certificate just trusted is used at once. Thread-safe; <see cref="Changed"/> is raised on the checking thread, only
/// when the state changes, and an older check finishing after a newer one is ignored.
/// </summary>
public sealed class RommConnection
{
    /// <summary>RomM 5 has client API tokens and the fields the launcher reads.</summary>
    public static readonly Version MinimumVersion = new(5, 0);

    /// <summary>How long each request of a check may take: a server on the network answers in well under a second.</summary>
    public static readonly TimeSpan CheckTimeout = TimeSpan.FromSeconds(5);

    private readonly object _lock = new();
    private readonly Func<string?, Action<string>, HttpClient> _clients;
    private readonly TimeProvider _clock;
    private readonly ILog _log;
    private long _checks;
    private long _latest;
    private RommStatus _status = RommStatus.Unknown;

    /// <param name="clients">
    /// Makes a check's HttpClient, given the trusted certificate and what to tell of one refused; the app passes
    /// <see cref="RommClient.CreateHttpClient"/>, tests one over a fake handler.
    /// </param>
    public RommConnection(Func<string?, Action<string>, HttpClient>? clients = null, TimeProvider? clock = null, ILog? log = null)
    {
        _clients = clients ?? RommClient.CreateHttpClient;
        _clock = clock ?? TimeProvider.System;
        _log = log ?? new NullLog();
    }

    /// <summary>Raised when a check ends in another state than the last one.</summary>
    public event EventHandler<RommStatus>? Changed;

    public RommStatus Status
    {
        get
        {
            lock (_lock)
            {
                return _status;
            }
        }
    }

    /// <summary>Checks the server and updates <see cref="Status"/>. Never throws but for cancellation. Does network I/O: never on the main thread.</summary>
    public async Task<RommStatus> CheckAsync(RommSettings settings, string? token, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(settings);
        var check = Interlocked.Increment(ref _checks);
        var status = settings.Url is { } url ? await AskAsync(url, settings.Certificate, token, cancellationToken).ConfigureAwait(false) : RommStatus.Off;
        RommStatus? changed = null;
        lock (_lock)
        {
            if (check < _latest)
            {
                return status;
            }

            _latest = check;
            if (status.State != _status.State)
            {
                changed = status;
            }

            _status = status;
        }

        if (changed is not null)
        {
            _log.Write(LogLevel.Info, $"RomM: {Describe(changed)}");
            Changed?.Invoke(this, changed);
        }

        return status;
    }

    /// <summary>One line for the log or the command line.</summary>
    public static string Describe(RommStatus status)
    {
        ArgumentNullException.ThrowIfNull(status);
        return status.State switch
        {
            RommState.Online => $"online, RomM {status.Version}: {status.Games} games on {status.Platforms} platforms",
            RommState.Off => "off (no server address)",
            RommState.Unknown => "not checked yet",
            RommState.Untrusted => $"{status.Message} (SHA-256 {RommAddress.FormatFingerprint(status.Certificate ?? string.Empty)})",
            RommState.TooOld => $"too old: {status.Message}",
            RommState.NoToken => $"no token: {status.Message}",
            _ => $"{status.State.ToString().ToLowerInvariant()}: {status.Message}",
        };
    }

    private async Task<RommStatus> AskAsync(Uri url, string? trusted, string? token, CancellationToken cancellationToken)
    {
        string? refused = null;
        using var http = _clients(trusted, fingerprint => refused = fingerprint);
        var scraper = new ScraperHttp(http, _clock, ScraperHttp.RealDelay(_clock), new RetryPolicy(1, TimeSpan.Zero, TimeSpan.Zero), _log);
        var gate = new ProviderGate(RommClient.Provider, 1, null, null, _clock, ScraperHttp.RealDelay(_clock));
        var client = new RommClient(url, token, scraper, gate);

        string? version;
        try
        {
            version = await client.GetVersionAsync(CheckTimeout, cancellationToken).ConfigureAwait(false);
        }
        catch (ProviderException e)
        {
            return (refused, client.MovedTo) switch
            {
                ({ } certificate, _) => new RommStatus(RommState.Untrusted, Message: "the server's certificate isn't trusted", Certificate: certificate),
                (_, { } moved) => new RommStatus(RommState.Moved, Message: $"{url} sends the launcher to {moved}", MovedTo: moved),
                _ => new RommStatus(RommState.Offline, Message: $"{url} doesn't answer as a RomM server ({e.Message})"),
            };
        }

        if (RommAddress.ParseVersion(version) is { } parsed && parsed < MinimumVersion)
        {
            return new RommStatus(RommState.TooOld, version, $"RomM {version} is too old: the launcher needs RomM {MinimumVersion.Major} or later");
        }

        if (string.IsNullOrWhiteSpace(token))
        {
            return new RommStatus(RommState.NoToken, version, "there's no token: pair with RomM, or enter a token (Settings > Library > RomM)");
        }

        try
        {
            var platforms = await client.GetPlatformsAsync(cancellationToken, CheckTimeout).ConfigureAwait(false);
            return new RommStatus(RommState.Online, version, Platforms: platforms.Count, Games: platforms.Sum(p => p.RomCount));
        }
        catch (ProviderException e) when (e.Failure == ProviderFailure.AuthFailed)
        {
            return new RommStatus(RommState.Refused, version, e.Message);
        }
        catch (ProviderException e)
        {
            return new RommStatus(RommState.Offline, version, e.Message);
        }
    }
}
