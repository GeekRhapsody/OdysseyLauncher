using Launcher.Core.Launching;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>A Switch game's title id (A5 RomM, "Title ids"): from its file's name, or from its NCAs' headers with the user's own key.</summary>
public sealed class SwitchTitleIdTests : IDisposable
{
    private const ulong MoonGarden = 0x0100ABCD12340000UL;

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Write(string name, byte[] bytes)
    {
        var path = _dir.Combine(name);
        File.WriteAllBytes(path, bytes);
        return path;
    }

    [Theory]
    [InlineData("Moon Garden [0100ABCD12340000][v0].nsp", "0100ABCD12340000")]
    [InlineData("Moon Garden [0100abcd12340000].xci", "0100ABCD12340000")]
    [InlineData("Moon Garden Update [0100ABCD12340800][v65536].nsp", "0100ABCD12340000")]
    [InlineData("Moon Garden DLC [0100ABCD12341003].nsp", "0100ABCD12340000")]
    [InlineData("Star Field [04001234ABCD0000].xci", "04001234ABCD0000")]
    [InlineData("Moon Garden [0100ABCD12340000] [0100ABCD12342000].nsp", "0100ABCD12342000")]
    [InlineData("Moon Garden (Europe).nsp", null)]
    [InlineData("Moon Garden [ULUS10041].nsp", null)]
    [InlineData("Moon Garden [0500ABCD12340000].nsp", null)]
    public void A_tag_in_the_name_is_folded_to_the_base_game_s_id(string name, string? expected) =>
        Assert.Equal(expected, TitleId.SwitchFromName(_dir.Combine(name)));

    [Fact]
    public void The_cipher_decrypts_IEEE_1619_s_first_vector()
    {
        // XTS-AES-128 vector 1: both keys zero, data unit 0 (the same tweak big- or little-endian), 32 zero bytes.
        var sector = new byte[0x200];
        Convert.FromHexString("917CF69EBD68B2EC9B9FE9A3EADDA692CD43D2F59598ED858C02C2652FBF922E").CopyTo(sector, 0);
        using var cipher = new TitleId.NcaHeaderCipher(new byte[32]);

        cipher.Decrypt(sector);

        Assert.Equal(new byte[32], sector[..32]);
    }

    [Fact]
    public void The_test_packages_are_encrypted_as_the_cipher_decrypts()
    {
        var header = SwitchPackages.NcaHeader(MoonGarden);
        using var cipher = new TitleId.NcaHeaderCipher(SwitchPackages.Key);

        cipher.Decrypt(header);

        Assert.Equal("NCA3"u8.ToArray(), header[0x200..0x204]);
    }

    [Fact]
    public void An_NSP_s_program_gives_the_id_and_its_update_and_control_don_t_win()
    {
        var nsp = Write("Moon Garden.nsp", SwitchPackages.Nsp(
            ("1111.cnmt.nca", SwitchPackages.NcaHeader(MoonGarden + 0x800, contentType: 1)),
            ("2222.nca", SwitchPackages.NcaHeader(0x0100000000AAA000, contentType: 2)),
            ("3333.nca", SwitchPackages.NcaHeader(MoonGarden)),
            ("Moon Garden.tik", new byte[0x2C0])));

        Assert.Equal("0100ABCD12340000", TitleId.SwitchFromFile(nsp, SwitchPackages.Key));
    }

    [Fact]
    public void An_NSZ_s_compressed_NCAs_keep_their_headers()
    {
        var nsz = Write("Moon Garden.nsz", SwitchPackages.Nsp(("3333.ncz", [.. SwitchPackages.NcaHeader(MoonGarden), .. "NCZSECTN"u8])));

        Assert.Equal("0100ABCD12340000", TitleId.SwitchFromFile(nsz, SwitchPackages.Key));
    }

    [Fact]
    public void With_only_a_meta_NCA_its_id_is_used_folded_to_the_base()
    {
        var nsp = Write("Update.nsp", SwitchPackages.Nsp(("1111.cnmt.nca", SwitchPackages.NcaHeader(MoonGarden + 0x800, contentType: 1))));

        Assert.Equal("0100ABCD12340000", TitleId.SwitchFromFile(nsp, SwitchPackages.Key));
    }

    [Fact]
    public void An_XCI_s_secure_partition_gives_the_id_not_its_update_partition()
    {
        var xci = Write("Moon Garden.xci", SwitchPackages.Xci(("3333.nca", SwitchPackages.NcaHeader(MoonGarden)), ("4444.cnmt.nca", SwitchPackages.NcaHeader(MoonGarden, 1))));

        Assert.Equal("0100ABCD12340000", TitleId.SwitchFromFile(xci, SwitchPackages.Key));
    }

    [Fact]
    public void A_game_s_own_meta_wins_over_another_release_s_update_bundled_with_it()
    {
        // As a real dump has it: the game, then another region's release's update and DLC, whose id is lower.
        const ulong OtherRelease = 0x01000000BEEF0000UL;
        var xci = Write("Moon Garden (1G+1U+1D).xci", SwitchPackages.Xci(
            ("1111.nca", SwitchPackages.NcaHeader(MoonGarden)),
            ("1112.cnmt.nca", SwitchPackages.NcaHeader(MoonGarden, 1)),
            ("2221.nca", SwitchPackages.NcaHeader(OtherRelease)),
            ("2222.cnmt.nca", SwitchPackages.NcaHeader(OtherRelease + 0x800, 1)),
            ("3332.cnmt.nca", SwitchPackages.NcaHeader(OtherRelease + 0x1001, 1))));

        Assert.Equal("0100ABCD12340000", TitleId.SwitchFromFile(xci, SwitchPackages.Key));
    }

    [Fact]
    public void An_XCI_with_its_key_area_in_front_is_read_too()
    {
        var card = SwitchPackages.Xci(("3333.nca", SwitchPackages.NcaHeader(MoonGarden)));
        var withKeyArea = Write("Moon Garden (key area).xci", [.. new byte[0x1000], .. card]);

        // Its offsets count from the card's own start, 0x1000 bytes in.
        Assert.Equal("0100ABCD12340000", TitleId.SwitchFromFile(withKeyArea, SwitchPackages.Key));
    }

    [Fact]
    public void A_wrong_key_another_file_or_a_cut_file_gives_no_id()
    {
        var nsp = SwitchPackages.Nsp(("3333.nca", SwitchPackages.NcaHeader(MoonGarden)));
        var wrong = SwitchPackages.Key.Select(b => (byte)(b ^ 0xFF)).ToArray();

        Assert.Null(TitleId.SwitchFromFile(Write("a.nsp", nsp), wrong));
        Assert.Null(TitleId.SwitchFromFile(Write("b.nsp", nsp[..0x100]), SwitchPackages.Key));
        Assert.Null(TitleId.SwitchFromFile(Write("c.nsp", "not a package"u8.ToArray()), SwitchPackages.Key));
        Assert.Null(TitleId.SwitchFromFile(Write("d.nsp", SwitchPackages.Nsp(("3333.nca", SwitchPackages.NcaHeader(MoonGarden, magic: "NCA9")))), SwitchPackages.Key));
        Assert.Null(TitleId.SwitchFromFile(_dir.Combine("missing.nsp"), SwitchPackages.Key));
        Assert.Null(TitleId.SwitchFromFile(Write("e.nsp", nsp), new byte[16]));
    }

    [Fact]
    public void A_PFS0_claiming_too_many_files_is_refused()
    {
        var nsp = SwitchPackages.Nsp(("3333.nca", SwitchPackages.NcaHeader(MoonGarden)));
        BitConverter.GetBytes(100_000u).CopyTo(nsp, 4);

        Assert.Null(TitleId.SwitchFromFile(Write("many.nsp", nsp), SwitchPackages.Key));
    }

    [Fact]
    public void The_header_key_is_read_from_prod_keys_and_nothing_else_is()
    {
        var keys = _dir.File("keys/prod.keys", SwitchPackages.KeysFile());

        Assert.Equal(SwitchPackages.Key, TitleId.SwitchHeaderKey(keys));
        Assert.Null(TitleId.SwitchHeaderKey(_dir.File("keys/short.keys", "header_key = 00112233")));
        Assert.Null(TitleId.SwitchHeaderKey(_dir.File("keys/none.keys", "header_kek_source = 1F12913A4ACBF00D4CDE3AF6D523882A")));
        Assert.Null(TitleId.SwitchHeaderKey(_dir.Combine("keys", "missing.keys")));
    }
}
