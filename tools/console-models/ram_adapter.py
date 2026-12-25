"""The RAM adapter lying on the Famicom's deck, its connector in the cartridge slot (fds.py): a flat black box, five grooves round it
with Nintendo's plate across them, a wall before its rounded front edge, and in its back the expansion socket and the cord to the
drive. In its own frame (fds_layout.py). Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import fds_layout as L
import plugs
from amiga import solid
from card import smoothed
from fds_kit import cord, printed, rect, soft, tint, wall
from mega_drive_cartridge import box
from nes_kit import quads

A = L.ADAPTER


def section(by):
    """The body's outline across it, from its left foot over the top to its right, moved in by `by`: its seam a fine groove."""
    half, foot, seam, top, r = A["half"] - by, A["foot"] - by, A["seam"], A["top"] - by, A["r"]
    right = [(foot, 0.0), (half, seam - 0.35), (half - 0.45, seam - 0.3), (half - 0.45, seam + 0.3), (half, seam + 0.35)]
    right += [(half - 0.3 - r + r * math.cos(a), top - r + r * math.sin(a)) for a in [math.radians(k) for k in (0, 18, 36, 54, 72, 90)]]
    return [(-x, z) for x, z in right] + [(x, z) for x, z in reversed(right)]


def body(m):
    """The box, its grooves, its rounded front and back edges, its underside."""
    g = L.GROOVES
    stops = [(-0.45, 3.0), (-0.3, 1.5), (0.1, 0.7), (0.8, 0.15), (1.8, 0.0)]
    for y in g["at"]:
        stops += [(y - g["wide"] / 2, 0.0), (y - g["wide"] / 2 + 0.15, g["deep"]), (y + g["wide"] / 2 - 0.15, g["deep"]), (y + g["wide"] / 2, 0.0)]
    stops += [(A["depth"] - 1.4, 0.0), (A["depth"] - 0.5, 0.3), (A["depth"], 1.2)]
    rows = [[(x, y, z) for x, z in section(by)] for y, by in stops]
    skin = smoothed(wall("adapter", rows, m, lambda p: Vector((p.x * 0.3, 0.0, p.z - 6.0))), 40.0)
    ends = [quads("end", [([(x, y, z) for x, z in section(by)], (0, way, 0))], m) for y, by, way in ((stops[0][0], stops[0][1], -1), (*stops[-1], 1))]
    under = quads("under", [([(-A["foot"], 0.0, 0.0), (A["foot"], 0.0, 0.0), (A["foot"], A["depth"], 0.0), (-A["foot"], A["depth"], 0.0)], (0, 0, -1))], m)
    return [tint(skin, m, "black")] + [tint(o, m, "black") for o in ends + [under]]


def front(m):
    """The wall before the lid's front edge, its upper corners round, its top edge soft."""
    (y0, y1), high, half, r = L.LIP["y"], L.LIP["z"], L.LIP["half"], L.LIP["r"]

    def shape(d):
        arc = [(half - d - r + r * math.cos(a), high - d - r + r * math.sin(a)) for a in [math.radians(k) for k in (0, 30, 60, 90)]]
        return [(half - d - 0.5, 0.0)] + [(half - d, A["seam"])] + arc + [(-x, z) for x, z in reversed(arc)] + [(-half + d, A["seam"]), (-half + d + 0.5, 0.0)]
    obj = solid("front", [[(x, y, z) for x, z in shape(d)] for d, y in ((0.0, y1), (0.0, y0 + 1.0), (0.3, y0 + 0.3), (1.0, y0))], m)
    line = quads("seam", [([(-half + 1.0, y0 - 0.04, 3.0), (half - 1.0, y0 - 0.04, 3.0), (half - 1.0, y0 - 0.04, 3.5), (-half + 1.0, y0 - 0.04, 3.5)], (0, -1, 0))], m)
    return [tint(smoothed(obj, 40.0), m, "black"), tint(line, m, "deep")]


def badge(m):
    """Nintendo's plate, level with the lid, the ribs stopping short of it."""
    (x0, x1), (y0, y1), gap = L.BADGE["x"], L.BADGE["y"], L.BADGE["gap"]
    low, top = A["top"] - L.GROOVES["deep"] + 0.02, A["top"] + 0.03
    first, last = L.GROOVES["at"][0], L.GROOVES["at"][-1]
    bed = box("bed", x0 - gap, x1 + gap, first, last, low - 1.0, A["top"] + 0.015, m)
    return [tint(bed, m, "deep"), tint(box("badge", x0, x1, y0, y1, low, top, m), m, "black"), printed("badge", m, lambda x, y: (x, y, top + 0.05), (0, 0, 1)),
            printed("words", m, lambda x, y: (x, y, A["top"] + 0.05), (0, 0, 1))]


def back(m):
    """The expansion socket in its frame."""
    (x0, x1), (z0, z1), out = L.BEZEL["x"], L.BEZEL["z"], L.BEZEL["out"]
    y = A["depth"]
    frame = solid("bezel", [[(x, y + h, z) for x, z in rect(x0 + d, x1 - d, z0 + d, z1 - d)] for d, h in ((0.0, -0.5), (0.0, 0.3), (1.0, out))], m)
    (hx0, hx1), (hz0, hz1) = L.BEZEL["hole"]
    hole = [([(x, y + out + 0.06, z) for x, z in rect(hx0, hx1, hz0, hz1)], (0, 1, 0))]
    return [tint(smoothed(frame, 30.0), m, "black"), tint(quads("socket", hole, m), m, "deep")]


def build(m):
    """The adapter's parts, and where its cord leaves its boot: a place and a direction."""
    mat = m["black"]
    x, z = L.BOOT["at"]
    paint_ = lambda o: tint(smoothed(o, 40.0), mat, "cord")  # noqa: E731
    boot, leaves, way = plugs.place(*plugs.grommet(paint_, L.BOOT["r"]), mat, (x, A["depth"], z), (0.0, 1.0, 0.0))
    return body(mat) + front(mat) + badge(mat) + back(mat) + boot, leaves, way


def plug(m, at):
    """The cord's plug standing in the drive's socket: a flat block, its waist ribbed; the parts, and where the cord leaves."""
    mat = m["black"]
    shape = lambda w, h: soft(-w / 2, w / 2, -h / 2, h / 2, 1.0, 2)  # noqa: E731
    ring = lambda y, w, h: [(x, y, z) for x, z in shape(w, h)]  # noqa: E731
    block = solid("plug", [ring(-2.0, 25.0, 11.0), ring(14.0, 25.0, 11.0), ring(18.0, 19.0, 11.0), ring(18.0, 18.0, 9.6), ring(27.0, 18.0, 9.6)], mat)
    paint_ = lambda o: tint(smoothed(o, 40.0), mat, "cord")  # noqa: E731
    boot, leaves, way = plugs.place(plugs.grommet(paint_, 3.8)[0], 14.0, mat, (0.0, 26.0, 0.0), (0.0, 1.0, 0.0))
    parts = [tint(smoothed(block, 40.0), mat, "black")] + boot
    for obj in parts:
        obj.data.transform(Matrix.Translation(at))
    return parts, leaves + Vector(at), way


def lead(m, start, end):
    """The cord from the adapter down behind the console to the plug in the drive (both given in the drive's frame, going back)."""
    y = max(start.y, end.y) + 6.0
    path = [start + Vector((0.0, -3.0, 0.0)), start + Vector((0.0, 2.0, -0.5)), Vector((start.x, start.y + 9.0, start.z - 7.0)), Vector((start.x, y - 4.0, start.z - 30.0)),
            Vector((end.x, y + 3.0, end.z + 34.0)), Vector((end.x, y + 4.0, end.z + 10.0)), end + Vector((0.0, 2.5, 1.0)), end + Vector((0.0, -4.0, 0.0))]
    return cord(m["black"], path, L.LEAD)
