using System.Collections.Generic;
using Launcher.App.Ui;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>
/// The settings screen (spike: mkw-recomp's layout, replacing the list of pages that was <c>SettingsHome</c>): a
/// <see cref="TabScreen"/> whose tabs are the settings' pages. A User (P2, A5 Profiles "Roles") changes nothing that's
/// everyone's, so it has only Profiles and About.
/// </summary>
public static class SettingsScreen
{
    /// <summary>Main thread: shows the settings on their first tab.</summary>
    public static UiPanel Open(SettingsController settings)
    {
        var tabs = new List<ScreenTab>();
        if (settings.Services.Config.Settings.Profiles.Rules.Allows(AdminRight.Settings))
        {
            tabs.Add(new(new("Library", MenuIcon.Library), () => new LibraryPage(settings)));
            tabs.Add(new(new("Systems", MenuIcon.Systems), () => new SystemsPage(settings)));
            tabs.Add(new(new("Emulators", MenuIcon.Emulators), () => new EmulatorsPage(settings)));
            tabs.Add(new(new("Scraping", MenuIcon.Scraping), () => new ScrapingPage(settings)));
            tabs.Add(new(new("Appearance", MenuIcon.Appearance, GroupStart: true), () => new AppearancePage(settings)));
            tabs.Add(new(new("Interface", MenuIcon.Interface), () => new InterfacePage(settings)));
            tabs.Add(new(new("Graphics", MenuIcon.Graphics), () => new GraphicsPage(settings)));
        }
        else
        {
            tabs.Add(new(new("Profiles", MenuIcon.Profiles), () => new ProfilesPage(settings)));
        }

        tabs.Add(new(new("About", MenuIcon.About, GroupStart: true), () => new AboutPage(settings)));
        return new TabScreen(settings.Layer, "Settings", MenuIcon.Settings, tabs).Open();
    }
}
