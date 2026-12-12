using System;
using System.Collections.Generic;
using Godot;
using static Launcher.App.Tools.ModelPart;

namespace Launcher.App.Tools;

/// <summary>
/// Builds memory-card's <c>fds_case</c> (A7, "The Famicom Disk System case"): a Disk System game in its shop's box, from
/// photographs of the packaging (pony.velvet.jp's, Jesse Freeman's) and of a disk card (Evan-Amos's, on Wikimedia
/// Commons). The box is soft, smoky, see-through plastic, its lid tucked in at the back under a round seal, a barcode
/// sticker on its back. In it, the disk card's hard clear case, whose printing ScreenScraper's art of Disk System games
/// is: the insert inside its front (the cover, nearly square), the index card inside its back (the back slot: ファミリー
/// コンピュータ ディスクカード and the game's A and B sides) and the strip folded over its top (the spine slot). Below the
/// insert and the index card, the yellow disk card's foot shows, NINTENDO moulded in it, and on its back a label; its
/// upper half is in a paper sleeve. The box held the manual too, in front of the case; it isn't drawn, as no art shows
/// it and it would hide the case. One static mesh, no clips, so the grid batches it; its plastic is see-through (glTF's
/// alpha BLEND), drawn by the clear pass (A7 See-through materials).
/// <para>
/// ScreenScraper's backs and spines of these cases are scanned upside down, so the back's and the spine's faces show
/// their art turned (their UVs run from the face's bottom right), and the back's own picture is stored turned too
/// (fds_case_print.py). Millimetres: x across from the middle, y up from the box's foot, z out of its front. The box is
/// sized by the packaging's photographs and the protectors made for it (about 0.9 as wide as high), the case by its own
/// (88 x 98 x 9.5), the disk card as the console theme's (76 x 90 x 3), and the art's faces by the scans' proportions.
/// </para>
/// </summary>
public static class FdsCaseBuilder
{
    // The outer box, its plastic Wall thick, chamfered round its front and back.
    private const float Width = 91;
    private const float Height = 101;
    private const float Depth = 15;
    private const float Bevel = 0.8f;
    private const float Wall = 0.6f;

    // The disk card's case, in the middle of the box's depth, standing on its floor; its plastic CaseWall thick.
    private const float CaseWidth = 87;
    private const float CaseHeight = 98;
    private const float CaseDepth = 9.5f;
    private const float CaseBevel = 1;
    private const float CaseWall = 1.2f;

    // The case's printing, inside its front, back and top: as wide as fits, as high (or deep) as ScreenScraper's scans
    // make it (a 635 x 640 cover, a 680 x 481 back, a 680 x 49 spine), the insert and the index card below its top.
    private const float CardWidth = 84;
    private const float InsertHeight = CardWidth * 640 / 635f;
    private const float IndexHeight = CardWidth * 481 / 680f;
    private const float StripDepth = CardWidth * 49 / 680f;
    private const float CardTopGap = 1.6f;
    private const float Paper = 0.3f;

    // The disk card, in the middle of the case's depth; its foot is the picture fds_case_print.py draws
    // (fds_case_band.png) on both sides, and its label on its back is that picture's (fds_case_label.png). Its sleeve
    // covers it from SleeveBottom up, and a little over its top.
    private const float DiskWidth = 76;
    private const float DiskHeight = 90;
    private const float DiskThickness = 3;
    private const float Foot = 14;
    private const float LabelWidth = 64;
    private const float LabelHeight = 26;
    private const float LabelLift = 13.2f;
    private const float SleeveWidth = 79;
    private const float SleeveBottom = 44;

    // Each part's front, from the box's front back. The stickers on its back are the model's back, so its bounds are
    // centred (A7); the plastic is their thickness in front of them.
    private const float BoxFront = Depth / 2;
    private const float CaseFront = CaseDepth / 2;
    private const float InsertFace = CaseFront - CaseWall;
    private const float DiskFront = DiskThickness / 2;
    private const float DiskBack = -DiskThickness / 2;
    private const float IndexFace = -InsertFace;
    private const float CaseBack = -CaseFront;
    private const float StickerFace = -Depth / 2;
    private const float BoxBack = StickerFace + 0.12f;

    // Each part's foot and top.
    private const float CaseBottom = Wall + 0.4f;
    private const float CaseTop = CaseBottom + CaseHeight;
    private const float CardTop = CaseTop - CardTopGap;
    private const float InsertBottom = CardTop - InsertHeight;
    private const float IndexBottom = CardTop - IndexHeight;
    private const float StripFace = CaseTop - CaseWall;
    private const float DiskBottom = CaseBottom + CaseWall + 0.2f;
    private const float DiskTop = DiskBottom + DiskHeight;
    private const float FootTop = DiskBottom + Foot;

    // The lid's flap, tucked in inside the back from the top to FlapBottom, its tongue in the middle under the seal; the
    // seal and the barcode sticker, on the back, read from behind (the barcode at the bottom left).
    private const float FlapBottom = Height - 13;
    private const float TongueDepth = 6;
    private const float SealRadius = 6.5f;
    private const int SealSegments = 24;
    private static readonly Rect2 Barcode = new(7.5f, 6, 34, 15);

    private const float PaperRoughness = 0.7f;
    private const float Scale = 1 / Height;

    // The texture of the case and the plastic: the printing fds_case_print.py draws, each at its own size, then the
    // colours' swatches.
    private const int AtlasWidth = 1024;
    private const int AtlasHeight = 256;
    private const int SwatchSide = 32;
    private static readonly Rect2I BandRegion = new(0, 0, 608, 112);
    private static readonly Rect2I LabelRegion = new(0, 124, 320, 130);
    private static readonly Rect2I BarcodeRegion = new(624, 0, 272, 120);
    private static readonly Rect2I SealRegion = new(912, 0, 104, 104);

    // The colours (sRGB), in Colours' order. A see-through one's alpha is how much of what's behind it it hides.
    private const int Shell = 0;
    private const int ShellEdge = 1;
    private const int PaperColour = 2;
    private const int SleeveColour = 3;
    private const int FaceSmoke = 4;
    private const int WallSmoke = 5;
    private const int FlapSmoke = 6;
    private const int CaseClear = 7;
    private const int CaseRim = 8;

    private static readonly Color[] Colours =
    [
        new("#F3B700"),         // the disk card's shell, as the console theme's Famicom Disk System card has it
        new("#C98F00"),         // its edges, seen side on
        new("#F1EFE9"),         // paper: the insert's and the index card's edges
        new("#E9E6DD"),         // the sleeve
        new("#5E5D5B", 0.16f),  // the box's front and back: a light smoke
        new("#55534F", 0.28f),  // its walls and chamfers
        new("#4F4E4C", 0.25f),  // the flap, a second layer inside its back
        new("#C9D3D9", 0.08f),  // the case's clear walls
        new("#E2E8EC", 0.28f),  // the light rim its chamfers make
    ];

    public static Node3D Build(out int triangles)
    {
        var part = new ModelPart(Scale);

        // The case's printing first: from the front, the insert hides the disk card from the depth test, and from the
        // back, the index card does.
        Insert(part);
        IndexCard(part);
        Strip(part);
        Disk(part);
        PaperEdges(part);
        Stickers(part);

        // The see-through parts: the case, then the flap, then the box, so each is blended over what's behind it.
        Case(part);
        Flap(part);
        Box(part);

        var root = new Node3D { Name = "fds_case" };
        var mesh = part.Instance("box", Materials(), Vector3.Zero);
        root.AddChild(mesh);
        mesh.Owner = root;
        triangles = part.Triangles;
        return root;
    }

    /// <summary>The insert, inside the case's front: the cover slot.</summary>
    private static void Insert(ModelPart part)
    {
        var (x0, x1) = (-CardWidth / 2, CardWidth / 2);
        part.Quad("cover", [At(x0, InsertBottom, InsertFace), At(x1, InsertBottom, InsertFace), At(x1, CardTop, InsertFace), At(x0, CardTop, InsertFace)],
            Vector3.Back, p => new Vector2((p.X - x0) / CardWidth, (CardTop - p.Y) / InsertHeight));
    }

    /// <summary>The index card, inside the case's back: the back slot, its art turned (upright from behind, it would run from the face's top left, where +x is).</summary>
    private static void IndexCard(ModelPart part)
    {
        var (x0, x1) = (-CardWidth / 2, CardWidth / 2);
        part.Quad("back", [At(x0, IndexBottom, IndexFace), At(x1, IndexBottom, IndexFace), At(x1, CardTop, IndexFace), At(x0, CardTop, IndexFace)],
            Vector3.Forward, p => new Vector2((p.X - x0) / CardWidth, (p.Y - IndexBottom) / IndexHeight));
    }

    /// <summary>The strip over the case's top, inside it: the spine slot, its art turned (upright from the front, it would run from the face's back left).</summary>
    private static void Strip(ModelPart part)
    {
        var (x0, x1, z0, z1) = (-CardWidth / 2, CardWidth / 2, -StripDepth / 2, StripDepth / 2);
        part.Quad("spine", [At(x0, StripFace, z0), At(x1, StripFace, z0), At(x1, StripFace, z1), At(x0, StripFace, z1)],
            Vector3.Up, p => new Vector2((x1 - p.X) / CardWidth, (z1 - p.Z) / StripDepth));
    }

    /// <summary>
    /// The disk card between them: its foot on both sides, below the insert and the index card, and its label on its back,
    /// the rest of its back and its edges its yellow. The rest of its front is hidden by the insert, and its top by the sleeve.
    /// </summary>
    private static void Disk(ModelPart part)
    {
        var (x0, x1) = (-DiskWidth / 2, DiskWidth / 2);
        part.Quad("case", [At(x0, DiskBottom, DiskFront), At(x1, DiskBottom, DiskFront), At(x1, FootTop, DiskFront), At(x0, FootTop, DiskFront)],
            Vector3.Back, p => InAtlas(BandRegion, (p.X - x0) / DiskWidth, (FootTop - p.Y) / Foot));
        part.Quad("case", [At(x0, DiskBottom, DiskBack), At(x1, DiskBottom, DiskBack), At(x1, FootTop, DiskBack), At(x0, FootTop, DiskBack)],
            Vector3.Forward, p => InAtlas(BandRegion, (x1 - p.X) / DiskWidth, (FootTop - p.Y) / Foot));
        part.Rectangle(new Vector2(x0, FootTop), new Vector2(x1, DiskTop), DiskBack, Vector3.Forward, Swatch(Shell));

        var (l0, l1, bottom, top, z) = (-LabelWidth / 2, LabelWidth / 2, DiskBottom + LabelLift, DiskBottom + LabelLift + LabelHeight, DiskBack - 0.05f);
        part.Quad("case", [At(l0, bottom, z), At(l1, bottom, z), At(l1, top, z), At(l0, top, z)],
            Vector3.Forward, p => InAtlas(LabelRegion, (l1 - p.X) / LabelWidth, (top - p.Y) / LabelHeight));
        part.Slab(new Vector3(x0, DiskBottom, DiskBack), new Vector3(x1, DiskTop, DiskFront), 0, 0, true, Swatch(ShellEdge), default, default);
    }

    /// <summary>The paper's edges, which show through the case's sides: the insert's, the index card's and the sleeve round the card.</summary>
    private static void PaperEdges(ModelPart part)
    {
        var paper = Swatch(PaperColour);
        part.Slab(new Vector3(-CardWidth / 2, InsertBottom, InsertFace - Paper), new Vector3(CardWidth / 2, CardTop, InsertFace), 0, 0, true,
            paper, default, default);
        part.Slab(new Vector3(-CardWidth / 2, IndexBottom, IndexFace), new Vector3(CardWidth / 2, CardTop, IndexFace + Paper), 0, 0, true,
            paper, default, default);
        part.Slab(new Vector3(-SleeveWidth / 2, SleeveBottom, DiskBack - Paper), new Vector3(SleeveWidth / 2, DiskTop + 1, DiskFront + Paper),
            0, 0, true, Swatch(SleeveColour), default, default);
    }

    /// <summary>
    /// On the box's back, outside it: the round seal over the flap's tongue, and the barcode sticker, each its picture,
    /// reading the right way round from behind (where +x is on the left).
    /// </summary>
    private static void Stickers(ModelPart part)
    {
        const float Z = StickerFace;
        var centre = new Vector2(0, FlapBottom - 1.5f);
        for (var i = 0; i < SealSegments; i += 2)
        {
            part.Quad("case", [At(centre, Z), At(SealPoint(centre, i), Z), At(SealPoint(centre, i + 1), Z), At(SealPoint(centre, i + 2), Z)],
                Vector3.Forward, p => InAtlas(SealRegion, 0.5f - (p.X - centre.X) / (2 * SealRadius), 0.5f - (p.Y - centre.Y) / (2 * SealRadius)));
        }

        var (x0, x1, y0, y1) = (Barcode.Position.X, Barcode.End.X, Barcode.Position.Y, Barcode.End.Y);
        part.Quad("case", [At(x0, y0, Z), At(x1, y0, Z), At(x1, y1, Z), At(x0, y1, Z)], Vector3.Forward,
            p => InAtlas(BarcodeRegion, (x1 - p.X) / Barcode.Size.X, (y1 - p.Y) / Barcode.Size.Y));
    }

    private static Vector2 SealPoint(Vector2 centre, int i) => Around(centre, Mathf.Tau * i / SealSegments, SealRadius);

    /// <summary>
    /// The disk card's case: its clear walls, and the chamfers round its front and back, a light rim round the insert and
    /// the index card. Its front and back aren't drawn: through the box's smoke and its own, the art would only dim.
    /// </summary>
    private static void Case(ModelPart part) =>
        part.Slab(new Vector3(-CaseWidth / 2, CaseBottom, CaseBack), new Vector3(CaseWidth / 2, CaseTop, CaseFront), CaseBevel, CaseBevel, true,
            Swatch(CaseClear), Swatch(CaseRim), Swatch(CaseRim), "plastic");

    /// <summary>The lid's flap, tucked in inside the box's back: a band below its top, and the tongue under the seal.</summary>
    private static void Flap(ModelPart part)
    {
        const float Z = BoxBack + Wall;
        var (x0, x1, top, uv) = (-Width / 2 + Wall, Width / 2 - Wall, Height - Wall, Swatch(FlapSmoke));
        part.Quad([At(x0, FlapBottom, Z), At(x1, FlapBottom, Z), At(x1, top, Z), At(x0, top, Z)], Vector3.Forward, uv, "plastic");
        part.Quad([At(-11, FlapBottom, Z), At(11, FlapBottom, Z), At(8, FlapBottom - TongueDepth, Z), At(-8, FlapBottom - TongueDepth, Z)],
            Vector3.Forward, uv, "plastic");
    }

    /// <summary>The outer box: a light smoke on its front and back, more on its walls and chamfers.</summary>
    private static void Box(ModelPart part)
    {
        var (min, max, wall, face) = (new Vector3(-Width / 2, 0, BoxBack), new Vector3(Width / 2, Height, BoxFront), Swatch(WallSmoke), Swatch(FaceSmoke));
        part.Slab(min, max, Bevel, Bevel, true, wall, wall, wall, "plastic");
        part.Rectangle(new Vector2(min.X + Bevel, Bevel), new Vector2(max.X - Bevel, Height - Bevel), BoxFront, Vector3.Back, face, "plastic");
        part.Rectangle(new Vector2(min.X + Bevel, Bevel), new Vector2(max.X - Bevel, Height - Bevel), BoxBack, Vector3.Forward, face, "plastic");
    }

    /// <summary>
    /// The materials: the three slots, the case's paper, stickers and disk card, and the see-through plastic, the last two
    /// sharing one texture. The back's own picture is a blank index card, for a game with no back scan; a game with no
    /// spine scan shows white paper.
    /// </summary>
    private static Dictionary<string, Material> Materials()
    {
        var atlas = ImageTexture.CreateFromImage(Atlas());
        return new Dictionary<string, Material>(StringComparer.Ordinal)
        {
            ["cover"] = Slot("cover", CardWidth / InsertHeight, null, PaperRoughness),
            ["back"] = Slot("back", CardWidth / IndexHeight, ImageTexture.CreateFromImage(LoadPrint("fds_case_index.png")), PaperRoughness),
            ["spine"] = Slot("spine", CardWidth / StripDepth, null, PaperRoughness),
            ["case"] = new StandardMaterial3D { ResourceName = "case", AlbedoColor = Colors.White, AlbedoTexture = atlas, Roughness = 0.5f, Metallic = 0 },
            ["plastic"] = new StandardMaterial3D
            {
                ResourceName = "plastic",
                AlbedoColor = Colors.White,
                AlbedoTexture = atlas,
                Roughness = 0.2f,
                Metallic = 0,
                Transparency = BaseMaterial3D.TransparencyEnum.Alpha,
            },
        };
    }

    /// <summary>The texture: the printing, each picture in its region, the shell's yellow round them, and the swatches.</summary>
    private static Image Atlas()
    {
        var image = Image.CreateEmpty(AtlasWidth, AtlasHeight, false, Image.Format.Rgba8);
        image.Fill(Colours[Shell]);
        Print(image, "fds_case_band.png", BandRegion);
        Print(image, "fds_case_label.png", LabelRegion);
        Print(image, "fds_case_barcode.png", BarcodeRegion);
        Print(image, "fds_case_seal.png", SealRegion);
        for (var i = 0; i < Colours.Length; i++)
        {
            image.FillRect(SwatchRect(i), Colours[i]);
        }

        return image;
    }

    /// <summary>One of fds_case_print.py's pictures, into its region.</summary>
    private static void Print(Image atlas, string file, Rect2I region)
    {
        var picture = LoadPrint(file);
        picture.Convert(Image.Format.Rgba8);
        if (picture.GetSize() != region.Size)
        {
            picture.Resize(region.Size.X, region.Size.Y, Image.Interpolation.Lanczos);
        }

        atlas.BlitRect(picture, new Rect2I(Vector2I.Zero, region.Size), region.Position);
    }

    /// <summary>One of fds_case_print.py's pictures, from tools/console-models/.</summary>
    private static Image LoadPrint(string file) =>
        Image.LoadFromFile(System.IO.Path.GetFullPath(System.IO.Path.Combine(ProjectSettings.GlobalizePath("res://"), "..", "tools", "console-models", file)));

    private static Rect2I SwatchRect(int index) => new(336 + index * (SwatchSide + 8), 160, SwatchSide, SwatchSide);

    /// <summary>A colour's UV: the middle of its swatch, so a face of it is that colour at any distance.</summary>
    private static Vector2 Swatch(int index) =>
        new((SwatchRect(index).Position.X + SwatchSide / 2f) / AtlasWidth, (SwatchRect(index).Position.Y + SwatchSide / 2f) / AtlasHeight);

    /// <summary>A point of a region's picture, from <paramref name="u"/> across it and <paramref name="v"/> down it, its edge pixels' middles at 0 and 1.</summary>
    private static Vector2 InAtlas(Rect2I region, float u, float v) =>
        new((region.Position.X + 0.5f + Math.Clamp(u, 0, 1) * (region.Size.X - 1)) / AtlasWidth,
            (region.Position.Y + 0.5f + Math.Clamp(v, 0, 1) * (region.Size.Y - 1)) / AtlasHeight);
}
