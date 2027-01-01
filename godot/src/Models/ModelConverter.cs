using System;
using System.Buffers;
using System.Collections.Generic;
using Godot;
using Launcher.App.Boot;
using Launcher.Core.Models;
using Launcher.Core.Theming;

namespace Launcher.App.Models;

/// <summary>
/// A model converted for the item shader, entirely on a worker thread: its merged rest-pose mesh (one surface, for a MultiMesh or a single node), and for a model with clips its node tree too (<see cref="Scene"/>: an
/// <see cref="AnimationPlayer"/> and the nodes it moves, with meshes in the same format and skeletons unless the shader
/// moves its <see cref="Parts"/>), both fitted to the spec (A7: standing on y = 0, centred, the largest side 1 m).
/// </summary>
public sealed class ConvertedModel
{
    /// <summary>Each slot face's width over its height, by slot number; 0 where the model has no such material.</summary>
    public float[] SlotAspects { get; } = new float[MediaSlots.Count];

    /// <summary>The authored textures its faces sample, by the index in their face code.</summary>
    public Texture2D?[] Authored { get; } = new Texture2D?[ItemTemplate.MaxAuthoredTextures];

    /// <summary>The authored texture its <c>video</c> material samples, which a card's video replaces while it plays (A6 Card videos); -1 for none.</summary>
    public int VideoTexture { get; set; } = -1;

    /// <summary>Whether any of its materials is see-through, so the grid draws it with the clear pass too (A7).</summary>
    public bool HasClear { get; set; }

    public List<string> Warnings { get; } = [];

    /// <summary>The fitted rest pose's bounding box.</summary>
    public Vector3 Size { get; set; }

    public int Triangles { get; set; }

    /// <summary>The merged rest-pose mesh, once <see cref="Upload"/> has made it.</summary>
    public ArrayMesh Mesh { get; private set; } = null!;

    internal MeshData? PendingMesh { get; set; }

    internal List<(MeshInstance3D Node, MeshData Data)> PendingNodes { get; } = [];

    /// <summary>
    /// Makes the meshes prepared from the file, at the end of the conversion on its worker. (Making them on the main
    /// thread instead, within its per-frame budget, spread a list's hundreds of models over many frames: its grid took
    /// 350 ms rather than 13-19 ms to show all its art, and the working set rose by 20 MB: docs/perf/m6-models.md.)
    /// </summary>
    public void Upload()
    {
        if (PendingMesh is { } merged)
        {
            Mesh = merged.Build()!;
            PendingMesh = null;
        }

        foreach (var (node, data) in PendingNodes)
        {
            node.Mesh = data.Build();
        }

        PendingNodes.Clear();
    }

    /// <summary>For a model with clips: its fitted node tree (not in the scene tree), to duplicate per cell.</summary>
    public Node3D? Scene { get; set; }

    /// <summary>The parts of the merged mesh its clips move (A7, "Moving parts"); null when it has none, or its tree has meshes of its own for them.</summary>
    public ItemPart[]? Parts { get; set; }

    /// <summary>The clips it plays, by <see cref="ModelClip"/>; null where it has none.</summary>
    public Animation?[] Clips { get; } = new Animation?[3];

    /// <summary>
    /// Main thread, once nothing will draw it again (2026-10-16): lets its meshes, textures and node tree go now. A
    /// wrapper keeps its native object alive until its finaliser runs, which the app's SustainedLowLatency mode can put
    /// off for the session, so a theme switched away from kept its video memory until a restart. Nodes still drawing
    /// them (freed at the end of the frame) keep them until then. Nothing may use it afterwards.
    /// </summary>
    public void Free()
    {
        if (Scene is { } scene && GodotObject.IsInstanceValid(scene))
        {
            DisposeMeshes(scene);
            scene.QueueFree();
        }

        Scene = null;
        Mesh?.Dispose();
        foreach (var texture in Authored)
        {
            texture?.Dispose();
        }

        foreach (var clip in Clips)
        {
            clip?.Dispose();
        }

        // The meshes Upload gave the node tree: only their wrappers and the nodes hold them.
        static void DisposeMeshes(Node node)
        {
            if (node is MeshInstance3D { Mesh: { } mesh })
            {
                mesh.Dispose();
            }

            for (var i = 0; i < node.GetChildCount(); i++)
            {
                DisposeMeshes(node.GetChild(i));
            }
        }
    }
}

/// <summary>
/// Remaps a model onto the item shader (A7). A material named after a media kind is a slot (<see cref="MediaSlots"/>);
/// every other material is plain, and a plain one whose <c>alphaMode</c> is <c>BLEND</c> is see-through. Base colour
/// (linear, times any vertex colour), roughness, the base colour texture and a see-through material's opacity are kept;
/// anything else is ignored. Per vertex: COLOR = (base colour's square root, roughness); UV2 = (face code, face aspect, or a
/// see-through material's opacity), where the face code is (slot + 1) × 8 + (authored texture + 1), with 0 for none in
/// either part (a card's <c>video</c> material has <see cref="ItemTemplate.CardVideoIndex"/> for its texture), plus
/// <see cref="ClearCode"/> for a see-through material and <see cref="PartCode"/> times its moving part's number
/// (item.gdshaderinc). Textures are decoded from
/// the file here, with mipmaps (Godot's runtime glTF import makes none), so Godot's parser is told to discard its own.
/// </summary>
public static class ModelConverter
{
    /// <summary>The name of the clip that returns a model to its rest pose (made here, from its clips' tracks).</summary>
    public const string RestClip = "_rest";

    /// <summary>Added to a see-through material's face code (item.gdshaderinc's <c>CLEAR_CODE</c>).</summary>
    private const int ClearCode = 128;

    /// <summary>Added to a face code for each moving part's number, which is <see cref="HiddenParts"/> more for one hidden at rest (item.gdshaderinc's <c>PART_CODE</c> and <c>HIDDEN_PARTS</c>).</summary>
    private const int PartCode = 256;
    private const int HiddenParts = 64;

    private const float MaxLaunchSeconds = 2;

    private const string NoVideoTexture =
        "its video material has no texture, so a video can't play on it: give it one of its own, which shows while no video plays";

    /// <summary>A model's textures are scaled down to at most this on their longer side when loaded (2026-10-08).</summary>
    public const int MaxTextureSide = CompressedTextures.MaxSide;

    /// <summary>
    /// Converts a <c>.glb</c> whose bytes are <paramref name="glb"/> (already checked by <see cref="ModelInspector"/>
    /// for a user's file, or committed and tested for a built-in one). Worker thread; returns null with a reason.
    /// </summary>
    /// <param name="moveParts">Whether the shader may move its parts in the merged mesh: not for a model drawn on a node of its own while its clips play.</param>
    public static ConvertedModel? Convert(byte[] glb, string name, bool moveParts, out string? error)
    {
        // Every Godot wrapper read here is disposed at the end: until its finaliser runs, a wrapper keeps its native
        // object alive, and the GC doesn't see native memory. With hundreds of per-game models (the parsed state, its
        // CPU-side meshes and surface arrays) that was over 100 MB of working set (docs/perf/m6-models.md).
        using var document = new GltfDocument();
        using var state = new GltfState { HandleBinaryImageMode = GltfState.HandleBinaryImageModeEnum.DiscardTextures };
        var result = document.AppendFromBuffer(glb, string.Empty, state);
        if (result != Error.Ok)
        {
            error = $"it isn't a glTF 2.0 file Godot can read ({result})";
            return null;
        }

        var model = new ConvertedModel();
        using var collections = new HeldCollections();
        var context = new Context(glb, state, model, collections);
        try
        {
            return Convert(document, state, context, model, name, moveParts, out error);
        }
        finally
        {
            context.Dispose();
        }
    }

    private static ConvertedModel? Convert(GltfDocument document, GltfState state, Context context, ConvertedModel model, string name, bool moveParts, out string? error)
    {
        var merged = new MeshData();
        var nodes = context.Collections.Hold(state.GetNodes());
        var meshes = context.Collections.Hold(state.GetMeshes());
        var animated = context.Collections.Hold(state.GetAnimations()).Count > 0;
        var parts = animated && moveParts ? context.ReadParts() : null;
        for (var i = 0; i < nodes.Count; i++)
        {
            var node = context.Track(nodes[i]);
            if (node.Mesh < 0 || node.Mesh >= meshes.Count || context.Track(meshes[node.Mesh]).Mesh is not { } mesh)
            {
                continue;
            }

            context.Track(mesh);
            var rest = context.Placement(nodes, i);
            var part = parts?.PartOf(i) ?? 0;

            // A part hidden at rest is put in at the size a clip shows it, since it couldn't be unfolded from the speck it
            // rests as. The shader hides it at rest, and its rest size still counts for the model's bounds.
            var hidden = part > 0 && parts!.Parts[part - 1].Hidden;
            var materials = context.Collections.Hold(meshes[node.Mesh].InstanceMaterials);
            context.AddMesh(merged, mesh, materials, hidden ? context.Placement(nodes, i, parts) : rest, rest, hidden ? part + HiddenParts : part, withSkin: false);
        }

        if (merged.Vertices.Count == 0)
        {
            error = "it has no triangle mesh";
            return null;
        }

        // Fitted to the spec from the rest pose, the same for the merged mesh and the node tree.
        var box = merged.Rest;
        var largest = Mathf.Max(box.Size.X, Mathf.Max(box.Size.Y, box.Size.Z));
        var scale = largest > 0 ? 1 / largest : 1;
        var offset = new Vector3(box.Position.X + box.Size.X / 2, box.Position.Y, box.Position.Z + box.Size.Z / 2);
        var fit = new Transform3D(Basis.Identity.Scaled(new Vector3(scale, scale, scale)), -offset * scale);
        merged.Prepare(name, fit, null);
        model.PendingMesh = merged;
        model.Size = box.Size * scale;
        model.Triangles = merged.Indices.Count / 3;

        if (animated)
        {
            BuildScene(document, state, context, model, fit, name, parts);
        }

        model.Upload();
        error = null;
        return model;
    }

    private static void BuildScene(GltfDocument document, GltfState state, Context context, ConvertedModel model, Transform3D fit, string name, ModelParts? parts)
    {
        if (parts is not null)
        {
            // The tree only carries the clips, so Godot needn't make (and upload) a mesh for each of its nodes.
            foreach (var node in context.Collections.Hold(state.GetNodes()))
            {
                context.Track(node).Mesh = -1;
            }
        }

        if (document.GenerateScene(state) is not Node3D root)
        {
            model.Warnings.Add("its clips couldn't be read, so it doesn't animate");
            return;
        }

        var player = FindPlayer(root);
        if (player is null || player.GetAnimationLibrary(string.Empty) is not { } library)
        {
            root.Free();
            return;
        }

        foreach (var animation in context.Collections.Hold(library.GetAnimationList()))
        {
            if (ModelClips.OfName(animation) is not { } clip || model.Clips[(int)clip] is not null)
            {
                continue;
            }

            // The grid plays clips by their canonical names: "Idle.001" or "Armature|idle" becomes "idle".
            var resource = library.GetAnimation(animation);
            var canonical = ModelClips.Names[(int)clip];
            if (animation != canonical && !library.HasAnimation(canonical))
            {
                library.RenameAnimation(animation, canonical);
            }

            resource.LoopMode = clip == ModelClip.Launch ? Animation.LoopModeEnum.None : Animation.LoopModeEnum.Linear;
            model.Clips[(int)clip] = resource;
        }

        if (Array.TrueForAll(model.Clips, c => c is null))
        {
            model.Warnings.Add("none of its clips is named idle, focused or launch, so it doesn't animate");
            root.Free();
            return;
        }

        if (parts is null)
        {
            ReplaceMeshes(root, state, context, model);
        }

        library.AddAnimation(RestClip, RestPose(root, player, model.Clips));
        var wrapper = new Node3D { Name = name };
        root.Name = "Model"; // One Godot makes up is another in every copy, so a part's path wouldn't find it.
        root.Transform = fit * root.Transform;
        wrapper.AddChild(root);
        root.Owner = null;
        model.Scene = wrapper;
        model.Parts = parts is null ? null : FindParts(wrapper, state, context, parts, fit);
    }

    /// <summary>Where each moving part's node is in the tree, and what takes the merged mesh's vertices to that node's own space.</summary>
    private static ItemPart[] FindParts(Node3D wrapper, GltfState state, Context context, ModelParts parts, Transform3D fit)
    {
        var nodes = context.Collections.Hold(state.GetNodes());
        var found = new ItemPart[parts.Parts.Count];
        for (var p = 0; p < found.Length; p++)
        {
            var (node, hidden) = parts.Parts[p];

            // A node of another scene in the file isn't in the tree, so nothing moves its part: it stays as it is at rest.
            found[p] = state.GetSceneNode(node) is { } moved
                ? new ItemPart(wrapper.GetPathTo(moved), (fit * context.Placement(nodes, node, hidden ? parts : null)).AffineInverse())
                : new ItemPart(".", hidden ? new Transform3D(Basis.FromScale(Vector3.Zero), Vector3.Zero) : Transform3D.Identity);
        }

        return found;
    }

    /// <summary>The launch clip's length, capped (A7: the emulator starts when it ends or after 2 s).</summary>
    public static float LaunchSeconds(Animation? launch) => launch is null ? 0 : Math.Min((float)launch.Length, MaxLaunchSeconds);

    private static AnimationPlayer? FindPlayer(Node node)
    {
        if (node is AnimationPlayer player)
        {
            return player;
        }

        for (var i = 0; i < node.GetChildCount(); i++)
        {
            if (FindPlayer(node.GetChild(i)) is { } found)
            {
                return found;
            }
        }

        return null;
    }

    /// <summary>
    /// Gives every mesh node of the generated tree a mesh in the item shader's format, converted from the glTF mesh's
    /// CPU-side <see cref="ImporterMesh"/> (with its instance materials): the generated node may be an
    /// <see cref="ImporterMeshInstance3D"/> (replaced by a <see cref="MeshInstance3D"/>) or, at run time, a
    /// <see cref="MeshInstance3D"/> whose own mesh is already on the GPU, which can't be read back cheaply. Nodes are
    /// found by their unique glTF names: at run time the generator replaces its importer nodes after recording them,
    /// so <c>GltfState.GetSceneNode</c> can return a freed node.
    /// </summary>
    private static void ReplaceMeshes(Node3D root, GltfState state, Context context, ConvertedModel model)
    {
        var nodes = context.Collections.Hold(state.GetNodes());
        var meshes = context.Collections.Hold(state.GetMeshes());
        for (var i = 0; i < nodes.Count; i++)
        {
            var gltfNode = context.Track(nodes[i]);
            if (gltfNode.Mesh < 0 || gltfNode.Mesh >= meshes.Count || context.Track(meshes[gltfNode.Mesh]).Mesh is not { } source)
            {
                continue;
            }

            context.Track(source);
            var data = new MeshData();
            context.AddMesh(data, source, context.Collections.Hold(meshes[gltfNode.Mesh].InstanceMaterials), Transform3D.Identity, Transform3D.Identity, 0, withSkin: true);
            data.Prepare(source.ResourceName, Transform3D.Identity, source);
            MeshInstance3D? target = null;
            var name = gltfNode.ResourceName;
            var found = root.Name == name ? root : root.FindChild(name, recursive: true, owned: false);
            switch (found)
            {
                case MeshInstance3D instance:
                    instance.Mesh = null;
                    instance.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
                    target = instance;
                    break;
                case ImporterMeshInstance3D importer when importer.GetParent() is { } parent:
                    var replacement = new MeshInstance3D
                    {
                        Name = importer.Name,
                        Transform = importer.Transform,
                        Skin = importer.Skin,
                        Skeleton = importer.SkeletonPath,
                        CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
                    };
                    target = replacement;
                    var index = importer.GetIndex();
                    parent.AddChild(replacement);
                    parent.MoveChild(replacement, index);
                    while (importer.GetChildCount() > 0)
                    {
                        var child = importer.GetChild(0);
                        importer.RemoveChild(child);
                        replacement.AddChild(child);
                    }

                    parent.RemoveChild(importer);
                    importer.Free();
                    break;
            }

            if (target is not null)
            {
                model.PendingNodes.Add((target, data));
            }
        }
    }

    /// <summary>
    /// A clip that holds every track the model's clips animate at its rest value, so leaving a clip can blend back to
    /// the pose the batched mesh has.
    /// </summary>
    private static Animation RestPose(Node3D root, AnimationPlayer player, Animation?[] clips)
    {
        var rest = new Animation { Length = 0.1f, LoopMode = Animation.LoopModeEnum.None };
        var done = new HashSet<string>(StringComparer.Ordinal);
        var origin = player.GetNode(player.RootNode) ?? root;
        foreach (var clip in clips)
        {
            if (clip is null)
            {
                continue;
            }

            for (var t = 0; t < clip.GetTrackCount(); t++)
            {
                var path = clip.TrackGetPath(t);
                var type = clip.TrackGetType(t);
                if (!done.Add($"{type}|{path}"))
                {
                    continue;
                }

                var target = origin.GetNodeOrNull(new NodePath(path.GetConcatenatedNames()));
                var track = rest.AddTrack(type);
                rest.TrackSetPath(track, path);
                var bone = path.GetSubNameCount() > 0 && target is Skeleton3D skeleton ? skeleton.FindBone(path.GetSubName(0)) : -1;
                var skeletonNode = target as Skeleton3D;
                switch (type)
                {
                    case Animation.TrackType.Position3D:
                        rest.PositionTrackInsertKey(track, 0, bone >= 0 ? skeletonNode!.GetBoneRest(bone).Origin : (target as Node3D)?.Position ?? Vector3.Zero);
                        break;
                    case Animation.TrackType.Rotation3D:
                        rest.RotationTrackInsertKey(track, 0, bone >= 0 ? skeletonNode!.GetBoneRest(bone).Basis.GetRotationQuaternion() : (target as Node3D)?.Quaternion ?? Quaternion.Identity);
                        break;
                    case Animation.TrackType.Scale3D:
                        rest.ScaleTrackInsertKey(track, 0, bone >= 0 ? skeletonNode!.GetBoneRest(bone).Basis.Scale : (target as Node3D)?.Scale ?? Vector3.One);
                        break;
                    case Animation.TrackType.BlendShape:
                        rest.BlendShapeTrackInsertKey(track, 0, 0);
                        break;
                    default:
                        rest.RemoveTrack(track);
                        break;
                }
            }
        }

        return rest;
    }

    /// <summary>What one conversion shares: the file (for its images), the parsed state, and the textures made so far.</summary>
    private sealed class Context(byte[] glb, GltfState state, ConvertedModel model, HeldCollections collections) : IDisposable
    {
        private readonly Godot.Collections.Array<Material> _materials = collections.Hold(state.GetMaterials());
        private readonly Dictionary<int, Texture2D?> _images = [];
        private readonly List<IDisposable> _read = [];
        private bool _disposed;

        /// <summary>Holds every array read from the file, until the conversion ends.</summary>
        public HeldCollections Collections => collections;

        /// <summary>A wrapper to dispose when the conversion ends (never one the model keeps).</summary>
        public T Track<T>(T wrapper) where T : IDisposable
        {
            _read.Add(wrapper);
            return wrapper;
        }

        public void Dispose()
        {
            if (_disposed)
            {
                return;
            }

            _disposed = true;
            foreach (var material in _materials)
            {
                material?.Dispose();
            }

            foreach (var wrapper in _read)
            {
                wrapper.Dispose();
            }

            _read.Clear();
        }

        // Read only for a model with textures or clips: most (every built-in box) have neither, and the JSON parse costs start-up.
        private readonly bool _textured = collections.Hold(state.GetTextures()).Count > 0;
        private GlbFile? _file;

        private GlbFile? File => _file ??= GlbFile.TryRead(glb, out var read, out _) ? read : null;

        public ModelParts? ReadParts() => File is { } file ? ModelParts.Read(file) : null;

        /// <summary>
        /// A node's place in the model at rest, or with <paramref name="shown"/> with the parts hidden at rest at the size a
        /// clip shows them.
        /// </summary>
        public Transform3D Placement(Godot.Collections.Array<GltfNode> nodes, int index, ModelParts? shown = null)
        {
            var transform = Transform3D.Identity;
            for (var i = index; i >= 0 && i < nodes.Count;)
            {
                var node = Track(nodes[i]);
                var place = shown?.ShownScale(i) is { } scale
                    ? new Transform3D(new Basis(node.Rotation).ScaledLocal(new Vector3(scale.X, scale.Y, scale.Z)), node.Position)
                    : node.Xform;
                transform = i == index ? place : place * transform;
                i = node.Parent;
            }

            return transform;
        }

        /// <param name="toRoot">Where its vertices go in the merged mesh.</param>
        /// <param name="rest">Where they are at rest: elsewhere for a part hidden then.</param>
        /// <param name="part">Its moving part's number, for the face code; 0 for none.</param>
        public void AddMesh(MeshData data, ImporterMesh mesh, Godot.Collections.Array<Material> instanceMaterials, Transform3D toRoot, Transform3D rest, int part, bool withSkin)
        {
            for (var surface = 0; surface < mesh.GetSurfaceCount(); surface++)
            {
                if (mesh.GetSurfacePrimitiveType(surface) != Godot.Mesh.PrimitiveType.Triangles)
                {
                    continue;
                }

                var material = mesh.GetSurfaceMaterial(surface) ?? (surface < instanceMaterials.Count ? instanceMaterials[surface] : null);
                Godot.Collections.Array[]? shapes = null;
                if (withSkin && mesh.GetBlendShapeCount() > 0)
                {
                    shapes = new Godot.Collections.Array[mesh.GetBlendShapeCount()];
                    for (var b = 0; b < shapes.Length; b++)
                    {
                        shapes[b] = collections.Hold(mesh.GetSurfaceBlendShapeArrays(surface, b));
                    }
                }

                AddSurface(data, toRoot, rest, part, collections.Hold(mesh.GetSurfaceArrays(surface)), material, withSkin, shapes);
            }
        }

        private void AddSurface(MeshData data, Transform3D toRoot, Transform3D rest, int part, Godot.Collections.Array arrays, Material? material, bool withSkin, Godot.Collections.Array[]? shapes)
        {
            var positions = arrays[(int)Godot.Mesh.ArrayType.Vertex].AsVector3Array();
            var normals = arrays[(int)Godot.Mesh.ArrayType.Normal].AsVector3Array();
            var uvs = arrays[(int)Godot.Mesh.ArrayType.TexUV].AsVector2Array();
            var colours = arrays[(int)Godot.Mesh.ArrayType.Color].AsColorArray();
            var indices = arrays[(int)Godot.Mesh.ArrayType.Index].AsInt32Array();
            var slot = MediaSlots.OfMaterial(material?.ResourceName);
            var (colour, roughness) = material is BaseMaterial3D standard
                ? (standard.AlbedoColor.SrgbToLinear(), standard.Roughness)
                : (Colors.White, 0.5f);

            var tex = AuthoredIndex(TextureOf(material), material?.ResourceName);
            if (MediaSlots.IsVideoMaterial(material?.ResourceName))
            {
                if (tex >= 0 && (model.VideoTexture < 0 || model.VideoTexture == tex))
                {
                    model.VideoTexture = tex;
                    tex = ItemTemplate.CardVideoIndex;
                }
                else if (model.VideoTexture < 0 && !model.Warnings.Contains(NoVideoTexture))
                {
                    model.Warnings.Add(NoVideoTexture);
                }
            }

            var aspect = 0f;
            if (slot >= 0)
            {
                aspect = AspectOf(material, positions, normals, toRoot);
                if (model.SlotAspects[slot] == 0)
                {
                    model.SlotAspects[slot] = aspect;
                }
            }

            // glTF's BLEND, which Godot's import makes one of these, is see-through, its opacity the base colour's alpha
            // (times its texture's). A slot shows its art opaque whatever its material says.
            var clear = slot < 0 && material is BaseMaterial3D
            {
                Transparency: BaseMaterial3D.TransparencyEnum.Alpha or BaseMaterial3D.TransparencyEnum.AlphaDepthPrePass,
            };
            model.HasClear |= clear;
            var code = clear ? new Vector2(ClearCode + tex + 1, colour.A) : new Vector2((slot + 1) * 8 + tex + 1, aspect);
            code.X += part * PartCode;
            var first = data.Vertices.Count;
            for (var v = 0; v < positions.Length; v++)
            {
                data.Vertices.Add(toRoot * positions[v]);
                data.Include(rest * positions[v]);
                data.Normals.Add(normals.Length > v ? (toRoot.Basis * normals[v]).Normalized() : Vector3.Up);
                data.Uvs.Add(uvs.Length > v ? uvs[v] : Vector2.Zero);
                var tint = colours.Length > v ? colour * colours[v] : colour;
                // The mesh keeps 8 bits a channel, too coarse for a dark linear colour: its square root, which the shader squares.
                data.Colours.Add(new Color(Mathf.Sqrt(tint.R), Mathf.Sqrt(tint.G), Mathf.Sqrt(tint.B), roughness));
                data.Codes.Add(code);
            }

            if (indices.Length == 0)
            {
                for (var v = 0; v < positions.Length; v++)
                {
                    data.Indices.Add(first + v);
                }
            }
            else
            {
                foreach (var index in indices)
                {
                    data.Indices.Add(first + index);
                }
            }

            if (withSkin)
            {
                data.AddSkin(arrays, positions.Length);
                data.AddShapes(shapes, positions.Length);
            }
        }

        /// <summary>The material's base colour image, decoded from the file with mipmaps (once per image).</summary>
        private Texture2D? TextureOf(Material? material)
        {
            var index = material is null || !_textured ? -1 : _materials.IndexOf(material);
            if (index < 0 || File is not { } file)
            {
                return null;
            }

            var image = ModelInspector.BaseColourImage(file, index);
            if (image < 0)
            {
                return null;
            }

            if (_images.TryGetValue(image, out var known))
            {
                return known;
            }

            using var picture = ReadImage(file, image, out var error);
            var texture = picture is null ? null : ImageTexture.CreateFromImage(picture);
            if (texture is null)
            {
                model.Warnings.Add($"image {image} couldn't be read ({error}), so its material shows its colour");
            }

            _images[image] = texture;
            return texture;
        }

        /// <summary>The authored texture's index (shared by materials using the same texture), or -1.</summary>
        private int AuthoredIndex(Texture2D? texture, string? material)
        {
            if (texture is null)
            {
                return -1;
            }

            for (var i = 0; i < model.Authored.Length; i++)
            {
                if (model.Authored[i] == texture)
                {
                    return i;
                }

                if (model.Authored[i] is null)
                {
                    model.Authored[i] = texture;
                    return i;
                }
            }

            model.Warnings.Add($"the material '{material}' has a texture, but only {ItemTemplate.MaxAuthoredTextures} textures are supported, so it shows its base colour");
            return -1;
        }
    }

    /// <summary>
    /// One of a file's images as its texture has it, with mipmaps: its compressed copy where it has one (an export's
    /// console theme, <see cref="CompressedTextures"/>), else decoded, at most <see cref="MaxTextureSide"/>. Null, with a
    /// reason, if it can't be read. Any thread but the main one.
    /// </summary>
    private static Image? ReadImage(GlbFile file, int index, out string? error)
    {
        var length = CompressedTextures.DdsLength(file, index);
        if (length == 0)
        {
            return DecodeImage(file, index, out error);
        }

        var buffer = ArrayPool<byte>.Shared.Rent(length);
        try
        {
            var dds = buffer.AsSpan(0, length);
            var image = new Image();
            if (CompressedTextures.TryRead(file, index, dds) && image.LoadDdsFromBuffer(dds) == Error.Ok)
            {
                error = null;
                return image;
            }

            image.Dispose();
            error = "its compressed copy is damaged";
            return null;
        }
        finally
        {
            ArrayPool<byte>.Shared.Return(buffer);
        }
    }

    /// <summary>An image decoded from its PNG or JPEG, at most <see cref="MaxTextureSide"/>, with mipmaps (the export compresses these).</summary>
    public static Image? DecodeImage(GlbFile file, int index, out string? error)
    {
        var bytes = ModelInspector.ImageBytes(file, index).Span;
        var image = new Image();
        var png = bytes.Length > 4 && bytes[0] == 0x89 && bytes[1] == (byte)'P';
        var loaded = png ? image.LoadPngFromBuffer(bytes) : image.LoadJpgFromBuffer(bytes);
        if (loaded != Error.Ok || image.IsEmpty())
        {
            image.Dispose();
            error = loaded.ToString();
            return null;
        }

        CapSize(image);
        image.GenerateMipmaps();
        error = null;
        return image;
    }

    /// <summary>
    /// Scales an image down to at most <see cref="MaxTextureSide"/> on its longer side, keeping its aspect
    /// (2026-10-08). Uncompressed on the GPU, as all but the console theme's are (an export can't compress at run time), a 2048² one
    /// costs 21 MB with its mips and a 1024² one 5 MB; a model is drawn no taller than 1080p, and at most two thirds
    /// of that in a system's details, so the larger image added memory, not detail.
    /// </summary>
    private static void CapSize(Image image)
    {
        // Halving averages 2×2 blocks, which is fast; Lanczos (several times slower on a 2048² image, and on the
        // boot path) only takes what's left, from the smaller image.
        while (Math.Max(image.GetWidth(), image.GetHeight()) >= MaxTextureSide * 2)
        {
            image.ShrinkX2();
        }

        var width = image.GetWidth();
        var height = image.GetHeight();
        var longer = Math.Max(width, height);
        if (longer <= MaxTextureSide)
        {
            return;
        }

        var scale = (double)MaxTextureSide / longer;
        image.Resize(
            Math.Max(1, (int)Math.Round(width * scale)),
            Math.Max(1, (int)Math.Round(height * scale)),
            Image.Interpolation.Lanczos);
    }

    /// <summary><c>extras.aspect</c> if the material has it, else the slot mesh's bounds across its facing (A7).</summary>
    private static float AspectOf(Material? material, Vector3[] positions, Vector3[] normals, Transform3D toRoot)
    {
        if (material is not null && material.HasMeta("extras"))
        {
            using var collections = new HeldCollections();
            var extras = collections.Hold(material.GetMeta("extras").AsGodotDictionary());
            if (extras.TryGetValue("aspect", out var value) && value.AsSingle() > 0)
            {
                return value.AsSingle();
            }
        }

        var box = new Aabb(positions.Length > 0 ? toRoot * positions[0] : Vector3.Zero, Vector3.Zero);
        var facing = Vector3.Zero;
        for (var i = 0; i < positions.Length; i++)
        {
            box = box.Expand(toRoot * positions[i]);
            if (i < normals.Length)
            {
                facing += toRoot.Basis * normals[i];
            }
        }

        // Height is along Y; width is whichever horizontal axis the face doesn't point along.
        var width = Mathf.Abs(facing.X) > Mathf.Abs(facing.Z) ? box.Size.Z : box.Size.X;
        return box.Size.Y > 0 ? width / box.Size.Y : 1;
    }
}

/// <summary>A mesh's vertices in the item shader's format, gathered surface by surface, then built as one surface.</summary>
public sealed class MeshData
{
    internal readonly List<Vector3> Vertices = [];
    internal readonly List<Vector3> Normals = [];
    internal readonly List<Vector2> Uvs = [];
    internal readonly List<Vector2> Codes = [];
    internal readonly List<Color> Colours = [];
    internal readonly List<int> Indices = [];
    private List<int>? _bones;
    private List<float>? _weights;
    private int _influences;
    private List<Vector3>[]? _shapeVertices;
    private List<Vector3>[]? _shapeNormals;

    private Aabb? _rest;

    /// <summary>The box round its vertices at rest (<see cref="Include"/>).</summary>
    public Aabb Rest => _rest ?? default;

    /// <summary>Counts where a vertex is at rest in <see cref="Rest"/>: not where it is in the mesh, for a part hidden then.</summary>
    internal void Include(Vector3 vertex) => _rest = (_rest ?? new Aabb(vertex, Vector3.Zero)).Expand(vertex);

    /// <summary>Bones and weights, 4 or 8 a vertex; a surface without them gets bone 0 at weight 0.</summary>
    internal void AddSkin(Godot.Collections.Array arrays, int count)
    {
        var bones = arrays[(int)Mesh.ArrayType.Bones].AsInt32Array();
        var weights = arrays[(int)Mesh.ArrayType.Weights].AsFloat32Array();
        if (bones.Length == 0 && _bones is null)
        {
            return;
        }

        var influences = count > 0 && bones.Length > 0 ? bones.Length / count : _influences;
        if (_bones is null)
        {
            _influences = influences;
            _bones = [];
            _weights = [];
            for (var i = 0; i < (Vertices.Count - count) * _influences; i++)
            {
                _bones.Add(0);
                _weights!.Add(0);
            }
        }

        for (var i = 0; i < count * _influences; i++)
        {
            _bones.Add(i < bones.Length ? bones[i] : 0);
            _weights!.Add(i < weights.Length ? weights[i] : 0);
        }
    }

    internal void AddShapes(Godot.Collections.Array[]? shapes, int count)
    {
        if (shapes is null)
        {
            return;
        }

        if (_shapeVertices is null)
        {
            _shapeVertices = new List<Vector3>[shapes.Length];
            _shapeNormals = new List<Vector3>[shapes.Length];
            for (var b = 0; b < shapes.Length; b++)
            {
                _shapeVertices[b] = [];
                _shapeNormals[b] = [];
            }
        }

        for (var b = 0; b < Math.Min(shapes.Length, _shapeVertices.Length); b++)
        {
            var vertices = shapes[b][(int)Mesh.ArrayType.Vertex].AsVector3Array();
            var normals = shapes[b][(int)Mesh.ArrayType.Normal].AsVector3Array();
            for (var v = 0; v < count; v++)
            {
                _shapeVertices[b].Add(v < vertices.Length ? vertices[v] : Vector3.Zero);
                _shapeNormals![b].Add(v < normals.Length ? normals[v] : Vector3.Up);
            }
        }
    }

    private string _name = string.Empty;
    private Transform3D _fit = Transform3D.Identity;
    private string[]? _shapeNames;
    private Mesh.BlendShapeMode _shapeMode;

    /// <summary>Worker: what <see cref="Build"/> needs from the source, read before its wrappers are disposed.</summary>
    /// <param name="shapesFrom">The source mesh, for its blend shape names and mode.</param>
    public void Prepare(string name, Transform3D fit, ImporterMesh? shapesFrom)
    {
        _name = name;
        _fit = fit;
        if (_shapeVertices is not null && shapesFrom is not null)
        {
            _shapeMode = shapesFrom.GetBlendShapeMode();
            _shapeNames = new string[_shapeVertices.Length];
            for (var b = 0; b < _shapeNames.Length; b++)
            {
                _shapeNames[b] = shapesFrom.GetBlendShapeName(b);
            }
        }
    }

    /// <summary>Any thread: the mesh, with the prepared fit applied to its vertices.</summary>
    public ArrayMesh? Build()
    {
        if (Vertices.Count == 0)
        {
            return null;
        }

        var name = _name;
        var fit = _fit;
        var vertices = new Vector3[Vertices.Count];
        var normals = new Vector3[Normals.Count];
        for (var i = 0; i < vertices.Length; i++)
        {
            vertices[i] = fit * Vertices[i];
            normals[i] = (fit.Basis * Normals[i]).Normalized();
        }

        // Copied into the mesh, so let go of at the end rather than whenever the GC finalises them.
        using var collections = new HeldCollections();
        var arrays = collections.Hold(new Godot.Collections.Array());
        arrays.Resize((int)Mesh.ArrayType.Max);
        arrays[(int)Mesh.ArrayType.Vertex] = vertices;
        arrays[(int)Mesh.ArrayType.Normal] = normals;
        arrays[(int)Mesh.ArrayType.TexUV] = Uvs.ToArray();
        arrays[(int)Mesh.ArrayType.TexUV2] = Codes.ToArray();
        arrays[(int)Mesh.ArrayType.Color] = Colours.ToArray();
        arrays[(int)Mesh.ArrayType.Index] = Indices.ToArray();
        var flags = (Mesh.ArrayFormat)0;
        if (_bones is not null)
        {
            arrays[(int)Mesh.ArrayType.Bones] = _bones.ToArray();
            arrays[(int)Mesh.ArrayType.Weights] = _weights!.ToArray();
            if (_influences == 8)
            {
                flags |= Mesh.ArrayFormat.FlagUse8BoneWeights;
            }
        }

        var mesh = new ArrayMesh { ResourceName = name };

        // Never null to AddSurfaceFromArrays: Godot's wrapper would make empty ones that nothing holds during the call, so
        // a collection then frees them while the engine reads them, a rare crash at start-up (A7 Runtime handling).
        var blendShapes = collections.Hold(new Godot.Collections.Array<Godot.Collections.Array>());
        var lods = collections.Hold(new Godot.Collections.Dictionary());
        if (_shapeVertices is not null && _shapeNames is not null)
        {
            mesh.BlendShapeMode = _shapeMode;
            for (var b = 0; b < _shapeVertices.Length; b++)
            {
                mesh.AddBlendShape(_shapeNames[b]);
                var shape = collections.Hold(new Godot.Collections.Array());
                shape.Resize((int)Mesh.ArrayType.Max);
                shape[(int)Mesh.ArrayType.Vertex] = _shapeVertices[b].ToArray();
                shape[(int)Mesh.ArrayType.Normal] = _shapeNormals![b].ToArray();
                blendShapes.Add(shape);
            }
        }

        mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays, blendShapes, lods, flags);
        return mesh;
    }
}
