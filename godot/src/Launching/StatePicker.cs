using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Profiles;
using Launcher.Core.Romm;

namespace Launcher.App.Launching;

/// <summary>
/// Y on a game (docs/ARCHITECTURE.md A5 Profiles, "Savestate picker"): the current profile's savestates of it, newest
/// first, in a strip along the bottom of the screen, the grid in view above it. A starts the game from one, X deletes one
/// (here and on RomM, a copy kept), B or Y closes it. Screenshots are read on a worker, and freed as it closes.
/// </summary>
public sealed partial class StatePicker : UiPanel
{
    /// <summary>The screenshots' size at most: sharp in their cards on a 4K screen.</summary>
    private static readonly Vector2I PictureLimit = new(640, 480);

    private static readonly Hint[] Hints = [new("Load", Prompt.Accept), new("Delete", Prompt.Alternate), new("Close", Prompt.Back)];
    private static readonly Hint[] EmptyHints = [new("Close", Prompt.Back)];
    private static readonly CultureInfo Uk = CultureInfo.GetCultureInfo("en-GB");

    private readonly UiContext _ui;
    private readonly RommSaveSync _sync;
    private readonly AppConfig _config;
    private readonly GameDetails _game;
    private readonly Profile _player;
    private readonly Action<GameState> _chosen;
    private readonly ScrollContainer _scroll;
    private readonly HBoxContainer _row;
    private readonly Label _note;
    private readonly List<Texture2D> _pictures = [];
    private GameStates _listed;
    private int _generation;
    private int _focused;
    private bool _deleting;

    /// <param name="chosen">Gets the state to start the game from; the picker has closed by then.</param>
    public StatePicker(UiContext ui, RommSaveSync sync, AppConfig config, GameDetails game, Profile player, GameStates listed, Action<GameState> chosen)
        : base("Savestates", new Vector2(1232, 0), PanelPlacement.Bottom)
    {
        (_ui, _sync, _config, _game, _player, _chosen, _listed) = (ui, sync, config, game, player, chosen, listed);
        _scroll = new ScrollContainer
        {
            HorizontalScrollMode = ScrollContainer.ScrollMode.ShowNever,
            VerticalScrollMode = ScrollContainer.ScrollMode.Disabled,
            FollowFocus = true,
            MouseFilter = MouseFilterEnum.Pass,
        };
        Body.AddChild(_scroll);
        _row = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        _row.AddThemeConstantOverride("separation", 8);
        _scroll.AddChild(_row);
        _note = UiStyle.Label(string.Empty, UiStyle.Body, wrap: true);
        Body.AddChild(_note);
        Build();
    }

    public override bool KeepsGrid => true;

    public override Control? DefaultFocus => _focused < _row.GetChildCount() ? _row.GetChild<Control>(_focused) : null;

    public override bool Handle(NavCommand command)
    {
        switch (command)
        {
            case NavCommand.Secondary:
                Close();
                return true;
            case NavCommand.Alternate:
                AskToDelete();
                return true;
            default:
                return false;
        }
    }

    public override void OnClosed() => FreePictures();

    /// <summary>Main thread: a card for each state, or why there's none.</summary>
    private void Build()
    {
        FreePictures();
        foreach (var child in _row.GetChildren())
        {
            _row.RemoveChild(child);
            child.QueueFree();
        }

        var states = _listed.States;
        for (var i = 0; i < states.Count; i++)
        {
            var (state, index) = (states[i], i);
            var card = new StateCard(SyncedStates.MenuName(state.Save.Slot), EmulatorName(state), When(state.Written));
            card.FocusEntered += () => OnFocused(index);
            card.Pressed += () => Choose(state);
            _row.AddChild(card);
        }

        _focused = Math.Clamp(_focused, 0, Math.Max(0, states.Count - 1));
        _scroll.Visible = states.Count > 0;
        _scroll.CustomMinimumSize = new Vector2(0, states.Count > 0 ? _row.GetCombinedMinimumSize().Y : 0);
        _note.Visible = states.Count == 0;
        _note.Text = _listed.Why ?? "There are none yet. One you make while you play shows here.";
        SetHints(states.Count > 0 ? Hints : EmptyHints);
        OnFocused(_focused);
        LoadPictures(states);
    }

    private void OnFocused(int index)
    {
        _focused = index;
        Subtitle = _listed.States.Count == 0 ? _game.Title
            : string.Create(Uk, $"{_game.Title} · {index + 1} of {_listed.States.Count}{(LosesHardcore(_listed.States[index]) ? " · RetroAchievements' hardcore mode is off for a game started from a savestate" : string.Empty)}");
    }

    private void Choose(GameState state)
    {
        if (_deleting)
        {
            return;
        }

        Close();
        _chosen(state);
    }

    /// <summary>The player earns achievements in the state's emulator, which loads none in hardcore mode (<see cref="LaunchAchievements"/>).</summary>
    private bool LosesHardcore(GameState state) =>
        _player.RetroAchievements is { SignedIn: true } && state.EmulatorId is { } id && _config.Emulators.TryGetValue(id, out var emulator) && LaunchAchievements.Supports(emulator.Saves);

    /// <summary>The emulator that made a state, a RetroArch one by its core alone; null when it isn't known.</summary>
    private string? EmulatorName(GameState state)
    {
        const string RetroArch = "RetroArch: ";
        return state.EmulatorId is not { } id || !_config.Emulators.TryGetValue(id, out var emulator) ? null
            : emulator.Name.StartsWith(RetroArch, StringComparison.Ordinal) ? emulator.Name[RetroArch.Length..] : emulator.Name;
    }

    private static string When(DateTimeOffset written)
    {
        var (at, today) = (written.LocalDateTime, DateTime.Today);
        var day = at.Date == today ? "Today"
            : at.Date == today.AddDays(-1) ? "Yesterday"
            : at.ToString(at.Year == today.Year ? "d MMMM" : "d MMMM yyyy", Uk);
        return $"{day}, {at.ToString("HH:mm", Uk)}";
    }

    // ---- Screenshots --------------------------------------------------------------------------------

    /// <summary>Reads the screenshots on a worker, each given to its card on the main thread as it comes.</summary>
    private void LoadPictures(IReadOnlyList<GameState> states)
    {
        var (generation, queue) = (_generation, _ui.Queue);
        _ = Task.Run(() =>
        {
            for (var i = 0; i < states.Count && generation == Volatile.Read(ref _generation); i++)
            {
                var (index, texture) = (i, ReadPicture(states[i]));
                queue.Post(() => ShowPicture(generation, index, texture));
            }
        });
    }

    private static ImageTexture? ReadPicture(GameState state)
    {
        try
        {
            return SyncedStates.ReadThumbnail(state.Folder, state.Save) is { } bytes ? Thumbnails.FromBytes(bytes, PictureLimit) : null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException)
        {
            GD.PushWarning($"Savestates: {state.Save.Name}'s screenshot couldn't be read: {e.Message}");
            return null;
        }
    }

    private void ShowPicture(int generation, int index, ImageTexture? texture)
    {
        if (generation != _generation)
        {
            texture?.Dispose();
            return;
        }

        if (texture is not null)
        {
            _pictures.Add(texture);
        }

        _row.GetChild<StateCard>(index).SetPicture(texture);
    }

    /// <summary>Main thread: disposes the screenshots, and drops those still being read.</summary>
    private void FreePictures()
    {
        Interlocked.Increment(ref _generation);
        foreach (var picture in _pictures)
        {
            picture.Dispose();
        }

        _pictures.Clear();
    }

    // ---- Deleting -----------------------------------------------------------------------------------

    private void AskToDelete()
    {
        if (_deleting || _focused >= _listed.States.Count)
        {
            return;
        }

        var state = _listed.States[_focused];
        var where = _listed.OnRomm ? "It's deleted from this computer and from RomM, so your other computers won't get it." : "It's deleted from this computer.";

        // A User has no Saves tab (P2).
        var copy = _config.Settings.Profiles.Rules.Allows(AdminRight.Editing)
            ? "A copy is kept, which you can put back from the Saves tab on the game's screen."
            : "A copy is kept on this computer.";
        ConfirmDialog.Ask(Layer, $"Delete the {SyncedStates.MenuName(state.Save.Slot)} savestate?",
            $"{_game.Title}\n{When(state.Written)}\n\n{where} {copy}",
            "Delete it", "Cancel", yes =>
            {
                if (yes)
                {
                    Delete(state);
                }
            }, destructive: true);
    }

    private void Delete(GameState state)
    {
        _deleting = true;
        ShowStatus("Deleting…", UiStyle.Dim);
        var (sync, game, player, queue) = (_sync, _game, _player, _ui.Queue);
        _ = Task.Run(async () =>
        {
            (string Text, Color Colour) said;
            GameStates? listed = null;
            try
            {
                var deleted = await sync.DeleteStateAsync(game, player, state, CancellationToken.None).ConfigureAwait(false);
                said = deleted == StateDeletion.RommLater
                    ? ("Deleted here. RomM couldn't be reached, so it's deleted there at the next sync.", UiStyle.Warning)
                    : ("Deleted.", UiStyle.Good);
                listed = await sync.StatesAsync(game, player, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or Microsoft.Data.Sqlite.SqliteException)
            {
                GD.PushWarning($"Savestates: {state.Save.Name} couldn't be deleted: {e.Message}");
                said = ($"Not deleted: {e.Message}", UiStyle.Bad);
            }

            queue.Post(() => Deleted(listed, said.Text, said.Colour));
        });
    }

    private void Deleted(GameStates? listed, string said, Color colour)
    {
        if (!IsInstanceValid(this) || Layer is null)
        {
            return;
        }

        _deleting = false;
        ShowStatus(said, colour, 5);
        if (listed is null)
        {
            return;
        }

        _listed = listed;
        Build();
        if (Layer.Top == this)
        {
            CallDeferred(MethodName.FocusDefault);
        }
    }
}
