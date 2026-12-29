"""The MSX2 card's computer (msx2.py builds the card): the Philips NMS 8250's unit and its keyboard, the disk, and the VS 0080 monitor
of msx_monitor.py set in this card's texture. msx2_layout.py has the measurements. Blender's Python.

The unit is its front moulding, with the black panel let into it (a blank cover, and the drive: its slot, the finger's hollow
across it, its eject button), the black strip under it with the power switch and the reset button, and the cover behind, the two
cartridge slots' doors in its right side. The keyboard is one moulding, its side outline cut to the plan's: the lip, the palm
rest, the black deck sunk between that and the name's strip along the back; its 89 keys taper to their tops, hollowed from side
to side, Return with the low step beside it. The words, the lights' windows, the vents and the sockets are printed
(msx2_print.py).
"""

import math

from mathutils import Matrix, Vector

import msx2_layout as L
import msx_layout
import msx_monitor
from amiga import paint, rounded, solid
from atari_st_computer import hollowed
from card import Atlas, coloured, curve, smoothed
from mega_drive_cartridge import bevel, boolean, box, join, prism_x
from retro_pc_kit import grid, slab, tube

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
DECK = Matrix.Translation((0.0, 0.0, L.LINE)) @ Matrix.Rotation(L.SLOPE, 4, "X")      # the keyboard's slope: x, s, h
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -3.2))           # a key's travel, on the table


def tint(obj, mat, name, keep=None):
    """Gives a part a swatch's colour; keep(centre, normal), if given, says which of its faces."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co) gives where a
    corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


# ---- The unit --------------------------------------------------------------------------------------------------------

def pill(x0, x1, z0, z1, y0, y1, mat):
    """A bar with round ends, from y0 back to y1."""
    return slab("pill", rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, (z1 - z0) / 2 - 0.05, 5), y0, y1, mat)


def moulding(mat):
    """The unit's front: the panel's and the strip's places let into it, and into the panel the drive's openings."""
    body = box("front", -L.HALF, L.HALF, 0.0, L.JOINT + 1.8, 0.0, L.TALL, mat)              # its back edges' bevel inside the cover
    bevel(body, 1.8, segments=2)
    p, s, hole, slot, e = L.PANEL, L.STRIP, L.HOLLOW, L.SLOT, L.EJECT
    boolean(body, box("panel", *p["x"], -5.0, p["deep"], *p["z"], mat))
    boolean(body, pill(*s["x"], *s["z"], -5.0, s["deep"], mat))
    boolean(body, box("hollow", *hole["x"], -5.0, p["deep"] + hole["deep"], *hole["z"], mat))
    boolean(body, box("slot", *slot["x"], -5.0, 20.0, *slot["z"], mat))
    (ex, fx), (ez, fz), r = e["x"], e["z"], e["rim"]
    boolean(body, box("rim", ex - r, fx + r, -5.0, p["deep"] + 1.2, ez - r, fz + r, mat))
    grid(body, 38.0, "xz")
    tint(body, mat, "case")
    printed(body, mat, "front", -L.HALF, L.TALL, 2 * L.HALF, L.TALL, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5)
    within = lambda c, x, z, d: x[0] - d < c.x < x[1] + d and z[0] - d < c.z < z[1] + d  # noqa: E731
    tint(body, mat, "edge", lambda c, n: abs(n.y) < 0.5 and 0.0 < c.y < p["deep"] and within(c, p["x"], p["z"], 0.2))
    tint(body, mat, "edge", lambda c, n: abs(n.y) < 0.5 and 0.0 < c.y < s["deep"] and within(c, s["x"], s["z"], 0.2))
    return tint(body, mat, "hollow", lambda c, n: c.y > p["deep"] + 0.1 and within(c, p["x"], p["z"], -1.0))


def cover(mat):
    """The cover behind the front: its vents printed on its top, the cartridge slots' doors on its right side, the sockets on its back."""
    body = box("cover", -L.HALF, L.HALF, L.JOINT, L.DEEP, 0.0, L.TALL, mat)
    bevel(body, 1.8, segments=2)
    boolean(body, box("front", -200.0, 200.0, 0.0, L.JOINT + 2.0, -5.0, 90.0, mat))           # no round edge at the joint
    body.data.transform(Matrix.Translation((0.0, -2.0, 0.0)))
    grid(body, 42.0)
    tint(body, mat, "cover")
    printed(body, mat, "top", -L.HALF, L.DEEP, 2 * L.HALF, L.DEEP, lambda co: (co.x, co.y), lambda c, n: n.z > 0.7)
    printed(body, mat, "right", 0.0, L.TALL, L.DEEP, L.TALL, lambda co: (co.y, co.z), lambda c, n: n.x > 0.7)
    return printed(body, mat, "back", -L.HALF, L.TALL, 2 * L.HALF, L.TALL, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7)


def button(name, spec, face, mat):
    """One of the front's long buttons, standing out from its place, its back's middle at its origin; and its place."""
    (x0, x1), (z0, z1) = spec["x"], spec["z"]
    w, h, out = (x1 - x0) / 2, (z1 - z0) / 2, spec["out"]
    body = pill(-w, w, -h, h, -out, 1.0, mat) if name != "eject" else box("eject", -w, w, -out, 1.5, -h, h, mat)
    bevel(body, 0.5, segments=2)
    body.name = name
    return tint(smoothed(body), mat, "button"), Vector(((x0 + x1) / 2, face, L.FEET + (z0 + z1) / 2))


def light(name, spec, face, colour, mat):
    """One of the unit's lights lit: a bar just over its printed window, its middle at its origin; and its place."""
    (x0, x1), (z0, z1) = spec["x"], spec["z"]
    w, h = (x1 - x0) / 2, (z1 - z0) / 2
    return tint(box(name, -w, w, -0.35, 0.05, -h, h, mat), mat, colour), Vector(((x0 + x1) / 2, face, L.FEET + (z0 + z1) / 2))


def unit(mat):
    """The unit's solids, standing on its feet; its moving buttons are button()'s."""
    feet = [box("foot", x - 12.0, x + 12.0, y - 12.0, y + 12.0, 0.0, L.FEET + 1.0, mat) for x in (-160.0, 160.0) for y in (34.0, 300.0)]
    whole = [moulding(mat), cover(mat)]
    for part in whole:
        part.data.transform(Matrix.Translation((0.0, 0.0, L.FEET)))
        smoothed(part)
    return whole + [tint(join(feet, "feet"), mat, "black")]


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def plan():
    """The keyboard's outline from above, anticlockwise from its front: straight in the middle, slanting back towards its ends."""
    f, half = L.FRONT, L.KB_HALF
    front, side = L.on_table(f["s"], f["lip"][0])[0], L.on_table(f["side"], 0.0)[0]
    r, back = f["corner"], L.KB_DEEP
    corner = [(half - r + r * math.sin(a), side + r - r * math.cos(a)) for a in (math.radians(8 + 82 * k / 4) for k in range(5))]
    rear = [(half - 7 + 7 * math.cos(a), back - 7 + 7 * math.sin(a)) for a in (math.radians(30 * k) for k in range(4))]
    right = [(f["flat"], front)] + corner + rear
    return right + [(-x, y) for x, y in reversed(right)]


def shell(mat):
    """The keyboard's grey moulding, and the black deck sunk in it."""
    at, f, half = L.on_table, L.FRONT, L.KB_HALF
    plate = at(L.PLATE[0], 0.0)
    profile = [at(f["s"], f["lip"][0]), at(f["s"] + 0.6, f["lip"][1]), (25.0, 0.0), (L.KB_DEEP, 0.0), (L.KB_DEEP, plate[1]), plate,
               at(L.PLATE[0], -12.0), at(L.REST, -12.0), at(L.REST, 0.0), at(f["s"] + 4.0, -0.9)]
    body = prism_x("shell", profile, -half - 5.0, half + 5.0, mat)
    outline = plan()
    boolean(body, solid("plan", [[(x, y, z) for x, y in outline] for z in (-5.0, 90.0)], mat), "INTERSECT")
    bevel(body, 1.6, segments=2, angle=50)
    grid(body, 34.0, "x")
    tint(body, mat, "rest")
    tint(body, mat, "lip", lambda c, n: n.y < -0.35 and n.z < 0.5 and c.y < 30.0)
    above(body, mat, lambda c, n: n.z > 0.8)
    deck = prism_x("deck", [at(L.REST, -13.0), at(L.PLATE[0], -13.0), at(L.PLATE[0], -L.SUNK), at(L.REST, -L.SUNK)], -L.DECK_HALF,
                   L.DECK_HALF, mat)
    grid(deck, 16.0, "xy")
    tint(deck, mat, "deck")
    return [smoothed(body), smoothed(deck)]


def above(obj, mat, keep):
    return printed(obj, mat, "kb", -L.KB_HALF, L.KB_DEEP + 1.0, 2 * L.KB_HALF, L.KB_DEEP + 1.0, lambda co: (co.x, co.y), keep)


def keycap(key, mat):
    """A key: from its foot in the deck up to its top, its corners round, its top let in from side to side."""
    foot, top = key.foot(), key.top()

    def ring(t, h, into=0.0):
        x0, x1, s0, s1 = (a + (b - a) * t for a, b in zip(foot, top))
        x0, x1, s0, s1 = x0 + into, x1 - into, s0 + into, s1 - into
        points = rounded((x0 + x1) / 2, (s0 + s1) / 2, x1 - x0, s1 - s0, 0.7 + 0.7 * t, 2)
        points = points[:3] + [((x0 + x1) / 2, s1)] + points[3:9] + [((x0 + x1) / 2, s0)] + points[9:]
        return [(x, s, h) for x, s in points]
    low, high = -L.SUNK - 1.0, L.KEY_TOP
    body = solid("key_" + key.name, [ring(0.0, low), ring(0.94, high - 0.55), ring(1.0, high, 0.35)], mat)
    return hollowed(body, 0.0 if key.name == "space" else 0.7 if key.box[1] - key.box[0] < 1.1 * L.U else 0.5)


def keys(mat, pressed):
    """The keys, on the table in the keyboard's frame: the ones the clip presses apart, by name."""
    static, moving = [], {}
    a, b = (L.MAIN + u * L.U for u in L.STEP)
    s0 = L.ROW + 3 * L.U
    step = box("step", a + 0.5, b + 3.0, s0 + 0.5, s0 + L.U - 1.0, -L.SUNK - 0.5, 1.6, mat)
    for key, cap in [(key, keycap(key, mat)) for key in L.KEYS] + [(None, step)]:
        tint(cap, mat, (key.tone if key else "dark") + "_side")
        cap.data.transform(DECK)
        above(cap, mat, lambda c, n: n.z > 0.93)
        smoothed(cap, 38.0)
        if key and key.name in pressed:
            moving[key.name] = cap
        else:
            static.append(cap)
    return static, moving


def lead(mat):
    """The keyboard's lead, round the unit to its socket in the back."""
    return tint(smoothed(tube("lead", [Vector(p) for p in curve(L.LEAD["path"], 3)], L.LEAD["r"], mat, 7), 70.0), mat, "black")


# ---- The disk and the monitor ----------------------------------------------------------------------------------------

def disk(mat):
    """The 3.5-inch disk, its middle at its origin, lying flat, its shutter's end towards +y (into the drive)."""
    (w, long), t = L.DISK["size"], L.DISK["thickness"]
    part = box("disk", -w / 2, w / 2, -long / 2, long / 2, -t / 2, t / 2, mat)
    bevel(part, 0.6, segments=1)
    tint(part, mat, "rim")
    printed(part, mat, "disk_top", -w / 2, long / 2, w, long, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    return printed(part, mat, "disk_bottom", -w / 2, long / 2, w, long, lambda co: (-co.x, co.y), lambda c, n: n.z < -0.9)


def monitor(mat, video):
    """msx_monitor.py's VS 0080, its printing found in this card's texture: its solids and its glass."""
    solids, glass = msx_monitor.monitor(mat, video)
    size, regions = msx_layout.ATLAS, msx_layout.REGIONS
    swatches = {name: at for name, at in msx_layout.SWATCHES.items() if name in L.SWATCHES}

    def moved(uv):
        """A point of the MSX card's texture, in pixels, in this card's."""
        x, y = uv.x * size, (1 - uv.y) * size
        for name in ("chin", "rear"):
            (a, b, w, h), (c, d, _, _) = regions[name], L.REGIONS[name]
            if a - 0.5 <= x <= a + w + 0.5 and b - 0.5 <= y <= b + h + 0.5:
                return x - a + c, y - b + d
        return L.SWATCHES[min(swatches, key=lambda n: math.hypot(swatches[n][0] - x, swatches[n][1] - y))]
    for part in solids:
        for loop in part.data.uv_layers[0].data:
            x, y = moved(loop.uv)
            loop.uv = (x / L.ATLAS, 1 - y / L.ATLAS)
    return solids, glass
