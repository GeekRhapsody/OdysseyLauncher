"""The PlayStation 5 card's DualSense, for ps5.py: its two halves moulded (ps4_pad.Mould) to the rim traced from photographs, the
touchpad running over its far edge with the light bar in the gaps beside it, the clear d-pad and buttons, the sticks on their
black housings, the PS button in the mark's own shape, the pills and the mute button, the shoulder buttons and triggers. The
measurements are ps5_layout's; its face, black middle and white sides, is in ps5_print.py's ps5_parts.png. Blender's Python.
"""

import math

import bpy
from mathutils import Matrix, Vector

import ps5_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import join
from ps4_pad import Mould, circle, everywhere, moved
from relief import lathe, shade, strip
from saturn import inset, smooth_outline

P = L.PAD
ATLAS = Atlas(L.ATLAS, L.PARTS, L.PART_SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE = ATLAS.uv("face", X1 - X0, Y1 - Y0)
MOULD = Mould(smooth_outline([p for p in reversed(L.RIM)] + [(-x, y, z, wide) for x, y, z, wide in L.RIM[1:-1]], per=2), L.blend)
TOP, UNDER = MOULD.surface(L.MIDDLE, L.GRIP), MOULD.surface(L.UNDER_MIDDLE, L.UNDER_GRIP)


def tinted(part, m, tone, mat="pad"):
    return coloured(part, m[mat], ATLAS, tone)


def printed(part, m, keep=everywhere, mat="pad"):
    """The face's print, from straight above."""
    paint(part, m[mat], lambda co: FACE(co.x - X0, Y1 - co.y), keep)
    return part


def shell(m):
    pods = [circle(way * P["stick"][0], P["stick"][1], P["pod"][1][0] - 1.4, 24) for way in (-1, 1)]     # under the housings, for their bowls
    top = MOULD.half(m["pad"], "face", TOP, pods, [], 7.0, (0.6, 1.8, 3.8, 6.6, 10.4, 15.0), False)
    under = MOULD.half(m["pad"], "under", UNDER, [], [], 11.0, (0.8, 2.8, 6.4, 12.0), True)
    return [printed(top, m), tinted(under, m, "body")]


def block(m, outline, low, high, tone, name, soft=0.5, mat="pad"):
    """A button's block: its outline from low to high (each a height, or a function of a point), its top edge rounded."""
    at = lambda h, x, y: h(x, y) if callable(h) else h  # noqa: E731
    ring = lambda d, h, drop: [(x, y, at(h, x, y) - drop) for x, y in (inset(outline, d) if d else outline)]  # noqa: E731
    part = solid(name, [ring(0.0, low, 0.0), ring(0.0, high, soft), ring(soft * 0.35, high, soft * 0.3), ring(soft, high, 0.0)], m[mat])
    return smoothed(tinted(part, m, tone, mat), 50.0)


def plate(m, grow, low, high, tone, name):
    """A plate in the touchpad's shape, following the face: from low to high over it, wider by grow."""
    rows = L.touch_rows(grow)
    face = lambda y, up: L.along(L.MIDDLE, y) + up  # noqa: E731
    top = strip(name, [[(k * x, y, face(y, high)) for k in (-1.0, -0.5, 0.0, 0.5, 1.0)] for y, x in rows], m["pad"])
    ring = [(-x, y) for y, x in reversed(rows)] + [(x, y) for y, x in rows]
    wall = strip(name, [[(x, y, face(y, up)) for x, y in ring] for up in (low, high)], m["pad"])
    return smoothed(tinted(join([top, wall], name), m, tone), 40.0)


def touchpad(m):
    """The touchpad over the black gap round it, bent down over the far edge."""
    (x, y1), gap = P["touch"][0], P["gap"]
    top = L.along(L.MIDDLE, y1)
    bend = [(y1 + 1.4, -13.6), (y1 + 1.5, top - 2.2), (y1 + 0.9, top - 0.3), (y1 - 0.2, top + 0.66)]
    front = strip("touchpad", [[(k * x, y, z) for k in (1.0, 0.33, -0.33, -1.0)] for y, z in bend], m["pad"])
    behind = strip("gap", [[(k * (x + gap), y, z) for k in (1.0, -1.0)] for y, z in ((y1 + 0.4, -15.2), (y1 + 0.9, -13.4), (y1 + 0.9, top - 1.0), (y1 - 0.3, top + 0.1))], m["pad"])
    return [plate(m, gap, -2.0, 0.15, "dark", "gap"), plate(m, 0.0, -1.0, 0.7, "body", "touchpad"), smoothed(tinted(front, m, "body"), 60.0), tinted(behind, m, "dark")]


def on_face(x, y, up=0.0):
    return Vector((x, y, TOP(x, y) + up))


def tilted(part, x, y):
    """A part laid on the face there."""
    e = 2.0
    normal = Vector((-(TOP(x + e, y) - TOP(x - e, y)) / (2 * e), -(TOP(x, y + e) - TOP(x, y - e)) / (2 * e), 1.0)).normalized()
    part.data.transform(Vector((0.0, 0.0, 1.0)).rotation_difference(normal).to_matrix().to_4x4())
    return moved(part, on_face(x, y))


def fixed(m):
    """What stands on it and never moves: the touchpad, the housings, the PS button, the pills, the mute button and the shoulders."""
    parts = touchpad(m)
    x, y = P["stick"]
    rows, hole = P["pod"], P["hole"]
    for way in (-1, 1):
        where = Vector((way * x, y, 0.0))
        profile = [(rows[0][0], rows[0][1] - 4.0), rows[0], rows[1], ((rows[1][0] + rows[2][0] * 2) / 3, (rows[1][1] + rows[2][1] * 2) / 3), rows[2],
                   ((rows[2][0] + rows[3][0]) / 2, (rows[2][1] + rows[3][1]) / 2 + 0.35), rows[3], (hole, rows[3][1] - 0.6), (hole - 0.4, rows[3][1] - 7.0)]
        parts.append(moved(smoothed(tinted(lathe("pod", profile, m["pad"], 40), m, "black"), 40.0), where))
        parts.append(moved(tinted(lathe("bowl", [(hole - 0.4, rows[3][1] - 7.0), (0.0, rows[3][1] - 7.1)], m["pad"], 24), m, "dark"), where))
    (px, py), (w, h) = P["pill"], P["small"]
    for way in (-1, 1):
        pill = block(m, rounded(0.0, 0.0, w, h, w / 2 - 0.05, 4), -1.6, 0.8, "key", "pill")
        pill.data.transform(Matrix.Rotation(math.radians(P["lean"] * way), 4, "Z"))
        parts.append(tilted(pill, way * px, py))
    w, h = P["mute_size"]
    parts.append(tilted(block(m, rounded(0.0, 0.0, w, h, h / 2 - 0.05, 4), -1.0, 0.6, "unlit", "mute", 0.3), *P["mute"]))
    return parts + shoulders(m)


def shoulders(m):
    """L1 and R1 across its far corners, and the triggers under them."""
    parts = []
    for way in (-1, 1):
        def bent(name, rings):
            """rings: (x, how far back from the front, the profile's (y, z)) at stations across."""
            part = solid(name, [[(way * x, y, z) for y, z in ring] for x, ring in rings], m["pad"])
            return smoothed(tinted(part, m, "shoulder"), 50.0)
        bumper = lambda k: [(16.0, -8.0), (23.4 - k, -7.4 - 0.8 * k), (26.4 - 1.3 * k, -9.6 - k), (27.2 - 1.5 * k, -13.0), (27.0 - 1.4 * k, -20.6), (16.0, -20.6)]  # noqa: E731
        parts.append(bent("bumper", [(39.0, bumper(1.6)), (40.6, bumper(0.4)), (45.0, bumper(0.0)), (52.0, bumper(0.5)), (56.6, bumper(2.2)), (59.4, bumper(4.4))]))
        trigger = lambda k: [(12.0, -21.2), (27.0 - 1.4 * k, -21.2), (28.4 - 1.4 * k, -27.0), (30.2 - 1.6 * k, -33.4), (32.0 - 2.0 * k, -38.0 + 1.2 * k), (30.4 - 2.0 * k, -40.6 + 1.6 * k), (26.0 - k, -39.0 + 1.6 * k), (20.0, -33.0), (12.0, -30.0)]  # noqa: E731
        parts.append(bent("trigger", [(39.6, trigger(1.8)), (41.4, trigger(0.5)), (45.4, trigger(0.0)), (51.0, trigger(0.2)), (55.0, trigger(1.2)), (57.6, trigger(3.0))]))
    return parts


def lights(m):
    """The light bar in the gaps down the touchpad's sides, and the first player's light under its middle."""
    (x0, y0), (x1, y1), low = P["touch"]
    parts = []
    for way in (-1, 1):
        rows = []
        for t in (0.03, 0.3, 0.6, 0.9, 1.0):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = L.along(L.MIDDLE, y) + 0.42
            pair = [(way * (x + 0.05), y, z), (way * (x + P["gap"] - 0.05), y, z)]
            rows.append(pair if way > 0 else pair[::-1])
        parts.append(tinted(strip("light", rows[::-1], m["pad"]), m, "blue"))
    z = L.along(L.MIDDLE, low - 0.8) + 0.4
    parts.append(tinted(strip("light", [[(-2.4, y, z), (2.4, y, z)] for y in (low - 1.25, low - 0.35)], m["pad"]), m, "white"))
    return join(parts, "pad_light")


# ---- What moves ----------------------------------------------------------------------------------------------------------------

def stick(m):
    """A stick about its foot: its neck and its cap, dished in its ribbed rim."""
    r, z = P["cap"], P["cap_z"]
    cap = lathe("cap", [(4.0, -5.0), (4.4, z - 5.2), (r - 1.6, z - 4.4), (r - 0.2, z - 3.2), (r, z - 1.9), (r - 0.4, z - 0.6), (r - 1.5, z), (r - 2.8, z - 0.25)], m["pad"], 32)
    dish = lathe("dish", [(r - 2.8, z - 0.25), (r - 3.6, z - 0.9), (r * 0.35, z - 0.7), (0.0, z - 0.65)], m["pad"], 32)
    return join([smoothed(tinted(cap, m, "cap"), 60.0), smoothed(tinted(dish, m, "cap_top"), 60.0)], "stick")


def dpad(m):
    """The d-pad about its middle: four clear keys, each with its arrow."""
    keys, up = [], P["key"]["up"]
    for turn in range(4):
        c, s = (1, 0, -1, 0)[turn], (0, 1, 0, -1)[turn]
        shape = [(u * c - v * s, u * s + v * c) for u, v in L.key_shape()]
        key = block(m, shape, -1.0, up, "key", "key", 0.8, "shine")
        paint(key, m["shine"], lambda co: FACE(co.x - P["disc"] - X0, Y1 - co.y), lambda c_, n, kind: n.z > 0.5)
        keys.append(key)
    return join(keys, "dpad")


def button(m, name):
    r, up = P["button_r"], P["button_up"]
    part = lathe(name, [(r, -1.5), (r, up - 0.7), (r - 0.4, up - 0.2), (r - 1.1, up), (0.0, up + 0.1)], m["shine"], 28)
    smoothed(tinted(part, m, "key", "shine"), 50.0)
    uv = ATLAS.uv(name, 2 * r, 2 * r)
    paint(part, m["shine"], lambda co: uv(co.x + r, r - co.y), lambda c, n, kind: n.z > 0.3)
    return part


def lit(objects, turn):
    """Bakes the way its parts face on the card (ps5_layout.plastic) over their shade."""
    for obj in objects:
        mesh = obj.data
        layer = mesh.color_attributes["Shade"]
        for loop, normal in zip(mesh.loops, mesh.corner_normals):
            v = layer.data[loop.index].color[0] * L.plastic(turn @ Vector(normal.vector), L.PAD_LIES["lit"])
            layer.data[loop.index].color = (v, v, v, 1.0)


def build(m):
    """The controller where it stands: its part of the set, its moving parts {name: (part, place)}, and the way its face looks."""
    still = shell(m) + fixed(m)
    d, b, (sx, sy) = P["disc"], P["button"], P["stick"]
    parts = {name: (stick(m), Vector((way * sx, sy, 0.0))) for name, way in (("left", -1), ("right", 1))}
    parts["dpad"] = (dpad(m), Vector((-d, 0.0, 0.0)))
    for name, (u, v) in dict(triangle=(0, b), circle=(b, 0), cross=(0, -b), square=(-b, 0)).items():
        parts[name] = (button(m, name), Vector((d + u, v, 0.0)))
    parts["pad_light"] = (lights(m), Vector((0.0, 0.0, 0.0)))
    for part, where in parts.values():
        moved(part, where)
    lies = L.PAD_LIES                                                # upright on its grips, its face to the front, then leant back and turned
    turn = Matrix.Rotation(math.radians(lies["face"]), 3, "Z") @ Matrix.Rotation(math.radians(90.0 - lies["back"]), 3, "X") @ Matrix.Rotation(math.radians(lies["roll"]), 3, "Z")
    low = min((turn @ v.co).z for part in still for v in part.data.vertices)
    x, y = lies["at"]
    place = Matrix.Translation((x, y, L.STAND["profile"][0][1] - low)) @ turn.to_4x4()
    movers = [part for name, (part, _) in parts.items() if name != "pad_light"]
    bpy.context.view_layer.update()
    shade(still + movers, still + movers, reach=11.0, strength=0.55, rays=48)
    lit(still + movers, turn)
    shade([parts["pad_light"][0]], still, strength=0.0)
    whole = join(still, "controller")
    whole.data.transform(place)
    out = {}
    for name, (part, _) in parts.items():
        where = place @ parts[name][1]
        part.data.transform(Matrix.Translation(-where) @ place)
        out[name] = (part, where)
    return whole, out, turn @ Vector((0.0, 0.0, 1.0))
