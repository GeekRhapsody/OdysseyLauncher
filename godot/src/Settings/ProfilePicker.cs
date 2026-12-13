using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>What the profile picker is choosing (P1, P2).</summary>
public enum PickerUse
{
    /// <summary>The power menu's: who's playing from now on, with the + tile and X to edit a profile.</summary>
    Switch,

    /// <summary>Before a game whose system asks: who plays that one game. Back cancels the launch.</summary>
    Player,

    /// <summary>At start-up after an Admin (P2): someone must be chosen, so Back and Menu do nothing; View is the power menu.</summary>
    Start,
}

/// <summary>
/// The profile picker (P1, A5 Profiles), in the Nintendo Switch's style: "Select a user." over a row of each profile's
/// avatar with its name under it, the focused one outlined. From the power menu it switches profile, X opens the
/// focused profile's edit screen (<see cref="ProfileEditor"/>), and its + tile, last, adds one (its name, then its
/// avatar). Before a game whose system asks (<c>profile_picker</c>) it chooses who plays that one game, with neither;
/// Back cancels the launch. The tiles are as large as the screen has room for, down to <see cref="MinSide"/>, and the
/// row scrolls only past that, the focus kept in view. Avatars are loaded off the main thread; the picker follows the
/// config as it changes (a profile added, renamed or removed). An Admin's tile asks its PIN (P2) when it isn't the
/// current profile, and at start-up always; Back on the PIN goes back to the tiles. A User's X edits only itself, and
/// the hints follow the focus, so X shows only where it does something.
/// </summary>
public sealed partial class ProfilePicker : UiPanel
{
    private const float Side = 168;
    private const float MinSide = 96;
    private const int Gap = 24;

    /// <summary>The frame's margins either side (<see cref="UiStyle.PanelBox"/>) and the row's, round the tiles.</summary>
    private const float Margins = (2 * 28) + (2 * 6);

    private static readonly Hint[] ChooseHints = [new("Choose", Prompt.Accept), new("Cancel", Prompt.Back)];
    private static readonly Hint[] ManageHints = [new("Choose", Prompt.Accept), new("Edit", Prompt.Alternate), new("Cancel", Prompt.Back)];
    private static readonly Hint[] StartHints = [new("Choose", Prompt.Accept), new("Power", Prompt.Power)];

    private readonly SettingsController _settings;
    private readonly Action<Profile> _chosen;
    private readonly Action? _cancelled;
    private readonly Action? _power;
    private readonly PickerUse _use;
    private readonly bool _manage;
    private readonly ScrollContainer _scroll;
    private readonly HBoxContainer _row;
    private readonly AvatarLoader _avatars;
    private readonly List<AvatarTile> _tiles = [];
    private Control? _focus;
    private bool _done;

    /// <param name="subtitle">Under the title: what the choice is for.</param>
    /// <param name="chosen">Gets the profile chosen; the picker has closed by then, but at start-up, where the caller closes it.</param>
    /// <param name="cancelled">Runs when it's closed without a choice.</param>
    /// <param name="power">At start-up: View, the power menu.</param>
    public ProfilePicker(SettingsController settings, string subtitle, Action<Profile> chosen, PickerUse use, Action? cancelled = null, Action? power = null)
        : base("Select a user.", new Vector2(Width(settings.Services.Config.Settings.Profiles.List.Count + (use == PickerUse.Switch ? 1 : 0)), 0), dimBelow: true)
    {
        _settings = settings;
        _chosen = chosen;
        _cancelled = cancelled;
        _power = power;
        _use = use;
        _manage = use == PickerUse.Switch;
        _avatars = new AvatarLoader(settings.Ui.Queue, settings.Services.Paths.DataDir);
        Subtitle = subtitle;

        _scroll = new ScrollContainer
        {
            HorizontalScrollMode = ScrollContainer.ScrollMode.Auto,
            VerticalScrollMode = ScrollContainer.ScrollMode.Disabled,
            FollowFocus = true,
            MouseFilter = MouseFilterEnum.Pass,
            CustomMinimumSize = new Vector2(0, Side + 80),
        };
        Body.AddChild(_scroll);
        var margins = new MarginContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        foreach (var side in (ReadOnlySpan<string>)["margin_left", "margin_right", "margin_top"])
        {
            // Room for the focused tile's outline, clear of the scroll's edges.
            margins.AddThemeConstantOverride(side, 6);
        }

        _scroll.AddChild(margins);
        _row = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center, MouseFilter = MouseFilterEnum.Ignore };
        _row.AddThemeConstantOverride("separation", Gap);
        margins.AddChild(_row);
        SetHints(use == PickerUse.Start ? StartHints : ChooseHints);
        Build(settings.Services.Config);
        _settings.ConfigApplied += Build;
        Resized += FitTiles;
    }

    public override Control? DefaultFocus => _focus ?? base.DefaultFocus;

    public override bool Pinned => _use == PickerUse.Start;

    public override bool Handle(NavCommand command)
    {
        if (_use == PickerUse.Start && command == NavCommand.Power)
        {
            _power?.Invoke();
            return true;
        }

        if (command != NavCommand.Alternate || EditableFocus() is not { } profile)
        {
            return false;
        }

        ProfileEditor.Open(_settings, this, profile, Choose);
        return true;
    }

    public override void GoBack()
    {
        if (_use != PickerUse.Start)
        {
            CloseCancelled();
        }
    }

    public override void OnClosed()
    {
        _settings.ConfigApplied -= Build;
        _avatars.Clear();
    }

    private static readonly StringName ProfileMeta = "profile";

    /// <summary>The focused tile's profile when X edits it: the power menu's picker, and a profile the current one may edit (P2).</summary>
    private Profile? EditableFocus()
    {
        if (!_manage || GetViewport()?.GuiGetFocusOwner() is not AvatarTile tile || tile.GetMeta(ProfileMeta, string.Empty).AsString() is not { Length: > 0 } id)
        {
            return null;
        }

        var profiles = _settings.Services.Config.Settings.Profiles;
        return profiles.List.FirstOrDefault(p => p.Id == id) is { } profile && profiles.Rules.CanEdit(profile) ? profile : null;
    }

    /// <summary>A tile took the focus: X's hint shows only on a profile it edits.</summary>
    private void ShowHints()
    {
        if (_manage)
        {
            SetHints(EditableFocus() is null ? ChooseHints : ManageHints);
        }
    }

    private void CloseCancelled()
    {
        Close();
        if (!_done)
        {
            _done = true;
            _cancelled?.Invoke();
        }
    }

    /// <summary>The panel's width for <paramref name="tiles"/> full-size tiles, never less than the title's room; the frame is narrower where the screen is.</summary>
    private static float Width(int tiles) => Math.Max((tiles * (Side + (2 * AvatarTile.Padding) + Gap)) - Gap + Margins, 600);

    /// <summary>Main thread: a tile for each profile, the + tile, and the focus on the one it was on, else the current profile.</summary>
    private void Build(AppConfig config)
    {
        var profiles = config.Settings.Profiles;
        if (profiles.List.Count == 0)
        {
            // The last profile was removed from its edit screen.
            CloseCancelled();
            return;
        }

        var focusedId = (GetViewport()?.GuiGetFocusOwner() as AvatarTile)?.GetMeta(ProfileMeta, string.Empty).AsString();
        foreach (var child in _row.GetChildren())
        {
            _row.RemoveChild(child);
            child.QueueFree();
        }

        _tiles.Clear();
        _focus = null;
        var loads = new List<(Profile Profile, AvatarTile Tile)>();
        foreach (var profile in profiles.List)
        {
            var tile = new AvatarTile(Side, profile.Name);
            tile.SetMeta(ProfileMeta, profile.Id);
            tile.Pressed += () => Choose(profile);
            Add(tile);
            loads.Add((profile, tile));
            if (profile.Id == focusedId || (_focus is null && profile == profiles.Current))
            {
                _focus = tile;
            }
        }

        if (_manage)
        {
            var add = new AvatarTile(Side, "Add a user", plus: true);
            add.Pressed += () => ProfileEditor.Add(_settings, this);
            Add(add);
        }

        // As wide as the tiles there are now: a profile added or removed while it's open changes it.
        SetFrameSize(new Vector2(Width(_tiles.Count), 0));
        FitTiles();
        if (IsInsideTree())
        {
            _focus?.CallDeferred(Control.MethodName.GrabFocus);
        }

        _avatars.Load(loads, static (tile, texture) => tile.SetTexture(texture));
    }

    private void Add(AvatarTile tile)
    {
        _row.AddChild(tile);
        _tiles.Add(tile);
        tile.FocusEntered += ShowHints;
    }

    /// <summary>
    /// The tiles as large as fit across the screen (the frame's room, as <c>UiPanel</c> fits it), between
    /// <see cref="MinSide"/> and <see cref="Side"/>, the gaps between them shrinking with them: the row scrolls only
    /// when even the smallest don't fit.
    /// </summary>
    private void FitTiles()
    {
        var count = _tiles.Count;
        if (count == 0 || Size.X <= 0)
        {
            return;
        }

        // count × (side + padding + gap) − gap = room, with the gap side × Gap / Side.
        var room = Size.X - (2 * UiStyle.ScreenEdge) - Margins;
        const float ratio = Gap / Side;
        var side = MathF.Floor((room - (count * 2 * AvatarTile.Padding)) / ((count * (1 + ratio)) - ratio));
        side = Math.Clamp(side, MinSide, Side);
        _row.AddThemeConstantOverride("separation", (int)(side * ratio));

        // The tiles' height, their names and the scroll bar's room.
        _scroll.CustomMinimumSize = new Vector2(0, side + 80);
        foreach (var tile in _tiles)
        {
            tile.Resize(side);
        }
    }

    /// <summary>A tile chosen: an Admin's PIN first when it asks one (P2), Back on the PIN leaving the picker as it was.</summary>
    private void Choose(Profile profile)
    {
        if (_done)
        {
            return;
        }

        var pin = _use == PickerUse.Start ? profile.Role == ProfileRole.Admin : _settings.Services.Config.Settings.Profiles.Rules.NeedsPin(profile);
        if (pin)
        {
            PinPad.Ask(_settings, this, profile, () => Chosen(profile));
            return;
        }

        Chosen(profile);
    }

    private void Chosen(Profile profile)
    {
        if (_done || !IsInstanceValid(this))
        {
            return;
        }

        _done = true;
        GD.Print($"Profile picker: '{profile.Id}' chosen.");
        if (_use != PickerUse.Start)
        {
            Close();
        }

        _chosen(profile);
    }
}
