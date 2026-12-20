using Launcher.Core.Launching;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A GameCube or Wii game's save target (R7; A5 RomM, "Save sync", dolphin): from its disc in each format Dolphin
/// reads, a Wii disc's from its game partition's ticket; and from RomM's own, never its CISO.
/// </summary>
public sealed class TitleIdDolphinTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Write(string name, byte[] bytes)
    {
        var path = _dir.Combine(name);
        File.WriteAllBytes(path, bytes);
        return path;
    }

    public static TheoryData<string> WiiFormats => ["iso", "ciso", "gcz", "wbfs"];

    [Theory]
    [MemberData(nameof(WiiFormats))]
    public void A_Wii_disc_s_title_is_read_from_its_game_partition_s_ticket(string format)
    {
        var disc = NintendoDiscs.Wii("SBLE5G", category: 0x00010004);
        var bytes = format switch
        {
            "ciso" => NintendoDiscs.Ciso(disc),
            "gcz" => NintendoDiscs.Gcz(disc),
            "wbfs" => NintendoDiscs.Wbfs(disc),
            _ => disc,
        };

        Assert.Equal("00010004/53424c45", TitleId.ReadDolphin(Write("game." + format, bytes)));
    }

    [Theory]
    [InlineData("iso")]
    [InlineData("gcm")]
    [InlineData("ciso")]
    [InlineData("gcz")]
    [InlineData("rvz")]
    [InlineData("wia")]
    public void A_GameCube_disc_s_code_is_read(string format)
    {
        var disc = NintendoDiscs.GameCube("GILE51");
        var bytes = format switch
        {
            "ciso" => NintendoDiscs.Ciso(disc),
            "gcz" => NintendoDiscs.Gcz(disc),
            "rvz" => NintendoDiscs.Rvz(disc),
            "wia" => NintendoDiscs.Rvz(disc, "WIA\x01"),
            _ => disc,
        };

        Assert.Equal("GILE", TitleId.ReadDolphin(Write("game." + format, bytes)));
    }

    [Fact]
    public void An_RVZ_Wii_disc_gives_its_code_alone_as_its_partitions_are_compressed()
    {
        Assert.Equal("SM2P", TitleId.ReadDolphin(Write("game.rvz", NintendoDiscs.Rvz(NintendoDiscs.Wii("SM2P01")))));
    }

    [Theory]
    [InlineData("cut-ciso")]
    [InlineData("cut-gcz")]
    [InlineData("bad-zlib")]
    [InlineData("cut-wbfs")]
    [InlineData("bad-wbfs")]
    [InlineData("no-magic")]
    [InlineData("lower-case-id")]
    [InlineData("empty")]
    public void A_damaged_or_foreign_image_gives_none_and_never_throws(string damage)
    {
        var disc = NintendoDiscs.GameCube("GILE51");
        var (name, bytes) = damage switch
        {
            "cut-ciso" => ("game.ciso", NintendoDiscs.Ciso(disc)[..0x8010]),
            "cut-gcz" => ("game.gcz", NintendoDiscs.Gcz(disc)[..40]),
            "bad-zlib" => ("game.gcz", Damage(NintendoDiscs.Gcz(disc), 32 + (6 * 12) + 2)),
            "cut-wbfs" => ("game.wbfs", NintendoDiscs.Wbfs(NintendoDiscs.Wii("SBLE5G"))[..0x8100]),
            "bad-wbfs" => ("game.wbfs", Patch(NintendoDiscs.Wbfs(NintendoDiscs.Wii("SBLE5G")), 9, 3)),
            "no-magic" => ("game.iso", Patch(disc, 0x1C, 0)),
            "lower-case-id" => ("game.iso", Patch(disc, 0, (byte)'g')),
            _ => ("game.iso", Array.Empty<byte>()),
        };

        Assert.Null(TitleId.ReadDolphin(Write(name, bytes)));
    }

    [Fact]
    public void A_Wii_disc_whose_partition_table_is_out_of_place_gives_its_code()
    {
        var disc = NintendoDiscs.Wii("SBLE5G");
        BinaryPrimitivesWrite(disc, 0x40004, 0x7FFFFFFF);

        Assert.Equal("SBLE", TitleId.ReadDolphin(Write("game.iso", disc)));
    }

    [Theory]
    [InlineData("47494C45", "GILE", "GILE")]
    [InlineData("534D3250", "00010000/534D3250", "00010000/534d3250")]
    [InlineData("0001000157454D45", "00010001/57454d45", "00010001/57454d45")]
    [InlineData("0001000157454D45", null, "00010001/57454d45")]
    [InlineData("534D3250", "", "SM2P")]
    [InlineData("4349534F", "", null)]
    [InlineData("4349534f", null, null)]
    [InlineData(null, null, null)]
    [InlineData("SLUS-20946", "BASLUS-20946", null)]
    [InlineData("00000000", null, null)]
    public void RomM_s_target_is_its_save_target_else_its_title_id_never_its_CISO(string? titleId, string? saveTarget, string? expected)
    {
        Assert.Equal(expected, TitleId.DolphinTarget(titleId, saveTarget));
    }

    [Fact]
    public void A_target_s_code_category_and_hex()
    {
        Assert.Equal(("SM2P", "00010000"), (TitleId.DolphinCode("00010000/534d3250"), TitleId.DolphinCategory("00010000/534d3250")));
        Assert.Equal(("GILE", null), (TitleId.DolphinCode("GILE"), TitleId.DolphinCategory("GILE")));
        Assert.Equal("534d3250", TitleId.DolphinCodeHex("SM2P"));
    }

    private static byte[] Patch(byte[] bytes, int at, byte value)
    {
        bytes[at] = value;
        return bytes;
    }

    private static byte[] Damage(byte[] bytes, int at)
    {
        bytes.AsSpan(at, 8).Fill(0xFF);
        return bytes;
    }

    private static void BinaryPrimitivesWrite(byte[] bytes, int at, uint value) =>
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32BigEndian(bytes.AsSpan(at), value);
}
