using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;

namespace Launcher.App.Settings;

/// <summary>
/// The profile picker (P1, A5 Profiles), in the Nintendo Switch's style: "Select a user." over a row of each profile's
/// avatar with its name under it, the focused one outlined. From the power menu it switches profile, X opens the
/// focused profile's edit screen (<see cref="ProfileEditor"/>), and its + tile, last, adds one (its name, then its
/// avatar). Before a game whose system asks (<c>profile_picker</c>) it chooses who plays that one game, with neither;
/// Back cancels the launch. The tiles are as large as the screen has room for, down to <see cref="MinSide"/>, and the
/// row scrolls only past that, the focus kept in view. Avatars are loaded off the main thread; the picker follows the
/// config as it changes (a profile added, renamed or removed).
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

    private readonly SettingsController _settings;
    private readonly Action<Profile> _chosen;
    private readonly Action? _cancelled;
    private readonly bool _manage;
    private readonly ScrollContainer _scroll;
    private readonly HBoxContainer _row;
    private readonly AvatarLoader _avatars;
    private readonly List<AvatarTile> _tiles = [];
    private Control? _focus;
    private bool _done;

    /// <param name="subtitle">Under the title: what the choice is for.</param>
    /// <param name="chosen">Gets the profile chosen; the picker has closed by then.</param>
    /// <param name="manage">The power menu's picker: the + tile, and X to edit a profile.</param>
    /// <param name="cancelled">Runs when it's closed without a choice.</param>
    public ProfilePicker(SettingsController settings, string subtitle, Action<Profile> chosen, bool manage, Action? cancelled = null)
        : base("Select a user.", new Vector2(Width(settings.Services.Config.Settings.Profiles.List.Count + (manage ? 1 : 0)), 0), dimBelow: true)
    {
        _settings = settings;
        _chosen = chosen;
        _cancelled = cancelled;
        _manage = manage;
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
        SetHints(manage ? ManageHints : ChooseHints);
        Build(settings.Services.Config);
        _settings.ConfigApplied += Build;
        Resized += FitTiles;
    }

    public override Control? DefaultFocus => _focus ?? base.DefaultFocus;

    public override bool Handle(NavCommand command)
    {
        if (command != NavCommand.Alternate || !_manage || GetViewport().GuiGetFocusOwner() is not AvatarTile tile
            || tile.GetMeta(ProfileMeta, string.Empty).AsString() is not { Length: > 0 } id
            || _settings.Services.Config.Settings.Profiles.List.FirstOrDefault(p => p.Id == id) is not { } profile)
        {
            return false;
        }

        ProfileEditor.Open(_settings, this, profile, Choose);
        return true;
    }

    public override void GoBack()
    {
        Close();
        if (!_done)
        {
            _done = true;
            _cancelled?.Invoke();
        }
    }

    public override void OnClosed()
    {
        _settings.ConfigApplied -= Build;
        _avatars.Clear();
    }

    private static readonly StringName ProfileMeta = "profile";

    /// <summary>The panel's width for <paramref name="tiles"/> full-size tiles, never less than the title's room; the frame is narrower where the screen is.</summary>
    private static float Width(int tiles) => Math.Max((tiles * (Side + (2 * AvatarTile.Padding) + Gap)) - Gap + Margins, 600);

    /// <summary>Main thread: a tile for each profile, the + tile, and the focus on the one it was on, else the current profile.</summary>
    private void Build(AppConfig config)
    {
        var profiles = config.Settings.Profiles;
        if (profiles.List.Count == 0)
        {
            // The last profile was removed from its edit screen.
            GoBack();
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
            add.Pressed += AddProfile;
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

    private void Choose(Profile profile)
    {
        if (_done)
        {
            return;
        }

        _done = true;
        GD.Print($"Profile picker: '{profile.Id}' chosen.");
        Close();
        _chosen(profile);
    }

    /// <summary>The + tile: the new profile's name, then its avatar. It's added to the row once it's saved.</summary>
    private void AddProfile() =>
        ProfileEditor.AskName(Layer, string.Empty, name => _settings.AddProfile(this, name, profile => Layer.Push(new AvatarChooser(_settings, profile))));
}
