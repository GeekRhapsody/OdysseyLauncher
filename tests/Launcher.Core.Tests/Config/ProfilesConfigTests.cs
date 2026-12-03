using Launcher.Core.Config;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Config;

/// <summary><c>[profiles]</c> in settings.toml (A5 Profiles): read, and written as the settings screen does.</summary>
public sealed class ProfilesConfigTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private ConfigLoadResult Load(string settings) =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("user/settings.toml", settings),
            FileExists = null,
        });

    private ConfigWriter Writer() => new(_dir.Combine("config"), _dir.Path) { FileExists = null, Environment = _ => null };

    [Fact]
    public void There_are_no_profiles_by_default()
    {
        var profiles = Load(string.Empty).Config.Settings.Profiles;

        Assert.Same(ProfileSettings.None, profiles);
        Assert.Null(profiles.Current);
        Assert.Equal(Path.Combine(_dir.Path, "data", "saves"), profiles.SaveRootOf(Path.Combine(_dir.Path, "data")));
    }

    [Fact]
    public void Profiles_keep_the_file_s_order_and_current_names_one()
    {
        var result = Load("""
            [profiles]
            save_root = "{home}/saves"
            current = "anna"

            [profiles.claudio]
            name = "Claudio"

            [profiles.anna]
            name = " Anna "

            [profiles.guest]
            """);

        Assert.Empty(result.Diagnostics);
        var profiles = result.Config.Settings.Profiles;
        Assert.Equal([new Profile("claudio", "Claudio"), new Profile("anna", "Anna"), new Profile("guest", "guest")], profiles.List);
        Assert.Equal("anna", profiles.Current!.Id);
        Assert.Equal(Path.Combine(_dir.Path, "saves"), profiles.SaveRoot);
    }

    [Fact]
    public void Without_current_or_with_an_unknown_one_the_first_profile_is_used()
    {
        Assert.Equal("claudio", Load("[profiles.claudio]\nname = \"Claudio\"\n").Config.Settings.Profiles.Current!.Id);

        var unknown = Load("[profiles]\ncurrent = \"claudi\"\n\n[profiles.claudio]\nname = \"Claudio\"\n");

        var warning = Assert.Single(unknown.Diagnostics);
        Assert.Equal(Severity.Warning, warning.Severity);
        Assert.Equal("profiles.current", warning.Key);
        Assert.Contains("did you mean 'claudio'?", warning.Message, StringComparison.Ordinal);
        Assert.Equal("claudio", unknown.Config.Settings.Profiles.Current!.Id);
    }

    [Fact]
    public void A_bad_profile_is_an_error_and_left_out()
    {
        var result = Load("""
            [profiles]
            other = 3

            [profiles.Claudio]
            name = "Claudio"

            [profiles.anna]
            name = "Anna"
            nickname = "A"
            """);

        Assert.Contains(result.Diagnostics, d => d.IsError && d.Key == "profiles.other");
        Assert.Contains(result.Diagnostics, d => d.IsError && d.Key == "profiles.Claudio");
        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Warning && d.Key == "profiles.anna.nickname");
        Assert.Equal(["anna"], result.Config.Settings.Profiles.List.Select(p => p.Id));
    }

    [Theory]
    [InlineData("Claudio", "claudio")]
    [InlineData("Ana María", "ana-maria")]
    [InlineData("  P1 & P2!  ", "p1-p2")]
    [InlineData("アキラ", "player")]
    [InlineData("Anna", "anna-3")]
    [InlineData("anna 2", "anna-2-2")]
    public void A_new_profile_s_id_comes_from_its_name_and_is_unique(string name, string id)
    {
        var profiles = new ProfileSettings([new Profile("anna", "Anna"), new Profile("anna-2", "Anna")], null, null);

        Assert.Equal(id, profiles.NewId(name));
    }

    [Fact]
    public void The_settings_screen_adds_switches_and_removes_profiles()
    {
        var writer = Writer();
        Assert.True(writer.Save([new ConfigEdit(ConfigFileKind.Settings, ["profiles", "claudio", "name"], "Claudio")]).Saved);
        var added = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "name"], "Anna"),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], "anna"),
        ]);

        Assert.True(added.Saved, added.Problem);
        Assert.Equal(["claudio", "anna"], added.Config!.Config.Settings.Profiles.List.Select(p => p.Id));
        Assert.Equal("anna", added.Config.Config.Settings.Profiles.Current!.Id);

        var removed = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "name"], null),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], null),
        ]);

        Assert.True(removed.Saved, removed.Problem);
        Assert.Equal(["claudio"], removed.Config!.Config.Settings.Profiles.List.Select(p => p.Id));
        Assert.DoesNotContain("anna", File.ReadAllText(writer.PathOf(ConfigFileKind.Settings)), StringComparison.Ordinal);
    }
}
