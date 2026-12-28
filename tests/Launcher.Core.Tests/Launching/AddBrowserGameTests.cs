using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>Adding a game on a web page from the launcher (A5 "Browser games"): its address, its name, its shortcut.</summary>
public sealed class AddBrowserGameTests : IDisposable
{
    private static readonly Uri Frogs = new("https://frogs.example/play/bolt?x=1");

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private SystemConfig System(string systems = "")
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path, ConfigDir = _dir.Path, FileExists = null,
            Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n"),
            Systems = new ConfigFile("systems.toml", systems),
        });
        return result.Config.FindSystem(BrowserGames.SystemId)!;
    }

    [Theory]
    [InlineData("https://frogs.example/play", "https://frogs.example/play")]
    [InlineData("  frogs.example/play ", "https://frogs.example/play")]
    [InlineData("http://localhost:8080/", "http://localhost:8080/")]
    [InlineData("frogs", null)]
    [InlineData("two words.example", null)]
    [InlineData("steam://rungameid/10", null)]
    [InlineData("file:///C:/game.html", null)]
    [InlineData("", null)]
    public void What_s_typed_is_a_web_address_or_it_isn_t(string typed, string? address) => Assert.Equal(address, BrowserGames.ParseAddress(typed)?.AbsoluteUri);

    [Theory]
    [InlineData("https://dailyfrog.example/dont-hop_off", "Dont hop off")]
    [InlineData("https://frogs.example/lighthouse/play/", "Lighthouse")]
    [InlineData("https://lighthouse.example/", "Lighthouse")]
    [InlineData("https://frogs.example/games/Athletics.html", "Athletics")]
    public void A_page_that_couldn_t_be_read_has_a_name_from_its_address(string address, string name) => Assert.Equal(name, BrowserGames.NameFrom(new Uri(address)));

    [Fact]
    public void A_game_is_a_shortcut_in_the_system_s_folder_which_is_made()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));

        var added = BrowserGames.Add(System(), "Bolt: The Frog?", Frogs);

        Assert.Equal(_dir.Combine("ROMs", "webgames", "Bolt - The Frog.url"), added.Path);
        Assert.Equal(Frogs, InternetShortcut.ReadWebAddress(added.Path));
        Assert.StartsWith("[InternetShortcut]\r\nURL=https://frogs.example/play/bolt?x=1\r\n", File.ReadAllText(added.Path), StringComparison.Ordinal);
    }

    [Fact]
    public void A_page_that_s_there_keeps_its_shortcut_and_another_of_the_same_name_gets_a_number()
    {
        Directory.CreateDirectory(_dir.Combine("ROMs"));
        var first = BrowserGames.Add(System(), "Frogs", Frogs);

        Assert.Equal(first with { AlreadyThere = true }, BrowserGames.Add(System(), "Another name", Frogs));
        Assert.Equal("Frogs (2).url", Path.GetFileName(BrowserGames.Add(System(), "Frogs", new Uri("https://toads.example/")).Path));
    }

    [Fact]
    public void Without_a_ROM_root_or_a_usable_name_it_says_why()
    {
        Assert.Contains("ROM root", Assert.Throws<IOException>(() => BrowserGames.Add(System(), "Frogs", Frogs)).Message, StringComparison.Ordinal);

        Directory.CreateDirectory(_dir.Combine("Own"));
        var own = System($"[systems.webgames]\nrom_dirs = ['{_dir.Combine("Own")}']\n");
        Assert.Contains("name", Assert.Throws<IOException>(() => BrowserGames.Add(own, "???", Frogs)).Message, StringComparison.Ordinal);
        Assert.Equal(_dir.Combine("Own", "Frogs.url"), BrowserGames.Add(own, "Frogs", Frogs).Path);
    }
}
