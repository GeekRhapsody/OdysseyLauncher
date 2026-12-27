using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Grid;
using Launcher.App.Launching;
using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;

namespace Launcher.App.Screens;

public sealed partial class Navigator
{
    // ---- Launching ------------------------------------------------------------------------------

    /// <summary>The profile playing the game being launched (the picker before a launch, P1); null: the current one.</summary>
    private Profile? _launchPlayer;

    /// <summary>The savestate the game being launched starts from (<see cref="LaunchState"/>); null: as usual.</summary>
    private SyncedSave? _launchState;

    /// <summary>
    /// Raised when a game whose system asks who's playing (<c>profile_picker</c>, P1) is chosen: the handler shows the
    /// picker and calls back on the main thread with the profile chosen, or null when it was cancelled.
    /// </summary>
    public event Action<GameDetails, Action<Profile?>>? PlayerWanted;

    private void StartLaunch()
    {
        if (_games is null || _focusedIndex < 0 || Launcher is null)
        {
            return;
        }

        if (_focusedGame is { Remote: true } remote && remote.GameId == _focusKey)
        {
            RemoteGameChosen?.Invoke(remote);
            return;
        }

        var key = _focusKey;
        if (_focusedGame is { GameId: var id } game && id == key)
        {
            Play(game);
            return;
        }

        // Its details are read first. The launch clip plays meanwhile, unless the game may need asking who's playing.
        var asks = _games.SystemIds.Any(AsksPlayer);
        if (!asks)
        {
            BeginLaunch();
        }

        var library = _services.Library;
        var token = _shutdown.Token;
        _ = Task.Run(async () =>
        {
            try
            {
                var found = await library.GetGameAsync(key, token).ConfigureAwait(false);
                _queue.Post(() =>
                {
                    if (found is null)
                    {
                        FinishLaunch("That game isn't in the library any more. Rescan to refresh it.");
                    }
                    else if (found.Remote)
                    {
                        FinishLaunch(null);
                        RemoteGameChosen?.Invoke(found);
                    }
                    else if (asks)
                    {
                        Play(found);
                    }
                    else
                    {
                        (_launchGame, _launchPlayer) = (found, null);
                    }
                });
            }
            catch (OperationCanceledException)
            {
            }
        }, token);
    }

    /// <summary>
    /// Main thread: a game just downloaded from the RomM server is launched as if A had been pressed on it, if it's
    /// still the focused game in the games grid; false otherwise.
    /// </summary>
    public bool LaunchDownloaded(GameDetails game)
    {
        // It's on this computer now, so its cloud goes.
        if (_games is { } shown)
        {
            UpdateFacts(shown, game);
        }

        if (_screen != Screen.Games || game.Remote || game.GameId != _focusKey || Launcher is null || _games is not { } games)
        {
            return false;
        }

        // The overlay no longer says it's on RomM.
        _focusedGame = game;
        _overlay.ShowHeading(games.Row(_focusedIndex).Title, games.SystemName(_focusedIndex));
        Play(game);
        return true;
    }

    /// <summary>
    /// A game to play: when its system asks who's playing (P1), the picker first, and the launch only once a profile is
    /// chosen there (and the game is still the focused one); then the launch clip.
    /// </summary>
    private void Play(GameDetails game)
    {
        if (PlayerWanted is not { } ask || !AsksPlayer(game.Key.SystemId))
        {
            BeginLaunch();
            (_launchGame, _launchPlayer) = (game, null);
            return;
        }

        ask(game, player =>
        {
            if (player is null || _screen != Screen.Games || _focusKey != game.GameId)
            {
                return;
            }

            BeginLaunch();
            (_launchGame, _launchPlayer) = (game, player);
        });
    }

    /// <summary>
    /// Main thread: starts <paramref name="game"/> from one of the current profile's savestates, chosen in the picker over
    /// it, so who's playing isn't asked. Nothing happens when it isn't the focused game any more.
    /// </summary>
    public void LaunchState(GameDetails game, SyncedSave state)
    {
        if (_screen != Screen.Games || _focusKey != game.GameId || Launcher is null)
        {
            return;
        }

        BeginLaunch();
        (_launchGame, _launchPlayer, _launchState) = (game, null, state);
    }

    /// <summary>Whether the system's games ask who's playing first: its <c>profile_picker</c>, with two profiles or more.</summary>
    private bool AsksPlayer(string systemId) =>
        _services.Config.Settings.Profiles.List.Count >= 2 && _services.Config.FindSystem(systemId) is { ProfilePicker: true };

    /// <summary>The launch clip plays, and the navigation waits for it; the game starts once it ends and its details are here.</summary>
    private void BeginLaunch()
    {
        _screen = Screen.Launching;
        _launchPad = Gamepads.Pressing();
        _launchStartedAt = _clock;
        _launchSeconds = _gamesGrid.LaunchSeconds;
        _gamesGrid.PlayLaunch();
    }

    /// <summary>Main thread: the launch controller says the game has ended (or never started).</summary>
    public void FinishLaunch(string? failure)
    {
        _gamesGrid.StopLaunch();
        (_launchGame, _launchState) = (null, null);
        if (_screen == Screen.Launching)
        {
            _screen = Screen.Games;
        }

        if (failure is not null)
        {
            GD.PrintErr($"Launch failed: {failure}");
        }

        // Play statistics changed, and Recently played with them, and a list sorted by plays: the shown one is read
        // again shortly (keeping the focus on the game), and cached ones are dropped.
        _detailsDue = _clock;
        _cache.RemoveAll(static list => list.Ordering.FollowsPlays);
        if (_games is { Ordering.FollowsPlays: true } games)
        {
            foreach (var system in games.SystemIds)
            {
                _titleSystems.Add(system);
            }

            if (_titlesDue < 0)
            {
                _titlesDue = _clock + TitlesDelay;
            }
        }
    }

    /// <summary>
    /// A game is starting: free the media textures for the emulator (A1 Starting). The renderer lets go of them only
    /// once it draws, which <see cref="CollectAfterFree"/> has it do a moment on.
    /// </summary>
    public void OnGameModeEntered()
    {
        _gamesGrid.DisableTextures();
        Streamer?.Evict();
        _systemsGrid.DisableTextures();
        CardStreamer?.Evict();

        // The tree is paused, so the timer is one that runs anyway.
        GetTree().CreateTimer(CollectAfterGameSeconds, processAlways: true).Timeout += CollectAfterFree;
    }

    /// <summary>Back in the launcher: the media arrays are made again on a worker, and what's on screen asked for once they are.</summary>
    public void OnGameModeLeft()
    {
        Streamer?.Prepare(Streamer.Layout, _queue, _gamesGrid.EnableTextures);
        CardStreamer?.Prepare(CardStreamer.Layout, _queue, _systemsGrid.EnableTextures);
    }

    /// <summary>
    /// Main thread, a moment after a game starts: frees any arrays a worker was still making, then a full collection that
    /// waits for the finalisers, for textures that went through a Variant, whose disposer holds them until its finaliser
    /// runs (2026-10-16, as after a theme switch), then frames drawn by hand: the render loop is off, and the renderer
    /// only lets go of what was freed when it draws (more frames than it keeps in flight).
    /// </summary>
    private void CollectAfterFree()
    {
        if (Launcher?.InGameMode != true)
        {
            return;
        }

        Streamer?.Evict();
        CardStreamer?.Evict();
        GC.Collect(2, GCCollectionMode.Forced, blocking: true);
        GC.WaitForPendingFinalizers();
        for (var frame = 0; frame < ReleaseDraws; frame++)
        {
            RenderingServer.ForceDraw(true, 0.0);
        }
    }

    // ---- Animation ------------------------------------------------------------------------------

    private void Animate(float dt)
    {
        if (_systemsAnimation.Update(dt, out var systemsPose))
        {
            Apply(_systemsGrid, systemsPose);
        }

        if (_gamesAnimation.Update(dt, out var gamesPose))
        {
            Apply(_gamesGrid, gamesPose);
            if (!_gamesAnimation.Active && _screen == Screen.Systems)
            {
                _gamesGrid.UnbindAll();
            }
        }

        // The list of titles fades with the games grid.
        if (_overlay.List.Visible && _overlay.List.Modulate.A != 1 - _gamesGrid.Fade)
        {
            _overlay.List.Modulate = new Color(1, 1, 1, 1 - _gamesGrid.Fade);
        }

        // So does the showcase, and its hero art.
        if (_overlay.Showcase.Visible)
        {
            _overlay.Showcase.FadeWithGrid(1 - _gamesGrid.Fade);
        }

        // The overlay dips while a transition swaps its text.
        var t = Math.Max(_systemsAnimation.Progress, _gamesAnimation.Progress);
        _overlay.Opacity = _systemsAnimation.Active || _gamesAnimation.Active ? Math.Abs(2 * t - 1) * 0.7f + 0.3f : 1;
    }

    private static void Apply(ItemGrid grid, GridPose pose)
    {
        grid.Fade = pose.Fade;
        grid.Zoom = pose.Zoom;
        grid.Offset = new Vector3(0, 0, pose.Depth);
    }
}
