using System.Buffers.Binary;
using System.IO.Compression;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A Switch game's save in a profile's Eden NAND (A5 RomM, "Save sync", eden): its title folder, under the NAND's
/// current Eden user, as one zip whose names are relative to the title folder.
/// </summary>
public sealed class EdenSavesTests : IDisposable
{
    /// <summary>A made-up Eden user, its UUID's two halves as profiles.dat holds them, and the folder Eden names after it.</summary>
    private static readonly (ulong Low, ulong High) Ines = (0x0123456789ABCDEFUL, 0xFEDCBA9876543210UL);
    private const string InesFolder = "FEDCBA98765432100123456789ABCDEF";
    private const string MoonGarden = "0100ABCD12340000";

    private readonly TempDir _dir = new();

    private string Folder => _dir.Combine("saves", "ana", "switch");

    private string Nand => Path.Combine(Folder, "nand");

    public void Dispose() => _dir.Dispose();

    /// <summary>The NAND's profiles.dat with these users (0x10 bytes, then 0xC8 a user, its UUID first).</summary>
    internal static void WriteProfiles(string nand, params (ulong Low, ulong High)[] users)
    {
        var bytes = new byte[0x10 + (8 * 0xC8)];
        for (var i = 0; i < users.Length; i++)
        {
            BinaryPrimitives.WriteUInt64LittleEndian(bytes.AsSpan(0x10 + (i * 0xC8)), users[i].Low);
            BinaryPrimitives.WriteUInt64LittleEndian(bytes.AsSpan(0x18 + (i * 0xC8)), users[i].High);
        }

        var file = Path.Combine(nand, "system", "save", "8000000000000010", "su", "avators", "profiles.dat");
        Directory.CreateDirectory(Path.GetDirectoryName(file)!);
        File.WriteAllBytes(file, bytes);
    }

    private string TitleFile(string user, string title, string name) => Path.Combine(Nand, "user", "save", "0000000000000000", user, title, name);

    private void WriteTitle(string user, string title, string name, string content)
    {
        var path = TitleFile(user, title, name);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllText(path, content);
    }

    [Fact]
    public void The_current_user_s_folder_is_named_after_its_UUID_high_half_first()
    {
        WriteProfiles(Nand, (1, 2), Ines);
        var config = _dir.File("eden/user/config/qt-config.ini", "[System]\ncurrent_user\\default=false\ncurrent_user=1\n");

        Assert.Equal(InesFolder, EdenUsers.Current(Nand, config));
        Assert.Equal("00000000000000020000000000000001", EdenUsers.Current(Nand, null));
    }

    [Fact]
    public void Without_profiles_the_NAND_s_one_user_folder_is_used_and_with_two_none_is()
    {
        Assert.Null(EdenUsers.Current(Nand, null));

        WriteTitle(InesFolder, MoonGarden, "data.bin", "a");
        WriteTitle(EdenUsers.Device, MoonGarden, "data.bin", "a");
        Assert.Equal(InesFolder, EdenUsers.Current(Nand, null));

        WriteTitle("00000000000000020000000000000001", MoonGarden, "data.bin", "a");
        Assert.Null(EdenUsers.Current(Nand, null));
    }

    [Fact]
    public void A_short_or_empty_profiles_dat_is_no_user()
    {
        var file = Path.Combine(Nand, "system", "save", "8000000000000010", "su", "avators", "profiles.dat");
        Directory.CreateDirectory(Path.GetDirectoryName(file)!);
        File.WriteAllBytes(file, new byte[0x20]);
        Assert.Null(EdenUsers.Current(Nand, null));

        WriteProfiles(Nand);
        Assert.Null(EdenUsers.Current(Nand, null));
    }

    [Fact]
    public void A_game_s_save_is_its_title_folder_under_the_current_user()
    {
        WriteTitle(InesFolder, MoonGarden, "data_008_0000.bin", "save");

        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.nsp", [], new SwitchGame(MoonGarden, InesFolder)));

        Assert.Equal(("autosave", "0100ABCD12340000.zip", true), (save.Slot, save.Name, save.Zipped));
        using var zip = new ZipArchive(new MemoryStream(SaveFiles.Read(Folder, save)!));
        Assert.Equal([$"{MoonGarden}/data_008_0000.bin"], zip.Entries.Select(e => e.FullName));
        Assert.Equal(SaveFiles.HashOf(SaveFiles.Read(Folder, save)!, zipped: true), SaveFiles.Hash(Folder, save));
    }

    [Fact]
    public void The_folder_the_game_wrote_wins_over_the_current_user_s()
    {
        const string Other = "C4B7CEEF793BEAEE7200000000000000";
        var learned = new[] { $"nand/user/save/0000000000000000/{Other}/{MoonGarden}" };

        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.nsp", learned, new SwitchGame(MoonGarden, InesFolder)));

        Assert.Equal(new SavePart(MoonGarden, learned[0]), save.Parts![0]);
    }

    [Fact]
    public void Without_a_title_id_the_title_folder_written_is_the_save_and_without_either_there_s_none()
    {
        Assert.Empty(SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.xci", [], new SwitchGame(null, InesFolder)));
        Assert.Empty(SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.xci", [], new SwitchGame(MoonGarden, null)));

        WriteTitle(InesFolder, MoonGarden, "data.bin", "a");
        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.xci", [$"nand/user/save/0000000000000000/{InesFolder}/{MoonGarden}"], new SwitchGame(null, InesFolder)));
        Assert.Equal("0100ABCD12340000.zip", save.Name);
    }

    [Fact]
    public void A_session_learns_the_users_title_folders_it_wrote_and_nothing_else()
    {
        var start = DateTimeOffset.UtcNow.AddMinutes(-1);
        WriteTitle(InesFolder, MoonGarden, "data.bin", "a");
        WriteTitle(EdenUsers.Device, "0100000000AAA000", "data.bin", "a");
        WriteTitle(InesFolder, "cache", "data.bin", "a");
        var system = Path.Combine(Nand, "system", "save", "8000000000000010", "su", "data.bin");
        Directory.CreateDirectory(Path.GetDirectoryName(system)!);
        File.WriteAllText(system, "a");
        WriteTitle(InesFolder, "0100000000BBB000", "data.bin", "old");
        File.SetLastWriteTimeUtc(TitleFile(InesFolder, "0100000000BBB000", "data.bin"), start.UtcDateTime.AddHours(-1));

        Assert.Equal([$"nand/user/save/0000000000000000/{InesFolder}/{MoonGarden}"], SyncedSaves.Learn(ProfileSaves.Eden, Folder, start));
    }

    [Fact]
    public void The_server_s_zip_named_after_a_title_goes_into_the_user_s_folder_for_it()
    {
        var save = SyncedSaves.ForServerSwitch("autosave", "0100ABCD12340000 [2026-12-19_10-00-00-000].zip", InesFolder);

        Assert.Equal($"nand/user/save/0000000000000000/{InesFolder}/{MoonGarden}", save?.Parts![0].Folder);
        Assert.Null(SyncedSaves.ForServerSwitch("autosave", "0100ABCD12340000.zip", null));
        Assert.Null(SyncedSaves.ForServerSwitch("autosave.2", "0100ABCD12340000.zip", InesFolder));
        Assert.Null(SyncedSaves.ForServerSwitch("autosave", "0100ABCD12340800.zip", InesFolder));
        Assert.Null(SyncedSaves.ForServerSwitch("autosave", "Moon Garden.srm", InesFolder));
    }

    [Fact]
    public void A_save_from_the_server_replaces_the_title_folder_whole_and_leaves_nothing_beside_it()
    {
        WriteTitle(InesFolder, MoonGarden, "data_008_0000.bin", "old");
        WriteTitle(InesFolder, MoonGarden, "stale.bin", "old");
        var save = SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.nsp", [], new SwitchGame(MoonGarden, InesFolder)).Single();
        var bytes = Zip(($"{MoonGarden}/data_008_0000.bin", "new"));

        SaveFiles.Write(Folder, save, bytes);

        var userFolder = Path.GetDirectoryName(TitleFile(InesFolder, MoonGarden, "x"))!;
        Assert.Equal("new", File.ReadAllText(TitleFile(InesFolder, MoonGarden, "data_008_0000.bin")));
        Assert.False(File.Exists(TitleFile(InesFolder, MoonGarden, "stale.bin")));
        Assert.Equal([MoonGarden], Directory.GetDirectories(Path.GetDirectoryName(userFolder)!).Select(Path.GetFileName));
    }

    [Fact]
    public void The_device_s_save_of_the_game_travels_with_it_and_stays_when_a_zip_has_none()
    {
        WriteTitle(InesFolder, MoonGarden, "data.bin", "user");
        WriteTitle(EdenUsers.Device, MoonGarden, "island.bin", "island");
        WriteTitle(EdenUsers.Device, "0100000000AAA000", "other.bin", "another game's");
        var save = SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.nsp", [], new SwitchGame(MoonGarden, InesFolder)).Single();

        using (var zip = new ZipArchive(new MemoryStream(SaveFiles.Read(Folder, save)!)))
        {
            Assert.Equal([$"{MoonGarden}/data.bin", $"device/{MoonGarden}/island.bin"], zip.Entries.Select(e => e.FullName).Order(StringComparer.Ordinal));
        }

        SaveFiles.Write(Folder, save, Zip(($"{MoonGarden}/data.bin", "new")));
        Assert.Equal("island", File.ReadAllText(TitleFile(EdenUsers.Device, MoonGarden, "island.bin")));
        SaveFiles.Write(Folder, save, Zip(($"device/{MoonGarden}/island.bin", "new island")));

        Assert.Equal("new island", File.ReadAllText(TitleFile(EdenUsers.Device, MoonGarden, "island.bin")));
        Assert.Equal("new", File.ReadAllText(TitleFile(InesFolder, MoonGarden, "data.bin")));
        Assert.Equal("another game's", File.ReadAllText(TitleFile(EdenUsers.Device, "0100000000AAA000", "other.bin")));
    }

    [Fact]
    public void The_emulator_s_size_file_neither_travels_nor_goes()
    {
        WriteTitle(InesFolder, MoonGarden, ".yuzu_save_size", "here");
        var save = SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.nsp", [], new SwitchGame(MoonGarden, InesFolder)).Single();
        Assert.Null(SaveFiles.Hash(Folder, save));
        WriteTitle(InesFolder, MoonGarden, "data.bin", "a");
        var without = SaveFiles.HashOf(Zip(($"{MoonGarden}/data.bin", "a")), zipped: true);

        Assert.Equal(without, SaveFiles.Hash(Folder, save));
        SaveFiles.Write(Folder, save, Zip(($"{MoonGarden}/data.bin", "b"), ($"{MoonGarden}/.citron_save_size", "theirs")));

        Assert.Equal("here", File.ReadAllText(TitleFile(InesFolder, MoonGarden, ".yuzu_save_size")));
        Assert.False(File.Exists(TitleFile(InesFolder, MoonGarden, ".citron_save_size")));
        Assert.Equal("b", File.ReadAllText(TitleFile(InesFolder, MoonGarden, "data.bin")));
    }

    [Theory]
    [InlineData("../0100000000AAA000/data.bin")]
    [InlineData("0100ABCD12340000/../0100000000AAA000/data.bin")]
    [InlineData("0100000000AAA000/data.bin")]
    [InlineData("data.bin")]
    public void A_zip_with_a_file_outside_the_title_folder_writes_nothing(string name)
    {
        WriteTitle(InesFolder, MoonGarden, "data.bin", "old");
        var save = SyncedSaves.Of(ProfileSaves.Eden, Folder, "Moon Garden.nsp", [], new SwitchGame(MoonGarden, InesFolder)).Single();

        Assert.Throws<SaveFileException>(() => SaveFiles.Write(Folder, save, Zip(($"{MoonGarden}/data.bin", "new"), (name, "evil"))));

        Assert.Equal("old", File.ReadAllText(TitleFile(InesFolder, MoonGarden, "data.bin")));
        Assert.False(Directory.Exists(Path.Combine(Nand, "user", "save", "0000000000000000", InesFolder, "0100000000AAA000")));
    }

    private static byte[] Zip(params (string Name, string Content)[] files)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, content) in files)
            {
                using var writer = new StreamWriter(zip.CreateEntry(name).Open());
                writer.Write(content);
            }
        }

        return bytes.ToArray();
    }
}
