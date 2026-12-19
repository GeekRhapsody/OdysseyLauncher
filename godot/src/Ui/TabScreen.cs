using System;
using System.Collections.Generic;

namespace Launcher.App.Ui;

/// <summary>One tab of a <see cref="TabScreen"/>: its place down the side, and its page, built when it's shown.</summary>
public sealed record ScreenTab(SidebarTab Tab, Func<UiPanel> Page);

/// <summary>
/// A full-screen page with tabs down its left side (spike: mkw-recomp's layout): the settings, a system's options, a
/// game's. It opens on a tab with the focus on the tabs; moving the focus onto another tab shows that tab's page in a
/// moment (a held direction passes through the tabs without building each one), and A or right goes into the page. B in a
/// page goes back to its tab, and B on a tab closes the screen, as Menu does anywhere. Pages opened from a tab's page fill
/// the same screen with the tabs only shown, theirs marked. The screen's heading and tabs are set while it's open
/// (<see cref="UiPanel.ScreenChrome"/>, <see cref="UiPanel.ScreenHeading"/>), and dropped when the layer's last panel closes.
/// </summary>
public sealed class TabScreen
{
    /// <summary>How long the focus rests on a tab before its page is built.</summary>
    private const double SelectDelaySeconds = 0.12;

    private readonly UiLayer _layer;
    private readonly string _heading;
    private readonly MenuIcon _icon;
    private readonly List<SidebarTab> _tabs = [];
    private readonly List<Func<UiPanel>> _pages = [];
    private int _current;
    private bool _makingTabPage;
    private UiPanel? _page;
    private int _selection;

    public TabScreen(UiLayer layer, string heading, MenuIcon icon, IReadOnlyList<ScreenTab> tabs)
    {
        ArgumentNullException.ThrowIfNull(tabs);
        _layer = layer;
        _heading = heading;
        _icon = icon;
        foreach (var tab in tabs)
        {
            _tabs.Add(tab.Tab);
            _pages.Add(tab.Page);
        }
    }

    /// <summary>Main thread: shows the screen on its <paramref name="first"/> tab, the focus on the tab.</summary>
    public UiPanel Open(int first = 0)
    {
        UiPanel.ScreenChrome = Chrome;
        UiPanel.ScreenHeading = (_heading, _icon);
        _current = Math.Clamp(first, 0, _tabs.Count - 1);
        var page = MakeTabPage(_current);
        _page = page;
        _layer.Push(page);
        return page;
    }

    /// <summary>
    /// Main thread: a page on the same full screen with no tabs, under <paramref name="heading"/> (Favourites' options,
    /// which are one short list).
    /// </summary>
    public static T OpenAlone<T>(UiLayer layer, string heading, MenuIcon icon, Func<T> make)
        where T : UiPanel
    {
        ArgumentNullException.ThrowIfNull(layer);
        ArgumentNullException.ThrowIfNull(make);
        UiPanel.ScreenChrome = static _ => null;
        UiPanel.ScreenHeading = (heading, icon);
        var page = make();
        layer.Push(page);
        return page;
    }

    /// <summary>A page's tabs, as it's built: focusable on the page a tab opens (<see cref="MakeTabPage"/>), only shown on the pages opened from it.</summary>
    private TabSidebar Chrome(UiPanel page)
    {
        if (!_makingTabPage)
        {
            return new TabSidebar(_tabs, _current, null, null, null);
        }

        _makingTabPage = false;
        return new TabSidebar(_tabs, _current, Select, page.FocusContent, page.ShowSidebarHints);
    }

    /// <summary>The <paramref name="index"/>th tab's page, opening with the focus on its tab.</summary>
    private UiPanel MakeTabPage(int index)
    {
        _makingTabPage = true;
        var page = _pages[index]();
        _makingTabPage = false;
        page.LastFocus = page.Sidebar?.CurrentTab;
        return page;
    }

    /// <summary>The focus moved onto a tab: its page replaces the one shown once the focus has rested there.</summary>
    private void Select(int index)
    {
        var selection = ++_selection;
        if (index == _current)
        {
            return;
        }

        _layer.GetTree().CreateTimer(SelectDelaySeconds).Timeout += () => Show(index, selection);
    }

    private void Show(int index, int selection)
    {
        if (selection != _selection || _page is not { } shown || _layer.Top != shown || index == _current)
        {
            return;
        }

        _current = index;
        var page = MakeTabPage(index);
        _page = page;
        _layer.Replace(shown, page);
    }
}
