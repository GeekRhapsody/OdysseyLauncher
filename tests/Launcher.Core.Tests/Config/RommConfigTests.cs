using Launcher.Core.Config;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.Core.Tests.Config;

/// <summary><c>[romm]</c> in settings.toml and the RomM token in secrets.toml (2026-12-08, A5 RomM).</summary>
public class RommConfigTests
{
    private static ConfigLoadResult Load(string settings) =>
        new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = Path.Combine(Path.GetTempPath(), "odyssey-home"),
            ConfigDir = Path.Combine(Path.GetTempPath(), "odyssey-home", "config"),
            Settings = new ConfigFile("user/settings.toml", settings),
            // Windows' defaults on any OS, as ConfigLoaderTests', so Linux's systems don't name emulators Windows' lack.
            DefaultEmulators = BuiltInDefaults.Read(BuiltInDefaults.WindowsEmulatorsFileName),
            PlatformSettings = null,
            PlatformSystems = null,
            FileExists = _ => true,
        });

    [Fact]
    public void RomM_is_off_by_default()
    {
        Assert.Equal(RommSettings.Off, Load("").Config.Settings.Romm);
    }

    [Fact]
    public void The_address_ends_in_a_slash_and_the_fingerprint_is_upper_case_hex()
    {
        var result = Load("""
            [romm]
            url = "http://192.168.0.10:8080"
            certificate = "ab:cd:ef:01:23:45:67:89:ab:cd:ef:01:23:45:67:89:ab:cd:ef:01:23:45:67:89:ab:cd:ef:01:23:45:67:89"
            """);

        Assert.DoesNotContain(result.Diagnostics, d => d.Severity != Severity.Info);
        Assert.Equal(new Uri("http://192.168.0.10:8080/"), result.Config.Settings.Romm.Url);
        Assert.Equal(string.Concat(Enumerable.Repeat("ABCDEF0123456789", 4)), result.Config.Settings.Romm.Certificate);
    }

    [Fact]
    public void The_servers_games_show_unless_show_remote_is_false()
    {
        Assert.True(Load("[romm]\nurl = \"http://192.168.0.10:8080\"\n").Config.Settings.Romm.ShowRemote);
        Assert.False(Load("[romm]\nurl = \"http://192.168.0.10:8080\"\nshow_remote = false\n").Config.Settings.Romm.ShowRemote);

        var wrong = Load("[romm]\nshow_remote = \"no\"\n");
        Assert.True(wrong.Config.Settings.Romm.ShowRemote);
        Assert.Contains(wrong.Diagnostics, d => d.Severity == Severity.Error && d.Key == "romm.show_remote");
    }

    [Theory]
    [InlineData("192.168.0.10:8080")]
    [InlineData("ftp://romm.home")]
    [InlineData("http://romm.home/?x=1")]
    [InlineData("http://user:pass@romm.home")]
    public void A_bad_address_is_an_error_and_RomM_stays_off(string url)
    {
        var result = Load($"[romm]\nurl = \"{url}\"\n");

        Assert.Null(result.Config.Settings.Romm.Url);
        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Error && d.Key == "romm.url");
    }

    [Fact]
    public void A_bad_fingerprint_is_an_error_and_ignored_and_an_unknown_key_warns()
    {
        var result = Load("[romm]\nurl = \"https://romm.home\"\ncertificate = \"ABCD\"\ntoken = \"rmm_x\"\n");

        Assert.Null(result.Config.Settings.Romm.Certificate);
        Assert.Equal(new Uri("https://romm.home/"), result.Config.Settings.Romm.Url);
        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Error && d.Key == "romm.certificate");
        Assert.Contains(result.Diagnostics, d => d.Severity == Severity.Warning && d.Key == "romm.token");
    }

    [Fact]
    public void The_address_keeps_a_path_RomM_is_served_under()
    {
        Assert.Equal(new Uri("https://home.lan/romm/"), RommAddress.ParseUrl(" https://home.lan/romm "));
    }

    [Theory]
    [InlineData("3F8N-5FKA", "3F8N5FKA")]
    [InlineData("3f8n 5fka", "3F8N5FKA")]
    [InlineData("12345678", "12345678")]
    [InlineData("3F8N-5FK", null)]
    [InlineData("3F8N-5FK!", null)]
    [InlineData("3F8N-5FKAB", null)]
    public void A_pairing_code_is_eight_letters_and_digits(string typed, string? expected)
    {
        Assert.Equal(expected, RommAddress.ParsePairingCode(typed));
    }

    [Theory]
    [InlineData("5.5.2", "5.5.2")]
    [InlineData("4.4", "4.4")]
    [InlineData("5.0.0-beta.1", "5.0.0")]
    [InlineData("development", null)]
    [InlineData(null, null)]
    public void RomMs_version_is_read_from_its_leading_numbers(string? text, string? expected)
    {
        Assert.Equal(expected is null ? null : Version.Parse(expected), RommAddress.ParseVersion(text));
    }

    [Fact]
    public void The_token_comes_from_secrets_toml_or_ODYSSEY_ROMM_TOKEN_which_wins()
    {
        var file = ProviderAccounts.Parse("[romm]\ntoken = \"rmm_file\"\n", "secrets.toml", _ => null);
        var environment = ProviderAccounts.Parse("[romm]\ntoken = \"rmm_file\"\n", "secrets.toml", name => name == "ODYSSEY_ROMM_TOKEN" ? "rmm_env" : null);

        Assert.Empty(file.Diagnostics);
        Assert.Equal("rmm_file", file.Accounts.RommToken);
        Assert.Equal(("rmm_env", CredentialSource.Environment), (environment.Accounts.RommToken, environment.Accounts.SourceOf("romm", "token")));
        Assert.Contains("rmm_env", environment.Accounts.Values);
    }
}
