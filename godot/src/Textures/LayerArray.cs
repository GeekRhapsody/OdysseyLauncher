using System.Numerics;
using Godot;
using Launcher.App.Boot;

namespace Launcher.App.Textures;

/// <summary>
/// An array of square textures with mipmaps, whose layers the main thread fills one at a time (A3 Texture streaming).
/// <para>
/// It's made with nothing in it (2026-12-24). Made from pictures (<c>Texture2DArray.CreateFromImages</c>), Godot 4.7
/// spreads the layers over its upload workers but remembers only the last one: the others' uploads can still be waiting,
/// however long after, when the array is freed, and the graphics device is lost when they run
/// (docs/perf/godot-crashes.md).
/// </para>
/// </summary>
public sealed class LayerArray
{
    /// <summary>Null with OpenGL (the fallback without Vulkan) and headless: neither has upload workers.</summary>
    private static readonly RenderingDevice? Device = RenderingServer.GetRenderingDevice();

    // Never null to TextureCreate, for the temporary Godot's wrapper would make of it (A7 Runtime handling).
    private static readonly Godot.Collections.Array<byte[]> Nothing = [];

    private readonly Texture2DArray? _pictures;
    private readonly Rid _texture;
    private Rid _rid;

    private LayerArray(Rid texture, int layers) => (_texture, Layers) = (texture, layers);

    private LayerArray(Texture2DArray pictures, int layers) => (_pictures, _rid, Layers) = (pictures, pictures.GetRid(), layers);

    public int Layers { get; }

    /// <summary>
    /// Main thread: what a material samples. The renderer's texture is a view of the device's, which only the main
    /// thread can make, so it's made when first asked for.
    /// </summary>
    public Rid Rid => _rid.IsValid ? _rid : _rid = RenderingServer.TextureRdCreate(_texture, RenderingServer.TextureLayeredType.Layered2DArray);

    /// <summary>Any thread: an array of <paramref name="layers"/> layers, in RGBA8 or BC7. What's in a layer before its first <see cref="Update"/> is undefined.</summary>
    public static LayerArray Create(int size, int layers, Image.Format format)
    {
        // One layer is one upload, which Godot does remember; and it takes no array of one layer made this way.
        if (Device is not { } device || layers == 1)
        {
            return FromBlanks(size, layers, format);
        }

        // As the renderer makes its own: colours are read through an sRGB view.
        var (plain, srgb) = format == Image.Format.BptcRgba
            ? (RenderingDevice.DataFormat.Bc7UnormBlock, RenderingDevice.DataFormat.Bc7SrgbBlock)
            : (RenderingDevice.DataFormat.R8G8B8A8Unorm, RenderingDevice.DataFormat.R8G8B8A8Srgb);
        using var description = new RDTextureFormat
        {
            Format = plain,
            Width = (uint)size,
            Height = (uint)size,
            ArrayLayers = (uint)layers,
            Mipmaps = (uint)BitOperations.Log2((uint)size) + 1,
            TextureType = RenderingDevice.TextureType.Type2DArray,
            UsageBits = RenderingDevice.TextureUsageBits.SamplingBit | RenderingDevice.TextureUsageBits.CanUpdateBit,
        };
        description.AddShareableFormat(plain);
        description.AddShareableFormat(srgb);
        using var view = new RDTextureView();
        return new LayerArray(device.TextureCreate(description, view, Nothing), layers);
    }

    /// <summary>Main thread: puts a picture of the array's size and format, with its mipmaps, in a layer.</summary>
    public void Update(Image picture, int layer) => RenderingServer.Texture2DUpdate(Rid, picture, layer);

    /// <summary>Main thread: lets its memory go, once the renderer has drawn the frames in flight. Nothing may draw with it any more.</summary>
    public void Free()
    {
        if (_pictures is not null)
        {
            _pictures.Dispose();
            return;
        }

        // The view first: it's of the device's texture.
        if (_rid.IsValid)
        {
            RenderingServer.FreeRid(_rid);
        }

        Device!.FreeRid(_texture);
    }

    private static LayerArray FromBlanks(int size, int layers, Image.Format format)
    {
        using var blank = Image.CreateEmpty(size, size, true, format);

        // Let go of at the end: until it's finalised it keeps the blank in memory.
        using var collections = new HeldCollections();
        var pictures = collections.Hold(new Godot.Collections.Array<Image>());
        for (var i = 0; i < layers; i++)
        {
            pictures.Add(blank);
        }

        var array = new Texture2DArray();
        var error = array.CreateFromImages(pictures);
        if (error != Error.Ok)
        {
            GD.PushError($"Textures: couldn't create a {size}² array of {layers} layers: {error}");
        }

        return new LayerArray(array, layers);
    }
}
