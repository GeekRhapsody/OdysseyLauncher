using System.Globalization;
using Launcher.Core.Config;
using Launcher.Core.Launching.Controllers;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Romm;
using Launcher.Core.Scanning;

namespace Launcher.Core.Launching;

public enum LaunchStatus
{
    /// <summary>The game ran and ended (<see cref="LaunchService.Exited"/>).</summary>
    Exited,

    /// <summary>The game didn't run (<see cref="LaunchService.Failed"/>).</summary>
    Failed,
}

public enum LaunchFailure
{
    None,

    /// <summary>No usable emulator profile: unknown system or emulator, or a template problem.</summary>
    Config,

    /// <summary>The ROM, executable, core, working folder or the profile's save root doesn't exist.</summary>
    MissingFile,

    /// <summary>The OS refused to start the executable.</summary>
    StartRefused,

    /// <summary>It started, then exited with a non-zero code within <see cref="LaunchService.QuickExitThreshold"/>.</summary>
    QuickExit,

    /// <summary>The program that runs it (Steam) never started it.</summary>
    NotStarted,

    /// <summary>A PC game's saves couldn't be put in place for the profile (A5 Profiles); nothing was lost.</summary>
    Saves,
}

/// <summary>The result of one <see cref="LaunchService.LaunchAsync"/>.</summary>
/// <param name="Reason">For a failure: what went wrong, written for the user.</param>
/// <param name="HistoryError">Set if the play session couldn't be recorded. The game still ran.</param>
public sealed record LaunchOutcome(
    GameKey Game,
    LaunchStatus Status,
    LaunchFailure Failure,
    string? Reason,
    LaunchPlan? Plan,
    int? ExitCode,
    TimeSpan Duration,
    bool Terminated,
    string? HistoryError)
{
    /// <summary>Set if the emulator's own config couldn't be put back after the game (A5 Profiles). The game still ran.</summary>
    public string? SavesProblem { get; init; }
}

/// <param name="saveFolder">The current profile's folder the game's saves go in (A5 Profiles); null when they're the emulator's own.</param>
public sealed class LaunchStartingEventArgs(
    GameDetails game, LaunchPlan plan, ControllerSetup? controllers = null, string? controllerError = null, string? saveFolder = null)
    : EventArgs
{
    public string? SaveFolder { get; } = saveFolder;

    /// <summary>Why the game's saves are shared between profiles this launch, for the log (a PC game's rule, or a player whose saves aren't managed); null when they aren't, or there are no profiles.</summary>
    public string? SavesShared { get; init; }

    /// <summary>The name of the profile playing (A5 Profiles), for the log; null with no profiles.</summary>
    public string? Player { get; init; }

    public GameDetails Game { get; } = game;

    public LaunchPlan Plan { get; } = plan;

    /// <summary>The pads set up in the emulator's config for this launch (<c>auto_configure_controllers</c>), or null.</summary>
    public ControllerSetup? Controllers { get; } = controllers;

    /// <summary>Why the pads couldn't be set up (the game is launched anyway), or null.</summary>
    public string? ControllerError { get; } = controllerError;

    /// <summary>Why the game starts without the shader chosen for it, or null.</summary>
    public string? ShaderError { get; init; }

    /// <summary>Whose RetroAchievements account the emulator plays with, for the log, or that achievements are off; null when it's left alone.</summary>
    public string? Achievements { get; init; }

    /// <summary>Why the player couldn't be signed in to RetroAchievements (the game is launched anyway), or null.</summary>
    public string? AchievementsError { get; init; }
}

public sealed class LaunchRunningEventArgs(GameDetails game, LaunchPlan plan, int processId) : EventArgs
{
    public GameDetails Game { get; } = game;

    public LaunchPlan Plan { get; } = plan;

    /// <summary>The process the runner started, for <see cref="IWindowFocus.BeforeLaunch"/>.</summary>
    public int ProcessId { get; } = processId;

    /// <summary>From <see cref="LaunchService.LaunchAsync(GameDetails, string?, IReadOnlyList{Gamepad}?, Profile?, SyncedSave?, CancellationToken)"/> to the process started: the launcher's own part of a launch's time to the emulator.</summary>
    public TimeSpan Prepared { get; init; }
}

public sealed class LaunchExitedEventArgs(GameDetails game, LaunchOutcome outcome) : EventArgs
{
    public GameDetails Game { get; } = game;

    public LaunchOutcome Outcome { get; } = outcome;

    public int ExitCode => Outcome.ExitCode ?? -1;

    public TimeSpan Duration => Outcome.Duration;
}

public sealed class LaunchFailedEventArgs(GameDetails game, LaunchOutcome outcome) : EventArgs
{
    public GameDetails Game { get; } = game;

    public LaunchOutcome Outcome { get; } = outcome;

    /// <summary>Written for the user.</summary>
    public string Reason => Outcome.Reason!;
}

/// <summary>
/// Runs games and records their play sessions (ARCHITECTURE.md A1). One game at a time.
/// <para>
/// Events are raised on worker threads, never on the caller's: hand them to the main thread yourself. Handlers must
/// not throw. Each launch raises, in order:
/// <list type="bullet">
/// <item><see cref="Starting"/>, once the plan is made and its files exist, just before the process starts;</item>
/// <item><see cref="Running"/>, once it has started;</item>
/// <item>then exactly one of <see cref="Exited"/> or <see cref="Failed"/>. Failed can come without the others (nothing
/// started), or after them (the emulator exited with an error straight away).</item>
/// </list>
/// </para>
/// <para>
/// A <c>run_file</c> game whose file is a Steam game's shortcut (<see cref="SteamShortcut"/>) is handed to Steam,
/// and followed through the Steam client's state (<see cref="SteamGame"/>) rather than the process that opened it.
/// </para>
/// </summary>
public sealed class LaunchService
{
    private readonly IProcessRunner _runner;
    private readonly IPlayHistory _history;
    private readonly TimeProvider _clock;
    private readonly ISteamClient? _steam;
    private AppConfig _config;
    private int _running;

    /// <param name="steam">The Steam client, for Steam shortcuts; null runs them as any other shortcut, unfollowed.</param>
    public LaunchService(
        AppConfig config, IProcessRunner runner, IPlayHistory history, TimeProvider? clock = null, ISteamClient? steam = null)
    {
        _config = config ?? throw new ArgumentNullException(nameof(config));
        _runner = runner ?? throw new ArgumentNullException(nameof(runner));
        _history = history ?? throw new ArgumentNullException(nameof(history));
        _clock = clock ?? TimeProvider.System;
        _steam = steam;
    }

    public event EventHandler<LaunchStartingEventArgs>? Starting;

    public event EventHandler<LaunchRunningEventArgs>? Running;

    public event EventHandler<LaunchExitedEventArgs>? Exited;

    public event EventHandler<LaunchFailedEventArgs>? Failed;

    /// <summary>Config for the next launch.</summary>
    public AppConfig Config
    {
        get => Volatile.Read(ref _config);
        set => Volatile.Write(ref _config, value ?? throw new ArgumentNullException(nameof(value)));
    }

    /// <summary>
    /// A non-zero exit sooner than this is reported as a failed launch, and doesn't count as a play. Some emulators
    /// return non-zero after a normal session too, so it's kept short.
    /// </summary>
    public TimeSpan QuickExitThreshold { get; set; } = TimeSpan.FromSeconds(5);

    /// <summary>How often a Steam game's state is read.</summary>
    public TimeSpan SteamPollInterval { get; set; } = TimeSpan.FromSeconds(1);

    /// <summary>
    /// A Steam game not seen running this long after its launch (not counting time Steam spends updating it) never
    /// started. Long enough for Steam to open and sync the game's saves first.
    /// </summary>
    public TimeSpan SteamStartTimeout { get; set; } = TimeSpan.FromMinutes(2);

    public bool IsRunning => Volatile.Read(ref _running) != 0;

    /// <summary>The user's roaming application data, where an emulator keeps its config (Eden's, for its controllers).</summary>
    public string ApplicationData { get; set; } = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);

    /// <summary>PC games' saves for profiles (A5 Profiles, "PC games"); null: a PC game's saves are always shared.</summary>
    public PcSaves? PcSaves { get; set; }

    /// <summary>The memory cards PS2 games use with profiles (A5 Profiles, PCSX2); null leaves PCSX2's slots as they are.</summary>
    public MemoryCards? MemoryCards { get; set; }

    /// <summary>
    /// Reads a signed-in profile's RetroAchievements token from secrets.toml, by its id, so the emulator plays with
    /// the player's account (A5, "RetroAchievements"); null: no one can be signed in.
    /// </summary>
    public Func<string, string?>? RetroAchievementsToken { get; set; }

    /// <summary>
    /// R2 (A5 RomM, "Save sync"): the player's saves synced with their RomM account, pulled before the saves are put in
    /// place (a PC game's between their catch-up and their swap, R3), within <see cref="RommSaveSync.PullLimit"/>, and
    /// pushed after the game, in the background (<see cref="LastPush"/>); null: none.
    /// </summary>
    public RommSaveSync? SaveSync { get; set; }

    /// <summary>
    /// R2: asked, on a worker, when a save changed on both sides since it last synced: the save to keep, or null not to
    /// start the game. Null: the game starts with the saves here, the question left for the push after it.
    /// </summary>
    public Func<GameDetails, IReadOnlyList<SaveConflict>, CancellationToken, Task<SaveSide?>>? AskConflict { get; set; }

    /// <summary>The last game's push of its saves to RomM, still running or done; null before one.</summary>
    public Task<SaveSyncReport>? LastPush { get; private set; }

    /// <summary>RomM told the id of the last game whose saves don't sync (<see cref="RommSaveSync.TellIdAsync"/>), still running or done; null before one.</summary>
    public Task? LastTold { get; private set; }

    /// <summary>The user's home folder, where some emulators keep their config on Linux.</summary>
    public string HomeDir { get; set; } = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);

    /// <summary>
    /// The launcher's data folder: the default save root (<c>DataDir/saves</c>) and files written for emulators. Null:
    /// profiles' saves aren't moved, and every launch uses the emulator's own folders.
    /// </summary>
    public string? DataDir { get; set; }

    /// <summary>The user's local application data; on Linux <c>$XDG_DATA_HOME</c>, where Vita3K keeps its games.</summary>
    public string LocalApplicationData { get; set; } = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

    /// <inheritdoc cref="LaunchAsync(GameDetails, string?, IReadOnlyList{Gamepad}?, Profile?, SyncedSave?, CancellationToken)"/>
    public Task<LaunchOutcome> LaunchAsync(GameDetails game, string? emulatorOverride, CancellationToken cancellationToken) =>
        LaunchAsync(game, emulatorOverride, null, null, null, cancellationToken);

    /// <summary>
    /// Launches <paramref name="game"/> and completes when it has ended (after <see cref="Exited"/> or
    /// <see cref="Failed"/>). Cancelling after the game has started ends the game: it's reported as Exited, with
    /// <see cref="LaunchOutcome.Terminated"/> set, and the session is recorded.
    /// </summary>
    /// <param name="emulatorOverride">An emulator chosen for this launch only; null uses the game's, then the system's.</param>
    /// <param name="gamepads">
    /// The pads connected now, the one the game was launched with first, for a system with
    /// <c>auto_configure_controllers</c> whose emulator's profile says how to set them up; null leaves its config alone.
    /// </param>
    /// <param name="player">
    /// The profile playing (A5 Profiles): the game's saves and play session are its own. Null is the current profile.
    /// Nothing else changes: the current profile, and the favourites and lists, stay as they were.
    /// </param>
    /// <param name="state">One of the player's savestates of the game to start it from (<see cref="RommSaveSync.StatesAsync"/>); null starts it as usual.</param>
    /// <exception cref="InvalidOperationException">A game is already running.</exception>
    public async Task<LaunchOutcome> LaunchAsync(
        GameDetails game, string? emulatorOverride, IReadOnlyList<Gamepad>? gamepads, Profile? player, SyncedSave? state, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        cancellationToken.ThrowIfCancellationRequested();
        if (Interlocked.Exchange(ref _running, 1) != 0)
        {
            throw new InvalidOperationException("A game is already running.");
        }

        var asked = _clock.GetTimestamp();

        // File checks and process creation block, so none of it runs on the caller's thread, and neither do the events.
        return await Task.Run(
            async () =>
            {
                LaunchOutcome outcome;
                try
                {
                    outcome = await RunAsync(game, emulatorOverride, gamepads, player, state, asked, cancellationToken).ConfigureAwait(false);
                }
                finally
                {
                    Volatile.Write(ref _running, 0);
                }

                // Raised once the next launch is allowed, so a handler can start one.
                if (outcome.Status == LaunchStatus.Exited)
                {
                    Exited?.Invoke(this, new LaunchExitedEventArgs(game, outcome));
                }
                else
                {
                    Failed?.Invoke(this, new LaunchFailedEventArgs(game, outcome));
                }

                return outcome;
            },
            CancellationToken.None).ConfigureAwait(false);
    }

    /// <param name="asked">When the launch was asked for (<see cref="TimeProvider.GetTimestamp"/>).</param>
    private async Task<LaunchOutcome> RunAsync(
        GameDetails game, string? emulatorOverride, IReadOnlyList<Gamepad>? gamepads, Profile? player, SyncedSave? state, long asked, CancellationToken cancellationToken)
    {
        // One reading of the profiles for the whole launch, so its saves and its play session are the same profile's.
        var profiles = Config.Settings.Profiles;

        // A profile chosen for this game that's gone since (removed after the picker showed it) would get a save folder
        // under an id nobody has: nothing starts.
        if (player is not null && !profiles.List.Any(p => p.Id == player.Id))
        {
            return Fail(game, null, LaunchFailure.Config, $"{player.Name} isn't a profile any more, so {game.Title} wasn't started. Choose who's playing again.");
        }

        player ??= profiles.Current;

        // Whose saves the launcher handles: nobody's when the player's aren't managed (P5); the play is still the player's.
        var saver = player is { ManageSaves: true } ? player : null;
        if (game.Remote)
        {
            return Fail(game, null, LaunchFailure.MissingFile, $"{game.Title} isn't downloaded: it's on your RomM server.");
        }

        var (emulator, resolveError) = LaunchPlanner.Resolve(Config, game, emulatorOverride);
        if (emulator is null)
        {
            return Fail(game, null, LaunchFailure.Config, resolveError!);
        }

        // The program and core are the first of the profile's places that has them (A5 Finding programs). A profile
        // with one place is checked with the plan, as it always was.
        var (found, programFound, coreFound) = ProgramSearch.System.Resolve(emulator);
        if (!programFound && emulator.ProgramPlaces.Count > 1)
        {
            return Fail(game, null, LaunchFailure.MissingFile,
                $"{emulator.Name} wasn't found. It's looked for in {Places(emulator.ProgramPlaces)}. Install it, or choose its " +
                "program in Settings > Emulators.");
        }

        if (!coreFound && emulator.CorePlaces is { Count: > 1 } cores)
        {
            return Fail(game, null, LaunchFailure.MissingFile,
                $"The core for {emulator.Name} wasn't found. It's looked for in {Places(cores)}. Install it (in RetroArch: " +
                "Online Updater, Core Downloader), or fix core in emulators.toml.");
        }

        emulator = found;

        // A folder game is planned with its file of the folder's name, or the folder (FolderGame).
        var target = FolderGame.LaunchTarget(game.RomPath);
        string? titleId = null;
        var install = false;
        if (emulator.Installs is not null || LaunchPlanner.Uses(emulator, "title_id"))
        {
            // Both are read from the game's file, so a missing one is reported as such, not as a game without an id.
            if (MissingRom(game) is { } missingRom)
            {
                return Fail(game, null, LaunchFailure.MissingFile, missingRom);
            }

            titleId = TitleId.Read(target);
            if (emulator.Installs == Vita3KGames.Kind
                && (titleId is null || !Vita3KGames.IsInstalled(Vita3KStorage(game, emulator, profiles, saver), titleId)))
            {
                if (NotInstallable(emulator, target, titleId) is { } notInstalled)
                {
                    return Fail(game, null, LaunchFailure.MissingFile, notInstalled);
                }

                install = true;
            }
        }

        var planned = LaunchPlanner.Plan(emulator, game.Key.SystemId, target, titleId, install);
        if (planned.Plan is not { } plan)
        {
            return Fail(game, null, LaunchFailure.Config, planned.Error!);
        }

        if (MissingFile(game, plan) is { } missing)
        {
            return Fail(game, plan, LaunchFailure.MissingFile, missing);
        }

        var steamApp = plan.RunFile && _steam is not null ? SteamShortcut.ReadAppId(plan.Executable) : null;
        if (steamApp is not null)
        {
            if (_steam!.ClientPath is null)
            {
                return Fail(game, plan, LaunchFailure.MissingFile,
                    $"'{game.RomPath}' is a Steam game's shortcut, and Steam isn't installed for this user. " +
                    "Install Steam and sign in, then launch the game again.");
            }

            plan = plan with { EmulatorName = "Steam", Detached = true };
        }

        MemoryCardChoice? card;
        try
        {
            card = await ChooseMemoryCardAsync(game, plan, saver, cancellationToken).ConfigureAwait(false);
        }
        catch (Microsoft.Data.Sqlite.SqliteException e)
        {
            return Fail(game, plan, LaunchFailure.Saves, $"The game's memory card setting couldn't be read: {e.Message}");
        }

        // From its saves' pull to its end, a pass leaves the game's saves alone (R3), and the pull the state it starts from.
        using var playing = SaveSync?.Playing(game.Key, state?.Slot);

        // A PC game's folders are caught up into their owner's copy before the pull, which may change the player's
        // copy; the copy goes into them after it (R3; A5 Profiles, "PC games", "The swap.").
        var (pcPrepared, rule, pcError) = await PreparePcSavesAsync(game, plan, profiles, player, cancellationToken).ConfigureAwait(false);
        if (pcError is not null)
        {
            return Fail(game, plan, LaunchFailure.Saves, pcError);
        }

        if (player is not null && SaveSync is { } sync && sync.Applies(game, player)
            && await PullSavesAsync(sync, game, player, cancellationToken).ConfigureAwait(false) is { } refused)
        {
            return Fail(game, plan, LaunchFailure.Saves, refused);
        }

        // Before the saves: a profile's first launch of PPSSPP copies its settings, which may still have a player's account.
        var accountLeft = PutBackAchievements();
        var (saves, savesError) = RedirectSaves(game, plan, card, profiles, player, state);
        if (savesError is not null)
        {
            return Fail(game, plan, LaunchFailure.MissingFile, savesError);
        }

        if (saves is { Program: { Count: > 0 } program })
        {
            plan = plan with { Executable = program[0], Arguments = [.. program.Skip(1), .. saves.Arguments, .. plan.Arguments] };
        }
        else if (saves is not null)
        {
            plan = plan with { Arguments = [.. saves.Arguments, .. plan.Arguments] };
        }

        PcSwap? swap = null;
        if (pcPrepared is not null)
        {
            try
            {
                swap = await PcSaves!.PutInPlaceAsync(pcPrepared).ConfigureAwait(false);
            }
            catch (PcSaveException e)
            {
                return Fail(game, plan, LaunchFailure.Saves, e.Message);
            }
        }

        var (shader, shaderError) = SetUpShader(game, plan);
        if (shader is not null)
        {
            plan = plan with { Arguments = shader.AddTo(plan.Arguments) };
        }

        var (account, achievements, achievementsError) = SetUpAchievements(plan, profiles, player, state is not null, saves?.Folder, accountLeft);
        if (account is not null)
        {
            plan = plan with { Arguments = account.AddTo(plan.Arguments) };
        }

        var (controllers, controllerError) = SetUpControllers(game, plan, gamepads);
        Starting?.Invoke(this, new LaunchStartingEventArgs(game, plan, controllers, controllerError, saves?.Folder ?? swap?.Copy)
        {
            SavesShared = player is { ManageSaves: false } ? $"{player.Name}'s saves aren't managed." : rule?.Shared, Player = player?.Name,
            ShaderError = shaderError, Achievements = achievements, AchievementsError = achievementsError,
        });
        if (player is not null && SaveSync is { } marked && marked.Applies(game, player))
        {
            await marked.StartingAsync(game, player).ConfigureAwait(false);
        }

        var startedAt = _clock.GetUtcNow();
        LaunchOutcome outcome;
        string? savesProblem = null;
        try
        {
            outcome = await StartAsync(game, plan, steamApp, LibraryStore.ProfileOf(player), asked, cancellationToken).ConfigureAwait(false);
        }
        finally
        {
            var (shaderProblem, accountProblem) = (shader?.Restore(), account?.Restore());

            // Whatever happened, the emulator's own config is put back, so it's started on its own as before, and a PC
            // game's saves go into the profile's copy, but for an unmanaged player's, which stay in the game's folders
            // until a managed player's launch puts them away.
            savesProblem = saves?.Restore() ?? (swap is null || PcSaves is null || saver is null ? null : await PcSaves.EndAsync(swap).ConfigureAwait(false));
            string[] problems = [.. new[] { savesProblem, shaderProblem, accountProblem }.OfType<string>()];
            savesProblem = problems.Length == 0 ? null : string.Join(". ", problems);
        }

        // The player's saves go to RomM once the emulator's config is back as it was, and a PC game's into the profile's
        // copy; the launch doesn't wait for it.
        if (player is not null && SaveSync is { } push && outcome.Status == LaunchStatus.Exited && push.Applies(game, player))
        {
            LastPush = Task.Run(() => push.AfterGameAsync(game, player, startedAt, outcome.Duration, CancellationToken.None), CancellationToken.None);
        }
        else if (player is not null && SaveSync is { } teller && outcome.Status == LaunchStatus.Exited)
        {
            // Its saves don't sync, but RomM is still told the game's id when it lacks it (R11).
            LastTold = Task.Run(() => teller.TellIdAsync(game, player, startedAt, CancellationToken.None), CancellationToken.None);
        }

        // A PC game whose saves' place isn't known: where it wrote while it ran is looked at, to be offered.
        if (rule is { Unknown: true } && outcome.Status == LaunchStatus.Exited && PcSaves is { } finder && saver is not null && DataDir is { } data)
        {
            finder.FindAfter(game, saver.Id, startedAt, [data, profiles.SaveRootOf(data)]);
        }

        return savesProblem is null ? outcome : outcome with { SavesProblem = savesProblem };
    }

    /// <summary>
    /// A PC game's saves made ready for its launch (<see cref="PcSaves.PrepareAsync"/>), its rule, or why it can't start.
    /// Nothing is looked at when no profile's saves are managed (P5); a player's whose aren't need the save root only
    /// when a managed profile's saves have to be put away in it.
    /// </summary>
    private async Task<(PcPrepared? Prepared, SaveRule? Rule, string? Error)> PreparePcSavesAsync(
        GameDetails game, LaunchPlan plan, ProfileSettings profiles, Profile? player, CancellationToken cancellationToken)
    {
        if (!plan.RunFile || PcSaves is not { } pcSaves || DataDir is not { } dataDir || player is null || !profiles.ManagesSaves)
        {
            return (null, null, null);
        }

        var noRoot = MissingSaveRoot(profiles, player, dataDir);
        if (player.ManageSaves && noRoot is not null)
        {
            return (null, null, noRoot);
        }

        try
        {
            var (prepared, rule) = await pcSaves.PrepareAsync(game, profiles, player, profiles.SaveRootOf(dataDir), cancellationToken).ConfigureAwait(false);
            return (prepared, rule, prepared is null ? null : noRoot);
        }
        catch (PcSaveException e)
        {
            return (null, null, e.Message);
        }
    }

    /// <summary>
    /// R2: the player's saves brought from RomM, and a save changed on both sides asked about; why the game isn't
    /// started (the player said not to), or null.
    /// </summary>
    private async Task<string?> PullSavesAsync(RommSaveSync sync, GameDetails game, Profile player, CancellationToken cancellationToken)
    {
        var pulled = await sync.BeforeLaunchAsync(game, player, cancellationToken).ConfigureAwait(false);
        if (pulled.Conflicts.Count == 0 || AskConflict is not { } ask)
        {
            return null;
        }

        var conflicts = await sync.WithDevicesAsync(game, player, pulled.Conflicts, cancellationToken).ConfigureAwait(false);
        if (await ask(game, conflicts, cancellationToken).ConfigureAwait(false) is not { } keep)
        {
            return $"{game.Title} wasn't started.";
        }

        await sync.ResolveAsync(game, player, keep, cancellationToken).ConfigureAwait(false);
        return null;
    }

    /// <summary>Starts the planned process and follows it until the game has ended, recording the play session as <paramref name="profile"/>'s ('' with no profiles).</summary>
    private async Task<LaunchOutcome> StartAsync(GameDetails game, LaunchPlan plan, uint? steamApp, string profile, long asked, CancellationToken cancellationToken)
    {
        var startedAt = _clock.GetUtcNow();
        var startTimestamp = _clock.GetTimestamp();
        IRunningProcess process;
        try
        {
            process = _runner.Start(plan);
            if (steamApp is { } appId)
            {
                // What opened the shortcut handed the game to Steam and isn't the game: follow Steam instead.
                process.Dispose();
                process = new SteamGame(_steam!, appId, startTimestamp, _clock, SteamPollInterval, SteamStartTimeout);
            }
        }
        catch (ProcessStartException e)
        {
            return Fail(game, plan, LaunchFailure.StartRefused, $"{plan.EmulatorName} couldn't start. {e.Message}");
        }
        catch (Exception e) when (e is ArgumentException or IOException or UnauthorizedAccessException or InvalidOperationException)
        {
            // Starting was raised, so a terminal event must follow whatever went wrong.
            return Fail(game, plan, LaunchFailure.StartRefused, $"{plan.EmulatorName} couldn't start: {e.Message}");
        }

        using (process)
        {
            Running?.Invoke(this, new LaunchRunningEventArgs(game, plan, process.ProcessId) { Prepared = _clock.GetElapsedTime(asked) });

            string? historyError = null;
            long? sessionId = null;
            try
            {
                sessionId = await _history.BeginSessionAsync(game.Key, plan.EmulatorId, profile, startedAt, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e) when (e is not OperationCanceledException)
            {
                historyError = $"The play session couldn't be recorded: {e.Message}";
            }

            ProcessOutcome result;
            using (cancellationToken.Register(static state => ((IRunningProcess)state!).Terminate(), process))
            {
                result = await process.Completion.ConfigureAwait(false);
            }

            var quickExit = result.ExitCode != 0 && !result.Terminated && result.Elapsed < QuickExitThreshold;
            var notStarted = result.NotStarted is not null && !result.Terminated;
            if (sessionId is { } id)
            {
                try
                {
                    await _history.EndSessionAsync(
                        new PlaySessionEnd(id, game.Key, startedAt, result.Elapsed, result.ExitCode, CountAsPlay: !quickExit && !notStarted),
                        CancellationToken.None).ConfigureAwait(false);
                }
                catch (Exception e) when (e is not OperationCanceledException)
                {
                    historyError = $"The play session couldn't be recorded: {e.Message}";
                }
            }

            if (notStarted)
            {
                return Fail(game, plan, LaunchFailure.NotStarted, result.NotStarted!, result.ExitCode, result.Elapsed, historyError);
            }

            if (quickExit && Config.Emulators.GetValueOrDefault(plan.EmulatorId)?.Saves == ProfileSaves.OdysseyBrowser
                && OdysseyBrowser.Explain(result.ExitCode, game.RomPath) is { } reason)
            {
                return Fail(game, plan, LaunchFailure.QuickExit, reason, result.ExitCode, result.Elapsed, historyError);
            }

            if (quickExit)
            {
                var seconds = result.Elapsed.TotalSeconds.ToString("0.0", CultureInfo.InvariantCulture);
                return Fail(game, plan, LaunchFailure.QuickExit,
                    $"{plan.EmulatorName} closed after {seconds} s with exit code {FormatExitCode(result.ExitCode)}, so the game " +
                    $"probably didn't start. {ExitCodeHint(result.ExitCode)}",
                    result.ExitCode, result.Elapsed, historyError);
            }

            return new LaunchOutcome(
                game.Key, LaunchStatus.Exited, LaunchFailure.None, null, plan, result.ExitCode, result.Elapsed, result.Terminated, historyError);
        }
    }

    /// <summary>
    /// With profiles (A5 Profiles), points the emulator's saves at the playing profile's folder for the game's system,
    /// when the emulator's profile says how (<c>saves</c>). A save root that isn't there (a drive not connected) stops
    /// the launch, so a game never saves where the player wouldn't find it; the default root is made. A player whose
    /// saves aren't managed (P5) gets the emulator's own folders, a config left at a profile's put back first.
    /// <paramref name="state"/> is one of the profile's, so it's loaded from there.
    /// </summary>
    private (SaveSetup? Setup, string? Error) RedirectSaves(GameDetails game, LaunchPlan plan, MemoryCardChoice? card, ProfileSettings profiles, Profile? player, SyncedSave? state)
    {
        var config = Config;
        if (plan.RunFile || DataDir is not { } dataDir
            || !config.Emulators.TryGetValue(plan.EmulatorId, out var emulator) || emulator.Saves is not { } kind)
        {
            return (null, null);
        }

        // Also with no player: the browser's default folder isn't the launcher's.
        if (kind == ProfileSaves.OdysseyBrowser)
        {
            return (OdysseyBrowser.Prepare(dataDir, player is { ManageSaves: true } ? player.Id : null, game.Browser), null);
        }

        if (player is not { } profile)
        {
            return (null, null);
        }

        if (profile.ManageSaves && MissingSaveRoot(profiles, profile, dataDir) is { } missing)
        {
            return (null, missing);
        }

        var root = profiles.SaveRootOf(dataDir);

        try
        {
            var context = new SaveContext(ProfileSaves.Folder(root, profile.Id, game.Key.SystemId), plan.Executable, dataDir, ApplicationData, HomeDir)
            {
                WorkingDirectory = plan.WorkingDirectory,
                LocalApplicationData = LocalApplicationData,
                MemoryCard = card,
                SystemId = game.Key.SystemId,
                RomPath = game.RomPath,
                Core = plan.Core,
            };
            if (!profile.ManageSaves)
            {
                ProfileSaves.PutBackLeft(kind, context);
                return (null, null);
            }

            var setup = ProfileSaves.Prepare(kind, context);
            return (state is null ? setup : StateLoading.AddTo(setup, kind, state, context), null);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return (null, profile.ManageSaves
                ? $"{profile.Name}'s save folder for this system couldn't be made: {e.Message}"
                : $"{emulator.Name}'s settings couldn't be checked for its own save folders: {e.Message}");
        }
    }

    /// <summary>
    /// With profiles, the memory cards a PS2 game launched with PCSX2 uses: its own choice, else its system's
    /// <c>memory_card</c>. Null for every other launch, which leaves the emulator's slots alone.
    /// </summary>
    private async Task<MemoryCardChoice?> ChooseMemoryCardAsync(GameDetails game, LaunchPlan plan, Profile? player, CancellationToken cancellationToken)
    {
        var config = Config;
        if (MemoryCards is not { } cards || player is null || plan.RunFile
            || !config.Emulators.TryGetValue(plan.EmulatorId, out var emulator) || emulator.Saves != ProfileSaves.Pcsx2)
        {
            return null;
        }

        var mode = config.FindSystem(game.Key.SystemId)?.MemoryCard ?? MemoryCardMode.Folder;
        return await cards.ChooseAsync(game, mode, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>A save root that isn't there (a drive not connected), for the user; null when it is, or it's the default (made).</summary>
    private static string? MissingSaveRoot(ProfileSettings profiles, Profile player, string dataDir)
    {
        var root = profiles.SaveRootOf(dataDir);
        return profiles.SaveRoot is not null && !Directory.Exists(root)
            ? $"The save folder {root} isn't there (is its drive connected?), so {player.Name}'s saves can't be used. Connect it, or choose another in Settings > Library > Profiles."
            : null;
    }

    /// <summary>
    /// Sets the pads up in the emulator's config when the game's system asks for it (<c>auto_configure_controllers</c>)
    /// and the emulator's profile says how (<c>controllers</c>), with A/B and X/Y switched if it asks (<c>swap_ab_xy</c>).
    /// A failure is reported, and the game still launches.
    /// </summary>
    private (ControllerSetup? Setup, string? Error) SetUpControllers(GameDetails game, LaunchPlan plan, IReadOnlyList<Gamepad>? gamepads)
    {
        var config = Config;
        if (gamepads is null || plan.RunFile || config.FindSystem(game.Key.SystemId) is not { AutoConfigureControllers: true } system
            || !config.Emulators.TryGetValue(plan.EmulatorId, out var emulator) || emulator.Controllers != EdenControllers.Kind)
        {
            return (null, null);
        }

        try
        {
            var file = EdenControllers.ConfigFile(plan.Executable, plan.WorkingDirectory, ApplicationData);
            return (EdenControllers.Configure(file, gamepads, system.SwapFaceButtons), null);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return (null, $"The controllers couldn't be set up in {emulator.Name}'s config: {e.Message}");
        }
    }

    /// <summary>
    /// The shader of a game RetroArch runs, its own choice or its system's (A5, "RetroArch shaders"). A failure is
    /// reported, and the game still launches, without it.
    /// </summary>
    private (ShaderSetup? Setup, string? Error) SetUpShader(GameDetails game, LaunchPlan plan)
    {
        var config = Config;
        if (DataDir is not { } dataDir || !config.Emulators.TryGetValue(plan.EmulatorId, out var emulator) || !RetroArchShaders.Supports(emulator.Saves))
        {
            return (null, null);
        }

        try
        {
            return RetroArchShaders.Prepare(
                game.ShaderOverride ?? config.FindSystem(game.Key.SystemId)?.Shader,
                new SaveContext(string.Empty, plan.Executable, dataDir, ApplicationData, HomeDir));
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return (null, $"The shader couldn't be set up, so the game starts without it: {e.Message}");
        }
    }

    /// <summary>
    /// The RetroAchievements account of a game whose emulator the launcher signs players in to (A5, "RetroAchievements"):
    /// the player's, or none when they have none but another profile does, so nothing is earned in the wrong one. The
    /// emulator's own is left alone while no profile is signed in. A game started from a savestate has hardcore mode off
    /// either way. A failure is reported, and the game still launches.
    /// </summary>
    /// <param name="folder">The profile's save folder, when the launch uses it.</param>
    /// <param name="left">Why an earlier launch's account couldn't be put back: it would be taken for the emulator's own.</param>
    private (LaunchAchievements? Setup, string? Whose, string? Error) SetUpAchievements(LaunchPlan plan, ProfileSettings profiles, Profile? player, bool fromState, string? folder, string? left)
    {
        if (DataDir is not { } dataDir || player is null || plan.RunFile
            || !Config.Emulators.TryGetValue(plan.EmulatorId, out var emulator) || emulator.Saves is not { } kind || !LaunchAchievements.Supports(kind))
        {
            return (null, null, null);
        }

        if (left is not null)
        {
            return (null, null, AccountError(player, emulator, left));
        }

        try
        {
            var anyone = profiles.List.Any(p => p.RetroAchievements is { SignedIn: true });
            if (!anyone && !fromState)
            {
                return (null, null, null);
            }

            var signIn = player.RetroAchievements is { SignedIn: true } account && RetroAchievementsToken?.Invoke(player.Id) is { } token ? new RaSignIn(account.Name, token) : null;
            var setup = LaunchAchievements.Prepare(kind, new AchievementChange(anyone, signIn, fromState), new SaveContext(folder ?? string.Empty, plan.Executable, dataDir, ApplicationData, HomeDir)
            {
                WorkingDirectory = plan.WorkingDirectory,
                LocalApplicationData = LocalApplicationData,
            });
            return (setup, !anyone ? null : signIn is null ? $"off: {player.Name} isn't signed in" : $"as {signIn.Username}", null);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return (null, null, AccountError(player, emulator, e.Message));
        }
    }

    private static string AccountError(Profile player, EmulatorConfig emulator, string why) =>
        $"{player.Name} couldn't be signed in to RetroAchievements, so {emulator.Name} uses its own account: {why}";

    /// <summary>Puts back the account a launch never did, the launcher having closed during its game. Returns why it couldn't, or null.</summary>
    private string? PutBackAchievements()
    {
        try
        {
            if (DataDir is { } dataDir)
            {
                LaunchAchievements.PutBackLeft(dataDir);
            }

            return null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return e.Message;
        }
    }

    /// <summary>
    /// Where Vita3K keeps its games, by its rules for this OS (A5 Vita3K's games), or the playing profile's memory card
    /// once it has its own (A5 Profiles: a profile's first launch copies the games into it).
    /// </summary>
    private string Vita3KStorage(GameDetails game, EmulatorConfig emulator, ProfileSettings profiles, Profile? player)
    {
        if (emulator.Saves == ProfileSaves.Vita3K && player is { } profile && DataDir is { } dataDir)
        {
            var folder = ProfileSaves.Folder(profiles.SaveRootOf(dataDir), profile.Id, game.Key.SystemId);
            if (File.Exists(Path.Combine(folder, ProfileSaves.SeededMarker)))
            {
                return folder;
            }
        }

        return OperatingSystem.IsWindows()
            ? Vita3KGames.StorageFolder(emulator.Executable, ApplicationData)
            : Vita3KGames.LinuxStorageFolder(emulator.Executable, ApplicationData, LocalApplicationData);
    }

    /// <summary>
    /// Why a game that isn't installed in its emulator (<c>installs</c>) can't be installed by this launch, for the user;
    /// null when it can.
    /// </summary>
    private static string? NotInstallable(EmulatorConfig emulator, string target, string? titleId)
    {
        var canInstall = emulator.InstallArgs is not null && Vita3KGames.CanInstall(target);
        if (titleId is null)
        {
            return canInstall
                ? null
                : $"No title id was found for '{target}', so {emulator.Name} can't be told which installed game to run. Write it " +
                  "in the file (as in PCSF00024), or put it in the file's name in square brackets, as in 'Gravity Rush [PCSF00024].psvita'.";
        }

        if (emulator.InstallArgs is null)
        {
            return $"The game {titleId} isn't installed in {emulator.Name}. Install it in {emulator.Name}, then launch it again.";
        }

        return canInstall
            ? null
            : $"The game {titleId} isn't installed in {emulator.Name}, and '{target}' isn't something it can install (a .vpk or " +
              $".zip package, or a game's folder). Install the game in {emulator.Name}, then launch it again.";
    }

    /// <summary>The game's file, as a message for the user if it isn't there.</summary>
    private static string? MissingRom(GameDetails game) =>
        File.Exists(game.RomPath) || FolderGame.IsFolder(game.RomPath)
            ? null
            : $"The game's file is missing: '{game.RomPath}'. Reconnect the drive it's on, or rescan the system if it has moved.";

    /// <summary>A profile's places for a message: a bare name is looked for on the PATH.</summary>
    private static string Places(IReadOnlyList<string> places) =>
        string.Join(", ", places.Select(p => ProgramSearch.IsBareName(p) ? $"'{p}' on the PATH" : $"'{p}'"));

    /// <summary>The first file the launch needs that isn't there, as a message for the user.</summary>
    private static string? MissingFile(GameDetails game, LaunchPlan plan)
    {
        if (MissingRom(game) is { } missingRom)
        {
            return missingRom;
        }

        if (!plan.RunFile && !File.Exists(plan.Executable))
        {
            return $"{plan.EmulatorName} isn't installed at '{plan.Executable}'. Install it there, or fix the path in " +
                "emulators.toml (or the variable it uses in settings.toml).";
        }

        if (plan.Core is { } core && !File.Exists(core))
        {
            return $"The core '{core}' for {plan.EmulatorName} doesn't exist. Install it (in RetroArch: Online Updater, " +
                "Core Downloader), or fix core in emulators.toml.";
        }

        // A working folder that isn't there yet is made: Linux's MAME starts in ~/.mame, which nothing may have made yet
        // (A5 Finding programs). Only one that can't be made stops the launch.
        try
        {
            Directory.CreateDirectory(plan.WorkingDirectory);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
        {
            return $"The working folder '{plan.WorkingDirectory}' for {plan.EmulatorName} doesn't exist, and it couldn't be made " +
                $"({e.Message}). Check working_dir in emulators.toml.";
        }

        return null;
    }

    /// <summary>A failed outcome; <see cref="LaunchAsync"/> raises <see cref="Failed"/> for it.</summary>
    private static LaunchOutcome Fail(
        GameDetails game,
        LaunchPlan? plan,
        LaunchFailure failure,
        string reason,
        int? exitCode = null,
        TimeSpan duration = default,
        string? historyError = null) =>
        new(game.Key, LaunchStatus.Failed, failure, reason, plan, exitCode, duration, false, historyError);

    /// <summary>Windows reports crashes as NTSTATUS codes, which read better in hex.</summary>
    internal static string FormatExitCode(int code) =>
        code is < 0 or > 0xFFFF
            ? string.Create(CultureInfo.InvariantCulture, $"0x{unchecked((uint)code):X8}")
            : code.ToString(CultureInfo.InvariantCulture);

    private static string ExitCodeHint(int code) => unchecked((uint)code) switch
    {
        0xC0000005 => "It crashed (access violation).",
        0xC0000135 => "A DLL it needs is missing: reinstall the emulator, or install the runtime it asks for.",
        0xC000007B => "It, or a DLL it loads, is built for the wrong kind of processor (32-bit and 64-bit mixed).",
        0xC0000409 => "It stopped itself after an internal error.",
        _ => "Check the emulator's own log: the ROM may be unsupported, or a BIOS or core may be missing.",
    };
}
