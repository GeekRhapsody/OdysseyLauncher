using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.App.Ui;
using Launcher.Core.Diagnostics;
using Launcher.Core.Config;
using Launcher.Core.Importing;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// The library's long operations (M7): rescans (the grid's F5 and the settings screen) and "scrape all missing",
/// each a <see cref="BackgroundJob"/> the HUD and the settings screen show, bound to the library's progress and the
/// scrape service's M4 events, and cancellable. Neither blocks navigation. It also owns the scrape service: built on
/// first use (off the main thread: it reads secrets.toml), and replaced when credentials or scraping settings change,
/// once no scrape is using it. The local copy of LaunchBox's database outlives the services, which share it, and its
/// updates are a job of their own, whatever starts them (a scrape's first use, the weekly check, "Update now").
/// </summary>
public sealed class LibraryJobs : IDisposable
{
    public const string ScanKind = "scan";
    public const string ScrapeKind = "scrape";

    /// <summary>One game's scrape (M7), which can run beside a batch: the service puts single games first.</summary>
    public const string GameScrapeKind = "scrape-game";

    /// <summary>A system's gamelist.xml being imported (2026-10-04).</summary>
    public const string ImportKind = "import";

    /// <summary>LaunchBox's database being downloaded and indexed (2026-11-01).</summary>
    public const string LaunchBoxKind = "launchbox";

    /// <summary>The emulators' own saves being copied into the first profile (2026-12-03, A5 Profiles).</summary>
    public const string SavesKind = "saves";

    /// <summary>Ludusavi's manifest of PC games' save locations being downloaded and indexed (A5 Profiles, "PC games").</summary>
    public const string SaveManifestKind = "ludusavi";

    private readonly AppServices _services;
    private readonly MainThreadQueue _queue;
    private readonly CancellationTokenSource _shutdown = new();
    private readonly object _scraperLock = new();
    private ScrapeService? _scraper;
    private bool _scraperStale;
    private GamelistImportService? _gamelists;
    private readonly Lazy<LaunchBoxDatabase> _launchBox;
    private BackgroundJob? _launchBoxJob;

    public LibraryJobs(AppServices services, MainThreadQueue queue)
    {
        _services = services;
        _queue = queue;
        Jobs = new BackgroundJobs(queue);
        _launchBox = new Lazy<LaunchBoxDatabase>(() =>
        {
            var database = new LaunchBoxDatabase(System.IO.Path.Combine(services.Paths.CacheDir, "launchbox"), null, TimeProvider.System, null, GodotLog.Instance);
            database.UpdateStarted += LaunchBoxStarted;
            database.UpdateProgress += LaunchBoxProgressed;
            database.UpdateEnded += LaunchBoxEnded;
            return database;
        }, LazyThreadSafetyMode.ExecutionAndPublication);
    }

    /// <summary>
    /// The local copy of LaunchBox's database, made on first use (not at boot: it makes an HttpClient). Its members do
    /// file I/O: thread pool only.
    /// </summary>
    public LaunchBoxDatabase LaunchBox => _launchBox.Value;

    public BackgroundJobs Jobs { get; }

    /// <summary>Main thread: a scan ended, with the systems as they now are, or why it failed (null systems).</summary>
    public event Action<IReadOnlyList<SystemSummary>?, string?>? ScanCompleted;

    public bool Scanning => Jobs.Running(ScanKind) is not null;

    /// <summary>The media folders the running scan indexes; null when none is running. Main thread.</summary>
    public RescanMedia? ScanningMedia => Scanning ? _scanMedia : null;

    private RescanMedia _scanMedia;

    /// <summary>A batch is running (scrape all missing, or a system).</summary>
    public bool Scraping => Jobs.Running(ScrapeKind) is not null;

    /// <summary>A gamelist is being imported.</summary>
    public bool Importing => Jobs.Running(ImportKind) is not null;

    /// <summary>
    /// What's running that writes to or indexes the media folder, for "wait for … to finish" (moving the folder waits for
    /// it); null when nothing is. Main thread.
    /// </summary>
    public string? UsingMedia => Scanning ? "the scan" : AnyScraping ? "scraping" : Importing ? "the gamelist import" : null;

    /// <summary>Main thread: these games' scraped data or user edits changed (a scrape, a clear), for the grid's titles.</summary>
    public event Action<IReadOnlyList<GameKey>>? GamesUpdated;

    /// <summary>Main thread: a game was deleted (its files are gone and it left the library), with the systems as they now are.</summary>
    public event Action<GameKey, IReadOnlyList<SystemSummary>>? GameDeleted;

    // ---- Browser games -------------------------------------------------------------------------------

    /// <summary>What a web page says of its game, for adding it (A5 "Browser games"); null when it couldn't be read. Thread pool.</summary>
    public Task<WebPage?> ReadWebPageAsync(Uri address, CancellationToken cancellationToken) => Scraper().ReadWebPageAsync(address, cancellationToken);

    /// <summary>
    /// Scrapes a browser game just added, from its page, once the scan that brings it into the library has ended.
    /// Main thread, before that scan is started.
    /// </summary>
    public void ScrapeOnceScanned(GameKey game, string title)
    {
        void Scanned(IReadOnlyList<SystemSummary>? systems, string? failure)
        {
            ScanCompleted -= Scanned;
            if (systems is not null)
            {
                ScrapeGame(game, title);
            }
        }

        ScanCompleted += Scanned;
    }

    // ---- Scans ---------------------------------------------------------------------------------------

    /// <summary>
    /// Rescans the given systems (null: every one) in the background, indexing the media folders <paramref name="media"/>
    /// says. Main thread; false if a scan is running.
    /// </summary>
    public bool Scan(IReadOnlyList<string>? systemIds, RescanMedia media)
    {
        if (Scanning)
        {
            return false;
        }

        _scanMedia = media;
        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var title = systemIds is { Count: 1 } ? $"Scanning {SystemName(systemIds[0])}"
            : media == RescanMedia.All ? "Scanning your ROM and media folders" : "Scanning your ROM folders";
        var job = Jobs.Start(ScanKind, title, "systems", cancel.Cancel);
        var library = _services.Library;
        var progress = new JobProgressSink(job);
        _ = Task.Run(async () =>
        {
            try
            {
                ScanSummary total;
                if (systemIds is null)
                {
                    total = await library.RescanAsync(null, media, progress, cancel.Token).ConfigureAwait(false);
                }
                else
                {
                    var systems = new List<SystemScanSummary>();
                    for (var i = 0; i < systemIds.Count; i++)
                    {
                        job.Report(i, systemIds.Count);
                        job.SetNote($"Scanning {SystemName(systemIds[i])}");
                        var summary = await library.RescanAsync(systemIds[i], media, null, cancel.Token).ConfigureAwait(false);
                        systems.AddRange(summary.Systems);
                    }

                    job.Report(systemIds.Count, systemIds.Count);
                    total = new ScanSummary(systems, [], TimeSpan.Zero);
                }

                var shown = await library.GetSystemsAsync(cancel.Token).ConfigureAwait(false);
                GD.Print($"Scan: {total.Added} game(s) added, {total.Removed} removed.");

                var outcome = total.Added + total.Removed == 0
                    ? "Done: no new or removed games."
                    : string.Create(CultureInfo.InvariantCulture, $"Done: {total.Added:N0} new game{(total.Added == 1 ? string.Empty : "s")}, {total.Removed:N0} removed.");
                _queue.Post(() =>
                {
                    Jobs.End(job, JobState.Finished, outcome);
                    ScanCompleted?.Invoke(shown, null);
                });
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() =>
                {
                    Jobs.End(job, JobState.Cancelled, "Scan stopped. Systems already scanned keep their changes.");
                    ScanCompleted?.Invoke(null, null);
                });
            }
            catch (Exception e)
            {
                _queue.Post(() =>
                {
                    Jobs.End(job, JobState.Failed, $"The scan failed: {e.Message}");
                    ScanCompleted?.Invoke(null, $"The scan failed: {e.Message}");
                });
            }
            finally
            {
                cancel.Dispose();
            }
        }, cancel.Token);
        return true;
    }

    // ---- Gamelist import ------------------------------------------------------------------------------

    /// <summary>
    /// The gamelist import (2026-10-04), made on first use. Main thread only: it takes the app's derivative service,
    /// which is made on first use too.
    /// </summary>
    public GamelistImportService Gamelists => _gamelists ??= new GamelistImportService(_services.Library, _services.Paths, _services.Derivatives);

    /// <summary>
    /// Imports a planned gamelist in the background: titles, metadata, favourites and matches at once (the grid reads
    /// its titles again), then the media copied one file at a time, on the progress card, cancellable. Main thread;
    /// false if an import is running.
    /// </summary>
    public bool ImportGamelist(GamelistPlan plan)
    {
        if (Importing)
        {
            return false;
        }

        var service = Gamelists;
        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var job = Jobs.Start(ImportKind, $"Importing {SystemName(plan.SystemId)}", "files", cancel.Cancel);
        var progress = new JobProgressSink(job);
        _ = Task.Run(async () =>
        {
            try
            {
                var result = await service.ImportAsync(plan, progress, keys => _queue.Post(() => GamesUpdated?.Invoke(keys)), cancel.Token).ConfigureAwait(false);
                GD.Print(string.Create(CultureInfo.InvariantCulture,
                    $"Gamelist: {plan.SystemId} from {plan.File}: {result.MetadataGames} game(s) given metadata, {result.Favourites} favourite(s), {result.Matches} match(es), {result.CopiedTotal} file(s) copied, {result.AlreadyThere} already there, {result.Missing} missing, {result.Unreadable} unreadable."));
                _queue.Post(() => Jobs.End(job, JobState.Finished, ImportOutcome(result)));
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() => Jobs.End(job, JobState.Cancelled, "Import stopped. What was copied stays: import again to finish."));
            }
            catch (Exception e)
            {
                _queue.Post(() => Jobs.End(job, JobState.Failed, $"The import failed: {e.Message}"));
            }
            finally
            {
                cancel.Dispose();
            }
        }, cancel.Token);
        return true;
    }

    /// <summary>
    /// Copies each system's saves from its emulator's own folders into <paramref name="profile"/>'s (the first profile,
    /// which nothing else would give them to, or one whose saves are managed again: P5), in the background, cancellable. Main thread.
    /// </summary>
    public void CopySavesInto(Profile profile)
    {
        var library = _services.Library;
        var paths = (_services.Paths.DataDir, System.Environment.GetFolderPath(System.Environment.SpecialFolder.ApplicationData),
            System.Environment.GetFolderPath(System.Environment.SpecialFolder.UserProfile));
        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var job = Jobs.Start(SavesKind, $"Copying saves into {profile.Name}'s profile", "systems", cancel.Cancel);
        var progress = new JobProgressSink(job);
        _ = Task.Run(async () =>
        {
            try
            {
                var result = await ExistingSaves.CopyIntoAsync(library, profile, paths, progress, cancel.Token).ConfigureAwait(false);
                foreach (var problem in result.Problems)
                {
                    GD.PushWarning($"Profiles: a system's saves couldn't be copied. {problem}");
                }

                var outcome = string.Create(CultureInfo.InvariantCulture, $"Done: {result.Copied:N0} save file{(result.Copied == 1 ? string.Empty : "s")} copied");
                _queue.Post(() => Jobs.End(job, result.Problems.Count == 0 ? JobState.Finished : JobState.Failed,
                    result.Problems.Count == 0 ? outcome + "." : $"{outcome}; {result.Problems.Count} system(s) couldn't be: {string.Join("; ", result.Problems)}"));
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() => Jobs.End(job, JobState.Cancelled, "Stopped. What was copied stays, and the originals are where they were."));
            }
            catch (Exception e)
            {
                GD.PushError($"Profiles: copying the saves failed: {e}");
                _queue.Post(() => Jobs.End(job, JobState.Failed, $"Copying the saves failed: {e.Message}. The originals are where they were."));
            }
            finally
            {
                cancel.Dispose();
            }
        }, cancel.Token);
    }

    /// <summary>
    /// Checks Ludusavi's manifest for a newer copy now, downloading and indexing it if there is one, on a job card.
    /// Main thread; false if it's already being updated.
    /// </summary>
    public bool UpdateSaveManifest()
    {
        if (Jobs.Running(SaveManifestKind) is not null)
        {
            return false;
        }

        var manifest = _services.SaveManifest;
        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var job = Jobs.Start(SaveManifestKind, "Updating Ludusavi's list of save locations", "MB", cancel.Cancel);
        var progress = new JobProgressSink(job);
        _ = Task.Run(async () =>
        {
            try
            {
                var changed = await manifest.UpdateAsync(force: true, progress, cancel.Token).ConfigureAwait(false);
                var games = changed ? manifest.Info?.Games ?? 0 : 0;
                _queue.Post(() => Jobs.End(job, JobState.Finished, changed
                    ? string.Create(CultureInfo.InvariantCulture, $"Done: {games:N0} PC games' save locations.")
                    : "It's up to date."));
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() => Jobs.End(job, JobState.Cancelled, "Stopped. The copy there was is kept."));
            }
            catch (ProviderException e)
            {
                GD.PushWarning($"Profiles: {e.Message}");
                _queue.Post(() => Jobs.End(job, JobState.Failed, e.Message));
            }
            finally
            {
                cancel.Dispose();
            }
        }, cancel.Token);
        return true;
    }

    private static string ImportOutcome(GamelistImportResult result)
    {
        var text = string.Create(CultureInfo.InvariantCulture,
            $"Done: {result.MetadataGames:N0} game{(result.MetadataGames == 1 ? string.Empty : "s")} given metadata, {result.CopiedTotal:N0} file{(result.CopiedTotal == 1 ? string.Empty : "s")} copied");
        var skipped = result.Missing + result.Unreadable;
        return skipped == 0 ? text + "." : string.Create(CultureInfo.InvariantCulture, $"{text}; {skipped:N0} missing or unreadable.");
    }

    // ---- Scraping ------------------------------------------------------------------------------------

    /// <summary>
    /// What "scrape all missing" would take on, and each provider's state, for the question asked before it starts.
    /// Thread pool (builds the service on first use).
    /// </summary>
    public async Task<(MissingSummary Missing, IReadOnlyList<ProviderStatus> Providers)> PreviewMissingAsync(CancellationToken cancellationToken)
    {
        var scraper = Scraper();
        var missing = await scraper.CountMissingAsync(cancellationToken).ConfigureAwait(false);
        return (missing, scraper.GetProviders());
    }

    /// <summary>Starts "scrape all missing" in the background. Main thread; false if a batch is running.</summary>
    public bool ScrapeMissing() => RunBatch("missing", "Scraping missing metadata", (scraper, token) => scraper.ScrapeAllMissingAsync(token));

    /// <summary>
    /// A RomM game just downloaded (A5 RomM, "Art on demand"): its art and metadata from RomM alone, into the media
    /// folder, ahead of any batch; then the art fetched to show it goes, unless the scrape failed, so it still shows.
    /// In the background without a card, as the game is launched meanwhile. Main thread.
    /// </summary>
    public void SaveRommArt(GameKey game, RommArtCache art)
    {
        var token = _shutdown.Token;
        _ = Task.Run(async () =>
        {
            try
            {
                var result = await Scraper().ScrapeRommGameAsync(game, token).ConfigureAwait(false);
                if (result.Done > 0 && result.Failed == 0)
                {
                    await art.ForgetAsync(game, token).ConfigureAwait(false);
                }

                GD.Print($"RomM: {game.SystemId}/{game.PathKey} downloaded, its art saved to the media folder: {result.Done} done, {result.Failed} failed.");
            }
            catch (OperationCanceledException)
            {
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: {game.SystemId}/{game.PathKey}'s art couldn't be saved to the media folder: {e}");
            }
        }, token);
    }

    /// <summary>
    /// Starts scraping a system's games in the background (the system options panel, M7): every one, or those
    /// <paramref name="filter"/> picks (2026-10-04). Main thread; false if a batch is running.
    /// </summary>
    public bool ScrapeSystem(string systemId, SystemScrapeFilter filter = SystemScrapeFilter.All)
    {
        var name = SystemName(systemId);
        var title = filter switch
        {
            SystemScrapeFilter.NoCover => $"Scraping {name}: games without a front cover",
            SystemScrapeFilter.NoScreenshot => $"Scraping {name}: games without a screenshot",
            SystemScrapeFilter.NotRecent => $"Scraping {name}: games not scraped recently",
            _ => $"Scraping {name}",
        };
        return RunBatch("system", title, (scraper, token) => scraper.ScrapeSystemAsync(systemId, filter, token));
    }

    /// <summary>
    /// Manual matching: every provider's results for <paramref name="term"/> (null: the game's own title), with each
    /// one's current match. Thread pool (builds the service on first use).
    /// </summary>
    public async Task<MatchSearch?> SearchMatchesAsync(GameKey game, string? term, CancellationToken cancellationToken)
    {
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, _shutdown.Token);
        return await Scraper().SearchMatchesAsync(game, term, cancel.Token).ConfigureAwait(false);
    }

    /// <summary>
    /// Manual matching: a search hit's cover, small (PNG, JPEG or WebP bytes), or null when it has none. Thread pool;
    /// throws <see cref="ProviderException"/> when the download failed.
    /// </summary>
    public async Task<byte[]?> GetMatchCoverAsync(MatchCover cover, CancellationToken cancellationToken)
    {
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, _shutdown.Token);
        return await Scraper().GetMatchCoverAsync(cover, cancel.Token).ConfigureAwait(false);
    }

    /// <summary>
    /// The art chooser: the images a chosen provider's game has of each wanted kind, when it has several. Thread pool;
    /// throws <see cref="ProviderException"/> when they couldn't be fetched.
    /// </summary>
    public async Task<ArtChoices> GetArtChoicesAsync(string provider, string providerGameId, CancellationToken cancellationToken)
    {
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, _shutdown.Token);
        return await Scraper().GetArtChoicesAsync(provider, providerGameId, cancel.Token).ConfigureAwait(false);
    }

    /// <summary>The art chooser: a choice's thumbnail (PNG, JPEG or WebP bytes), or null. Thread pool; throws <see cref="ProviderException"/> when the download failed.</summary>
    public async Task<byte[]?> GetArtThumbAsync(ArtChoice choice, CancellationToken cancellationToken)
    {
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, _shutdown.Token);
        return await Scraper().GetArtThumbAsync(choice, cancel.Token).ConfigureAwait(false);
    }

    /// <summary>
    /// Scrapes one game in the background (the game options panel, M7), ahead of any batch. Main thread; false if that
    /// game is being scraped already. <paramref name="done"/> gets the outcome, on the main thread. With
    /// <paramref name="match"/> (the match panel's choice: a provider and its game's id), that game comes first, and
    /// <paramref name="art"/> (the art chooser's picks, that game's images) replace the game's files of their kinds.
    /// </summary>
    public bool ScrapeGame(GameKey game, string title, Action<string>? done = null, (string Provider, string Id)? match = null,
        IReadOnlyList<ArtChoice>? art = null)
    {
        var jobTitle = $"Scraping {title}";
        foreach (var running in Jobs.Jobs)
        {
            if (running.Kind == GameScrapeKind && running.State == JobState.Running && running.Title == jobTitle)
            {
                return false;
            }
        }

        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var job = Jobs.Start(GameScrapeKind, jobTitle, "games", cancel.Cancel);
        job.Report(0, 1);
        var library = _services.Library;
        _ = Task.Run(async () =>
        {
            var scraper = Scraper();
            void Noticed(object? sender, ProviderNoticeEventArgs e) => job.SetNote(e.Notice.Message);
            scraper.ProviderNotice += Noticed;
            try
            {
                var result = match is { } chosen
                    ? await scraper.ScrapeGameWithMatchAsync(game, chosen.Provider, chosen.Id, art ?? [], cancel.Token).ConfigureAwait(false)
                    : await scraper.ScrapeGameAsync(game, cancel.Token).ConfigureAwait(false);
                var details = await library.GetGameAsync(game, CancellationToken.None).ConfigureAwait(false);
                string outcome;
                JobState state;
                if (result.Cancelled)
                {
                    (outcome, state) = ("Scraping stopped.", JobState.Cancelled);
                }
                else if (result.Total == 0)
                {
                    (outcome, state) = (NothingQueued(result), JobState.Failed);
                }
                else
                {
                    job.Report(1, 1, result.Failed);
                    outcome = details?.Scrape switch
                    {
                        { Status: "ok" or "partial" } s => $"Found by {string.Join(" and ", s.Providers.Select(ScrapingPage.NameOf))}{(s.Status == "partial" ? ", though a provider failed" : string.Empty)}.",
                        { Status: "not_found" } when match is not null => "The game you chose wasn't there any more. Search again.",
                        { Status: "not_found" } when _services.Config.FindSystem(game.SystemId) is { WebPage: true } =>
                            "Its web page isn't there: check the address in its shortcut.",
                        { Status: "not_found" } => "No provider found it. Edit its title to match the game's name, then scrape it again.",
                        _ => "Scraping failed: a provider couldn't be reached.",
                    };
                    state = details?.Scrape?.Status is "ok" or "partial" ? JobState.Finished : JobState.Failed;
                }

                _queue.Post(() =>
                {
                    Jobs.End(job, state, outcome);
                    GamesUpdated?.Invoke([game]);
                    done?.Invoke(outcome);
                });
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() => Jobs.End(job, JobState.Cancelled, "Scraping stopped."));
            }
            catch (Exception e)
            {
                _queue.Post(() =>
                {
                    Jobs.End(job, JobState.Failed, $"Scraping failed: {e.Message}");
                    done?.Invoke($"Scraping failed: {e.Message}");
                });
            }
            finally
            {
                scraper.ProviderNotice -= Noticed;
                cancel.Dispose();
                _queue.Post(RetireStaleScraper);
            }
        }, cancel.Token);
        return true;
    }

    /// <summary>What "scrape this system" would take on, and each provider's state. Thread pool.</summary>
    public async Task<(SystemScrapeCount Count, IReadOnlyList<ProviderStatus> Providers)> PreviewSystemAsync(string systemId, CancellationToken cancellationToken)
    {
        var scraper = Scraper();
        var count = await scraper.CountSystemAsync(systemId, cancellationToken).ConfigureAwait(false);
        return (count, scraper.GetProviders(systemId));
    }

    /// <summary>
    /// Clears a game's metadata (M4's clear: scraped data, every image including the user's own, its model, and the
    /// user's edits). Thread pool; the grid hears about it through <see cref="GamesUpdated"/> and the library's
    /// MediaChanged.
    /// </summary>
    public async Task<ClearResult> ClearGameAsync(GameKey game, CancellationToken cancellationToken)
    {
        var result = await Scraper().ClearGameAsync(game, cancellationToken).ConfigureAwait(false);
        _queue.Post(() => GamesUpdated?.Invoke([game]));
        return result;
    }

    /// <summary>Main thread: a game's title or metadata was edited, so the grid shows it.</summary>
    public void GameEdited(GameKey game) => GamesUpdated?.Invoke([game]);

    /// <summary>What deleting a game would delete (its file, and a playlist's files), for the question asked first. Thread pool.</summary>
    public Task<GameDeletePlan?> PlanDeleteAsync(GameKey game, CancellationToken cancellationToken) =>
        _services.Library.PlanDeleteAsync(game, cancellationToken);

    /// <summary>
    /// Deletes a game's files as planned and takes it out of the library. Thread pool; the grid hears about it through
    /// <see cref="GameDeleted"/>.
    /// </summary>
    public async Task<GameDeleteResult> DeleteGameAsync(GameDeletePlan plan, CancellationToken cancellationToken)
    {
        var result = await _services.Library.DeleteGameAsync(plan, cancellationToken).ConfigureAwait(false);
        GD.Print(string.Create(CultureInfo.InvariantCulture,
            $"Delete: {plan.Game.SystemId}/{plan.Game.PathKey}: {(result.Deleted ? "deleted" : "not deleted")}, {result.FilesDeleted} of {plan.Files.Count} file(s), {result.Failed.Count} failed."));
        if (result.Deleted)
        {
            var systems = await _services.Library.GetSystemsAsync(cancellationToken).ConfigureAwait(false);
            _queue.Post(() => GameDeleted?.Invoke(plan.Game, systems));
        }

        return result;
    }

    /// <summary>Why a scrape took on no game: no provider has credentials, or the first provider's reason.</summary>
    private static string NothingQueued(ScrapeBatchResult result, string otherwise = "No provider could look it up.")
    {
        if (result.Notices.Count == 0)
        {
            return otherwise;
        }

        return result.Notices.All(n => n.State == ProviderState.MissingCredentials)
            ? "None of your providers has its credentials yet: add them in Settings > Scraping."
            : result.Notices[0].Message;
    }

    /// <summary>A batch (all missing, or a system) as a job bound to the service's events. Main thread; false if one is running.</summary>
    private bool RunBatch(string batchKind, string title, Func<ScrapeService, CancellationToken, Task<ScrapeBatchResult>> run)
    {
        if (Scraping)
        {
            return false;
        }

        var cancel = CancellationTokenSource.CreateLinkedTokenSource(_shutdown.Token);
        var job = Jobs.Start(ScrapeKind, title, "games", cancel.Cancel);
        _ = Task.Run(async () =>
        {
            var scraper = Scraper();
            long batch = -1;
            void Started(object? sender, ScrapeBatchEventArgs e)
            {
                if (e.Result.Kind == batchKind)
                {
                    Interlocked.CompareExchange(ref batch, e.Result.BatchId, -1);
                }
            }

            void Progressed(object? sender, ScrapeProgressEventArgs e)
            {
                if (e.BatchId == Interlocked.Read(ref batch))
                {
                    job.Report(e.Done, e.Total, e.Failed);
                }
            }

            // Each game as it's done, so its title in the grid follows (its media follow the library's MediaChanged).
            void Scraped(object? sender, ScrapeGameEventArgs e)
            {
                if (e.BatchId == Interlocked.Read(ref batch))
                {
                    var game = e.Result.Game;
                    _queue.Post(() => GamesUpdated?.Invoke([game]));
                }
            }

            void Noticed(object? sender, ProviderNoticeEventArgs e) => job.SetNote(e.Notice.Message);

            scraper.BatchStarted += Started;
            scraper.Progress += Progressed;
            scraper.GameScraped += Scraped;
            scraper.ProviderNotice += Noticed;
            try
            {
                var result = await run(scraper, cancel.Token).ConfigureAwait(false);
                var state = result.Cancelled || result.Paused ? JobState.Cancelled : JobState.Finished;
                var outcome = result.Cancelled
                    ? string.Create(CultureInfo.InvariantCulture, $"Scraping stopped after {result.Done:N0} of {result.Total:N0} games.")
                    : result.Total == 0
                        ? NothingQueued(result, "Nothing needed scraping.")
                        : string.Create(CultureInfo.InvariantCulture, $"Done: {result.Done - result.Failed:N0} of {result.Total:N0} games scraped{(result.Failed > 0 ? $", {result.Failed:N0} failed" : string.Empty)}.");
                _queue.Post(() => Jobs.End(job, state, outcome));
            }
            catch (OperationCanceledException)
            {
                _queue.Post(() => Jobs.End(job, JobState.Cancelled, "Scraping stopped."));
            }
            catch (Exception e)
            {
                _queue.Post(() => Jobs.End(job, JobState.Failed, $"Scraping failed: {e.Message}"));
            }
            finally
            {
                scraper.BatchStarted -= Started;
                scraper.Progress -= Progressed;
                scraper.GameScraped -= Scraped;
                scraper.ProviderNotice -= Noticed;
                cancel.Dispose();
                _queue.Post(RetireStaleScraper);
            }
        }, cancel.Token);
        return true;
    }

    /// <summary>
    /// The settings screen's "test connection", with the credentials as they are in secrets.toml now: a service of
    /// its own, so a refusal doesn't rest the provider for real scrapes, and edits are always tested. Thread pool.
    /// </summary>
    public async Task<ConnectionTestResult> TestConnectionAsync(string providerId, CancellationToken cancellationToken)
    {
        using var service = Build();
        return await service.TestConnectionAsync(providerId, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>Each provider's state, for the settings screen. Thread pool.</summary>
    public IReadOnlyList<ProviderStatus> Providers() => Scraper().GetProviders();

    // ---- LaunchBox's database -------------------------------------------------------------------------

    /// <summary>
    /// Settings' "Update now": downloads LaunchBox's database when LaunchBox has a newer one than the copy (or there's
    /// none). The job card shows it and how it ended. Main thread; false if an update is already running.
    /// </summary>
    public bool UpdateLaunchBox()
    {
        if (Jobs.Running(LaunchBoxKind) is not null)
        {
            return false;
        }

        var database = LaunchBox;
        var shutdown = _shutdown.Token;
        _ = Task.Run(async () =>
        {
            try
            {
                await database.UpdateAsync(force: true, shutdown).ConfigureAwait(false);
            }
            catch (Exception e) when (e is ProviderException or OperationCanceledException)
            {
                // The job card says how it ended (LaunchBoxEnded).
            }
        });
        return true;
    }

    private void LaunchBoxStarted(object? sender, EventArgs e) => _queue.Post(() =>
    {
        _launchBoxJob = Jobs.Start(LaunchBoxKind, "Updating LaunchBox's database", "MB", LaunchBox.CancelUpdate);
        _launchBoxJob.SetNote("Asking LaunchBox for a newer copy");
    });

    /// <summary>Worker thread: straight into the job, once the main thread has started it.</summary>
    private void LaunchBoxProgressed(object? sender, LaunchBoxProgressEventArgs e)
    {
        if (Volatile.Read(ref _launchBoxJob) is { State: JobState.Running } job)
        {
            job.SetNote(e.Progress.Phase == "Indexing" ? "Indexing it, for lookups without the network" : "Downloading it (about 110 MB, once a week at most)");
            job.Report(e.Progress.Done, e.Progress.Total);
        }
    }

    private void LaunchBoxEnded(object? sender, LaunchBoxUpdateEndedEventArgs e) => _queue.Post(() =>
    {
        if (_launchBoxJob is not { } job)
        {
            return;
        }

        _launchBoxJob = null;
        if (e.Cancelled)
        {
            Jobs.End(job, JobState.Cancelled, "Stopped. LaunchBox keeps the copy it had, if any.");
        }
        else if (e.Error is { } error)
        {
            Jobs.End(job, JobState.Failed, error);
        }
        else
        {
            Jobs.End(job, JobState.Finished, e.Outcome == LaunchBoxUpdateOutcome.Updated ? "Done: LaunchBox's database is ready." : "LaunchBox's database is up to date.");
        }
    });

    /// <summary>
    /// Main thread: credentials or scraping settings changed, so the next scrape needs a new service. One a scrape is
    /// using carries on and is replaced when that scrape ends.
    /// </summary>
    public void ScraperChanged()
    {
        lock (_scraperLock)
        {
            _scraperStale = true;
        }

        if (!AnyScraping)
        {
            RetireStaleScraper();
        }
    }

    private bool AnyScraping => Scraping || Jobs.Running(GameScrapeKind) is not null;

    private void RetireStaleScraper()
    {
        if (AnyScraping)
        {
            return;
        }

        ScrapeService? old;
        lock (_scraperLock)
        {
            if (!_scraperStale)
            {
                return;
            }

            old = _scraper;
            _scraper = null;
            _scraperStale = false;
        }

        // Disposing waits for the queue to stop: never on the main thread.
        if (old is not null)
        {
            _ = Task.Run(old.Dispose);
        }
    }

    /// <summary>The scrape service, built on first use. Thread pool only: it reads secrets.toml.</summary>
    private ScrapeService Scraper()
    {
        lock (_scraperLock)
        {
            return _scraper ??= Build();
        }
    }

    private ScrapeService Build()
    {
        var accounts = ProviderAccounts.Load(_services.Paths.ConfigDir, builtIn: ProviderAccounts.BuiltIn);
        foreach (var diagnostic in accounts.Diagnostics)
        {
            GD.Print(diagnostic.ToString());
        }

        return new ScrapeService(new ScrapeServiceOptions
        {
            Library = _services.Library,
            Paths = _services.Paths,
            Accounts = accounts.Accounts,
            Log = GodotLog.Instance,
            ImageDecoder = AppServices.CreateImageDecoder(),
            SkipDerivatives = true,
            SaveResponses = _services.SaveResponses,
            LaunchBox = LaunchBox,
        });
    }

    private string SystemName(string id) => _services.Config.FindSystem(id)?.Name ?? id;

    public void Dispose()
    {
        _shutdown.Cancel();
        ScrapeService? scraper;
        lock (_scraperLock)
        {
            scraper = _scraper;
            _scraper = null;
        }

        scraper?.Dispose();
        if (_launchBox.IsValueCreated)
        {
            var database = _launchBox.Value;
            database.UpdateStarted -= LaunchBoxStarted;
            database.UpdateProgress -= LaunchBoxProgressed;
            database.UpdateEnded -= LaunchBoxEnded;
            database.Dispose();
        }
    }

    /// <summary>The library's scan progress, straight into the job (Progress&lt;T&gt; would post through Godot's context, unbudgeted).</summary>
    private sealed class JobProgressSink(BackgroundJob job) : IProgress<JobProgress>
    {
        public void Report(JobProgress value)
        {
            if (value.Current is { } current)
            {
                job.SetNote($"Scanning {current}");
                return;
            }

            job.Report(value.Done, value.Total);
        }
    }

    /// <summary>The scrape service's log, in Godot's output (the service redacts it first).</summary>
    private sealed class GodotLog : ILog
    {
        public static GodotLog Instance { get; } = new();

        public void Write(LogLevel level, string message) => GD.Print($"Scrape: {level}: {message}");
    }
}
