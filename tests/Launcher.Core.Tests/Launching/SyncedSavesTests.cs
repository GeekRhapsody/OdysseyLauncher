using System.IO.Compression;
using System.Text;
using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.Romm;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>R2: which of a profile's files are a game's saves, how they hash and travel, and their kept copies.</summary>
public sealed class SyncedSavesTests : IDisposable
{
    private readonly TempDir _dir = new();

    private string Folder => _dir.Combine("saves", "ana", "snes");

    public void Dispose() => _dir.Dispose();

    [Fact]
    public void Only_the_kinds_in_R2_sync_and_PCSX2_only_with_a_card_of_the_game_s_own()
    {
        Assert.True(SyncedSaves.Supports(ProfileSaves.RetroArch, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Ppsspp, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Pcsx2, MemoryCardMode.File));
        Assert.False(SyncedSaves.Supports(ProfileSaves.Pcsx2, MemoryCardMode.Folder));
        Assert.False(SyncedSaves.Supports(ProfileSaves.Dolphin, MemoryCardMode.Folder));
        Assert.False(SyncedSaves.Supports(ProfileSaves.Eden, MemoryCardMode.Folder));
        Assert.False(SyncedSaves.Supports(null, MemoryCardMode.Folder));
    }

    [Fact]
    public void RetroArch_s_save_and_clock_are_named_after_the_launch_target()
    {
        var saves = SyncedSaves.Of(ProfileSaves.RetroArch, Folder, _dir.Combine("ROMs", "snes", "F-Zero (USA).sfc"), []);

        Assert.Equal([("autosave", "F-Zero (USA).srm"), ("autosave.rtc", "F-Zero (USA).rtc")], saves.Select(s => (s.Slot, s.Name)));
        Assert.All(saves, s => Assert.False(s.Zipped));
    }

    [Fact]
    public void PCSX2_s_card_of_the_game_s_own_leaves_out_its_disc()
    {
        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Pcsx2, Folder, _dir.Combine("ROMs", "ps2", "Game (Europe) (Disc 2).chd"), []));

        Assert.Equal(("autosave", "Game (Europe).ps2"), (save.Slot, save.Name));
    }

    [Fact]
    public void Mednafen_s_files_of_the_game_are_a_slot_each_and_others_aren_t_its()
    {
        const string md5 = "0123456789abcdef0123456789abcdef";
        _dir.File($"saves/ana/snes/Game (USA).{md5}.sav");
        _dir.File($"saves/ana/snes/Game (USA).{md5}.0.mcr");
        _dir.File($"saves/ana/snes/Game (USA) (Rev 1).{md5}.sav");
        _dir.File("saves/ana/snes/Game (USA).cfg");

        var saves = SyncedSaves.Of(ProfileSaves.Mednafen, Folder, _dir.Combine("ROMs", "Game (USA).cue"), []);

        Assert.Equal([("autosave", $"Game (USA).{md5}.sav"), ("autosave.0.mcr", $"Game (USA).{md5}.0.mcr")], saves.Select(s => (s.Slot, s.Name)).OrderBy(s => s.Slot, StringComparer.Ordinal));
    }

    [Fact]
    public void DuckStation_s_cards_are_by_file_title_or_as_learned_and_never_the_shared_one()
    {
        _dir.File("saves/ana/snes/Wipeout 3 (Europe)_1.mcd", modifiedUtc: new DateTime(2026, 12, 1, 0, 0, 0, DateTimeKind.Utc));
        var since = new DateTimeOffset(2026, 12, 13, 10, 0, 0, TimeSpan.Zero);
        _dir.File("saves/ana/snes/WipEout 3_1.mcd", modifiedUtc: since.UtcDateTime.AddMinutes(5));
        _dir.File("saves/ana/snes/WipEout 3_2.mcd", modifiedUtc: since.UtcDateTime.AddMinutes(5));
        _dir.File("saves/ana/snes/shared_card_1.mcd", modifiedUtc: since.UtcDateTime.AddMinutes(5));

        var learned = SyncedSaves.Learn(ProfileSaves.DuckStation, Folder, since);
        var saves = SyncedSaves.Of(ProfileSaves.DuckStation, Folder, _dir.Combine("ROMs", "Wipeout 3 (Europe).chd"), learned);

        Assert.Equal(["WipEout 3_1.mcd", "WipEout 3_2.mcd"], learned.Order(StringComparer.Ordinal));
        Assert.Equal([("autosave", "WipEout 3_1.mcd"), ("autosave.2", "WipEout 3_2.mcd")], saves.Select(s => (s.Slot, s.Name)));
    }

    [Fact]
    public void A_PSP_game_s_save_folders_go_as_one_zip_named_by_its_id()
    {
        _dir.File("saves/ana/snes/PSP/SAVEDATA/ULUS10041DATA00/DATA.BIN", "a");
        _dir.File("saves/ana/snes/PSP/SAVEDATA/ULUS10041SYS/SYS.BIN", "b");
        _dir.File("saves/ana/snes/PSP/SAVEDATA/ULES00151/DATA.BIN", "c");

        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Ppsspp, Folder, _dir.Combine("ROMs", "Game [ULUS10041].cso"), []));

        Assert.Equal(("autosave", "ULUS10041.zip", true), (save.Slot, save.Name, save.Zipped));
        Assert.Equal(["PSP/SAVEDATA/ULUS10041DATA00", "PSP/SAVEDATA/ULUS10041SYS"], save.Paths);
    }

    [Fact]
    public void A_PSP_game_whose_id_can_t_be_read_has_the_folders_it_wrote()
    {
        var since = new DateTimeOffset(2026, 12, 13, 10, 0, 0, TimeSpan.Zero);
        _dir.File("saves/ana/snes/PSP/SAVEDATA/NPUH10000GAME/DATA.BIN", "a", since.UtcDateTime.AddMinutes(1));
        _dir.File("saves/ana/snes/PSP/SAVEDATA/ULES00151/DATA.BIN", "c", since.UtcDateTime.AddDays(-1));
        var rom = _dir.Combine("ROMs", "Game.cso");

        Assert.Empty(SyncedSaves.Of(ProfileSaves.Ppsspp, Folder, rom, []));
        var learned = SyncedSaves.Learn(ProfileSaves.Ppsspp, Folder, since);
        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Ppsspp, Folder, rom, learned));

        Assert.Equal(["PSP/SAVEDATA/NPUH10000GAME"], learned);
        Assert.Equal(("NPUH10000.zip", 1), (save.Name, save.Paths.Count));
    }

    [Fact]
    public void A_PSP_ISO_s_id_is_its_PARAM_SFO_s_DISC_ID()
    {
        var iso = _dir.Combine("ROMs", "Game (USA).iso");
        Directory.CreateDirectory(Path.GetDirectoryName(iso)!);
        File.WriteAllBytes(iso, PspIso("ULUS10041"));

        Assert.Equal("ULUS10041", TitleId.ReadPsp(iso));
        Assert.Null(TitleId.ReadPsp(_dir.File("ROMs/Other.iso", "not an image")));
    }

    [Theory]
    [InlineData("Amida (Japan) [2026-12-13_22-08-14-872].srm", "Amida (Japan).srm")]
    [InlineData("ULJM00000 [2026-12-13_22-09-07-974].zip", "ULJM00000.zip")]
    [InlineData("Game [2026-12-13_22-08-14].srm", "Game.srm")]
    [InlineData("Game [b1].srm", "Game [b1].srm")]
    public void RomM_s_time_tag_is_taken_off_a_name(string server, string local) => Assert.Equal(local, SyncedSaves.WithoutTimeTag(server));

    [Fact]
    public void A_server_save_s_name_is_used_only_when_it_could_be_the_game_s()
    {
        const string md5 = "0123456789abcdef0123456789abcdef";
        var rom = _dir.Combine("ROMs", "Game (USA).cue");

        Assert.Equal($"Game (USA).{md5}.sav", SyncedSaves.ForServer(ProfileSaves.Mednafen, rom, "autosave", $"Game (USA).{md5} [2026-12-13_22-08-14-872].sav")?.Name);
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.Mednafen, rom, "autosave", $"Other.{md5}.sav"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.Mednafen, rom, "autosave.bkr", $"Game (USA).{md5}.sav"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.DuckStation, rom, "autosave", "../x_1.mcd"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.DuckStation, rom, "autosave", "shared_card_1.mcd"));
        Assert.True(SyncedSaves.ForServer(ProfileSaves.Ppsspp, rom, "autosave", "ULUS10041 [2026-12-13_22-08-14-872].zip")!.Zipped);
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.RetroArch, rom, "autosave", "Game (USA).srm"));
    }

    [Fact]
    public void A_zipped_save_hashes_as_RomM_hashed_the_one_recorded()
    {
        // The three files of the zip uploaded to the owner's RomM 5.5.2 (named from SAVEDATA/), which RomM hashed as
        // upload-zip.json says.
        var root = _dir.Combine("psp", "PSP");
        Write(root, "SAVEDATA/ULJM00000DATA00/DATA.BIN", [.. Enumerable.Range(0, 2560).Select(i => (byte)(i % 256))]);
        Write(root, "SAVEDATA/ULJM00000DATA00/PARAM.SFO", Encoding.ASCII.GetBytes(string.Concat(Enumerable.Repeat("PSF", 50))));
        Write(root, "SAVEDATA/ULJM00000SYS/SYS.BIN", Encoding.ASCII.GetBytes(new string('x', 100)));
        var save = new SyncedSave("autosave", "ULJM00000.zip", ["SAVEDATA/ULJM00000DATA00", "SAVEDATA/ULJM00000SYS"], Zipped: true);
        using var recorded = System.Text.Json.JsonDocument.Parse(RommSaveClientTests.Saves("upload-zip.json"));
        var romm = recorded.RootElement.GetProperty("content_hash").GetString();

        var here = SaveFiles.Hash(root, save);
        var travelled = SaveFiles.HashOf(SaveFiles.Read(root, save)!, zipped: true);

        Assert.Equal(romm, here);
        Assert.Equal(romm, travelled);
    }

    [Fact]
    public void A_zip_from_the_server_writes_its_files_beside_the_others_and_never_outside_SAVEDATA()
    {
        var root = _dir.Combine("psp");
        Write(root, "PSP/SAVEDATA/ULUS10041DATA00/OLD.BIN", [1]);
        var save = new SyncedSave("autosave", "ULUS10041.zip", [], Zipped: true);

        SaveFiles.Write(root, save, Zip(("PSP/SAVEDATA/ULUS10041DATA00/DATA.BIN", [7, 7])));
        var escape = Assert.Throws<SaveFileException>(() => SaveFiles.Write(root, save, Zip(("PSP/SAVEDATA/../../evil.txt", [6]), ("PSP/SAVEDATA/X/Y.BIN", [5]))));

        Assert.Equal([7, 7], File.ReadAllBytes(Path.Combine(root, "PSP", "SAVEDATA", "ULUS10041DATA00", "DATA.BIN")));
        Assert.True(File.Exists(Path.Combine(root, "PSP", "SAVEDATA", "ULUS10041DATA00", "OLD.BIN")));
        Assert.Contains("outside", escape.Message, StringComparison.Ordinal);
        Assert.False(File.Exists(Path.Combine(root, "PSP", "SAVEDATA", "X", "Y.BIN")));
    }

    [Fact]
    public void Kept_copies_are_the_last_five_and_a_copy_of_the_same_bytes_isn_t_made_twice()
    {
        var root = _dir.Combine("backups");
        var save = new SyncedSave("autosave", "F-Zero (USA).srm", ["F-Zero (USA).srm"], Zipped: false);
        var at = new DateTimeOffset(2026, 12, 13, 10, 0, 0, TimeSpan.Zero);
        for (var i = 0; i < 7; i++)
        {
            byte[] bytes = [(byte)i];
            SaveBackups.Keep(root, "snes", save, bytes, SaveFiles.Md5(bytes), i % 2 == 0 ? KeptFrom.Here : KeptFrom.Server, at.AddMinutes(i));
        }

        SaveBackups.Keep(root, "snes", save, [6], SaveFiles.Md5([6]), KeptFrom.Here, at.AddHours(1));
        var copies = SaveBackups.List(root, "snes", save.Name);

        Assert.Equal(SaveBackups.Kept, copies.Count);
        Assert.Equal([6, 5, 4, 3, 2], copies.Select(c => (int)File.ReadAllBytes(c.Path)[0]));
        Assert.Equal((KeptFrom.Here, at.AddMinutes(6)), (copies[0].From, copies[0].At));
        Assert.Equal(KeptFrom.Server, copies[1].From);
    }

    [Fact]
    public void Restoring_a_kept_copy_keeps_the_save_as_it_is_first()
    {
        var root = _dir.Combine("backups");
        var save = new SyncedSave("autosave", "F-Zero (USA).srm", ["F-Zero (USA).srm"], Zipped: false);
        Write(Folder, "F-Zero (USA).srm", [9]);
        var old = SaveBackups.Keep(root, "snes", save, [1], SaveFiles.Md5([1]), KeptFrom.Server, DateTimeOffset.UnixEpoch);

        SaveBackups.Restore(root, "snes", Folder, save, old, new DateTimeOffset(2026, 12, 13, 10, 0, 0, TimeSpan.Zero));

        Assert.Equal([1], File.ReadAllBytes(Path.Combine(Folder, "F-Zero (USA).srm")));
        Assert.NotNull(SaveBackups.Find(root, "snes", save.Name, SaveFiles.Md5([9])));
    }

    private static void Write(string root, string relative, byte[] bytes)
    {
        var path = Path.Combine(root, relative);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
    }

    private static byte[] Zip(params (string Name, byte[] Bytes)[] entries)
    {
        using var stream = new MemoryStream();
        using (var zip = new ZipArchive(stream, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, bytes) in entries)
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write(bytes);
            }
        }

        return stream.ToArray();
    }

    /// <summary>A minimal ISO 9660 image: a primary volume descriptor, a root with PSP_GAME, and PARAM.SFO holding DISC_ID.</summary>
    private static byte[] PspIso(string discId)
    {
        const int sector = 2048;
        var image = new byte[sector * 24];
        var sfo = Sfo(discId);
        Array.Copy(sfo, 0, image, 22 * sector, sfo.Length);
        image[16 * sector] = 1;
        Encoding.ASCII.GetBytes("CD001").CopyTo(image, (16 * sector) + 1);
        DirectoryRecord(image, (16 * sector) + 156, 20, sector, true, "\0");
        DirectoryRecord(image, 20 * sector, 21, sector, true, "PSP_GAME");
        DirectoryRecord(image, 21 * sector, 22, sfo.Length, false, "PARAM.SFO;1");
        return image;
    }

    private static void DirectoryRecord(byte[] image, int at, int extent, int size, bool directory, string name)
    {
        var length = 33 + name.Length + (name.Length % 2 == 0 ? 1 : 0);
        image[at] = (byte)length;
        BitConverter.GetBytes(extent).CopyTo(image, at + 2);
        BitConverter.GetBytes(size).CopyTo(image, at + 10);
        image[at + 25] = (byte)(directory ? 2 : 0);
        image[at + 32] = (byte)name.Length;
        Encoding.ASCII.GetBytes(name).CopyTo(image, at + 33);
    }

    private static byte[] Sfo(string discId)
    {
        // The header, one index entry, the key "DISC_ID\0", then its value.
        var sfo = new byte[20 + 16 + 8 + 16];
        "\0PSF"u8.ToArray().CopyTo(sfo, 0);
        BitConverter.GetBytes(36).CopyTo(sfo, 8);
        BitConverter.GetBytes(44).CopyTo(sfo, 12);
        BitConverter.GetBytes(1).CopyTo(sfo, 16);
        BitConverter.GetBytes((short)0).CopyTo(sfo, 20);
        BitConverter.GetBytes(16).CopyTo(sfo, 24);
        "DISC_ID\0"u8.ToArray().CopyTo(sfo, 36);
        Encoding.ASCII.GetBytes(discId).CopyTo(sfo, 44);
        return sfo;
    }
}
