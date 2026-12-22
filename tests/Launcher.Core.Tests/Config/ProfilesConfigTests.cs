using Launcher.Core.Config;
using Launcher.Core.Profiles;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Config;

/// <summary><c>[profiles]</c> in settings.toml (A5 Profiles): read, and written as the settings screen does.</summary>
public sealed class ProfilesConfigTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private ConfigLoadResult Load(string settings, Func<string, string?>? pinHash = null) =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Settings = new ConfigFile("user/settings.toml", settings),
            FileExists = null,
            PinHash = pinHash,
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
        Assert.Equal([new Profile("claudio", "Claudio", Role: ProfileRole.Admin), new Profile("anna", "Anna"), new Profile("guest", "guest")], profiles.List);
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
    public void A_profile_s_avatar_is_a_built_in_or_an_image_s_name_and_anything_else_is_its_default_silently()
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

            [profiles.eve]
            name = "Eve"
            avatar = "rabbit"

            [profiles.finn]
            name = "Finn"
            avatar = 3
            """);

        Assert.Equal(["fox", "anna-1a2b3c4d.png", null, null, null, null, null], result.Config.Settings.Profiles.List.Select(p => p.Avatar));
        Assert.Equal(Avatars.DefaultFor("eve"), Avatars.Of(result.Config.Settings.Profiles.List.Single(p => p.Id == "eve")));
        Assert.DoesNotContain(result.Diagnostics, d => d.Key.EndsWith(".avatar", StringComparison.Ordinal));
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
        Assert.Equal("person", Avatars.NextFree(profiles, "ben"));
        Assert.Equal("owl", Avatars.NextFree(profiles with { List = [.. profiles.List, new Profile("ben", "Ben", "person")] }, "dan"));
        var everyone = new ProfileSettings([.. Avatars.BuiltIn.Select((a, i) => new Profile($"p{i}", "P", a))], null, null);
        Assert.Equal(Avatars.DefaultFor("ben"), Avatars.NextFree(everyone, "ben"));
    }

    [Fact]
    public void The_person_is_first_and_never_a_profile_s_default()
    {
        Assert.Equal("person", Avatars.BuiltIn[0]);
        Assert.DoesNotContain("person", Enumerable.Range(0, 500).Select(i => Avatars.DefaultFor($"p{i}")));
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
    public void A_profile_s_saves_are_managed_unless_it_says_not_and_removing_it_removes_the_key()
    {
        var writer = Writer();
        var added = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "claudio", "name"], "Claudio"),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "name"], "Anna"),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "manage_saves"], false),
        ]);
        Assert.True(added.Saved, added.Problem);
        Assert.Empty(added.Config!.Diagnostics);
        Assert.Equal([true, false], added.Config.Config.Settings.Profiles.List.Select(p => p.ManageSaves));

        var removed = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "name"], null),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "manage_saves"], null),
        ]);

        Assert.Equal(["claudio"], removed.Config!.Config.Settings.Profiles.List.Select(p => p.Id));
    }

    [Fact]
    public void A_profile_s_role_is_admin_or_user_and_anything_else_an_error_and_a_User()
    {
        var result = Load("""
            [profiles.claudio]
            role = "admin"

            [profiles.anna]
            role = "user"

            [profiles.ben]
            role = "Admin"

            [profiles.cara]
            """);

        Assert.Equal([ProfileRole.Admin, ProfileRole.User, ProfileRole.User, ProfileRole.User], result.Config.Settings.Profiles.List.Select(p => p.Role));
        var error = Assert.Single(result.Diagnostics);
        Assert.True(error.IsError);
        Assert.Equal("profiles.ben.role", error.Key);
        Assert.Contains("did you mean 'admin'?", error.Message, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("", StartPicker.Pin)]
    [InlineData("start_picker = \"pin\"\n", StartPicker.Pin)]
    [InlineData("start_picker = \"admin\"\n", StartPicker.Pin)]
    [InlineData("start_picker = \"never\"\n", StartPicker.Never)]
    [InlineData("start_picker = \"always\"\n", StartPicker.Always)]
    public void Start_picker_says_when_the_launcher_starts_on_the_picker_after_a_PIN_by_default_and_reads_its_old_name(string line, StartPicker expected)
    {
        var result = Load($"[profiles]\n{line}\n[profiles.claudio]\nrole = \"admin\"\n");

        Assert.Empty(result.Diagnostics);
        Assert.Equal(expected, result.Config.Settings.Profiles.StartPicker);
    }

    [Fact]
    public void An_unknown_start_picker_is_an_error_and_the_default()
    {
        var result = Load("[profiles]\nstart_picker = \"alway\"\n\n[profiles.claudio]\nrole = \"admin\"\n");

        var error = Assert.Single(result.Diagnostics);
        Assert.True(error.IsError);
        Assert.Equal("profiles.start_picker", error.Key);
        Assert.Contains("did you mean 'always'?", error.Message, StringComparison.Ordinal);
        Assert.Equal(StartPicker.Pin, result.Config.Settings.Profiles.StartPicker);
        Assert.Equal(["claudio"], result.Config.Settings.Profiles.List.Select(p => p.Id));
    }

    [Fact]
    public void The_settings_screen_writes_start_picker_and_it_isn_t_taken_for_a_profile()
    {
        var writer = Writer();
        var saved = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "claudio", "role"], "admin"),
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "start_picker"], DisplayNames.Name(StartPicker.Never)),
        ]);

        Assert.True(saved.Saved, saved.Problem);
        var profiles = saved.Config!.Config.Settings.Profiles;
        Assert.Equal(StartPicker.Never, profiles.StartPicker);
        Assert.Equal(["claudio"], profiles.List.Select(p => p.Id));
        Assert.Empty(saved.Config.Diagnostics);
        Assert.False(profiles.Rules.StartsOnPicker);
    }

    [Fact]
    public void An_upgraded_config_with_no_roles_makes_the_first_profile_listed_the_Admin_silently()
    {
        var result = Load("""
            [profiles]
            current = "anna"

            [profiles.claudio]
            name = "Claudio"

            [profiles.anna]
            name = "Anna"
            """);

        Assert.Empty(result.Diagnostics);
        var profiles = result.Config.Settings.Profiles;
        Assert.Equal([ProfileRole.Admin, ProfileRole.User], profiles.List.Select(p => p.Role));
        Assert.Equal(ProfileRole.User, profiles.Current!.Role);
        Assert.False(profiles.Rules.StartsOnPicker);
    }

    [Fact]
    public void A_config_edited_to_have_no_Admin_makes_the_first_one_with_a_warning()
    {
        var result = Load("""
            [profiles.claudio]
            role = "user"

            [profiles.anna]
            role = "user"
            """);

        var warning = Assert.Single(result.Diagnostics);
        Assert.Equal((Severity.Warning, "profiles.claudio.role"), (warning.Severity, warning.Key));
        Assert.Equal([ProfileRole.Admin, ProfileRole.User], result.Config.Settings.Profiles.List.Select(p => p.Role));
        Assert.False(result.Config.Settings.Profiles.Rules.StartsOnPicker);
    }

    [Fact]
    public void A_profile_added_after_an_upgrade_leaves_the_first_the_Admin_without_a_warning()
    {
        var result = Load("""
            [profiles.claudio]
            name = "Claudio"

            [profiles.anna]
            role = "user"
            """);

        Assert.Empty(result.Diagnostics);
        Assert.Equal(ProfileRole.Admin, result.Config.Settings.Profiles.List[0].Role);
    }

    [Fact]
    public void A_profile_has_a_PIN_when_secrets_toml_has_its_hash_whatever_its_role()
    {
        var hash = Pins.Hash("2580");
        var result = Load("""
            [profiles.claudio]
            role = "admin"

            [profiles.anna]
            """, id => id == "anna" ? hash : null);

        Assert.Empty(result.Diagnostics);
        Assert.Equal([false, true], result.Config.Settings.Profiles.List.Select(p => p.HasPin));
    }

    [Fact]
    public void A_PIN_edited_into_something_else_warns_and_the_profile_has_none()
    {
        var result = Load("[profiles.claudio]\n", _ => "2580");

        var warning = Assert.Single(result.Diagnostics);
        Assert.Equal((Severity.Warning, "profiles.claudio"), (warning.Severity, warning.Key));
        Assert.DoesNotContain("2580", warning.Message, StringComparison.Ordinal);
        Assert.False(result.Config.Settings.Profiles.List[0].HasPin);
    }

    [Fact]
    public void A_PIN_saved_with_the_settings_is_seen_by_the_config_saved_and_by_one_loaded_after()
    {
        var writer = Writer();
        var saved = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "anna", "name"], "Anna"),
            new ConfigEdit(ConfigFileKind.Secrets, ["profiles", "anna", "pin"], Pins.Hash("2580")),
        ]);

        Assert.True(saved.Saved, saved.Problem);
        Assert.True(saved.Config!.Config.Settings.Profiles.List[0].HasPin);

        var removed = writer.Save([new ConfigEdit(ConfigFileKind.Secrets, ["profiles", "anna", "pin"], null)]);

        Assert.True(removed.Saved, removed.Problem);
        Assert.False(removed.Config!.Config.Settings.Profiles.List[0].HasPin);
        Assert.False(writer.Load().Config.Settings.Profiles.List[0].HasPin);
    }

    [Fact]
    public void An_Admin_s_PIN_hash_is_written_to_secrets_toml_and_read_back_redacted()
    {
        var writer = Writer();
        var hash = Pins.Hash("2580");
        var saved = writer.Save(
        [
            new ConfigEdit(ConfigFileKind.Settings, ["profiles", "claudio", "role"], "admin"),
            new ConfigEdit(ConfigFileKind.Secrets, ["profiles", "claudio", "pin"], hash),
        ]);

        Assert.True(saved.Saved, saved.Problem);
        Assert.Equal(hash, saved.Accounts!.Accounts.PinHash("claudio"));
        Assert.Contains(hash, saved.Accounts.Accounts.Values);
        Assert.DoesNotContain("pin", File.ReadAllText(writer.PathOf(ConfigFileKind.Settings)), StringComparison.Ordinal);
        Assert.Null(saved.Accounts.Accounts.PinHash("anna"));

        var removed = writer.Save([new ConfigEdit(ConfigFileKind.Secrets, ["profiles", "claudio", "pin"], null)]);

        Assert.True(removed.Saved, removed.Problem);
        Assert.Null(removed.Accounts!.Accounts.PinHash("claudio"));
        Assert.DoesNotContain("pin =", File.ReadAllText(writer.PathOf(ConfigFileKind.Secrets)), StringComparison.Ordinal);
    }

    [Fact]
    public void A_PIN_that_isn_t_a_string_is_an_error_and_an_unknown_key_a_warning()
    {
        var result = ProviderAccounts.Parse("""
            [profiles.claudio]
            pin = 2580

            [profiles.anna]
            colour = "red"
            """, "secrets.toml", _ => null);

        Assert.Null(result.Accounts.PinHash("claudio"));
        Assert.Contains(result.Diagnostics, d => d.IsError && d.Key == "profiles.claudio.pin" && !d.Message.Contains("2580", StringComparison.Ordinal));
        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Warning && d.Key == "profiles.anna.colour");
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
