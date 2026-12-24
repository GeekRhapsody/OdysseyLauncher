using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.Core.Theming;

namespace Launcher.App.Textures;

/// <summary>
/// The inspected game's art at <see cref="InspectTextures.Size"/>: its pictures, the array the main thread puts them in,
/// and each slot's layer there (−1: none).
/// </summary>
public sealed class InspectArt(Image[] pictures, Vector4 layersLow, Vector4 layersHigh)
{
    private int _uploaded;

    /// <summary>What the pictures are drawn from; null until the first <see cref="Upload"/>.</summary>
    public LayerArray? Layers { get; private set; }

    /// <summary>Slots 0–3's layers (item.gdshader <c>inspect_layers_low</c>).</summary>
    public Vector4 LayersLow { get; } = layersLow;

    /// <summary>Slots 4–7's layers.</summary>
    public Vector4 LayersHigh { get; } = layersHigh;

    /// <summary>Main thread, once a frame: puts the next picture in the array, one a frame as each is 5.6 MB. True once they're all in.</summary>
    public bool Upload()
    {
        if (_uploaded == pictures.Length)
        {
            return true;
        }

        Layers ??= LayerArray.Create(InspectTextures.Size, pictures.Length, TextureStreamer.DirectFormat);
        Layers.Update(pictures[_uploaded], _uploaded);
        pictures[_uploaded].Dispose();
        _uploaded++;
        return _uploaded == pictures.Length;
    }

    /// <summary>Main thread: lets the array and any pictures not in it go.</summary>
    public void Free()
    {
        Layers?.Free();
        DropPictures();
    }

    /// <summary>Any thread: lets the pictures not in the array yet go, for art nothing has shown.</summary>
    public void DropPictures()
    {
        for (; _uploaded < pictures.Length; _uploaded++)
        {
            pictures[_uploaded].Dispose();
        }
    }
}

/// <summary>
/// The inspected game's slot art read again from its sources at 1024² (A3, 2026-10-15). The grid's layers are 512² for
/// the cover and 256² for every other slot, which is plenty in the grid; inspected (R3), a game's front is about 90% of
/// the view's height, so its back would be magnified about 4×. One game at a time: a request supersedes the last, and
/// its pictures are decoded and squeezed on a thread-pool thread, so the main thread only takes them
/// (<see cref="TryTake"/>), uploads them and points the material at them.
/// </summary>
public sealed class InspectTextures
{
    /// <summary>Each slot's side: about the inspected front's height in pixels at the 1080p cap on 3D (A3).</summary>
    public const int Size = 1024;

    private readonly object _gate = new();
    private int _generation;
    private InspectArt? _result;

    /// <summary>
    /// Main thread: loads the game's art for these slots from these files (absolute paths), dropping any earlier request
    /// or result. Runs once per inspection, so it may allocate.
    /// </summary>
    public void Request(ReadOnlySpan<int> slots, ReadOnlySpan<string> paths)
    {
        int generation;
        lock (_gate)
        {
            DropResult();
            generation = ++_generation;
        }

        var slotList = slots.ToArray();
        var pathList = paths.ToArray();
        _ = Task.Run(() => Load(generation, slotList, pathList));
    }

    /// <summary>Main thread: drops the request in flight and any result not taken.</summary>
    public void Cancel()
    {
        lock (_gate)
        {
            DropResult();
            _generation++;
        }
    }

    /// <summary>Main thread: the latest request's art, once it's decoded (the caller owns it then).</summary>
    public bool TryTake(out InspectArt? art)
    {
        lock (_gate)
        {
            art = _result;
            _result = null;
            return art is not null;
        }
    }

    /// <summary>Under the gate.</summary>
    private void DropResult()
    {
        _result?.DropPictures();
        _result = null;
    }

    private void Load(int generation, int[] slots, string[] paths)
    {
        // Decoding calls into Godot: once the app is quitting, it doesn't start (GodotWork).
        if (!GodotWork.TryEnter())
        {
            return;
        }

        try
        {
            if (Decode(generation, slots, paths) is not { } art)
            {
                return;
            }

            lock (_gate)
            {
                if (_generation == generation)
                {
                    DropResult();
                    _result = art;
                    return;
                }
            }

            art.DropPictures();
        }
        finally
        {
            GodotWork.Exit();
        }
    }

    /// <summary>The slots' pictures, squeezed to the array's square; null when none can be read, or the request is superseded.</summary>
    private InspectArt? Decode(int generation, int[] slots, string[] paths)
    {
        Span<float> layers = stackalloc float[MediaSlots.Count];
        layers.Fill(-1);
        var pictures = new List<Image>(slots.Length);
        var buffer = new byte[1024 * 1024];
        for (var i = 0; i < slots.Length && IsWanted(generation); i++)
        {
            var picture = new Image();
            if (SourceImages.TryLoadSquare(paths[i], ref buffer, picture, Size, TextureStreamer.DirectFormat))
            {
                layers[slots[i]] = pictures.Count;
                pictures.Add(picture);
            }
            else
            {
                // That slot keeps the grid's layer.
                picture.Dispose();
            }
        }

        var art = new InspectArt([.. pictures], new Vector4(layers[0], layers[1], layers[2], layers[3]),
            new Vector4(layers[4], layers[5], layers[6], layers[7]));
        if (pictures.Count > 0 && IsWanted(generation))
        {
            return art;
        }

        art.DropPictures();
        return null;
    }

    private bool IsWanted(int generation) => Volatile.Read(ref _generation) == generation && !GodotWork.Quitting;
}
