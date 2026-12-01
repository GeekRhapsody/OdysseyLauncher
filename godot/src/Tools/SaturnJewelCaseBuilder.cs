using System;
using System.Collections.Generic;
using Godot;

namespace Launcher.App.Tools;

/// <summary>
/// Saturn (JP)'s game template, <c>saturn_jewel_case</c> (A7): the CD jewel case sized by ScreenScraper's Japanese art,
/// built as a real one is. The base (a <see cref="BoxBuilder"/> box: the back, and the spine on its side wall, as a tray
/// card's spine is) holds the black tray: a ribbed strip down the hinge side, which shows through the clear lid, a flat
/// deck round a round disc well, and the toothed hub that grips the disc. The lid is the booklet (the cover; inside, its
/// last page, held by four half-moon tabs) on two hinge arms over the strip, pivoting at the spine edge. The disc's face
/// is the <c>label</c> slot; a Saturn disc's data side is black. Clear plastic isn't drawn (alpha isn't honoured, A7):
/// only its edges are, as the case's dark shell.
/// <para>
/// Its <c>launch</c> clip swings the lid open on its hinge, then lifts the disc off the hub by its far edge and brings it
/// out towards the camera. No <c>idle</c> or <c>focused</c> clip, so the grid batches every case but the one launching.
/// Each part's mesh is in the model's own space and its node's rest transform is the identity (a pivot node at the
/// hinge or the disc's middle, its child moved back by as much), so the rest pose's bounds are the meshes'.
/// </para>
/// </summary>
public static class SaturnJewelCaseBuilder
{
    // Millimetres, x across from the case's middle (the spine at -x), y up from its bottom, z out of the front from the
    // middle of the depth. The faces are the art's (a 680 x 680 front, a 792 x 680 back, a 37 x 680 spine): the cover is
    // 123.4 square right of a 21.12 mm strip, the back 143.72 x 123.4, and the spine the base's wall, 6.71 x 123.4. The
    // lid makes the case a real one's 10.4 deep.
    private const float Width = 145.32f;
    private const float Height = 125;
    private const float Depth = 10.4f;
    private const float BaseDepth = 8.31f;
    private const float Strip = 21.12f;
    private const float Bevel = 0.8f;

    /// <summary>The front of the base, where the tray is and the lid closes on it.</summary>
    private const float Seam = BaseDepth - Depth / 2;

    private const float Left = -Width / 2;
    private const float Right = Width / 2;

    /// <summary>The booklet's (the lid's) left edge: its art inside the bevels is the cover's 123.4 mm.</summary>
    private const float LidLeft = Left + Strip - Bevel;

    // The tray: its deck 0.6 mm above the base's front, inset under the lid's bevels; the strip's ribs; the disc well,
    // a CD's 120 mm and a little; the hub, whose teeth reach through the disc's 15 mm hole.
    private const float TrayInset = 1.6f;
    private const float Deck = 0.6f;
    // Shallow, so the ribs, a pixel or so wide in the grid, shade softly instead of glinting as the case moves.
    private const float RibHeight = 0.12f;
    private const int Ribs = 40;
    private const float WellRadius = 60.4f;
    private const float HubOuter = 7.3f;
    private const float HubInner = 3.6f;
    private const float ToothTop = 1.75f;
    private const float GapTop = 0.9f;
    private const int HubSectors = 16;

    // The disc: 120 mm, its 15 mm hole, 1.2 mm thick, held just off the well's floor.
    private const float DiscRadius = 60;
    private const float HoleRadius = 7.5f;
    private const float DiscThickness = 1.2f;
    private const float DiscLift = 0.35f;
    private const int DiscSegments = 48;

    // The lid's hinge arms (the clear lid's top and bottom walls over the strip), the base's hinge wall, and the
    // booklet's tabs (half-moons on the lid's inside, two on each side edge).
    private const float Arm = 0.9f;
    private const float HingeWall = 0.6f;
    private const float TabRadius = 3.5f;
    private const float TabDepth = 0.3f;
    private const int TabSegments = 6;

    private const float Scale = 1 / Width;
    private const float LaunchSeconds = 1.8f;

    private static readonly Color Shell = new("#2A2D35");

    // The case's palette (CasePalette): the shell, the tray's black, the hub's dark grey, the lid's inside (the booklet's
    // last page), the clear tabs over it, and the disc's black data side.
    private static readonly Color[] Palette = [Shell, new("#18191D"), new("#3A3B41"), new("#D9D5CC"), new("#A9ADB4"), new("#16161A")];
    private const int ShellColour = 0;
    private const int TrayBlack = 1;
    private const int HubGrey = 2;
    private const int PageColour = 3;
    private const int TabColour = 4;
    private const int DiscBlack = 5;

    private static readonly BoxSpec Base =
        new("saturn_jewel_case", Width, Height, BaseDepth, SpineRadius: Bevel, OpeningRadius: Bevel, Bevel: Bevel,
            CaseColour: Shell, CaseRoughness: 0.2f, ArtRoughness: 0.22f, FrontSlot: "case", ArtInsideBevels: true);

    private static readonly BoxSpec Lid =
        new("saturn_jewel_case_lid", Right - LidLeft, Height, Depth - BaseDepth, SpineRadius: Bevel, OpeningRadius: Bevel, Bevel: Bevel,
            CaseColour: Shell, CaseRoughness: 0.2f, ArtRoughness: 0.22f, HasBackSlot: false, HasSpineSlot: false, ArtInsideBevels: true);

    /// <summary>The disc's (and the well's and hub's) middle: the cover's.</summary>
    private static readonly Vector3 DiscCentre = new((LidLeft + Right) / 2, Height / 2, Seam + DiscLift + DiscThickness / 2);

    /// <summary>The lid's hinge: the spine edge, inside the hinge wall, between the base and the lid's front.</summary>
    private static readonly Vector3 Hinge = new(Left + HingeWall, 0, Seam + 1.2f);

    public static Node3D Build(out int triangles)
    {
        var materials = Materials();
        var root = new Node3D { Name = "saturn_jewel_case" };

        var tray = new Part();
        tray.Box(Base, 0, -Depth / 2 + BaseDepth / 2, n => n.Z > 0.99f ? TrayBlack : ShellColour);
        TrayTop(tray);
        Child(root, tray.Instance("base", materials, Vector3.Zero));

        var lid = new Part();
        lid.Box(Lid, (LidLeft + Right) / 2, Seam + (Depth - BaseDepth) / 2, n => n.Z < -0.99f ? PageColour : ShellColour);
        LidFittings(lid);
        var lidHinge = Child(root, new Node3D { Name = "lid_hinge", Position = Hinge * Scale });
        Child(lidHinge, lid.Instance("lid", materials, -Hinge));

        var disc = new Part();
        Disc(disc);
        var discPivot = Child(root, new Node3D { Name = "disc_pivot", Position = DiscCentre * Scale });
        Child(discPivot, disc.Instance("disc", materials, -DiscCentre));

        var player = Child(root, new AnimationPlayer { Name = "AnimationPlayer" });
        var library = new AnimationLibrary();
        library.AddAnimation("launch", Launch());
        player.AddAnimationLibrary(string.Empty, library);

        triangles = tray.Triangles + lid.Triangles + disc.Triangles;
        SetOwners(root, root);
        return root;
    }

    /// <summary>
    /// The lid swings open on its hinge, overshooting a little as a real one does. Then the disc is lifted off the hub by
    /// its far edge, tilting up about its near one, comes free and is brought up and out to the camera, turning flat to it,
    /// clear of the well and the hub. Under
    /// A7's 2 s, after which the emulator starts anyway.
    /// </summary>
    private static Animation Launch()
    {
        var clip = new Animation { Length = LaunchSeconds, LoopMode = Animation.LoopModeEnum.None };
        Rotations(clip, "lid_hinge",
            (0, Y(0)), (0.1f, Y(-6)), (0.25f, Y(-35)), (0.4f, Y(-75)), (0.52f, Y(-100)), (0.6f, Y(-108)), (0.7f, Y(-104)), (LaunchSeconds, Y(-105)));
        var rest = DiscCentre * Scale;
        Positions(clip, "disc_pivot",
            (0, rest), (0.6f, rest), (0.78f, Tilted(5, 0)), (1.0f, Tilted(22, 2)), (1.25f, rest + Mm(-2, 4, 30)),
            (1.5f, rest + Mm(35, 28, 80)), (LaunchSeconds, rest + Mm(65, 50, 170)));
        Rotations(clip, "disc_pivot",
            (0, Y(0)), (0.6f, Y(0)), (0.78f, Y(-5)), (1.0f, Y(-22)), (1.25f, Y(-14)), (1.5f, Y(-6)), (LaunchSeconds, Y(0)));
        return clip;
    }

    /// <summary>
    /// The disc's middle, in metres, when it's tilted <paramref name="degrees"/> up about its near (left) edge, which
    /// stays where it was, and lifted <paramref name="lift"/> mm.
    /// </summary>
    private static Vector3 Tilted(float degrees, float lift)
    {
        var a = Mathf.DegToRad(degrees);
        return (DiscCentre + new Vector3(DiscRadius * (MathF.Cos(a) - 1), 0, DiscRadius * MathF.Sin(a) + lift)) * Scale;
    }

    /// <summary>
    /// The tray on the base's front: the deck round the disc well, the ribbed strip, the hub, and the base's hinge wall
    /// up the spine edge to the lid.
    /// </summary>
    private static void TrayTop(Part tray)
    {
        var (x0, x1, y0, y1) = (Left + TrayInset, Right - TrayInset, TrayInset, Height - TrayInset);
        var deck = Seam + Deck;
        var black = CasePalette.Uv(TrayBlack);
        tray.Deck(new Vector2(x0, y0), new Vector2(x1, y1), new Vector2(DiscCentre.X, DiscCentre.Y), WellRadius, Seam, deck, black);
        tray.Ribs(x0 + HingeWall, LidLeft - 0.4f, y0, y1, deck, Ribs, RibHeight, black);
        Hub(tray);
        tray.Cuboid(new Vector3(Left, Bevel, Seam - 0.2f), new Vector3(Left + HingeWall, Height - Bevel, Depth / 2 - Bevel), CasePalette.Uv(ShellColour));
    }

    /// <summary>
    /// The hub: a ring of teeth round a centre button, the teeth's tops alternating with lower gaps, standing on the
    /// well's floor and reaching through the disc's hole.
    /// </summary>
    private static void Hub(Part tray)
    {
        var grey = CasePalette.Uv(HubGrey);
        var centre = new Vector2(DiscCentre.X, DiscCentre.Y);
        for (var i = 0; i < HubSectors; i++)
        {
            var (a, b) = (Mathf.Tau * i / HubSectors, Mathf.Tau * (i + 1) / HubSectors);
            var top = Seam + (i % 2 == 0 ? ToothTop : GapTop);
            var (inA, inB, outA, outB) = (Around(centre, a, HubInner), Around(centre, b, HubInner), Around(centre, a, HubOuter), Around(centre, b, HubOuter));
            tray.Quad([At(outA, top), At(outB, top), At(inB, top), At(inA, top)], Vector3.Back, grey);
            tray.Quad([At(outA, top), At(outB, top), At(outB, Seam), At(outA, Seam)], Outward(a, b), grey);
            tray.Quad([At(inA, top), At(inB, top), At(inB, Seam), At(inA, Seam)], -Outward(a, b), grey);
            if (i % 2 == 0)
            {
                // A tooth's sides, down to the gaps either side of it.
                var gap = Seam + GapTop;
                tray.Quad([At(inA, top), At(outA, top), At(outA, gap), At(inA, gap)], -Tangent(a), grey);
                tray.Quad([At(inB, top), At(outB, top), At(outB, gap), At(inB, gap)], Tangent(b), grey);
            }

            tray.Fan(At(centre, Seam + GapTop), At(inA, Seam + GapTop), At(inB, Seam + GapTop), Vector3.Back, grey);
        }
    }

    /// <summary>The lid's hinge arms over the strip and the booklet's tabs on its inside.</summary>
    private static void LidFittings(Part lid)
    {
        var shell = CasePalette.Uv(ShellColour);
        lid.Cuboid(new Vector3(Hinge.X, 0, Seam + 0.2f), new Vector3(LidLeft + Bevel, Arm, Depth / 2), shell);
        lid.Cuboid(new Vector3(Hinge.X, Height - Arm, Seam + 0.2f), new Vector3(LidLeft + Bevel, Height, Depth / 2), shell);
        var tab = CasePalette.Uv(TabColour);
        foreach (var y in (ReadOnlySpan<float>)[Height * 0.22f, Height * 0.78f])
        {
            lid.HalfMoon(new Vector2(LidLeft + Bevel, y), 1, TabRadius, Seam, Seam - TabDepth, TabSegments, tab);
            lid.HalfMoon(new Vector2(Right - Bevel, y), -1, TabRadius, Seam, Seam - TabDepth, TabSegments, tab);
        }
    }

    /// <summary>The disc: its face the label slot (the scan's square across the disc's), its data side and edges black.</summary>
    private static void Disc(Part disc)
    {
        var top = DiscCentre.Z + DiscThickness / 2;
        var bottom = DiscCentre.Z - DiscThickness / 2;
        var black = CasePalette.Uv(DiscBlack);
        var centre = new Vector2(DiscCentre.X, DiscCentre.Y);
        for (var i = 0; i < DiscSegments; i++)
        {
            var (a, b) = (Mathf.Tau * i / DiscSegments, Mathf.Tau * (i + 1) / DiscSegments);
            var (outerA, outerB) = (Around(centre, a, DiscRadius), Around(centre, b, DiscRadius));
            var (innerA, innerB) = (Around(centre, a, HoleRadius), Around(centre, b, HoleRadius));
            disc.Quad("label", [At(outerA, top), At(outerB, top), At(innerB, top), At(innerA, top)], Vector3.Back, LabelUv);
            disc.Quad([At(outerA, bottom), At(outerB, bottom), At(innerB, bottom), At(innerA, bottom)], Vector3.Forward, black);
            disc.Quad([At(outerA, top), At(outerB, top), At(outerB, bottom), At(outerA, bottom)], Outward(a, b), black);
            disc.Quad([At(innerA, top), At(innerB, top), At(innerB, bottom), At(innerA, bottom)], -Outward(a, b), black);
        }
    }

    /// <summary>u across the disc from its left edge, v down from its top: the scan upright.</summary>
    private static Vector2 LabelUv(Vector3 p) =>
        new((p.X - DiscCentre.X + DiscRadius) / (2 * DiscRadius), (DiscCentre.Y + DiscRadius - p.Y) / (2 * DiscRadius));

    private static Vector2 Around(Vector2 centre, float angle, float radius) =>
        new(centre.X + MathF.Cos(angle) * radius, centre.Y + MathF.Sin(angle) * radius);

    private static Vector3 At(Vector2 p, float z) => new(p.X, p.Y, z);

    private static Vector3 Outward(float a, float b) => new(MathF.Cos((a + b) / 2), MathF.Sin((a + b) / 2), 0);

    /// <summary>Along the circle, counter-clockwise seen from the front, at <paramref name="angle"/>.</summary>
    private static Vector3 Tangent(float angle) => new(-MathF.Sin(angle), MathF.Cos(angle), 0);

    /// <summary>One material a name, shared by every part, so the export has each once.</summary>
    private static Dictionary<string, Material> Materials() => new(StringComparer.Ordinal)
    {
        ["cover"] = Slot("cover", BoxBuilder.SlotAspect(Lid, "cover"), null),
        ["back"] = Slot("back", BoxBuilder.SlotAspect(Base, "back"), null),
        ["spine"] = Slot("spine", BoxBuilder.SlotAspect(Base, "spine"), null),
        ["label"] = Slot("label", 1, ImageTexture.CreateFromImage(PlainDisc())),
        ["case"] = new StandardMaterial3D
        {
            ResourceName = "case",
            AlbedoColor = Colors.White,
            AlbedoTexture = ImageTexture.CreateFromImage(CasePalette.Image(Palette)),
            Roughness = 0.2f,
            Metallic = 0,
        },
    };

    private static StandardMaterial3D Slot(string name, float aspect, Texture2D? texture)
    {
        var material = new StandardMaterial3D { ResourceName = name, AlbedoColor = Colors.White, Roughness = 0.22f, AlbedoTexture = texture, Metallic = 0 };

        // The face's aspect ratio (A7), so a loader needn't measure the slot mesh.
        material.SetMeta("extras", new Godot.Collections.Dictionary { ["aspect"] = aspect });
        return material;
    }

    /// <summary>
    /// A blank disc, the label slot's own texture for a game with no scan: silver, with the clear hub's rings round the
    /// hole and a darker rim.
    /// </summary>
    private static Image PlainDisc()
    {
        const int Side = 256;
        var image = Godot.Image.CreateEmpty(Side, Side, false, Godot.Image.Format.Rgb8);
        for (var y = 0; y < Side; y++)
        {
            for (var x = 0; x < Side; x++)
            {
                // r: 0 in the middle, 1 at the disc's edge (60 mm); the hole is 0.125, the hub's clear ring to 0.28.
                var r = new Vector2(x + 0.5f - Side / 2f, y + 0.5f - Side / 2f).Length() / (Side / 2f);
                var shade = r < 0.28f ? 0.62f + 0.08f * MathF.Cos(r * 90) : r > 0.96f ? 0.58f : 0.8f - 0.12f * r;
                image.SetPixel(x, y, new Color(shade, shade, shade * 1.03f));
            }
        }

        image.GenerateMipmaps();
        return image;
    }

    private static Vector3 Mm(float x, float y, float z) => new(x * Scale, y * Scale, z * Scale);

    private static Quaternion Y(float degrees) => new(Vector3.Up, Mathf.DegToRad(degrees));

    private static void Rotations(Animation clip, string node, params (float Time, Quaternion Value)[] keys)
    {
        var track = clip.AddTrack(Animation.TrackType.Rotation3D);
        clip.TrackSetPath(track, node);
        foreach (var (time, value) in keys)
        {
            clip.RotationTrackInsertKey(track, time, value);
        }
    }

    private static void Positions(Animation clip, string node, params (float Time, Vector3 Value)[] keys)
    {
        var track = clip.AddTrack(Animation.TrackType.Position3D);
        clip.TrackSetPath(track, node);
        foreach (var (time, value) in keys)
        {
            clip.PositionTrackInsertKey(track, time, value);
        }
    }

    private static T Child<T>(Node parent, T child) where T : Node
    {
        parent.AddChild(child);
        return child;
    }

    private static void SetOwners(Node node, Node owner)
    {
        foreach (var child in node.GetChildren())
        {
            child.Owner = owner;
            SetOwners(child, owner);
        }
    }

    /// <summary>
    /// One node's mesh, its surfaces by material, in millimetres in the model's space until <see cref="Instance"/>
    /// scales it. Triangles are wound to face the way given and stored reversed, as Godot's front faces wind clockwise.
    /// </summary>
    private sealed class Part
    {
        private readonly Dictionary<string, Surface> _surfaces = new(StringComparer.Ordinal);
        private readonly List<string> _order = [];

        public int Triangles { get; private set; }

        /// <summary>
        /// A <see cref="BoxBuilder"/> box, its middle moved to (<paramref name="x"/>, <paramref name="z"/>), with its case's
        /// UVs on the palette colour <paramref name="colourOf"/> gives each vertex's normal.
        /// </summary>
        public void Box(BoxSpec spec, float x, float z, Func<Vector3, int> colourOf)
        {
            var mesh = BoxBuilder.Build(spec, out _);

            // BoxBuilder makes the box's largest side 1 m; this puts it back in millimetres.
            var millimetres = Math.Max(spec.Width, Math.Max(spec.Height, spec.Depth));
            for (var i = 0; i < mesh.GetSurfaceCount(); i++)
            {
                var name = mesh.SurfaceGetName(i);
                var arrays = mesh.SurfaceGetArrays(i);
                var vertices = arrays[(int)Mesh.ArrayType.Vertex].AsVector3Array();
                var normals = arrays[(int)Mesh.ArrayType.Normal].AsVector3Array();
                var uvs = arrays[(int)Mesh.ArrayType.TexUV].AsVector2Array();
                var indices = arrays[(int)Mesh.ArrayType.Index].AsInt32Array();
                var surface = SurfaceFor(name);
                var first = surface.Vertices.Count;
                for (var v = 0; v < vertices.Length; v++)
                {
                    surface.Vertices.Add(vertices[v] * millimetres + new Vector3(x, 0, z));
                    surface.Normals.Add(normals[v]);
                    surface.Uvs.Add(name == "case" ? CasePalette.Uv(colourOf(normals[v])) : uvs[v]);
                }

                foreach (var index in indices)
                {
                    surface.Indices.Add(first + index);
                }

                Triangles += indices.Length / 3;
            }
        }

        /// <summary>A flat quad of plain case, its corners in order round it.</summary>
        public void Quad(ReadOnlySpan<Vector3> corners, Vector3 facing, Vector2 uv) => Quad("case", corners, facing, _ => uv);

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
        /// with the round well cut out of it down to <paramref name="floor"/>, and its edges' walls. Rays from the well's
        /// middle, through the rectangle's corners as well, pair each point of the well's rim with one of the edge.
        /// </summary>
        public void Deck(Vector2 min, Vector2 max, Vector2 centre, float radius, float floor, float top, Vector2 uv)
        {
            var angles = new List<float>();
            for (var i = 0; i < DiscSegments; i++)
            {
                angles.Add(Mathf.Tau * i / DiscSegments);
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

            Quad([At(min, top), At(new(max.X, min.Y), top), At(new(max.X, min.Y), floor), At(min, floor)], Vector3.Down, uv);
            Quad([At(new(min.X, max.Y), top), At(max, top), At(max, floor), At(new(min.X, max.Y), floor)], Vector3.Up, uv);
            Quad([At(min, top), At(new(min.X, max.Y), top), At(new(min.X, max.Y), floor), At(min, floor)], Vector3.Left, uv);
            Quad([At(new(max.X, min.Y), top), At(max, top), At(max, floor), At(new(max.X, min.Y), floor)], Vector3.Right, uv);
        }

        /// <summary>
        /// Ribs across the strip from <paramref name="x0"/> to <paramref name="x1"/>: a sawtooth up the strip,
        /// <paramref name="count"/> ridges <paramref name="height"/> above the deck.
        /// </summary>
        public void Ribs(float x0, float x1, float y0, float y1, float deck, int count, float height, Vector2 uv)
        {
            var pitch = (y1 - y0) / count;
            var up = new Vector3(0, -height, pitch / 2).Normalized();
            var down = new Vector3(0, height, pitch / 2).Normalized();
            for (var k = 0; k < count; k++)
            {
                var (a, m, b) = (y0 + k * pitch, y0 + (k + 0.5f) * pitch, y0 + (k + 1) * pitch);
                Quad([new(x0, a, deck), new(x1, a, deck), new(x1, m, deck + height), new(x0, m, deck + height)], up, uv);
                Quad([new(x0, m, deck + height), new(x1, m, deck + height), new(x1, b, deck), new(x0, b, deck)], down, uv);
            }
        }

        /// <summary>
        /// A half-moon tab standing out of the lid's inside, from <paramref name="from"/> to <paramref name="to"/>, its
        /// flat side along the booklet's edge at <paramref name="edge"/> and its curve towards <paramref name="inward"/>.
        /// </summary>
        public void HalfMoon(Vector2 edge, float inward, float radius, float from, float to, int segments, Vector2 uv)
        {
            var facing = to < from ? Vector3.Forward : Vector3.Back;
            for (var i = 0; i < segments; i++)
            {
                var (a, b) = (MathF.PI * (i / (float)segments - 0.5f), MathF.PI * ((i + 1) / (float)segments - 0.5f));
                var pa = edge + new Vector2(inward * MathF.Cos(a) * radius, MathF.Sin(a) * radius);
                var pb = edge + new Vector2(inward * MathF.Cos(b) * radius, MathF.Sin(b) * radius);
                Fan(At(edge, to), At(pa, to), At(pb, to), facing, uv);
                Quad([At(pa, from), At(pb, from), At(pb, to), At(pa, to)], new Vector3(inward * MathF.Cos((a + b) / 2), MathF.Sin((a + b) / 2), 0), uv);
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
                arrays[(int)Mesh.ArrayType.Vertex] = surface.Vertices.ConvertAll(v => v * Scale).ToArray();
                arrays[(int)Mesh.ArrayType.Normal] = surface.Normals.ToArray();
                arrays[(int)Mesh.ArrayType.TexUV] = surface.Uvs.ToArray();
                arrays[(int)Mesh.ArrayType.Index] = surface.Indices.ToArray();
                mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
                mesh.SurfaceSetMaterial(mesh.GetSurfaceCount() - 1, materials[material]);
                mesh.SurfaceSetName(mesh.GetSurfaceCount() - 1, material);
            }

            return new MeshInstance3D { Name = name, Mesh = mesh, Position = offset * Scale };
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
