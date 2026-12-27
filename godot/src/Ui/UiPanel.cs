using System;
using Godot;
using Launcher.App.Navigation;
using Launcher.Core.Theming;

namespace Launcher.App.Ui;

/// <summary>Where a panel sits on the screen.</summary>
public enum PanelPlacement
{
    Centre,

    /// <summary>Along the bottom (the on-screen keyboard, so the field it types into can stay in view).</summary>
    Bottom,

    /// <summary>The whole window, on black, with no header or hints (the game details screen's image and video viewer).</summary>
    FullScreen,

    /// <summary>
    /// The whole window, opaque, in the menus' colours: a heading along the top, <see cref="UiPanel.ScreenChrome"/>'s tabs
    /// down the left beside the content, and the hints along the bottom (spike: the settings screen in mkw-recomp's layout).
    /// </summary>
    Screen,

    /// <summary>
    /// <see cref="Screen"/> without the tabs, its content the whole width: for a page of the settings screen that's a
    /// grid of cards sized for it (a game's media, the art chooser).
    /// </summary>
    ScreenWide,
}

/// <summary>
/// One screen or dialog of the settings UI (M7), stacked on a <see cref="UiLayer"/>: a framed panel with a title, a
/// body the subclass fills, a status line and the controls' hints. Every panel is driven the same way: D-pad or
/// arrows move the focus, A or Enter activates, B or Escape goes back; the mouse clicks and scrolls, but there's no
/// button for going back (the launcher is for a pad). A panel can take commands first (<see cref="Handle"/>) for its own controls.
/// </summary>
public abstract partial class UiPanel : Control
{
    private readonly Label _title;
    private readonly Label _subtitle;

    /// <summary>The page's own heading row: its title and subtitle (on a Screen page, the subtitle alone).</summary>
    private readonly HBoxContainer _header;
    private readonly Label _status;
    private readonly HintBar _hints;
    private Vector2 _size;
    private readonly bool _bottom;
    private readonly Control? _holder;
    private double _statusClearAt = -1;
    private double _clock;
    private Hint[] _pageHints = [];
    private bool _onSidebar;

    /// <summary>A <see cref="PanelPlacement.Screen"/> page's column (its heading, body), which slides in; null elsewhere.</summary>
    private Control? _page;
    private double _entranceTime = -1;
    private int _entranceDirection;

    /// <summary>How far a page slides in from, in the UI's units.</summary>
    private const float EntranceDistance = 24;

    /// <summary>The heading along the top of a <see cref="PanelPlacement.Screen"/> page; null elsewhere.</summary>
    private Label? _screenHeading;
    private string? _footerContext;
    private bool _statusShown;

    /// <summary>The hints while the settings screen's tabs have the focus (spike).</summary>
    private static readonly Hint[] SidebarHints = [new("Open", Prompt.Accept), new("Close", Prompt.Back, Prompt.Menu)];

    /// <summary>The page's own frame in <see cref="PanelPlacement.Screen"/>: the panel colour, square, edge to edge.</summary>
    private static readonly StyleBoxFlat ScreenBox = UiStyle.Keep(MakeScreenBox());

    /// <summary>Black, in a panel's shape, under a dialog's frame on the settings screen.</summary>
    private static readonly StyleBoxFlat DialogBacking = new()
    {
        BgColor = Colors.Black,
        CornerRadiusTopLeft = 6,
        CornerRadiusTopRight = 6,
        CornerRadiusBottomLeft = 6,
        CornerRadiusBottomRight = 6,
    };

    /// <summary>
    /// While the settings screen is open (spike): the tabs a page in <see cref="PanelPlacement.Screen"/> shows down its
    /// left, made for each page as it's built. Null otherwise, and then no page is placed so.
    /// </summary>
    public static Func<UiPanel, TabSidebar?>? ScreenChrome { get; set; }

    /// <summary>A <see cref="PanelPlacement.Screen"/> page's margin at its sides, and above its heading.</summary>
    public const float ScreenMargin = 40;
    public const float ScreenTop = 16;

    /// <summary>The height of the heading's row along the top, and its icon's size (the status indicators match them).</summary>
    public const float HeadingHeight = 56;
    public const float HeadingIconSize = 26;

    /// <summary>
    /// While a <see cref="TabScreen"/> builds a tab's page that asks for it: the panel at the page's right (a game's
    /// cover, spike: Ozone's thumbnail bar). Null otherwise.
    /// </summary>
    public static Func<Control>? ScreenAside { get; set; }

    /// <summary>The settings screen's heading, which a page gets when no other screen set one.</summary>
    public static readonly (string Text, MenuIcon Icon) DefaultHeading = ("Settings", MenuIcon.Settings);

    /// <summary>The heading along the top of a <see cref="PanelPlacement.Screen"/> page: the open <see cref="TabScreen"/>'s.</summary>
    public static (string Text, MenuIcon Icon) ScreenHeading { get; set; } = DefaultHeading;

    /// <summary>
    /// A page's placement that isn't a list (spike): on the tabbed screen while one is open (<paramref name="wide"/>, a
    /// grid that needs the whole width, without the tabs), else centred.
    /// </summary>
    protected static PanelPlacement PagePlacement(bool wide = false) => ScreenChrome is null
        ? PanelPlacement.Centre
        : wide ? PanelPlacement.ScreenWide : PanelPlacement.Screen;

    protected UiPanel(string title, Vector2 size, PanelPlacement placement = PanelPlacement.Centre, bool dimBelow = false)
    {
        Name = GetType().Name;
        Theme = UiStyle.Theme;
        IsDialog = dimBelow;
        FullScreen = placement == PanelPlacement.FullScreen;
        Screen = placement is PanelPlacement.Screen or PanelPlacement.ScreenWide;
        SetAnchorsPreset(LayoutPreset.FullRect);
        MouseFilter = MouseFilterEnum.Ignore;

        if (dimBelow)
        {
            // A dialog over another panel: the panel below is darkened, and doesn't take clicks.
            var dim = new ColorRect { Color = UiStyle.Colour(MenuRole.DialogScrim), MouseFilter = MouseFilterEnum.Stop };
            dim.SetAnchorsPreset(LayoutPreset.FullRect);
            AddChild(dim);
        }

        if (FullScreen)
        {
            Frame = new PanelContainer { MouseFilter = MouseFilterEnum.Stop };
            Frame.SetAnchorsPreset(LayoutPreset.FullRect);
            Frame.AddThemeStyleboxOverride("panel", new StyleBoxFlat { BgColor = Colors.Black });
            AddChild(Frame);
        }
        else if (Screen)
        {
            // Black under the panel colour, which is a little translucent in every palette, so nothing shows through.
            var black = new ColorRect { Color = Colors.Black, MouseFilter = MouseFilterEnum.Stop };
            black.SetAnchorsPreset(LayoutPreset.FullRect);
            AddChild(black);
            // Not anchored: FitScreen sizes it to the window, or larger and scaled down when its content needs it.
            Frame = new PanelContainer { MouseFilter = MouseFilterEnum.Stop };
            Frame.AddThemeStyleboxOverride("panel", ScreenBox);
            AddChild(Frame);
            Resized += FitFrame;
            Frame.MinimumSizeChanged += FitFrame;
        }
        else
        {
            // Centred, or along the bottom in the middle. A frame wider or taller than the window makes the holder
            // grow about its middle (up, along the bottom), so it stays there while FitFrame scales it down.
            var holder = new MarginContainer
            {
                MouseFilter = MouseFilterEnum.Ignore,
                GrowHorizontal = GrowDirection.Both,
                GrowVertical = placement == PanelPlacement.Bottom ? GrowDirection.Begin : GrowDirection.Both,
            };
            holder.SetAnchorsPreset(LayoutPreset.FullRect);
            foreach (var side in (ReadOnlySpan<string>)["margin_top", "margin_bottom", "margin_left", "margin_right"])
            {
                holder.AddThemeConstantOverride(side, UiStyle.ScreenEdge);
            }

            AddChild(holder);
            _holder = holder;
            Frame = new PanelContainer
            {
                MouseFilter = MouseFilterEnum.Stop,
                SizeFlagsHorizontal = SizeFlags.ShrinkCenter,
                SizeFlagsVertical = placement == PanelPlacement.Bottom ? SizeFlags.ShrinkEnd : SizeFlags.ShrinkCenter,
            };
            if (dimBelow && ScreenChrome is not null)
            {
                // A dialog over a settings page (spike): black under its translucent frame, so the page's text doesn't show through.
                var backing = new PanelContainer
                {
                    MouseFilter = MouseFilterEnum.Ignore,
                    SizeFlagsHorizontal = Frame.SizeFlagsHorizontal,
                    SizeFlagsVertical = Frame.SizeFlagsVertical,
                };
                backing.AddThemeStyleboxOverride("panel", DialogBacking);
                holder.AddChild(backing);
                backing.AddChild(Frame);
            }
            else
            {
                holder.AddChild(Frame);
            }
            _size = size;
            _bottom = placement == PanelPlacement.Bottom;
            FitFrame();
            Resized += FitFrame;
            Frame.MinimumSizeChanged += FitFrame;
        }

        var column = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        column.AddThemeConstantOverride("separation", 10);
        Frame.AddChild(column);

        var header = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore, Visible = !FullScreen };
        _header = header;
        var headings = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        headings.AddThemeConstantOverride("separation", 0);
        header.AddChild(headings);
        _title = UiStyle.Label(title, Screen ? UiStyle.PageHeading : UiStyle.Title);
        _title.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        headings.AddChild(_title);
        _subtitle = UiStyle.Label(string.Empty, UiStyle.Subtitle);
        _subtitle.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        _subtitle.Visible = false;
        headings.AddChild(_subtitle);

        Body = new VBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        Body.AddThemeConstantOverride("separation", 6);

        _status = UiStyle.Label(string.Empty, new LabelSettings { FontSize = UiStyle.DetailSize, FontColor = UiStyle.Text }, wrap: true);
        _status.Visible = Screen;
        _hints = new HintBar(Screen ? UiStyle.ScreenHint : UiStyle.Hint);
        _hints.Visible = !FullScreen;

        if (Screen)
        {
            Sidebar = placement == PanelPlacement.Screen ? ScreenChrome?.Invoke(this) : null;
            BuildScreen(column, header);
            return;
        }

        column.AddChild(header);
        column.AddChild(Body);
        column.AddChild(_status);
        column.AddChild(_hints);
    }

    /// <summary>
    /// <see cref="PanelPlacement.Screen"/>'s layout: "Settings" along the top over a rule; the tabs, a rule and the
    /// page's own heading, body and status line; a rule; the hints. A tab's own page leaves its title out, as the tab
    /// beside it says it, and keeps its subtitle as a caption.
    /// </summary>
    private void BuildScreen(VBoxContainer column, HBoxContainer pageHeader)
    {
        column.AddThemeConstantOverride("separation", 0);
        var top = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore, CustomMinimumSize = new Vector2(0, HeadingHeight) };
        top.AddThemeConstantOverride("separation", 14);
        top.AddChild(new MenuIconView(ScreenHeading.Icon, MenuRole.Text, HeadingIconSize));
        // A tab's page has its tab beside it, so the heading is the screen's; a deeper page's is its own title (as Ozone's).
        var heading = UiStyle.Label(IsDeeperPage ? _title.Text : ScreenHeading.Text, UiStyle.Title);
        _screenHeading = heading;
        heading.SizeFlagsVertical = SizeFlags.ShrinkCenter;
        heading.SizeFlagsHorizontal = SizeFlags.ExpandFill;
        heading.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        top.AddChild(heading);
        column.AddChild(top);
        column.AddChild(ScreenRule(vertical: false));

        var middle = new HBoxContainer { SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        middle.AddThemeConstantOverride("separation", 0);
        column.AddChild(middle);
        if (Sidebar is not null)
        {
            var side = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore };
            side.AddThemeConstantOverride("margin_top", 18);
            side.AddThemeConstantOverride("margin_right", 20);
            side.AddChild(Sidebar);
            middle.AddChild(side);
            middle.AddChild(ScreenRule(vertical: true));
        }

        var content = new MarginContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        content.AddThemeConstantOverride("margin_left", Sidebar is null ? 0 : 24);
        content.AddThemeConstantOverride("margin_top", 12);
        content.AddThemeConstantOverride("margin_bottom", 12);
        middle.AddChild(content);
        // The page's column in a plain control, so it can slide in (PlayEntrance) without its container putting it back;
        // the holder keeps the column's minimum size, which FitScreen measures.
        var holder = new Control { MouseFilter = MouseFilterEnum.Ignore };
        content.AddChild(holder);
        var page = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        page.SetAnchorsPreset(LayoutPreset.FullRect);
        page.AddThemeConstantOverride("separation", 8);
        holder.AddChild(page);
        page.MinimumSizeChanged += () => holder.CustomMinimumSize = page.GetCombinedMinimumSize();
        _page = page;
        // The title is the heading along the top, so the row shows only with a subtitle, and takes no gap without one.
        _title.Visible = false;
        pageHeader.Visible = false;
        page.AddChild(pageHeader);
        page.AddChild(Body);
        if (!IsDeeperPage && ScreenAside?.Invoke() is { } aside)
        {
            // The page as far from the panel's rule as from the tabs' on its left.
            content.AddThemeConstantOverride("margin_right", 24);
            middle.AddChild(ScreenRule(vertical: true));
            var right = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore };
            right.AddThemeConstantOverride("margin_left", 24);
            right.AddThemeConstantOverride("margin_top", 18);
            right.AddChild(aside);
            middle.AddChild(right);
        }

        // The footer: the status line (or the page's context) at the left, the hints at the right.
        column.AddChild(ScreenRule(vertical: false));
        var foot = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore, CustomMinimumSize = new Vector2(0, 52) };
        foot.AddThemeConstantOverride("separation", 24);
        _status.SizeFlagsHorizontal = SizeFlags.ExpandFill;
        _status.SizeFlagsVertical = SizeFlags.ShrinkCenter;
        _status.MaxLinesVisible = 2;
        _status.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        foot.AddChild(_status);
        _hints.SizeFlagsVertical = SizeFlags.ShrinkCenter;
        foot.AddChild(_hints);
        column.AddChild(foot);
    }

    /// <summary>A <see cref="PanelPlacement.Screen"/> page that isn't a tab's own: its title is the heading.</summary>
    private bool IsDeeperPage => Sidebar is not { Focusable: true };

    /// <summary>A 1-pixel rule in the faint text colour: along the screen, or down it between the tabs and the page.</summary>
    private static ColorRect ScreenRule(bool vertical) => new()
    {
        Color = UiStyle.Faint,
        CustomMinimumSize = vertical ? new Vector2(1, 0) : new Vector2(0, 1),
        MouseFilter = MouseFilterEnum.Ignore,
    };

    private static StyleBoxFlat MakeScreenBox()
    {
        var box = new StyleBoxFlat { BgColor = UiStyle.PanelColour };
        box.ContentMarginLeft = box.ContentMarginRight = ScreenMargin;
        box.ContentMarginTop = ScreenTop;
        box.ContentMarginBottom = 4;
        return box;
    }

    /// <summary>
    /// The frame at the panel's size, or less where the window is smaller (the large UI size, A1 "UI size"): a panel's
    /// rows scroll, and its columns share what's left. What can't shrink (a keyboard's keys, a grid of thumbnails) is
    /// drawn smaller instead, as large as fits, about the window's middle (or the middle of its foot, along the bottom).
    /// The holder is what's scaled: a container resets its children's scale.
    /// </summary>
    private void FitFrame()
    {
        if (Screen)
        {
            FitScreen();
            return;
        }

        var room = Size - new Vector2(2 * UiStyle.ScreenEdge, 2 * UiStyle.ScreenEdgeY);
        if (_holder is null || room.X <= 0 || room.Y <= 0)
        {
            Frame.CustomMinimumSize = _size;
            return;
        }

        Frame.CustomMinimumSize = new Vector2(Math.Min(_size.X, room.X), Math.Min(_size.Y, room.Y));
        var needed = Frame.GetCombinedMinimumSize();
        var scale = Math.Min(1, Math.Min(room.X / Math.Max(needed.X, 1), room.Y / Math.Max(needed.Y, 1)));
        var grown = new Vector2(Math.Max(Size.X, needed.X + (2 * UiStyle.ScreenEdge)), Math.Max(Size.Y, needed.Y + (2 * UiStyle.ScreenEdge)));
        _holder.Scale = new Vector2(scale, scale);
        _holder.PivotOffset = new Vector2(grown.X / 2, _bottom ? grown.Y : grown.Y / 2);
    }

    /// <summary>
    /// <see cref="PanelPlacement.Screen"/>'s page at the window's size, or drawn smaller where what can't shrink is wider
    /// or taller than the window (a grid of cards at the large UI size), as a centred frame is.
    /// </summary>
    private void FitScreen()
    {
        if (Size.X <= 0 || Size.Y <= 0)
        {
            return;
        }

        var needed = Frame.GetCombinedMinimumSize();
        var scale = Math.Min(1, Math.Min(Size.X / Math.Max(needed.X, 1), Size.Y / Math.Max(needed.Y, 1)));
        Frame.Scale = new Vector2(scale, scale);
        Frame.Size = Size / scale;
    }

    /// <summary>
    /// Main thread: the panel's size from now on, for one whose content changes while it's open (the profile picker's
    /// tiles); fitted to the window as the constructor's is.
    /// </summary>
    protected void SetFrameSize(Vector2 size)
    {
        _size = size;
        FitFrame();
    }

    /// <summary>The frame around the panel's content.</summary>
    protected PanelContainer Frame { get; }

    /// <summary>Where subclasses put their content.</summary>
    protected VBoxContainer Body { get; }

    /// <summary>
    /// A dialog shows over the panel below it (dimmed); a page replaces it, since two translucent frames would show
    /// through each other.
    /// </summary>
    public bool IsDialog { get; }

    /// <summary>The panel fills the window (<see cref="PanelPlacement.FullScreen"/>): the status indicators step aside for it.</summary>
    public bool FullScreen { get; }

    /// <summary>The panel is a page of the settings screen (<see cref="PanelPlacement.Screen"/>).</summary>
    public bool Screen { get; }

    /// <summary>The settings screen's tabs beside the page (<see cref="PanelPlacement.Screen"/>), or null.</summary>
    public TabSidebar? Sidebar { get; }

    /// <summary>Where the page's own focusable controls are: everything but <see cref="Sidebar"/>.</summary>
    internal Control ContentRoot => Body;

    /// <summary>The focus in the page when it left for <see cref="Sidebar"/>, given back when it returns.</summary>
    internal Control? ContentFocus { get; set; }

    /// <summary>The layer showing this panel; set when it's pushed.</summary>
    public UiLayer Layer { get; internal set; } = null!;

    /// <summary>True while the panel takes typing from the physical keyboard, so only gamepads navigate.</summary>
    public virtual bool CapturesKeyboard => false;

    /// <summary>Menu doesn't close it, nor anything below it: only a choice does (the start-up picker, P2).</summary>
    public virtual bool Pinned => false;

    /// <summary>The grid stays in view round the panel, only a little darker, and its text with it (the savestate picker).</summary>
    public virtual bool KeepsGrid => false;

    /// <summary>The control focused when the panel is shown (and when focus is lost).</summary>
    public virtual Control? DefaultFocus => FirstFocusable(Body);

    /// <summary>The focus when another panel was pushed over this one, restored when it closes.</summary>
    internal Control? LastFocus { get; set; }

    public string Heading
    {
        get => _title.Text;
        set
        {
            _title.Text = value;
            if (_screenHeading is { } heading && IsDeeperPage)
            {
                heading.Text = value;
            }
        }
    }

    /// <summary>A tab's page: shows <see cref="ScreenHeading"/> again, once it's changed.</summary>
    internal void ShowScreenHeading()
    {
        if (_screenHeading is { } heading && !IsDeeperPage)
        {
            heading.Text = ScreenHeading.Text;
        }
    }

    /// <summary>
    /// What the page is about, in the footer's left while there's no status (a game's system and file); on a
    /// <see cref="PanelPlacement.Screen"/> page only.
    /// </summary>
    public string? FooterContext
    {
        get => _footerContext;
        set
        {
            _footerContext = value;
            if (!_statusShown)
            {
                ShowStatusLine(null, UiStyle.Text);
            }
        }
    }

    public string? Subtitle
    {
        get => _subtitle.Visible ? _subtitle.Text : null;
        set
        {
            _subtitle.Text = value ?? string.Empty;
            _subtitle.Visible = !string.IsNullOrEmpty(value);
            if (Screen)
            {
                _header.Visible = _subtitle.Visible;
            }
        }
    }

    /// <summary>Takes a command before the layer's own handling (focus moves, accept, back). True when it was used.</summary>
    public virtual bool Handle(NavCommand command) => false;

    /// <summary>Once a frame while the panel is on top.</summary>
    public virtual void Tick(double delta)
    {
        _clock += delta;
        if (_entranceTime >= 0)
        {
            _entranceTime += delta;
            ShowEntrance();
        }

        if (_statusClearAt >= 0 && _clock >= _statusClearAt)
        {
            _statusClearAt = -1;
            _statusShown = false;
            ShowStatusLine(null, UiStyle.Text);
        }
    }

    /// <summary>Called when the panel is on top again, after a panel over it closed.</summary>
    public virtual void OnRevealed()
    {
    }

    /// <summary>Called once, after the panel has been taken off the layer.</summary>
    public virtual void OnClosed()
    {
    }

    /// <summary>B or Escape: closes the panel unless a subclass does something else first.</summary>
    public virtual void GoBack() => Close();

    public void Close() => Layer?.Pop(this);

    /// <summary>The controls' hints; a pad's buttons while the panel takes typing from the keyboard (<see cref="CapturesKeyboard"/>).</summary>
    protected void SetHints(Hint[] hints)
    {
        _pageHints = hints;
        if (!_onSidebar)
        {
            _hints.Show(hints, padOnly: CapturesKeyboard);
        }
    }

    /// <summary>The settings screen's tabs took the focus (true) or gave it back to the page: their hints, or the page's.</summary>
    public void ShowSidebarHints(bool onSidebar)
    {
        _onSidebar = onSidebar;
        _hints.Show(onSidebar ? SidebarHints : _pageHints, padOnly: CapturesKeyboard);
    }

    /// <summary>
    /// A line above the hints (on a <see cref="PanelPlacement.Screen"/> page, at the footer's left); cleared after
    /// <paramref name="seconds"/> (0 keeps it).
    /// </summary>
    public void ShowStatus(string? text, Color? colour = null, double seconds = 0)
    {
        _statusShown = !string.IsNullOrEmpty(text);
        ShowStatusLine(text, colour ?? UiStyle.Text);
        _statusClearAt = seconds > 0 ? _clock + seconds : -1;
    }

    /// <summary>The status, or with none the page's <see cref="FooterContext"/>, dim.</summary>
    private void ShowStatusLine(string? text, Color colour)
    {
        if (string.IsNullOrEmpty(text) && _footerContext is { } context)
        {
            (text, colour) = (context, UiStyle.Dim);
        }

        // On a Screen page the line stays, empty, so it keeps the hints at the footer's right.
        _status.Visible = Screen || !string.IsNullOrEmpty(text);
        _status.Text = text ?? string.Empty;
        _status.LabelSettings.FontColor = colour;
    }

    /// <summary>
    /// Main thread: a <see cref="PanelPlacement.Screen"/> page's column fades in, sliding from the right
    /// (<paramref name="direction"/> 1: a page opened over another), the left (-1: one shown again as the page over it
    /// closed) or not at all (0: a tab switched to, or a screen's first page), as Ozone's list does (<see cref="UiMotion"/>).
    /// The heading, the tabs and the footer stay still.
    /// </summary>
    public void PlayEntrance(int direction)
    {
        if (_page is null)
        {
            return;
        }

        _entranceDirection = direction;
        _entranceTime = 0;
        ShowEntrance();
    }

    private void ShowEntrance()
    {
        if (_page is null)
        {
            return;
        }

        var t = _entranceTime / UiMotion.Duration;
        var offset = EntranceDistance * _entranceDirection * (1 - UiMotion.EaseOutQuad(t));
        _page.Modulate = new Color(1, 1, 1, UiMotion.EaseOutCirc(t));
        _page.OffsetLeft = offset;
        _page.OffsetRight = offset;
        if (t >= 1)
        {
            _entranceTime = -1;
        }
    }

    /// <summary>From <see cref="Sidebar"/> into the page: where the focus was in it, else its default.</summary>
    public void FocusContent()
    {
        (ContentFocus is { } last && IsInstanceValid(last) && last.IsVisibleInTree() && Body.IsAncestorOf(last) ? last : DefaultFocus)?.GrabFocus();
    }

    public void FocusDefault()
    {
        (LastFocus is { } last && IsInstanceValid(last) && last.IsVisibleInTree() && IsAncestorOf(last) ? last : DefaultFocus)?.GrabFocus();
    }

    /// <summary>The first control under <paramref name="root"/> that can take focus, depth first.</summary>
    public static Control? FirstFocusable(Node root)
    {
        foreach (var child in root.GetChildren())
        {
            if (child is Control { Visible: true } control)
            {
                if (control.FocusMode == FocusModeEnum.All)
                {
                    return control;
                }

                if (FirstFocusable(control) is { } inner)
                {
                    return inner;
                }
            }
        }

        return null;
    }

    /// <summary>The last control under <paramref name="root"/> that can take focus.</summary>
    public static Control? LastFocusable(Node root)
    {
        var children = root.GetChildren();
        for (var i = children.Count - 1; i >= 0; i--)
        {
            if (children[i] is Control { Visible: true } control)
            {
                if (LastFocusable(control) is { } inner)
                {
                    return inner;
                }

                if (control.FocusMode == FocusModeEnum.All)
                {
                    return control;
                }
            }
        }

        return null;
    }
}
