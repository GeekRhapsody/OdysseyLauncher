"""The console theme's Wii U system model (godot/themes/console/models/systems/wiiu.glb): the black Wii U standing in its feet,
its front to the viewer's left, and its GamePad in its play stand in front of its side; a disc going in, and the game played on the
GamePad.

Built in Blender from wiiu_layout.py's measurements, whose docstring says what the shapes are and how they were measured. The console is
its measured section, lofted from front to back, its edges rounded, the seams cut round it; the slot, EJECT and SYNC are let into its
front. It is built as it lies, then turned up on its right side (STAND). The GamePad is wiiu_pad.py's. The printing is two textures,
drawn by wiiu_print.py. The GamePad's screen is the `video` material: while the card is focused, the launcher plays the theme's video
for it there (godot/themes/console/videos/wiiu.mp4, drawn by wiiu_video.py), starting it again each time the clip loops (A6 Card
videos); otherwise it shows its own texture, the Wii U Menu.

It's glossy black on a dark grid and stays black: the light on its flat faces is in their printing, on its round ones in their vertex
colours (wiiu_layout.BANDS and glow), as the launcher draws no reflections.

A node tree (card.finish()): the root (the turn to a three-quarter view, wiiu_layout.YAW and PITCH; then the model spec's fit)
holding the set; the set holding the disc, EJECT, the disc's light, and the GamePad's sticks, d-pad, A, B and HOME. The disc and its
light are shrunk to nothing.

The `focused` clip (10 s, looping): the disc slides in and its light comes on; the d-pad brings the menu's cursor to its tile and A
starts it; the game is played on the left stick, A and B, then closed with HOME and A; EJECT, and the disc comes back out. The power
light is blue throughout, as the console is on.

Seven materials (gloss, matte, disc; gloss_pad, keys, print, video) and three textures, within the system model budget. Run from the
repo root:

    python tools/console-models/wiiu_print.py artifacts/made-up-games artifacts/wiiu
    python tools/console-models/wiiu_video.py artifacts/made-up-games godot/themes/console/videos/wiiu.mp4
    blender -b --factory-startup --python tools/console-models/wiiu.py -- artifacts/wiiu godot/themes/console/models/systems/wiiu.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wiiu_layout as L  # noqa: E402
import wiiu_pad  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe  # noqa: E402
from saturn import inset  # noqa: E402
from wiiu_pad import circle, every, lay_light, loft, plain  # noqa: E402

ROUGHNESS = dict(gloss=0.2, matte=0.72, gloss_pad=0.18, keys=0.42, print=0.6, disc=0.25, video=0.5)
PRINT, PARTS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES), Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
STAND = Matrix(((0.0, 0.0, 1.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0)))     # up on its right side: L.standing's turn
SIDE = [(L.HALF - d, z) for d, z in L.SECTION]                       # its right side, from its top down
RING = [(-x, z) for x, z in SIDE] + SIDE[::-1]                       # its section, anticlockwise from in front, from its top left


def tint(obj, mat, tone):
    return coloured(obj, mat, PRINT, tone)


# ---- The shell -------------------------------------------------------------------------------------------------------------------------

def section(d, y):
    return [(x, y, z) for x, z in (inset(RING, d) if d else RING)]


def stretch(m, name, rows):
    """A stretch of the shell through rows of its section: its flat top printed, its right side printed under its light."""
    part = tint(loft(name, rows, m["gloss"]), m["gloss"], "gloss")
    x0, x1 = L.TOP
    top, right, count = PRINT.uv("top", L.DEPTH, x1 - x0), PRINT.uv("right", L.DEPTH, L.HEIGHT), len(SIDE)
    index = lambda p: p.index % len(RING)  # noqa: E731
    flat, under = {p.index for p in part.data.polygons if index(p) == 2 * count - 1}, {p.index for p in part.data.polygons if index(p) == count - 1}
    paint(part, m["gloss"], lambda co: right(co.y, L.HEIGHT - co.z), lambda c, n, kind: c.x > 74.0 and abs(n.z) < 0.9)
    paint(part, m["gloss"], lambda co: top(co.y, co.x - x0), lambda c, n, kind: abs(c.x) < 20.0 and n.z > 0.5)
    paint(part, m["gloss"], PRINT.swatch("under"), lambda c, n, kind: abs(c.x) < 20.0 and n.z < -0.5)
    smoothed(part, 60.0)
    lay_light(part, lambda n, co: L.along(L.BANDS, math.degrees(math.atan2(n.z, -n.x))))
    colours = part.data.color_attributes["Shade"].data
    for p in part.data.polygons:
        if p.index in flat | under:
            for loop in p.loop_indices:
                colours[loop].color = (1.0,) * 4
    return part


def shell(m):
    """Its shell, front to back: its rounded edges, the seam behind its front, the seam along its top."""
    e, s, w = L.EDGE, L.SEAM["front"], L.SEAM["wide"] / 2
    turned = [math.radians(a) for a in (0, 30, 60, 90)]
    front = [section(e * (1 - math.sin(a)), e * (1 - math.cos(a))) for a in turned]
    back = [section(e * (1 - math.sin(a)), L.DEPTH - e * (1 - math.cos(a))) for a in reversed(turned)]
    parts = [stretch(m, "ring", front + [section(0.0, s - w)]), stretch(m, "body", [section(0.0, s + w)] + back)]
    seam = loft("seam", [section(0.0, s - w), section(0.35, s - w), section(0.35, s + w), section(0.0, s + w)], m["matte"])
    x, z = L.SEAM["left"], L.HEIGHT + 0.03
    line = quads("seam", [([(x - w, s, z), (x + w, s, z), (x + w, L.DEPTH - 0.6, z), (x - w, L.DEPTH - 0.6, z)], (0, 0, 1))], m["matte"])
    parts += [plain(tint(o, m["matte"], "seam")) for o in (seam, line)]
    back_ring = [(x, z) for x, _, z in section(e, 0.0)]
    end = quads("back", [([(x, L.DEPTH, z) for x, z in back_ring], (0, 1, 0))], m["gloss"])
    uv = PRINT.uv("back", 2 * L.HALF, L.HEIGHT)
    paint(end, m["gloss"], lambda co: uv(L.HALF - co.x, L.HEIGHT - co.z), every)
    return parts + [plain(end), badge(m)]


def badge(m):
    (x, y), (w, h) = L.BADGE["at"], (v + 1.4 for v in L.BADGE["size"])
    z = L.HEIGHT + 0.05
    part = quads("badge", [([(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)], (0, 0, 1))], m["gloss"])
    uv = PRINT.uv("badge", w, h)
    paint(part, m["gloss"], lambda co: uv(co.x - x + w / 2, y + h / 2 - co.y), every)
    return plain(part)


def feet(m):
    """The rubber pads under it as it lies, and the two on its right side."""
    (w, d), high = L.PADS["size"], L.PADS["high"]
    parts = [solid("foot", [[(x - w / 2, y - d / 2, z), (x + w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z), (x - w / 2, y + d / 2, z)] for z in (-high, 0.1)], m["matte"]) for x, y in L.PADS["at"]]
    S = L.SIDE_FEET
    (long, tall), out = S["size"], S["out"]
    for y in S["y"]:
        dome = lathe("foot", [(1.0, -1.5), (1.0, 0.45), (0.86, 0.85), (0.0, 1.0)], m["matte"], 24)
        dome.data.transform(Matrix.Translation((L.HALF - 0.4, y, S["z"])) @ Matrix.Rotation(math.radians(90), 4, "Y") @ Matrix.Diagonal((tall / 2, long / 2, out, 1.0)))
        parts.append(smoothed(dome, 50.0))
    return [plain(tint(part, m["matte"], "rubber")) for part in parts]


def stands(m):
    """The two feet it stands in, where they are on the card: a saddle for its rounded side, a prong up each face, sweeping out."""
    F, parts = L.FEET, []
    saddle = [(z - L.HEIGHT / 2, F["base"] + d - 0.15) for d, z in L.SECTION]               # its side, a hair into it so no gap shows
    reach, out = L.HEIGHT / 2 + 0.15, L.HEIGHT / 2 + 3.0
    sweep = [(out + (F["wide"] - out) * (1 - math.cos(t)), F["edge"] + (F["prong"] - F["edge"]) * (1 - math.sin(t))) for t in [math.radians(9 * k) for k in range(11)]]
    half = [(reach, F["prong"]), *sweep, (F["wide"], 0.0)]
    outline = [(-x, z) for x, z in reversed(half)] + saddle[::-1] + half
    for y in F["y"]:
        part = solid("stand", [[(x, y + v, z) for x, z in outline] for v in (-F["deep"] / 2, F["deep"] / 2)], m["matte"])
        parts.append(wiiu_pad.lit(smoothed(tint(part, m["matte"], "feet"), 35.0), 2.2, Matrix.Identity(3)))
    return parts


# ---- The front -------------------------------------------------------------------------------------------------------------------------

def pill(at, size, grow=0.0, n=8):
    (x, z), (w, h) = at, size
    r = h / 2
    arcs = [(x + way * (w / 2 - r) + (r + grow) * math.cos(math.radians(a)), z + (r + grow) * math.sin(math.radians(a))) for way, start in ((1, -90), (-1, 90)) for a in [start + 180 * k / n for k in range(n + 1)]]
    return arcs


def slot():
    """The slot's outline: round at its ends, taller in its middle."""
    (x0, x1), z, a, b = L.SLOT["x"], L.SLOT["z"], L.SLOT["ends"], L.SLOT["middle"]
    middle = (x0 + x1) / 2
    ends = [(x + way * a * math.cos(t), z + a * math.sin(t)) for x, way, turn in ((x1 - a, 1, 0), (x0 + a, -1, 1)) for t in [math.radians((-90 + 30 * k) if not turn else (90 - 30 * k)) for k in range(7)]]
    return ends[:7] + [(middle, z + b)] + ends[7:] + [(middle, z - b)]


def front(m):
    """Its front, printed, with the slot, EJECT's well and SYNC let into it."""
    outline = [(x, z) for x, _, z in section(L.EDGE, 0.0)]
    (sx, sz), r = L.SYNC["at"], L.SYNC["r"]
    holes = [slot(), pill(L.EJECT["at"], L.EJECT["size"], 0.45), circle(sx, sz, r, 24)]
    sheet = CutSheet()
    sheet.cut([(outline, True)] + [(hole, True) for hole in holes], lambda x, z: 0.0)
    face = sheet.build("front", lambda x, z: inside(outline, x, z) and not any(inside(hole, x, z) for hole in holes), m["gloss"], lambda x, z, h: (x, 0.0, z))
    uv = PRINT.uv("front", 2 * L.HALF, L.HEIGHT)
    paint(face, m["gloss"], lambda co: uv(co.x + L.HALF, L.HEIGHT - co.z), every)
    into = lambda u, v, h: (u, -h, v)  # noqa: E731
    parts = [face] + well(holes[0], into, L.SLOT["deep"], m["matte"], "slot", "dark", tint=tint) + well(holes[1], into, 1.6, m["matte"], "seam", "seam", tint=tint)
    parts += [flute(m, holes[2]), ruby(m)]
    power = quads("light", [([(x, -0.04, z) for x, z in circle(*L.LIGHTS["power"], L.LIGHTS["r"], 14)], (0, -1, 0))], m["matte"])
    return [plain(part) for part in parts + [tint(power, m["matte"], "blue")]]


def flute(m, rim):
    """SYNC's hollow, narrowing to its button."""
    (x, z), b = L.SYNC["at"], L.SYNC["button"] + 0.25
    inner = circle(x, z, b, len(rim))
    return tint(smoothed(wiiu_pad.flipped(loft("sync", [[(u, 0.0, v) for u, v in rim], [(u, 1.2, v) for u, v in inner], [(u, 2.0, v) for u, v in inner]], m["gloss"])), 40.0), m["gloss"], "bowl")


def ruby(m):
    (x, z), b = L.SYNC["at"], L.SYNC["button"]
    part = lathe("ruby", [(b, -2.0), (b, 0.0), (b * 0.75, 0.6), (0.0, 0.9)], m["gloss"], 20)
    part.data.transform(Matrix.Translation((x, 1.0, z)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    return smoothed(tint(part, m["gloss"], "sync"), 50.0)


def eject(m):
    """EJECT about its middle: its pill, its mark printed."""
    plan = [(x, z) for x, z in pill((0.0, 0.0), L.EJECT["size"])]
    part = tint(solid("eject", [[(x, 1.4, z) for x, z in plan], [(x, 0.0, z) for x, z in plan], [(x, -0.3, z) for x, z in inset(plan, 0.35)]], m["gloss"]), m["gloss"], "eject")
    marks = [[(-1.5, 0.0), (1.5, 0.0), (0.0, 1.5)], [(-1.5, -1.0), (1.5, -1.0), (1.5, -0.45), (-1.5, -0.45)]]
    ink = tint(quads("mark", [([(x, -0.34, z) for x, z in mark], (0, -1, 0)) for mark in marks], m["gloss"]), m["gloss"], "gloss")
    return join([plain(smoothed(part, 30.0)), plain(ink)], "eject")


# ---- What moves ------------------------------------------------------------------------------------------------------------------------

def disc(m):
    r, t = L.DISC["diameter"] / 2, L.DISC["thickness"]
    part = coloured(lathe("disc", [(0.01, -t / 2), (r, -t / 2), (r, t / 2), (0.0, t / 2)], m["disc"], 56), m["disc"], PARTS, "metal")
    label = PARTS.uv("disc", 2 * r, 2 * r)
    paint(part, m["disc"], lambda co: label(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.9)
    return plain(smoothed(part, 30.0))


def disc_light(m):
    part = quads("disc_light", [([(x, 0.0, z) for x, z in circle(0.0, 0.0, L.LIGHTS["r"], 14)], (0, -1, 0))], m["matte"])
    return plain(tint(part, m["matte"], "white"))


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0 - 2, f0 + 1)) * (1 - smooth(phase(f, f0 + 1 + hold, f0 + 5 + hold)))


def disc_at(f):
    """How far out of its seat the disc is, how far it has turned, and its size."""
    (a, b), (c, d) = L.DISC_IN, L.DISC_OUT
    if f < a or f >= d:                                     # in its seat, so the card's fit doesn't count where it waits
        return 0.0, 0.0, HIDDEN
    going, coming = smooth(phase(f, a + 10, b)), smooth(phase(f, c, d - 12))
    size = back_out(phase(f, a, a + 8)) if f < 150 else 1 - ease_in(phase(f, d - 8, d))
    return L.DISC["out"] * (1 - going + coming), 200.0 * (going - coming), max(HIDDEN, min(1.0, size))


def timeline(f, normal, across):
    """Every part's pose. normal: the way out of the GamePad's face, which its buttons sink along; across: the way across it."""
    out, turn, size = disc_at(f)
    press = lambda amount, *hits: normal * -amount * max(tap(f, f0) for f0 in hits)  # noqa: E731
    held = max(smooth(phase(f, a - 2, a + 1)) * (1 - smooth(phase(f, b, b + 4))) for a, b in L.GAS)
    a = min(-L.KEY["press"] * held, -L.KEY["press"] * max(tap(f, f0) for f0 in (L.START, L.BEGIN, L.CLOSE)))
    rock = 6.0 * (max(tap(f, f0) for f0 in L.RIGHT_KEYS) - max(tap(f, f0) for f0 in L.LEFT_KEYS))
    return {"disc": Turn((1.0, 0.0, 0.0), turn, y=-out, scale=size), "disc_light": Pose() if L.READ <= f < L.GONE else Pose(scale=HIDDEN), "eject": Pose(y=0.8 * tap(f, L.EJECT_AT)),
            "a": Pose(*(normal * a)), "b": Pose(*press(L.KEY["press"], *L.HOPS)), "home": Pose(*press(0.5, L.HOME)), "left": leaning(across, normal, L.STICK["tilt"] * L.steer(f)),
            "right": Pose(), "dpad": leaning(across, normal, rock)}


def leaning(across, normal, degrees):
    """A turn that leans a part standing on the GamePad's face across it: about the way up its face."""
    up = normal.cross(across)
    return Turn(up, degrees)


class Turn(Pose):
    """A pose whose turn is about a line of any direction."""

    def __init__(self, axis, degrees, **rest):
        super().__init__(**rest)
        self.axis, self.degrees = axis, degrees

    def rotation(self):
        return Matrix.Rotation(math.radians(self.degrees), 3, self.axis).to_quaternion()


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, f"wiiu_{name}.png"))  # noqa: E731
    prints, parts_print, still = load("print"), load("parts"), load("still")
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS,
                  dict(gloss=prints, print=prints, matte=parts_print, gloss_pad=parts_print, keys=parts_print, disc=parts_print, video=still))
    set_mat = dict(m, matte=m["print"])                     # the console's own matt parts take their colours from its texture

    fixed = shell(set_mat) + feet(set_mat) + front(set_mat)
    turn = Matrix.Translation(L.standing(0.0, 0.0, 0.0)) @ STAND.to_4x4()
    for part in fixed:
        part.data.transform(turn)
    (x0, x1), z = L.SLOT["x"], L.SLOT["z"]
    seat = Vector(((x0 + x1) / 2, L.DISC["diameter"] / 2 + 6.0, z))
    ex, ez = L.EJECT["at"]
    dx, dz = L.LIGHTS["disc"]
    parts = dict(disc=(disc(m), seat), eject=(eject(set_mat), Vector((ex, 0.0, ez))), disc_light=(disc_light(set_mat), Vector((dx, -0.04, dz))))
    for name, (part, where) in parts.items():
        part.data.transform(STAND.to_4x4())
        parts[name] = (part, Vector(L.standing(*where)))
    pad, held, normal = wiiu_pad.build(m)
    parts.update(held)
    across = wiiu_pad.PLACE.to_3x3() @ Vector((1.0, 0.0, 0.0))
    whole = join(fixed + stands(set_mat) + [pad], "wiiu")
    for name, (part, _) in parts.items():
        part.name = part.data.name = name
    finish("wiiu", whole, parts, lambda f: timeline(f, normal, across), L.LENGTH, L.YAW, L.PITCH, out, "Wii U", shaded=True)


if __name__ == "__main__":
    main()
