using System.IO.Compression;
using Launcher.Core.Launching;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A Wii U game's save target and a Vita game's save folder's name (R11; A5 RomM, "A Wii U or Vita game's id"): from the
/// game itself and from RomM's own; never an update's, nor anything of a cut or corrupt file.
/// </summary>
public sealed class TitleIdWiiUVitaTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Write(string name, byte[] bytes)
    {
        var path = _dir.Combine(name);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
        return path;
    }

    [Fact]
    public void A_WUA_s_target_is_its_game_s_not_its_update_s_or_add_ons()
    {
        var path = Write("game.wua", WiiUArchives.Wua("0005000c101f2800_v16", "0005000e101f2800_v32", "00050000101f2800_v0"));

        Assert.Equal("00050000/101f2800", TitleId.ReadWiiU(path));
    }

    [Fact]
    public void A_demo_s_target_keeps_its_own_category()
    {
        Assert.Equal("00050002/1010ec00", TitleId.ReadWiiU(Write("demo.wua", WiiUArchives.Wua("000500021010EC00_v0"))));
    }

    [Theory]
    [InlineData("Mario [0005000010143500].wux", "00050000/10143500")]
    [InlineData("Mario update [0005000E1010EC00].wux", "00050000/1010ec00")]
    [InlineData("Xenoblade Chronicles X (Europe).wux", null)]
    public void A_disc_s_target_is_only_in_its_name(string name, string? expected) =>
        Assert.Equal(expected, TitleId.ReadWiiU(Write(name, "WUP-P-"u8.ToArray())));

    [Fact]
    public void Cut_and_corrupt_archives_give_none_never_an_exception()
    {
        var wua = WiiUArchives.Wua("00050000101f2800_v0");
        var farNames = wua.ToArray();
        farNames.AsSpan(farNames.Length - 0x90 + 0x20, 8).Fill(0x7F);
        var farTree = wua.ToArray();
        farTree.AsSpan(farTree.Length - 0x90 + 0x30, 8).Fill(0xFF);
        var manyFolders = wua.ToArray();
        manyFolders.AsSpan(manyFolders.Length - 0x90 - (3 * 16) + 8, 4).Fill(0xFF);

        Assert.Null(TitleId.ReadWiiU(Write("empty.wua", [])));
        Assert.Null(TitleId.ReadWiiU(Write("cut.wua", wua[..^8])));
        Assert.Null(TitleId.ReadWiiU(Write("names.wua", farNames)));
        Assert.Null(TitleId.ReadWiiU(Write("tree.wua", farTree)));
        Assert.Equal("00050000/101f2800", TitleId.ReadWiiU(Write("many.wua", manyFolders)));
        Assert.Null(TitleId.ReadWiiU(_dir.Combine("missing.wua")));
    }

    [Theory]
    [InlineData("101F2800", "00050000/101f2800", "00050000/101f2800")]
    [InlineData("101F2800", "00050002/101F2800", "00050002/101f2800")]
    [InlineData("101F2800", null, "00050000/101f2800")]
    [InlineData("0005000E101F2800", null, "00050000/101f2800")]
    [InlineData("nonsense", "nonsense", null)]
    [InlineData(null, null, null)]
    public void RomM_s_ids_make_a_target(string? titleId, string? saveTarget, string? expected) => Assert.Equal(expected, TitleId.WiiUTarget(titleId, saveTarget));

    [Fact]
    public void A_Vita_game_saves_under_its_title_id_or_the_title_its_details_name()
    {
        // Tearaway's European edition saves in another's folder, as do 7 of the owner's 77 (2026-12-21).
        var plain = Vpk("Gravity Rush [PCSF00024].vpk", ("TITLE_ID", "PCSF00024"));
        var shared = Vpk("Tearaway (Europe) [PCSF00476].vpk", ("INSTALL_DIR_SAVEDATA", "PCSF00214"), ("TITLE_ID", "PCSF00476"));

        Assert.Equal("PCSF00024", TitleId.ReadVitaSave(plain, _dir.Combine("storage")));
        Assert.Equal("PCSF00214", TitleId.ReadVitaSave(shared, _dir.Combine("storage")));
    }

    [Fact]
    public void A_Vita_game_installed_already_is_read_where_it_s_installed()
    {
        Write("storage/ux0/app/PCSF00476/sce_sys/param.sfo", TitleIdTests.Sfo(("INSTALL_DIR_SAVEDATA", "PCSF00214"), ("TITLE_ID", "PCSF00476")));

        Assert.Equal("PCSF00214", TitleId.ReadVitaSave(Write("Tearaway.psvita", "PCSF00476"u8.ToArray()), _dir.Combine("storage")));
    }

    [Fact]
    public void A_Vita_game_whose_details_can_t_be_read_gives_none_not_a_guess()
    {
        Assert.Null(TitleId.ReadVitaSave(Write("Tearaway [PCSF00476].psvita", "PCSF00476"u8.ToArray()), _dir.Combine("storage")));
        Assert.Null(TitleId.ReadVitaSave(Write("Cut [PCSF00476].vpk", new byte[8192]), _dir.Combine("storage")));
        Assert.Null(TitleId.ReadVitaSave(_dir.Combine("Missing [PCSF00476].vpk"), _dir.Combine("storage")));
    }

    private string Vpk(string name, params (string Key, string Value)[] sfo) => Write(name, VitaPackage(sfo));

    /// <summary>A made-up package over the size read as text, as every real one is.</summary>
    internal static byte[] VitaPackage(params (string Key, string Value)[] sfo)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            using (var entry = zip.CreateEntry("sce_sys/param.sfo").Open())
            {
                entry.Write(TitleIdTests.Sfo(sfo));
            }

            using var filler = zip.CreateEntry("eboot.bin", CompressionLevel.NoCompression).Open();
            filler.Write(new byte[8192]);
        }

        return bytes.ToArray();
    }
}
