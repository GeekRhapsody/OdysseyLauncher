using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.Core.Config;

namespace Launcher.App.Ui;

/// <summary>
/// A panel's profiles' avatars (P1): loaded on a worker (<see cref="AvatarTextures"/>), each handed to its tile or row on
/// the main thread. The textures made for images from disk are kept until the next <see cref="Load{T}"/> or
/// <see cref="Clear"/>, which dispose them; a load still running when either comes is dropped.
/// </summary>
public sealed class AvatarLoader(MainThreadQueue queue, string dataDir)
{
    private readonly List<Texture2D> _owned = [];
    private int _generation;

    /// <summary>Main thread: each profile's avatar, given to <paramref name="apply"/> with its target once loaded, unless the target is freed by then.</summary>
    public void Load<T>(IReadOnlyList<(Profile Profile, T Target)> targets, Action<T, Texture2D?> apply)
        where T : GodotObject
    {
        Clear();
        var generation = _generation;
        _ = Task.Run(() =>
        {
            foreach (var (profile, target) in targets)
            {
                var texture = AvatarTextures.Load(profile, dataDir, out var owned);
                queue.Post(() => Loaded(generation, target, texture, owned, apply));
            }
        });
    }

    /// <summary>Main thread: disposes the textures made so far, and drops a load still running.</summary>
    public void Clear()
    {
        _generation++;
        foreach (var texture in _owned)
        {
            texture.Dispose();
        }

        _owned.Clear();
    }

    private void Loaded<T>(int generation, T target, Texture2D? texture, bool owned, Action<T, Texture2D?> apply)
        where T : GodotObject
    {
        if (generation != _generation || !GodotObject.IsInstanceValid(target))
        {
            if (owned)
            {
                texture?.Dispose();
            }

            return;
        }

        if (owned && texture is not null)
        {
            _owned.Add(texture);
        }

        apply(target, texture);
    }
}
