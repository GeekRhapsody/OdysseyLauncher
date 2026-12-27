using System.Buffers.Binary;
using System.IO.Compression;
using System.Text;
using Launcher.Core.Launching.Saves;

namespace Launcher.Core.Tests.Launching;

/// <summary>Which core wrote a RetroArch state, by its first bytes (docs/ARCHITECTURE.md A5 RomM, "A state's core"), as the owner's own states start.</summary>
public sealed class StateCoresTests
{
    private static byte[] State(string start) => [.. "RASTATE\u0001MEM \0\0\0\0"u8, .. Encoding.Latin1.GetBytes(start), .. new byte[80]];

    /// <summary>As RetroArch compresses a state: its mark, the chunks' size, the whole size, then each chunk's size and its zlib bytes.</summary>
    private static byte[] Compressed(byte[] state)
    {
        using var zlib = new MemoryStream();
        using (var deflate = new ZLibStream(zlib, CompressionLevel.Fastest, leaveOpen: true))
        {
            deflate.Write(state);
        }

        var header = new byte[24];
        "#RZIPv\u0001#"u8.CopyTo(header);
        BinaryPrimitives.WriteInt32LittleEndian(header.AsSpan(8), 128 * 1024);
        BinaryPrimitives.WriteInt64LittleEndian(header.AsSpan(12), state.Length);
        BinaryPrimitives.WriteInt32LittleEndian(header.AsSpan(20), (int)zlib.Length);
        return [.. header, .. zlib.ToArray()];
    }

    private static bool IsFromAnotherCore(byte[] state, string core)
    {
        using var stream = new MemoryStream(state);
        return SyncedStates.IsFromAnotherCore(stream, core);
    }

    [Theory]
    [InlineData("MST\t\t\0\0", "mesen", "fceumm")]
    [InlineData("FCS\u00ff", "fceumm", "mesen")]
    [InlineData("NST\u001a", "nestopia", "mesen")]
    [InlineData("#!s9xsnp:0011\n", "snes9x", "bsnes")]
    [InlineData("#!s9xsnp:0012\n", "snes9x2010", "mesen-s")]
    [InlineData("GENPLUS-GX 1.7.6", "genesis_plus_gx", "picodrive")]
    [InlineData("GENPLUS-GX 1.7.7", "genesis_plus_gx_wide", "blastem")]
    [InlineData("PicoSEXT", "picodrive", "genesis_plus_gx")]
    public void A_signed_state_is_its_own_core_s_compressed_or_not(string start, string core, string other)
    {
        var state = State(start);

        Assert.False(IsFromAnotherCore(state, core));
        Assert.False(IsFromAnotherCore(Compressed(state), core));
        Assert.True(IsFromAnotherCore(state, other));
        Assert.True(IsFromAnotherCore(Compressed(state), other));
    }

    [Fact]
    public void A_state_without_RetroArch_s_container_is_told_too()
    {
        Assert.True(IsFromAnotherCore([.. "#!s9xsnp:0011\nNAM:"u8], "bsnes"));
        Assert.False(IsFromAnotherCore([.. "#!s9xsnp:0011\nNAM:"u8], "snes9x"));
    }

    [Fact]
    public void A_state_that_doesn_t_say_its_core_is_never_another_s()
    {
        Assert.False(IsFromAnotherCore(State("\a\0\0\u0001"), "gpsp"));
        Assert.False(IsFromAnotherCore([.. "FC"u8], "mesen"));
        Assert.False(IsFromAnotherCore([], "mesen"));
    }

    [Fact]
    public void A_corrupt_compressed_state_is_said_so() =>
        Assert.Throws<InvalidDataException>(() => IsFromAnotherCore([.. "#RZIPv\u0001#"u8, .. Enumerable.Repeat((byte)0xEE, 60)], "mesen"));
}
