"""The Master System card's Control Pad, for master_system.py: its label sunk between the raised bar at its left, the block behind
the buttons and the ledge in front of them, the D-pad in its square well, 1 and 2, the seam round it, and its lead, out of its right
end to Sega's long plug in CONTROL 1. The measurements are master_system_layout.PAD's; its label is master_system_print.py's
mastersystem_pad.png. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import master_system_layout as L
import plugs
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from mega_drive import lit
from mega_drive_cartridge import join
from neogeo_stick import tube
from nes_kit import CutSheet
from relief import inside, lathe, strip

P = L.PAD


class PadAtlas(Atlas):
    """The pad's print, which isn't square."""

    def swatch(self, name):
        x, y = self.swatches[name]
        return lambda co: (x / self.size, 1 - y / L.PAD_ATLAS[1])

    def face(self, co):
        x0, x1, y0, y1 = L.PAD_VIEW
        rx, ry, rw, rh = self.regions["face"]
        return (rx + (co.x - x0) / (x1 - x0) * rw) / self.size, 1 - (ry + (y1 - co.y) / (y1 - y0) * rh) / L.PAD_ATLAS[1]


ATLAS = PadAtlas(L.PAD_ATLAS[0], L.PAD_REGIONS, L.PAD_SWATCHES)


def tint(obj, m, tone="body"):
    return coloured(obj, m["pad"], ATLAS, tone)


def ramp(a, foot, top):
    return min(1.0, max(0.0, (a - foot) / (top - foot)))


def height(x, y):
    """The top's height: its label's, or the raised parts', which rise from their feet to their tops."""
    (bx1, bx0), (by1, by0) = P["block"]
    (lx1, lx0), (ly1, ly0) = P["ledge"]
    bar = ramp(x, P["bar"][1], P["bar"][0])
    up = max(bar, min(ramp(x, bx0, bx1), ramp(y, by0, by1)), min(ramp(x, lx0, lx1), ramp(y, ly0, ly1)))
    return P["face"] + (P["top"] - P["face"]) * up


def outline():
    """The top's outline, anticlockwise from its right side, a point wherever a raised part begins or ends."""
    w, d = P["half"]
    points = rounded(0.0, 0.0, 2 * w, 2 * d, P["r"], 4)
    (bx, by), (lx, ly) = P["block"], P["ledge"]
    back, front, right = sorted((*bx, *P["bar"]), reverse=True), sorted((*lx, *P["bar"])), sorted((*ly, *by))
    n = 5                                                  # each corner's points
    return points[:n] + [(x, d) for x in back] + points[n:3 * n] + [(x, -d) for x in front] + points[3 * n:] + [(w, y) for y in right]


def shrunk(points, by):
    """The outline moved in, each point towards the middle by the same share of its side."""
    w, d = P["half"]
    return [(x * (1 - by / w), y * (1 - by / d)) for x, y in points]


def square(at, width, corner, z=None, n=7):
    points = rounded(*at, width, width, corner, n)
    return points if z is None else [(x, y, z) for x, y in points]


def ring_at(at, r, count=26):
    return [(at[0] + r * math.cos(2 * math.pi * k / count), at[1] + r * math.sin(2 * math.pi * k / count)) for k in range(count)]


def body(m):
    """The case: its top, cut for the wells, its sides past the seam to the table, and the wells."""
    edge, w, d, seam = outline(), *P["half"], P["seam"]
    rim, wide = shrunk(edge, 0.5), [(x * P["wide"][0] / w, y * P["wide"][1] / d) for x, y in edge]
    pit = P["dpad"]
    holes = [square(pit["at"], *pit["well"])] + [ring_at(at, P["well"]) for at in P["buttons"]]
    (bx1, bx0), (by1, by0) = P["block"]
    (lx1, lx0), (ly1, ly0) = P["ledge"]
    far, deep = rim[0][0], rim[2 * 5][1]
    lines = [[(x, -deep), (x, deep)] for x in P["bar"]]
    lines += [[(far, y), (x, y), (x, deep * s)] for x, y, s in ((bx1, by1, 1), (bx0, by0, 1), (lx1, ly1, -1), (lx0, ly0, -1))]
    lines += [[(bx1, by1), (bx0, by0)], [(lx1, ly1), (lx0, ly0)]]        # where two slopes meet
    keep = lambda x, y: inside(rim, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    sheet = CutSheet()
    sheet.cut([(rim, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], height)
    sheet.fill(keep, height, 6.0)
    top = tint(sheet.build("pad", keep, m["pad"]), m)
    paint(top, m["pad"], ATLAS.face, lambda c, n, kind: height(c.x, c.y) < P["face"] + 0.02)
    at = lambda points, z: [(x, y, z) for x, y in points]  # noqa: E731
    soft = [(x, y, height(*q) - 0.12) for (x, y), q in zip(shrunk(edge, 0.12), rim)]
    upper = [at(wide, seam + 0.25), [(x, y, height(*q) - 0.55) for (x, y), q in zip(edge, rim)], soft, [(*q, height(*q)) for q in rim]]
    parts = [top, tint(strip("side", upper, m["pad"], closed=True), m)]
    low, high, inner = seam - 0.25, seam + 0.25, shrunk(wide, 0.7)
    parts.append(tint(strip("seam", [at(wide, low), at(inner, low), at(inner, high), at(wide, high)], m["pad"], closed=True), m, "dark"))
    under = [at(shrunk(wide, 2.2), 0.0), at(shrunk(wide, 1.2), 0.35), at(shrunk(wide, 0.6), 1.3), at(wide, seam - 0.25)]
    parts.append(tint(strip("under", under, m["pad"], closed=True), m))
    parts.append(tint(solid("foot", [at(shrunk(wide, 2.2), 0.0), at(shrunk(wide, 2.2), 0.3)], m["pad"]), m))
    inside_ = [square(pit["at"], pit["well"][0] - 1.2, pit["well"][1] - 0.6)] + [ring_at(p, P["well"] - 0.6) for p in P["buttons"]]
    for hole, small in zip(holes, inside_):
        z = P["face"]
        parts.append(tint(strip("bevel", [at(hole, z), at(small, z - 0.5)], m["pad"], closed=True), m))
        parts.append(tint(strip("well", [at(small, z - 0.5), at(small, z - 6.0)], m["pad"], closed=True), m, "dark"))
        parts.append(tint(solid("floor", [at(small, z - 6.2), at(small, z - 5.8)], m["pad"]), m, "dark"))
    return parts


def dpad(m):
    """The D-pad about its middle: a square with round corners, its face falling to a round hollow, four bars and four points on it."""
    d = P["dpad"]
    width, corner = d["size"]
    z = d["top"]
    rows = [square((0, 0), width, corner, z - 4.8), square((0, 0), width, corner, z - 0.9), square((0, 0), width - 0.6, corner - 0.3, z - 0.25),
            square((0, 0), width - 1.8, corner - 0.9, z)]
    turn = [math.atan2(y, x) for x, y, _ in rows[0]]
    for r, drop in ((8.2, 0.35), (d["dip"], 0.6), (d["dip"] - 0.3, 0.95), (2.6, 1.35)):
        rows.append([(r * math.cos(a), r * math.sin(a), z - drop) for a in turn])
    part = strip("dpad", rows, m["pad"], closed=True)
    parts = [tint(part, m), tint(lathe("dip", [(2.6, z - 1.5), (2.6, z - 1.35), (0.0, z - 1.45)], m["pad"], 14), m)]
    for k in range(4):
        spin = Matrix.Rotation(math.radians(90.0 * k), 4, "Z")
        bar = solid("bar", [[(x, y, h) for x, y in rounded(9.3, 0.0, 4.6 - g, 1.7 - g, 0.8 - g / 2.2, 3)]
                            for h, g in ((z - 0.8, 0.0), (z + 0.25, 0.1), (z + 0.55, 0.7))], m["pad"])
        point = solid("point", [[(x * s + 7.0 * (1 - s), y * s + 7.0 * (1 - s), h) for x, y in ((8.2, 8.2), (6.3, 7.3), (7.3, 6.3))]
                                for h, s in ((z - 0.8, 1.0), (z + 0.2, 0.55))], m["pad"])
        for o in (bar, point):
            o.data.transform(spin)
            parts.append(tint(o, m))
    whole = join(parts, "dpad")
    return whole, Vector((*d["at"], 0.0))


def button(m, at):
    r, top = P["r_button"], P["up"]
    part = lathe("button", [(r, P["face"] - 3.9), (r, top - 0.5), (r - 0.18, top - 0.15), (r - 0.55, top), (r - 1.0, top), (0.0, top)], m["pad"], 26)
    return tint(part, m), Vector((*at, 0.0))


def lead(m, place):
    """The lead from the pad's right end round to its plug in CONTROL 1: a flat block, its sides drawn in to a square neck."""
    r, black = P["lead"], lambda o: tint(o, m, "cable")
    y, z = P["cable"]
    start = place @ Vector((P["half"][0] + 0.3, y, z))
    way = place.to_3x3() @ Vector((1.0, 0.0, 0.0))
    grommet = black(lathe("grommet", [(r + 0.9, -1.0), (r + 0.9, 0.5), (r + 0.2, 1.1), (0.0, 1.1)], m["pad"], 14))
    grommet.data.transform(Matrix.Translation(start) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4())
    rect = plugs.rect
    sections = [(0.0, rect(20.4, 13.0, 2.2)), (25.0, rect(20.4, 13.0, 2.2)), (28.0, rect(19.0, 12.8, 2.4)), (31.5, rect(15.4, 12.2, 2.4)),
                (35.0, rect(12.6, 11.6, 2.2)), (44.0, rect(11.6, 11.0, 2.0))]
    block = plugs.along("plug", sections, None)
    grip = plugs.along("grip", [(8.0, rect(15.2, 13.9, 0.8)), (26.0, rect(15.2, 13.9, 0.8))], None)
    port = Vector((L.PORTS["at"][0], L.front_y(L.PORTS["middle"]) + L.PORTS["deep"] - 0.1, L.PORTS["middle"]))
    plug, end, down = plugs.place([(black, block), (black, grip)], 44.0, m["pad"], port, (0.0, -1.0, 0.0))
    path = [start, start + way * 6.0, start + way * 14.0 + Vector((0.0, -1.0, r - z)), Vector((-1.0, -82.0, r)), Vector((10.0, -92.0, r)),
            Vector((16.0, -84.0, r + 2.0)), Vector((8.0, -70.0, r + 8.0)), Vector((-7.0, -61.0, 17.0)),
            end + down * 6.0 + Vector((1.5, 0.0, -2.0)), end - down]
    cable = tube(m["pad"], curve(path, 5), r)
    return [grommet, black(cable)] + plug


def build(m):
    """The pad where it lies, with its lead, as one object; and its D-pad, 1 and 2 apart, {name: (object, where it moves from)}. The
    light is in them."""
    x, y, turn = P["at"]
    place = Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    case = join(body(m), "pad")
    moving = {"dpad": dpad(m), **{name: button(m, at) for name, at in zip(("one", "two"), P["buttons"])}}
    case.data.transform(place)
    out = {}
    for name, (obj, at) in moving.items():
        obj.data.transform(place @ Matrix.Translation(at))
        out[name] = (smoothed(obj), place @ (at + Vector((0.0, 0.0, P["face"]))))
    case = smoothed(join([case] + lead(m, place), "pad"), 32.0)
    everything = [case] + [o for o, _ in out.values()]
    lit(everything, everything, L.YAW, L.PITCH, L.PAD_SWATCHES, L.PAD_ATLAS, reach=8.0, strength=0.55, lamps=L.LAMPS)
    return case, out
