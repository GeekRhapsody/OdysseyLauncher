using System.Text.RegularExpressions;
using Launcher.Core.Config;
using Launcher.Core.Firmware;

namespace Launcher.Core.Tests.Firmware;

/// <summary>The built-in firmware list (F1; ARCHITECTURE.md A5, "Firmware"): it loads, and names only emulators there are.</summary>
public sealed partial class FirmwareListTests
{
    [GeneratedRegex("""^\[emulators\.([A-Za-z0-9_-]+)\]""", RegexOptions.Multiline)]
    private static partial Regex ProfileHeader();

    [GeneratedRegex("""^\s*core\s*=\s*"[^"]*/([^/"]+)_libretro\.(?:dll|so)"$""", RegexOptions.Multiline)]
    private static partial Regex CoreLine();

    private static readonly string[] EmulatorFiles = [BuiltInDefaults.WindowsEmulatorsFileName, BuiltInDefaults.LinuxEmulatorsFileName];

    [Fact]
    public void The_built_in_list_loads_with_the_cores_and_the_standalone_emulators()
    {
        var list = FirmwareList.BuiltIn;

        Assert.True(list.Cores.Count >= 90, $"{list.Cores.Count} cores");
        var bios = Assert.Single(list.ForCore("swanstation"), f => f.Path == "scph5501.bin");
        Assert.Equal((false, false), (bios.Required, bios.Folder));
        Assert.Equal(["490f666e1afb15b7362b406ed1cea246"], bios.Md5);
        var flycast = Assert.Single(list.ForCore("flycast"), f => f.Path == "dc/dc_boot.bin");
        Assert.Equal("dc_boot.bin", flycast.FileName);
        Assert.Contains(list.ForCore("pcsx2"), f => f is { Path: "pcsx2/bios", Folder: true, Required: true });
        Assert.Empty(list.ForCore("no-such-core"));

        var pcsx2 = list.ForEmulator("pcsx2")!;
        var any = Assert.Single(pcsx2.Files);
        Assert.Equal(("pcsx2", ".", true), (pcsx2.FolderKind, any.Path, any.Folder));
        Assert.True(any.Fits(4194304));
        Assert.False(any.Fits(1024));
        Assert.Null(list.ForEmulator("snes9x"));
    }

    [Fact]
    public void The_list_knows_an_emulator_by_its_core_or_else_its_id()
    {
        var list = FirmwareList.BuiltIn;
        EmulatorConfig Emulator(string id, string? core = null, bool runFile = false) => new(id, id, "x.exe", [], ".", core, runFile);

        Assert.True(list.Knows(Emulator("retroarch-swanstation", "cores/swanstation_libretro.dll")));
        Assert.False(list.Knows(Emulator("pcsx2", "cores/no-such-core_libretro.dll")));
        Assert.True(list.Knows(Emulator("pcsx2")));
        Assert.False(list.Knows(Emulator("snes9x")));
        Assert.False(list.Knows(Emulator("pcsx2", runFile: true)));
    }

    [Fact]
    public void Every_core_listed_is_one_a_built_in_profile_uses()
    {
        var used = EmulatorFiles.SelectMany(f => CoreLine().Matches(BuiltInDefaults.Read(f).Text).Select(m => m.Groups[1].Value)).ToHashSet(StringComparer.Ordinal);

        Assert.All(FirmwareList.BuiltIn.Cores, core => Assert.Contains(core, used));
    }

    [Theory]
    [InlineData(BuiltInDefaults.WindowsEmulatorsFileName)]
    [InlineData(BuiltInDefaults.LinuxEmulatorsFileName)]
    public void Every_standalone_emulator_listed_is_a_built_in_profile_on_both_OSes(string file)
    {
        var profiles = ProfileHeader().Matches(BuiltInDefaults.Read(file).Text).Select(m => m.Groups[1].Value).ToHashSet(StringComparer.Ordinal);

        Assert.All(FirmwareList.BuiltIn.Emulators, emulator => Assert.Contains(emulator, profiles));
    }

    [Theory]
    [InlineData("[[cores.x.files]]\npath = \"a.bin\"\nmd5 = [\"ABC\"]\n", "cores.x.md5")]
    [InlineData("[[cores.x.files]]\ndesc = \"no path\"\n", "cores.x")]
    [InlineData("[cores.x]\nfiles = 3\n", "cores.x")]
    [InlineData("[[cores.x.files]]\npath = \"a.bin\"\nrequired = \"yes\"\n", "cores.x.required")]
    public void A_broken_list_throws_saying_where(string retroArch, string where)
    {
        var e = Assert.Throws<InvalidDataException>(() => FirmwareList.Parse(new ConfigFile("r.toml", retroArch), new ConfigFile("s.toml", string.Empty)));

        Assert.Contains(where, e.Message, StringComparison.Ordinal);
    }

    [Fact]
    public void A_standalone_emulator_without_a_folder_throws() =>
        Assert.Throws<InvalidDataException>(() => FirmwareList.Parse(
            new ConfigFile("r.toml", string.Empty), new ConfigFile("s.toml", "[[emulators.x.files]]\npath = \".\"\n")));
}
