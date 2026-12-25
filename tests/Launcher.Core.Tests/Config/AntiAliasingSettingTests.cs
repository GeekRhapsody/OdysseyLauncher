using Launcher.Core.Config;

namespace Launcher.Core.Tests.Config;

public class AntiAliasingSettingTests
{
    private static ConfigLoadResult Load(string? settings) => new ConfigLoader().Load(new ConfigSources
    {
        HomeDir = "/home/user",
        ConfigDir = "/home/user/.config",
        Settings = settings is null ? null : new ConfigFile("user/settings.toml", settings),
        FileExists = _ => true,
        DefaultEmulators = BuiltInDefaults.Read(BuiltInDefaults.WindowsEmulatorsFileName), // Windows' on any OS
        PlatformSettings = null,
        PlatformSystems = null,
    });

    [Fact]
    public void It_is_off_by_default() => Assert.Equal(0, Load(null).Config.Settings.Display.AntiAliasing);

    [Theory]
    [InlineData(0)]
    [InlineData(2)]
    [InlineData(4)]
    public void It_is_read_from_settings_toml(int samples)
    {
        var result = Load($"[display]\nanti_aliasing = {samples}");

        Assert.Empty(result.Diagnostics);
        Assert.Equal(samples, result.Config.Settings.Display.AntiAliasing);
    }

    [Theory]
    [InlineData("8")]
    [InlineData("true")]
    public void A_bad_one_is_an_error_and_it_is_off(string value)
    {
        var result = Load("[display]\nanti_aliasing = " + value);

        Assert.Single(result.Diagnostics, d => d.IsError && d.Key == "display.anti_aliasing");
        Assert.Equal(0, result.Config.Settings.Display.AntiAliasing);
    }
}
