using System;
using System.Collections.Generic;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;

namespace Launcher.App.Settings;

/// <summary>
/// The profile picker (P1, A5 Profiles), in the Nintendo Switch's style: "Select a user." over a row of each profile's
/// avatar with its name under it, the focused one outlined. From the power menu it switches profile, and its + tile,
/// last, adds one (its name, then its avatar). Before a game whose system asks (<c>profile_picker</c>) it chooses who
/// plays that one game, with no + tile; Back cancels the launch. The row scrolls when the tiles don't fit, the focus kept
/// in view. Avatars are loaded off the main thread; the picker follows the config as it changes (a profile added).
/// </summary>
public sealed partial class ProfilePicker : UiPanel
{
    private const float Side = 168;
    private const int Gap = 24;

    private static readonly Hint[] Hints = [new("Choose", Prompt.Accept), new("Cancel", Prompt.Back)];

    private readonly SettingsController _settings;
    private readonly Action<Profile> _chosen;
    private readonly Action? _cancelled;
    private readonly bool _canAdd;
    private readonly HBoxContainer _row;
    private readonly AvatarLoader _avatars;
    private Control? _focus;
    private bool _done;

    /// <param name="subtitle">Under the title: what the choice is for.</param>
    /// <param name="chosen">Gets the profile chosen; the picker has closed by then.</param>
    /// <param name="canAdd">Whether the + tile is there.</param>
    /// <param name="cancelled">Runs when it's closed without a choice.</param>
    public ProfilePicker(SettingsController settings, string subtitle, Action<Profile> chosen, bool canAdd, Action? cancelled = null)
        : base("Select a user.", new Vector2(Width(settings.Services.Config.Settings.Profiles.List.Count + (canAdd ? 1 : 0)), 0), dimBelow: true)
    {
        _settings = settings;
        _chosen = chosen;
        _cancelled = cancelled;
        _canAdd = canAdd;
        _avatars = new AvatarLoader(settings.Ui.Queue, settings.Services.Paths.DataDir);
        Subtitle = subtitle;

        var scroll = new ScrollContainer
        {
            HorizontalScrollMode = ScrollContainer.ScrollMode.Auto,
            VerticalScrollMode = ScrollContainer.ScrollMode.Disabled,
            FollowFocus = true,
            MouseFilter = MouseFilterEnum.Pass,
            CustomMinimumSize = new Vector2(0, Side + 80),
        };
        Body.AddChild(scroll);
        var margins = new MarginContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        foreach (var side in (ReadOnlySpan<string>)["margin_left", "margin_right", "margin_top"])
        {
            // Room for the focused tile's outline, clear of the scroll's edges.
            margins.AddThemeConstantOverride(side, 6);
        }

        scroll.AddChild(margins);
        _row = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center, MouseFilter = MouseFilterEnum.Ignore };
        _row.AddThemeConstantOverride("separation", Gap);
        margins.AddChild(_row);
        SetHints(Hints);
        Build(settings.Services.Config);
        _settings.ConfigApplied += Build;
    }

    public override Control? DefaultFocus => _focus ?? base.DefaultFocus;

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

    /// <summary>The panel's width for <paramref name="tiles"/> tiles: as wide as they are, from the title's room to the screen's.</summary>
    private static float Width(int tiles) => Math.Clamp((tiles * (Side + 16 + Gap)) - Gap + 80, 600, 1220);

    /// <summary>Main thread: a tile for each profile, the + tile, and the focus on the current profile.</summary>
    private void Build(AppConfig config)
    {
        var profiles = config.Settings.Profiles;
        var focusedId = (GetViewport()?.GuiGetFocusOwner() as AvatarTile)?.GetMeta("profile", string.Empty).AsString();
        foreach (var child in _row.GetChildren())
        {
            _row.RemoveChild(child);
            child.QueueFree();
        }

        _focus = null;
        var tiles = new List<(Profile Profile, AvatarTile Tile)>();
        foreach (var profile in profiles.List)
        {
            var tile = new AvatarTile(Side, profile.Name);
            tile.SetMeta("profile", profile.Id);
            tile.Pressed += () => Choose(profile);
            _row.AddChild(tile);
            tiles.Add((profile, tile));
            if (profile.Id == focusedId || (_focus is null && profile == profiles.Current))
            {
                _focus = tile;
            }
        }

        if (_canAdd)
        {
            var add = new AvatarTile(Side, "Add a user", plus: true);
            add.Pressed += Add;
            _row.AddChild(add);
        }

        if (IsInsideTree())
        {
            _focus?.CallDeferred(Control.MethodName.GrabFocus);
        }

        _avatars.Load(tiles, static (tile, texture) => tile.SetTexture(texture));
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
    private void Add() =>
        OnScreenKeyboard.Open(Layer, new KeyboardRequest(
            "Who's joining?",
            string.Empty,
            name => _settings.AddProfile(this, name.Trim(), profile => Layer.Push(new AvatarChooser(_settings, profile))),
            Placeholder: "Their name",
            Validate: value => string.IsNullOrWhiteSpace(value) ? "Type a name." : null));
}
