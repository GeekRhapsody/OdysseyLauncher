"""The Game Boy's and Game Boy Color's cases, for game_boy.py: their walls, face and back from game_boy_layout.py's
measurements, with no booleans, so every edge is where it is on the real one. Blender's Python.

The walls are rows round one outline (Outline), from the back's rounded edge to the face's: the seam, the groove, the
ribs and the ridges are the outline's own points moved in or out in the rows they belong to, and the cartridge's bay is
two points of its top edge that drop to the bay's foot in the rows behind its floor. The face and the back are sheets
(relief.py) that start at the walls' last rows, with the wells let into them. Everything is in handheld.py's frame (x to
the right, z up, y back from the face); heights are off the face, towards the viewer.
"""

import math

import bmesh

from card import smoothed
from mega_drive_cartridge import join
from nes_kit import CutSheet, well
from relief import inside, strip

TURN = 6             # steps in the face's rounded edge; its last half is the face sheet's


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Outline:
    """The case's outline seen from the front, anticlockwise from its bottom right corner: each point's place, the way out
    of the case there, how far in the face's rounding starts, and what it's for ("rib", "groove", "ridge" or the
    bay's "notch", with how far in it goes)."""

    def __init__(self, m):
        self.m, self.points = m, []
        w, h, (bl, br, tr, tl) = m["width"] / 2, m["height"], m["corners"]
        self.bow = m.get("bow", 0.0)
        if not self.bow:
            self.along(-w + bl, w - br)
        self.arc(w - br, self.bow + br, br, -90, 14 if br > 15 else 8, wide=br > 15)
        up = self.side()
        for z, tag, much in up:
            self.add(w, z, 1.0, 0.0, tag=tag, much=much)
        self.arc(w - tr, h - tr, tr, 0, 6)
        for x, tag, much in self.top():
            self.add(x, h, 0.0, 1.0, tag=tag, much=much)
        self.arc(-w + tl, h - tl, tl, 90, 6)
        for z, tag, much in reversed(up):
            self.add(-w, z, -1.0, 0.0, tag=tag, much=much)
        self.arc(-w + bl, self.bow + bl, bl, 180, 6)
        if self.bow:
            for k in range(1, 12):
                x = -w + bl + (2 * w - bl - br) * k / 12
                self.add(x, self.foot(x), 0.0, -1.0)

    def along(self, x0, x1):
        """A straight foot, in short steps: the light is baked at its points."""
        for k in range(1, 9):
            self.add(x0 + (x1 - x0) * k / 9, 0.0, 0.0, -1.0)

    def add(self, x, z, nx, nz, start=None, tag=None, much=0.0):
        self.points.append((x, z, nx, nz, start or self.m["edge"]["front"], tag, much))

    def arc(self, cx, cz, r, a0, n, wide=False):
        e = self.m["edge"]
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            start = e["front"] + (e["corner"] - e["front"]) * (math.sin(math.pi * k / n) if wide else 0.0)
            self.add(cx + r * math.cos(a), cz + r * math.sin(a), math.cos(a), math.sin(a), start)

    def side(self):
        """What is up a side, from its foot: (z, tag, how far in)."""
        m, out = self.m, []
        if "ribs" in m:
            (z0, z1), n, deep = m["ribs"]["z"], m["ribs"]["count"], m["ribs"]["deep"]
            pitch = (z1 - z0) / n
            out.append((z0 - 0.1, "rib", 0.0))
            for k in range(n):
                out += [(z0 + pitch * (k + at), "rib", much) for at, much in ((0.05, deep * 0.6), (0.3, deep * 0.6),
                                                                              (0.45, -deep * 0.4), (0.9, -deep * 0.4))]
            out.append((z1 + 0.1, "rib", 0.0))
        if "groove" in m:
            g = m["groove"]
            out += [(g["z"] - g["half"], None, 0.0), (g["z"], "groove", g["deep"]), (g["z"] + g["half"], None, 0.0)]
        if "ridges" in m:
            r = m["ridges"]
            for z in r["z"]:
                out += [(z + dz, "ridge", much) for dz, much in ((-r["half"] - 0.5, 0.0), (-r["half"] + 0.3, -r["out"]),
                                                                 (r["half"] - 0.3, -r["out"]), (r["half"] + 0.5, 0.0))]
        ends = [m["corners"][1] + self.bow] + [z for z, _, _ in out] + [m["height"] - m["corners"][2]]
        for z0, z1 in zip(ends, ends[1:]):                 # and short steps between, as the light is baked at its points
            steps = math.ceil((z1 - z0) / 9.0)
            out += [(z0 + (z1 - z0) * k / steps, None, 0.0) for k in range(1, steps)]
        return sorted(out, key=lambda p: p[0])

    def top(self):
        """What is along the top, from its right: (x, tag, how far in)."""
        m = self.m
        half = m["bay"]["x"][1]
        out = [(half, None, 0.0), (half, "notch", 0.0), (-half, "notch", 0.0), (-half, None, 0.0)]
        if "groove" in m:
            g = m["groove"]
            cut = [(g["cuts"] + dx, tag, much) for dx, tag, much in ((g["half"], None, 0.0), (0.0, "groove", g["deep"]),
                                                                     (-g["half"], None, 0.0))]
            return cut + out + [(-x, tag, much) for x, tag, much in reversed(cut)]
        return out

    def foot(self, x):
        """The bottom edge's height at x: a bowed one sags to 0 at its middle."""
        w, bl = self.m["width"] / 2, self.m["corners"][0]
        t = min(1.0, max(0.0, (x + w - bl) / (2 * (w - bl))))
        return self.bow * (1.0 - math.sin(math.pi * t))

    def fall(self, x, z):
        """How far the face has fallen away at a point: nothing inside its flat middle, all of it by the edge."""
        f = self.m.get("face")
        if not f:
            return 0.0
        w = self.m["width"] / 2
        line = self.line(x)
        t = max((abs(x) - f["across"]) / (w - f["across"]), (line - z) / max(1.0, line - self.foot(x)), 0.0)
        t = min(1.0, t)
        return f["fall"] * t * (0.45 + 0.55 * t)

    def line(self, x):
        """The bowed line near the foot that the flat middle ends at."""
        f = self.m["face"]
        side, middle = f["foot"]
        t = min(1.0, abs(x) / f["across"])
        return middle + (side - middle) * t * t

    def row(self, y, turn=None, back=False, bay=False, seam=0.0, tags=()):
        """The outline's points at a depth. turn: how far round the edge it is, in degrees (90: the wall itself), its
        rounding the face's, or the back's; bay: behind the bay's floor; seam: how far in the whole row is; tags: which
        of the points' own moves count here."""
        e, out = self.m["edge"], []
        c = math.cos(math.radians(turn)) if turn is not None else 0.0
        s = math.sin(math.radians(turn)) if turn is not None else 1.0
        z0 = self.m["bay"]["z0"]
        for x, z, nx, nz, start, tag, much in self.points:
            r = e["back"] if back else start
            if tag == "notch" and bay:
                out.append((x, y, z0))
                continue
            into = much if tag in tags else 0.0
            px, pz = x - nx * (r * (1 - s) + seam + into * s), z - nz * (r * (1 - s) + seam + into * s)
            if back:
                # The back's rounding is wider than three of its corners: past their middles they are square.
                d = r * (1 - s)
                if d > 0:
                    w = self.m["width"] / 2 - d
                    px = min(w, max(-w, px))
                    pz = min(self.m["height"] - d, max(self.foot(px) + d, pz))
                out.append((px, y - into * c, pz))
            else:
                # The face's own fall counts for less as the wall goes back.
                share = max(0.0, 1.0 - y / (self.m["seam"] * 0.9))
                out.append((px, y + self.fall(px, pz) * share + into * c, pz))
        return out

    def rounding(self, x, z):
        """How far the face's rounded edge has taken it down at a point (0 inside it)."""
        e, w, h, br = self.m["edge"], self.m["width"] / 2, self.m["height"], self.m["corners"][1]
        start, d = e["front"], min(w - abs(x), h - z, z - self.foot(x))
        cx, cz = w - br, self.bow + br
        if br > 15 and x > cx and z < cz:
            t = math.degrees(math.atan2(cz - z, x - cx)) / 90
            start, d = e["front"] + (e["corner"] - e["front"]) * math.sin(math.pi * t), br - math.hypot(x - cx, z - cz)
        if d >= start:
            return 0.0
        q = min(1.0, (start - d) / start)
        return e["deep"] * (1 - math.sqrt(max(0.0, 1 - q * q)))

    def height(self, x, z):
        """The face's height at a point (0, or below), without what is let into it."""
        return -self.rounding(x, z) - self.fall(x, z)


def welded(obj, near=1e-4):
    """Its points that meet made one, and what that flattens to nothing gone."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=near)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def walls(m, line, mat):
    """The case's sides: from the back's flat to half way round the face's edge. Also its first and last rows."""
    e, d, seam, floor = m["edge"], m["depth"], m["seam"], m["depth"] - m["bay"]["deep"]
    behind = dict(back=True, tags=("rib",))
    rows = [line.row(d - e["back"] * (1 - math.cos(math.radians(a))), a, bay=True, **behind) for a in (0, 18, 36, 54, 72, 90)]
    rows += [line.row(floor, bay=True, **behind), line.row(floor, **behind)]
    near = ("groove", "ridge")
    rows += [line.row(seam + 0.35, tags=("rib", "ridge")), line.row(seam, seam=0.55), line.row(seam - 0.35, tags=near)]
    edge = [90 * k / TURN for k in range(TURN + 1)]
    front = [line.row(e["deep"] * (1 - math.cos(math.radians(a))), 90 - a, tags=near) for a in reversed(edge)]
    rows += front[:TURN // 2 + 1]
    part = strip("walls", rows, mat, closed=True)
    return welded(part), rows[0], front[TURN // 2:]


def flat(row):
    """A row's points in the plan, each once."""
    out = []
    for x, _, z in row:
        if not out or math.hypot(x - out[-1][0], z - out[-1][1]) > 1e-3:
            out.append((x, z))
    return out


def face(m, line, rings, holes, dishes, rims, mat):
    """The face: the rest of its rounded edge, its grooves or creases, and its wells' mouths. rings: the walls' last row
    and those after it; holes: the outlines let into it; dishes: (outer, inner, how deep) rings pressed into it; rims: more lines on it,
    round those."""
    known = {(round(x, 3), round(z, 3)): -y for ring in rings for x, y, z in ring}
    g = m.get("groove")

    def height(x, z):
        at = known.get((round(x, 3), round(z, 3)))
        if at is not None:
            return at
        dent = 0.0
        if g and (abs(z - g["z"]) < 0.01 or (abs(abs(x) - g["cuts"]) < 0.01 and z > g["z"] + g["half"] - 0.01)):
            dent = g["deep"]
        return line.height(x, z) - dent
    outer = flat(rings[0])
    lines = [(flat(ring), True) for ring in rings] + [(hole, True) for hole in holes] + [(rim, True) for rim in [outer for outer, _, _ in dishes] + rims]
    if g:
        for dz in (-g["half"], 0.0, g["half"]):
            across = sorted({(round(x, 4), round(z, 4)) for ring in rings for x, _, z in ring if abs(z - g["z"] - dz) < 0.01})
            lines.append((across, False))
        for side in (1, -1):
            for dx in (-g["half"], 0.0, g["half"]):
                up = sorted({(round(x, 4), round(z, 4)) for ring in rings for x, _, z in ring
                             if abs(x - side * (g["cuts"] + dx)) < 0.01 and z > g["z"] + 3}, key=lambda p: p[1])
                lines.append(([(side * (g["cuts"] + dx), g["z"] + g["half"])] + up, False))
    if "face" in m:
        f, r = m["face"], m["face"]["r"]
        a, low = f["across"], line.line(f["across"])
        curve = [(a - r * (1 - math.cos(q)), low + r * (1 - math.sin(q))) for q in (math.pi / 2 * k / 5 for k in range(6))]
        bottom = [((a - r) * (1 - k / 6), line.line((a - r) * (1 - k / 6))) for k in range(1, 7)]
        half = [(a, m["lens"]["rect"][2] - 1.0)] + curve + bottom
        lines += [(half, False), ([(-x, z) for x, z in half], False)]
    sheet = CutSheet()
    sheet.cut(lines, height)
    for _, inner, deep in dishes:
        sheet.line(inner, lambda x, z, deep=deep: line.height(x, z) - deep, closed=True)
    gone = [hole for hole in holes] + [inner for _, inner, _ in dishes]

    def into(x, z):
        return inside(outer, x, z) and not any(inside(hole, x, z) for hole in gone)
    sheet.fill(lambda x, z: into(x, z) and not any(inside(rim, x, z) for rim, _, _ in dishes), height, 5.0)
    return sheet.build("face", into, mat, place=lambda x, z, h: (x, -h, z))


def rear(m, line, ring, mat):
    """The back's flat, its ribs across it."""
    d, sheet, outer = m["depth"], CutSheet(), flat(ring)
    known = {(round(x, 3), round(z, 3)): y - d for x, y, z in ring}
    ribs = sorted((z, much) for _, z, nx, _, _, tag, much in line.points if tag == "rib" and nx > 0)

    def height(x, z):
        at = known.get((round(x, 3), round(z, 3)))
        if at is not None:
            return at
        for (z0, a), (z1, b) in zip(ribs, ribs[1:]):
            if z0 <= z <= z1:
                return -(a + (b - a) * (z - z0) / (z1 - z0))
        return 0.0
    lines = [(outer, True)]
    for z, _ in ribs:
        lines.append((sorted({(round(x, 4), round(q, 4)) for x, _, q in ring if abs(q - z) < 0.01}), False))
    sheet.cut(lines, height)
    sheet.fill(lambda x, z: inside(outer, x, z) and not (ribs and ribs[0][0] - 1 < z < ribs[-1][0] + 1), height, 14.0)
    return sheet.build("rear", lambda x, z: inside(outer, x, z), mat, place=lambda x, z, h: (x, d + h, z), flip=True)


def one(parts):
    """The walls, the face and the back made one, so the light runs smoothly over their joins."""
    return smoothed(welded(join(parts, "shell"), 3e-3), 32.0)


def sunk(line, outline, below, deep, mat, wall, floor, tint):
    """A well in the face, its mouth below the face by `below`, its floor deep below that."""
    def place(x, z, h):
        return x, -(line.height(x, z) - below + h), z
    return well(outline, place, deep, mat, wall, floor, tint=tint)
