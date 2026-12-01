using System;
using System.Collections.Generic;
using Godot;

namespace Launcher.App.Tools;

/// <summary>How a template's front face is divided between art and plain case.</summary>
public enum FrontSplit
{
    /// <summary>The whole front is the front slot.</summary>
    None,

    /// <summary>A strip on the spine side is plain case (a jewel case's hinge); the rest is the front slot.</summary>
    SpineStrip,

    /// <summary>The top part is the front slot (a label); the part below it is plain case.</summary>
    TopLabel,

    /// <summary>The top part is the front slot; the part below it is <see cref="BoxSpec.LowerSlot"/> (a screenshot panel).</summary>
    LowerPanel,
}

/// <summary>
/// One built-in model, in millimetres. The front outline is a rounded rectangle; the spine is the left side, as on a
/// case facing you. Materials are named after the media slot they show (A7): the front slot, <c>back</c>,
/// <c>spine</c>, and <c>case</c> for everything else.
/// </summary>
/// <param name="SpineRadius">Front-view corner radius on the spine side.</param>
/// <param name="OpeningRadius">Front-view corner radius on the opening side.</param>
/// <param name="Bevel">The chamfer between the front or back and the sides.</param>
/// <param name="SplitAt">
/// For <see cref="FrontSplit.SpineStrip"/>, the strip's width; for <see cref="FrontSplit.TopLabel"/>, the case part's
/// height; for <see cref="FrontSplit.LowerPanel"/>, the lower slot's height.
/// </param>
/// <param name="PrintedOpeningSide">The opening side shows the spine art too (a cardboard box printed on both sides).</param>
/// <param name="SpineOnTop">
/// The spine is the top and bottom, not the left and right sides (a landscape box whose spine art is its top: SNES,
/// N64). Both show it, read from the front; the left and right sides are plain case.
/// </param>
/// <param name="PrintedBevels">
/// The front and back chamfers belong to the front and back slots, showing the art's edge, so a printed box has no
/// band of plain case round its faces. Only for a whole front (<see cref="FrontSplit.None"/>).
/// </param>
/// <param name="ArtInsideBevels">
/// The front and back slots' art spans their caps, inside the chamfers, rather than the whole outline, so the chamfers
/// hide none of it (the corners neither, when their radii are the bevel's). Their aspects are the caps'.
/// </param>
/// <param name="SharpSpineEdges">
/// No chamfers between the spine and the front and back: the spine spans the whole depth and meets the caps at sharp
/// edges, so its art meets the cover's and the back's there (with <see cref="ArtInsideBevels"/>, their art spans the
/// caps to the spine, and inside the chamfers elsewhere). The top and bottom chamfers run out round the spine's
/// corners, whose radius must be the bevel's. Only for a spine on the side.
/// </param>
/// <param name="LowerSlot">For <see cref="FrontSplit.LowerPanel"/>, the lower part's slot.</param>
/// <param name="TestCardOnLowerSlot">Give the lower slot's material an authored texture (a test card), its last fallback.</param>
/// <param name="SlotColour">
/// The slot materials' base colour, which is what <c>authored</c> shows; null for white (art multiplies it). Art drawn
/// whole (a logo) sits over it unmultiplied, so a dark slot shows a logo on the case's own colour.
/// </param>
/// <param name="FingerRecess">
/// A finger recess in the opening side, from <c>Bottom</c> to <c>Top</c> up the case, as on the PlayStation 2
/// clamshell; null for none. Plain case.
/// </param>
/// <param name="Seam">
/// A seam where the case's halves meet, in the middle of the depth, round the opening side and along the top and
/// bottom, stopping where the spine's corners start, and along the finger recess's floor and up its ends, as on the
/// PlayStation 2 clamshell. Only with <see cref="SharpSpineEdges"/>.
/// </param>
public sealed record BoxSpec(
    string Id,
    float Width,
    float Height,
    float Depth,
    float SpineRadius,
    float OpeningRadius,
    float Bevel,
    Color CaseColour,
    float CaseRoughness,
    float ArtRoughness,
    string FrontSlot = "cover",
    bool HasBackSlot = true,
    bool HasSpineSlot = true,
    FrontSplit Split = FrontSplit.None,
    float SplitAt = 0,
    bool PrintedOpeningSide = false,
    bool SpineOnTop = false,
    bool PrintedBevels = false,
    bool ArtInsideBevels = false,
    bool SharpSpineEdges = false,
    string? LowerSlot = null,
    bool TestCardOnLowerSlot = false,
    Color? SlotColour = null,
    (float Bottom, float Top)? FingerRecess = null,
    bool Seam = false);

/// <summary>
/// Builds a <see cref="BoxSpec"/> as an <see cref="ArrayMesh"/> with one surface per material, to the model spec (A7):
/// metres, +Y up, the front facing +Z, the origin at the bottom centre, the largest side 1 m, and each slot's
/// TEXCOORD_0 spanning 0..1 across its face, upright as seen from outside.
/// </summary>
public sealed class BoxBuilder
{
    private const int CornerSegments = 6;

    // The finger recess's measurements, in millimetres: the PlayStation 2 clamshell's (playstation_clamshell.py), cut
    // straight in, with a flat rim between it and each chamfer and rounded ends seen from the side.
    private const float RecessDepth = 3;
    private const float RecessRim = 1;
    private const float RecessRadius = 2;
    private const int RecessCornerSegments = 3;

    // The seam's width and depth, in millimetres: the PlayStation 2 clamshell's. The item shader keeps a reshaped box's
    // vertices this near the middle of its depth where they are, so the seam keeps its width (A7).
    private const float SeamWidth = 0.5f;
    private const float SeamDepth = 0.4f;

    private readonly BoxSpec _spec;
    private readonly float _scale;
    private readonly Dictionary<string, Surface> _surfaces = new(StringComparer.Ordinal);
    private readonly List<string> _order = [];

    private BoxBuilder(BoxSpec spec)
    {
        _spec = spec;
        _scale = 1.0f / Math.Max(spec.Width, Math.Max(spec.Height, spec.Depth));
    }

    public static ArrayMesh Build(BoxSpec spec, out int triangles)
    {
        var builder = new BoxBuilder(spec);
        builder.BuildAll();
        return builder.ToMesh(out triangles);
    }

    /// <summary>A face's width over its height, for a slot material's <c>extras.aspect</c>.</summary>
    public static float SlotAspect(BoxSpec spec, string slot) => slot switch
    {
        // The spine's UVs span the straight wall: the depth less both chamfers (with sharp edges, the whole depth), and
        // the height (or on top, the width) less both corners.
        "spine" when spec.SpineOnTop => (spec.Width - spec.SpineRadius - spec.OpeningRadius) / (spec.Depth - 2 * spec.Bevel),
        "spine" when spec.SharpSpineEdges => spec.Depth / (spec.Height - 2 * spec.SpineRadius),
        "spine" => (spec.Depth - 2 * spec.Bevel) / (spec.Height - 2 * spec.SpineRadius),
        "back" => ArtWidth(spec) / (spec.Height - 2 * ArtInset(spec)),
        _ when slot == spec.LowerSlot => ArtWidth(spec) / (spec.SplitAt - ArtInset(spec)),
        _ => spec.Split switch
        {
            FrontSplit.SpineStrip => (spec.Width - spec.SplitAt - ArtInset(spec)) / (spec.Height - 2 * ArtInset(spec)),
            FrontSplit.TopLabel or FrontSplit.LowerPanel => ArtWidth(spec) / (spec.Height - spec.SplitAt - ArtInset(spec)),
            _ => ArtWidth(spec) / (spec.Height - 2 * ArtInset(spec)),
        },
    };

    /// <summary>How far in from the outline the front and back art starts (<see cref="BoxSpec.ArtInsideBevels"/>).</summary>
    private static float ArtInset(BoxSpec spec) => spec.ArtInsideBevels ? spec.Bevel : 0;

    /// <summary>How far in from the spine side the front and back art starts: the inset, or none at a sharp edge.</summary>
    private static float SpineArtInset(BoxSpec spec) => spec.SharpSpineEdges ? 0 : ArtInset(spec);

    /// <summary>The front and back art's width: the outline's less its insets.</summary>
    private static float ArtWidth(BoxSpec spec) =>
        spec.SharpSpineEdges ? spec.Width - ArtInset(spec) : spec.Width - 2 * ArtInset(spec);

    private void BuildAll()
    {
        var s = _spec;
        var halfDepth = s.Depth / 2;
        var outer = Outline(0);
        var inner = Outline(s.Bevel);

        // Front and back caps, inset by the bevel (but at a sharp spine).
        FrontCap(inner, halfDepth);
        BackCap(inner, -halfDepth);

        // The chamfers from each cap out to the sides: plain case, or on a printed box the art's edge, each point taking
        // the UV of the cap's edge next to it.
        var inset = ArtInset(s);
        var left = -s.Width / 2 + inset;
        var right = s.Width / 2 - inset;
        var printFront = s.PrintedBevels && s.Split == FrontSplit.None;
        var printBack = s.PrintedBevels && s.HasBackSlot;
        Ring(inner, outer, +1,
            printFront ? s.FrontSlot : "case", printFront ? i => PlanarUv(inner[i].Position, left, right, inset, s.Height - inset) : null);
        Ring(inner, outer, -1,
            printBack ? "back" : "case", printBack ? i => PlanarUv(inner[i].Position, right, left, inset, s.Height - inset) : null);

        // The sides.
        Walls(outer);
    }

    // ---- Outline ----------------------------------------------------------------------------------

    /// <summary>
    /// A point on the front outline, with its outward normal, which side it belongs to, and how far back from the cap
    /// the chamfer reaches there: the bevel, but none along a sharp spine and less round its corners.
    /// </summary>
    private readonly record struct OutlinePoint(Vector2 Position, Vector2 Normal, Side Side, float Bevel);

    private enum Side
    {
        Spine,
        Top,
        Opening,
        Bottom,
        Corner,
    }

    /// <summary>
    /// The rounded rectangle, inset by <paramref name="inset"/>, counter-clockwise seen from the front, starting at the
    /// bottom of the spine side. Every corner has the same number of points whatever its radius, so an inset outline
    /// pairs up with the outer one.
    /// </summary>
    private List<OutlinePoint> Outline(float inset)
    {
        var s = _spec;
        var left = -s.Width / 2 + inset;
        var right = s.Width / 2 - inset;
        var bottom = inset;
        var top = s.Height - inset;
        var spineRadius = Math.Max(s.SpineRadius - inset, 0.01f);
        var openingRadius = Math.Max(s.OpeningRadius - inset, 0.01f);
        var points = new List<OutlinePoint>();

        // Counter-clockwise from the front: bottom-right, top-right, top-left, bottom-left, with the spine on the left.
        Corner(new Vector2(right - openingRadius, bottom + openingRadius), openingRadius, -90);
        Corner(new Vector2(right - openingRadius, top - openingRadius), openingRadius, 0);
        if (s.SharpSpineEdges)
        {
            SharpSpineCorner(s.Height - s.SpineRadius, 1);
            SharpSpineCorner(s.SpineRadius, -1);
        }
        else
        {
            Corner(new Vector2(left + spineRadius, top - spineRadius), spineRadius, 90);
            Corner(new Vector2(left + spineRadius, bottom + spineRadius), spineRadius, 180);
        }

        return points;

        void Corner(Vector2 centre, float radius, float startDegrees)
        {
            for (var i = 0; i <= CornerSegments; i++)
            {
                var angle = Mathf.DegToRad(startDegrees + 90f * i / CornerSegments);
                var normal = new Vector2(MathF.Cos(angle), MathF.Sin(angle));
                points.Add(new OutlinePoint(centre + normal * radius, normal, Side.Corner, s.Bevel));
            }
        }

        // A corner of a sharp spine (up: 1 at the top, -1 at the bottom), its radius the bevel's. The cap's outline is inset
        // only upright there, so its corner is square and reaches the spine; the chamfer, in the plane of the top's (or the
        // bottom's), runs out from the bevel's depth to none at the spine, and takes that chamfer's normal. Each sine is of
        // a whole part of a quarter-turn, so the ends come out exactly 0 and 1 (cos(pi/2) in floats isn't 0).
        void SharpSpineCorner(float centreY, float up)
        {
            var centre = new Vector2(-s.Width / 2 + s.SpineRadius, centreY);
            for (var i = 0; i <= CornerSegments; i++)
            {
                var k = up > 0 ? i : CornerSegments - i;
                var across = MathF.Sin(Mathf.DegToRad(90f * k / CornerSegments));
                var upright = MathF.Sin(Mathf.DegToRad(90f * (CornerSegments - k) / CornerSegments));
                var position = centre + new Vector2(-across * s.SpineRadius, up * upright * (s.SpineRadius - inset));
                var normal = inset > 0 ? new Vector2(0, up) : new Vector2(-across, up * upright);
                points.Add(new OutlinePoint(position, normal, Side.Corner, s.Bevel * upright));
            }
        }
    }

    /// <summary>Which side the straight edge from point i to i+1 is on.</summary>
    private static Side EdgeSide(List<OutlinePoint> outline, int i)
    {
        // Each corner contributes CornerSegments + 1 points; the edge from its last point to the next corner's first is straight.
        var perCorner = CornerSegments + 1;
        if (i % perCorner != perCorner - 1)
        {
            return Side.Corner;
        }

        return (i / perCorner) switch
        {
            0 => Side.Opening,
            1 => Side.Top,
            2 => Side.Spine,
            _ => Side.Bottom,
        };
    }

    // ---- Caps ----------------------------------------------------------------------------------------

    private void FrontCap(List<OutlinePoint> inner, float z)
    {
        var s = _spec;
        var polygon = new List<Vector2>(inner.Count);
        foreach (var point in inner)
        {
            polygon.Add(point.Position);
        }

        var inset = ArtInset(s);
        var left = -s.Width / 2 + SpineArtInset(s);
        var right = s.Width / 2 - inset;
        var bottom = inset;
        var top = s.Height - inset;
        switch (s.Split)
        {
            case FrontSplit.SpineStrip:
            {
                var split = -s.Width / 2 + s.SplitAt;
                Cap(Clip(polygon, split, keepAbove: false, vertical: true), z, Vector3.Back, "case", p => PlanarUv(p, left, split, bottom, top));
                Cap(Clip(polygon, split, keepAbove: true, vertical: true), z, Vector3.Back, s.FrontSlot, p => PlanarUv(p, split, right, bottom, top));
                break;
            }

            case FrontSplit.TopLabel or FrontSplit.LowerPanel:
            {
                var split = s.SplitAt;
                var lower = s.Split == FrontSplit.LowerPanel ? s.LowerSlot! : "case";
                Cap(Clip(polygon, split, keepAbove: true, vertical: false), z, Vector3.Back, s.FrontSlot, p => PlanarUv(p, left, right, split, top));
                Cap(Clip(polygon, split, keepAbove: false, vertical: false), z, Vector3.Back, lower, p => PlanarUv(p, left, right, bottom, split));
                break;
            }

            default:
                Cap(polygon, z, Vector3.Back, s.FrontSlot, p => PlanarUv(p, left, right, bottom, top));
                break;
        }
    }

    private void BackCap(List<OutlinePoint> inner, float z)
    {
        var s = _spec;
        var polygon = new List<Vector2>(inner.Count);

        // Counter-clockwise seen from behind is clockwise seen from the front.
        for (var i = inner.Count - 1; i >= 0; i--)
        {
            polygon.Add(inner[i].Position);
        }

        // Seen from behind, +X is on the left.
        var inset = ArtInset(s);
        Cap(polygon, z, Vector3.Forward, s.HasBackSlot ? "back" : "case",
            p => PlanarUv(p, s.Width / 2 - inset, -s.Width / 2 + SpineArtInset(s), inset, s.Height - inset));
    }

    /// <summary>u across the face from <paramref name="uFrom"/> to <paramref name="uTo"/>; v from the top down.</summary>
    private static Vector2 PlanarUv(Vector2 p, float uFrom, float uTo, float bottom, float top) =>
        new((p.X - uFrom) / (uTo - uFrom), (top - p.Y) / (top - bottom));

    /// <summary>A convex polygon, counter-clockwise seen from outside, as a fan.</summary>
    private void Cap(List<Vector2> polygon, float z, Vector3 normal, string material, Func<Vector2, Vector2> uv)
    {
        if (polygon.Count < 3)
        {
            return;
        }

        var surface = SurfaceFor(material);
        var first = surface.Vertices.Count;
        foreach (var p in polygon)
        {
            surface.Add(Metres(p.X, p.Y, z), normal, uv(p));
        }

        for (var i = 1; i < polygon.Count - 1; i++)
        {
            // A sharp spine's corners put points in line along the cap's edge: no triangle between those and the first.
            if ((polygon[i] - polygon[0]).Cross(polygon[i + 1] - polygon[0]) != 0)
            {
                surface.Triangle(first, first + i, first + i + 1);
            }
        }
    }

    /// <summary>Sutherland–Hodgman against one axis-aligned line: the part at or above (or right of) it, or below.</summary>
    private static List<Vector2> Clip(List<Vector2> polygon, float at, bool keepAbove, bool vertical)
    {
        var result = new List<Vector2>();
        for (var i = 0; i < polygon.Count; i++)
        {
            var a = polygon[i];
            var b = polygon[(i + 1) % polygon.Count];
            var da = (vertical ? a.X : a.Y) - at;
            var db = (vertical ? b.X : b.Y) - at;
            var inA = keepAbove ? da >= 0 : da <= 0;
            var inB = keepAbove ? db >= 0 : db <= 0;
            if (inA)
            {
                result.Add(a);
            }

            if (inA != inB)
            {
                result.Add(a + (b - a) * (da / (da - db)));
            }
        }

        return result;
    }

    // ---- Chamfers and sides ----------------------------------------------------------------------------

    /// <summary>
    /// The chamfer from the cap's outline to the sides', on the front (<paramref name="facing"/> +1) or the back (-1):
    /// each point of the sides' outline is its own bevel back from the cap, and the cap's outline faces the chamfer's
    /// way. With <paramref name="uv"/>, both rows of outline point i take its UV; without, each quad spans 0..1.
    /// </summary>
    private void Ring(List<OutlinePoint> cap, List<OutlinePoint> sides, float facing, string material, Func<int, Vector2>? uv)
    {
        var surface = SurfaceFor(material);
        var halfDepth = _spec.Depth / 2;
        for (var i = 0; i < cap.Count; i++)
        {
            var j = (i + 1) % cap.Count;
            if (sides[i].Bevel == 0 && sides[j].Bevel == 0)
            {
                continue; // along a sharp spine: no chamfer
            }

            var n0 = new Vector3(cap[i].Normal.X, cap[i].Normal.Y, facing).Normalized();
            var n1 = new Vector3(cap[j].Normal.X, cap[j].Normal.Y, facing).Normalized();
            var (uvI0, uvJ0, uvJ1, uvI1) = uv is null
                ? (new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1))
                : (uv(i), uv(j), uv(j), uv(i));

            // The row nearer the front first: on the front the cap's, on the back the sides'.
            var capI = Metres(cap[i].Position.X, cap[i].Position.Y, facing * halfDepth);
            var capJ = Metres(cap[j].Position.X, cap[j].Position.Y, facing * halfDepth);
            var sideI = Metres(sides[i].Position.X, sides[i].Position.Y, facing * (halfDepth - sides[i].Bevel));
            var sideJ = Metres(sides[j].Position.X, sides[j].Position.Y, facing * (halfDepth - sides[j].Bevel));
            var (frontI, frontJ, backJ, backI) = facing > 0 ? (capI, capJ, sideJ, sideI) : (sideI, sideJ, capJ, capI);
            var v = surface.Vertices.Count;
            surface.Add(frontI, n0, uvI0);
            surface.Add(frontJ, n1, uvJ0);
            surface.Add(backJ, n1, uvJ1);
            surface.Add(backI, n0, uvI1);

            // The front row runs counter-clockwise seen from the front; seen from outside the band, i -> j is to the
            // right. Where a point has no chamfer, its two corners of the quad are one, and only the other triangle has an area.
            if (sides[i].Bevel > 0)
            {
                surface.Triangle(v, v + 3, v + 2);
            }

            if (sides[j].Bevel > 0)
            {
                surface.Triangle(v, v + 2, v + 1);
            }
        }
    }

    /// <summary>The sides, each point from its bevel behind the front to its bevel before the back.</summary>
    private void Walls(List<OutlinePoint> outline)
    {
        var s = _spec;
        var halfDepth = s.Depth / 2;
        var straightTop = s.Height - s.SpineRadius;
        var straightBottom = s.SpineRadius;
        for (var i = 0; i < outline.Count; i++)
        {
            var j = (i + 1) % outline.Count;
            var side = EdgeSide(outline, i);
            var a = outline[i];
            var b = outline[j];
            if (side == Side.Opening && s.FingerRecess is { } recess)
            {
                RecessedOpeningSide(a.Position.X, a.Position.Y, b.Position.Y, s.Depth / 2 - a.Bevel, recess);
                continue;
            }

            string material;
            Vector2 uvA0, uvB0, uvA1, uvB1; // (point, front), (point, back)
            if (s.SpineOnTop && s.HasSpineSlot && side is Side.Top or Side.Bottom)
            {
                // Read from the front, left to right: seen from above, the front is the face's lower edge; seen from
                // below, its upper edge.
                material = "spine";
                var start = -s.Width / 2 + s.SpineRadius;
                var length = s.Width - s.SpineRadius - s.OpeningRadius;
                var ua = (a.Position.X - start) / length;
                var ub = (b.Position.X - start) / length;
                var (front, back) = side == Side.Top ? (1f, 0f) : (0f, 1f);
                (uvA0, uvA1) = (new Vector2(ua, front), new Vector2(ua, back));
                (uvB0, uvB1) = (new Vector2(ub, front), new Vector2(ub, back));
            }
            else if (side == Side.Spine && s.HasSpineSlot && !s.SpineOnTop)
            {
                // Seen from the left, the front is on the right: u runs from the back edge to the front edge.
                material = "spine";
                var va = (straightTop - a.Position.Y) / (straightTop - straightBottom);
                var vb = (straightTop - b.Position.Y) / (straightTop - straightBottom);
                (uvA0, uvA1) = (new Vector2(1, va), new Vector2(0, va));
                (uvB0, uvB1) = (new Vector2(1, vb), new Vector2(0, vb));
            }
            else if (side == Side.Opening && s.PrintedOpeningSide && s.HasSpineSlot && !s.SpineOnTop)
            {
                // Seen from the right, the front is on the left.
                material = "spine";
                var top = s.Height - s.OpeningRadius;
                var bottom = s.OpeningRadius;
                var va = (top - a.Position.Y) / (top - bottom);
                var vb = (top - b.Position.Y) / (top - bottom);
                (uvA0, uvA1) = (new Vector2(0, va), new Vector2(1, va));
                (uvB0, uvB1) = (new Vector2(0, vb), new Vector2(1, vb));
            }
            else
            {
                material = "case";
                (uvA0, uvA1, uvB0, uvB1) = (new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 0), new Vector2(1, 1));
            }

            if (material == "case" && SeamRuns(i, side))
            {
                SeamedWall(a, b, side);
                continue;
            }

            var surface = SurfaceFor(material);
            var v = surface.Vertices.Count;
            var na = new Vector3(a.Normal.X, a.Normal.Y, 0);
            var nb = new Vector3(b.Normal.X, b.Normal.Y, 0);
            var frontA = halfDepth - a.Bevel;
            var frontB = halfDepth - b.Bevel;
            surface.Add(Metres(a.Position.X, a.Position.Y, frontA), na, uvA0);
            surface.Add(Metres(b.Position.X, b.Position.Y, frontB), nb, uvB0);
            surface.Add(Metres(b.Position.X, b.Position.Y, -frontB), nb, uvB1);
            surface.Add(Metres(a.Position.X, a.Position.Y, -frontA), na, uvA1);
            surface.Triangle(v, v + 3, v + 2);
            surface.Triangle(v, v + 2, v + 1);
        }
    }

    /// <summary>
    /// Whether the seam (<see cref="BoxSpec.Seam"/>) runs along the wall from outline point i: round the opening side's
    /// corners, up it and along the top (the edges before the top spine corner's), and along the bottom.
    /// </summary>
    private bool SeamRuns(int i, Side side) =>
        _spec.Seam && (i < 2 * (CornerSegments + 1) || side == Side.Bottom);

    /// <summary>
    /// A wall with the seam cut along its middle (<see cref="BoxSpec.Seam"/>): each half from its chamfer in to the
    /// seam, the seam's walls and its floor, and where the seam stops short of the spine's corners (the top's end and
    /// the bottom's start), its end.
    /// </summary>
    private void SeamedWall(OutlinePoint a, OutlinePoint b, Side side)
    {
        var halfSeam = SeamWidth / 2;
        var surface = SurfaceFor("case");
        var na = new Vector3(a.Normal.X, a.Normal.Y, 0);
        var nb = new Vector3(b.Normal.X, b.Normal.Y, 0);
        var aIn = a.Position - a.Normal * SeamDepth;
        var bIn = b.Position - b.Normal * SeamDepth;
        for (var half = -1; half <= 1; half += 2)
        {
            var frontA = half * (_spec.Depth / 2 - a.Bevel);
            var frontB = half * (_spec.Depth / 2 - b.Bevel);
            var seam = half * halfSeam;
            var inward = new Vector3(0, 0, -half);
            surface.Quad(Metres(a.Position, seam), Metres(a.Position, frontA), Metres(b.Position, frontB), Metres(b.Position, seam), na, na, nb, nb);
            surface.Quad(Metres(a.Position, seam), Metres(aIn, seam), Metres(bIn, seam), Metres(b.Position, seam), inward, inward, inward, inward);
        }

        surface.Quad(Metres(aIn, -halfSeam), Metres(aIn, halfSeam), Metres(bIn, halfSeam), Metres(bIn, -halfSeam), na, na, nb, nb);
        if (side is not (Side.Top or Side.Bottom))
        {
            return;
        }

        var (end, endIn, along) = side == Side.Top
            ? (b.Position, bIn, a.Position - b.Position)
            : (a.Position, aIn, b.Position - a.Position);
        var facing = new Vector3(along.X, along.Y, 0).Normalized();
        surface.Quad(Metres(end, -halfSeam), Metres(end, halfSeam), Metres(endIn, halfSeam), Metres(endIn, -halfSeam), facing, facing, facing, facing);
    }

    /// <summary>
    /// The opening side, from <paramref name="bottom"/> to <paramref name="top"/> and <paramref name="halfDepth"/> either
    /// side of the middle, with the finger recess cut into it (<see cref="BoxSpec.FingerRecess"/>), all plain case: its
    /// front and back halves (<see cref="RecessHalf"/>), and between them the seam (<see cref="BoxSpec.Seam"/>), up the
    /// side, into the recess's ends and along its floor. A reshaped box (A6 shape = "media") moves the case's halves
    /// apart, so the recess keeps its depth and rims, its length follows the case's height, and the seam keeps its width.
    /// </summary>
    private void RecessedOpeningSide(float x, float bottom, float top, float halfDepth, (float Bottom, float Top) recess)
    {
        var halfSeam = _spec.Seam ? SeamWidth / 2 : 0;
        RecessHalf(x, bottom, top, halfDepth, halfSeam, recess, 1);
        RecessHalf(x, bottom, top, halfDepth, halfSeam, recess, -1);
        if (!_spec.Seam)
        {
            return;
        }

        // The seam's profile as (x, y), seen from the front: the side's and the recess's, and that profile the seam's
        // depth further in, which is the seam's floor; the seam's walls join them at either side of the middle.
        var floorX = x - RecessDepth;
        Vector2[] outer =
        [
            new(x, bottom), new(x, recess.Bottom), new(floorX, recess.Bottom), new(floorX, recess.Top), new(x, recess.Top),
            new(x, top),
        ];
        Vector2[] inner =
        [
            new(x - SeamDepth, bottom), new(x - SeamDepth, recess.Bottom - SeamDepth),
            new(floorX - SeamDepth, recess.Bottom - SeamDepth), new(floorX - SeamDepth, recess.Top + SeamDepth),
            new(x - SeamDepth, recess.Top + SeamDepth), new(x - SeamDepth, top),
        ];
        Vector3[] facings = [Vector3.Right, Vector3.Up, Vector3.Right, Vector3.Down, Vector3.Right];
        var surface = SurfaceFor("case");
        for (var k = 0; k < facings.Length; k++)
        {
            var n = facings[k];
            surface.Quad(Metres(inner[k], -halfSeam), Metres(inner[k], halfSeam), Metres(inner[k + 1], halfSeam), Metres(inner[k + 1], -halfSeam), n, n, n, n);
            for (var half = -1; half <= 1; half += 2)
            {
                var z = half * halfSeam;
                var inward = new Vector3(0, 0, -half);
                surface.Quad(Metres(outer[k], z), Metres(outer[k + 1], z), Metres(inner[k + 1], z), Metres(inner[k], z), inward, inward, inward, inward);
            }
        }
    }

    /// <summary>
    /// The front (<paramref name="half"/> 1) or back (-1) half of <see cref="RecessedOpeningSide"/>, from the seam out:
    /// the side round the recess's mouth, and the recess's floor and walls. Seen from the side, the side's outer corners
    /// each fan to the nearer of the mouth's rounded corners, and each straight edge of the mouth pairs with the side's
    /// edge beyond it.
    /// </summary>
    private void RecessHalf(float x, float bottom, float top, float halfDepth, float halfSeam, (float Bottom, float Top) recess, int half)
    {
        // The mouth as (z, y), from the seam at its bottom end round its two rounded corners to the seam at its top end,
        // with its outward normals.
        var reach = halfDepth - RecessRim - RecessRadius;
        var mouth = new List<Vector2> { new(halfSeam, recess.Bottom) };
        var normals = new List<Vector2> { new(0, -1) };
        Vector2[] centres = [new(reach, recess.Bottom + RecessRadius), new(reach, recess.Top - RecessRadius)];
        for (var corner = 0; corner < 2; corner++)
        {
            for (var k = 0; k <= RecessCornerSegments; k++)
            {
                var angle = MathF.PI / 2 * (3 + corner + (float)k / RecessCornerSegments);
                var normal = new Vector2(MathF.Cos(angle), MathF.Sin(angle));
                mouth.Add(centres[corner] + normal * RecessRadius);
                normals.Add(normal);
            }
        }

        mouth.Add(new Vector2(halfSeam, recess.Top));
        normals.Add(new Vector2(0, 1));

        var surface = SurfaceFor("case");
        var outward = Vector3.Right;
        var floorX = x - RecessDepth;

        // The side round the mouth: its four corners (top outer, top by the seam, bottom by the seam, bottom outer), then
        // the mouth.
        var side = surface.Vertices.Count;
        Vector2[] sideCorners = [new(halfDepth, top), new(halfSeam, top), new(halfSeam, bottom), new(halfDepth, bottom)];
        foreach (var p in sideCorners)
        {
            surface.Add(Metres(x, p.Y, half * p.X), outward, Vector2.Zero);
        }

        foreach (var p in mouth)
        {
            surface.Add(Metres(x, p.Y, half * p.X), outward, Vector2.Zero);
        }

        var (topOuter, topSeam, bottomSeam, bottomOuter, m) = (side, side + 1, side + 2, side + 3, side + 4);
        var corners = RecessCornerSegments + 1;
        var last = mouth.Count - 1;
        surface.Triangle(bottomSeam, m, m + 1, outward);
        surface.Triangle(bottomSeam, m + 1, bottomOuter, outward);
        for (var k = 1; k < corners; k++)
        {
            surface.Triangle(bottomOuter, m + k, m + k + 1, outward);
        }

        surface.Triangle(bottomOuter, m + corners, m + corners + 1, outward);
        surface.Triangle(bottomOuter, m + corners + 1, topOuter, outward);
        for (var k = corners + 1; k < last - 1; k++)
        {
            surface.Triangle(topOuter, m + k, m + k + 1, outward);
        }

        surface.Triangle(topOuter, m + last - 1, m + last, outward);
        surface.Triangle(topOuter, m + last, topSeam, outward);

        // The floor, a convex fan.
        var floor = surface.Vertices.Count;
        foreach (var p in mouth)
        {
            surface.Add(Metres(floorX, p.Y, half * p.X), outward, Vector2.Zero);
        }

        for (var k = 1; k < last; k++)
        {
            surface.Triangle(floor, floor + k, floor + k + 1, outward);
        }

        // The walls, facing into the recess, smooth round its corners.
        for (var k = 0; k < last; k++)
        {
            var (p, q) = (mouth[k], mouth[k + 1]);
            var np = new Vector3(0, -normals[k].Y, -half * normals[k].X);
            var nq = new Vector3(0, -normals[k + 1].Y, -half * normals[k + 1].X);
            surface.Quad(Metres(x, p.Y, half * p.X), Metres(x, q.Y, half * q.X), Metres(floorX, q.Y, half * q.X), Metres(floorX, p.Y, half * p.X), np, nq, nq, np);
        }
    }

    // ---- Output ------------------------------------------------------------------------------------------

    private Vector3 Metres(float x, float y, float z) => new(x * _scale, y * _scale, z * _scale);

    /// <summary>A point seen from the front, <paramref name="z"/> from the middle of the depth.</summary>
    private Vector3 Metres(Vector2 p, float z) => Metres(p.X, p.Y, z);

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

    private ArrayMesh ToMesh(out int triangles)
    {
        var s = _spec;
        var mesh = new ArrayMesh();
        triangles = 0;

        // Slots first, then the case, so every template lists its materials in the same order.
        _order.Sort((a, b) => Rank(a).CompareTo(Rank(b)));
        foreach (var name in _order)
        {
            var surface = _surfaces[name];
            var arrays = new Godot.Collections.Array();
            arrays.Resize((int)Mesh.ArrayType.Max);
            arrays[(int)Mesh.ArrayType.Vertex] = surface.Vertices.ToArray();
            arrays[(int)Mesh.ArrayType.Normal] = surface.Normals.ToArray();
            arrays[(int)Mesh.ArrayType.TexUV] = surface.Uvs.ToArray();
            arrays[(int)Mesh.ArrayType.Index] = surface.Indices.ToArray();
            mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
            triangles += surface.Indices.Count / 3;

            var isSlot = name != "case";
            var material = new StandardMaterial3D
            {
                ResourceName = name,
                AlbedoColor = isSlot ? s.SlotColour ?? Colors.White : s.CaseColour,
                Roughness = isSlot ? s.ArtRoughness : s.CaseRoughness,
                Metallic = 0,
            };
            if (name == s.LowerSlot && s.TestCardOnLowerSlot)
            {
                material.AlbedoTexture = ImageTexture.CreateFromImage(TestCard());
            }

            if (isSlot)
            {
                // The face's aspect ratio (A7), so a loader needn't measure the slot mesh.
                material.SetMeta("extras", new Godot.Collections.Dictionary { ["aspect"] = SlotAspect(s, name) });
            }

            var index = mesh.GetSurfaceCount() - 1;
            mesh.SurfaceSetMaterial(index, material);
            mesh.SurfaceSetName(index, name);
        }

        return mesh;

        static int Rank(string name) => name switch
        {
            "cover" or "label" => 0,
            "spine" => 1,
            "back" => 2,
            "case" => 4,
            _ => 3,
        };
    }

    /// <summary>
    /// A 16:9 test card: seven colour bars over a strip of greys and a checker, so a slot showing its authored texture
    /// is obvious in a capture.
    /// </summary>
    public static Image TestCard()
    {
        const int Width = 256;
        const int Height = 144;
        Color[] bars = [new("#C0C0C0"), new("#C0C000"), new("#00C0C0"), new("#00C000"), new("#C000C0"), new("#C00000"), new("#0000C0")];
        var image = Image.CreateEmpty(Width, Height, false, Image.Format.Rgb8);
        for (var y = 0; y < Height; y++)
        {
            for (var x = 0; x < Width; x++)
            {
                Color colour;
                if (y < Height * 2 / 3)
                {
                    colour = bars[x * bars.Length / Width];
                }
                else if (y < Height * 5 / 6)
                {
                    colour = Color.FromHsv(0, 0, x * 5 / Width / 4f);
                }
                else
                {
                    colour = (x / 16 + y / 12) % 2 == 0 ? Colors.White : new Color("#101010");
                }

                image.SetPixel(x, y, colour);
            }
        }

        image.GenerateMipmaps();
        return image;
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
            Uvs.Add(new Vector2(Math.Clamp(uv.X, 0, 1), Math.Clamp(uv.Y, 0, 1)));
        }

        /// <summary>Counter-clockwise seen from outside; Godot's front faces wind clockwise, so it's stored reversed.</summary>
        public void Triangle(int a, int b, int c)
        {
            Indices.Add(a);
            Indices.Add(c);
            Indices.Add(b);
        }

        /// <summary>A triangle wound to face <paramref name="facing"/>, whichever way its corners are listed.</summary>
        public void Triangle(int a, int b, int c, Vector3 facing)
        {
            var normal = (Vertices[b] - Vertices[a]).Cross(Vertices[c] - Vertices[a]);
            if (normal.Dot(facing) >= 0)
            {
                Triangle(a, b, c);
            }
            else
            {
                Triangle(a, c, b);
            }
        }

        /// <summary>
        /// A quad of plain case (no UVs) from its corners in order round it, with their normals, wound to face their
        /// sum: two triangles, a to c the diagonal.
        /// </summary>
        public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector3 na, Vector3 nb, Vector3 nc, Vector3 nd)
        {
            var v = Vertices.Count;
            Add(a, na, Vector2.Zero);
            Add(b, nb, Vector2.Zero);
            Add(c, nc, Vector2.Zero);
            Add(d, nd, Vector2.Zero);
            var facing = na + nb + nc + nd;
            Triangle(v, v + 1, v + 2, facing);
            Triangle(v, v + 2, v + 3, facing);
        }
    }
}
