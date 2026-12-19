using System;
using System.Collections.Generic;
using Launcher.App.Ui;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>
/// The settings screen (spike: mkw-recomp's layout, replacing the list of pages that was <c>SettingsHome</c>): the whole
/// window, with its pages' tabs down the left side and the tab's page beside them. It opens on the first tab, focused;
/// moving the focus onto another tab shows that tab's page in a moment (a held direction passes through the tabs without
/// building each one), and A or right goes into the page. B in a page goes back to its tab, and B on a tab closes the
/// settings, as Menu does anywhere. Pages opened from a page fill the same screen, their tab marked. A User (P2, A5
/// Profiles "Roles") changes nothing that's everyone's, so it has only Profiles and About.
/// <para>
/// A system's options from the grids (X on its card, or Menu in its games) and Favourites' and All games' are the same
/// screen, opened on that page alone (<see cref="OpenPage{T}"/>): the tabs show with Systems marked, but don't take the
/// focus, so B goes straight back to the grid.
/// </para>
/// </summary>
public sealed class SettingsScreen
{
    /// <summary>How long the focus rests on a tab before its page is built.</summary>
    private const double SelectDelaySeconds = 0.12;

    private readonly SettingsController _settings;
    private readonly List<SidebarTab> _tabs = [];
    private readonly List<Func<UiPanel>> _pages = [];
    private int _current;
    private bool _makingTabPage;
    private UiPanel? _page;
    private int _selection;

    public SettingsScreen(SettingsController settings)
    {
        _settings = settings;
        _settings.Layer.AllClosed += () => UiPanel.ScreenChrome = null;
    }

    /// <summary>Main thread: shows the screen on its first tab, the focus on the tab.</summary>
    public UiPanel Open()
    {
        BuildTabs();
        UiPanel.ScreenChrome = Chrome;
        _current = 0;
        var page = MakeTabPage(0);
        _page = page;
        _settings.Layer.Push(page);
        return page;
    }

    /// <summary>
    /// Main thread: shows the page <paramref name="make"/> builds on the screen by itself, <paramref name="tab"/> marked
    /// (none if a User hasn't that tab) and the tabs only shown.
    /// </summary>
    public T OpenPage<T>(Func<T> make, MenuIcon tab)
        where T : UiPanel
    {
        BuildTabs();
        UiPanel.ScreenChrome = Chrome;
        _current = _tabs.FindIndex(t => t.Icon == tab);
        _page = null;
        var page = make();
        _settings.Layer.Push(page);
        return page;
    }

    private void BuildTabs()
    {
        _tabs.Clear();
        _pages.Clear();
        var settings = _settings;
        if (settings.Services.Config.Settings.Profiles.Rules.Allows(AdminRight.Settings))
        {
            Add(new("Library", MenuIcon.Library), () => new LibraryPage(settings));
            Add(new("Systems", MenuIcon.Systems), () => new SystemsPage(settings));
            Add(new("Emulators", MenuIcon.Emulators), () => new EmulatorsPage(settings));
            Add(new("Scraping", MenuIcon.Scraping), () => new ScrapingPage(settings));
            Add(new("Appearance", MenuIcon.Appearance, GroupStart: true), () => new AppearancePage(settings));
            Add(new("Interface", MenuIcon.Interface), () => new InterfacePage(settings));
            Add(new("Graphics", MenuIcon.Graphics), () => new GraphicsPage(settings));
        }
        else
        {
            Add(new("Profiles", MenuIcon.Profiles), () => new ProfilesPage(settings));
        }

        Add(new("About", MenuIcon.About, GroupStart: true), () => new AboutPage(settings));
    }

    private void Add(SidebarTab tab, Func<UiPanel> page)
    {
        _tabs.Add(tab);
        _pages.Add(page);
    }

    /// <summary>
    /// A settings page's tabs, as it's built: focusable on the page a tab opens (<see cref="MakeTabPage"/>), only shown
    /// on the pages opened from it.
    /// </summary>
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

        _settings.Layer.GetTree().CreateTimer(SelectDelaySeconds).Timeout += () => Show(index, selection);
    }

    private void Show(int index, int selection)
    {
        var layer = _settings.Layer;
        if (selection != _selection || _page is not { } shown || layer.Top != shown || index == _current)
        {
            return;
        }

        _current = index;
        var page = MakeTabPage(index);
        _page = page;
        layer.Replace(shown, page);
    }
}
