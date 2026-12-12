using System;
using System.Collections.Generic;
using Godot;

namespace Launcher.App.Tools;

/// <summary>
/// One node's mesh, its surfaces by material, in millimetres in the model's space until <see cref="Instance"/>
/// scales it. Triangles are wound to face the way given and stored reversed, as Godot's front faces wind clockwise.
/// </summary>
public sealed class ModelPart(float scale)
{
    private readonly Dictionary<string, Surface> _surfaces = new(StringComparer.Ordinal);
    private readonly List<string> _order = [];

    public int Triangles { get; private set; }

    /// <summary>A point of the plane at depth <paramref name="z"/>.</summary>
    public static Vector3 At(Vector2 p, float z) => new(p.X, p.Y, z);

    public static Vector3 At(float x, float y, float z) => new(x, y, z);

    /// <summary>The point at <paramref name="angle"/> (counter-clockwise from +x, seen from the front) round a circle.</summary>
    public static Vector2 Around(Vector2 centre, float angle, float radius) =>
        new(centre.X + MathF.Cos(angle) * radius, centre.Y + MathF.Sin(angle) * radius);

    /// <summary>Outward from a circle's middle, halfway between two angles.</summary>
    public static Vector3 Outward(float a, float b) => new(MathF.Cos((a + b) / 2), MathF.Sin((a + b) / 2), 0);

    /// <summary>A media slot's material (A7): white, and its face's aspect ratio in its extras, so a loader needn't measure the slot mesh.</summary>
    public static StandardMaterial3D Slot(string name, float aspect, Texture2D? texture, float roughness)
    {
        var material = new StandardMaterial3D { ResourceName = name, AlbedoColor = Colors.White, Roughness = roughness, AlbedoTexture = texture, Metallic = 0 };
        material.SetMeta("extras", new Godot.Collections.Dictionary { ["aspect"] = aspect });
        return material;
    }

    /// <summary>
    /// A box's sides from <paramref name="min"/> to <paramref name="max"/>, chamfered round its front by
    /// <paramref name="front"/> and round its back by <paramref name="back"/>: its top, bottom and opening walls (and
    /// its hinge wall, with <paramref name="hinge"/>) and the chamfers. Its front and back faces, inside the chamfers,
    /// are the caller's. All of plain case, or of <paramref name="material"/>.
    /// </summary>
    public void Slab(Vector3 min, Vector3 max, float front, float back, bool hinge, Vector2 wall, Vector2 frontChamfer, Vector2 backChamfer, string material = "case")
    {
        var (z0, z1) = (min.Z + back, max.Z - front);
        Wall(new Vector2(max.X, min.Y), new Vector2(max.X, max.Y), z0, z1, Vector3.Right, wall, material);
        Wall(new Vector2(max.X, max.Y), new Vector2(min.X, max.Y), z0, z1, Vector3.Up, wall, material);
        Wall(new Vector2(min.X, min.Y), new Vector2(max.X, min.Y), z0, z1, Vector3.Down, wall, material);
        if (hinge)
        {
            Wall(new Vector2(min.X, max.Y), new Vector2(min.X, min.Y), z0, z1, Vector3.Left, wall, material);
        }

        Chamfers(min, max, max.Z, front, 1, frontChamfer, material);
        Chamfers(min, max, min.Z, back, -1, backChamfer, material);
    }

    /// <summary>
    /// A flat face with a slot's art on it: the art's rectangle where it falls on the face, its UVs across the whole
    /// rectangle, and round it the rest of the face, plain case of <paramref name="surround"/>. A point of the face's
    /// own plane is <paramref name="origin"/> plus its x along <paramref name="across"/> and its y up the model.
    /// </summary>
    public void Panel(string slot, Rect2 face, Rect2 art, Vector3 origin, Vector3 across, Vector3 facing, Vector2 surround)
    {
        var (s0, s1, t0, t1) = (face.Position.X, face.End.X, face.Position.Y, face.End.Y);
        var (a0, a1) = (Math.Clamp(art.Position.X, s0, s1), Math.Clamp(art.End.X, s0, s1));
        var (b0, b1) = (Math.Clamp(art.Position.Y, t0, t1), Math.Clamp(art.End.Y, t0, t1));
        // Clamped: the corners are inside the art's rectangle, but rebuilt from the model's space by a few ulps.
        Quad(slot, [Point(a0, b0), Point(a1, b0), Point(a1, b1), Point(a0, b1)], facing, p =>
        {
            var (x, y) = ((p - origin).Dot(across), p.Y);
            return new Vector2(Math.Clamp((x - art.Position.X) / art.Size.X, 0, 1), Math.Clamp((art.End.Y - y) / art.Size.Y, 0, 1));
        });

        foreach (var (x0, x1, y0, y1) in (ReadOnlySpan<(float, float, float, float)>)[(s0, a0, t0, t1), (a1, s1, t0, t1), (a0, a1, t0, b0), (a0, a1, b1, t1)])
        {
            if (x1 - x0 > 0.01f && y1 - y0 > 0.01f)
            {
                Quad([Point(x0, y0), Point(x1, y0), Point(x1, y1), Point(x0, y1)], facing, surround);
            }
        }

        Vector3 Point(float x, float y) => origin + across * x + new Vector3(0, y, 0);
    }

    /// <summary>A flat quad of plain case (or <paramref name="material"/>), its corners in order round it.</summary>
    public void Quad(ReadOnlySpan<Vector3> corners, Vector3 facing, Vector2 uv, string material = "case") => Quad(material, corners, facing, _ => uv);

    /// <summary>A flat quad of a material, its corners in order round it, each corner's UV from its position.</summary>
    public void Quad(string material, ReadOnlySpan<Vector3> corners, Vector3 facing, Func<Vector3, Vector2> uv)
    {
        var surface = SurfaceFor(material);
        var first = surface.Vertices.Count;
        foreach (var p in corners)
        {
            surface.Add(p, facing, uv(p));
        }

        Triangle(surface, first, first + 1, first + 2, facing);
        Triangle(surface, first, first + 2, first + 3, facing);
    }

    /// <summary>A flat rectangle of plain case (or <paramref name="material"/>) at <paramref name="z"/>, from <paramref name="min"/> to <paramref name="max"/>.</summary>
    public void Rectangle(Vector2 min, Vector2 max, float z, Vector3 facing, Vector2 uv, string material = "case") =>
        Quad([At(min, z), At(new Vector2(max.X, min.Y), z), At(max, z), At(new Vector2(min.X, max.Y), z)], facing, uv, material);

    /// <summary>An upright quad of plain case (or <paramref name="material"/>) from <paramref name="a"/> to <paramref name="b"/>, between two depths.</summary>
    public void Wall(Vector2 a, Vector2 b, float bottom, float top, Vector3 facing, Vector2 uv, string material = "case") =>
        Quad([At(a, bottom), At(b, bottom), At(b, top), At(a, top)], facing, uv, material);

    /// <summary>A flat circle of plain case facing the front: a fan of <paramref name="segments"/> triangles.</summary>
    public void Circle(Vector2 centre, float radius, float z, int segments, Vector2 uv)
    {
        for (var i = 0; i < segments; i++)
        {
            var (a, b) = (Mathf.Tau * i / segments, Mathf.Tau * (i + 1) / segments);
            Fan(At(centre, z), At(Around(centre, a, radius), z), At(Around(centre, b, radius), z), Vector3.Back, uv);
        }
    }

    /// <summary>One flat triangle of plain case.</summary>
    public void Fan(Vector3 a, Vector3 b, Vector3 c, Vector3 facing, Vector2 uv)
    {
        var surface = SurfaceFor("case");
        var first = surface.Vertices.Count;
        surface.Add(a, facing, uv);
        surface.Add(b, facing, uv);
        surface.Add(c, facing, uv);
        Triangle(surface, first, first + 1, first + 2, facing);
    }

    /// <summary>An axis-aligned box of plain case, all six faces.</summary>
    public void Cuboid(Vector3 min, Vector3 max, Vector2 uv)
    {
        Vector3 P(float x, float y, float z) => new(x == 0 ? min.X : max.X, y == 0 ? min.Y : max.Y, z == 0 ? min.Z : max.Z);
        Quad([P(0, 0, 1), P(1, 0, 1), P(1, 1, 1), P(0, 1, 1)], Vector3.Back, uv);
        Quad([P(0, 0, 0), P(1, 0, 0), P(1, 1, 0), P(0, 1, 0)], Vector3.Forward, uv);
        Quad([P(0, 0, 0), P(0, 1, 0), P(0, 1, 1), P(0, 0, 1)], Vector3.Left, uv);
        Quad([P(1, 0, 0), P(1, 1, 0), P(1, 1, 1), P(1, 0, 1)], Vector3.Right, uv);
        Quad([P(0, 1, 0), P(1, 1, 0), P(1, 1, 1), P(0, 1, 1)], Vector3.Up, uv);
        Quad([P(0, 0, 0), P(1, 0, 0), P(1, 0, 1), P(0, 0, 1)], Vector3.Down, uv);
    }

    /// <summary>
    /// The tray's deck: the rectangle from <paramref name="min"/> to <paramref name="max"/> at <paramref name="top"/>,
    /// with the round well cut out of it, and the well's wall down to <paramref name="floor"/>. Rays from the well's
    /// middle, through the rectangle's corners as well, pair each point of the well's rim with one of the edge.
    /// </summary>
    public void Deck(Vector2 min, Vector2 max, Vector2 centre, float radius, int segments, float floor, float top, Vector2 uv)
    {
        var angles = new List<float>();
        for (var i = 0; i < segments; i++)
        {
            angles.Add(Mathf.Tau * i / segments);
        }

        foreach (var corner in (ReadOnlySpan<Vector2>)[min, new(max.X, min.Y), max, new(min.X, max.Y)])
        {
            angles.Add(Mathf.PosMod(MathF.Atan2(corner.Y - centre.Y, corner.X - centre.X), Mathf.Tau));
        }

        angles.Sort();
        for (var i = 0; i < angles.Count; i++)
        {
            var (a, b) = (angles[i], i + 1 < angles.Count ? angles[i + 1] : angles[0] + Mathf.Tau);
            var (rimA, rimB) = (Around(centre, a, radius), Around(centre, b, radius));
            var (edgeA, edgeB) = (OnEdge(centre, a, min, max), OnEdge(centre, b, min, max));
            Quad([At(rimA, top), At(edgeA, top), At(edgeB, top), At(rimB, top)], Vector3.Back, uv);
            Quad([At(rimA, top), At(rimB, top), At(rimB, floor), At(rimA, floor)], -Outward(a, b), uv);
        }
    }

    /// <summary>
    /// Ribs along the strip from <paramref name="y0"/> to <paramref name="y1"/>: a sawtooth across it, from
    /// <paramref name="x0"/> to <paramref name="x1"/>, <paramref name="count"/> ridges <paramref name="height"/> over
    /// <paramref name="top"/>.
    /// </summary>
    public void Ribs(float x0, float x1, float y0, float y1, float top, int count, float height, Vector2 uv)
    {
        var pitch = (x1 - x0) / count;
        var up = new Vector3(-height, 0, pitch / 2).Normalized();
        var down = new Vector3(height, 0, pitch / 2).Normalized();
        for (var k = 0; k < count; k++)
        {
            var (a, m, b) = (x0 + k * pitch, x0 + (k + 0.5f) * pitch, x0 + (k + 1) * pitch);
            Quad([new(a, y0, top), new(m, y0, top + height), new(m, y1, top + height), new(a, y1, top)], up, uv);
            Quad([new(m, y0, top + height), new(b, y0, top), new(b, y1, top), new(m, y1, top + height)], down, uv);
        }
    }

    /// <summary>
    /// A half-moon tab standing out of the lid's inside, from <paramref name="from"/> to <paramref name="to"/>, its
    /// flat side along the lid's wall at <paramref name="edge"/> and its curve towards <paramref name="inward"/>.
    /// </summary>
    public void HalfMoon(Vector2 edge, Vector2 inward, float radius, float from, float to, int segments, Vector2 uv)
    {
        var facing = to < from ? Vector3.Forward : Vector3.Back;
        var along = new Vector2(-inward.Y, inward.X);
        for (var i = 0; i < segments; i++)
        {
            var (a, b) = (MathF.PI * (i / (float)segments - 0.5f), MathF.PI * ((i + 1) / (float)segments - 0.5f));
            var pa = edge + (inward * MathF.Cos(a) + along * MathF.Sin(a)) * radius;
            var pb = edge + (inward * MathF.Cos(b) + along * MathF.Sin(b)) * radius;
            var normal = inward * MathF.Cos((a + b) / 2) + along * MathF.Sin((a + b) / 2);
            Fan(At(edge, to), At(pa, to), At(pb, to), facing, uv);
            Quad([At(pa, from), At(pb, from), At(pb, to), At(pa, to)], new Vector3(normal.X, normal.Y, 0), uv);
        }
    }

    public MeshInstance3D Instance(string name, Dictionary<string, Material> materials, Vector3 offset)
    {
        var mesh = new ArrayMesh();
        foreach (var material in _order)
        {
            var surface = _surfaces[material];
            var arrays = new Godot.Collections.Array();
            arrays.Resize((int)Mesh.ArrayType.Max);
            arrays[(int)Mesh.ArrayType.Vertex] = surface.Vertices.ConvertAll(v => v * scale).ToArray();
            arrays[(int)Mesh.ArrayType.Normal] = surface.Normals.ToArray();
            arrays[(int)Mesh.ArrayType.TexUV] = surface.Uvs.ToArray();
            arrays[(int)Mesh.ArrayType.Index] = surface.Indices.ToArray();
            mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
            mesh.SurfaceSetMaterial(mesh.GetSurfaceCount() - 1, materials[material]);
            mesh.SurfaceSetName(mesh.GetSurfaceCount() - 1, material);
        }

        return new MeshInstance3D { Name = name, Mesh = mesh, Position = offset * scale };
    }

    /// <summary>
    /// The four chamfers round a box's face at <paramref name="z"/>, each from the face's edge, inset by
    /// <paramref name="size"/>, out to the walls, <paramref name="size"/> back from it; the face looks
    /// <paramref name="facing"/> (+1 the front, -1 the back).
    /// </summary>
    private void Chamfers(Vector3 min, Vector3 max, float z, float size, float facing, Vector2 uv, string material)
    {
        if (size <= 0)
        {
            return;
        }

        var w = z - facing * size;
        var (i0, i1, j0, j1) = (min.X + size, max.X - size, min.Y + size, max.Y - size);
        Quad([At(min.X, min.Y, w), At(max.X, min.Y, w), At(i1, j0, z), At(i0, j0, z)], new Vector3(0, -1, facing).Normalized(), uv, material);
        Quad([At(max.X, min.Y, w), At(max.X, max.Y, w), At(i1, j1, z), At(i1, j0, z)], new Vector3(1, 0, facing).Normalized(), uv, material);
        Quad([At(max.X, max.Y, w), At(min.X, max.Y, w), At(i0, j1, z), At(i1, j1, z)], new Vector3(0, 1, facing).Normalized(), uv, material);
        Quad([At(min.X, max.Y, w), At(min.X, min.Y, w), At(i0, j0, z), At(i0, j1, z)], new Vector3(-1, 0, facing).Normalized(), uv, material);
    }

    /// <summary>Where the ray from <paramref name="centre"/> at <paramref name="angle"/> leaves the rectangle.</summary>
    private static Vector2 OnEdge(Vector2 centre, float angle, Vector2 min, Vector2 max)
    {
        var d = new Vector2(MathF.Cos(angle), MathF.Sin(angle));
        var tx = d.X > 1e-6f ? (max.X - centre.X) / d.X : d.X < -1e-6f ? (min.X - centre.X) / d.X : float.MaxValue;
        var ty = d.Y > 1e-6f ? (max.Y - centre.Y) / d.Y : d.Y < -1e-6f ? (min.Y - centre.Y) / d.Y : float.MaxValue;
        return centre + d * MathF.Min(tx, ty);
    }

    private void Triangle(Surface surface, int a, int b, int c, Vector3 facing)
    {
        var normal = (surface.Vertices[b] - surface.Vertices[a]).Cross(surface.Vertices[c] - surface.Vertices[a]);
        if (normal.Dot(facing) < 0)
        {
            (b, c) = (c, b);
        }

        surface.Indices.Add(a);
        surface.Indices.Add(c);
        surface.Indices.Add(b);
        Triangles++;
    }

    private Surface SurfaceFor(string material)
    {
        if (!_surfaces.TryGetValue(material, out var surface))
        {
            surface = new Surface();
            _surfaces[material] = surface;
            _order.Add(material);
        }

        return surface;
    }

    private sealed class Surface
    {
        public List<Vector3> Vertices { get; } = [];

        public List<Vector3> Normals { get; } = [];

        public List<Vector2> Uvs { get; } = [];

        public List<int> Indices { get; } = [];

        public void Add(Vector3 position, Vector3 normal, Vector2 uv)
        {
            Vertices.Add(position);
            Normals.Add(normal);
            Uvs.Add(uv);
        }
    }
}
