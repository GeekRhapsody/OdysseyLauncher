"""The console theme's ColecoVision system model (godot/themes/console/models/systems/colecovision.glb): the ColecoVision, one hand
controller in its bay and the other out in front of it on its coiled cord.

Built in Blender from the real one's measurements (colecovision_layout.py: its photographs' cameras solved with its shape). The case is
two halves on a narrower step, the flange round its front hollowed for the brushed band, the expansion interface's door below. In its
level top are cut the strip's and the cartridge panel's channels and the controllers' bay; what stands in the channels (the leather
grained blocks, the ribs) is put back as high as the rim. A controller is one outline, waisted where its grey fire buttons lie, its keys
at the bottom of their windows, its knob a lathe's.

Black plastic loses its shape on a dark grid, so the way each face turns to the light (colecovision_layout.plastic) and the shade in the
hollows (relief.shade) are baked into the vertex colours. It has no light of any kind: the real one has none.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in its slot, shrunk to nothing), the slot's
door, the power switch, RESET, and the free controller's knob, its key 1 and its near fire button.

The `focused` clip (8 s, looping) plays a cartridge: it drops into the slot, pushing the sprung door down, and the switch slides ON; key 1
picks the skill level, then the knob circles and the fire button goes in, again and again; RESET; then the switch slides OFF, the
cartridge rises out, the door springs shut and it goes.

Two materials (case, metal) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/colecovision_print.py artifacts/colecovision
    blender -b --factory-startup --python tools/console-models/colecovision.py -- artifacts/colecovision godot/themes/console/models/systems/colecovision.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colecovision_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, material, prism_x  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.5, metal=0.45)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.08                                                   # how far what lies on a face stands out of it
TOP = L.TOP
THIN = dict(flange=0.6, strip=0.8, panel=0.8, cord=0.5, core=0.6)              # what is a pixel wide in the grid, where anything too dark breaks up into dots: the least of its colour each shows


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def above(co):
    return co.x, co.y


def cut(obj, cutter, tone, mat):
    """Cuts a hole; the faces it leaves take a tone."""
    mark = bpy.data.materials.get("cut") or material("cut", "#FF00FF", 0.5)
    cutter.data.materials.clear()
    cutter.data.materials.append(mark)
    boolean(obj, cutter)
    paint(obj, mat, ATLAS.swatch(tone), lambda c, n, name: name == "cut")
    obj.data.materials.pop(index=obj.data.materials.find("cut"))
    return obj


def diced(obj, xs=(), ys=(), zs=()):
    """Cuts a mesh's faces along planes, for corners enough to hold the shade."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for axis, places in enumerate((xs, ys, zs)):
        way = Vector([float(k == axis) for k in range(3)])
        for at in places:
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=way * at, plane_no=way, dist=1e-4)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def spread(a, b, step):
    n = max(1, round((b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def level(outline, z):
    return [(x, y, z) for x, y in outline]


def hollow(low, high, z0, mat):
    """A channel's cutter: its floor's outline at z0, sloping out to its outline at the rim, and on up."""
    return solid("hollow", [level(low, z0), level(high, TOP), level(high, TOP + 4.0)], mat)


# ---- The case --------------------------------------------------------------------------------------------------------------------

def plan(half, y0, y1, r, steps=3):
    """The case from above, anticlockwise from its front left corner, its back corners rounded."""
    turn = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a0 + 90 * k / steps)), cy + r * math.sin(math.radians(a0 + 90 * k / steps)))  # noqa: E731
                               for k in range(steps + 1)]
    return [(-half, y0), (half, y0)] + turn(half - r, y1 - r, 0) + turn(r - half, y1 - r, 90)


def notched(spec, hood):
    """The panel's outline, the slot's surround reaching into it from the front."""
    (x0, x1, y0, y1), (h0, h1, h) = spec, hood
    return [(x0, y0), (h0, y0), (h0, h), (h1, h), (h1, y0), (x1, y0), (x1, y1), (x0, y1)]


def case(m):
    """The two halves, everything cut into them: the channels, the bay, the slot, the back's sockets."""
    mat, front = m["case"], L.FLANGE["y"][1] - 2.0
    rows = [row for row in L.SHELL if row[0] != L.SEAM]
    rows[2:2] = [(L.SEAM + d, *L.SHELL[2][1:]) for d in (-0.3, 0.3)]
    body = tint(solid("case", [level(plan(half, front, back, 6.0), z) for z, half, back in rows], mat), mat, "case")
    s, p, b, slot = L.STRIP, L.PANEL, L.BAY, L.SLOT
    cut(body, hollow(rect(*s["floor"]), rect(*s["top"]), TOP - L.CHANNEL, mat), "case", mat)
    cut(body, hollow(notched(p["floor"], L.HOOD["floor"]), notched(p["top"], L.HOOD["top"]), TOP - L.CHANNEL, mat), "case", mat)
    low, high = rect(*b["floor"]), rect(*b["top"])
    bay = solid("bay", [level(low, TOP - b["ledge"]), level(low, TOP - b["lip"]), level(high, TOP), level(high, TOP + 4.0)], mat)
    cut(body, bay, "gloss", mat)
    x0, x1, y0, y1 = b["well"]
    cut(body, box("well", x0, x1, y0, y1, TOP - b["deep"], TOP - b["ledge"] + 1.0, mat), "dull", mat)
    cut(body, hollow(rect(*slot["floor"]), rect(*slot["top"]), TOP - slot["door"] - 1.6, mat), "case", mat)
    cut(body, box("slot", *slot["floor"], TOP - slot["deep"], TOP + 1.0, mat), "dark", mat)
    sockets(body, mat)
    paint(body, mat, ATLAS.swatch("line"), lambda c, n, name: abs(n.z) < 0.5 and abs(c.z - L.SEAM) < 0.2)
    diced(body, spread(-150.0, 150.0, 30.0), spread(30.0, 200.0, 28.0))
    printed(body, mat, "top", above, lambda c, n, name: n.z > 0.35 and c.z > TOP - L.CHANNEL - 0.6 and not in_bay(c))
    return smoothed(body, 28.0)


def in_bay(c):
    x0, x1, y0, y1 = L.BAY["floor"]
    return x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.1 < c.y < y1 + 0.1


def sockets(body, mat):
    """The back's: the power supply's under the seam, the aerial lead's and its channel switch in their recess."""
    back = L.SHELL[2][2]
    cut(body, box("power", -126.8, -106.0, back - 9.0, back + 4.0, 25.2, 37.6, mat), "dark", mat)
    cut(body, box("aerial", 15.0, 60.0, back - 5.0, back + 4.0, 15.0, 39.4, mat), "gloss", mat)


def fittings(m):
    """What shows in the back's sockets: the aerial lead's jack, the switch's slot, the power supply's pins."""
    mat, y = m["case"], L.SHELL[2][2]
    parts = [tint(quads("channel", [([(46.5, y - 5.0 - ON, 34.6), (55.0, y - 5.0 - ON, 34.6), (55.0, y - 5.0 - ON, 38.6), (46.5, y - 5.0 - ON, 38.6)], (0, 1, 0))], mat), mat, "dark")]
    for tone, r, out in (("brass", 3.3, 3.0), ("dark", 1.7, 3.0 + ON)):
        rings = [[(27.0 + r * math.cos(math.pi * k / 7), y - 5.2 + h, 34.0 + r * math.sin(math.pi * k / 7)) for k in range(14)] for h in (0.0, out)]
        parts.append(tint(solid("jack", rings, mat), mat, tone))
    for x, z in ((-111.0, 36.0), (-114.4, 33.0), (-119.0, 33.0), (-123.0, 36.0)):
        parts.append(tint(box("pin", x - 0.6, x + 0.6, y - 9.5, y - 3.0, z - 0.6, z + 0.6, mat), mat, "brass"))
    return parts


def underneath(m):
    """The step it stands on, and its feet."""
    mat = m["case"]
    parts = [tint(solid("base", [level(rect(-half, half, y0, y1), z) for z, half, y0, y1 in L.BASE], mat), mat, "gloss")]
    for x in (-L.FEET["x"], L.FEET["x"]):
        for y in L.FEET["y"]:
            foot = lathe("foot", [(L.FEET["r"] - 1.2, 0.0), (L.FEET["r"], 1.0), (L.FEET["r"], 3.2)], mat, 16)
            foot.data.transform(Matrix.Translation((x, y, 0.0)))
            parts.append(tint(foot, mat, "dull"))
    return parts


def flange(m):
    """The frame round the front, hollowed, the brushed band at the bottom of the hollow."""
    mat, f, o = m["case"], L.FLANGE, L.OPENING
    (y0, y1), (low, mid, high), r = f["y"], f["side"], f["r"]

    def ring(y, inset, drop):
        arc = lambda cx, cz, a0: [(cx + (r - inset) * math.cos(math.radians(a0 + 30 * k)), cz + (r - inset) * math.sin(math.radians(a0 + 30 * k)))  # noqa: E731
                                  for k in range(4)]
        half = arc(low[1] - r, low[0] + r, -90) + [(mid[1] - inset, mid[0])] + arc(high[1] - r, high[0] - drop - r, 0)
        return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half)]
    frame = tint(solid("flange", [ring(y0, 1.0, f["drop"]), ring(y0 + 1.0, 0.0, f["drop"] - 0.3), ring(y1, 0.0, 0.0)], mat), mat, "case")
    (lx, l0, l1), (dx, d0, d1) = o["lip"], o["deep"]
    out = [[(x, y, z) for x, z in rounded(0.0, (a + b) / 2, 2 * h, b - a, r_, 3)] for y, h, a, b, r_ in
           ((0.0, dx, d0, d1, 1.6), (y0, lx, l0, l1, 2.6), (y0 - 3.0, lx, l0, l1, 2.6))]
    cut(frame, solid("opening", out, mat), "dull", mat)
    paint(frame, mat, ATLAS.swatch("lip"), lambda c, n, name: n.y < -0.5 and n.z < 0.3)
    diced(frame, spread(-140.0, 140.0, 40.0))
    smoothed(frame, 32.0)
    h, (z0, z1) = L.BAND["half"], L.BAND["z"]
    band = quads("band", [([(a, -ON, z0), (b, -ON, z0), (b, -ON, z1), (a, -ON, z1)], (0, -1, 0)) for a, b in zip(spread(-h, h, 48.0), spread(-h, h, 48.0)[1:])], m["metal"])
    return [frame, printed(band, m["metal"], "band", lambda co: (co.x, co.z))]


def door(m):
    """The expansion interface's door: its frame, the sunk panel, the catch along its foot."""
    mat, d = m["case"], L.DOOR
    (x0, x1), (y0, y1), (z0, z1) = d["x"], d["y"], d["z"]
    line = rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, d["r"], 3)
    small = rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 1.4, z1 - z0 - 1.4, d["r"] - 0.7, 3)
    frame = tint(solid("door", [[(x, y, z) for x, z in shape] for shape, y in ((small, y0), (line, y0 + 0.8), (line, y1))], mat), mat, "case")
    a0, a1, b0, b1 = d["frame"]
    cut(frame, box("panel", a0, a1, y0 - 2.0, y0 + d["deep"], b0, b1, mat), "gloss", mat)
    printed(frame, mat, "door", lambda co: (co.x, co.z), lambda c, n, name: n.y < -0.9 and c.y < 0.0)
    paint(frame, mat, ATLAS.swatch("dull"), lambda c, n, name: n.z > 0.9 and c.z < b0 + 0.1 and a0 < c.x < a1 and c.y < y0 + d["deep"])
    c0, c1, e0, e1 = d["latch"]
    foot, head = y0 + 0.6, y0 + d["deep"]
    catch = solid("catch", [[(c0 + 1.6, foot, e0), (c1 - 1.6, foot, e0), (c1, head, e0), (c0, head, e0)], [(c0 + 1.6, foot, e0 + 1.4), (c1 - 1.6, foot, e0 + 1.4), (c1, head, e1), (c0, head, e1)]], mat)
    return [smoothed(frame, 32.0), tint(catch, mat, "dull")]


def standing(name, outline, mat, low=0.6):
    """A block standing in a channel, its top printed as the console is from above, its sides dark."""
    block = tint(solid(name, [level(outline, TOP - L.CHANNEL - low), level(outline, TOP)], mat), mat, "case")
    return printed(block, mat, "top", above, lambda c, n, kind: n.z > 0.9)


def deck(m):
    """What stands in the channels: the strip's block with the switch's and RESET's holes, the plate, the panel, the ribs."""
    mat = m["case"]
    front, panel = standing("strip", rect(*L.LEATHER["strip"]), mat), standing("panel", notched(L.LEATHER["panel"], L.LEATHER["notch"]), mat)
    (x0, x1), (y0, y1) = L.SWITCH["x"], L.SWITCH["y"]
    cut(front, box("hole", x0, x1, y0, y1, TOP - L.CHANNEL + 0.2, TOP + 2.0, mat), "dark", mat)
    (x0, x1), (y0, y1) = L.RESET["x"], L.RESET["y"]
    cut(front, box("hole", x0, x1, y0, y1, TOP - 3.0, TOP + 2.0, mat), "gloss", mat)
    diced(front, spread(-20.0, 140.0, 40.0))
    diced(panel, spread(40.0, 130.0, 30.0), spread(100.0, 170.0, 24.0))
    x0, x1, y0, y1 = L.PLATE
    face = quads("plate", [([(a, y0, TOP + ON), (b, y0, TOP + ON), (b, y1, TOP + ON), (a, y1, TOP + ON)], (0, 0, 1)) for a, b in zip(spread(x0, x1, 28.0), spread(x0, x1, 28.0)[1:])], m["metal"])
    return [front, panel, printed(face, m["metal"], "top", above)]


def ribs(m):
    """The ribs. Their sides take the print beside them, whose mipmaps even them out in the grid as they do their tops."""
    parts = []
    for name, r in L.RIBS.items():
        for x in L.rib_middles(name):
            half, (y0, y1) = r["width"] / 2, r["y"]
            rib = box("rib", x - half, x + half, y0, y1, TOP - L.CHANNEL - 0.6, TOP, m["case"])
            parts.append(printed(rib, m["case"], "top", lambda co, x=x: (x + (co.x - x) * (1.25 if co.z < TOP - 0.1 else 1.0), co.y)))
    return parts


def slot_door(m):
    """The slot's door, its origin at its hinge, along its front edge."""
    x0, x1, y0, y1 = L.SLOT["floor"]
    c = L.SLOT["cut"]
    line = [(x0 + 0.3 + c, y0 + 0.3), (x1 - 0.3 - c, y0 + 0.3), (x1 - 0.3, y0 + 7.0), (x1 - 0.3, y1 - 0.3), (x0 + 0.3, y1 - 0.3), (x0 + 0.3, y0 + 7.0)]
    z = TOP - L.SLOT["door"]
    part = tint(solid("slot_door", [level(line, z - 1.0), level(line, z)], m["case"]), m["case"], "door")
    printed(part, m["metal"], "top", above, lambda c_, n, kind: n.z > 0.9)
    at = Vector(((x0 + x1) / 2, y0 + 0.9, z - 0.5))
    part.data.transform(Matrix.Translation(-at))
    return part, at


def switch(m):
    """The power switch, OFF (to the front), a ridge across it for a fingertip."""
    mat, (x0, x1) = m["case"], L.SWITCH["x"]
    x0, x1 = x0 + 0.6, x1 - 0.6
    line = [(-5.4, -1.2), (-5.4, 0.2), (-1.4, 0.4), (-1.0, 2.0), (0.6, 2.0), (1.4, 0.4), (5.4, 0.2), (5.4, -1.2)]
    part = tint(smoothed(prism_x("switch", line, x0, x1, mat), 30.0), mat, "case")
    paint(part, mat, ATLAS.swatch("grey"), lambda c, n, name: c.z > 1.9)
    return part, Vector((0.0, L.SWITCH["at"], TOP - 2.6))


def reset(m):
    (x0, x1), (y0, y1) = L.RESET["x"], L.RESET["y"]
    at = Vector(((x0 + x1) / 2, (y0 + y1) / 2, TOP))
    part = tint(box("reset", x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, TOP - 1.6, TOP + 0.1, m["case"]), m["case"], "case")
    printed(part, m["case"], "top", above, lambda c, n, name: n.z > 0.9)
    part.data.transform(Matrix.Translation(-at))
    return part, at


# ---- The controllers, in their own frame -------------------------------------------------------------------------------------------

DOCKED = Matrix.Translation(L.DOCKED) @ Matrix.Rotation(math.radians(90.0), 4, "Z")
FREE = Matrix.Translation((*L.seen(*L.PAD_AT), L.PAD["thick"])) @ Matrix.Rotation(math.radians(L.PAD_TURN - L.YAW), 4, "Z")


def pad_outline(inset):
    """A controller from its face, inset, anticlockwise from its foot's left corner, waisted for the fire buttons."""
    (b0, b1), (w0, w1), waist = L.PAD["b"], L.WAIST["b"], L.WAIST["half"]
    h, r = L.PAD["half"] - inset, 2.6
    right = [(h - r, b0 + inset), (h - r * 0.3, b0 + inset + r * 0.3), (h, b0 + inset + r), (h, w0 - 1.8), (waist, w0), (waist, w1), (h, w1 + 1.2),
             (h, b1 - inset - r), (h - r * 0.3, b1 - inset - r * 0.3), (h - r, b1 - inset)]
    return right + [(-a, b) for a, b in reversed(right)]


def on_pad(co):
    return co.y, -co.x


def body(m, deep=()):
    """A controller's body, its keys at the bottom of their windows; the windows of the keys in deep go further down."""
    mat, k = m["case"], L.KEYS
    shell = tint(solid("controller", [level(pad_outline(inset), c) for c, inset in L.PAD["rows"]], mat), mat, "case")
    printed(shell, mat, "pad", on_pad, lambda c, n, name: n.z > 0.9)
    for name, a, b in L.key_middles():
        down = k["deep"] * (2.2 if name in deep else 1.0)
        window = rounded(a, b, 2 * k["half"], 2 * k["half"], k["r"], 2)
        cut(shell, solid("window", [level(window, -down), level(window, 2.0)], mat), "dull", mat)
    diced(shell, (), spread(-20.0, 100.0, 24.0))
    smoothed(shell, 30.0)
    printed(shell, mat, "pad", on_pad, lambda c, n, name: n.z > 0.9 and -2.0 < c.z < -1.0)
    printed(shell, m["metal"], "pad", on_pad, lambda c, n, name: n.z > 0.9 and -2.0 < c.z < -1.0 and light_key(c))
    return shell


def light_key(c):
    name = min(L.key_middles(), key=lambda q: math.hypot(q[1] - c.x, q[2] - c.y))[0]
    return name not in "*#"


def fire(m, way):
    """A grey fire button on a side (way 1 the 3's), and where it lies."""
    (b0, b1), a = L.WAIST["b"], L.WAIST["half"]
    line = [(-0.6, -11.0), (8.6, -11.0), (9.7, -7.6), (9.3, -3.8), (4.2, 0.3), (-0.6, 0.3)]
    rings = [[(way * x, b, z) for x, z in line] for b in (b0 + 0.9, b1 - 0.9)]
    return tint(solid("fire", rings, m["case"]), m["case"], "grey"), Vector((way * a, 0.0, 0.0))


def knob(m):
    """The knob, its origin at its foot: the stalk, the black cap, its spun aluminium top."""
    mat, k = m["case"], L.KNOB
    cap = tint(smoothed(lathe("knob", list(k["cap"]), mat, 32), 32.0), mat, "gloss")
    disc = [(k["disc"] * math.cos(2 * math.pi * q / 32), k["disc"] * math.sin(2 * math.pi * q / 32), k["top"]) for q in range(32)]
    return join([cap, tint(quads("disc", [(disc, (0, 0, 1))], m["metal"]), m["metal"], "silver")], "knob"), Vector((0.0, k["b"], 0.0))


def collar(m):
    part = tint(smoothed(lathe("collar", list(L.KNOB["collar"]), m["case"], 32), 30.0), m["case"], "gloss")
    paint(part, m["case"], ATLAS.swatch("dark"), lambda c, n, name: math.hypot(c.x, c.y) < 7.0)
    part.data.transform(Matrix.Translation((0.0, L.KNOB["b"], 0.0)))
    return part


def controller(m, frame, free):
    """A controller, standing in frame: what stays still, and (when free) what moves: {name: (part, place)}."""
    still, moving = [body(m, "1" if free else ""), collar(m)], {"knob": knob(m), "fire": fire(m, -1)}
    far, at = fire(m, 1)
    far.data.transform(Matrix.Translation(at))
    still.append(far)
    if free:
        h, (_, a, b) = L.KEYS["half"] - 0.5, L.key_middles()[0]
        ring = rounded(a, b, 2 * h, 2 * h, L.KEYS["r"] - 0.4, 2)
        face = printed(quads("key_1", [(level(ring, 0.0), (0, 0, 1))], m["metal"]), m["metal"], "pad", on_pad)
        face.data.transform(Matrix.Translation((-a, -b, 0.0)))
        moving["key_1"] = (face, Vector((a, b, -L.KEYS["deep"])))
    else:
        for part, at in moving.values():
            part.data.transform(Matrix.Translation(at))
            still.append(part)
        moving = {}
    for part in still:
        part.data.transform(frame)
    for part, _ in moving.values():
        part.data.transform(frame.to_3x3().to_4x4())
    return still, {name: (part, frame @ at) for name, (part, at) in moving.items()}


def paced(path, step):
    """A smooth path's points at an even step along it."""
    line, out, left = [Vector(p) for p in curve(path, 12)], [], 0.0
    for a, b in zip(line, line[1:]):
        far = (b - a).length
        while left < far:
            out.append(a.lerp(b, left / far))
            left += step
        left -= far
    return out


def tube(name, line, r, sides, mat):
    """A round wire along a line of points."""
    normal, rings = Vector((0.0, 0.0, 1.0)), []
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        side = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + side * math.sin(a)) * r) for a in [2 * math.pi * j / sides for j in range(sides)]])
    return smoothed(strip(name, rings, mat, closed=True), 80.0)


def cord(m):
    """The free controller's cord: out of its end, coiled round the console's front corner and up over its side, straight on along the bay.
    A dark core closes the coil's gaps, which would break up into dots in the grid."""
    c, mat, steps = L.CORD, m["case"], L.CORD["steps"]
    start, out = FREE @ Vector((13.0, L.PAD["b"][1] - 1.0, -15.0)), FREE.to_3x3() @ Vector((0.0, 1.0, 0.0))
    line = paced([start, start + out * 9.0, *[Vector(p) for p in L.CORD_PATH]], c["pitch"] / steps)
    normal, end = Vector((0.0, 0.0, 1.0)), len(line) - L.CORD_TAIL
    centre = []
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        r = c["coil"] * smooth(phase(k, 10, 34)) * (1 - smooth(phase(k, end, end + 26)))
        a = 2 * math.pi * k / steps
        centre.append(p + (normal * math.cos(a) + ahead.cross(normal) * math.sin(a)) * r)
    wire = tint(tube("cord", centre[:end + 26] + centre[end + 26::4], c["wire"], c["sides"], mat), mat, "cord")
    return [wire, tint(tube("core", line[34:end:6], c["coil"] - 0.7, 6, mat), mat, "dull")]


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its foot's middle at its origin, its label to the front, the grips standing out at its top."""
    mat, (w, t, h), (gw, gt, gz), (lw, lh) = m["case"], L.CART["size"], L.CART["wing"], L.CART["label"]
    shell, grips = box("cartridge", -w / 2, w / 2, -t / 2, t / 2, 0.0, h, mat), box("grips", -gw / 2, gw / 2, -gt / 2, gt / 2, gz, h - 1.0, mat)
    for part in (shell, grips):
        bevel(part, 1.2, segments=1)
        tint(part, mat, "cart")
    z1 = h - 4.0
    face = quads("label", [([(-lw / 2, -t / 2 - ON, z1 - lh), (lw / 2, -t / 2 - ON, z1 - lh), (lw / 2, -t / 2 - ON, z1), (-lw / 2, -t / 2 - ON, z1)], (0, -1, 0))], m["metal"])
    printed(face, m["metal"], "label", lambda co: (co.x, co.z - z1 + lh))
    x0, x1, _, y1 = L.SLOT["floor"]
    return join([shell, grips, face], "cartridge"), Vector(((x0 + x1) / 2, y1 - t / 2 - 0.4, TOP - L.CART["sunk"]))


# ---- The light in it -------------------------------------------------------------------------------------------------------------

def lit(objects):
    """Bakes the way each part faces (colecovision_layout.plastic) over its shade: all of it into the plastic, little into the aluminium,
    the keys (none of the shade of their windows, so that they match) and the label. A rib's sides stay near its top's tone, and THIN's edges off black."""
    up = L.plastic((0.0, 0.0, 1.0))
    for obj in objects:
        mesh, rib, keys = obj.data, obj.name.startswith("rib"), obj.name.startswith(("controller", "key"))
        least = THIN.get(obj.name.split(".")[0], 0.0)
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            metal = mesh.materials[p.material_index].name == "metal"
            for i in p.loop_indices:
                v = L.plastic(normals[i])
                v = up * (1.0 if p.normal.z > 0.9 else 0.86) if rib else (1.0 if metal and keys else layer.data[i].color[0]) * (0.86 + 0.14 * v if metal else v)
                v = max(v, least)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

DROP = 84.0          # how far over its seat the cartridge appears
FIRES = (92, 104, 116, 132, 148)


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def cartridge_at(f):
    """The cartridge's height over its seat and its size: it appears over the slot, drops in, stays while the game is played and rises out."""
    if f < 6 or f >= 224:
        return 0.0, HIDDEN
    if f < 16:
        return DROP, HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 14))
    if f < 30:
        return DROP * (1 - ease_in(phase(f, 16, 30))), 1.0
    if f < 202:
        return 0.0, 1.0
    return DROP * ease_out(phase(f, 202, 216)), max(HIDDEN, 1 - ease_in(phase(f, 213, 224)))


def door_at(f):
    """The slot's door, in degrees: just ahead of the cartridge's foot on its way down, behind it on its way up."""
    if f < 14 or f >= 222:
        return 0.0
    foot = max(0.0, cartridge_at(f)[0] - L.CART["sunk"])    # the foot's height over the door
    shut = min(1.0, foot / 26.0)
    return -88.0 * (1.0 - smooth(shut))


def timeline(f):
    high, size = cartridge_at(f)
    on = smooth(phase(f, 36, 42)) * (1 - smooth(phase(f, 190, 196)))
    t = phase(f, 78, 160)
    lean, angle = 13.0 * math.sin(math.pi * t), 2 * math.pi * 2.5 * t
    side = FREE.to_3x3() @ Vector((1.0, 0.0, 0.0))
    pushed = 1.5 * max(tap(f, f0) for f0 in FIRES)
    return {"cartridge": Pose(z=high, scale=size), "slot_door": Pose(pitch=door_at(f)), "switch": Pose(y=L.SWITCH["travel"] * on),
            "reset": Pose(z=-1.2 * tap(f, 170)), "key_1": Pose(z=-1.2 * tap(f, 58)), "fire": Pose(x=side.x * pushed, y=side.y * pushed),
            "knob": Pose(pitch=lean * math.cos(angle), roll=lean * math.sin(angle))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "colecovision_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    docked, _ = controller(m, DOCKED, False)
    free, parts = controller(m, FREE, True)
    slats = ribs(m)
    everything = [case(m), *fittings(m), *underneath(m), *flange(m), *door(m), *deck(m), *docked, *free, *cord(m)]
    parts.update(cartridge=cartridge(m), slot_door=slot_door(m), switch=switch(m), reset=reset(m))
    for part, where in parts.values():
        part.location = where
    resting = [part for name, (part, _) in parts.items() if name != "cartridge"]
    shade(everything + resting, everything + resting, reach=26.0, strength=0.62, rays=56, ground=0.0)
    shade(slats + [parts["cartridge"][0]], [], strength=0.0)
    lit(everything + slats + [part for part, _ in parts.values()])
    whole = join(everything + slats, "colecovision")
    finish("colecovision", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "ColecoVision", shaded=True)


if __name__ == "__main__":
    main()
