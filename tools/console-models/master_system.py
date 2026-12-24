"""The console theme's Master System model (godot/themes/console/models/systems/mastersystem.glb): the first Sega Master System
and its Control Pad.

Built in Blender from the real one's measurements (master_system_layout.py: seven photographs solved together). The upper shell
is a solid given by its faces' planes (wii.Block), its edges rounded between them, each face a sheet cut for what is in it: the
card slot, out of the deck and the front, the power button's hole and the sockets' recess, the cartridge slot with its blocks and
its dust flap, the back's 159 vent holes and its sockets, and the grooves down the ends, which run out through their top edges.
The base is a second solid, set in under the lip. The insert's gap, the deck's brushed sheet and its stripe lie on the faces; the
red panel stands a little out of the hood.

It's black on a dark grid and stays black: the light a studio's lamps would leave on it, as the card is turned, is baked into its
vertex colours (mega_drive.lit()), with the shade in its hollows, so its faces and edges tell apart. What is printed is one
texture, master_system_print.py's; the Control Pad, plugged into CONTROL 1 in front of it, is master_system_pad.py's.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (over the slot, shrunk to nothing), the
flap on its hinge, POWER, PAUSE, the POWER ON window lit and unlit (swapped by depth), and the pad's D-pad, 1 and 2.

The `focused` clip (8 s, looping): the cartridge (a made-up game, Odyssey) drops into the slot, pushing the flap down; POWER goes in
and stays in, and the POWER ON window lights green, as the real one's does; the D-pad rocks and 1 and 2 are pressed, PAUSE twice;
POWER comes out, the window goes dark, and the cartridge rises out, the flap springing shut under it, and goes.

Three materials (satin, matte, pad) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/master_system_print.py artifacts/mastersystem
    blender -b --factory-startup --python tools/console-models/master_system.py -- artifacts/mastersystem godot/themes/console/models/systems/mastersystem.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import master_system_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive import everywhere, lit  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade  # noqa: E402
from wii import Block  # noqa: E402

ROUGHNESS = dict(satin=0.5, matte=0.9, pad=0.45)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                    # how far what lies on a face stands out of it


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(x, y, r, count=22):
    return [(x + r * math.cos(2 * math.pi * k / count), y + r * math.sin(2 * math.pi * k / count)) for k in range(count)]


def ccw(points):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    return points if area > 0 else points[::-1]


# ---- The two solids ---------------------------------------------------------------------------------------------------------

def standing(points, axis, side):
    """A plane for Block through two (across, z) points, across being x (axis 0, its left side's mirrored) or y (1), facing out on
    its side (-1 or 1)."""
    (a, za), (b, zb) = [(p * side, z) for p, z in points] if axis == 0 else points
    way, at = [0.0, 0.0, 0.0], [0.0, 0.0, za]
    turn = side * (zb - za)                                # which of the line's two normals looks out
    way[axis], way[2], at[axis] = (zb - za) * turn, (a - b) * turn, a
    return tuple(way), tuple(at)


class Case(Block):
    """A Block whose holes are given by their places in space, and whose edges can have gaps."""

    def hole(self, name, points):
        """Points in space on a face, as its own outline."""
        return ccw([self.uv(name, Vector(p)) for p in points])

    def run(self, pair, axis, mat, gaps=()):
        """The rounding of an edge, but for the gaps: (from, to) along axis."""
        p, q = sorted((c for trio, c in self.corners.items() if set(pair) <= set(trio)), key=lambda c: c[axis])
        spans, start = [], p[axis]
        for a, b in sorted(gaps):
            spans.append((start, a))
            start = b
        spans.append((start, q[axis]))
        t = lambda c: (c - p[axis]) / (q[axis] - p[axis])  # noqa: E731
        return [self.edge(pair, p.lerp(q, t(a)), p.lerp(q, t(b)), mat) for a, b in spans if b - a > 0.01]


def shell():
    up = (0.0, 0.0, 1.0)
    lean = lambda points: (0.0, points[0][1] - points[1][1], points[1][0] - points[0][0])  # noqa: E731
    side_l, side_r = (standing(L.SIDE, 0, s) for s in (-1, 1))
    hip = lambda s: ((s * (L.HIP[1][1] - L.HIP[0][1]), 0.0, L.HIP[0][0] - L.HIP[1][0]), (s * L.HIP[0][0], 0.0, L.HIP[0][1]))  # noqa: E731
    return Case(dict(front=standing(L.FRONT, 1, -1), deck=(lean(L.DECK), (0.0, *L.DECK[0])), hood=(lean(L.HOOD), (0.0, *L.HOOD[0])),
                     ridge=(up, (0.0, 0.0, L.HEIGHT)), slope=(lean(L.SLOPE), (0.0, *L.SLOPE[0])), back=standing(L.BACK, 1, 1), left=side_l,
                     right=side_r, hip_left=hip(-1), hip_right=hip(1), lip=((0.0, 0.0, -1.0), (0.0, 0.0, L.LIP))), L.EDGE)


def foot():
    b = L.BASE
    return Case(dict(front=standing(b["front"], 1, -1), back=standing(b["back"], 1, 1), left=standing(b["side"], 0, -1),
                     right=standing(b["side"], 0, 1), top=((0.0, 0.0, 1.0), (0.0, 0.0, L.LIP + 1.0)), foot=((0.0, 0.0, -1.0), (0.0, 0.0, 0.0))),
                b["edge"])


# ---- The faces ----------------------------------------------------------------------------------------------------------------

SURFACE = dict(deck=L.deck_z, hood=L.hood_z, ridge=lambda y: L.HEIGHT, slope=L.slope_z)


def on_top(face, x0, x1, y0, y1):
    """A rectangle in the plan, on one of the top's faces."""
    z = SURFACE[face]
    return [(x, y, z(y)) for x, y in rect(x0, x1, y0, y1)]


def grooves():
    r = L.RIBS
    return [(r["first"] + k * r["pitch"], r["first"] + k * r["pitch"] + r["width"]) for k in range(r["count"])]


def groove_top():
    """Where a groove's floor comes out through the hip: (x, z)."""
    x = L.HIP[0][0] - L.RIBS["deep"]
    return x, L.line(L.HIP, x)


def side_x(z):
    (x0, z0), (x1, z1) = L.SIDE
    return x0 + (x1 - x0) * (z - z0) / (z1 - z0)


def vents():
    """The vent holes in the plan: (x0, x1, y0, y1)."""
    v = L.VENTS
    w, d = v["hole"]
    return [(v["first"] + k * v["pitch"] - w / 2, v["first"] + k * v["pitch"] + w / 2, y - d / 2, y + d / 2)
            for y in v["rows"] for k in range(v["count"])]


def d_shape(x, z, w, h):
    """A nine-pin socket's opening: wider at its top, its corners round."""
    points = []
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        half = w / 2 - (0.0 if sz > 0 else 0.9)
        for k in range(5):
            a = math.radians(a0 + 22.5 * k)
            points.append((x + sx * (half - 2.8) + 2.8 * math.cos(a), z + sz * (h / 2 - 2.8) + 2.8 * math.sin(a)))
    return points


def cuts():
    """What is cut out of the upper shell's faces: {face: its holes, each points in space}."""
    w, p, q, s = L.WELL, L.POWER["hole"], L.PORTS, L.SLOT
    front = lambda x0, x1, z0, z1: [(x, L.front_y(z), z) for x, z in rect(x0, x1, z0, z1)]  # noqa: E731
    out = {"front": [front(*w["x"], w["sill"], 40.0), front(p[0], p[1], 10.0, p[2]), front(*q["x"], *q["z"])],
           "deck": [on_top("deck", *w["x"], -5.0, w["y"])], "ridge": [on_top("ridge", *s["x"], *s["y"])],
           "slope": [on_top("slope", *v) for v in vents()],
           "back": [[(x, L.back_y(z), z) for x, z in circle(*L.REAR[k])] for k in ("din", "rf", "dc")]}
    for side, end, hip in ((-1, "left", "hip_left"), (1, "right", "hip_right")):      # the grooves, out through the top edge
        out[end] = [[(side * side_x(z), y, z) for y, z in rect(a, b, L.RIBS["foot"], 50.0)] for a, b in grooves()]
        out[hip] = [[(side * x, y, L.line(L.HIP, x)) for x, y in rect(groove_top()[0], 190.0, a, b)] for a, b in grooves()]
    return out


def faces(body, m):
    """The upper shell's sheets, cut, and its edges."""
    holes, parts = cuts(), []
    for name in body.normals:
        if name != "lip":
            mat = m["satin" if name in SURFACE else "matte"]       # those that look down are matte
            cut = [body.hole(name, h) for h in holes.get(name, [])]
            parts.append(body.sheet(name, mat, holes=cut, step=13.0 if name in ("hood", "back") else 9.0))
    gaps = {("front", "deck"): (0, [L.WELL["x"]]), ("front", "lip"): (0, [L.POWER["hole"][:2]]), ("left", "hip_left"): (1, grooves()),
            ("right", "hip_right"): (1, grooves())}
    parts += body.edges(m["satin"], skip=list(gaps))
    for pair, (axis, spans) in gaps.items():
        parts += body.run(pair, axis, m["satin"], spans)
    return [tint(o, o.data.materials[0], "body") for o in parts]


def under_lip(m):
    """The lip's underside, from the shell's foot in to the base."""
    (x0, _), (x1, _) = L.SIDE[0], L.BASE["side"][1]
    ys, yb = (L.FRONT[0][0] + 0.4, L.BASE["front"][1][0] + 0.4), (L.BACK[0][0] - 0.4, L.BASE["back"][1][0] - 0.4)
    down, z = (0, 0, -1), L.LIP
    x0, x1 = x0 - 0.4, x1 - 0.4
    ring = [rect(-x0, x0, ys[0], ys[1]), rect(-x0, x0, yb[1], yb[0]), rect(-x0, -x1, ys[1], yb[1]), rect(x1, x0, ys[1], yb[1])]
    return [tint(quads("lip", [([(x, y, z) for x, y in part], down) for part in ring], m["matte"]), m["matte"], "dark")]


def end_grooves(m):
    """What is in the ends' grooves: each its floor, the slope at its foot, and its two walls."""
    r, (gx, gz) = L.RIBS, groove_top()
    foot_, low = r["foot"], r["foot"] + 1.4
    lit_, shaded = [], []
    for side in (-1, 1):
        for a, b in grooves():
            floor = [(side * (side_x(low) - r["deep"]), low), (side * gx, gz)]
            lit_.append(([(floor[0][0], a, low), (floor[0][0], b, low), (floor[1][0], b, gz), (floor[1][0], a, gz)], (side, 0, 0)))
            edge = (side * side_x(foot_), foot_)
            lit_.append(([(edge[0], a, foot_), (edge[0], b, foot_), (floor[0][0], b, low), (floor[0][0], a, low)], (side, 0, 1)))
            wall = [edge, (side * (L.HIP[0][0] - 0.12), L.HIP[0][1] - 0.12), floor[1], floor[0]]
            for y, way in ((a, 1), (b, -1)):
                shaded.append(([(x, y, z) for x, z in wall], (0, way, 0)))
    return [tint(quads("groove", lit_, m["matte"]), m["matte"], "stem"), tint(quads("groove", shaded, m["satin"]), m["satin"], "body")]


def vent_holes(m):
    """The walls and the floor of every vent hole: straight down through the slope."""
    deep, walls, floors = 2.0, [], []
    for x0, x1, y0, y1 in vents():
        top = on_top("slope", x0, x1, y0, y1)
        low = [(x, y, z - deep) for x, y, z in top]
        for k, way in enumerate(((0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0))):
            j = (k + 1) % 4
            walls.append(([low[k], low[j], top[j], top[k]], way))
        floors.append((low, (0, 0, 1)))
    return [tint(quads("vent", walls, m["matte"]), m["matte"], "stem"), tint(quads("vent", floors, m["matte"]), m["matte"], "dark")]


def printed(name, corners, way, region, m):
    """A printed rectangle: its corners from its picture's bottom left, anticlockwise as it's read."""
    obj = quads(name, [(corners, way)], m["satin"])
    a, right, up = Vector(corners[0]), Vector(corners[1]) - Vector(corners[0]), Vector(corners[3]) - Vector(corners[0])
    uv = ATLAS.uv(region, 1.0, 1.0)
    paint(obj, m["satin"], lambda co: uv((co - a).dot(right) / right.length_squared, 1 - (co - a).dot(up) / up.length_squared), everywhere)
    return obj


def lifted(points, by):
    return [(x, y, z + by) for x, y, z in points]


def lying(face, places, tone, m, by=ON):
    """Flat rectangles on one of the top's faces."""
    return tint(quads(tone, [(lifted(on_top(face, *a), by), (0, 0, 1)) for a in places], m["satin"]), m["satin"], tone)


def deck(m):
    """What is on the deck: its brushed sheet round the card slot, the stripe, the bright line behind it, and the legends."""
    y0, y1, x, w = L.OVERLAY["y"][0], L.SHEET, L.OVERLAY["x"], L.WELL
    a, b, back = w["x"][0] - w["trim"], w["x"][1] + w["trim"], w["y"] + w["trim"]
    sheet = quads("deck", [(lifted(on_top("deck", *place), ON), (0, 0, 1)) for place in ((-x, a, y0, y1), (b, x, y0, y1), (a, b, back, y1))],
                  m["satin"])
    uv = ATLAS.uv("deck", 1.0, y1 - y0)
    paint(sheet, m["satin"], lambda co: uv(0.5, y1 - co.y), everywhere)
    parts = [sheet]
    for name, place in L.LABELS.items():
        parts.append(printed(name, lifted(on_top("deck", *place), 2 * ON), (0, 0, 1), name, m))
    x0, x1, y0, y1 = L.WORDS
    return parts + [printed("words", lifted(on_top("hood", x0, x1, y0, y1), ON), (0, 0, 1), "words", m)]


def card_slot(m):
    """The card slot: its two ends, its back, its floor with the label on it, its sill, and the gap a card goes into."""
    w = L.WELL
    (x0, x1), back, sill, floor, shelf = w["x"], w["y"], w["sill"], w["floor"], w["shelf"]
    front, top = L.front_y(34.3) + 0.25, L.deck_z(0.2) - 0.05
    end = [(L.front_y(sill), sill), (front, top), (back, L.deck_z(back)), (back, 17.0), (shelf, 17.0), (shelf, floor), (0.6, floor), (0.6, sill)]
    walls = [([(x, y, z) for y, z in end], (way, 0, 0)) for x, way in ((x0, 1), (x1, -1))]
    across = lambda y, ya, z, za: [(x0, y, z), (x1, y, z), (x1, ya, za), (x0, ya, za)]  # noqa: E731
    seen = walls + [(across(back, back, 20.0, L.deck_z(back)), (0, -1, 0)), (across(0.6, shelf, floor, floor), (0, 0, 1)),
                    (across(L.front_y(sill), 0.6, sill, sill), (0, 0, 1)), (across(0.6, 0.6, floor, sill), (0, 1, 0))]
    gap = [(across(shelf, back, 17.0, 17.0), (0, 0, 1)), (across(back, back, 17.0, 20.0), (0, -1, 0))]
    a, b, c, d = w["label"]
    return [tint(quads("card", seen, m["matte"]), m["matte"], "body"), tint(quads("card", gap, m["matte"]), m["matte"], "dark"),
            tint(quads("label", [(lifted([(x, y, floor) for x, y in rect(a, b, c, d)], ON), (0, 0, 1))], m["satin"]), m["satin"], "grey"),
            tint(quads("sill", [(lifted(across(L.front_y(sill) + 0.1, 0.3, sill, sill), ON), (0, 0, 1))], m["satin"]), m["satin"], "grey")]


def ports(m):
    """The sockets' recess in the front: its walls, its floor with the two openings, their hollows and their pins."""
    q = L.PORTS
    (x0, x1), (z0, z1), deep = q["x"], q["z"], q["deep"]
    outer = rect(x0, x1, z0, z1)
    holes = [d_shape(x, q["middle"], *q["size"]) for x in q["at"]]
    sheet, place = CutSheet(), lambda a, z, h=0.0: (a, L.front_y(z) + deep - h, z)
    sheet.cut([(outer, True)] + [(h, True) for h in holes], lambda a, z: 0.0)
    keep = lambda a, z: inside(outer, a, z) and not any(inside(h, a, z) for h in holes)  # noqa: E731
    sheet.fill(keep, lambda a, z: 0.0, 7.0)
    parts = [tint(sheet.build("ports", keep, m["matte"], place), m["matte"], "body")]
    parts += well(outer, lambda a, z, h: place(a, z, deep + h), deep, m["matte"], "body", None, tint=tint)
    for x, outline in zip(q["at"], holes):
        parts += well(outline, place, q["hole"], m["matte"], "dark", "dark", tint=tint)
        for row, count in ((1.7, 5), (-1.3, 4)):
            for k in range(count):
                at = x + (k - (count - 1) / 2) * 2.77
                pin = box("pin", at - 0.45, at + 0.45, 3.0, 9.0, q["middle"] + row - 0.45, q["middle"] + row + 0.45, m["satin"])
                parts.append(tint(pin, m["satin"], "pin"))
    sides = [([(x, L.front_y(z) - ON, z) for x, z in rect(a, a + 0.35, L.LIP + 0.9, z0)], (0, -1, 0)) for a in (x0, x1 - 0.35)]
    return parts + [tint(quads("line", sides, m["satin"]), m["satin"], "dark")]


def power(m):
    """The power button's hole, and the button: its face outside the front, its foot over the base's edge."""
    p, (h0, h1, top) = L.POWER, L.POWER["hole"]
    (x0, x1), (z0, z1) = p["x"], p["z"]
    y, back = L.front_y(22.0), 9.0
    walls = [([(h0, y, top), (h1, y, top), (h1, back, top), (h0, back, top)], (0, 0, -1)),
             ([(h0, back, L.LIP), (h1, back, L.LIP), (h1, back, top), (h0, back, top)], (0, -1, 0))]
    walls += [([(x, L.front_y(z) if at == 0 else back, z) for at, z in ((0, L.LIP), (1, L.LIP), (1, top), (0, top))], (way, 0, 0))
              for x, way in ((h0, 1), (h1, -1))]
    slab = box("power", x0, x1, y - p["out"] - 0.6, y - p["on"] - 0.75, z0, z1, m["matte"])
    bevel(slab, 0.5, segments=2)
    stem = box("stem", x0, x1, y - p["on"] - 0.8, 5.0, L.LIP + 1.3, z1 - 0.3, m["matte"])
    button = join([tint(smoothed(slab), m["matte"], "body"), tint(stem, m["matte"], "stem")], "power")
    return [tint(quads("power_hole", walls, m["matte"]), m["matte"], "dark")], (button, Vector(((x0 + x1) / 2, y, (z0 + z1) / 2)))


# ---- The insert -----------------------------------------------------------------------------------------------------------------

LEAN = math.atan2(L.HOOD[1][1] - L.HOOD[0][1], L.HOOD[1][0] - L.HOOD[0][0])     # the hood's


def insert(m):
    """The insert's gap, over the hood, the ridge and the back's slope, the line across it, and the red panel."""
    i, p = L.INSERT, L.PANEL
    (x0, x1), (y0, y1), g = i["x"], i["y"], i["gap"]
    ends = dict(hood=(y0, L.RIDGE[0]), ridge=L.RIDGE, slope=(L.RIDGE[1], y1))
    parts = [lying(face, [(x, x + g, *span) for x in (x0, x1 - g)], "stem", m) for face, span in ends.items()]
    parts += [lying("hood", [(x0, x1, y0, p["y"][0])], "stem", m), lying("slope", [(x0, x1, y1 - g, y1)], "stem", m),
              lying("ridge", [(x0 + g, x1 - g, L.SEAM - 0.25, L.SEAM + 0.25)], "stem", m)]
    flat = on_top("hood", *p["x"], *p["y"])
    face = lifted(flat, p["up"])
    parts.append(printed("panel", face, (0, 0, 1), "panel", m))
    rim = [([flat[k], flat[(k + 1) % 4], face[(k + 1) % 4], face[k]], way) for k, way in enumerate(((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0)))]
    return parts + [tint(quads("rim", rim, m["satin"]), m["satin"], "red")]


def on_panel(obj, x, y):
    """Stands a part, built about its middle with its foot at z = 0, on the red panel, square to it."""
    where = Vector((x, y, L.hood_z(y) + L.PANEL["up"]))
    obj.data.transform(Matrix.Translation(where) @ Matrix.Rotation(LEAN, 4, "X"))
    return obj, where


def panel_buttons(m):
    """RESET, which never moves, and PAUSE, and the dark line round each; the POWER ON window, unlit and lit."""
    b, moving, still = L.BUTTONS, {}, []
    (y0, y1), up = b["y"], b["up"]
    deep = (y1 - y0) / math.cos(LEAN)
    for name in ("reset", "pause"):
        x0, x1 = b[name]
        part = box(name, (x0 - x1) / 2, (x1 - x0) / 2, -deep / 2, deep / 2, -0.5, up, m["satin"])
        bevel(part, 0.45, segments=2)
        moving[name] = on_panel(tint(smoothed(part), m["satin"], "body"), (x0 + x1) / 2, (y0 + y1) / 2)
        still.append(lying("hood", [(x0 - 0.5, x1 + 0.5, y0 - 0.6, y1 + 0.6)], "dark", m, L.PANEL["up"] + ON))
    for name, tone in (("light_off", "lens"), ("light", "lit")):
        lens = quads(name, [([(x, y, L.hood_z(y) + L.PANEL["up"] + ON) for x, y in L.WINDOW], (0, 0, 1))], m["satin"])
        moving[name] = (tint(lens, m["satin"], tone), Vector((44.0, 57.4, L.hood_z(57.4))))
    return still + [moving.pop("reset")[0]], moving


def slot(m):
    """The cartridge slot: its walls, the back one sloping, its two blocks, the shaft under it, and the flap on its hinge."""
    s, f, g = L.SLOT, L.FLAP, L.LUGS
    (x0, x1), (y0, y1), low, high = s["x"], s["y"], s["floor"], L.HEIGHT
    top = rect(x0, x1, y0, y1)
    foot_ = rect(f["x"][0] - 0.3, f["x"][1] + 0.3, f["y"][0] - 0.2, s["back"])
    ways = ((0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0))
    ring = lambda a, za, b, zb: [([(*a[k], za), (*a[(k + 1) % 4], za), (*b[(k + 1) % 4], zb), (*b[k], zb)], ways[k]) for k in range(4)]  # noqa: E731
    shaft = rect(foot_[0][0], foot_[1][0], foot_[0][1] - 1.5, foot_[2][1])     # in front, room for the flap to hang
    dark = ring(shaft, s["deep"], shaft, low) + [([(*p, s["deep"]) for p in shaft], (0, 0, 1))]
    parts = [tint(quads("slot", ring(foot_, low, top, high), m["satin"]), m["satin"], "body"),
             tint(quads("shaft", dark, m["matte"]), m["matte"], "dark")]
    for a, b in ((x0, x0 + g["wide"]), (x1 - g["wide"], x1)):
        lug = box("lug", a, b, g["y"], y1 + 0.2, low + 0.1, high - g["down"], m["satin"])
        bevel(lug, 0.7, segments=2)
        parts.append(tint(smoothed(lug), m["satin"], "body"))
    (a, b), (c, d) = f["x"], f["y"]
    plate = tint(box("flap", a, b, c, d, low - f["thick"], low, m["satin"]), m["satin"], "body")
    lines = [([(x, y, low + ON) for x, y in rect(at - 0.2, at + 0.2, c + 1.6, d - 0.9)], (0, 0, 1)) for at in f["lines"]]
    flap = join([plate, tint(quads("line", lines, m["satin"]), m["satin"], "dark")], "flap")
    return parts, (flap, Vector(((a + b) / 2, c, low)))


# ---- The back ---------------------------------------------------------------------------------------------------------------------

def rear(m):
    """The back's sockets in their frame, their printed strip, and the notches and the cover's lines in the base."""
    r, parts = L.REAR, []
    (x0, x1), (z0, z1) = r["x"], r["z"]
    place = lambda x, z, h=0.0: (x, L.back_y(z) + h, z)  # noqa: E731
    behind = lambda u, z, h: place(-u, z, h)  # noqa: E731
    for name, deep in (("din", 7.0), ("rf", 6.0), ("dc", 8.0)):
        x, z, rad = r[name]
        parts += well(circle(-x, z, rad), behind, deep, m["matte"], "stem", "dark", tint=tint)

    def turned(profile, x, z, tone, mat="satin", count=20):
        part = lathe("socket", profile, m[mat], count)
        part.data.transform(Matrix.Translation((x, L.back_y(z), z)) @ Matrix.Rotation(math.radians(-90.0), 4, "X"))
        return tint(smoothed(part), m[mat], tone)
    x, z, _ = r["din"]
    parts.append(turned([(6.6, -6.5), (6.6, -2.4), (0.0, -2.4)], x, z, "grey"))
    for k in range(8):                                     # its pins' holes
        a = math.radians(-40 + 37 * k) if k < 7 else 0.0
        far = 4.0 if k < 7 else 0.0
        parts.append(turned([(0.75, -2.5), (0.75, -2.3), (0.0, -2.3)], x + far * math.cos(a), z + far * math.sin(a), "dark", count=8))
    x, z, _ = r["rf"]
    parts += [turned([(4.1, -5.5), (4.1, 0.4), (3.3, 0.4), (3.3, -0.6), (0.0, -0.6)], x, z, "steel"),
              turned([(3.2, -0.7), (3.2, -0.4), (0.0, -0.4)], x, z, "brown"), turned([(1.3, -0.5), (1.3, -0.3), (0.0, -0.3)], x, z, "dark", count=10)]
    parts.append(turned([(1.1, -7.0), (1.1, -1.6), (0.0, -1.2)], *r["dc"][:2], "steel", count=10))
    wide = 0.35
    bars = [rect(x0, x1, z1, z1 + wide), rect(x0 - wide, x0, z0, z1 + wide), rect(x1, x1 + wide, z0, z1 + wide),
            rect(x0, x1, r["label"], r["label"] + wide)]
    parts.append(tint(quads("frame", [([place(*p, ON) for p in bar], (0, 1, 0)) for bar in bars], m["satin"]), m["satin"], "dark"))
    parts.append(printed("rear", [place(*p, ON) for p in ((x1, z0 + 0.7), (x0, z0 + 0.7), (x0, r["label"]), (x1, r["label"]))], (0, 1, 0), "rear", m))

    (ya, za), (yb, zb) = L.BASE["back"]
    on_base = lambda x, z: (x, ya + (yb - ya) * (z - za) / (zb - za) + ON, z)  # noqa: E731
    c, (left, right, high) = L.COMB, L.COVER
    middles, half = [c["first"] - k * c["pitch"] for k in range(c["count"])], c["wide"] / 2
    marks = [rect(x - half, x + half, 0.7, c["high"]) for x in middles]
    marks += [rect(left, left + 0.35, 0.7, high), rect(right, right + 0.35, 0.7, high), rect(left, right, high, high + 0.25)]
    parts.append(tint(quads("comb", [([on_base(*p) for p in bar], (0, 1, 0)) for bar in marks], m["satin"]), m["satin"], "dark"))
    return parts


def console(m):
    """The console: its parts that never move, and those that do, {name: (object, where it moves from)}."""
    base = foot()
    under = [base.sheet(n, m["matte"], step=16.0) for n in ("front", "back", "left", "right", "foot")] + base.edges(m["matte"])
    hole, button = power(m)
    marks, moving = panel_buttons(m)
    trough, moving["flap"] = slot(m)
    moving["power"] = button
    still = faces(shell(), m) + [tint(o, m["matte"], "body") for o in under] + under_lip(m) + end_grooves(m) + vent_holes(m) + deck(m)
    return still + card_slot(m) + ports(m) + hole + insert(m) + marks + trough + rear(m), moving


# ---- The cartridge -------------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its bottom's middle at its origin, its label to the front: its two back corners cut away for the slot's
    blocks, three grooves under the label, which goes on over its end."""
    w, t, h = L.CART["size"]
    x0, x1, low = L.CART["label"]
    front, half = -t / 2, 0.45
    side = [(front, 0.0), (t / 2, 0.0), (t / 2, h), (front, h)]
    for z in L.CART["grooves"]:                            # down the front
        side += [(front, z + half), (front + 0.7, z + half * 0.6), (front + 0.7, z - half * 0.6), (front, z - half)]
    shell_ = prism_x("cartridge", side, -w / 2, w / 2, m["matte"])
    at, deep, up = L.CART["key"]
    for s in (-1, 1):
        a, b = sorted((s * at, s * (w / 2 + 2.0)))
        boolean(shell_, box("key", a, b, t / 2 - deep, t / 2 + 2.0, -2.0, up, m["matte"]))
    bevel(shell_, 0.5, segments=2, angle=60.0)
    part = tint(smoothed(shell_), m["matte"], "cart")
    lw, lh = L.CART_LABEL
    uv, out = ATLAS.uv("label", lw, lh), 0.08
    over = lh - (h - low)                                  # how much of it lies on the end
    ahead, end = front - out, h + out
    label = quads("label", [([(x0, ahead, low), (x1, ahead, low), (x1, ahead, end), (x0, ahead, end)], (0, -1, 0)),
                            ([(x0, ahead, end), (x1, ahead, end), (x1, front + over, end), (x0, front + over, end)], (0, 0, 1))], m["satin"])
    down = lambda co: over - (co.y - front) if co.y > front else lh - (co.z - low)  # noqa: E731
    paint(label, m["satin"], lambda co: uv(co.x - x0, down(co)), everywhere)
    return join([part, label], "cartridge")


# ---- The focused clip -----------------------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def held(f, f0, f1):
    """Pressed from f0 to f1: over in three frames, back in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f1, f1 + 4)))


def cart_height(f):
    """How far over its seat the cartridge is."""
    above = L.CART["above"]
    if f < 18 or f >= 218:
        return above
    if f < 32:
        return above * (1 - ease_in(phase(f, 18, 32)))
    return above * ease_out(phase(f, 204, 218)) - 0.8 * math.sin(math.pi * phase(f, 32, 38))


def flap_swing(f):
    """How far down the cartridge pushes the flap, in degrees: its foot's front edge does it, beside the hinge."""
    foot_ = L.HEIGHT - L.CART["inserted"] + cart_height(f) if 16 <= f < 220 else 999.0
    under = L.SLOT["floor"] - foot_
    return min(90.0, math.degrees(math.atan2(under, 0.12))) if under > 0 else 0.0


ROCKS = ((62, 72, 0.0, 6.0), (78, 88, 0.0, 6.0), (96, 104, 6.0, 0.0), (136, 148, 0.0, -6.0))      # from, to, pitch, roll
PRESSES = dict(one=(110, 120, 156), two=(128,), pause=(170, 182))


def timeline(f):
    size = back_out(phase(f, 6, 16)) if f < 100 else 1 - ease_in(phase(f, 216, 222))
    poses = {"cartridge": Pose(z=cart_height(f), scale=HIDDEN if f < 6 or f >= 222 else max(HIDDEN, size)), "flap": Pose(pitch=-flap_swing(f))}
    pitch = sum(p * held(f, a, b) for a, b, p, _ in ROCKS)
    poses["dpad"] = Pose(pitch=pitch, roll=sum(r * held(f, a, b) for a, b, _, r in ROCKS))
    p = L.POWER
    on = smooth(phase(f, 42, 46)) * (1 - smooth(phase(f, 197, 201)))      # in, and it stays in: a little past where it latches
    push = p["on"] * on * (0.8 + 0.2 * (tap(f, 42) + tap(f, 194)))
    poses["power"] = Pose(y=push)
    glow, sink = 46 <= f < 199, Pose(z=-1.5)
    poses.update(light=Pose() if glow else sink, light_off=sink if glow else Pose())
    down = {name: max(tap(f, at) for at in frames) for name, frames in PRESSES.items()}
    poses.update(one=Pose(z=-1.6 * down["one"]), two=Pose(z=-1.6 * down["two"]),
                 pause=Pose(y=1.6 * down["pause"] * math.sin(LEAN), z=-1.6 * down["pause"] * math.cos(LEAN)))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def main():
    import master_system_pad                               # here, not at the top: it imports this module
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    pictures = {name: bpy.data.images.load(os.path.join(images, f"mastersystem_{name}.png")) for name in ("print", "pad")}
    m = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS, dict(satin=pictures["print"], matte=pictures["print"], pad=pictures["pad"]))

    still, moving = console(m)
    whole = join(still, "mastersystem")
    shown = [o for name, (o, _) in moving.items() if not name.startswith("light")]
    lit([whole] + [o for o, _ in moving.values()], [whole] + shown, L.YAW, L.PITCH, L.SWATCHES, (L.ATLAS, L.ATLAS), reach=12.0,
        strength=0.6, lamps=L.LAMPS)
    pad, buttons = master_system_pad.build(m)
    whole = join([whole, pad], "mastersystem")
    moving.update(buttons)
    parts = {}
    for name, (obj, where) in moving.items():
        obj.data.transform(Matrix.Translation(-where))
        parts[name] = (obj, where)
    cart = cartridge(m)
    shade([cart], [cart], reach=6.0, strength=0.4, rays=24)
    parts["cartridge"] = (cart, Vector(((L.SLOT["x"][0] + L.SLOT["x"][1]) / 2, L.CART["y"], L.HEIGHT - L.CART["inserted"])))
    finish("mastersystem", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Master System", shaded=True)


if __name__ == "__main__":
    main()
