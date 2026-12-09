using System;
using System.Collections.Generic;
using Launcher.App.Ui;
using Launcher.Core.Library;

namespace Launcher.App.Screens;

/// <summary>The RomM server's games (A5 RomM): shown while it's online, described as on it, and downloaded when played.</summary>
public sealed partial class Navigator
{
    /// <summary>Main thread: A on a game that's only on the RomM server, with its details, instead of a launch.</summary>
    public event Action<GameDetails>? RemoteGameChosen;

    /// <summary>
    /// Main thread: the RomM server's games came, went or changed (A5 RomM), with the systems as they now are. The
    /// systems grid is built again with the new counts (a system only on the server gets a card while it's online), and
    /// the shown list is read again, the focus on the same game, or where it was when that game went. A list whose card
    /// dropped out goes back to the systems.
    /// </summary>
    public void OnRemoteChanged(IReadOnlyList<SystemSummary> systems)
    {
        _services.Systems = systems;
        _cache.Clear();
        RebindSystems(systems);
        if (_screen == Screen.Systems)
        {
            OnFocusChanged();
            return;
        }

        if (_screen != Screen.Games || _games is not { } shown)
        {
            return;
        }

        if (FindEntry(shown.Id) is not { } entry)
        {
            LeaveGames();
            return;
        }

        var index = _gamesGrid.FocusIndex;
        LoadGames(entry, null, index >= 0 && index < shown.Count ? shown.Row(index).GameId : 0);
    }

    /// <summary>The focused game is only on the server: the overlay says so under its title, with its size.</summary>
    private void ShowRemoteHeading(GamesSource games, GameDetails game) =>
        _overlay.ShowHeading(games.Row(_focusedIndex).Title, $"{games.SystemName(_focusedIndex)} · On RomM · {UiStyle.Size(game.SizeBytes)}");
}
