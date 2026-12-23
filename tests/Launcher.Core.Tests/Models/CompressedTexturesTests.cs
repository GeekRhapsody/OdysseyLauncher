using System.IO.Compression;
using System.Text.Json.Nodes;
using BCnEncoder.Decoder;
using BCnEncoder.Shared;
using Launcher.Core.Models;

namespace Launcher.Core.Tests.Models;

/// <summary>BC7 copies of a model's images inside its <c>.glb</c>, as an export makes them (A7, "Compressed textures").</summary>
public sealed class CompressedTexturesTests
{
    private const int HeaderLength = 148;

    /// <summary>A mipmap chain in Godot's layout: every level one colour.</summary>
    private static byte[] Chain(int width, int height, byte r, byte g, byte b, byte a = 255)
    {
        var bytes = new List<byte>();
        for (var level = 0; level <= int.Log2(Math.Max(width, height)); level++)
        {
            for (var i = 0; i < Math.Max(1, width >> level) * Math.Max(1, height >> level); i++)
            {
                bytes.AddRange([r, g, b, a]);
            }
        }

        return [.. bytes];
    }

    private static GlbFile Read(byte[] glb)
    {
        Assert.True(GlbFile.TryRead(glb, out var file, out var error), error);
        return file!;
    }

    /// <summary>A model with two images, the second one (64×32) compressed, written and read again.</summary>
    private static GlbFile Embedded(Action<JsonObject>? edit = null, byte[]? compressed = null)
    {
        var file = Read(ModelFixtures.Model(200, ["cover", "case"], [(64, 64), (64, 32)]));
        CompressedTextures.Embed(file, new Dictionary<int, byte[]> { [1] = compressed ?? CompressedTextures.Compress(Chain(64, 32, 200, 40, 90), 64, 32) });
        if (edit is not null)
        {
            edit(file.Json["images"]![1]!["extras"]!["odyssey_bc7"]!.AsObject());
        }

        return Read(file.Write());
    }

    [Fact]
    public void A_compressed_copy_reads_back_as_a_dds_with_every_mipmap()
    {
        var file = Embedded();

        // 64×32: 2,048 bytes, then 512, 128, 32 (8×4), and a block for each of 4×2, 2×1 and 1×1.
        var length = CompressedTextures.DdsLength(file, 1);
        Assert.Equal(HeaderLength + 2048 + 512 + 128 + 32 + 16 + 16 + 16, length);
        var dds = new byte[length];
        Assert.True(CompressedTextures.TryRead(file, 1, dds));
        Assert.Equal("DDS "u8.ToArray(), dds[..4]);
        Assert.Equal((32, 64, 7), (BitConverter.ToInt32(dds, 12), BitConverter.ToInt32(dds, 16), BitConverter.ToInt32(dds, 28)));
        foreach (var block in new[] { dds.AsSpan(HeaderLength, 16).ToArray(), dds[^16..] })
        {
            var pixel = new BcDecoder().DecodeRaw(block, 4, 4, CompressionFormat.Bc7)[0];
            Assert.InRange(pixel.r, 198, 202);
            Assert.InRange(pixel.g, 38, 42);
            Assert.InRange(pixel.b, 88, 92);
        }
    }

    [Fact]
    public void The_model_is_otherwise_the_same_and_still_valid()
    {
        var before = ModelInspector.Inspect(ModelFixtures.Model(200, ["cover", "case"], [(64, 64), (64, 32)]), ModelKind.SystemModel);

        var after = ModelInspector.Inspect(Embedded().Write(), ModelKind.SystemModel);

        Assert.True(after.Report.Accepted, string.Join("; ", after.Report.Errors));
        Assert.Equal(before.Report.Triangles, after.Report.Triangles);
        Assert.Equal([(64, 64), (1, 1)], after.Images.Select(i => (i.Width, i.Height)));
        Assert.Equal(0, CompressedTextures.DdsLength(Embedded(), 0));
    }

    [Theory]
    [InlineData("width", 2048)]
    [InlineData("width", 62)]
    [InlineData("width", 0)]
    [InlineData("height", -4)]
    [InlineData("bufferView", 9999)]
    [InlineData("width", 128)]
    [InlineData("width", 32)]
    public void A_copy_that_says_something_else_than_it_is_isnt_read(string key, int value)
    {
        var file = Embedded(copy => copy[key] = value);

        Assert.False(CompressedTextures.TryRead(file, 1, new byte[4 * 1024 * 1024]));
    }

    [Fact]
    public void A_damaged_or_foreign_copy_isnt_read()
    {
        var good = CompressedTextures.Compress(Chain(64, 32, 1, 2, 3), 64, 32);
        var cut = Embedded();
        cut.Json["bufferViews"]![cut.Json["images"]![1]!["extras"]!["odyssey_bc7"]!["bufferView"]!.GetValue<int>()]!["byteLength"] = good.Length / 2;
        using var other = new MemoryStream();
        using (var zlib = new ZLibStream(other, CompressionLevel.Fastest, leaveOpen: true))
        {
            // Long enough, but not a DDS file.
            zlib.Write(new byte[8192]);
        }

        var foreign = Embedded();
        var view = foreign.Json["images"]![1]!["extras"]!["odyssey_bc7"]!["bufferView"]!.GetValue<int>();
        ModelProcessor.Repack(foreign, new Dictionary<int, byte[]> { [view] = other.ToArray() });

        Assert.False(CompressedTextures.TryRead(cut, 1, new byte[8192]));
        Assert.False(CompressedTextures.TryRead(foreign, 1, new byte[8192]));
        Assert.False(CompressedTextures.TryRead(Embedded(), 1, new byte[100]));
    }

    [Theory]
    [InlineData(1024, 1024, true)]
    [InlineData(720, 540, true)]
    [InlineData(1024, 2048, false)]
    [InlineData(30, 64, false)]
    [InlineData(2, 2, false)]
    public void Only_whole_blocks_up_to_the_side_drawn_fit(int width, int height, bool fits) =>
        Assert.Equal(fits, CompressedTextures.Fits(width, height));
}
