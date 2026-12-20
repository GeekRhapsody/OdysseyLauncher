using Launcher.Core.Launching;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// A 3DS game's title id (R8; A5 RomM, "Save sync", azahar): from its ROM's header in each format Azahar reads, and
/// from RomM's own; never a homebrew's or a cut file's.
/// </summary>
public sealed class TitleIdN3dsTests : IDisposable
{
    private const ulong MahJongg = 0x000400000008B600;

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Write(string name, byte[] bytes)
    {
        var path = _dir.Combine(name);
        File.WriteAllBytes(path, bytes);
        return path;
    }

    public static TheoryData<string> Formats => ["3ds", "cci", "cxi", "app", "zcci", "zcxi"];

    [Theory]
    [MemberData(nameof(Formats))]
    public void A_ROM_s_title_id_is_read_from_its_header(string format)
    {
        var bytes = format switch
        {
            "3ds" or "cci" => N3dsRoms.Ncsd(MahJongg),
            "zcci" => N3dsRoms.Z3ds(N3dsRoms.Ncsd(MahJongg), "NCSD"),
            "zcxi" => N3dsRoms.Z3ds(N3dsRoms.Ncch(MahJongg), "NCCH"),
            _ => N3dsRoms.Ncch(MahJongg),
        };

        Assert.Equal("000400000008B600", TitleId.ReadN3ds(Write("game." + format, bytes)));
    }

    [Fact]
    public void An_NCSD_s_title_is_its_partition_0_s_program_id_not_its_media_id()
    {
        var cci = N3dsRoms.Ncsd(MahJongg);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt64LittleEndian(cci.AsSpan(0x108), 0x0004000000ABCD00);

        Assert.Equal("000400000008B600", TitleId.ReadN3ds(Write("game.3ds", cci)));
    }

    [Fact]
    public void A_homebrew_s_id_isn_t_a_game_s()
    {
        Assert.Null(TitleId.ReadN3ds(Write("app.cxi", N3dsRoms.Ncch(0x000FF00012345600))));
        Assert.Null(TitleId.ReadN3ds(Write("app.3dsx", "3DSX"u8.ToArray().Concat(new byte[0x400]).ToArray())));
    }

    [Fact]
    public void Cut_and_corrupt_ROMs_give_none_never_an_exception()
    {
        var cci = N3dsRoms.Ncsd(MahJongg);
        var zcci = N3dsRoms.Z3ds(cci, "NCSD");
        var garbled = zcci.ToArray();
        garbled.AsSpan(0x50).Fill(0xFF);
        var badHeader = zcci.ToArray();
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(badHeader.AsSpan(0x0C), uint.MaxValue);

        Assert.Null(TitleId.ReadN3ds(Write("cut.3ds", cci[..0x4100])));
        Assert.Null(TitleId.ReadN3ds(Write("cut.zcci", zcci[..0x40])));
        Assert.Null(TitleId.ReadN3ds(Write("garbled.zcci", garbled)));
        Assert.Null(TitleId.ReadN3ds(Write("header.zcci", badHeader)));
        Assert.Null(TitleId.ReadN3ds(Write("tiny.3ds", [1, 2])));
        Assert.Null(TitleId.ReadN3ds(_dir.Combine("missing.3ds")));
    }

    [Theory]
    [InlineData("000400000008B600", null, "000400000008B600")]
    [InlineData("000400000008b600", "00040000/0008b600", "000400000008B600")]
    [InlineData(null, "00040000/0008b600", "000400000008B600")]
    [InlineData("", "00040000/0008b600", "000400000008B600")]
    [InlineData("4349534F", null, null)]
    [InlineData(null, "GTEE", null)]
    [InlineData(null, null, null)]
    public void RomM_s_title_id_else_its_save_target_is_the_game_s(string? titleId, string? saveTarget, string? expected) =>
        Assert.Equal(expected, TitleId.N3dsTitle(titleId, saveTarget));

    [Fact]
    public void A_title_s_save_target_is_its_halves_in_lower_case() =>
        Assert.Equal("00040000/0008b600", TitleId.N3dsSaveTarget("000400000008B600"));
}
