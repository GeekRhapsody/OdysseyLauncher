using System;
using System.Globalization;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Platform;

namespace Launcher.App.Screens;

/// <summary>
/// The status indicators, top right: the current profile (only when there are profiles, A5 Profiles), the network
/// (Wi-Fi with its bars, a cable, or disconnected), the battery's charge (only on a device with one) and the time, each
/// switched on or off by <c>[ui]</c> in settings.toml. They're on their
/// own layer above the settings screens, so a change made there shows at once. The row is an
/// <see cref="HBoxContainer"/> growing leftwards from the right margin, which leaves hidden indicators out of its
/// layout: whatever is shown sits together against the right edge. The device's state comes from a
/// <see cref="DeviceStatusMonitor"/> (only when it changes); the clock is checked once a second in <see cref="Tick"/>,
/// and its text is made only when the minute changes.
/// <para>
/// Spike: their text is in the theme's font (<see cref="UiStyle.OverlayTheme"/>, as the text over the grids is), at
/// the size of a tabbed screen's heading, and in the colour of the heading shown: over the grids the focused title's
/// (<see cref="UiStyle.HeadingTitle"/>, with its shadow), and while a tabbed screen is open (<see cref="MatchScreenHeading"/>)
/// its heading's (the menus' text colour), in line with it.
/// </para>
/// </summary>
public sealed partial class StatusBar : CanvasLayer
{
    /// <summary>Above the settings screens (<see cref="UiLayer"/> is 4).</summary>
    public const int CanvasLayerIndex = 5;

    private const float Margin = 44;

    /// <summary>Over the grids, centred on the focused title (InfoOverlay's: 34 px, 26 from the top).</summary>
    private const float Top = 21;

    private const string IconFolder = "res://icons/status/";

    /// <summary>The avatar's rim, as a share of its side: about as wide as the icons' strokes.</summary>
    private const float AvatarBorder = 0.09f;

    /// <summary>No network: the menus' faint text before themes could set it (the indicators aren't a menu, A6 Menus).</summary>
    private static readonly Color OffColour = new("#5E6894");

    /// <summary>How faintly the Wi-Fi arcs a weak signal doesn't reach are drawn behind its bars (as phones do).</summary>
    private const float UnlitAlpha = 0.3f;

    /// <summary>Indexed by <see cref="BatteryLevel"/>, then the Wi-Fi bars 0–3, then off and the cable, then the profile.</summary>
    private static readonly string[] IconFiles =
    [
        "battery-full", "battery-medium", "battery-low", "battery-warning", "battery-charging",
        "wifi-zero", "wifi-low", "wifi-high", "wifi", "wifi-off", "ethernet-port", "user",
    ];

    private const int WifiIcons = 5;
    private const int WifiFullIcon = 8;
    private const int WifiOffIcon = 9;
    private const int WiredIcon = 10;
    private const int ProfileIcon = 11;

    private readonly HBoxContainer _row;
    private readonly LabelSettings _text;
    private bool _onScreen;
    private Color _colour = UiStyle.HeadingTitle;
    private Texture2D? _avatar;
    private readonly HBoxContainer _profile;
    private readonly Label _profileName;
    private readonly TextureRect _profileIcon;
    private readonly TextureRect _networkIcon;
    private readonly TextureRect _networkBars;
    private readonly HBoxContainer _battery;
    private readonly TextureRect _batteryIcon;
    private readonly Label _batteryText;
    private readonly Label _clock;
    private readonly string[] _percentTexts = new string[101];
    private readonly Texture2D?[] _icons;
    private UiSettings _settings = new();
    private DeviceStatus _status = DeviceStatus.Unknown;
    private string? _profileShown;
    private ShaderMaterial? _avatarMaterial;
    private double _sinceClockCheck;
    private int _shownMinute = -1;

    /// <param name="icons">From <see cref="LoadIcons"/>.</param>
    public StatusBar(Texture2D?[] icons)
    {
        Name = "StatusBar";
        Layer = CanvasLayerIndex;
        _icons = icons;

        // The theme's font, as the text over the grids has it: a Godot theme holding only that (UiStyle.SetFont keeps it current).
        var root = new Control { MouseFilter = Control.MouseFilterEnum.Ignore, Theme = UiStyle.OverlayTheme };
        root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(root);

        var row = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore, Alignment = BoxContainer.AlignmentMode.End };
        row.AddThemeConstantOverride("separation", 16);
        row.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopRight);
        row.GrowHorizontal = Control.GrowDirection.Begin;
        root.AddChild(row);
        _row = row;

        var text = new LabelSettings { FontSize = UiStyle.TitleSize, FontColor = Colors.White, ShadowColor = new Color(0, 0, 0, 0.6f), ShadowSize = 4, ShadowOffset = Vector2.Zero };
        _text = text;
        _profile = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore, Visible = false };
        _profile.AddThemeConstantOverride("separation", 5);
        _profileIcon = Icon();
        _profileIcon.Texture = icons[ProfileIcon];
        _profileIcon.Visible = _profileIcon.Texture is not null;
        _profile.AddChild(_profileIcon);
        _profileName = new Label { LabelSettings = text, MouseFilter = Control.MouseFilterEnum.Ignore, SizeFlagsVertical = Control.SizeFlags.ShrinkCenter };
        _profile.AddChild(_profileName);
        row.AddChild(_profile);

        _networkIcon = Icon();
        _networkIcon.Modulate = Colors.White;
        row.AddChild(_networkIcon);
        _networkBars = Icon();
        _networkBars.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        _networkIcon.AddChild(_networkBars);

        _battery = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore, Visible = false };
        _battery.AddThemeConstantOverride("separation", 5);
        _batteryIcon = Icon();
        _batteryIcon.Visible = true;
        _battery.AddChild(_batteryIcon);
        _batteryText = new Label { LabelSettings = text, MouseFilter = Control.MouseFilterEnum.Ignore, SizeFlagsVertical = Control.SizeFlags.ShrinkCenter };
        _battery.AddChild(_batteryText);
        row.AddChild(_battery);

        _clock = new Label { LabelSettings = text, MouseFilter = Control.MouseFilterEnum.Ignore, SizeFlagsVertical = Control.SizeFlags.ShrinkCenter, Visible = false };
        row.AddChild(_clock);
        Place();
    }

    public override void _EnterTree() => UiStyle.PaletteChanged += Place;

    public override void _ExitTree() => UiStyle.PaletteChanged -= Place;

    /// <summary>
    /// Main thread: a tabbed screen (the settings, a game's or a system's options) is open, or not. While one is, the
    /// indicators are its heading's colour, centred on its row and as far from the right edge as its rule ends.
    /// </summary>
    public void MatchScreenHeading(bool onScreen)
    {
        if (onScreen == _onScreen)
        {
            return;
        }

        _onScreen = onScreen;
        Place();
    }

    /// <summary>Where the row is and its colour: a tabbed screen's heading's (no shadow, as it has none), or the title's over the grids.</summary>
    private void Place()
    {
        var top = _onScreen ? UiPanel.ScreenTop : Top;
        _row.OffsetRight = -(_onScreen ? UiPanel.ScreenMargin : Margin);
        _row.OffsetTop = top;
        _row.OffsetBottom = top + UiPanel.HeadingHeight;
        _text.ShadowSize = _onScreen ? 0 : 4;

        _colour = _onScreen ? UiStyle.Text : UiStyle.HeadingTitle;
        _profileName.Modulate = _batteryText.Modulate = _clock.Modulate = _colour;
        _avatarMaterial = null;
        ShowAvatar(_avatar);
        Refresh();
    }

    /// <summary>Any thread but the main one: the icons, for the constructor (a missing one is null, and doesn't show).</summary>
    public static Texture2D?[] LoadIcons()
    {
        var icons = new Texture2D?[IconFiles.Length];
        for (var i = 0; i < icons.Length; i++)
        {
            icons[i] = ResourceLoader.Load<Texture2D>(IconFolder + IconFiles[i] + ".svg");
        }

        return icons;
    }

    /// <summary>Main thread: which indicators are switched on (<c>[ui]</c>).</summary>
    public void Apply(UiSettings settings)
    {
        _settings = settings;
        Refresh();
    }

    /// <summary>Main thread: the current profile's name, or null when there are no profiles.</summary>
    public void ShowProfile(string? name)
    {
        _profileShown = name;
        if (name is not null && _profileName.Text != name)
        {
            _profileName.Text = name;
        }

        Refresh();
    }

    /// <summary>
    /// Main thread: the current profile's avatar (P1) in its own colours, corners rounded, with a rim in the indicators'
    /// colour (as their icons and text are drawn), in place of the person icon; null puts the icon back. The caller owns
    /// the texture.
    /// </summary>
    public void ShowAvatar(Texture2D? avatar)
    {
        _avatar = avatar;
        _avatarMaterial ??= AvatarTextures.Bordered(_colour, AvatarBorder);
        _profileIcon.Texture = avatar ?? _icons[ProfileIcon];
        _profileIcon.Modulate = avatar is null ? _colour : Colors.White;
        _profileIcon.Material = avatar is null ? null : _avatarMaterial;
        _profileIcon.Visible = _profileIcon.Texture is not null;
    }

    /// <summary>Main thread: the device's state changed.</summary>
    public void Show(DeviceStatus status)
    {
        _status = status;
        Refresh();
    }

    /// <summary>Main thread, each frame: once a second, checks whether the minute has changed (no allocation until it has).</summary>
    public void Tick(double delta)
    {
        _sinceClockCheck += delta;
        if (_sinceClockCheck < 1 || !_clock.Visible)
        {
            return;
        }

        _sinceClockCheck = 0;
        UpdateClock(false);
    }

    private void UpdateClock(bool force)
    {
        var now = DateTime.Now;
        var minute = (now.Hour * 60) + now.Minute;
        if (!force && minute == _shownMinute)
        {
            return;
        }

        _shownMinute = minute;
        _clock.Text = now.ToString("t", CultureInfo.CurrentCulture);
    }

    private void Refresh()
    {
        _profile.Visible = _settings.ShowProfile && _profileShown is not null;
        var clock = _settings.ShowClock;
        if (clock && !_clock.Visible)
        {
            UpdateClock(true);
        }

        _clock.Visible = clock;

        var battery = _status.Battery;
        var showBattery = _settings.ShowBattery && battery.Present;
        if (showBattery)
        {
            var level = DeviceStatus.LevelOf(battery);
            SetIcon(_batteryIcon, (int)level);
            _batteryIcon.Modulate = level switch
            {
                BatteryLevel.Warning => UiStyle.Bad,
                BatteryLevel.Charging => UiStyle.Good,
                _ => _colour,
            };
            _batteryText.Visible = battery.Percent >= 0;
            if (battery.Percent >= 0)
            {
                _batteryText.Text = _percentTexts[battery.Percent] ??= battery.Percent.ToString(CultureInfo.CurrentCulture) + "%";
            }
        }

        _battery.Visible = showBattery;

        var network = _status.Network;
        var showNetwork = _settings.ShowNetwork && network.Kind != NetworkKind.Unknown;
        if (showNetwork)
        {
            // A Wi-Fi signal below full: every arc faintly, its bars over them.
            var bars = network.SignalBars is >= 0 and <= 3 ? network.SignalBars : 3;
            var partial = network.Kind == NetworkKind.Wireless && bars < 3;
            SetIcon(_networkIcon, network.Kind switch
            {
                NetworkKind.Wired => WiredIcon,
                NetworkKind.Wireless => WifiFullIcon,
                _ => WifiOffIcon,
            });
            _networkIcon.SelfModulate = partial ? new Color(_colour, UnlitAlpha) : network.Kind == NetworkKind.Disconnected ? OffColour : _colour;
            if (partial)
            {
                SetIcon(_networkBars, WifiIcons + bars);
                _networkBars.Modulate = _colour;
            }

            _networkBars.Visible = partial && _networkBars.Texture is not null;
        }

        _networkIcon.Visible = showNetwork && _networkIcon.Texture is not null;
        _batteryIcon.Visible = _batteryIcon.Texture is not null;
    }

    private void SetIcon(TextureRect rect, int index)
    {
        if (_icons[index] is { } texture && rect.Texture != texture)
        {
            rect.Texture = texture;
        }
    }

    private static TextureRect Icon() => new()
    {
        CustomMinimumSize = new Vector2(UiPanel.HeadingIconSize, UiPanel.HeadingIconSize),
        ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
        StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
        TextureFilter = CanvasItem.TextureFilterEnum.LinearWithMipmaps,
        SizeFlagsVertical = Control.SizeFlags.ShrinkCenter,
        MouseFilter = Control.MouseFilterEnum.Ignore,
        Visible = false,
    };
}
