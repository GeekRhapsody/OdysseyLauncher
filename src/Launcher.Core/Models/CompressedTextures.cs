using System.Buffers.Binary;
using System.IO.Compression;
using System.Text.Json.Nodes;
using Launcher.Core.Media;

namespace Launcher.Core.Models;

/// <summary>
/// BC7 copies of a <c>.glb</c>'s images, inside it (docs/ARCHITECTURE.md A7, "Compressed textures"). An export makes them
/// for the console theme, so its textures take a quarter of the video memory and nothing is compressed on the player's
/// device. The image itself becomes one white pixel, a valid PNG for Godot's parser and other tools; its
/// <c>extras.odyssey_bc7</c> gives the size and the buffer view of the copy: a DDS file with every mipmap, in zlib.
/// </summary>
public static class CompressedTextures
{
    /// <summary>The longest side: the app draws no model's texture larger.</summary>
    public const int MaxSide = 1024;

    private const string Extra = "odyssey_bc7";
    private const int BlockSide = 4;

    /// <summary>Whether BC7 can hold a texture of this size (whole 4×4 blocks).</summary>
    public static bool Fits(int width, int height) => FitsSide(width) && FitsSide(height);

    /// <summary>Compresses a picture, for <see cref="Embed"/>. CPU-heavy: about 0.4 s for 1024×1024.</summary>
    /// <param name="mipChain">RGBA, each mipmap after the one twice its size, down to one pixel (Godot's layout).</param>
    public static byte[] Compress(ReadOnlySpan<byte> mipChain, int width, int height)
    {
        if (!Fits(width, height))
        {
            throw new ArgumentException($"{width}×{height} isn't whole 4×4 blocks up to {MaxSide}", nameof(width));
        }

        using var output = new MemoryStream();
        using (var zlib = new ZLibStream(output, CompressionLevel.SmallestSize, leaveOpen: true))
        {
            var mips = MipLevels(width, height);
            zlib.Write(Bc7DdsWriter.Header(width, height, mips));
            for (var level = 0; level < mips; level++)
            {
                var (w, h) = (Math.Max(1, width >> level), Math.Max(1, height >> level));
                var blocks = new byte[BlockBytes(w, h)];
                Bc7Encoder.EncodeImage(mipChain, w, h, blocks);
                zlib.Write(blocks);
                mipChain = mipChain[(w * h * 4)..];
            }
        }

        return output.ToArray();
    }

    /// <summary>Puts compressed copies in the file, by image index, in place of the images themselves.</summary>
    public static void Embed(GlbFile file, IReadOnlyDictionary<int, byte[]> compressed)
    {
        ArgumentNullException.ThrowIfNull(file);
        ArgumentNullException.ThrowIfNull(compressed);
        if (file.Json["images"] is not JsonArray images || file.Json["bufferViews"] is not JsonArray views)
        {
            return;
        }

        var pixel = PngEncoder.Encode([255, 255, 255, 255], 1, 1);
        var replaced = new Dictionary<int, byte[]>();
        foreach (var (index, bytes) in compressed)
        {
            if (images[index] is not JsonObject image || ModelInspector.Int(image, "bufferView") is not { } view)
            {
                continue;
            }

            var (width, height) = SizeOf(bytes);
            replaced[view] = pixel;
            replaced[views.Count] = bytes;
            image["mimeType"] = "image/png";
            image["extras"] = new JsonObject
            {
                [Extra] = new JsonObject { ["bufferView"] = views.Count, ["width"] = width, ["height"] = height },
            };
            views.Add(new JsonObject { ["buffer"] = 0 });
        }

        ModelProcessor.Repack(file, replaced);
    }

    /// <summary>The bytes <see cref="TryRead"/> needs for an image's compressed copy; 0 if it has none (or not a usable one).</summary>
    public static int DdsLength(GlbFile file, int image) =>
        Find(file, image) is var (_, width, height) ? Length(width, height) : 0;

    /// <summary>
    /// Unpacks an image's compressed copy into <paramref name="dds"/>, a DDS file Godot reads. False if it has none, or
    /// it isn't exactly what <see cref="Compress"/> writes: a model can be anyone's.
    /// </summary>
    public static bool TryRead(GlbFile file, int image, Span<byte> dds)
    {
        if (Find(file, image) is not var (view, width, height) || dds.Length < Length(width, height))
        {
            return false;
        }

        dds = dds[..Length(width, height)];
        try
        {
            using var packed = new MemoryStream(ModelInspector.ViewBytes(file, view).ToArray(), writable: false);
            using var zlib = new ZLibStream(packed, CompressionMode.Decompress);
            zlib.ReadExactly(dds);
        }
        catch (Exception e) when (e is InvalidDataException or EndOfStreamException)
        {
            return false;
        }

        return dds.StartsWith(Bc7DdsWriter.Header(width, height, MipLevels(width, height)));
    }

    private static (int View, int Width, int Height)? Find(GlbFile file, int image)
    {
        ArgumentNullException.ThrowIfNull(file);
        return ModelInspector.Get(file.Json, "images", image) is JsonObject entry
            && entry["extras"] is JsonObject extras && extras[Extra] is JsonObject copy
            && ModelInspector.Int(copy, "bufferView") is { } view
            && ModelInspector.Int(copy, "width") is { } width && ModelInspector.Int(copy, "height") is { } height
            && Fits(width, height)
                ? (view, width, height)
                : null;
    }

    private static bool FitsSide(int side) => side is >= BlockSide and <= MaxSide && side % BlockSide == 0;

    private static int MipLevels(int width, int height) => int.Log2(Math.Max(width, height)) + 1;

    private static int BlockBytes(int width, int height) => (width + 3) / BlockSide * ((height + 3) / BlockSide) * 16;

    private static int Length(int width, int height)
    {
        var length = Bc7DdsWriter.HeaderLength;
        for (var level = 0; level < MipLevels(width, height); level++)
        {
            length += BlockBytes(Math.Max(1, width >> level), Math.Max(1, height >> level));
        }

        return length;
    }

    /// <summary>The size in the header of what <see cref="Compress"/> made.</summary>
    private static (int Width, int Height) SizeOf(byte[] compressed)
    {
        Span<byte> header = stackalloc byte[Bc7DdsWriter.HeaderLength];
        using var packed = new MemoryStream(compressed, writable: false);
        using var zlib = new ZLibStream(packed, CompressionMode.Decompress);
        zlib.ReadExactly(header);
        return (BinaryPrimitives.ReadInt32LittleEndian(header[16..]), BinaryPrimitives.ReadInt32LittleEndian(header[12..]));
    }
}
