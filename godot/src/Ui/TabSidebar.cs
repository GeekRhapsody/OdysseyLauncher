using System;
using System.Collections.Generic;
using Godot;
using Launcher.Core.Theming;

namespace Launcher.App.Ui;

/// <summary>One tab down the settings screen's left side: its icon and name, and a rule above it to start a group.</summary>
public readonly record struct SidebarTab(string Title, MenuIcon Icon, bool GroupStart = false);

/// <summary>
/// The settings screen's tabs down its left side (spike: mkw-recomp's layout), each an icon and a name; the current
/// one has a bar in the accent colour at its left, and its icon and name in the accent colour. Every page of the settings
/// shows it (<see cref="UiPanel.ScreenChrome"/>), but only a tab's own page can focus it: there, moving the focus onto a tab
/// selects it, and A or right goes into its page. Deeper pages show it with their tab marked, as where they are.
/// </summary>
public sealed partial class TabSidebar : VBoxContainer
{
    private const float Width = 260;
    private const float TabHeight = 50;
    private const float IconSize = 22;
    private const float BarWidth = 3;

    private static readonly StringName FocusStyle = "focus";
    private static readonly StyleBoxEmpty NoFocus = new();

    private readonly List<Button> _tabs = [];
    private readonly int _current;
    private readonly string? _currentTitle;
    private readonly Callable _hideIfLeft;

    // The gliding highlight (spike, as a tabbed screen's list has: UiMotion): where it's drawn and where it set off from.
    private Control? _cursorTarget;
    private Rect2 _cursorFrom;
    private Rect2 _cursorDrawn;
    private double _cursorTime = -1;
    private bool _cursorShown;

    /// <param name="selected">The focus moved onto a tab (its index); null when the sidebar can't be focused.</param>
    /// <param name="entered">A, or a click, on a tab: into its page.</param>
    /// <param name="focused">The focus came onto a tab (true) or left one (false), for the hints.</param>
    public TabSidebar(IReadOnlyList<SidebarTab> tabs, int current, Action<int>? selected, Action? entered, Action<bool>? focused)
    {
        ArgumentNullException.ThrowIfNull(tabs);
        _current = current;
        _currentTitle = current >= 0 && current < tabs.Count ? tabs[current].Title : null;
        Focusable = selected is not null;
        CustomMinimumSize = new Vector2(Width, 0);
        MouseFilter = MouseFilterEnum.Ignore;
        AddThemeConstantOverride("separation", 4);
        _hideIfLeft = Callable.From(HideIfLeft);
        SetProcess(false);

        for (var i = 0; i < tabs.Count; i++)
        {
            var tab = tabs[i];
            if (tab.GroupStart && i > 0)
            {
                AddChild(Rule());
            }

            var button = Tab(tab, i == current);
            if (selected is not null)
            {
                var index = i;
                button.FocusEntered += () => selected(index);
                button.FocusEntered += () => Aim(button);
                button.FocusExited += () => _hideIfLeft.CallDeferred();
                button.AddThemeStyleboxOverride(FocusStyle, NoFocus);
            }

            if (entered is not null)
            {
                button.Pressed += entered;
            }

            if (focused is not null)
            {
                // Leaving one tab for another comes as an exit then an entry, in the same frame.
                button.FocusEntered += () => focused(true);
                button.FocusExited += () => focused(false);
            }

            _tabs.Add(button);
            AddChild(button);
        }
    }

    /// <summary>The highlight glides to <paramref name="tab"/> from where it's drawn, or appears there if it wasn't.</summary>
    private void Aim(Control tab)
    {
        _cursorTarget = tab;
        _cursorFrom = _cursorShown ? _cursorDrawn : tab.GetRect();
        _cursorDrawn = _cursorFrom;
        _cursorTime = _cursorShown ? 0 : -1;
        _cursorShown = true;
        SetProcess(true);
        QueueRedraw();
    }

    /// <summary>After a tab lost the focus: hidden unless another tab took it in the same frame.</summary>
    private void HideIfLeft()
    {
        foreach (var tab in _tabs)
        {
            if (tab.HasFocus())
            {
                return;
            }
        }

        _cursorTarget = null;
        _cursorShown = false;
        SetProcess(false);
        QueueRedraw();
    }

    /// <summary>While the highlight shows: its next step toward its tab (only processing then).</summary>
    public override void _Process(double delta)
    {
        if (_cursorTarget is not { } target)
        {
            SetProcess(false);
            return;
        }

        var live = target.GetRect();
        var drawn = live;
        if (_cursorTime >= 0)
        {
            _cursorTime += delta;
            var t = UiMotion.EaseOutQuad(_cursorTime / UiMotion.Duration);
            drawn = new Rect2(_cursorFrom.Position.Lerp(live.Position, t), _cursorFrom.Size.Lerp(live.Size, t));
            if (_cursorTime >= UiMotion.Duration)
            {
                _cursorTime = -1;
            }
        }

        if (drawn != _cursorDrawn)
        {
            _cursorDrawn = drawn;
            QueueRedraw();
        }
    }

    public override void _Draw()
    {
        if (_cursorShown)
        {
            DrawStyleBox(UiStyle.Focused, _cursorDrawn);
        }
    }

    /// <summary>The sidebar takes the focus (a tab's own page); otherwise it only shows where the page is.</summary>
    public bool Focusable { get; }

    /// <summary>The current tab's name, or null for none.</summary>
    public string? CurrentTitle => _currentTitle;

    /// <summary>The current tab's button, where the focus comes back to the sidebar (a focusable sidebar always has one).</summary>
    public Control CurrentTab => _tabs[_current];

    /// <summary>The focus to the current tab (not the tab nearest the focus, which would select another).</summary>
    public void FocusTab()
    {
        if (Focusable)
        {
            _tabs[_current].GrabFocus();
        }
    }

    private Button Tab(SidebarTab tab, bool current)
    {
        var button = new Button
        {
            FocusMode = Focusable ? FocusModeEnum.All : FocusModeEnum.None,
            MouseFilter = Focusable ? MouseFilterEnum.Stop : MouseFilterEnum.Ignore,
            CustomMinimumSize = new Vector2(0, TabHeight),
            ClipContents = true,
        };

        var line = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        line.SetAnchorsPreset(LayoutPreset.FullRect);
        line.AddThemeConstantOverride("separation", 14);
        button.AddChild(line);

        var bar = new ColorRect
        {
            Color = UiStyle.Accent,
            CustomMinimumSize = new Vector2(BarWidth, 0),
            SizeFlagsVertical = SizeFlags.Fill,
            MouseFilter = MouseFilterEnum.Ignore,
            SelfModulate = current ? Colors.White : Colors.Transparent,
        };
        line.AddChild(bar);

        line.AddChild(new MenuIconView(tab.Icon, current ? MenuRole.Accent : MenuRole.Text, IconSize));
        var label = UiStyle.Label(tab.Title, new LabelSettings { FontSize = UiStyle.RowSize, FontColor = current ? UiStyle.Accent : UiStyle.Text });
        label.SizeFlagsVertical = SizeFlags.ShrinkCenter;
        label.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        label.SizeFlagsHorizontal = SizeFlags.ExpandFill;
        line.AddChild(label);
        return button;
    }

    private static Control Rule()
    {
        var holder = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore };
        holder.AddThemeConstantOverride("margin_top", 8);
        holder.AddThemeConstantOverride("margin_bottom", 8);
        holder.AddThemeConstantOverride("margin_left", 12);
        holder.AddThemeConstantOverride("margin_right", 12);
        holder.AddChild(new ColorRect { Color = UiStyle.Faint, CustomMinimumSize = new Vector2(0, 1), MouseFilter = MouseFilterEnum.Ignore });
        return holder;
    }
}
