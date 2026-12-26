using System.IO.Compression;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A GameCube or Wii game's save on Dolphin (R7; A5 RomM, "Save sync", dolphin): the GameCube's <c>.gci</c> files by
/// their header's code, the Wii's title <c>data/</c> folder, in standalone Dolphin's folders and the core's, zipped in the
/// shape RomM converts (docs/romm-api.md, "GameCube and Wii"); a zip from the server never touches another game's save.
/// </summary>
public sealed class DolphinSavesTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Folder => _dir.Combine("gc");

    private void WriteFile(string relative, byte[] bytes)
    {
        var path = Path.Combine(Folder, relative);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
    }

    private static SyncedSave Save(string folder, string target, bool wii = false, bool core = false) =>
        Assert.Single(SyncedSaves.Of(ProfileSaves.Dolphin, folder, "game.rvz", [], dolphinGame: new DolphinGame(target, wii, core)));

    private static byte[] Zip(params (string Name, byte[] Bytes)[] files)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, content) in files)
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write(content);
            }
        }

        return bytes.ToArray();
    }

    private static string[] Names(byte[] zip)
    {
        using var archive = new ZipArchive(new MemoryStream(zip));
        return [.. archive.Entries.Select(e => e.FullName).Order(StringComparer.Ordinal)];
    }

    [Fact]
    public void A_GameCube_game_s_save_is_its_gci_files_by_their_header_s_code_at_the_zip_s_root()
    {
        WriteFile("Card A/51-GILE-save one.gci", NintendoDiscs.Gci("GILE", "save one", 1, "51"));
        WriteFile("Card A/51-GILE-save two.gci", NintendoDiscs.Gci("GILE", "save two", 2, "51"));
        WriteFile("Card A/renamed by hand.gci", NintendoDiscs.Gci("GILE", "save three", 3, "51"));
        WriteFile("Card A/01-GTEE-other game.gci", NintendoDiscs.Gci("GTEE", "other", 4));
        WriteFile("Card A/51-GILE-deleted.gci.deleted", NintendoDiscs.Gci("GILE", "deleted", 5, "51"));

        var save = Save(Folder, "GILE");

        Assert.Equal(("GILE.zip", "Card A", "GILE"), (save.Name, save.Root, save.CardCode));
        Assert.Equal(["51-GILE-save one.gci", "51-GILE-save two.gci", "renamed by hand.gci"], Names(SaveFiles.Read(Folder, save)!));
    }

    [Fact]
    public void The_core_s_GameCube_save_is_in_its_region_folder_with_the_newest_and_else_its_country_s()
    {
        WriteFile("User/GC/EUR/Card A/01-GILP-old.gci", NintendoDiscs.Gci("GILP", "old", 1));
        File.SetLastWriteTimeUtc(Path.Combine(Folder, "User/GC/EUR/Card A/01-GILP-old.gci"), DateTime.UtcNow.AddDays(-2));
        WriteFile("User/GC/JAP/Card A/01-GILP-new.gci", NintendoDiscs.Gci("GILP", "new", 2));

        Assert.Equal("User/GC/JAP/Card A", Save(Folder, "GILP", core: true).Root);
        Assert.Equal("User/GC/USA/Card A", Save(Folder, "GTEE", core: true).Root);
        Assert.Equal("User/GC/EUR/Card A", Save(Folder, "GZLP", core: true).Root);
        Assert.Equal("User/GC/JAP/Card A", Save(Folder, "GZLJ", core: true).Root);
        Assert.Equal("Card A", Save(Folder, "GTEE").Root);
    }

    [Fact]
    public void A_GameCube_zip_replaces_the_game_s_files_and_leaves_every_other_game_s()
    {
        WriteFile("Card A/51-GILE-kept.gci", NintendoDiscs.Gci("GILE", "kept", 1, "51"));
        WriteFile("Card A/51-GILE-deleted elsewhere.gci", NintendoDiscs.Gci("GILE", "deleted elsewhere", 2, "51"));
        WriteFile("Card A/01-GTEE-other game.gci", NintendoDiscs.Gci("GTEE", "other", 3));
        var save = Save(Folder, "GILE");

        SaveFiles.Write(Folder, save, Zip(("51-GILE-kept.gci", NintendoDiscs.Gci("GILE", "kept", 9, "51"))));

        Assert.Equal(9, File.ReadAllBytes(Path.Combine(Folder, "Card A/51-GILE-kept.gci"))[0x40]);
        Assert.False(File.Exists(Path.Combine(Folder, "Card A/51-GILE-deleted elsewhere.gci")));
        Assert.True(File.Exists(Path.Combine(Folder, "Card A/01-GTEE-other game.gci")));
    }

    [Fact]
    public void A_lone_gci_travels_as_it_is_into_the_file_that_holds_the_same_save_else_Dolphin_s_name()
    {
        WriteFile("Card A/renamed by hand.gci", NintendoDiscs.Gci("GILE", "season", 1, "51"));
        WriteFile("Card A/01-GTEE-other game.gci", NintendoDiscs.Gci("GTEE", "other", 3));
        var save = Save(Folder, "GILE");
        Assert.Equal(("renamed by hand.gci", 1), (save.SentName, SaveFiles.Read(Folder, save)![0x40]));
        Assert.Equal(SaveFiles.HashOf(SaveFiles.Read(Folder, save)!, save), SaveFiles.Hash(Folder, save));

        SaveFiles.Write(Folder, save, NintendoDiscs.Gci("GILE", "season", 9, "51"));
        Assert.Equal(["01-GTEE-other game.gci", "renamed by hand.gci"], CardFiles());
        SaveFiles.Write(Folder, Save(Folder, "GILE"), NintendoDiscs.Gci("GILE", "a/b__c", 8, "51"));

        Assert.Equal(["01-GTEE-other game.gci", "51-GILE-a__2f__b__5f____5f__c.gci"], CardFiles());
    }

    [Fact]
    public void A_file_that_isn_t_the_game_s_gci_writes_nothing()
    {
        WriteFile("Card A/51-GILE-kept.gci", NintendoDiscs.Gci("GILE", "kept", 1, "51"));
        var save = Save(Folder, "GILE");

        foreach (var bytes in (byte[][])[[], [1, 2, 3], NintendoDiscs.Gci("GTEE", "other", 2), NintendoDiscs.Gci("GILE", "cut off", 2, "51")[..0x1000]])
        {
            Assert.Throws<SaveFileException>(() => SaveFiles.Write(Folder, save, bytes));
        }

        Assert.Equal(["51-GILE-kept.gci"], CardFiles());
        Assert.Equal(1, File.ReadAllBytes(Path.Combine(Folder, "Card A/51-GILE-kept.gci"))[0x40]);
    }

    [Fact]
    public void A_kept_copy_of_a_lone_gci_is_put_back()
    {
        var backups = _dir.Combine("backups");
        WriteFile("Card A/51-GILE-season.gci", NintendoDiscs.Gci("GILE", "season", 1, "51"));
        SaveBackups.KeepHere(backups, "gc", Folder, Save(Folder, "GILE"), DateTimeOffset.UnixEpoch);
        var copy = Assert.Single(SaveBackups.List(backups, "gc", "GILE.zip"));
        WriteFile("Card A/51-GILE-season.gci", NintendoDiscs.Gci("GILE", "season", 2, "51"));

        SaveBackups.Restore(backups, "gc", Folder, Save(Folder, "GILE"), copy, DateTimeOffset.UnixEpoch.AddDays(1));

        Assert.Equal(".gci", Path.GetExtension(copy.Path));
        Assert.Equal(1, File.ReadAllBytes(Path.Combine(Folder, "Card A/51-GILE-season.gci"))[0x40]);
        Assert.Equal(2, SaveBackups.List(backups, "gc", "GILE.zip").Count);
    }

    private IEnumerable<string?> CardFiles() => Directory.GetFiles(Path.Combine(Folder, "Card A")).Select(Path.GetFileName).Order(StringComparer.Ordinal);

    [Theory]
    [InlineData("01-GTEE-other game.gci", "GTEE")]
    [InlineData("sub/51-GILE-nested.gci", "GILE")]
    [InlineData("51-GILE-not a save.txt", "GILE")]
    [InlineData("../51-GILE-outside.gci", "GILE")]
    public void A_GameCube_zip_with_a_file_that_isn_t_one_of_the_game_s_saves_writes_nothing(string name, string code)
    {
        WriteFile("Card A/51-GILE-kept.gci", NintendoDiscs.Gci("GILE", "kept", 1, "51"));
        var save = Save(Folder, "GILE");
        var zip = Zip(("51-GILE-new.gci", NintendoDiscs.Gci("GILE", "new", 2, "51")), (name, NintendoDiscs.Gci(code, "x", 3)));

        Assert.Throws<SaveFileException>(() => SaveFiles.Write(Folder, save, zip));

        Assert.Equal(["51-GILE-kept.gci"], Directory.GetFiles(Path.Combine(Folder, "Card A")).Select(Path.GetFileName));
    }

    [Fact]
    public void A_Wii_game_s_save_is_its_title_s_data_folder_zipped_under_its_code_in_hex()
    {
        WriteFile("nand/title/00010000/534d3250/data/banner.bin", "WIBN"u8.ToArray());
        WriteFile("nand/title/00010000/534d3250/data/sub/deep.bin", [1, 2, 3]);
        WriteFile("nand/title/00010000/534d3250/content/title.tmd", [9]);

        var save = Save(Folder, "SM2P", wii: true);

        Assert.Equal(("SM2P.zip", "nand/title/00010000", "nand/title/00010000/534d3250/data"), (save.Name, save.Root, save.Whole));
        Assert.Equal(["534d3250/data/banner.bin", "534d3250/data/sub/deep.bin"], Names(SaveFiles.Read(Folder, save)!));
    }

    [Fact]
    public void A_Wii_game_s_data_folder_is_found_in_any_category_else_goes_in_its_target_s()
    {
        WriteFile("User/Wii/title/00010004/524d4345/data/save.bin", [1]);

        Assert.Equal("User/Wii/title/00010004", Save(Folder, "RMCE", wii: true, core: true).Root);
        Assert.Equal("User/Wii/title/00010004", Save(Folder, "00010000/524d4345", wii: true, core: true).Root);
        Assert.Equal("nand/title/00010001", Save(Folder, "00010001/57454d45", wii: true).Root);
        Assert.Equal("nand/title/00010000", Save(Folder, "SM2P", wii: true).Root);
    }

    [Fact]
    public void A_Wii_zip_replaces_the_data_folder_whole_and_leaves_the_title_s_content()
    {
        WriteFile("nand/title/00010000/534d3250/data/stale.bin", [1]);
        WriteFile("nand/title/00010000/534d3250/content/title.tmd", [9]);
        var save = Save(Folder, "00010000/534d3250", wii: true);

        SaveFiles.Write(Folder, save, Zip(("534d3250/data/banner.bin", "WIBN"u8.ToArray())));

        var title = Path.Combine(Folder, "nand/title/00010000/534d3250");
        Assert.Equal(["banner.bin"], Directory.GetFiles(Path.Combine(title, "data")).Select(Path.GetFileName));
        Assert.True(File.Exists(Path.Combine(title, "content/title.tmd")));
        Assert.Equal(["content", "data"], Directory.GetDirectories(title).Select(Path.GetFileName).Order(StringComparer.Ordinal));
    }

    [Theory]
    [InlineData("banner.bin")]
    [InlineData("524d4345/data/banner.bin")]
    [InlineData("534d3250/content/title.tmd")]
    public void A_Wii_zip_with_a_file_outside_the_game_s_data_folder_writes_nothing(string name)
    {
        WriteFile("nand/title/00010000/534d3250/data/kept.bin", [1]);
        var save = Save(Folder, "00010000/534d3250", wii: true);

        Assert.Throws<SaveFileException>(() => SaveFiles.Write(Folder, save, Zip(("534d3250/data/new.bin", [2]), (name, [3]))));

        Assert.Equal(["kept.bin"], Directory.GetFiles(Path.Combine(Folder, "nand/title/00010000/534d3250/data")).Select(Path.GetFileName));
    }

    [Fact]
    public void A_Wii_save_s_hash_is_RomM_s_own_for_the_probe_s_made_up_save()
    {
        // The probe's save on the owner's server (docs/romm-api.md, "GameCube and Wii"): RomM took this hash for it.
        WriteFile("nand/title/00010000/534d3250/data/banner.bin", [.. "WIBN"u8, .. new byte[0x60a0 - 4]]);
        WriteFile("nand/title/00010000/534d3250/data/odyssey.dat", [.. Enumerable.Repeat("odyssey r7 made-up wii save\n"u8.ToArray(), 8).SelectMany(b => b)]);
        WriteFile("nand/title/00010000/534d3250/data/sub/deep.bin", [.. Enumerable.Range(0, 256).Select(i => (byte)i)]);

        Assert.Equal("738e647723ed52aed62665f170b678cc", SaveFiles.Hash(Folder, Save(Folder, "SM2P", wii: true)));
    }

    [Fact]
    public void A_target_with_no_code_has_no_save()
    {
        Assert.Empty(SyncedSaves.Of(ProfileSaves.Dolphin, Folder, "game.rvz", [], dolphinGame: new DolphinGame("00010000/00000000", Wii: true, Core: false)));
        Assert.Empty(SyncedSaves.Of(ProfileSaves.Dolphin, Folder, "game.rvz", []));
    }
}
