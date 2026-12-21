using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// The app's side of the RomM server (A5 RomM). It checks the server on the thread pool once the launcher is
/// interactive, when the network changes, and when <c>[romm]</c> changes; shows or hides the server's games as it comes
/// and goes; and syncs its catalogue, a job with a progress card, after a check that finds it online when it wasn't.
/// Main thread, but for what it runs on the thread pool.
/// </summary>
public sealed class RommLink : IDisposable
{
    /// <summary>A sync's job (<see cref="BackgroundJobs"/>).</summary>
    public const string SyncKind = "romm";

    /// <summary>A pass over profiles' saves (R2): quiet, its card shown when it runs long, has a problem or finds a conflict.</summary>
    public const string SavesKind = "romm-saves";

    /// <summary>How long a sync the user didn't ask for runs before its card shows: one with nothing new takes well under it.</summary>
    private const double QuietSyncSeconds = 1.5;

    private readonly AppServices _services;
    private readonly BackgroundJobs _jobs;
    private readonly MainThreadQueue _queue;
    private readonly CancellationTokenSource _shutdown = new();
    private RommSettings _settings;
    private string _hidden;
    private NetworkKind? _network;
    private bool _checking;
    private bool? _checkAgain;

    public RommLink(AppServices services, BackgroundJobs jobs, MainThreadQueue queue)
    {
        _services = services;
        _jobs = jobs;
        _queue = queue;
        _settings = services.Config.Settings.Romm;
        _hidden = HiddenSystems(services.Config);
        var configDir = services.Paths.ConfigDir;
        Service = new RommService(
            services.Library, () => ProviderAccounts.Load(configDir, builtIn: ProviderAccounts.BuiltIn).Accounts.RommToken, log: RommLog.Instance);
        Art = new RommArtCache(services.Library, RommLog.Instance);

        // A save sync (R2) passes the server over at once while it's known to be off or offline. A PC game's entry is
        // found or added with the device's token, as a profile's can't add games (R3), and a game's channel file, which
        // its states go against, found with it too (R4). A Switch game's title id is read from the catalogue, and told
        // to RomM with the device's token when RomM has none (A5 RomM, "Title ids").
        var connection = Service.Connection;
        services.SaveSync.ServerState = () => connection.Status.State;
        services.SaveSync.AddEntry = Service.EntryForSavesAsync;
        services.SaveSync.SyncFile = Service.SyncFileAsync;
        services.SaveSync.RommTitleId = Service.TitleIdAsync;
        services.SaveSync.RommSaveTarget = Service.SaveTargetAsync;
        services.SaveSync.SendTitleId = Service.SendTitleIdAsync;

        // A sync that couldn't reach it checks it again, so the next launch knows it's offline without waiting (R2).
        services.SaveSync.ServerUnreachable += () => _queue.Post(() => Check());

        // Each start begins without the last session's art, so the folder never grows past one session's browsing (A5 RomM,
        // "Art on demand"). The server's games are hidden until the first check, which follows the warm-up.
        var art = Art;
        _ = Task.Run(async () =>
        {
            try
            {
                await art.ClearAsync().ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
            }
            catch (Exception e)
            {
                GD.PushError($"RomM art: the last session's art couldn't be cleared: {e.Message}");
            }
        });
    }

    public RommService Service { get; }

    /// <summary>The server's art for its games, fetched as the grid and the details screen show them (A5 RomM, "Art on demand").</summary>
    public RommArtCache Art { get; }

    /// <summary>The last check's outcome (Unknown before the first, Off without a server).</summary>
    public RommStatus Status => Service.Connection.Status;

    public bool Checking => _checking;

    public bool Syncing => _jobs.Running(SyncKind) is not null;

    /// <summary>The last sync's outcome this session, and when it ended; null before one.</summary>
    public (RommSyncOutcome Outcome, DateTime At)? LastSync { get; private set; }

    /// <summary>Main thread: a check began or ended (<see cref="Checking"/>, <see cref="Status"/>), or a sync did: for the settings' RomM page.</summary>
    public event Action? Changed;

    /// <summary>Main thread: the server's games came, went or changed, with the systems as they now are, for the navigator.</summary>
    public event Action<IReadOnlyList<SystemSummary>>? LibraryChanged;


    /// <summary>
    /// Main thread: checks the server on the thread pool; a check that finds it online when it wasn't, or one asked to
    /// <paramref name="sync"/>, syncs it. Checks don't overlap: one asked for during another follows it.
    /// </summary>
    public void Check(bool sync = false)
    {
        if (_checking)
        {
            _checkAgain = (_checkAgain ?? false) || sync;
            return;
        }

        _checking = true;
        Changed?.Invoke();
        var was = Status.State;
        var service = Service;
        var token = _shutdown.Token;
        _ = Task.Run(async () =>
        {
            RommCheck? check = null;
            try
            {
                check = await service.CheckAsync(token).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                return;
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: the check failed: {e.Message}");
            }

            _queue.Post(() => OnChecked(was, check, sync));
        }, token);
    }

    private void OnChecked(RommState was, RommCheck? check, bool sync)
    {
        _checking = false;
        Changed?.Invoke();
        if (check is not null)
        {
            if (check.ShownChanged)
            {
                RefreshLibrary();
            }

            if (check.Status.State == RommState.Online && (sync || was != RommState.Online))
            {
                Sync();
            }
        }

        if (_checkAgain is { } again)
        {
            _checkAgain = null;
            Check(again);
        }
    }

    /// <summary>
    /// Main thread, from the device's status: a change of network (connected, disconnected, another kind) checks the
    /// server again. The first status only sets where it stands: the launcher checks once it's interactive.
    /// </summary>
    public void OnNetwork(DeviceStatus status)
    {
        var kind = status.Network.Kind;
        if (_network == kind)
        {
            return;
        }

        var first = _network is null;
        _network = kind;
        if (!first && _settings.Url is not null)
        {
            Check();
        }
    }

    /// <summary>
    /// Main thread: saved config. Another address or certificate checks (and syncs) the server again; <c>show_remote</c>
    /// shows or hides its games; changed <c>[romm.platforms]</c>, or a system's <c>show_remote</c>, apply the catalogue
    /// again, without the network.
    /// </summary>
    public void OnConfigApplied(AppConfig config)
    {
        var old = _settings;
        var oldHidden = _hidden;
        _settings = config.Settings.Romm;
        _hidden = HiddenSystems(config);
        if (old.Url != _settings.Url || old.Certificate != _settings.Certificate)
        {
            Check(sync: true);
        }
        else if (Service.UpdateShown())
        {
            RefreshLibrary();
        }

        if (_settings.Url is not null && (!SamePlatforms(old.Platforms, _settings.Platforms) || oldHidden != _hidden))
        {
            Reapply();
        }
    }

    /// <summary>The systems whose <c>show_remote</c> is off, as one string, so a change to any of them is seen.</summary>
    private static string HiddenSystems(AppConfig config) =>
        string.Join(',', config.Systems.Where(s => !s.ShowRemote).Select(s => s.Id));

    private static bool SamePlatforms(IReadOnlyDictionary<string, string> a, IReadOnlyDictionary<string, string> b) =>
        a.Count == b.Count && a.All(p => b.TryGetValue(p.Key, out var system) && system == p.Value);

    /// <summary>
    /// Main thread: brings the catalogue and the library up to date with the server, as a job with a progress card. One
    /// the user didn't ask for (at boot, a network change, after a save) is quiet: its card shows only once it has run
    /// <see cref="QuietSyncSeconds"/>, and it goes at once when nothing changed (2026-12-10). False when one is running,
    /// or the server isn't online.
    /// </summary>
    public bool Sync(bool asked = false)
    {
        if (Syncing || Status.State != RommState.Online)
        {
            return false;
        }

        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var job = _jobs.Start(SyncKind, "Syncing with your RomM server", "games", cancel.Cancel, asked ? 0 : QuietSyncSeconds);
        var service = Service;
        _ = Task.Run(async () =>
        {
            try
            {
                var outcome = await service.SyncAsync(new JobSink(this, job), cancel.Token).ConfigureAwait(false);
                var library = outcome.Library.Library;
                var times = outcome.Times;
                GD.Print(string.Create(CultureInfo.InvariantCulture,
                    $"RomM: synced {outcome.Catalogue.Roms} games on {outcome.Catalogue.Platforms} platforms ({outcome.Catalogue.Fetched} fetched, {outcome.Catalogue.Removed} removed); library: {library.Added} added, {library.Updated} updated, {library.Removed} removed, {library.Linked} linked. Took {times.Server.TotalSeconds:0.0} s on the server, {times.Waited.TotalSeconds:0.0} s waiting for another library job, {times.Library.TotalSeconds:0.0} s updating the library, {times.Media.TotalSeconds:0.0} s indexing the media of {library.Written.Count} new or changed game(s)."));
                _queue.Post(() =>
                {
                    LastSync = (outcome, DateTime.Now);
                    var changed = library.Added + library.Updated + library.Removed > 0;
                    _jobs.End(job, JobState.Finished, Describe(outcome), linger: asked || changed);
                    Changed?.Invoke();
                    if (library.Added + library.Updated + library.Removed + library.Linked > 0)
                    {
                        RefreshLibrary();
                    }

                    // The sync may have given ROMs art they had none of.
                    Art.Reset();

                    // The catalogue now links the games RomM has, so saves not sent after a game can go (R2).
                    PassSaves();
                });
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() =>
                {
                    _jobs.End(job, JobState.Cancelled, "Sync stopped. It carries on from there next time.");
                    Changed?.Invoke();
                });
            }
            catch (Exception e)
            {
                GD.PrintErr($"RomM: the sync failed: {e.Message}");
                _queue.Post(() =>
                {
                    _jobs.End(job, JobState.Failed, $"The sync failed: {e.Message}");
                    Changed?.Invoke();
                });
            }
            finally
            {
                cancel.Dispose();
            }
        }, cancel.Token);
        return true;
    }

    /// <summary>Whether a pass over the saves, or a retry of those not sent, is running.</summary>
    public bool SyncingSaves => _jobs.Running(SavesKind) is not null;

    /// <summary>
    /// Main thread: linked profiles' saves (R2, A5 RomM "Save sync"). With <paramref name="all"/>, the user's "Sync all
    /// saves": a pass over every game with saves, its card shown at once and kept. Otherwise, after each catalogue sync
    /// (at start-up, and when the server is back), only the games whose saves couldn't be sent after they were played:
    /// a quiet job, its card shown once it has run <see cref="QuietSyncSeconds"/>, and kept when something moved, failed
    /// or changed on both sides. False when one is running, or saves don't sync. Never in a bench (no check runs there).
    /// </summary>
    public bool PassSaves(bool all = false)
    {
        if (SyncingSaves || !_services.Config.Settings.Romm.SyncSaves || _services.Config.Settings.Profiles.List.Count == 0)
        {
            return false;
        }

        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var job = _jobs.Start(SavesKind, all ? "Syncing all saves with your RomM server" : "Sending your saves to RomM", "games", cancel.Cancel, all ? 0 : QuietSyncSeconds);
        var sync = _services.SaveSync;
        _ = Task.Run(async () =>
        {
            try
            {
                var progress = new Progress<JobProgress>(p =>
                {
                    job.SetNote(p.Phase == "looking" ? "Checking each game for saves…" : null);
                    job.Report(p.Done, p.Total);
                });
                var report = all
                    ? await sync.PassAsync(progress, cancel.Token).ConfigureAwait(false)
                    : await sync.SendUnsentAsync(progress, cancel.Token).ConfigureAwait(false);
                _queue.Post(() => _jobs.End(job, report.Problems.Count > 0 ? JobState.Failed : JobState.Finished, DescribeSaves(report),
                    linger: all || report.Problems.Count + report.Conflicts.Count + report.Uploaded + report.Downloaded > 0));
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() => _jobs.End(job, JobState.Cancelled, "Stopped. Saves still sync before and after each game."));
            }
            catch (Exception e)
            {
                // The pass guards each profile, but not its reads before them or the play times after: without this,
                // a failure there would leave the card running until the app quits.
                GD.PrintErr($"RomM: the saves sync failed: {e.Message}");
                _queue.Post(() => _jobs.End(job, JobState.Failed, $"The saves sync failed: {e.Message}"));
            }
            finally
            {
                cancel.Dispose();
            }
        }, cancel.Token);
        return true;
    }

    /// <summary>What a pass over the saves did, for its card.</summary>
    private static string DescribeSaves(SaveSyncReport report)
    {
        var parts = new List<string>();
        if (report.Uploaded + report.Downloaded > 0)
        {
            parts.Add($"{Saves(report.Uploaded)} sent, {Saves(report.Downloaded)} received");
        }

        if (report.Conflicts.Count > 0)
        {
            parts.Add($"{Saves(report.Conflicts.Count)} changed on both sides: you'll be asked before the game's next launch");
        }

        if (report.Problems.Count > 0)
        {
            parts.Add(report.Problems[0] + (report.Problems.Count > 1 ? $" (and {report.Problems.Count - 1} more problems: see the log)" : string.Empty));
        }

        return parts.Count == 0 ? "Saves are up to date." : string.Join(". ", parts) + ".";

        static string Saves(int count) => count == 1 ? "1 save" : $"{count} saves";
    }

    /// <summary>What a sync did, for its card.</summary>
    public static string Describe(RommSyncOutcome outcome)
    {
        ArgumentNullException.ThrowIfNull(outcome);
        var library = outcome.Library.Library;
        var text = library.Added + library.Updated + library.Removed == 0
            ? string.Create(CultureInfo.InvariantCulture, $"Done: no changes. {outcome.Catalogue.Roms:N0} games on the server.")
            : string.Create(CultureInfo.InvariantCulture, $"Done: {library.Added:N0} new, {library.Updated:N0} changed, {library.Removed:N0} removed.");
        var unmapped = outcome.Library.Unmapped.Count;
        return unmapped == 0 ? text
            : text + $" {unmapped} platform{(unmapped == 1 ? "'s" : "s'")} games aren't shown: Settings > Library > RomM > Platforms.";
    }

    /// <summary>Main thread: the catalogue applied again on the thread pool (a platform's system, or a system's show_remote, changed), then the grids.</summary>
    private void Reapply()
    {
        var service = Service;
        var token = _shutdown.Token;
        _ = Task.Run(async () =>
        {
            try
            {
                if (await service.ApplyCatalogueAsync(token).ConfigureAwait(false) is not null)
                {
                    _queue.Post(RefreshLibrary);
                }
            }
            catch (OperationCanceledException)
            {
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: the catalogue couldn't be applied again: {e.Message}");
            }
        }, token);
    }

    /// <summary>
    /// Main thread, for a disconnect once <c>[romm]</c> and the token are removed: the server's games, links and
    /// catalogue go on the thread pool; <paramref name="done"/> gets why that failed, or null.
    /// </summary>
    public void Forget(Action<string?> done)
    {
        var service = Service;
        var token = _shutdown.Token;
        _ = Task.Run(async () =>
        {
            string? failure = null;
            try
            {
                await service.ForgetAsync(token).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                return;
            }
            catch (Exception e)
            {
                failure = e.Message;
                GD.PushError($"RomM: the server's games couldn't be removed: {failure}");
            }

            _queue.Post(() =>
            {
                LastSync = null;
                RefreshLibrary();
                Changed?.Invoke();
                done(failure);
            });
        }, token);
    }

    /// <summary>Main thread: reads the systems again on the thread pool, then raises <see cref="LibraryChanged"/>.</summary>
    private void RefreshLibrary()
    {
        var library = _services.Library;
        var token = _shutdown.Token;
        _ = Task.Run(async () =>
        {
            try
            {
                var systems = await library.GetSystemsAsync(token).ConfigureAwait(false);
                _queue.Post(() => LibraryChanged?.Invoke(systems));
            }
            catch (OperationCanceledException)
            {
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: the systems couldn't be read again: {e.Message}");
            }
        }, token);
    }

    /// <summary>Stops checks and syncs (a sync keeps what it wrote; the next one carries on).</summary>
    public void Dispose()
    {
        _shutdown.Cancel();
        Art.Dispose();
    }

    /// <summary>
    /// Main thread: what a sync waiting for the library waits for. Of the jobs with a card, a scan holds it for its whole
    /// run and a gamelist import while it indexes the media folder; the rest (a media clean-up, a rebuild) have none.
    /// </summary>
    private string WaitingFor() =>
        _jobs.Running(LibraryJobs.ScanKind) is not null ? "Waiting for the scan to finish…"
        : _jobs.Running(LibraryJobs.ImportKind) is not null ? "Waiting for the gamelist import to finish…"
        : "Waiting for the library's other work to finish…";

    /// <summary>
    /// The server's part counts games; after it, the bar stays full and the note says what's left. Notes go through the
    /// main thread, in order, as the jobs list is read there.
    /// </summary>
    private sealed class JobSink(RommLink link, BackgroundJob job) : IProgress<JobProgress>
    {
        public void Report(JobProgress value)
        {
            switch (value.Phase)
            {
                case "waiting":
                    link._queue.Post(() => job.SetNote(link.WaitingFor()));
                    break;
                case "library":
                    link._queue.Post(() => job.SetNote("Updating your library…"));
                    break;
                case "files":
                    link._queue.Post(() => job.SetNote("Listing the files of games with several files…"));
                    job.Report(value.Done, value.Total);
                    break;
                default:
                    job.Report(value.Done, value.Total);
                    break;
            }
        }
    }

    /// <summary>RomM's log in Godot's output. Its messages never hold the token, which goes in a header.</summary>
    private sealed class RommLog : ILog
    {
        public static RommLog Instance { get; } = new();

        public void Write(LogLevel level, string message) =>
            GD.Print(message.StartsWith("RomM:", StringComparison.Ordinal) ? message : $"RomM: {level}: {message}");
    }
}
