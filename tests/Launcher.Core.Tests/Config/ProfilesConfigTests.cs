using Launcher.Core.Config;
using Launcher.Core.Profiles;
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

    [Fact]
    public void A_profile_s_avatar_is_a_built_in_or_an_image_s_name_and_anything_else_is_a_warning()
    {
        var result = Load("""
            [profiles.claudio]
            name = "Claudio"
            avatar = "fox"

            [profiles.anna]
            name = "Anna"
            avatar = "anna-1a2b3c4d.png"

            [profiles.ben]
            name = "Ben"
            avatar = "foxx"

            [profiles.cara]
            name = "Cara"
            avatar = "../secret.png"

            [profiles.dan]
            name = "Dan"
            """);

        Assert.Equal(["fox", "anna-1a2b3c4d.png", null, null, null], result.Config.Settings.Profiles.List.Select(p => p.Avatar));
        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Warning && d.Key == "profiles.ben.avatar"
            && d.Message.Contains("no built-in avatar 'foxx' (did you mean 'fox'?)", StringComparison.Ordinal));
        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Warning && d.Key == "profiles.cara.avatar");
        Assert.DoesNotContain(result.Diagnostics, d => d.Severity == Severity.Error);
    }

    [Fact]
    public void A_profile_without_an_avatar_has_the_same_built_in_every_time_and_a_new_one_gets_one_nobody_has()
    {
        var dan = new Profile("dan", "Dan");

        Assert.Contains(Avatars.Of(dan), Avatars.BuiltIn);
        Assert.Equal(Avatars.DefaultFor("dan"), Avatars.Of(dan));
        Assert.Equal(Avatars.DefaultFor("dan"), Avatars.DefaultFor("dan"));
        Assert.Equal("fox", Avatars.Of(dan with { Avatar = "fox" }));
        Assert.Equal(Avatars.BuiltIn.Count, Avatars.BuiltIn.Select(Avatars.DefaultFor).Concat(Avatars.BuiltIn).Distinct().Count());

        var profiles = new ProfileSettings([new Profile("claudio", "Claudio", "fox"), new Profile("anna", "Anna", "cat")], null, null);
        Assert.Equal("owl", Avatars.NextFree(profiles, "ben"));
        var everyone = new ProfileSettings([.. Avatars.BuiltIn.Select((a, i) => new Profile($"p{i}", "P", a))], null, null);
        Assert.Equal(Avatars.DefaultFor("ben"), Avatars.NextFree(everyone, "ben"));
    }

    [Fact]
    public void An_avatar_is_written_and_a_profile_removed_with_it_is_gone()
    {
        var writer = Writer();
        var added = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "claudio", "name"], "Claudio"),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "name"], "Anna"),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "avatar"], "anna-1a2b3c4d.png"),
        ]);
        Assert.True(added.Saved, added.Problem);
        Assert.Equal("anna-1a2b3c4d.png", added.Config!.Config.Settings.Profiles.List[1].Avatar);

        var removed = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "name"], null),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "avatar"], null),
        ]);

        Assert.True(removed.Saved, removed.Problem);
        Assert.Equal(["claudio"], removed.Config!.Config.Settings.Profiles.List.Select(p => p.Id));
    }

    [Fact]
    public void A_system_shows_the_profile_picker_before_its_games_only_when_it_says_so()
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Systems = new ConfigFile("user/systems.toml", "[systems.snes]\nprofile_picker = true\n"),
            FileExists = null,
        });

        Assert.DoesNotContain(result.Diagnostics, d => d.Key?.Contains("profile_picker", StringComparison.Ordinal) == true);
        Assert.True(result.Config.FindSystem("snes")!.ProfilePicker);
        Assert.False(result.Config.FindSystem("megadrive")!.ProfilePicker);
    }
}
