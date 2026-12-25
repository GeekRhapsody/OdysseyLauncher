"""The console theme's Famicom Disk System model (godot/themes/console/models/systems/fds.glb): a Famicom with its RAM adapter in the
slot and both controllers docked, standing on its disk drive, its cords behind it.

Built in Blender from the real ones' measurements (fds_layout.py: fourteen photographs, their cameras solved). The drive, here: a
red case lofted ring by ring, seamed round its middle, its front a piece of its own; the black band across the whole of that front and
round both its corners, its ends ribbed; in it the bay, and in the bay's floor the slot's funnel with the thumb's cut-out, the yellow
button and the lamp. On it the Famicom (famicom.py) on its deep tub, the controllers (famicom_pad.py) and the adapter (ram_adapter.py).

A node tree (card.finish()): the root holding the set; the set holding the disk card, the eject button, the lamp lit and POWER's slide.
The card and the lit lamp wait shrunk to nothing, so at rest the card is the console switched off.

The `focused` clip (8 s, looping) plays a two-sided game: POWER slides back, on, uncovering its orange; the disk card goes into the
drive, side A up, and the eject button springs out, as the real one does when a card goes in; the lamp flickers while it reads; the
button is pushed in and the card slides out, turns over in the air and goes back side B up, the button springing out again; then it's
ejected and goes, and POWER slides off. The lamp is the only light, as on the real one.

Three materials (shell, gloss, black) and two 1024x1024 textures, within the system model budget. Run from the repo root:

    python tools/console-models/fds_print.py artifacts/fds
    blender -b --factory-startup --python tools/console-models/fds.py -- artifacts/fds godot/themes/console/models/systems/fds.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import famicom  # noqa: E402
import famicom_pad  # noqa: E402
import fds_layout as L  # noqa: E402
import ram_adapter  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import ATLASES, ON, flat, moved, printed, rect, rim, soft, tint, wall  # noqa: E402
from mega_drive_cartridge import box, join  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(shell=0.6, gloss=0.38, black=0.5)
FLOOR = L.BAND["y"] + L.BAY["deep"]                        # the bay's floor
CORNER = [math.radians(a) for a in (0, 22, 45, 68, 90)]


# ---- The drive's case ------------------------------------------------------------------------------------------------------------

def front_path(half, y0, end, r):
    """Round the front of the case at one height, from the left side's back end to the right's."""
    right = [(half - r + r * math.sin(a), y0 + r - r * math.cos(a)) for a in CORNER] + [(half, end)]
    return [(-x, y) for x, y in reversed(right)] + right


def back_path(half, y1, start, r):
    """Round the back, from the right side's front end to the left's, with points where the hollow's sides are."""
    right = [(half, start)] + [(half - r + r * math.cos(a), y1 - r + r * math.sin(a)) for a in CORNER] + [(L.RECESS["x"], y1)]
    return right + [(-x, y) for x, y in reversed(right)]


def case(m):
    """The red case: its front piece above and below the band, its long body with the seam round it, and the groove between them."""
    y0, gloss, rows, (foot, brow) = L.DRIVE["split"][0], m["gloss"], L.DRIVE["rows"], L.BAND["z"]
    parts = []
    for some in ([row for row in rows if row[0] <= foot], [row for row in rows if row[0] >= brow]):
        lines = [[(x, y, z) for x, y in front_path(h, f, y0, L.DRIVE["r"])] for z, h, f, _ in some]
        parts.append(wall("front", lines, gloss, outwards))
    side = [(z, L.between([(row[0], row[1]) for row in rows], z)) for z in (foot, 26.0, 37.0, 50.0, brow)]
    for s in (-1, 1):
        parts.append(wall("cheek", [[(s * h, y, z) for y in (L.BAND["side"], y0)] for z, h in side], gloss, (s, 0, 0)))
    parts = [tint(smoothed(o, 38.0), gloss, "red") for o in parts + [body(gloss)]]
    return parts + lids(m) + groove(m) + hollow(m) + feet(m)


def outwards(p):
    return Vector((p.x, p.y - 123.0, 0.0))


def body(gloss):
    """The case behind its front piece: its outline at each height, sunk along the seam, the hollow left out of its back."""
    y1, r, rows, (low, high, deep) = L.DRIVE["split"][1], L.DRIVE["r"], L.DRIVE["rows"], L.SEAM
    at = [(z, h, b) for z, h, _, b in rows]
    top = L.RECESS["z"]                                    # the hollow has a line along its top
    at.append((top, *(L.between([(row[0], row[k]) for row in rows], top) for k in (1, 3))))
    at += [(z, h - deep, b - deep) for (_, h, _, b), z in zip([row for row in rows if row[0] in (low, high)], (low + 0.25, high - 0.25))]
    lines = [[(x, y, z) for x, y in back_path(h, b, y1, r)] for z, h, b in sorted(at)]
    middle, under = len(CORNER) + 1, sum(line[0][2] <= top for line in lines)
    obj = strip("body", lines, gloss, keep=lambda row, column: not (column == middle and row < under - 1))
    if sum(p.normal.dot(outwards(p.center)) * p.area for p in obj.data.polygons) < 0:
        obj.data.flip_normals()
    return obj


def lids(m):
    """The case's top and bottom, and the battery lid's edge in its back."""
    gloss, (y0, y1), r, x = m["gloss"], L.DRIVE["split"], L.DRIVE["r"], L.RECESS["x"]
    (zt, ht, ft, bt), (zb, hb, fb, bb) = L.DRIVE["rows"][-1], L.DRIVE["rows"][0]
    faces = [([(a, b, zt) for a, b in front_path(ht, ft, y0, r)], (0, 0, 1)), ([(a, b, zt) for a, b in back_path(ht, bt, y1, r)], (0, 0, 1)),
             ([(a, b, zb) for a, b in front_path(hb, fb, y0, r)], (0, 0, -1)), ([(hb, y1, zb), (hb, L.RECESS["y"], zb), (-hb, L.RECESS["y"], zb), (-hb, y1, zb)], (0, 0, -1))]
    for s in (-1, 1):
        tail = [(a, b) for a, b in back_path(hb, bb, y1, r)[1:len(CORNER) + 2]]
        faces.append(([(s * hb, L.RECESS["y"], zb)] + [(s * a, b, zb) for a, b in tail] + [(s * x, L.RECESS["y"], zb)], (0, 0, -1)))
    lid, back = L.LID, lambda z: L.between([(a[0], a[3]) for a in L.DRIVE["rows"]], z) + ON
    line = [([(a, back(z), z) for a, z in rect(-lid["x"], lid["x"], lid["z"] - 0.35, lid["z"] + 0.35)], (0, 1, 0))]
    line += [([(a, back(z), z) for a, z in rect(s * lid["x"] - 0.35, s * lid["x"] + 0.35, lid["z"], 66.9)], (0, 1, 0)) for s in (-1, 1)]
    return [tint(quads("lid", faces, gloss), gloss, "red"), tint(quads("line", line, gloss), gloss, "maroon")]


def groove(m):
    """The groove round the case behind its front piece."""
    (y0, y1), deep = L.DRIVE["split"], L.DRIVE["groove"]

    def around(by):
        right = [(h - by, max(by, min(z, L.DRIVE["height"] - by))) for z, h, _, _ in L.DRIVE["rows"]]
        return right + [(-x, z) for x, z in reversed(right)]
    lines = [[(x, y, z) for x, z in around(by)] for y, by in ((y0, 0.0), (y0, deep), (y1, deep), (y1, 0.0))]
    obj = wall("groove", lines, m["gloss"], lambda p: Vector((p.x, 0.0, p.z - 30.0)), closed=True)
    return [tint(obj, m["gloss"], "maroon")]


def hollow(m):
    """The hollow in the back: the adapter's socket, the power jack and their labels in its wall."""
    x, y, z = L.RECESS["x"], L.RECESS["y"], L.RECESS["z"]
    b = lambda v: L.between([(a[0], a[3]) for a in L.DRIVE["rows"]], v)  # noqa: E731
    faces = [([(-x, y, 0.0), (x, y, 0.0), (x, y, z), (-x, y, z)], (0, 1, 0)), ([(-x, y, z), (x, y, z), (x, b(z), z), (-x, b(z), z)], (0, 0, -1))]
    faces += [([(s * x, y, 0.0), (s * x, b(0.0), 0.0), (s * x, b(9.3), 9.3), (s * x, b(z), z), (s * x, y, z)], (-s, 0, 0)) for s in (-1, 1)]
    parts = [tint(quads("hollow", faces, m["gloss"]), m["gloss"], "red")]
    black = m["black"]
    (x0, x1), (z0, z1) = L.PORT["x"], L.PORT["z"]
    parts.append(tint(box("port", x0, x1, y - 1.0, y + 0.5, z0, z1, black), black, "black"))
    parts.append(tint(quads("port", [([(a, y + 0.5 + ON, c) for a, c in rect(x0 + 1.5, x1 - 1.5, z0 + 1.8, z1 - 1.8)], (0, 1, 0))], black), black, "deep"))
    (x0, x1), (z0, z1) = L.JACK["x"], L.JACK["z"]
    parts.append(tint(quads("jack", [([(a, y + ON, c) for a, c in rect(x0, x1, z0, z1)], (0, 1, 0))], m["gloss"]), m["gloss"], "maroon"))
    hole = lathe("jack", [(3.0, 0.0), (0.0, 0.0)], black, 16)
    hole.data.transform(Matrix.Translation(((x0 + x1) / 2, y + 2 * ON, (z0 + z1) / 2 - 2.0)) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    parts.append(tint(hole, black, "deep"))
    for name, ((x0, x1), (z0, z1)) in L.TAGS.items():
        parts.append(printed(name, black, lambda u, v, x1=x1, z0=z0: (x1 - u, y + ON, z0 + v), (0, 1, 0)))
    return parts


def feet(m):
    xs, ys = L.DRIVE_FEET["at"]
    r, down = L.DRIVE_FEET["r"], L.DRIVE_FEET["down"]
    out = []
    for x, y in [(x, y) for x in xs for y in ys]:
        foot = lathe("foot", [(r - 0.5, -down), (r, -down + 0.5), (r, 0.1)], m["black"], 20)
        foot.data.transform(Matrix.Translation((x, y, 0.0)))
        sole = quads("sole", [([(x + (r - 0.5) * math.cos(a), y + (r - 0.5) * math.sin(a), -down) for a in [2 * math.pi * k / 20 for k in range(20)]], (0, 0, -1))], m["black"])
        out += [tint(o, m["black"], "cord") for o in (foot, sole)]
    return out


# ---- The drive's front -------------------------------------------------------------------------------------------------------------

def round_end(x, side, by):
    """From x on the band's face round its corner to the side's end, sunk by `by`; side: which end."""
    r, face = L.BAND["r"], L.BAND["x"]
    pts = [(abs(x), L.BAND["y"] + by)] + [(face + (r - by) * math.sin(a), L.BAND["y"] + r - (r - by) * math.cos(a)) for a in CORNER] + [(face + r - by, L.BAND["side"])]
    return [(side * a, b) for a, b in pts]


def band(m):
    """The black band: its middle with the bay's opening, and its ends, ribbed and grooved, going round the corners."""
    black, (foot, brow), y, x = m["black"], L.BAND["z"], L.BAND["y"], L.BAND["x"]
    ribs, ends, gap = L.RIBS, L.ENDS, L.GAP
    right = [(x, foot), (x, ribs["z"][0]), (ribs["x"][1] - gap, ribs["z"][0]), (ribs["x"][1] - gap, ribs["z"][1]), (x, ribs["z"][1]), (x, ends["z"][0]), (ends["x"][1] - gap, ends["z"][0]),
             (ends["x"][1] - gap, ends["z"][1]), (x, ends["z"][1]), (x, brow)]
    left = [(-x if abs(p) == x else (ribs if v in ribs["z"] else ends)["x"][0] + gap, v) for p, v in reversed(right)]
    bay = soft(*L.BAY["x"], *L.BAY["z"], 1.2)
    parts = [tint(flat("band", right + left, [bay], black, lambda u, v: (u, y, v), step=18.0), black, "band")]
    away = lambda p: Vector((p.x * 0.4, -30.0 if p.y < 1 else 0.0, 0.0))  # noqa: E731
    for k, side in enumerate((-1, 1)):
        for part in (ribs, ends):
            lines = [[(a, b, z) for a, b in round_end(part["x"][k], side, by)] for z, by in part["rows"]]
            parts.append(tint(smoothed(wall("end", lines, black, away), 42.0), black, "band"))
        for z0, z1 in ((foot, ribs["z"][0]), (ribs["z"][1], ends["z"][0]), (ends["z"][1], brow)):
            lines = [[(a, b, z) for a, b in round_end(x, side, 0.0)] for z in (z0, z1)]
            parts.append(tint(smoothed(wall("end", lines, black, away), 42.0), black, "band"))
    beds = [([(u, y + 1.15, v) for u, v in rect(s - 3.0, s + 3.0, part["z"][0] - 1.5, part["z"][1] + 1.5)], (0, -1, 0)) for part in (ribs, ends) for s in part["x"]]
    rims = [[(a, b, z) for side in (-1, 1) for a, b in round_end(x, side, 0.0)[::side]] for z in (foot, brow)]        # its upper and lower edges, a hair proud of the red
    beds += [(rims[0], (0, 0, -1)), (rims[1], (0, 0, 1))]
    end = L.BAND["side"]                                   # and what the grooves run up against at the sides
    beds += [([(side * a, end, z) for a, z in rect(x - 1.0, x + L.BAND["r"], foot, brow)], (0, -1, 0)) for side in (-1, 1)]
    parts.append(tint(quads("gap", beds, black), black, "deep"))
    parts.append(printed("front", black, lambda u, v: (u, y - ON, v), (0, -1, 0)))
    parts.append(printed("lamp", black, lambda u, v: (u, y - ON, v), (0, -1, 0)))
    return parts + slot(m, bay)


def slot(m, bay):
    """The bay, the slot's funnel in its floor with the cut-out for a thumb, and the slot going in."""
    black, y, inner = m["black"], L.BAND["y"], FLOOR + L.MOUTH["deep"]
    (ox0, ox1), (oz0, oz1) = L.MOUTH["outer"]
    (ix0, ix1), (iz0, iz1) = L.MOUTH["inner"]
    (tx0, tx1), (tz0, tz1) = L.THUMB["outer"], L.THUMB["z"]
    mouth = [(ox0, oz0), (tx0, oz0), (tx0, tz0), (tx1, tz0), (tx1, oz0), (ox1, oz0), (ox1, oz1), (tx1, oz1), (tx1, tz1), (tx0, tz1), (tx0, oz1), (ox0, oz1)]
    parts = [tint(rim("bay", [(bay, 0.0), (bay, L.BAY["deep"])], black, lambda u, v, h: (u, y + h, v)), black, "band"),
             tint(flat("bay", bay, [mouth], black, lambda u, v: (u, FLOOR, v), step=18.0), black, "band")]
    o, i = lambda u, v: (u, FLOOR, v), lambda u, v: (u, inner, v)
    faces = [([o(ox0, oz0), o(tx0, oz0), i(tx0, iz0), i(ix0, iz0)], (0, 0, 1)), ([o(tx1, oz0), o(ox1, oz0), i(ix1, iz0), i(tx1, iz0)], (0, 0, 1)),
             ([o(ox0, oz1), o(tx0, oz1), i(tx0, iz1), i(ix0, iz1)], (0, 0, -1)), ([o(tx1, oz1), o(ox1, oz1), i(ix1, iz1), i(tx1, iz1)], (0, 0, -1)),
             ([o(ox0, oz0), o(ox0, oz1), i(ix0, iz1), i(ix0, iz0)], (1, 0, 0)), ([o(ox1, oz0), o(ox1, oz1), i(ix1, iz1), i(ix1, iz0)], (-1, 0, 0)),
             ([o(tx0, tz0), o(tx1, tz0), i(tx1, iz0), i(tx0, iz0)], (0, -1, 1)), ([o(tx0, tz1), o(tx1, tz1), i(tx1, iz1), i(tx0, iz1)], (0, -1, -1))]
    faces += [([o(t, a), o(t, b), i(t, c)], (s, 0, 0)) for t, s in ((tx0, 1), (tx1, -1)) for a, b, c in ((tz0, oz0, iz0), (tz1, oz1, iz1))]
    for tone, some in (("ledge", faces[:2]), ("ramp", faces[6:7]), ("band", faces[2:6] + faces[7:])):      # what faces up catches the light
        parts.append(tint(quads("mouth", some, black), black, tone))
    end = inner + L.SLOT["deep"]
    way = [([(ix0, inner, z), (ix1, inner, z), (ix1, end, z), (ix0, end, z)], (0, 0, up)) for z, up in ((iz0, 1), (iz1, -1))]
    way += [([(x, inner, iz0), (x, end, iz0), (x, end, iz1), (x, inner, iz1)], (s, 0, 0)) for x, s in ((ix0, 1), (ix1, -1))]
    way.append(([(ix0, end, iz0), (ix1, end, iz0), (ix1, end, iz1), (ix0, end, iz1)], (0, -1, 0)))
    parts.append(tint(quads("slot", way, black), black, "deep"))
    e, g = L.EJECT, 0.45
    hole = [([(u, FLOOR - ON, v) for u, v in rect(e["x"][0] - g, e["x"][1] + g, e["z"][0] - g, e["z"][1] + g)], (0, -1, 0))]
    parts.append(tint(quads("hole", hole, black), black, "deep"))
    x, z, r = L.LAMP
    for tone, size, up in (("deep", r + 0.5, 1.5), ("lamp", r, 2.5)):
        parts.append(disc(black, tone, x, z, size, y - up * ON))
    return parts


def disc(mat, tone, x, z, r, y):
    return tint(quads("disc", [([(x + r * math.cos(t), y, z + r * math.sin(t)) for t in [2 * math.pi * k / 18 for k in range(18)]], (0, -1, 0))], mat), mat, tone)


def eject(m):
    """The yellow button, its origin at its place with no card in."""
    e = L.EJECT
    (x0, x1), (z0, z1) = e["x"], e["z"]
    w, h = (x1 - x0) / 2, (z1 - z0) / 2
    ring = lambda d, y: [(x, y, z) for x, z in soft(-w + d, w - d, -h + d, h - d, 0.5, 2)]  # noqa: E731
    obj = solid("eject", [ring(0.0, e["long"]), ring(0.0, -e["proud"] + 0.5), ring(0.15, -e["proud"] + 0.15), ring(0.5, -e["proud"])], m["black"])
    return tint(smoothed(obj, 40.0), m["black"], "yellow"), Vector(((x0 + x1) / 2, FLOOR, (z0 + z1) / 2))


def lamp(m):
    """The operating lamp lit, a disc over the dark one."""
    x, z, r = L.LAMP
    return disc(m["black"], "lit", 0.0, 0.0, r * 1.12, 0.0), Vector((x, L.BAND["y"] - 3.5 * ON, z))


# ---- The disk card -------------------------------------------------------------------------------------------------------------------

def disk(m):
    """The disk card, its middle at its origin, lying flat, side A up, the end with its window going in first."""
    (w, long), t = L.DISK["size"], L.DISK["thick"]
    shape = lambda d: soft(-w / 2 + d, w / 2 - d, -long / 2 + d, long / 2 - d, 1.6, 3)  # noqa: E731
    card = solid("disk", [[(x, y, z) for x, y in shape(d)] for d, z in ((0.35, -t / 2), (0.0, -t / 2 + 0.35), (0.0, t / 2 - 0.35), (0.35, t / 2))], m["black"])
    tint(smoothed(card, 30.0), m["black"], "disk")
    a, b = (ATLASES["black"].uv(name, w, long) for name in ("side_a", "side_b"))
    paint(card, m["black"], lambda co: a(co.x + w / 2, long / 2 - co.y), lambda c, n, kind: n.z > 0.95)
    paint(card, m["black"], lambda co: b(w / 2 - co.x, long / 2 - co.y), lambda c, n, kind: n.z < -0.95)
    return card, Vector((L.DISK["x"], FLOOR + L.MOUTH["deep"] - L.DISK["inside"] + long / 2 + 4.0, L.DISK["z"]))


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

OUT, POP, RISE = 112.0, 34.0, 26.0                         # how far before its place the card waits; how far a press sends it; how high it turns


def card_pose(f):
    if f < 12 or f >= 226:
        return Pose(y=-OUT, scale=HIDDEN)
    if f < 24:
        return Pose(y=-OUT, scale=max(HIDDEN, back_out(phase(f, 12, 20))))
    if f < 104:
        return Pose(y=-OUT * (1 - smooth(phase(f, 24, 42))))
    if f < 112:
        return Pose(y=-POP * ease_out(phase(f, 104, 109)))
    if f < 122:                                            # drawn out, then up
        t = smooth(phase(f, 112, 122))
        return Pose(y=-POP - (OUT - POP) * t, z=RISE * smooth(phase(f, 119, 128)))
    if f < 146:                                            # turned over: side B up
        return Pose(y=-OUT, z=RISE * smooth(phase(f, 119, 128)) * (1 - smooth(phase(f, 138, 146))), roll=180.0 * smooth(phase(f, 122, 142)))
    if f < 206:
        return Pose(y=-OUT * (1 - smooth(phase(f, 146, 164))), roll=180.0)
    if f < 213:
        return Pose(y=-POP * ease_out(phase(f, 206, 211)), roll=180.0)
    return Pose(y=-POP - (OUT - POP) * smooth(phase(f, 213, 222)), roll=180.0, scale=max(HIDDEN, 1 - ease_in(phase(f, 219, 226))))


def button_pose(f):
    """Flush with no card in; out while one is; pushed in to send it out."""
    out = 0.0
    for seated, pressed in ((40, 100), (162, 202)):
        out += back_out(phase(f, seated, seated + 4)) * (1 - smooth(phase(f, pressed, pressed + 4))) if f >= seated else 0.0
    return Pose(y=-L.EJECT["out"] * out)


def timeline(f):
    reading = (48 <= f < 94 or 170 <= f < 198) and (f // 3) % 5 != 4
    on = smooth(phase(f, 4, 8)) * (1 - smooth(phase(f, 230, 234)))
    return {"disk": card_pose(f), "eject": button_pose(f), "lamp": Pose() if reading else Pose(scale=HIDDEN), "power": Pose(y=L.POWER["travel"] * on)}


# ---- Main --------------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    print_, dark = (bpy.data.images.load(os.path.join(images, name)) for name in ("fds_print.png", "fds_dark.png"))
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(shell=print_, gloss=print_, black=dark))

    whole, slide, slide_at = famicom.build(m)
    whole = case(m) + band(m) + whole
    stand = Vector(L.STAND)
    for number, side in (("I", -1), ("II", 1)):
        pad, start = famicom_pad.build(m, number)
        whole += moved(pad + famicom_pad.lead(m, start, side), stand)
    adapter, leaves, _ = ram_adapter.build(m)
    seat = stand + Vector(L.SEAT)
    whole += moved(adapter, seat)
    port = L.PORT
    plug, end, _ = ram_adapter.plug(m, (sum(port["x"]) / 2, L.RECESS["y"] + 0.6, sum(port["z"]) / 2))
    whole += plug + [ram_adapter.lead(m, leaves + seat, end)]

    parts = dict(power=(slide, slide_at), eject=eject(m), lamp=lamp(m))
    for obj, where in parts.values():                      # each where it rests, while the shade is baked
        obj.location = where
    everything = whole + [slide, parts["eject"][0]]
    shallow = [o for o in everything if o.name.split(".")[0] in ("bed", "hole", "panel", "rail", "mouth")]       # hollows too shallow to go as dark as deep ones
    for objects, strength in (([o for o in everything if o not in shallow], 0.72), (shallow, 0.42)):
        shade(objects, everything, reach=26.0, strength=strength, rays=64, ground=-L.DRIVE_FEET["down"])
    card, card_at = disk(m)
    shade([card, parts["lamp"][0]], [card], strength=0.0)
    parts["disk"] = (card, card_at)
    finish("fds", join(whole, "fds"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Famicom Disk System", shaded=True)


if __name__ == "__main__":
    main()
