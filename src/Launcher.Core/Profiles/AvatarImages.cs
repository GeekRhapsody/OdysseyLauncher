using System.Security.Cryptography;
using Launcher.Core.Media;

namespace Launcher.Core.Profiles;

/// <summary>
/// An image from disk made a profile's avatar (A5 Profiles, P1): its middle square, made 512 pixels square, written as
/// a PNG into <c>DataDir/avatars/</c>, so the original can move or go. The file is named by the profile and its
/// content (<c>claudio-1a2b3c4d.png</c>), so a new image is a new file and never shows an old one's texture.
/// Does file I/O and decoding: not on the main thread.
/// </summary>
public static class AvatarImages
{
    /// <summary>An avatar's width and height: a tile at the large UI size on a 4K screen is about 440 pixels.</summary>
    public const int Size = 512;

    /// <summary>An image longer than this many times its width (or wider) isn't made an avatar: its square would be a sliver of it.</summary>
    private const int MaxAspect = 8;

    /// <summary>The hash's length in the file's name, in hex digits.</summary>
    private const int HashDigits = 8;

    /// <summary>
    /// Makes <paramref name="source"/> <paramref name="profileId"/>'s avatar. Returns the file's name in
    /// <c>DataDir/avatars/</c>, for the profile's <c>avatar</c>; null, with <paramref name="error"/> for the user, when
    /// it can't be read or written (nothing is left behind).
    /// </summary>
    public static string? TryImport(string source, string dataDir, string profileId, IImageDecoder decoder, out string? error)
    {
        ArgumentNullException.ThrowIfNull(source);
        ArgumentNullException.ThrowIfNull(dataDir);
        ArgumentNullException.ThrowIfNull(profileId);
        ArgumentNullException.ThrowIfNull(decoder);
        if (!ImageHeaders.TryReadSize(source, out var width, out var height))
        {
            error = "It isn't a PNG, JPEG or WebP image that can be read.";
            return null;
        }

        if (Math.Max(width, height) > MaxAspect * Math.Min(width, height))
        {
            error = $"It's {width} × {height} pixels: too long and thin to make a square picture of.";
            return null;
        }

        // Scaled so its shorter side is the avatar's, then its middle square kept.
        var (scaledWidth, scaledHeight) = width >= height
            ? ((int)Math.Round((double)width * Size / height), Size)
            : (Size, (int)Math.Round((double)height * Size / width));
        var scaled = new byte[scaledWidth * scaledHeight * 4];
        if (!decoder.TryDecodeScaled(source, scaledWidth, scaledHeight, scaled, out var decodeError))
        {
            error = $"It couldn't be read: {decodeError}";
            return null;
        }

        var square = new byte[Size * Size * 4];
        var (left, top) = ((scaledWidth - Size) / 2, (scaledHeight - Size) / 2);
        for (var y = 0; y < Size; y++)
        {
            scaled.AsSpan((((y + top) * scaledWidth) + left) * 4, Size * 4).CopyTo(square.AsSpan(y * Size * 4));
        }

        var png = PngEncoder.Encode(square, Size, Size);
        var name = $"{profileId}-{Convert.ToHexStringLower(SHA256.HashData(png).AsSpan(0, HashDigits / 2))}.png";
        var target = Path.Combine(dataDir, Avatars.FolderName, name);
        var temp = target + ".tmp";
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(target)!);
            File.WriteAllBytes(temp, png);
            File.Move(temp, target, overwrite: true);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            File.Delete(temp);
            error = $"It couldn't be saved in {Path.GetDirectoryName(target)}: {e.Message}";
            return null;
        }

        error = null;
        return name;
    }

    /// <summary>
    /// Deletes <paramref name="profileId"/>'s avatar images but <paramref name="keep"/> (null: all of them), once its
    /// config names the one it has now. Another profile's are never touched, even one whose id starts the same.
    /// </summary>
    /// <exception cref="IOException">One couldn't be deleted.</exception>
    public static void DeleteOthers(string dataDir, string profileId, string? keep)
    {
        ArgumentNullException.ThrowIfNull(dataDir);
        ArgumentNullException.ThrowIfNull(profileId);
        var folder = Path.Combine(dataDir, Avatars.FolderName);
        if (!Directory.Exists(folder))
        {
            return;
        }

        foreach (var file in Directory.EnumerateFiles(folder, profileId + "-*.png"))
        {
            var name = Path.GetFileName(file);
            if (name != keep && IsOwn(name, profileId))
            {
                File.Delete(file);
            }
        }
    }

    /// <summary>Whether <paramref name="name"/> is one of <see cref="TryImport"/>'s for the profile: its id, '-', the hash, ".png".</summary>
    private static bool IsOwn(string name, string profileId) =>
        name.Length == profileId.Length + 1 + HashDigits + 4
        && name.StartsWith(profileId + "-", StringComparison.Ordinal)
        && name.EndsWith(".png", StringComparison.Ordinal)
        && name.AsSpan(profileId.Length + 1, HashDigits).IndexOfAnyExcept("0123456789abcdef") < 0;
}
