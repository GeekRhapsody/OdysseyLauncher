using System.Security.Cryptography;
using Launcher.Core.Config;
using Launcher.Core.Firmware;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Firmware;

/// <summary>An emulator's firmware checked where it looks (F1; ARCHITECTURE.md A5, "Firmware"): right, another version, missing.</summary>
public sealed class FirmwareCheckTests : IDisposable
{
    private static readonly byte[] Bios = [.. Enumerable.Range(0, 2048).Select(i => (byte)(i * 13))];
    private static readonly string BiosMd5 = Convert.ToHexStringLower(MD5.HashData(Bios));

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string RetroArch => _dir.Combine("RetroArch");

    private FirmwareList List() => FirmwareList.Parse(
        new ConfigFile("r.toml", $"""
            [[cores.testcore.files]]
            path = "a.bin"
            required = false
            md5 = ["{BiosMd5}"]

            [[cores.testcore.files]]
            path = "sub/b.bin"
            required = false

            [[cores.testcore.files]]
            path = "c.bin"
            required = true

            [[cores.testcore.files]]
            path = "pack/bios"
            required = true
            folder = true
            min_size = 1024
            max_size = 4096
            """),
        new ConfigFile("s.toml", """
            [emulators.ps2test]
            folder = "pcsx2"

            [[emulators.ps2test.files]]
            path = "."
            required = true
            folder = true
            min_size = 1024
            """));

    private FirmwareCheck Check(FirmwareList list, FirmwareHashes? hashes = null) =>
        new(list, hashes ?? new FirmwareHashes(_dir.Combine("cache", FirmwareHashes.FileName)), _dir.Combine("roaming"), _dir.Combine("local"), _dir.Path);

    private EmulatorConfig Core(string stem = "testcore") =>
        new("retroarch-" + stem, "RetroArch: Test", Path.Combine(RetroArch, "retroarch.exe"), [], RetroArch, Core: Path.Combine(RetroArch, "cores", stem + "_libretro.dll"));

    private void Write(string relative, byte[] bytes)
    {
        var path = Path.Combine(RetroArch, "system", relative);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
    }

    private void Config(string text)
    {
        Directory.CreateDirectory(RetroArch);
        File.WriteAllText(Path.Combine(RetroArch, "retroarch.cfg"), text);
    }

    [Fact]
    public void A_core_s_files_are_present_another_version_or_missing_in_RetroArch_s_system_folder()
    {
        Config("video_driver = \"gl\"\n");
        Write("a.bin", Bios);
        Write("sub/b.bin", [1, 2, 3]);
        Write("pack/bios/any-name.bin", Bios);
        var check = Check(List());

        var target = check.TargetOf(Core())!;
        var report = check.Check(target);

        Assert.Equal(Path.Combine(RetroArch, "system"), target.Folder);
        Assert.Equal(
            [FirmwareState.Present, FirmwareState.Present, FirmwareState.Missing, FirmwareState.Present],
            report.Files.Select(f => f.State));
        Assert.Equal(Path.Combine(RetroArch, "system", "sub", "b.bin"), report.Files[1].Target);
        Assert.Equal(Path.Combine(RetroArch, "system", "pack", "bios", "any-name.bin"), report.Files[3].Found);
        Assert.Equal("c.bin", Assert.Single(report.MissingRequired).File.Path);

        Write("a.bin", [9, 9, 9]);
        Assert.Equal(FirmwareState.OtherVersion, check.Check(target).Files[0].State);
    }

    [Fact]
    public void A_folder_counts_only_a_file_of_a_dump_s_size()
    {
        Config(string.Empty);
        Write("pack/bios/nvram.nvm", [1, 2, 3]);
        var check = Check(List());

        Assert.Equal(FirmwareState.Missing, check.Check(check.TargetOf(Core())!).Files[3].State);
    }

    [Theory]
    [InlineData(":\\bios", "bios")]
    [InlineData("default", "system")]
    [InlineData("firmware", "firmware")]
    public void RetroArch_s_system_folder_follows_system_directory(string value, string folder)
    {
        Config($"system_directory = \"{value}\"\n");

        Assert.Equal(Path.Combine(RetroArch, folder), Check(List()).TargetOf(Core())!.Folder);
    }

    [Fact]
    public void An_absolute_system_directory_is_used_as_it_is()
    {
        var elsewhere = _dir.Combine("elsewhere", "system");
        Config($"system_directory = \"{elsewhere.Replace('\\', '/')}\"\n");

        Assert.Equal(Path.GetFullPath(elsewhere), Check(List()).TargetOf(Core())!.Folder);
    }

    [Fact]
    public void A_standalone_emulator_s_folder_is_its_rule_s_PCSX2_s_bios_folder_or_its_ini_s()
    {
        var pcsx2 = _dir.Combine("PCSX2");
        Directory.CreateDirectory(Path.Combine(pcsx2, "inis"));
        File.WriteAllText(Path.Combine(pcsx2, "portable.ini"), string.Empty);
        var emulator = new EmulatorConfig("ps2test", "PCSX2", Path.Combine(pcsx2, "pcsx2-qt.exe"), [], pcsx2);
        var check = Check(List());

        Assert.Equal(Path.Combine(pcsx2, "bios"), check.TargetOf(emulator)!.Folder);

        File.WriteAllText(Path.Combine(pcsx2, "inis", "PCSX2.ini"), "[Folders]\nBios = ../ps2-bios\n");
        var target = check.TargetOf(emulator)!;
        Assert.Equal(_dir.Combine("ps2-bios"), target.Folder);
        Assert.Equal(FirmwareState.Missing, Assert.Single(check.Check(target).Files).State);

        Directory.CreateDirectory(target.Folder);
        File.WriteAllBytes(Path.Combine(target.Folder, "scph39001.bin"), Bios);
        Assert.Equal(FirmwareState.Present, Assert.Single(check.Check(target).Files).State);
    }

    [Fact]
    public void An_emulator_the_list_knows_nothing_of_has_no_target()
    {
        var check = Check(List());

        Assert.Null(check.TargetOf(Core("nofirmware")));
        Assert.Null(check.TargetOf(new EmulatorConfig("snes9x", "Snes9x", _dir.Combine("snes9x.exe"), [], _dir.Path)));
        Assert.Null(check.TargetOf(Core() with { RunFile = true }));
    }

    [Fact]
    public void A_file_is_hashed_again_only_when_it_changed_and_the_cache_outlives_the_check()
    {
        Config(string.Empty);
        Write("a.bin", Bios);
        var cache = _dir.Combine("cache", FirmwareHashes.FileName);
        var hashes = new FirmwareHashes(cache);
        var check = Check(List(), hashes);
        var target = check.TargetOf(Core())!;

        check.Check(target);
        check.Check(target);
        Assert.Equal(1, hashes.Hashed);

        var later = new FirmwareHashes(cache);
        Check(List(), later).Check(target);
        Assert.Equal(0, later.Hashed);

        Write("a.bin", [.. Bios, 1]);
        File.SetLastWriteTimeUtc(Path.Combine(RetroArch, "system", "a.bin"), DateTime.UtcNow.AddMinutes(1));
        Assert.Equal(FirmwareState.OtherVersion, Check(List(), later).Check(target).Files[0].State);
        Assert.Equal(1, later.Hashed);
    }

    [Fact]
    public void A_system_is_checked_with_its_emulator_found_as_a_launch_finds_it()
    {
        Config(string.Empty);
        File.WriteAllText(Path.Combine(RetroArch, "retroarch.exe"), string.Empty);
        Directory.CreateDirectory(Path.Combine(RetroArch, "cores"));
        File.WriteAllText(Path.Combine(RetroArch, "cores", "testcore_libretro.dll"), string.Empty);
        var ra = RetroArch.Replace('\\', '/');
        var config = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = _dir.Path,
            ConfigDir = _dir.Combine("config"),
            Emulators = new ConfigFile("emulators.toml", $"[emulators.retroarch-testcore]\nname = \"Test\"\nexecutable = \"{ra}/retroarch.exe\"\ncore = \"{ra}/cores/testcore_libretro.dll\"\nargs = [\"{{rom}}\"]\n"),
            Systems = new ConfigFile("systems.toml", "[systems.snes]\nemulator = \"retroarch-testcore\"\n"),
            FileExists = null,
        }).Config;
        var check = Check(List());

        var report = check.CheckSystem(config, "snes")!;

        Assert.Equal(("retroarch-testcore", Path.Combine(RetroArch, "system")), (report.Target.EmulatorId, report.Target.Folder));
        Assert.Equal(2, report.MissingRequired.Count);
        Assert.Null(check.CheckSystem(config, "no-such-system"));
        File.Delete(Path.Combine(RetroArch, "retroarch.exe"));
        Assert.Null(check.CheckSystem(config, "snes"));
    }

    [Theory]
    [InlineData("cores/swanstation_libretro.dll", "swanstation")]
    [InlineData("/usr/lib/libretro/mesen-s_libretro.so", "mesen-s")]
    [InlineData("cores/notacore.dll", null)]
    public void A_core_s_stem_is_its_file_s_name_before_libretro(string core, string? stem) => Assert.Equal(stem, FirmwareCheck.CoreStem(core));

    [Fact]
    public void Every_folder_kind_the_built_in_list_names_has_a_rule() =>
        Assert.All(FirmwareList.BuiltIn.Emulators, id => Assert.Contains(FirmwareList.BuiltIn.ForEmulator(id)!.FolderKind, FirmwareFolders.Kinds));
}
