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
    public void Only_the_synced_kinds_sync_and_PCSX2_only_with_a_card_of_the_game_s_own()
    {
        Assert.True(SyncedSaves.Supports(ProfileSaves.RetroArch, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Ppsspp, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Pcsx2, MemoryCardMode.File));
        Assert.False(SyncedSaves.Supports(ProfileSaves.Pcsx2, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Dolphin, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Eden, MemoryCardMode.Folder));
        Assert.True(SyncedSaves.Supports(ProfileSaves.Azahar, MemoryCardMode.Folder));
        Assert.False(SyncedSaves.Supports(ProfileSaves.Rpcs3, MemoryCardMode.Folder));
        Assert.False(SyncedSaves.Supports(null, MemoryCardMode.Folder));
    }

    [Fact]
    public void A_save_written_again_within_the_same_tick_of_the_file_system_s_clock_gets_its_new_hash()
    {
        // Windows' file times move about every 15 ms: a hash remembered by size and time missed the second write.
        var save = new SyncedSave(SyncedSaves.Autosave, "Game.srm", ["Game.srm"], Zipped: false);
        var path = _dir.File("saves/ana/snes/Game.srm", "old");
        _ = SaveFiles.Hash(Folder, save);
        File.WriteAllText(path, "one");
        var tick = File.GetLastWriteTimeUtc(path);
        var first = SaveFiles.Hash(Folder, save);

        _dir.File("saves/ana/snes/Game.srm", "two", tick);

        Assert.NotEqual(first, SaveFiles.Hash(Folder, save));
    }

    [Fact]
    public void A_save_written_again_with_the_same_size_gets_its_new_hash()
    {
        var save = SyncedSaves.PcGame("Lighthouse");
        var file = _dir.File("saves/ana/snes/Lighthouse/Saves/slot1.sav", "AAAA");
        var first = SaveFiles.Hash(Folder, save);

        File.WriteAllText(file, "BBBB");
        File.SetLastWriteTimeUtc(file, File.GetLastWriteTimeUtc(file).AddSeconds(5));

        Assert.NotEqual(first, SaveFiles.Hash(Folder, save));
        Assert.Equal(SaveFiles.HashOf(SaveFiles.Read(Folder, save)!, zipped: true), SaveFiles.Hash(Folder, save));
    }

    [Fact]
    public void RetroArch_s_save_and_clock_are_named_after_the_launch_target()
    {
        var saves = SyncedSaves.Of(ProfileSaves.RetroArch, Folder, _dir.Combine("ROMs", "snes", "F-Zero (USA).sfc"), []);

        Assert.Equal([("autosave", "F-Zero (USA).srm"), ("autosave.rtc", "F-Zero (USA).rtc")], saves.Select(s => (s.Slot, s.Name)));
        Assert.All(saves, s => Assert.False(s.Zipped));
    }

    [Fact]
    public void A_core_s_own_files_of_the_game_are_its_saves_but_states_and_shared_files_aren_t()
    {
        // What Beetle Saturn and Genesis Plus GX wrote in the owner's profile folders (2026-12-13), and RetroArch's states.
        foreach (var name in (string[])["3D Lemmings (Europe).srm", "3D Lemmings (Europe).bcr", "3D Lemmings (Europe).smpc", "3D Lemmings (Europe).1.mcr",
            "3D Lemmings (Europe).state", "3D Lemmings (Europe).state3", "3D Lemmings (Europe).state.auto", "3D Lemmings (Europe).state1.png",
            "3D Lemmings (Europe).png", "3D Lemmings (Europe).srm.tmp", "3D Lemmings (Europe).srm.bak", "3D Lemmings (Europe) (Disc 2).srm", "scd_E.brm", "4Mbit_cart.brm"])
        {
            _dir.File($"saves/ana/snes/{name}");
        }

        var saves = SyncedSaves.Of(ProfileSaves.RetroArch, Folder, _dir.Combine("ROMs", "3D Lemmings (Europe).chd"), []);

        Assert.Equal(
            [("autosave", "3D Lemmings (Europe).srm"), ("autosave.1.mcr", "3D Lemmings (Europe).1.mcr"), ("autosave.bcr", "3D Lemmings (Europe).bcr"),
                ("autosave.rtc", "3D Lemmings (Europe).rtc"), ("autosave.smpc", "3D Lemmings (Europe).smpc")],
            saves.Select(s => (s.Slot, s.Name)).OrderBy(s => s.Slot, StringComparer.Ordinal));
    }

    [Fact]
    public void A_Mega_CD_game_s_own_backup_RAM_is_its_save_and_the_shared_ones_aren_t()
    {
        // Genesis Plus GX with per-game backup RAM (ProfileSaves.SegaCd.cs); the RAM cart stays shared.
        foreach (var name in (string[])["Snatcher (Europe).brm", "scd_E.brm", "4Mbit_cart.brm", "Snatcher (Europe).state1"])
        {
            _dir.File($"saves/ana/snes/{name}");
        }

        var saves = SyncedSaves.Of(ProfileSaves.RetroArch, Folder, _dir.Combine("ROMs", "Snatcher (Europe).cue"), []);

        Assert.Equal(
            [("autosave", "Snatcher (Europe).srm"), ("autosave.brm", "Snatcher (Europe).brm"), ("autosave.rtc", "Snatcher (Europe).rtc")],
            saves.Select(s => (s.Slot, s.Name)).OrderBy(s => s.Slot, StringComparer.Ordinal));
    }

    [Fact]
    public void A_RetroArch_save_from_the_server_is_named_after_this_computer_s_file()
    {
        var rom = _dir.Combine("ROMs", "3D Lemmings (Europe).chd");

        Assert.Equal("3D Lemmings (Europe).bcr", SyncedSaves.ForServer(ProfileSaves.RetroArch, rom, "autosave.bcr", "Lemmings 3D [2026-12-13_22-08-14-872].bcr")?.Name);
        Assert.Equal("3D Lemmings (Europe).srm", SyncedSaves.ForServer(ProfileSaves.RetroArch, rom, "autosave", "Lemmings 3D.srm")?.Name);
        Assert.Equal("3D Lemmings (Europe).brm", SyncedSaves.ForServer(ProfileSaves.RetroArch, rom, "autosave.brm", "3D Lemmings (Europe) [2026-12-14_10-00-00].brm")?.Name);
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.RetroArch, rom, "autosave.state1", "x.state1"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.RetroArch, rom, "autosave.../../x", "x"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.RetroArch, rom, "quicksave", "x.srm"));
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
        Assert.Equal(["ULUS10041DATA00", "ULUS10041SYS"], save.Paths);
    }

    [Fact]
    public void A_profile_s_psp_folder_has_its_save_folders_straight_in_it_as_PPSSPP_writes_them()
    {
        // As on the owner's computer (2026-12-13): the launch's memory stick is <profile>/psp, which PPSSPP takes for its PSP folder.
        var since = new DateTimeOffset(2026, 12, 13, 23, 0, 0, TimeSpan.Zero);
        _dir.File("saves/ana/psp/SAVEDATA/NPUZ00241DATA/PARAM.SFO", "a", since.UtcDateTime.AddMinutes(51));
        _dir.File("saves/ana/psp/SAVEDATA/ULES000110000/MERCURY.DAT", "b", since.UtcDateTime.AddMinutes(53));
        var folder = _dir.Combine("saves", "ana", "psp");

        var learned = SyncedSaves.Learn(ProfileSaves.Ppsspp, folder, since);
        var save = Assert.Single(SyncedSaves.Of(ProfileSaves.Ppsspp, folder, _dir.Combine("ROMs", "Archer Maclean's Mercury (Europe, Australia).chd"), ["SAVEDATA/ULES000110000"]));

        Assert.Equal(["SAVEDATA/NPUZ00241DATA", "SAVEDATA/ULES000110000"], learned.Order(StringComparer.Ordinal));
        Assert.Equal(("ULES00011.zip", "ULES000110000"), (save.Name, Assert.Single(save.Paths)));
        Assert.NotNull(SaveFiles.Hash(folder, save));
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

        Assert.Equal(["SAVEDATA/NPUH10000GAME"], learned);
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

    [Theory]
    [InlineData("Amida (Japan) [2026-12-14_16-30-09-441].state", "2026-12-14T16:30:09.4410000+00:00")]
    [InlineData("Amida (Japan).state [2026-12-14_16-29-55-715].auto", "2026-12-14T16:29:55.7150000+00:00")]
    [InlineData("Game [2026-12-13_22-08-14].srm", "2026-12-13T22:08:14.0000000+00:00")]
    [InlineData("Game [b1].srm", null)]
    [InlineData("Game [2026-13-40_22-08-14].srm", null)]
    public void RomM_s_time_tag_is_when_it_stored_the_file_in_UTC(string server, string? at) =>
        Assert.Equal(at, SyncedSaves.TimeOfTag(server)?.ToString("O", System.Globalization.CultureInfo.InvariantCulture));

    [Fact]
    public void A_server_save_s_name_is_used_only_when_it_could_be_the_game_s()
    {
        const string md5 = "0123456789abcdef0123456789abcdef";
        var rom = _dir.Combine("ROMs", "Game (USA).cue");

        Assert.Equal($"Game (USA).{md5}.sav", SyncedSaves.ForServer(ProfileSaves.Mednafen, rom, "autosave", $"Game (USA).{md5} [2026-12-13_22-08-14-872].sav")?.Name);
        Assert.Equal($"Game (USA).{md5}.sav", SyncedSaves.ForServer(ProfileSaves.Mednafen, rom, "autosave", $"Game (Europe).{md5}.sav")?.Name);
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.Mednafen, rom, "autosave", "Other.sav"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.Mednafen, rom, "autosave.bkr", $"Game (USA).{md5}.sav"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.DuckStation, rom, "autosave", "../x_1.mcd"));
        Assert.Null(SyncedSaves.ForServer(ProfileSaves.DuckStation, rom, "autosave", "shared_card_1.mcd"));
        Assert.True(SyncedSaves.ForServer(ProfileSaves.Ppsspp, rom, "autosave", "ULUS10041 [2026-12-13_22-08-14-872].zip")!.Zipped);
    }

    [Fact]
    public void A_zipped_save_hashes_as_RomM_hashed_the_one_recorded()
    {
        // The three files of the zip uploaded to the owner's RomM 5.5.2 (named from SAVEDATA/, as they were until
        // 2026-12-26), which RomM hashed as upload-zip.json says.
        var root = _dir.Combine("psp", "PSP");
        Write(root, "SAVEDATA/ULJM00000DATA00/DATA.BIN", [.. Enumerable.Range(0, 2560).Select(i => (byte)(i % 256))]);
        Write(root, "SAVEDATA/ULJM00000DATA00/PARAM.SFO", Encoding.ASCII.GetBytes(string.Concat(Enumerable.Repeat("PSF", 50))));
        Write(root, "SAVEDATA/ULJM00000SYS/SYS.BIN", Encoding.ASCII.GetBytes(new string('x', 100)));
        var save = new SyncedSave("autosave", "ULJM00000.zip", ["ULJM00000DATA00", "ULJM00000SYS"], Zipped: true);
        Assert.Equal(root, ProfileSaves.PpssppPspFolder(root));
        using var recorded = System.Text.Json.JsonDocument.Parse(RommSaveClientTests.Saves("upload-zip.json"));
        var romm = recorded.RootElement.GetProperty("content_hash").GetString();

        var travelled = SaveFiles.HashOf(SaveFiles.Read(root, save)!, zipped: true);

        Assert.Equal(romm, SaveFiles.FormerHash(root, save));
        Assert.Equal(SaveFiles.Hash(root, save), travelled);
        Assert.NotEqual(romm, travelled);
    }

    [Fact]
    public void A_zip_from_the_server_writes_its_files_beside_the_others_and_never_outside_SAVEDATA()
    {
        var root = _dir.Combine("psp");
        Write(root, "SAVEDATA/ULUS10041DATA00/OLD.BIN", [1]);
        var save = new SyncedSave("autosave", "ULUS10041.zip", [], Zipped: true);

        SaveFiles.Write(root, save, Zip(("ULUS10041DATA00/DATA.BIN", [7, 7])));
        SaveFiles.Write(root, save, Zip(("SAVEDATA/ULUS10041DATA00/OLD_ZIP.BIN", [8])));
        var escape = Assert.Throws<SaveFileException>(() => SaveFiles.Write(root, save, Zip(("SAVEDATA/../../evil.txt", [6]), ("SAVEDATA/X/Y.BIN", [5]))));
        var escapeNow = Assert.Throws<SaveFileException>(() => SaveFiles.Write(root, save, Zip(("X/Y.BIN", [5]), ("../evil.txt", [6]))));
        var outside = Assert.Throws<SaveFileException>(() => SaveFiles.Write(root, save, Zip(("SAVEDATA/X/Y.BIN", [5]), ("SYSTEM/ppsspp.ini", [4]))));
        var loose = Assert.Throws<SaveFileException>(() => SaveFiles.Write(root, save, Zip(("X/Y.BIN", [5]), ("DATA.BIN", [4]))));

        Assert.Equal([7, 7], File.ReadAllBytes(Path.Combine(root, "SAVEDATA", "ULUS10041DATA00", "DATA.BIN")));
        Assert.True(File.Exists(Path.Combine(root, "SAVEDATA", "ULUS10041DATA00", "OLD.BIN")));
        Assert.Contains("outside", escape.Message, StringComparison.Ordinal);
        Assert.All((SaveFileException[])[escapeNow, outside, loose], e => Assert.Contains("outside", e.Message, StringComparison.Ordinal));
        Assert.Equal([8], File.ReadAllBytes(Path.Combine(root, "SAVEDATA", "ULUS10041DATA00", "OLD_ZIP.BIN")));
        Assert.False(File.Exists(Path.Combine(root, "SAVEDATA", "X", "Y.BIN")));
        Assert.False(File.Exists(Path.Combine(root, "SAVEDATA", "DATA.BIN")));
        Assert.False(File.Exists(Path.Combine(root, "SYSTEM", "ppsspp.ini")));
    }

    [Fact]
    public void A_PSP_copy_kept_in_the_old_zip_is_put_back()
    {
        var root = _dir.Combine("psp");
        var backups = _dir.Combine("backups");
        var save = new SyncedSave("autosave", "ULUS10041.zip", ["ULUS10041DATA00"], Zipped: true);
        var old = Zip(("SAVEDATA/ULUS10041DATA00/DATA.BIN", [7]));
        Write(root, "SAVEDATA/ULUS10041DATA00/DATA.BIN", [1]);
        var copy = SaveBackups.Keep(backups, "psp", save, old, SaveFiles.HashOf(old, zipped: true), KeptFrom.Here, DateTimeOffset.UnixEpoch);

        SaveBackups.Restore(backups, "psp", root, save, copy, DateTimeOffset.UnixEpoch.AddDays(1));

        Assert.Equal([7], File.ReadAllBytes(Path.Combine(root, "SAVEDATA", "ULUS10041DATA00", "DATA.BIN")));
        Assert.Equal(2, SaveBackups.List(backups, "psp", save.Name).Count);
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
