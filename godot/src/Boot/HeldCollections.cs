using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using Godot;

namespace Launcher.App.Boot;

/// <summary>
/// Godot arrays and dictionaries kept still from when they're read until they're disposed (A7, "Runtime handling",
/// 2026-12-24). Godot 4.7's wrappers give native code a pointer to a field of their own without pinning themselves: in
/// Count, the indexer (so foreach too) and Dispose. If the thread is set aside just then and a collection moves the
/// wrapper, Godot reads whatever took its place and the app crashes (docs/perf/godot-crashes.md). It's rare, and
/// likeliest on busy workers, at start-up and in a theme switch.
/// </summary>
public sealed class HeldCollections : IDisposable
{
    private readonly List<(IDisposable Collection, PinnedGCHandle<object> Handle)> _held = [];

    /// <summary>Holds an untyped array or a dictionary.</summary>
    public T Hold<T>(T collection)
        where T : class, IDisposable
    {
        _held.Add((collection, new PinnedGCHandle<object>(collection)));
        return collection;
    }

    /// <summary>Holds a typed array, by the untyped one inside it that owns it.</summary>
    public Godot.Collections.Array<T> Hold<[MustBeVariant] T>(Godot.Collections.Array<T> array)
    {
        Hold((Godot.Collections.Array)array);
        return array;
    }

    /// <summary>Lets go of the collections (their contents too, unless something else has them).</summary>
    public void Dispose()
    {
        foreach (var (collection, handle) in _held)
        {
            collection.Dispose();
            handle.Dispose();
        }

        _held.Clear();
    }
}
