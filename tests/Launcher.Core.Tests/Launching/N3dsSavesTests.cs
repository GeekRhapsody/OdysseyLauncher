using System.IO.Compression;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A 3DS game's save on Azahar (R8; A5 RomM, "Save sync", azahar): its title's <c>data/</c> folder and its own extdata
/// on the emulated SD card, standalone's or the core's, zipped in the shape RomM converts (docs/romm-api.md, "3DS"); a
/// zip from the server replaces each part it has whole, and never touches another title's folders.
/// </summary>
public sealed class N3dsSavesTests : IDisposable
{
    private const string MahJongg = "000400000008B600";
    private static readonly string Ids = new string('0', 32) + "/" + new string('0', 32);
    private static readonly string Card = $"sdmc/Nintendo 3DS/{Ids}";

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Folder => _dir.Combine("n3ds");

    private void WriteFile(string relative, byte[] bytes)
    {
        var path = Path.Combine(Folder, relative);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
    }

    private byte[] ReadFile(string relative) => File.ReadAllBytes(Path.Combine(Folder, relative));

    private SyncedSave Save(bool core = false, string title = MahJongg) =>
        Assert.Single(SyncedSaves.Of(ProfileSaves.Azahar, Folder, "game.zcci", [], n3dsGame: new N3dsGame(title, core)));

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

    /// <summary>The probe's made-up save (artifacts/romm/r8/make_up.py), in Azahar's tree under <paramref name="card"/>.</summary>
    private void WriteProbeSave(string card, bool extdata)
    {
        WriteFile($"{card}/title/00040000/0008b600/data/00000001/odyssey.dat", Repeat("odyssey r8 made-up 3ds save\n", 8));
        WriteFile($"{card}/title/00040000/0008b600/data/00000001/sub/deep.bin", [.. Enumerable.Range(0, 256).Select(b => (byte)b)]);
        WriteFile($"{card}/title/00040000/0008b600/data/00000001.metadata", [.. "ODYM"u8, .. new byte[60]]);
        if (extdata)
        {
            WriteFile($"{card}/extdata/00000000/000008B6/user/odyssey-ext.dat", Repeat("odyssey r8 made-up extdata\n", 4));
            WriteFile($"{card}/extdata/00000000/000008B6/metadata", [.. "ODYE"u8, .. new byte[28]]);
            WriteFile($"{card}/extdata/00000000/000008B6/icon", new byte[64]);
        }
    }

    private static byte[] Repeat(string text, int times) => System.Text.Encoding.ASCII.GetBytes(string.Concat(Enumerable.Repeat(text, times)));

    [Theory]
    [InlineData(false, false, "5a4cd01f02d74f1cc1519889b3525e1c")]
    [InlineData(true, false, "5a300341bdcfd844bbcb9326c97bf598")]
    [InlineData(true, true, "5a300341bdcfd844bbcb9326c97bf598")]
    public void A_save_is_hashed_as_RomM_hashed_the_probe_s_on_either_Azahar(bool extdata, bool core, string romm)
    {
        WriteProbeSave((core ? "Azahar/" : string.Empty) + Card, extdata);

        var save = Save(core);

        Assert.Equal(romm, SaveFiles.Hash(Folder, save));
        Assert.Equal(romm, SaveFiles.HashOf(SaveFiles.Read(Folder, save)!, zipped: true));
        Assert.Equal(MahJongg + ".zip", save.Name);
    }

    [Fact]
    public void Its_zip_is_sigil_s_unit_in_lower_case_hex()
    {
        WriteProbeSave(Card, extdata: true);
        WriteFile($"{Card}/title/00040000/0008b600/content/00000000.app", [9]);

        Assert.Equal(
        [
            "00040000/0008b600/data/00000001.metadata",
            "00040000/0008b600/data/00000001/odyssey.dat",
            "00040000/0008b600/data/00000001/sub/deep.bin",
            "00040000/0008b600/extdata/icon",
            "00040000/0008b600/extdata/metadata",
            "00040000/0008b600/extdata/user/odyssey-ext.dat",
        ], Names(SaveFiles.Read(Folder, Save())!));
    }

    [Fact]
    public void The_SD_card_s_IDs_are_those_with_the_title_else_the_only_ones_else_zeros()
    {
        Assert.Equal($"{Card}/title/00040000/0008b600/data", Save().Parts![0].Folder);

        const string Console = "sdmc/Nintendo 3DS/0123456789abcdef0123456789abcdef/fedcba9876543210fedcba9876543210";
        WriteFile($"{Console}/title/00040000/00099900/data/00000001/x.bin", [1]);
        Assert.Equal($"{Console}/title/00040000/0008b600/data", Save().Parts![0].Folder);

        WriteFile($"{Card}/title/00040000/0008b600/data/00000001/y.bin", [2]);
        Assert.Equal($"{Card}/title/00040000/0008b600/data", Save().Parts![0].Folder);
        Assert.Equal($"Azahar/{Card}/title/00040000/0008b600/data", Save(core: true).Parts![0].Folder);
    }

    [Fact]
    public void The_extdata_folder_is_the_one_there_whatever_its_case_else_upper_case()
    {
        Assert.Equal($"{Card}/extdata/00000000/000008B6", Save().Parts![1].Folder);

        WriteFile($"{Card}/extdata/00000000/000008b6/metadata", [1]);
        Assert.Equal($"{Card}/extdata/00000000/000008b6", Save().Parts![1].Folder);
    }

    [Fact]
    public void A_zip_from_the_server_replaces_each_part_whole_and_leaves_other_titles_alone()
    {
        WriteProbeSave(Card, extdata: true);
        WriteFile($"{Card}/title/00040000/0008b600/data/00000001/stale.bin", [7]);
        WriteFile($"{Card}/extdata/00000000/000008B6/user/stale-ext.bin", [7]);
        WriteFile($"{Card}/title/00040000/00099900/data/00000001/other.bin", [8]);
        WriteFile($"{Card}/extdata/00000000/00000999/user/other-ext.bin", [8]);

        SaveFiles.Write(Folder, Save(), Zip(
            ("00040000/0008b600/data/00000001/odyssey.dat", [1, 2, 3]),
            ("00040000/0008b600/data/00000001.metadata", [4]),
            ("00040000/0008b600/extdata/user/odyssey-ext.dat", [5])));

        Assert.Equal([1, 2, 3], ReadFile($"{Card}/title/00040000/0008b600/data/00000001/odyssey.dat"));
        Assert.False(File.Exists(Path.Combine(Folder, $"{Card}/title/00040000/0008b600/data/00000001/stale.bin")));
        Assert.Equal([5], ReadFile($"{Card}/extdata/00000000/000008B6/user/odyssey-ext.dat"));
        Assert.False(File.Exists(Path.Combine(Folder, $"{Card}/extdata/00000000/000008B6/user/stale-ext.bin")));
        Assert.Equal([8], ReadFile($"{Card}/title/00040000/00099900/data/00000001/other.bin"));
        Assert.Equal([8], ReadFile($"{Card}/extdata/00000000/00000999/user/other-ext.bin"));
        Assert.Equal(["000008B6", "00000999"], Directory.EnumerateDirectories(Path.Combine(Folder, $"{Card}/extdata/00000000")).Select(Path.GetFileName).Order(StringComparer.Ordinal));
    }

    [Fact]
    public void A_zip_without_extdata_leaves_the_extdata_here()
    {
        WriteProbeSave(Card, extdata: true);

        SaveFiles.Write(Folder, Save(), Zip(("00040000/0008b600/data/00000001/odyssey.dat", [1])));

        Assert.Equal([1], ReadFile($"{Card}/title/00040000/0008b600/data/00000001/odyssey.dat"));
        Assert.Equal(64, ReadFile($"{Card}/extdata/00000000/000008B6/icon").Length);
    }

    [Theory]
    [InlineData("00040000/0008B600/data/00000001/odyssey.dat")]
    [InlineData("00040000/00099900/data/00000001/odyssey.dat")]
    [InlineData("00040000/0008b600/content/00000000.app")]
    [InlineData("00040000/0008b600/data/../../00099900/data/x.bin")]
    [InlineData("odyssey.dat")]
    public void A_zip_with_a_file_outside_its_parts_is_refused_and_nothing_written(string stray)
    {
        WriteProbeSave(Card, extdata: false);

        Assert.Throws<SaveFileException>(() => SaveFiles.Write(Folder, Save(), Zip(("00040000/0008b600/data/00000001/odyssey.dat", [1]), (stray, [2]))));

        Assert.Equal(224, ReadFile($"{Card}/title/00040000/0008b600/data/00000001/odyssey.dat").Length);
    }

    [Fact]
    public void A_save_not_here_yet_comes_from_the_server_into_the_core_s_card()
    {
        SaveFiles.Write(Folder, Save(core: true), Zip(
            ("00040000/0008b600/data/00000001/odyssey.dat", [1]),
            ("00040000/0008b600/extdata/metadata", [2])));

        Assert.Equal([1], ReadFile($"Azahar/{Card}/title/00040000/0008b600/data/00000001/odyssey.dat"));
        Assert.Equal([2], ReadFile($"Azahar/{Card}/extdata/00000000/000008B6/metadata"));
    }

    [Fact]
    public void A_session_s_title_folders_are_learned_on_either_card()
    {
        var since = DateTimeOffset.UtcNow.AddMinutes(-1);
        WriteFile($"{Card}/title/00040000/0008b600/data/00000001/odyssey.dat", [1]);
        WriteFile($"Azahar/{Card}/title/00040000/00099900/data/00000001/odyssey.dat", [1]);
        WriteFile($"{Card}/title/00040000/00055500/data/00000001/old.dat", [1]);
        File.SetLastWriteTimeUtc(Path.Combine(Folder, $"{Card}/title/00040000/00055500/data/00000001/old.dat"), DateTime.UtcNow.AddDays(-1));

        var learned = SyncedSaves.Learn(ProfileSaves.Azahar, Folder, since);

        Assert.Equal([$"Azahar/{Card}/title/00040000/00099900", $"{Card}/title/00040000/0008b600"], learned.Order(StringComparer.Ordinal));
        Assert.Equal([MahJongg, "0004000000099900"], learned.Select(SyncedSaves.AzaharTitle).Order(StringComparer.Ordinal));
    }

    [Fact]
    public void A_game_whose_title_isn_t_known_has_no_save_yet() =>
        Assert.Empty(SyncedSaves.Of(ProfileSaves.Azahar, Folder, "game.zcci", [], n3dsGame: new N3dsGame(null, Core: true)));
}
