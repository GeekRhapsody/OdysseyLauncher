using System.Buffers.Binary;
using System.Numerics;
using System.Text.Json.Nodes;

namespace Launcher.Core.Models;

/// <summary>A part of a model that a clip moves.</summary>
/// <param name="Node">The glTF node the clip moves.</param>
/// <param name="Hidden">Whether it's too small to see at rest, as clips keep a part hidden until they show it.</param>
public readonly record struct ModelPart(int Node, bool Hidden);

/// <summary>
/// The parts of a model that its focused and launch clips move, read from the file (A7, "Moving parts", 2026-12-24), so
/// the item shader can move them in the model's one merged mesh instead of each being a mesh of its own. A part is a
/// node a clip moves, with every mesh under it that no nearer one moves.
/// </summary>
public sealed class ModelParts
{
    /// <summary>The most parts a model's can be moved by the shader (item.gdshaderinc, <c>HIDDEN_PARTS</c>).</summary>
    public const int Max = 32;

    /// <summary>A part at most this share of the size a clip shows it at is hidden at rest: one 50 pixels wide would be a quarter of a pixel.</summary>
    private const float HiddenShare = 0.005f;

    private static readonly JsonArray Empty = [];

    private readonly int[] _partOf;
    private readonly Vector3?[] _shownScale;

    private ModelParts(IReadOnlyList<ModelPart> parts, int[] partOf, Vector3?[] shownScale) =>
        (Parts, _partOf, _shownScale) = (parts, partOf, shownScale);

    public IReadOnlyList<ModelPart> Parts { get; }

    /// <summary>The number of the part a node's mesh is in: its place in <see cref="Parts"/> from 1, or 0 when nothing moves it.</summary>
    public int PartOf(int node) => _partOf[node];

    /// <summary>For a node scaled away at rest, its scale at the largest a clip shows it; null for any other.</summary>
    public Vector3? ShownScale(int node) => _shownScale[node];

    /// <summary>
    /// The model's moving parts, or null when it has none or the shader can't move them all: a skin or shape keys bend
    /// its meshes, an idle clip moves every copy of it at once, it has more than <see cref="Max"/>, or one is squashed
    /// flat at rest rather than hidden.
    /// </summary>
    public static ModelParts? Read(GlbFile file)
    {
        ArgumentNullException.ThrowIfNull(file);
        var nodes = file.Json["nodes"] as JsonArray ?? Empty;
        var largest = new Vector3?[nodes.Count];
        var moved = new bool[nodes.Count];
        if (Bends(file) || !ReadClips(file, moved, largest) || ShownScales(nodes, largest) is not { } shown)
        {
            return null;
        }

        var parents = Parents(nodes);
        var parts = new List<ModelPart>();
        var numbers = new Dictionary<int, int>();
        var partOf = new int[nodes.Count];
        for (var i = 0; i < nodes.Count; i++)
        {
            if (nodes[i]?["mesh"] is null || Mover(i, moved, parents) is not (>= 0 and var mover))
            {
                continue;
            }

            if (!numbers.TryGetValue(mover, out partOf[i]))
            {
                parts.Add(new ModelPart(mover, IsHidden(mover, shown, parents)));
                numbers[mover] = partOf[i] = parts.Count;
            }
        }

        return parts.Count is > 0 and <= Max ? new ModelParts(parts, partOf, shown) : null;
    }

    /// <summary>Whether anything but whole nodes moves: a skin's bones, or a mesh's shape keys.</summary>
    private static bool Bends(GlbFile file)
    {
        foreach (var node in file.Json["nodes"] as JsonArray ?? Empty)
        {
            if (node?["skin"] is not null)
            {
                return true;
            }
        }

        foreach (var mesh in file.Json["meshes"] as JsonArray ?? Empty)
        {
            foreach (var primitive in mesh?["primitives"] as JsonArray ?? Empty)
            {
                if (primitive?["targets"] is JsonArray { Count: > 0 })
                {
                    return true;
                }
            }
        }

        return false;
    }

    /// <summary>
    /// Marks the nodes the focused and launch clips move, and finds the largest scale they give each. False when there's
    /// an idle clip, or a scale can't be read.
    /// </summary>
    private static bool ReadClips(GlbFile file, bool[] moved, Vector3?[] largest)
    {
        foreach (var animation in file.Json["animations"] as JsonArray ?? Empty)
        {
            var clip = ModelClips.OfName((animation?["name"] as JsonValue)?.ToString());
            if (clip is ModelClip.Idle)
            {
                return false;
            }

            if (clip is not null && !ReadChannels(file, animation!, moved, largest))
            {
                return false;
            }
        }

        return true;
    }

    private static bool ReadChannels(GlbFile file, JsonNode animation, bool[] moved, Vector3?[] largest)
    {
        foreach (var channel in animation["channels"] as JsonArray ?? Empty)
        {
            var target = channel?["target"] as JsonObject;
            if (ModelInspector.Int(target, "node") is not { } node)
            {
                continue;
            }

            if (node < 0 || node >= moved.Length)
            {
                return false;
            }

            moved[node] = true;
            if (target!["path"]?.ToString() != "scale")
            {
                continue;
            }

            if (LargestScale(file, animation["samplers"] as JsonArray, ModelInspector.Int(channel as JsonObject, "sampler")) is not { } scale)
            {
                return false;
            }

            if (largest[node] is not { } known || Volume(scale) > Volume(known))
            {
                largest[node] = scale;
            }
        }

        return true;
    }

    /// <summary>The largest key of a scale track; null when it isn't stored as plain floats.</summary>
    private static Vector3? LargestScale(GlbFile file, JsonArray? samplers, int? sampler)
    {
        if (samplers is null || sampler is not { } index || index < 0 || index >= samplers.Count
            || ModelInspector.Int(samplers[index] as JsonObject, "output") is not { } output
            || ModelInspector.Get(file.Json, "accessors", output) is not JsonObject accessor
            || ModelInspector.Int(accessor, "componentType") != 5126 || accessor["type"]?.ToString() != "VEC3" || accessor["sparse"] is not null
            || ModelInspector.Int(accessor, "bufferView") is not { } view)
        {
            return null;
        }

        var bytes = ModelInspector.ViewBytes(file, view).Span;
        var offset = ModelInspector.Int(accessor, "byteOffset") ?? 0;
        var count = ModelInspector.Int(accessor, "count") ?? 0;
        if (offset < 0 || count < 1 || offset + 12L * count > bytes.Length)
        {
            return null;
        }

        Vector3? largest = null;
        for (var i = 0; i < count; i++)
        {
            var key = bytes.Slice(offset + 12 * i, 12);
            var scale = new Vector3(BinaryPrimitives.ReadSingleLittleEndian(key), BinaryPrimitives.ReadSingleLittleEndian(key[4..]), BinaryPrimitives.ReadSingleLittleEndian(key[8..]));
            if (largest is not { } known || Volume(scale) > Volume(known))
            {
                largest = scale;
            }
        }

        return largest;
    }

    /// <summary>
    /// The scale to draw each node hidden at rest at (<see cref="ShownScale"/>); null when a node is squashed along one
    /// or two axes only, so it shows at rest but can't be unfolded from it.
    /// </summary>
    private static Vector3?[]? ShownScales(JsonArray nodes, Vector3?[] largest)
    {
        var shown = new Vector3?[nodes.Count];
        for (var i = 0; i < nodes.Count; i++)
        {
            var rest = Vector3.Abs(Scale(nodes[i]));
            var clip = Vector3.Abs(largest[i] ?? rest);
            var flat = 0;
            for (var axis = 0; axis < 3; axis++)
            {
                flat += rest[axis] <= clip[axis] * HiddenShare ? 1 : 0;
            }

            if (flat is 1 or 2)
            {
                return null;
            }

            // One no clip ever shows has no size to go by, so it keeps the one it was made at.
            shown[i] = flat == 0 ? null : Volume(clip) > 0 ? largest[i] : Vector3.One;
        }

        return shown;
    }

    private static Vector3 Scale(JsonNode? node)
    {
        if (node?["scale"] is not JsonArray { Count: 3 } scale)
        {
            return Vector3.One;
        }

        return new Vector3(Number(scale[0]), Number(scale[1]), Number(scale[2]));

        static float Number(JsonNode? value) => value is JsonValue number && number.TryGetValue<float>(out var result) ? result : 1;
    }

    private static int[] Parents(JsonArray nodes)
    {
        var parents = new int[nodes.Count];
        Array.Fill(parents, -1);
        for (var i = 0; i < nodes.Count; i++)
        {
            foreach (var child in nodes[i]?["children"] as JsonArray ?? Empty)
            {
                if (child is JsonValue value && value.TryGetValue<int>(out var index) && index >= 0 && index < parents.Length)
                {
                    parents[index] = i;
                }
            }
        }

        return parents;
    }

    /// <summary>The nearest node a clip moves, from this one up; -1 for none. (A loop in a broken file ends it.)</summary>
    private static int Mover(int node, bool[] moved, int[] parents)
    {
        for (var steps = 0; node >= 0 && steps <= parents.Length; steps++)
        {
            if (moved[node])
            {
                return node;
            }

            node = parents[node];
        }

        return -1;
    }

    private static bool IsHidden(int node, Vector3?[] shown, int[] parents)
    {
        for (var steps = 0; node >= 0 && steps <= parents.Length; steps++)
        {
            if (shown[node] is not null)
            {
                return true;
            }

            node = parents[node];
        }

        return false;
    }

    private static float Volume(Vector3 scale) => Math.Abs(scale.X * scale.Y * scale.Z);
}
