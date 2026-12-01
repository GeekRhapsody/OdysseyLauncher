using System;
using System.Collections.Generic;
using Godot;

namespace Launcher.App.Tools;

/// <summary>
/// A jewel case's measurements and looks (<see cref="JewelCaseBuilder"/>), in millimetres. Its art's rectangles are where
/// each slot's art lies on its face, in that face's own millimetres: the cover's x from the case's left (hinge) edge as
/// the front shows it; the back's x from the left as the back shows it (the case's right edge); the spine's x forward from
/// the case's back face; each y up from the case's bottom. A rectangle larger than its face shows the art's middle, its
/// edges hidden under the chamfers; one smaller than its face sits in a surround of plain case.
/// </summary>
/// <param name="Depth">The whole case's depth, the closed lid's front included.</param>
/// <param name="BaseDepth">The base's: from the back to the seam, where the lid closes on it and the tray is.</param>
/// <param name="LidLeft">The lid's left edge, from the case's: the lid is the case's front from there to its right edge.</param>
/// <param name="Strip">The tray's strip down the hinge side, from the case's left edge.</param>
/// <param name="SeamChamfer">The chamfer on both sides of the seam, so the groove where the lid meets the base is twice as wide.</param>
/// <param name="HingeWall">The base's wall up the hinge side to the lid's front, its outside in front of the spine.</param>
/// <param name="Arm">The lid's hinge arms' height: they run over the strip's ends, from the hinge to the lid.</param>
/// <param name="StripRise">How far the strip's top stands over the seam.</param>
/// <param name="TrayInset">The tray's edges, from the case's top, bottom and opening side: the rim of the base's walls round it.</param>
/// <param name="Band">A picture for the strip's top, a file in <c>tools/console-models/</c>, instead of its ribs.</param>
public sealed record JewelCaseSpec(
    string Id,
    float Width,
    float Depth,
    float BaseDepth,
    float LidLeft,
    (float Left, float Right) Strip,
    Rect2 Cover,
    Rect2 Back,
    Rect2 Spine,
    JewelCaseColours Colours,
    float Bevel = 0.8f,
    float SeamChamfer = 0.8f,
    float HingeWall = 0.6f,
    float Arm = 0.9f,
    float StripRise = 0.6f,
    float TrayInset = 1.6f,
    float CaseRoughness = 0.2f,
    string? Band = null);

/// <summary>
/// A jewel case's colours (sRGB). Clear plastic isn't drawn (alpha isn't honoured, A7), so each part is the colour it
/// shows: the plastic seen on edge (the chamfers round the case's front and back, the lid's walls, the rim round the
/// tray); the clear plastic with the tray behind it (the base's walls, round the cover's and the back's art); the seam
/// where the lid meets the base; the hinge side round the spine and in front of it; the tray and its hub; and the disc's
/// data side and edge.
/// </summary>
public sealed record JewelCaseColours(
    Color Edge,
    Color Clear,
    Color Seam,
    Color SpineSurround,
    Color HingeFront,
    Color Tray,
    Color Hub,
    Color DiscSide);

/// <summary>
/// Builds memory-card's jewel cases (A7) as real ones are made, from photographs of open ones, each from a
/// <see cref="JewelCaseSpec"/>. The base holds the tray: a strip down the hinge side, which shows through the clear lid
/// (ribbed along its length, or the PAL Dreamcast's moulded band), and beside it the deck, sunk 2 mm below it between the
/// base's walls, round a disc well sunk a little further, whose hub (a raised collar the disc rests on and the teeth that
/// grip its hole) holds the disc. The base's back is the inlay's back, and its hinge side the inlay's spine. The lid is
/// the booklet (the cover; inside, its last page, held by four half-moon tabs on its top and bottom walls), on two hinge
/// arms over the strip where it doesn't reach the hinge, pivoting at the spine edge. The disc's face is the
/// <c>label</c> slot. The lid and the base are each a plain box chamfered round its front and back, with square corners:
/// at a jewel case's size, the shape is what reads.
/// <para>
/// The <c>launch</c> clip swings the lid open on its hinge, then lifts the disc off the hub by its far edge and brings it
/// out towards the camera. No <c>idle</c> or <c>focused</c> clip, so the grid batches every case but the one launching.
/// Each part's mesh is in the model's own space and its node's rest transform is the identity (a pivot node at the
/// hinge or the disc's middle, its child moved back by as much), so the rest pose's bounds are the meshes'.
/// </para>
/// </summary>
public sealed class JewelCaseBuilder
{
    private const float Height = 125;

    // The tray: the deck in a pocket 2 mm under the strip (DeckDrop under the seam, which the strip stands StripRise
    // over); the disc well, a CD's 120 mm and a little, sunk further, nearly meeting the pocket's walls at its top, bottom
    // and right.
    private const float DeckDrop = 1.4f;
    private const float WellDepth = 0.6f;
    private const float WellRadius = 60.4f;

    // The strip's ribs run along it, as a real tray's do. Few and shallow, so the ribs, under a pixel wide in the grid,
    // shade softly instead of glinting as the case moves.
    private const float RibHeight = 0.05f;
    private const float RibPitch = 1.1f;

    // The hub: a raised collar the disc rests on, and inside it, round the disc's 15 mm hole, twelve teeth that reach up
    // through it, a little past its face, round a dark middle a little under the collar. A real hub's teeth are the ends
    // of fingers with slots between them; at a few pixels across, the collar, the teeth and the dark between them are
    // what reads.
    private const float CollarRadius = 12.5f;
    private const float CollarHeight = 0.6f;
    private const int CollarSegments = 20;
    private const float ToothOuter = 7.3f;
    private const float ToothInner = 5.2f;
    private const float ToothRise = 0.15f;
    private const float MiddleDrop = 0.4f;
    private const int Teeth = 12;
    private const float GapDegrees = 8;

    // The disc: 120 mm, its 15 mm hole, 1.2 mm thick, resting on the hub's collar. The well's circle has as many sides.
    private const float DiscRadius = 60;
    private const float HoleRadius = 7.5f;
    private const float DiscThickness = 1.2f;
    private const int DiscSegments = 40;

    // The booklet's tabs: half-moons on the lid's inside, two on its top wall and two on its bottom one, each this far
    // across the case from its side, as a real lid's are.
    private const float TabRadius = 3.5f;
    private const float TabDepth = 0.3f;
    private const int TabSegments = 4;
    private const float TabPlace = 0.18f;

    private const float LaunchSeconds = 1.8f;

    // The palette's colours, in the order Palette() lists them.
    private const int EdgeColour = 0;
    private const int ClearColour = 1;
    private const int SeamColour = 2;
    private const int SpineSurroundColour = 3;
    private const int HingeFrontColour = 4;
    private const int TrayColour = 5;
    private const int HubColour = 6;
    private const int DiscColour = 7;
    private const int PageColour = 8;
    private const int TabColour = 9;

    // The banded case's texture (the PAL Dreamcast's): the band's picture down its left half, as wide as the print draws
    // it, and a column of swatches down its right half, each UV at a swatch's middle.
    private const int AtlasWidth = 256;
    private const int AtlasHeight = 1024;
    private const int Swatch = 64;

    /// <summary>The booklet's last page, inside the lid, and the clear tabs over it.</summary>
    private static readonly Color Page = new("#D9D5CC");
    private static readonly Color Tab = new("#A9ADB4");

    /// <summary>The cases' dark plastic, and a black tray and its hub.</summary>
    private static readonly Color Shell = new("#2A2D35");
    private static readonly Color BlackTray = new("#18191D");
    private static readonly Color GreyHub = new("#3A3B41");

    /// <summary>A disc's data side: a Saturn's or a PlayStation's black, a CD's silver.</summary>
    private static readonly Color BlackDisc = new("#16161A");
    private static readonly Color SilverDisc = new("#A7ABB3");

    /// <summary>
    /// memory-card's jewel cases. Each standard one is a CD jewel case, its plastic the dark shell, a black tray; the PAL
    /// Dreamcast's and Mega-CD's are deeper, their measurements and colours those of their earlier models
    /// (tools/console-models/README.md), their art in a surround of clear plastic, their seam a narrow groove.
    /// </summary>
    public static readonly JewelCaseSpec[] Cases =
    [
        // Saturn (JP): sized by ScreenScraper's Japanese art (a 680 x 680 front, a 792 x 680 back, a 37 x 680 spine), so
        // none of it is cropped: the cover 123.4 square right of a 21.12 mm strip, the back 143.72 x 123.4, the spine the
        // base's wall, 6.71 x 123.4; the lid makes the case a real one's 10.4 deep. A Saturn disc's data side is black.
        new("saturn_jewel_case", 145.32f, 10.4f, 8.31f, 20.32f, (2.2f, 19.92f),
            Cover: new Rect2(21.12f, 0.8f, 123.4f, 123.4f), Back: new Rect2(0.8f, 0.8f, 143.72f, 123.4f), Spine: new Rect2(0.8f, 0.8f, 6.71f, 123.4f),
            Standard(BlackDisc)),

        // Dreamcast (NA/JP), Mega-CD (JP) and the other CD systems: a CD jewel case, 142 x 125 x 10.4, its base a real
        // one's (its spine the base's wall, 6.71 x 123.4, as a CD inlay's spine is) and the cover beside a 15 mm strip.
        // Not sized by any one system's art, so its cover's and back's art span the lid's and the base's outlines, their
        // edges under the chamfers.
        new("jewel_case", 142, 10.4f, 8.31f, 15, (2.2f, 14.6f),
            Cover: new Rect2(15, 0, 127, 125), Back: new Rect2(0, 0, 142, 125), Spine: new Rect2(0.8f, 0.8f, 6.71f, 123.4f),
            Standard(SilverDisc)),

        // PlayStation: sized by ScreenScraper's PAL art (a 680 x 680 front, a 765 x 680 back, a 65 x 680 spine): the
        // cover 123.4 square beside a 16.23 mm hinge strip, the back 138.83 x 123.4, the spine the base's wall, 11.8 x
        // 123.4, deeper than a real case's, which would crop its ends; the lid on it. A PlayStation disc's data side is black.
        new("psx_jewel_case", 140.43f, 15.49f, 13.4f, 15.43f, (2.2f, 15.03f),
            Cover: new Rect2(16.23f, 0.8f, 123.4f, 123.4f), Back: new Rect2(0.8f, 0.8f, 138.83f, 123.4f), Spine: new Rect2(0.8f, 0.8f, 11.8f, 123.4f),
            Standard(BlackDisc)),

        // Dreamcast: the PAL case, a CD case's face, 19 mm deep, its tray an opaque, strong blue whose hinge band, Dreamcast
        // in its moulded panel (tools/console-models/dreamcast_jewel_case_print.py draws it), shows down the front's left
        // between a clear wall and the lid, the lid's seam 3 mm back from the front. Its art is ScreenScraper's PAL scans'
        // (a 640 x 640 front, a 784 x 680 back, an 87 x 680 spine), sized by 300 dpi scans of PAL inserts (Maddog's, on
        // the Internet Archive: a 120.2 x 119.5 mm booklet, a 151.7 x 118.6 mm inlay): the booklet 120 square, 18.4 mm in
        // from the left, the inlay 118.6 high, its back centred and its one spine 0.6 mm in from the back edge, on the
        // base's wall. The depth isn't measured: it's the spine and what a CD jewel case has round its own. Its colours
        // match the owner's photographs. A GD-ROM's data side is silver.
        new("dreamcast_jewel_case", 142, 19, 15.98f, 13.5f, (1.2f, 13.5f),
            Cover: new Rect2(18.4f, 2.5f, 120, 120), Back: new Rect2(2.631f, 3.2f, 118.6f * 784 / 680, 118.6f), Spine: new Rect2(0.6f, 3.2f, 118.6f * 87 / 680, 118.6f),
            new JewelCaseColours(new Color("#A9B6C0"), new Color("#485A78"), new Color("#26334A"), new Color("#485A78"), new Color("#1B417A"),
                new Color("#1B417A"), new Color("#2C5A9E"), SilverDisc),
            Bevel: 0.6f, SeamChamfer: 0.2f, HingeWall: 1.2f, Arm: 1.5f, StripRise: 2.02f, TrayInset: 1.5f, CaseRoughness: 0.3f,
            Band: "dreamcast_jewel_case_band.png"),

        // Mega-CD: the PAL case, the double jewel case European Mega-CD games came in (Sega Retro: "the jewel case quad
        // variation, where one half would be used to store the often large multi-language instruction manuals"),
        // 142 x 125 x 16.5, the front insert covering its face nearly whole under the clear lid, a black tray, the lid's
        // seam 3 mm back from the front. Its art is ScreenScraper's scans' (an 801 x 680 front, a 799 x 680 back, a 73 x
        // 680 spine), the inserts 118 high (the back scan's EAN-13 is 183 of its 680 pixels long, which at the barcode's
        // nominal 31.35 mm makes the scan 116.5 mm high, a jewel case inlay's 118): the front's and the back's centred,
        // the one spine 0.6 mm in from the back edge, on the base's wall. The depth isn't measured: it's the spine and
        // what a CD jewel case has round its own. The lid covers the strip. A CD's data side is silver.
        new("megacd_case", 142, 16.5f, 13.47f, 0.6f, (2.2f, 17),
            Cover: new Rect2(1.5f, 3.5f, 118f * 801 / 680, 118), Back: new Rect2(1.675f, 3.5f, 118f * 799 / 680, 118), Spine: new Rect2(0.6f, 3.5f, 118f * 73 / 680, 118),
            new JewelCaseColours(new Color("#6C727A"), new Color("#1E2024"), new Color("#0B0C0E"), new Color("#141518"), new Color("#141518"),
                new Color("#141518"), GreyHub, SilverDisc),
            Bevel: 0.6f, SeamChamfer: 0.2f, CaseRoughness: 0.3f),
    ];

    private readonly JewelCaseSpec _spec;
    private readonly float _left;
    private readonly float _right;
    private readonly float _back;
    private readonly float _front;

    /// <summary>The front of the base, where the tray is and the lid closes on it.</summary>
    private readonly float _seam;

    // The tray's levels: the strip's top, the deck, the well's floor, and the hub's collar, where the disc's underside is.
    private readonly float _stripTop;
    private readonly float _deckTop;
    private readonly float _wellFloor;
    private readonly float _seat;

    /// <summary>The disc's (and the well's and hub's) middle: the pocket's.</summary>
    private readonly Vector3 _discCentre;

    /// <summary>The lid's hinge: inside the hinge wall, halfway through the lid.</summary>
    private readonly Vector3 _hinge;

    private readonly float _scale;
    private readonly Image? _band;

    private JewelCaseBuilder(JewelCaseSpec spec)
    {
        _spec = spec;
        (_left, _right) = (-spec.Width / 2, spec.Width / 2);
        (_back, _front) = (-spec.Depth / 2, spec.Depth / 2);
        _seam = _back + spec.BaseDepth;
        _stripTop = _seam + spec.StripRise;
        _deckTop = _seam - DeckDrop;
        _wellFloor = _deckTop - WellDepth;
        _seat = _wellFloor + CollarHeight;
        var pocket = (_left + spec.Strip.Right + _right - spec.TrayInset) / 2;
        _discCentre = new Vector3(pocket, Height / 2, _seat + DiscThickness / 2);
        _hinge = new Vector3(_left + spec.HingeWall, 0, (_seam + _front) / 2);
        _scale = 1 / spec.Width;
        _band = spec.Band is null ? null : Image.LoadFromFile(System.IO.Path.GetFullPath(System.IO.Path.Combine(
            ProjectSettings.GlobalizePath("res://"), "..", "tools", "console-models", spec.Band)));
    }

    public static Node3D Build(JewelCaseSpec spec, out int triangles) => new JewelCaseBuilder(spec).Build(out triangles);

    private Node3D Build(out int triangles)
    {
        var s = _spec;
        var materials = Materials();
        var root = new Node3D { Name = s.Id };

        var tray = new Part(this);
        tray.Slab(new Vector3(_left, 0, _back), new Vector3(_right, Height, _seam), s.SeamChamfer, s.Bevel, false,
            Colour(ClearColour), Colour(SeamColour), Colour(EdgeColour));
        tray.Panel("back", new Rect2(s.Bevel, s.Bevel, s.Width - 2 * s.Bevel, Height - 2 * s.Bevel), s.Back,
            new Vector3(_right, 0, _back), Vector3.Left, Vector3.Forward, Colour(ClearColour));
        tray.Panel("spine", new Rect2(s.Bevel, 0, s.BaseDepth - s.Bevel - s.SeamChamfer, Height), s.Spine,
            new Vector3(_left, 0, _back), Vector3.Back, Vector3.Left, Colour(SpineSurroundColour));
        TrayTop(tray);
        Child(root, tray.Instance("base", materials, Vector3.Zero));

        var lid = new Part(this);
        var lidLeft = _left + s.LidLeft;
        lid.Slab(new Vector3(lidLeft, 0, _seam), new Vector3(_right, Height, _front), s.Bevel, s.SeamChamfer, true,
            Colour(EdgeColour), Colour(EdgeColour), Colour(SeamColour));
        lid.Panel("cover", new Rect2(s.LidLeft + s.Bevel, s.Bevel, s.Width - s.LidLeft - 2 * s.Bevel, Height - 2 * s.Bevel), s.Cover,
            new Vector3(_left, 0, _front), Vector3.Right, Vector3.Back, Colour(ClearColour));
        lid.Rectangle(new Vector2(lidLeft + s.SeamChamfer, s.SeamChamfer), new Vector2(_right - s.SeamChamfer, Height - s.SeamChamfer),
            _seam, Vector3.Forward, Colour(PageColour));
        LidFittings(lid);
        var lidHinge = Child(root, new Node3D { Name = "lid_hinge", Position = _hinge * _scale });
        Child(lidHinge, lid.Instance("lid", materials, -_hinge));

        var disc = new Part(this);
        Disc(disc);
        var discPivot = Child(root, new Node3D { Name = "disc_pivot", Position = _discCentre * _scale });
        Child(discPivot, disc.Instance("disc", materials, -_discCentre));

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
    /// clear of the well and the hub. Under A7's 2 s, after which the emulator starts anyway.
    /// </summary>
    private Animation Launch()
    {
        var clip = new Animation { Length = LaunchSeconds, LoopMode = Animation.LoopModeEnum.None };
        Rotations(clip, "lid_hinge",
            (0, Y(0)), (0.1f, Y(-6)), (0.25f, Y(-35)), (0.4f, Y(-75)), (0.52f, Y(-100)), (0.6f, Y(-108)), (0.7f, Y(-104)), (LaunchSeconds, Y(-105)));
        var rest = _discCentre * _scale;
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
    private Vector3 Tilted(float degrees, float lift)
    {
        var a = Mathf.DegToRad(degrees);
        return (_discCentre + new Vector3(DiscRadius * (MathF.Cos(a) - 1), 0, DiscRadius * MathF.Sin(a) + lift)) * _scale;
    }

    /// <summary>
    /// The tray on the base's front, inside the rim of the base's walls, as the photographs of open cases have it: the
    /// strip standing over the rim, the deck sunk beside it in a pocket, the step between them its wall; the well sunk in
    /// the deck, the hub on its floor; and the base's hinge wall up the spine edge to the lid's front.
    /// </summary>
    private void TrayTop(Part tray)
    {
        var s = _spec;
        var (edge, black) = (Colour(EdgeColour), Colour(TrayColour));
        var (x0, x1, y0, y1) = (_left + s.SeamChamfer, _right - s.TrayInset, s.TrayInset, Height - s.TrayInset);
        var (stripLeft, stripRight) = (_left + s.Strip.Left, _left + s.Strip.Right);

        // The rim, where the base's own front is.
        tray.Rectangle(new Vector2(x0, s.SeamChamfer), new Vector2(_right - s.SeamChamfer, y0), _seam, Vector3.Back, edge);
        tray.Rectangle(new Vector2(x0, y1), new Vector2(_right - s.SeamChamfer, Height - s.SeamChamfer), _seam, Vector3.Back, edge);
        tray.Rectangle(new Vector2(x0, y0), new Vector2(stripLeft, y1), _seam, Vector3.Back, edge);
        tray.Rectangle(new Vector2(x1, y0), new Vector2(_right - s.SeamChamfer, y1), _seam, Vector3.Back, edge);

        // The strip and its sides, down to the rim and, on the right, to the deck.
        if (_band is null)
        {
            tray.Ribs(stripLeft, stripRight, y0, y1, _stripTop, Math.Max(1, (int)MathF.Round((stripRight - stripLeft) / RibPitch)), RibHeight, black);
        }
        else
        {
            tray.Quad("case", [At(stripLeft, y0, _stripTop), At(stripRight, y0, _stripTop), At(stripRight, y1, _stripTop), At(stripLeft, y1, _stripTop)],
                Vector3.Back, p => BandUv((p.X - stripLeft) / (stripRight - stripLeft), (y1 - p.Y) / (y1 - y0)));
        }

        tray.Wall(new Vector2(stripLeft, y1), new Vector2(stripLeft, y0), _seam, _stripTop, Vector3.Left, black);
        tray.Wall(new Vector2(stripLeft, y0), new Vector2(stripRight, y0), _seam, _stripTop, Vector3.Down, black);
        tray.Wall(new Vector2(stripRight, y1), new Vector2(stripLeft, y1), _seam, _stripTop, Vector3.Up, black);
        tray.Wall(new Vector2(stripRight, y0), new Vector2(stripRight, y1), _deckTop, _stripTop, Vector3.Right, black);

        // The pocket's other walls, from the rim down to the deck, facing in.
        tray.Wall(new Vector2(stripRight, y0), new Vector2(x1, y0), _deckTop, _seam, Vector3.Up, black);
        tray.Wall(new Vector2(x1, y1), new Vector2(stripRight, y1), _deckTop, _seam, Vector3.Down, black);
        tray.Wall(new Vector2(x1, y0), new Vector2(x1, y1), _deckTop, _seam, Vector3.Left, black);

        var centre = new Vector2(_discCentre.X, _discCentre.Y);
        tray.Deck(new Vector2(stripRight, y0), new Vector2(x1, y1), centre, WellRadius, _wellFloor, _deckTop, black);
        tray.Circle(centre, WellRadius, _wellFloor, DiscSegments, black);
        Hub(tray);

        // The hinge wall: its outside, as the hinge side shows it in front of the spine, and its top and inside.
        var wall = _left + s.HingeWall;
        var (bottom, top) = (_seam - s.SeamChamfer, _front - s.Bevel);
        tray.Wall(new Vector2(_left, 0), new Vector2(_left, Height), bottom, top, Vector3.Left, Colour(HingeFrontColour));
        tray.Wall(new Vector2(wall, 0), new Vector2(wall, Height), bottom, top, Vector3.Right, edge);
        tray.Wall(new Vector2(_left, 0), new Vector2(wall, 0), bottom, top, Vector3.Down, edge);
        tray.Wall(new Vector2(_left, Height), new Vector2(wall, Height), bottom, top, Vector3.Up, edge);
        tray.Rectangle(new Vector2(_left, 0), new Vector2(wall, Height), top, Vector3.Back, edge);
    }

    /// <summary>
    /// The hub on the well's floor: the collar the disc rests on, and inside it the dark middle and the teeth round the
    /// disc's hole, with gaps between them, standing up through the hole.
    /// </summary>
    private void Hub(Part tray)
    {
        var (grey, black) = (Colour(HubColour), Colour(TrayColour));
        var centre = new Vector2(_discCentre.X, _discCentre.Y);
        var middle = _seat - MiddleDrop;

        // The collar's top reaches a little under the teeth, so its edge's segments leave no gap beside them.
        tray.Circle(centre, ToothOuter, middle, CollarSegments, black);
        for (var i = 0; i < CollarSegments; i++)
        {
            var (a, b) = (Mathf.Tau * i / CollarSegments, Mathf.Tau * (i + 1) / CollarSegments);
            var (outA, outB) = (Around(centre, a, CollarRadius), Around(centre, b, CollarRadius));
            var (inA, inB) = (Around(centre, a, ToothOuter - 0.3f), Around(centre, b, ToothOuter - 0.3f));
            tray.Quad([At(outA, _seat), At(outB, _seat), At(inB, _seat), At(inA, _seat)], Vector3.Back, grey);
            tray.Wall(outA, outB, _wellFloor, _seat, Outward(a, b), grey);
        }

        var top = _seat + DiscThickness + ToothRise;
        var gap = Mathf.DegToRad(GapDegrees);
        for (var i = 0; i < Teeth; i++)
        {
            var (a, b) = (Mathf.Tau * i / Teeth + gap / 2, Mathf.Tau * (i + 1) / Teeth - gap / 2);
            var (inA, inB, outA, outB) = (Around(centre, a, ToothInner), Around(centre, b, ToothInner), Around(centre, a, ToothOuter), Around(centre, b, ToothOuter));
            tray.Quad([At(outA, top), At(outB, top), At(inB, top), At(inA, top)], Vector3.Back, grey);
            tray.Wall(outA, outB, _seat, top, Outward(a, b), grey);
            tray.Wall(inB, inA, middle, top, -Outward(a, b), grey);
            tray.Wall(inA, outA, middle, top, -Tangent(a), grey);
            tray.Wall(outB, inB, middle, top, Tangent(b), grey);

            // The collar's inner edge, down to the middle, in the gap after this tooth.
            var next = Mathf.Tau * (i + 1) / Teeth + gap / 2;
            tray.Wall(Around(centre, b, ToothOuter), Around(centre, next, ToothOuter), middle, _seat, -Outward(b, next), grey);
        }
    }

    /// <summary>
    /// The lid's hinge arms over the strip's ends, where the lid doesn't reach the hinge, and the booklet's tabs on its
    /// inside: half-moons on its top and bottom walls, a little under a fifth of the way across from each side, as a real
    /// lid's are.
    /// </summary>
    private void LidFittings(Part lid)
    {
        var s = _spec;
        var edge = Colour(EdgeColour);
        var armEnd = _left + s.LidLeft + s.Bevel;
        if (armEnd > _hinge.X + 1)
        {
            lid.Cuboid(new Vector3(_hinge.X, 0, _seam + 0.2f), new Vector3(armEnd, s.Arm, _front), edge);
            lid.Cuboid(new Vector3(_hinge.X, Height - s.Arm, _seam + 0.2f), new Vector3(armEnd, Height, _front), edge);
        }

        var tab = Colour(TabColour);
        foreach (var x in (ReadOnlySpan<float>)[_left + TabPlace * s.Width, _right - TabPlace * s.Width])
        {
            lid.HalfMoon(new Vector2(x, s.SeamChamfer), new Vector2(0, 1), TabRadius, _seam, _seam - TabDepth, TabSegments, tab);
            lid.HalfMoon(new Vector2(x, Height - s.SeamChamfer), new Vector2(0, -1), TabRadius, _seam, _seam - TabDepth, TabSegments, tab);
        }
    }

    /// <summary>The disc: its face the label slot (the scan's square across the disc's), its data side and edges the spec's.</summary>
    private void Disc(Part disc)
    {
        var top = _discCentre.Z + DiscThickness / 2;
        var bottom = _discCentre.Z - DiscThickness / 2;
        var side = Colour(DiscColour);
        var centre = new Vector2(_discCentre.X, _discCentre.Y);
        for (var i = 0; i < DiscSegments; i++)
        {
            var (a, b) = (Mathf.Tau * i / DiscSegments, Mathf.Tau * (i + 1) / DiscSegments);
            var (outerA, outerB) = (Around(centre, a, DiscRadius), Around(centre, b, DiscRadius));
            var (innerA, innerB) = (Around(centre, a, HoleRadius), Around(centre, b, HoleRadius));
            disc.Quad("label", [At(outerA, top), At(outerB, top), At(innerB, top), At(innerA, top)], Vector3.Back, LabelUv);
            disc.Quad([At(outerA, bottom), At(outerB, bottom), At(innerB, bottom), At(innerA, bottom)], Vector3.Forward, side);
            disc.Quad([At(outerA, top), At(outerB, top), At(outerB, bottom), At(outerA, bottom)], Outward(a, b), side);
            disc.Quad([At(innerA, top), At(innerB, top), At(innerB, bottom), At(innerA, bottom)], -Outward(a, b), side);
        }
    }

    /// <summary>u across the disc from its left edge, v down from its top: the scan upright.</summary>
    private Vector2 LabelUv(Vector3 p) =>
        new((p.X - _discCentre.X + DiscRadius) / (2 * DiscRadius), (_discCentre.Y + DiscRadius - p.Y) / (2 * DiscRadius));

    /// <summary>The case's colours, in the order of the colour indices.</summary>
    private Color[] Palette()
    {
        var c = _spec.Colours;
        return [c.Edge, c.Clear, c.Seam, c.SpineSurround, c.HingeFront, c.Tray, c.Hub, c.DiscSide, Page, Tab];
    }

    /// <summary>A colour's UV: the middle of its swatch in the palette, or in the banded case's column of swatches.</summary>
    private Vector2 Colour(int index) =>
        _band is null ? CasePalette.Uv(index) : new Vector2((AtlasWidth * 0.75f) / AtlasWidth, (index * Swatch + Swatch / 2f) / AtlasHeight);

    /// <summary>The band's picture's width in the banded case's texture: the print's, at most the texture's left half.</summary>
    private int BandPixels => Math.Min(_band!.GetWidth(), AtlasWidth / 2);

    /// <summary>A point of the band's picture, from <paramref name="across"/> its width and <paramref name="down"/> its length.</summary>
    private Vector2 BandUv(float across, float down) =>
        new((0.5f + across * (BandPixels - 1)) / AtlasWidth, (0.5f + down * (AtlasHeight - 1)) / AtlasHeight);

    /// <summary>The banded case's texture: the band's picture down its left half, its swatches down its right.</summary>
    private Image Atlas(ReadOnlySpan<Color> colours)
    {
        var band = (Image)_band!.Duplicate();
        band.Convert(Image.Format.Rgb8);
        band.Resize(BandPixels, AtlasHeight, Image.Interpolation.Lanczos);
        var image = Image.CreateEmpty(AtlasWidth, AtlasHeight, false, Image.Format.Rgb8);
        image.Fill(_spec.Colours.Tray);
        image.BlitRect(band, new Rect2I(0, 0, band.GetWidth(), band.GetHeight()), Vector2I.Zero);
        for (var i = 0; i < colours.Length; i++)
        {
            image.FillRect(new Rect2I(AtlasWidth / 2, i * Swatch, AtlasWidth / 2, Swatch), colours[i]);
        }

        return image;
    }

    /// <summary>One material a name, shared by every part, so the export has each once.</summary>
    private Dictionary<string, Material> Materials()
    {
        var s = _spec;
        var palette = Palette();
        return new Dictionary<string, Material>(StringComparer.Ordinal)
        {
            ["cover"] = Slot("cover", s.Cover.Size.X / s.Cover.Size.Y, null),
            ["back"] = Slot("back", s.Back.Size.X / s.Back.Size.Y, null),
            ["spine"] = Slot("spine", s.Spine.Size.X / s.Spine.Size.Y, null),
            ["label"] = Slot("label", 1, ImageTexture.CreateFromImage(PlainDisc())),
            ["case"] = new StandardMaterial3D
            {
                ResourceName = "case",
                AlbedoColor = Colors.White,
                AlbedoTexture = ImageTexture.CreateFromImage(_band is null ? CasePalette.Image(palette) : Atlas(palette)),
                Roughness = s.CaseRoughness,
                Metallic = 0,
            },
        };
    }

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
        var image = Image.CreateEmpty(Side, Side, false, Image.Format.Rgb8);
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

    /// <summary>The standard cases' colours: their plastic the dark shell, a black tray and its grey hub.</summary>
    private static JewelCaseColours Standard(Color disc) => new(Shell, Shell, Shell, Shell, Shell, BlackTray, GreyHub, disc);

    private static Vector2 Around(Vector2 centre, float angle, float radius) =>
        new(centre.X + MathF.Cos(angle) * radius, centre.Y + MathF.Sin(angle) * radius);

    private static Vector3 At(Vector2 p, float z) => new(p.X, p.Y, z);

    private static Vector3 At(float x, float y, float z) => new(x, y, z);

    private static Vector3 Outward(float a, float b) => new(MathF.Cos((a + b) / 2), MathF.Sin((a + b) / 2), 0);

    /// <summary>Along the circle, counter-clockwise seen from the front, at <paramref name="angle"/>.</summary>
    private static Vector3 Tangent(float angle) => new(-MathF.Sin(angle), MathF.Cos(angle), 0);

    private Vector3 Mm(float x, float y, float z) => new Vector3(x, y, z) * _scale;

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
    private sealed class Part(JewelCaseBuilder builder)
    {
        private readonly Dictionary<string, Surface> _surfaces = new(StringComparer.Ordinal);
        private readonly List<string> _order = [];

        public int Triangles { get; private set; }

        /// <summary>
        /// A box's sides from <paramref name="min"/> to <paramref name="max"/>, chamfered round its front by
        /// <paramref name="front"/> and round its back by <paramref name="back"/>: its top, bottom and opening walls (and
        /// its hinge wall, with <paramref name="hinge"/>) and the chamfers. Its front and back faces, inside the chamfers,
        /// are the caller's.
        /// </summary>
        public void Slab(Vector3 min, Vector3 max, float front, float back, bool hinge, Vector2 wall, Vector2 frontChamfer, Vector2 backChamfer)
        {
            var (z0, z1) = (min.Z + back, max.Z - front);
            Wall(new Vector2(max.X, min.Y), new Vector2(max.X, max.Y), z0, z1, Vector3.Right, wall);
            Wall(new Vector2(max.X, max.Y), new Vector2(min.X, max.Y), z0, z1, Vector3.Up, wall);
            Wall(new Vector2(min.X, min.Y), new Vector2(max.X, min.Y), z0, z1, Vector3.Down, wall);
            if (hinge)
            {
                Wall(new Vector2(min.X, max.Y), new Vector2(min.X, min.Y), z0, z1, Vector3.Left, wall);
            }

            Chamfers(min, max, max.Z, front, 1, frontChamfer);
            Chamfers(min, max, min.Z, back, -1, backChamfer);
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

        /// <summary>A flat rectangle of plain case at <paramref name="z"/>, from <paramref name="min"/> to <paramref name="max"/>.</summary>
        public void Rectangle(Vector2 min, Vector2 max, float z, Vector3 facing, Vector2 uv) =>
            Quad([At(min, z), At(new Vector2(max.X, min.Y), z), At(max, z), At(new Vector2(min.X, max.Y), z)], facing, uv);

        /// <summary>An upright quad of plain case from <paramref name="a"/> to <paramref name="b"/>, between two depths.</summary>
        public void Wall(Vector2 a, Vector2 b, float bottom, float top, Vector3 facing, Vector2 uv) =>
            Quad([At(a, bottom), At(b, bottom), At(b, top), At(a, top)], facing, uv);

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
                arrays[(int)Mesh.ArrayType.Vertex] = surface.Vertices.ConvertAll(v => v * builder._scale).ToArray();
                arrays[(int)Mesh.ArrayType.Normal] = surface.Normals.ToArray();
                arrays[(int)Mesh.ArrayType.TexUV] = surface.Uvs.ToArray();
                arrays[(int)Mesh.ArrayType.Index] = surface.Indices.ToArray();
                mesh.AddSurfaceFromArrays(Mesh.PrimitiveType.Triangles, arrays);
                mesh.SurfaceSetMaterial(mesh.GetSurfaceCount() - 1, materials[material]);
                mesh.SurfaceSetName(mesh.GetSurfaceCount() - 1, material);
            }

            return new MeshInstance3D { Name = name, Mesh = mesh, Position = offset * builder._scale };
        }

        /// <summary>
        /// The four chamfers round a box's face at <paramref name="z"/>, each from the face's edge, inset by
        /// <paramref name="size"/>, out to the walls, <paramref name="size"/> back from it; the face looks
        /// <paramref name="facing"/> (+1 the front, -1 the back).
        /// </summary>
        private void Chamfers(Vector3 min, Vector3 max, float z, float size, float facing, Vector2 uv)
        {
            if (size <= 0)
            {
                return;
            }

            var w = z - facing * size;
            var (i0, i1, j0, j1) = (min.X + size, max.X - size, min.Y + size, max.Y - size);
            Quad([At(min.X, min.Y, w), At(max.X, min.Y, w), At(i1, j0, z), At(i0, j0, z)], new Vector3(0, -1, facing).Normalized(), uv);
            Quad([At(max.X, min.Y, w), At(max.X, max.Y, w), At(i1, j1, z), At(i1, j0, z)], new Vector3(1, 0, facing).Normalized(), uv);
            Quad([At(max.X, max.Y, w), At(min.X, max.Y, w), At(i0, j1, z), At(i1, j1, z)], new Vector3(0, 1, facing).Normalized(), uv);
            Quad([At(min.X, max.Y, w), At(min.X, min.Y, w), At(i0, j0, z), At(i0, j1, z)], new Vector3(-1, 0, facing).Normalized(), uv);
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
