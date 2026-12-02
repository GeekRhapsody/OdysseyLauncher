"""Memory-card's PlayStation 2 and PSP clamshell templates (godot/themes/memory-card/models/templates/ps2_clamshell.glb,
black, ps2_clamshell_blue.glb, blue, and psp_clamshell.glb, grey).

Sony's PlayStation 2 and PSP game cases share a hull, in different proportions: the case's outer hull, the PSP's one
closed solid with nothing inside it, the PS2's opening at launch (below). Neither is a DVD keep case: their edges are
rounded round the top, the bottom and the opening side (the spine's are crisp, where the clear sleeve folds round it, so
the spine is flat), the two halves meet at a seam round the top, the bottom and the opening side, and the opening side
has a long finger recess, a slot with rounded ends set into the edge between the front's and the back's rims, the seam
running along its floor (the owner's photos of PAL PS2 cases; for where the recesses start and end, a photo of an open
PS2 case on Wikimedia Commons and a retailer's photo of an open PSP case). Each paper insert is sized by ScreenScraper's
scans rather than a ruler, so none of the art is cropped, with the case showing round it at the top, the bottom and the
opening side:
- PS2: a 486 x 680 front and back and a 55 x 680 spine make it 130.8 x 183 x 14.8 mm, and the case 135 x 190 x 14.8 mm
  (a real one is about 14 mm deep). Black plastic, or the later PAL cases' blue.
- PSP: a 398 x 680 front and back and a 59 x 680 spine make it 100.7 x 172 x 14.9 mm, and the case 104 x 180 x 14.9 mm
  (a retailer gives 104 x 178 x 15). The real case is clear; its plastic is a light grey here, a stand-in.
The insert wraps the front, the spine and the back: the `cover`, `spine` and `back` slots, each the hull's own faces,
the front's and the back's reaching round the spine's edges, their UVs projected flat across the insert, the art
spanning it (the default chains). Everything else is `case`. The flat faces are flat-shaded, and only the rounded edges
and corners are smooth. It faces the front, upright, fitted to the model spec (A7): standing on y = 0, centred, the
largest side (the height) 1 m.

The PSP's case is four materials and no texture, within the game template budget.

The PS2's case opens when its game launches (docs/ARCHITECTURE.md A7, "The PlayStation 2 clamshells open"; its build in
tools/console-models/README.md), from a photograph of an open North American case on Wikimedia Commons ("PlayStation 2
Game Case - Inside.jpg", its parts labelled; the PAL cases of its years had the same inside) and a video's still of the
three insides PS2 cases had. The hull is hollowed (1.2 mm plastic) and cut in two: the lid, the front half, which swings
on the spine's front edge, and the base, the back half with the spine's wall. Inside the lid the manual, the cover's art
on its front (a manual's cover is the box's art), held by two clips at the opening side; on the base's inside the tray:
a ring round the disc with four guards at its diagonals, the hub (a collar the disc rests on, teeth through its hole,
the triangular PUSH button) and over the disc the memory card holder's four corner brackets. The disc (a DVD: 120 mm,
1.2 thick) is the `label` slot, the theme's chain ending in the model's own blank silver disc. The plastic, the disc's
data side and the manual's edges are one palette texture's swatches on `case`. Its `launch` clip swings the lid open
past square, overshooting a little, then the hub lets the disc go, and it's lifted out by its far edge and brought up
and out towards the viewer, turning flat to it. Each part is in the model's space under a pivot node (the hinge, the
disc's middle) whose child undoes it, as JewelCaseBuilder's jewel cases are, so the rest pose's bounds are the meshes'
and the grid batches the cases; the nodes' names put the lid first, so it's drawn before the inside it hides
(opening()). Five materials, two textures.

Run from the repo root, once per case:

    blender -b --factory-startup --python tools/console-models/playstation_clamshell.py -- ps2 godot/themes/memory-card/models/templates/ps2_clamshell.glb
    blender -b --factory-startup --python tools/console-models/playstation_clamshell.py -- ps2_blue godot/themes/memory-card/models/templates/ps2_clamshell_blue.glb
    blender -b --factory-startup --python tools/console-models/playstation_clamshell.py -- psp godot/themes/memory-card/models/templates/psp_clamshell.glb
"""

import math
import os
import sys
from dataclasses import dataclass

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amiga import paint as paint_faces, solid  # noqa: E402
from card import smoothed  # noqa: E402
from clip import Pose, ease_out, key, phase, smooth  # noqa: E402
from mega_drive_cartridge import boolean, box, export, join, material, new_object, prism_x, triangles  # noqa: E402

CORNER_SEGMENTS = 4
EDGE_SEGMENTS = 2
RECESS_SEGMENTS = 3

# ---- The opening case (the PS2's), in millimetres: x across (the spine at -x), y back from the front, z up ----------

WALL = 1.2                      # the plastic: the front's and the back's panels, the walls
FPS, LENGTH = 60, 108           # the launch clip: 1.8 s, under A7's 2 s, after which the emulator starts anyway
OPEN = 162.0                    # how far the lid swings open, in degrees: past square, its inside towards the viewer
SEGMENTS = 32                   # round the disc, its hole and the ring

# The disc, a DVD: 120 mm, its 15 mm hole, 1.2 mm thick. Its middle is 71 mm up the case (as in the photograph: low
# down, the memory card holder over it), halfway between the spine's wall and the wall behind the finger recess.
DISC_RADIUS, HOLE_RADIUS, DISC_THICKNESS = 60.0, 7.5, 1.2
DISC_UP = 71.0

# The tray on the back's inside (its floor), each height off the floor towards the front. The hub's collar, which the
# disc rests on: its radius and height (the disc's underside). The ring round the disc: its inside (the disc's edge
# 0.8 mm in from it), its top's outer edge and its foot's (its outer side slopes), and its height (the disc's face 0.4
# over it). Four guards stand on it at its diagonals, each two of its segments long (22.5 degrees), 1.4 mm over it.
COLLAR_RADIUS, SEAT, COLLAR_SEGMENTS = 16.0, 2.4, 16
RING_INNER, RING_TOP, RING_FOOT, RING_HEIGHT = 60.8, 63.0, 64.5, 3.2
GUARD_RISE = 1.4

# The hub's six teeth, standing up through the disc's hole 0.3 mm past its face, round the triangular PUSH button
# (its corners 4.6 mm out), which stands 0.3 mm past them.
TEETH, TOOTH_INNER, TOOTH_OUTER, TOOTH_GAP, TOOTH_RISE = 6, 5.6, 7.2, 20.0, 0.3
BUTTON_RADIUS, BUTTON_RISE = 4.6, 0.6

# The memory card holder over the disc: a card's place, 57 x 44 mm (lying on its side, as in the photograph), held at
# its corners by four L brackets, their arms 12 and 9 mm long and 1.2 thick, 3.5 mm high; its bottom 4 mm over the ring.
HOLDER_WIDTH, HOLDER_HEIGHT, HOLDER_ARMS, HOLDER_RISE = 57.0, 44.0, (12.0, 9.0), 3.5

# The manual in the lid: 120 mm wide, as tall as the cover's proportions make it, 2 mm thick, centred on the disc's
# line; two clips at the opening side hold it, each 22 x 8 mm and 0.8 thick over it, 14 mm in from its top and bottom.
MANUAL_WIDTH, MANUAL_THICKNESS = 120.0, 2.0
CLIP_LENGTH, CLIP_WIDTH, CLIP_THICKNESS, CLIP_IN = 22.0, 8.0, 0.8, 14.0

# The case's colours, one palette texture's swatches (16 pixels each, four to a row, each face's UVs at its swatch's
# middle: one colour at any distance): the plastic, the disc's data side and edge (a DVD's silver), the manual's pages.
PLASTIC, SILVER, PAGES = 0, 1, 2
SILVER_COLOUR, PAGES_COLOUR = "#A7ABB3", "#D9D5CC"


@dataclass(frozen=True)
class Case:
    """A case's measurements, in millimetres."""
    name: str
    height: float
    width: float
    border: float               # the case showing above and below the insert
    front: tuple                # the front scan's size in pixels (the back's is cropped to it)
    spine: tuple                # the spine scan's
    recess: tuple               # where the finger recess starts and ends up the case
    colour: str                 # the case's plastic
    roughness: float
    corners: tuple = (2.5, 4.0)  # the corners' radii seen from the front: the spine's side, the opening side's
    edge: float = 1.5           # the rounded edges round the front and the back, at the top, the bottom and the opening side
    spine_edge: float = 0.3     # the spine's edges, where the sleeve folds round: the spine's corners blend from one to the other
    recess_depth: float = 3.0
    recess_rim: float = 1.0     # the flat rim each side of the recess, beyond the rounded edges
    recess_radius: float = 2.0  # the recess's ends' corners, seen from the side
    seam: tuple = (0.5, 0.4)    # the seam between the halves: its width and its depth
    opens: bool = False         # a lid, a tray and a disc, opening at launch (the PS2's)

    @property
    def insert_height(self):
        return self.height - 2 * self.border

    @property
    def insert_width(self):
        return self.insert_height * self.front[0] / self.front[1]

    @property
    def depth(self):
        """The spine scan's proportions: the insert's spine as deep as the case."""
        return self.insert_height * self.spine[0] / self.spine[1]


CASES = {
    "ps2": Case("PS2 clamshell", 190.0, 135.0, 3.5, (486, 680), (55, 680), (50.0, 140.0), "#111114", 0.4, opens=True),
    "ps2_blue": Case("PS2 clamshell (blue)", 190.0, 135.0, 3.5, (486, 680), (55, 680), (50.0, 140.0), "#2A55B5", 0.4,
                     opens=True),
    "psp": Case("PSP clamshell", 180.0, 104.0, 4.0, (398, 680), (59, 680), (40.0, 145.0), "#A4A8AE", 0.25),
}


def corner_points(case):
    """The outline's points seen from the front, anticlockwise from the bottom right: (corner centre, radius, angle) each."""
    s, o = case.corners
    w, h = case.width, case.height
    corners = ((w / 2 - o, o, o, -90), (w / 2 - o, h - o, o, 0), (-w / 2 + s, h - s, s, 90), (-w / 2 + s, s, s, 180))
    return [(cx, cz, r, math.radians(start + 90 * k / CORNER_SEGMENTS))
            for cx, cz, r, start in corners for k in range(CORNER_SEGMENTS + 1)]


def rounded_rect(case, inset):
    """The case's outline seen from the front, (x, z) anticlockwise from the bottom right, set in by inset all round."""
    return [(cx + (r - inset) * math.cos(a), cz + (r - inset) * math.sin(a)) for cx, cz, r, a in corner_points(case)]


def edge_radii(case):
    """
    Each outline point's edge radius: the spine's along the spine, the others' elsewhere, blending round the spine's
    corners (the top's from the top to the spine, the bottom's from the spine to the bottom).
    """
    radii = []
    for i in range(len(corner_points(case))):
        k = i % (CORNER_SEGMENTS + 1)
        corner = i // (CORNER_SEGMENTS + 1)
        t = k / CORNER_SEGMENTS if corner == 2 else 1 - k / CORNER_SEGMENTS if corner == 3 else 0.0
        radii.append(case.edge + (case.spine_edge - case.edge) * t)
    return radii


def hull(case, mat):
    """
    The case in millimetres, standing on its bottom at the origin, its front facing -Y and its spine on -X: the outline
    at each step of the rounded edges, the front face's and the back face's set in by the edges' radius.
    """
    d = case.depth / 2
    points, radii = corner_points(case), edge_radii(case)

    def ring(side, k):
        """
        The outline k steps round the rounded edge from the face (side -1, the front; 1, the back) to the wall: set in
        by e (1 - sin t) and back from the face by e (1 - cos t), round the edge's centre, e in from both.
        """
        t = math.radians(90 * k / EDGE_SEGMENTS)
        return [bm.verts.new((cx + (r - e * (1 - math.sin(t))) * math.cos(a), side * (d - e * (1 - math.cos(t))),
                              cz + (r - e * (1 - math.sin(t))) * math.sin(a))) for (cx, cz, r, a), e in zip(points, radii)]

    bm = bmesh.new()
    loops = [ring(-1, k) for k in range(EDGE_SEGMENTS + 1)] + [ring(1, k) for k in reversed(range(EDGE_SEGMENTS + 1))]
    bm.faces.new(loops[0])
    bm.faces.new(list(reversed(loops[-1])))
    for a, b in zip(loops, loops[1:]):
        n = len(a)
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object("clamshell", bm, mat)


def recess(case, obj, mat):
    """Cuts the finger recess into the opening side: a slot with rounded corners, seen from the side, straight in."""
    w = case.depth / 2 - case.edge - case.recess_rim
    r, (z0, z1) = case.recess_radius, case.recess
    outline = []
    for cy, cz, start in ((w - r, z0 + r, -90), (w - r, z1 - r, 0), (-w + r, z1 - r, 90), (-w + r, z0 + r, 180)):
        for k in range(RECESS_SEGMENTS + 1):
            a = math.radians(start + 90 * k / RECESS_SEGMENTS)
            outline.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    boolean(obj, prism_x("recess", outline, case.width / 2 - case.recess_depth, case.width / 2 + 5, mat))


def seam(case, obj, mat):
    """
    Cuts the seam where the halves meet, in the middle of the depth: round the top, the opening side and the bottom (a
    ring round the outline, stopping where the spine's corners start), and along the recess's floor and up its ends.
    """
    width, depth = case.seam
    bm = bmesh.new()
    outer = [[bm.verts.new((x, y, z)) for x, z in rounded_rect(case, -2.0)] for y in (-width / 2, width / 2)]
    inner = [[bm.verts.new((x, y, z)) for x, z in rounded_rect(case, depth)] for y in (-width / 2, width / 2)]
    loops = [outer[0], outer[1], inner[1], inner[0]]
    n = len(outer[0])
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ring = new_object("seam", bm, mat)
    x0 = -case.width / 2 + case.corners[0]
    boolean(ring, box("open", x0, case.width, -case.depth, case.depth, -10, case.height + 10, mat), "INTERSECT")
    boolean(obj, ring)

    floor, (z0, z1) = case.width / 2 - case.recess_depth, case.recess
    boolean(obj, box("floor", floor - depth, case.width / 2 + 1, -width / 2, width / 2, z0 - depth, z1 + depth, mat))


def paint(case, obj, mats):
    """
    Gives the insert's faces their slots: the front, the back and the spine, each between the border at the top and the
    bottom, the front's and the back's stopping short of the opening side and taking the half of the spine's edge that
    faces their way (a sliver, as the edge is crisp), with UVs projected flat across the insert's face, upright from
    outside. The rest (the border, the walls, the recess) is case.
    """
    mesh = obj.data
    border, height, width, depth = case.border, case.insert_height, case.insert_width, case.depth
    right = case.width / 2 - (case.width - width)  # the insert's edge by the opening side
    left = -case.width / 2

    # Cut the faces along the insert's edges: its top, its bottom, and its edge by the opening side.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for co, no in (((0, 0, border), (0, 0, 1)), ((0, 0, case.height - border), (0, 0, 1)), ((right, 0, 0), (1, 0, 0))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bm.to_mesh(mesh)
    bm.free()

    for name in ("cover", "back", "spine"):
        mesh.materials.append(mats[name])
    index = {m.name: i for i, m in enumerate(mesh.materials)}
    uv = mesh.uv_layers[0] if mesh.uv_layers else mesh.uv_layers.new(name="UVMap")
    near = case.spine_edge + 0.05

    def main_axis(n):
        return max(range(3), key=lambda i: abs(n[i]))

    # Each slot: whether a face is on it (its normal's main axis and where its centre is), and a vertex's UV.
    slots = {
        "cover": (lambda n, c: main_axis(n) == 1 and n.y < 0 and c.y < -depth / 2 + near,
                  lambda p: ((p.x - left) / width, (p.z - border) / height)),
        "back": (lambda n, c: main_axis(n) == 1 and n.y > 0 and c.y > depth / 2 - near,
                 lambda p: ((right - p.x) / width, (p.z - border) / height)),
        "spine": (lambda n, c: main_axis(n) == 0 and n.x < 0 and c.x < -case.width / 2 + near,
                  lambda p: ((depth / 2 - p.y) / depth, (p.z - border) / height)),
    }
    for poly in mesh.polygons:
        poly.material_index = index["case"]
        c = poly.center
        if not border < c.z < case.height - border or c.x > right:
            continue  # the border, the top and bottom walls, the opening side
        for name, (on, uv_of) in slots.items():
            if on(poly.normal, c):
                poly.material_index = index[name]
                for loop in poly.loop_indices:
                    u, v = uv_of(mesh.vertices[mesh.loops[loop].vertex_index].co)
                    uv.data[loop].uv = (min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0))
                break


def shade(mesh):
    """
    Smooths the rounded edges and corners (the case's, the seam's, the recess's) and nothing else: an edge is smooth
    when it joins two faces at less than 50 degrees, neither of them square to the case. Smoothing a flat face's edge
    would bend its normals over its whole length.
    """
    for p in mesh.polygons:
        p.use_smooth = True
    faces_of = {}
    for p in mesh.polygons:
        for key in p.edge_keys:
            faces_of.setdefault(key, []).append(p)

    def square(n):
        return max(abs(n.x), abs(n.y), abs(n.z)) > 0.999

    for e in mesh.edges:
        faces = faces_of.get(e.key, [])
        smooth = len(faces) == 2 and not any(square(f.normal) for f in faces) \
            and faces[0].normal.angle(faces[1].normal) < math.radians(50)
        e.use_edge_sharp = not smooth


# ---- The opening case (the PS2's) ------------------------------------------------------------------------------------

def palette(case):
    """
    The case's colours as a 64 x 64 image of 16-pixel swatches, four to a row (JewelCaseBuilder's CasePalette), the
    plastic's again past the last. Its pixels are the colours' sRGB values.
    """
    colours = [case.colour, SILVER_COLOUR, PAGES_COLOUR]
    image = bpy.data.images.new("palette", 64, 64, alpha=False)
    pixels = []
    for y in range(64):  # Blender's rows go up from the bottom, as its UVs do
        for x in range(64):
            i = y // 16 * 4 + x // 16
            colour = colours[i] if i < len(colours) else colours[0]
            pixels += [int(colour[k:k + 2], 16) / 255 for k in (1, 3, 5)] + [1.0]
    image.pixels = pixels
    return image


def swatch(index):
    """A corner's UV in colour index's swatch: its middle."""
    uv = ((index % 4 + 0.5) / 4, (index // 4 + 0.5) / 4)
    return lambda co: uv


def plain_disc():
    """
    The label slot's own texture, for a game with no disc scan: JewelCaseBuilder's blank silver disc, the clear ring
    round its hole and a darker rim.
    """
    side = 256
    image = bpy.data.images.new("plain_disc", side, side, alpha=False)
    pixels = []
    for y in range(side):
        for x in range(side):
            r = math.hypot(x + 0.5 - side / 2, y + 0.5 - side / 2) / (side / 2)  # 1 at the disc's edge
            shade = 0.62 + 0.08 * math.cos(r * 90) if r < 0.28 else 0.58 if r > 0.96 else 0.8 - 0.12 * r
            pixels += [shade, shade, shade * 1.03, 1.0]
    image.pixels = pixels
    return image


def disc_x(case):
    """The disc's line up the case: halfway between the spine's wall and the wall behind the finger recess."""
    return -case.recess_depth / 2


def around(cx, cz, r, start=0.0, end=360.0, steps=SEGMENTS):
    """Points (x, z) round a circle's arc, anticlockwise seen from the front, both ends included unless it's whole."""
    count = steps if end - start >= 360 else steps + 1
    return [(cx + r * math.cos(math.radians(start + (end - start) * k / steps)),
             cz + r * math.sin(math.radians(start + (end - start) * k / steps))) for k in range(count)]


def standing(name, outline, floor, height, facing, mat):
    """
    A part standing height off a panel's inside at floor, towards facing (-1, the front: off the back's inside; 1, the
    back: off the lid's): its sides and its top; its foot, against the panel, isn't drawn. outline: (x, z),
    anticlockwise seen from the front.
    """
    bm = bmesh.new()
    n = len(outline)
    low = [bm.verts.new((x, floor, z)) for x, z in outline]
    high = [bm.verts.new((x, floor + facing * height, z)) for x, z in outline]
    for face in [high] + [[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)]:
        bm.faces.new(face if facing < 0 else list(reversed(face)))
    return new_object(name, bm, mat)


def cavity(case):
    """
    The case's inside seen from the front, (x, z) anticlockwise from the bottom right: its outline set in by the wall
    all round, and by the recess's depth as well where the finger recess stands into it.
    """
    points = rounded_rect(case, WALL)
    k = CORNER_SEGMENTS + 1  # the bottom right corner's points, up to the opening side
    edge, inner = case.width / 2 - WALL, case.width / 2 - case.recess_depth - WALL
    z0, z1 = case.recess[0] - WALL, case.recess[1] + WALL
    return points[:k] + [(edge, z0), (inner, z0), (inner, z1), (edge, z1)] + points[k:]


def halves(case, obj, mat):
    """
    Hollows the case and cuts it in two: the lid, the front half with the whole front panel (and the spine's front
    edge), which swings on the spine's front edge; and the base, the back half with the spine's wall. Returns both.
    """
    w, d, h = case.width, case.depth, case.height

    # The seam's cut leaves a few vertices at the opening side's bottom corner a hair apart, a crack too fine to see but
    # one the cuts below would take for a hole: merge them first.
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bm.to_mesh(obj.data)
    bm.free()
    boolean(obj, solid("cavity", [[(x, y, z) for x, z in cavity(case)] for y in (-d / 2 + WALL, d / 2 - WALL)], mat))
    spine, front = -w / 2 + WALL, -d / 2 + WALL
    region = [(-w, -d), (w, -d), (w, 0.0), (spine, 0.0), (spine, front), (-w, front)]  # the lid's, seen from above
    lid = obj.copy()
    lid.data = obj.data.copy()
    bpy.context.scene.collection.objects.link(lid)
    for half, operation in ((lid, "INTERSECT"), (obj, "DIFFERENCE")):
        boolean(half, solid("lid side", [[(x, y, z) for x, y in region] for z in (-10.0, h + 10.0)], mat), operation)
    return lid, obj


def tray(case, mat):
    """
    The base's inside round the disc, all plastic: the ring with its four guards, the hub (the collar the disc rests on,
    its teeth and the PUSH button) and over the disc the memory card holder's four brackets.
    """
    cx, cz, floor = disc_x(case), DISC_UP, case.depth / 2 - WALL
    top = floor - RING_HEIGHT

    # The ring: its inside upright, its top flat, its outer side sloping down to the floor; each band's quads wound to
    # face out of it (towards the disc, the front, and outwards).
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y, z)) for x, z in around(cx, cz, r)]
             for r, y in ((RING_INNER, floor), (RING_INNER, top), (RING_TOP, top), (RING_FOOT, floor))]
    for a, b in zip(loops, loops[1:]):
        for i in range(SEGMENTS):
            j = (i + 1) % SEGMENTS
            bm.faces.new([a[i], b[i], b[j], a[j]])
    parts = [new_object("ring", bm, mat)]

    # The guards, each two of the ring's segments long, centred on its diagonals.
    step = 360 / SEGMENTS
    for k in range(4):
        a0, a1 = 45 + 90 * k - step, 45 + 90 * k + step
        outline = around(cx, cz, RING_TOP, a0, a1, 2) + list(reversed(around(cx, cz, RING_INNER, a0, a1, 2)))
        parts.append(standing("guard", outline, top, GUARD_RISE, -1, mat))

    # The hub: the collar, then on it the teeth round the hole's edge with gaps between them, and the button, a
    # triangle pointing up, in the middle.
    seat = floor - SEAT
    parts.append(standing("collar", around(cx, cz, COLLAR_RADIUS, steps=COLLAR_SEGMENTS), floor, SEAT, -1, mat))
    for k in range(TEETH):
        a0 = 360 * k / TEETH + TOOTH_GAP / 2
        a1 = a0 + 360 / TEETH - TOOTH_GAP
        outline = around(cx, cz, TOOTH_OUTER, a0, a1, 1) + list(reversed(around(cx, cz, TOOTH_INNER, a0, a1, 1)))
        parts.append(standing("tooth", outline, seat, DISC_THICKNESS + TOOTH_RISE, -1, mat))
    button = around(cx, cz, BUTTON_RADIUS, 90, 450, 3)
    parts.append(standing("button", button, seat, DISC_THICKNESS + BUTTON_RISE, -1, mat))

    # The memory card holder: an L bracket outside each of the card's corners, the card lying on its side over the ring.
    x0, z0 = cx - HOLDER_WIDTH / 2, cz + RING_FOOT + 4
    corners = ((x0, z0, 1, 1), (x0 + HOLDER_WIDTH, z0, -1, 1), (x0 + HOLDER_WIDTH, z0 + HOLDER_HEIGHT, -1, -1),
               (x0, z0 + HOLDER_HEIGHT, 1, -1))
    long, short = HOLDER_ARMS
    bracket = [(-WALL, -WALL), (long, -WALL), (long, 0.0), (0.0, 0.0), (0.0, short), (-WALL, short)]
    for x, z, sx, sz in corners:
        outline = [(x + sx * u, z + sz * v) for u, v in bracket]
        outline = outline if sx * sz > 0 else list(reversed(outline))  # mirrored once: wound the other way
        parts.append(standing("bracket", outline, floor, HOLDER_RISE, -1, mat))

    for part in parts:
        paint_faces(part, mat, swatch(PLASTIC), lambda c, n, kind: True)
        smoothed(part)
    return parts


def lid_fittings(case, mats):
    """
    The lid's inside: the manual, its front the cover's art (upright seen from inside the case, as the open lid shows
    it) and its edges the pages, and the two clips holding it by the opening side, each a post off the lid beside the
    manual and a tongue over it.
    """
    width = MANUAL_WIDTH
    height = width * case.front[1] / case.front[0]
    x0, z0 = disc_x(case) - width / 2, case.height / 2 - height / 2
    x1, z1 = x0 + width, z0 + height
    floor = -case.depth / 2 + WALL
    manual = standing("manual", [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], floor, MANUAL_THICKNESS, 1, mats["case"])
    paint_faces(manual, mats["case"], swatch(PAGES), lambda c, n, kind: True)
    paint_faces(manual, mats["cover"], lambda co: ((x1 - co.x) / width, (co.z - z0) / height),
                lambda c, n, kind: n.y > 0.9)

    wall, cover = case.width / 2 - WALL, floor + MANUAL_THICKNESS
    parts = [manual]
    for z in (z0 + CLIP_IN, z1 - CLIP_IN):
        across = (z - CLIP_WIDTH / 2, z + CLIP_WIDTH / 2)
        for left, right, base, rise in ((x1 + 0.5, wall, floor, MANUAL_THICKNESS + CLIP_THICKNESS),
                                        (wall - CLIP_LENGTH, x1 + 0.5, cover, CLIP_THICKNESS)):
            outline = [(left, across[0]), (right, across[0]), (right, across[1]), (left, across[1])]
            clip = standing("clip", outline, base, rise, 1, mats["case"])
            paint_faces(clip, mats["case"], swatch(PLASTIC), lambda c, n, kind: True)
            parts.append(clip)
    return parts


def disc(case, mats):
    """
    The disc on the hub: its face the label slot (the scan's square across the disc's, upright), its data side and
    edges silver.
    """
    cx, cz = disc_x(case), DISC_UP
    back = case.depth / 2 - WALL - SEAT
    face = back - DISC_THICKNESS
    bm = bmesh.new()
    outer_face, inner_face, outer_back, inner_back = (
        [bm.verts.new((x, y, z)) for x, z in around(cx, cz, r)]
        for r, y in ((DISC_RADIUS, face), (HOLE_RADIUS, face), (DISC_RADIUS, back), (HOLE_RADIUS, back)))
    for i in range(SEGMENTS):
        j = (i + 1) % SEGMENTS
        bm.faces.new([outer_face[i], outer_face[j], inner_face[j], inner_face[i]])
        bm.faces.new([outer_back[j], outer_back[i], inner_back[i], inner_back[j]])
        bm.faces.new([outer_back[i], outer_back[j], outer_face[j], outer_face[i]])
        bm.faces.new([inner_back[j], inner_back[i], inner_face[i], inner_face[j]])
    obj = new_object("disc", bm, mats["case"])
    paint_faces(obj, mats["case"], swatch(SILVER), lambda c, n, kind: True)
    span = 2 * DISC_RADIUS
    paint_faces(obj, mats["label"], lambda co: ((co.x - cx + DISC_RADIUS) / span, (co.z - cz + DISC_RADIUS) / span),
                lambda c, n, kind: n.y < -0.9)
    smoothed(obj)
    return obj


def lid_angle(f):
    """
    The lid's opening, in degrees, at frame f: still for three frames (the catch letting go), then swinging open as a
    sprung hinge does, overshooting OPEN a little and settling back to it.
    """
    t = max(0.0, (f - 3) / FPS)
    damping, frequency = 0.7, 7.0
    ringing = frequency * math.sqrt(1 - damping ** 2)
    return OPEN * (1 - math.exp(-damping * frequency * t)
                   * (math.cos(ringing * t) + damping / math.sqrt(1 - damping ** 2) * math.sin(ringing * t)))


def poses(f, scale):
    """
    The launch clip's poses at frame f, the offsets in millimetres scaled to the model's units. The lid swings open. The
    hub lets the disc go and it springs off the collar; a finger lifts it by its far edge, tilting it up about its near
    one; and it's brought up, right and out towards the viewer, turning flat to it.
    """
    tilt = 24 * smooth(phase(f, 40, 56)) * (1 - smooth(phase(f, 60, LENGTH)))
    a = math.radians(tilt)
    out, rise = smooth(phase(f, 50, LENGTH)), smooth(phase(f, 56, LENGTH))
    towards = 1.5 * ease_out(phase(f, 34, 40)) + DISC_RADIUS * math.sin(a) + 170 * out
    disc_pose = Pose(x=(DISC_RADIUS * (math.cos(a) - 1) + 45 * rise) * scale, y=-towards * scale, z=35 * rise * scale,
                     spin=-tilt)
    return {"lid_hinge": Pose(spin=-lid_angle(f)), "spindle": disc_pose}


def opening(case, obj, mats, out):
    """
    The PS2's case as a node tree under its root: the lid on its hinge, the disc on its pivot (the spindle) and the base
    (the tray), each mesh in the model's space and its pivot's child moved back by as much, fitted to the spec from the
    closed case; and the launch clip, keyed on the pivots.

    The names put the lid first: Blender's exporter writes a node's children in name order, each after its own
    children, and the launcher draws a model's parts in that order. Drawn first, the closed lid hides the tray and the
    disc from the depth test, so their faces aren't shaded under it: scrolling 2,000 PS2 games took the GPU's time a
    frame to 1.99 ms rather than 2.94 with the base first, against 1.77 for the closed case
    (docs/perf/ps2-clamshell.md).
    """
    lid, base = halves(case, obj, mats["case"])
    for half in (lid, base):
        paint_faces(half, mats["case"], swatch(PLASTIC), lambda c, n, kind: kind == "case")
        shade(half.data)
    lid = join([lid] + lid_fittings(case, mats), "lid")
    base = join([base] + tray(case, mats["case"]), "tray")
    parts = [base, lid, disc(case, mats)]

    # The spec's fit: on y = 0 (Blender's z), centred, the largest side 1 m.
    lo = Vector([min(v.co[i] for o in parts for v in o.data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for o in parts for v in o.data.vertices) for i in range(3)])
    size = hi - lo
    fit = Matrix.Scale(1 / max(size), 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    for part in parts:
        part.data.transform(fit)

    scene = bpy.context.scene
    root = bpy.data.objects.new(os.path.splitext(os.path.basename(out))[0], None)
    scene.collection.objects.link(root)
    base.parent = root
    middle = case.depth / 2 - WALL - SEAT - DISC_THICKNESS / 2
    pivots = {}
    for name, place, part in (("lid_hinge", (-case.width / 2, -case.depth / 2, 0.0), lid),
                              ("spindle", (disc_x(case), middle, DISC_UP), parts[2])):
        pivot = bpy.data.objects.new(name, None)
        scene.collection.objects.link(pivot)
        pivot.parent = root
        pivot.location = fit @ Vector(place)
        part.parent = pivot
        part.location = -pivot.location
        pivots[name] = pivot
    scene.render.fps = FPS
    key("launch", pivots, lambda f: poses(f, 1 / max(size)), LENGTH)

    counts = ", ".join(f"{p.name} {triangles(p.data)}" for p in parts)
    materials = len({m.name for p in parts for m in p.data.materials})
    print(f"{case.name}: {sum(triangles(p.data) for p in parts)} triangles ({counts}), {materials} materials, "
          f"size {size.x:.1f} x {size.y:.1f} x {size.z:.1f} mm")
    export([root, *pivots.values(), *parts], out, animations=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    case, out = CASES[args[0]], os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)

    face = round(case.insert_width / case.insert_height, 4)
    mats = {
        "case": material("case", "#FFFFFF", case.roughness, palette(case)) if case.opens
        else material("case", case.colour, case.roughness),
        "cover": material("cover", "#FFFFFF", 0.3, aspect=face),
        "back": material("back", "#FFFFFF", 0.3, aspect=face),
        "spine": material("spine", "#FFFFFF", 0.3, aspect=round(case.depth / case.insert_height, 4)),
    }
    obj = hull(case, mats["case"])
    recess(case, obj, mats["case"])
    seam(case, obj, mats["case"])
    paint(case, obj, mats)
    if case.opens:
        mats["label"] = material("label", "#FFFFFF", 0.3, plain_disc(), aspect=1.0)
        opening(case, obj, mats, out)
        return
    shade(obj.data)

    # The spec's fit: on y = 0 (Blender's z), centred, the largest side 1 m.
    mesh = obj.data
    obj.name = mesh.name = os.path.splitext(os.path.basename(out))[0]  # the booleans' meshes are numbered
    lo = Vector([min(v.co[i] for v in mesh.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in mesh.vertices) for i in range(3)])
    size = hi - lo
    mesh.transform(Matrix.Scale(1 / max(size), 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    print(f"{case.name}: {triangles(mesh)} triangles, {len(mesh.materials)} materials, size {size.x:.1f} x {size.y:.1f} x {size.z:.1f} mm")
    export([obj], out)


if __name__ == "__main__":
    main()
