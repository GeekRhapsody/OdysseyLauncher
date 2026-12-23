#if TOOLS
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Models;
using Launcher.Core.Models;

namespace Launcher.App.Tools;

/// <summary>
/// Compresses the console theme's textures to BC7 in an export (docs/ARCHITECTURE.md A7, "Compressed textures"): its
/// models' textures are most of the launcher's video memory, and an export can't compress them at run time without
/// making the player wait. Only the export's copies change; the project's <c>.glb</c> files stay as Blender wrote them.
/// Each result is kept in <c>artifacts/theme-textures/</c>, named by what it was made from, so the next export takes a
/// second.
/// </summary>
internal static class ThemeTextures
{
    /// <summary>The theme whose textures are compressed: the others have a few small ones.</summary>
    public const string Theme = "console";

    /// <summary>Bump when the pictures or their compression change, so kept results aren't used.</summary>
    private const int Version = 1;

    public static void Compress(string folder)
    {
        var clock = System.Diagnostics.Stopwatch.StartNew();
        var cache = Path.GetFullPath(Path.Combine(ProjectSettings.GlobalizePath("res://"), "..", "artifacts", "theme-textures"));
        Directory.CreateDirectory(cache);
        var (models, textures, made) = (0, 0, 0);
        Parallel.ForEach(Directory.GetFiles(folder, "*.glb", SearchOption.AllDirectories), path =>
        {
            if (!GlbFile.TryRead(File.ReadAllBytes(path), out var file, out _) || file!.Json["images"] is not System.Text.Json.Nodes.JsonArray images)
            {
                return;
            }

            var compressed = new Dictionary<int, byte[]>();
            for (var image = 0; image < images.Count; image++)
            {
                if (CompressImage(file, image, cache, ref made) is { } bytes)
                {
                    compressed[image] = bytes;
                }
            }

            if (compressed.Count > 0)
            {
                CompressedTextures.Embed(file, compressed);
                File.WriteAllBytes(path, file.Write());
                Interlocked.Increment(ref models);
                Interlocked.Add(ref textures, compressed.Count);
            }
        });
        GD.Print(FormattableString.Invariant(
            $"Odyssey export: compressed {textures} textures of {models} models of the {Theme} theme in {clock.Elapsed.TotalSeconds:0.0} s ({made} made now, the rest kept from before)"));
    }

    /// <summary>Null for an image that can't be compressed (its size isn't whole blocks): it stays as it is.</summary>
    private static byte[]? CompressImage(GlbFile file, int image, string cache, ref int made)
    {
        var kept = Path.Combine(cache, $"{Convert.ToHexString(SHA256.HashData(ModelInspector.ImageBytes(file, image).Span))}-{Version}.bc7");
        if (File.Exists(kept))
        {
            return File.ReadAllBytes(kept);
        }

        using var picture = ModelConverter.DecodeImage(file, image, out _);
        if (picture is null || !CompressedTextures.Fits(picture.GetWidth(), picture.GetHeight()))
        {
            return null;
        }

        picture.Convert(Image.Format.Rgba8);
        var compressed = CompressedTextures.Compress(picture.GetData(), picture.GetWidth(), picture.GetHeight());

        // Into place whole: two models can have the same image.
        var temporary = $"{kept}.{Guid.NewGuid():N}";
        File.WriteAllBytes(temporary, compressed);
        File.Move(temporary, kept, overwrite: true);
        Interlocked.Increment(ref made);
        return compressed;
    }
}
#endif
