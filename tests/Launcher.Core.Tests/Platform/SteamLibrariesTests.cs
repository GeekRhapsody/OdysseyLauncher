using Launcher.Core.Platform;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Platform;

public sealed class SteamLibrariesTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    [Fact]
    public void Lists_the_apps_fully_installed_in_every_library()
    {
        var steam = new FakeSteamFolder(_dir.Combine("Steam"));
        var second = _dir.Combine("Games", "SteamLibrary");
        steam.Libraries((steam.Root, [620]), (second, [1091500]));
        steam.App(620, "Portal 2");
        steam.App(1091500, "Cyberpunk 2077", stateFlags: 6, library: second); // an update pending: still installed
        steam.App(400, "Portal", stateFlags: 1026); // downloading, not yet installed

        var installs = SteamLibraries.Installed(steam.Root);

        Assert.Equal([new SteamApp(620, "Portal 2"), new SteamApp(1091500, "Cyberpunk 2077")], installs.Apps);
        Assert.Empty(installs.OutOfReach);
    }

    [Fact]
    public void Leaves_out_Steams_redistributables_and_compatibility_tools()
    {
        var steam = new FakeSteamFolder(_dir.Combine("Steam"));
        steam.App(228980, "Steamworks Common Redistributables");
        steam.App(2805730, "Proton 9.0");
        steam.App(1628350, "Steam Linux Runtime 3.0 (sniper)");
        steam.App(70, "Half-Life");

        Assert.Equal([new SteamApp(70, "Half-Life")], SteamLibraries.Installed(steam.Root).Apps);
    }

    [Fact]
    public void A_library_out_of_reach_has_its_listed_apps_neither_installed_nor_uninstalled()
    {
        var steam = new FakeSteamFolder(_dir.Combine("Steam"));
        steam.Libraries((steam.Root, [620]), (_dir.Combine("Unplugged"), [440, 570]));
        steam.App(620, "Portal 2");

        var installs = SteamLibraries.Installed(steam.Root);

        Assert.Equal([new SteamApp(620, "Portal 2")], installs.Apps);
        Assert.Equal([440u, 570u], installs.OutOfReach.Order());
    }

    [Fact]
    public void Skips_a_manifest_that_cant_be_read_or_names_nothing()
    {
        var steam = new FakeSteamFolder(_dir.Combine("Steam"));
        steam.App(620, "Portal 2");
        _dir.File("Steam/steamapps/appmanifest_1.acf", "\"AppState\" { \"appid\" ");
        _dir.File("Steam/steamapps/appmanifest_2.acf", "\"AppState\" { \"appid\" \"2\" \"StateFlags\" \"4\" }");
        File.WriteAllBytes(_dir.Combine("Steam", "steamapps", "appmanifest_3.acf"), new byte[5 * 1024 * 1024]);

        Assert.Equal([new SteamApp(620, "Portal 2")], SteamLibraries.Installed(steam.Root).Apps);
    }

    [Fact]
    public void Without_a_library_list_reads_Steams_own_folder()
    {
        var steam = new FakeSteamFolder(_dir.Combine("Steam"));
        steam.App(620, "Portal 2");

        Assert.Equal([new SteamApp(620, "Portal 2")], SteamLibraries.Installed(steam.Root).Apps);
        Assert.Empty(SteamLibraries.Installed(_dir.Combine("Nothing")).Apps);
    }

    [Fact]
    public void The_install_folder_is_still_found_with_the_library_lists_apps()
    {
        var steam = new FakeSteamFolder(_dir.Combine("Steam"));
        var second = _dir.Combine("SteamLibrary");
        steam.Libraries((steam.Root, []), (second, [620]));
        steam.App(620, "Portal 2", library: second);

        Assert.Equal(Path.Combine(second, "steamapps", "common", "Portal 2"), SteamLibraries.InstallFolder(steam.Root, 620));
    }
}
