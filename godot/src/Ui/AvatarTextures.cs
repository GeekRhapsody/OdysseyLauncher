using System;
using System.IO;
using System.Threading;
using Godot;
using Launcher.App.Boot;
using Launcher.Core.Config;
using Launcher.Core.Profiles;

namespace Launcher.App.Ui;

/// <summary>
/// Profiles' avatars as textures (P1, A5 Profiles): a built-in one from <c>res://avatars/</c> (tools/avatars/, imported
/// with mipmaps), or an image from <c>DataDir/avatars/</c> (<see cref="AvatarImages"/>). Loading reads files and
/// decodes: worker threads only.
/// </summary>
public static class AvatarTextures
{
    private const string Folder = "res://avatars/";
    private const string ShaderPath = "res://shaders/rounded_image.gdshader";

    private static readonly StringName BorderParameter = "border";
    private static readonly StringName BorderColourParameter = "border_colour";

    private static Shader? _shader;
    private static ShaderMaterial? _rounded;

    /// <summary>
    /// Worker thread: <paramref name="profile"/>'s avatar; when its image can't be read, the built-in its id gives
    /// (logged). Null only when the launcher is quitting. <paramref name="owned"/> says the texture was made for this
    /// call, for the caller to dispose; a built-in one is shared.
    /// </summary>
    public static Texture2D? Load(Profile profile, string dataDir, out bool owned)
    {
        ArgumentNullException.ThrowIfNull(profile);
        owned = false;
        if (!GodotWork.TryEnter())
        {
            return null;
        }

        try
        {
            LoadShader();
            var avatar = Avatars.Of(profile);
            if (Avatars.IsImage(avatar))
            {
                if (LoadImage(Path.Combine(dataDir, Avatars.FolderName, avatar)) is { } image)
                {
                    owned = true;
                    return image;
                }

                avatar = Avatars.DefaultFor(profile.Id);
            }

            return ResourceLoader.Load<Texture2D>(Folder + avatar + ".svg");
        }
        finally
        {
            GodotWork.Exit();
        }
    }

    /// <summary>Worker thread: a built-in avatar, for the chooser; null when the launcher is quitting. Shared: never dispose it.</summary>
    public static Texture2D? LoadBuiltIn(string id)
    {
        if (!GodotWork.TryEnter())
        {
            return null;
        }

        try
        {
            LoadShader();
            return ResourceLoader.Load<Texture2D>(Folder + id + ".svg");
        }
        finally
        {
            GodotWork.Exit();
        }
    }

    /// <summary>
    /// Main thread: the material that rounds an avatar's corners (shaders/rounded_image.gdshader), shared by every tile;
    /// null until a load has read the shader (a tile sets it with its first texture).
    /// </summary>
    public static ShaderMaterial? Rounded
    {
        get
        {
            if (_rounded is null && Volatile.Read(ref _shader) is { } shader)
            {
                _rounded = new ShaderMaterial { Shader = shader };
            }

            return _rounded;
        }
    }

    /// <summary>
    /// Main thread: a material of its own that rounds an avatar's corners and draws a rim inside its edge,
    /// <paramref name="width"/> a share of its side; null until a load has read the shader, as <see cref="Rounded"/> is.
    /// </summary>
    public static ShaderMaterial? Bordered(Color colour, float width)
    {
        if (Volatile.Read(ref _shader) is not { } shader)
        {
            return null;
        }

        var material = new ShaderMaterial { Shader = shader };
        material.SetShaderParameter(BorderParameter, width);
        material.SetShaderParameter(BorderColourParameter, colour);
        return material;
    }

    private static void LoadShader()
    {
        if (Volatile.Read(ref _shader) is null)
        {
            Volatile.Write(ref _shader, ResourceLoader.Load<Shader>(ShaderPath));
        }
    }

    private static ImageTexture? LoadImage(string file)
    {
        try
        {
            var bytes = File.ReadAllBytes(file);
            using var image = new Image();
            if (image.LoadPngFromBuffer(bytes) != Error.Ok || image.IsEmpty())
            {
                GD.PushWarning($"Profiles: the avatar {file} isn't a PNG that can be read, so the profile's default is shown.");
                return null;
            }

            image.GenerateMipmaps();
            return ImageTexture.CreateFromImage(image);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            GD.PushWarning($"Profiles: the avatar {file} couldn't be read ({e.Message}), so the profile's default is shown.");
            return null;
        }
    }
}
