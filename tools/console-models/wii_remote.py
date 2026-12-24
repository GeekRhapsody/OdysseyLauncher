"""The Wii card's remote, for wii.py: the flat front shell with its rounded edge, the seam, and the deep back lofted up its
length from its measured side (wii_layout.REMOTE), round at the foot and hollowed for a finger behind B; the buttons standing
on its face, B on its back, the battery door's edge, the socket in its foot and the dark window in its top. Its printing is
wii_print.py's `remote`, projected onto its face and its buttons' tops. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import wii_layout as L
from amiga import paint, rounded, solid
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import join
from nes_kit import CutSheet, quads
from relief import inside, shade, strip
from saturn import inset

R = L.REMOTE
(WIDE, LONG), HALF = R["size"], R["size"][0] / 2
MEDIA = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
FACE = MEDIA.uv("remote", WIDE, LONG)
FRONT, BACK, UP, DOWN = (0, -1, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)
SLOT = 1.2                                                     # how tall the slot under the seam is
HELD = Vector((0.0, R["held"][1], R["held"][0]))               # the origin of the whole: the middle of the grip


def tint(obj, mat, tone):
    return coloured(obj, mat, MEDIA, tone)


def printed(obj, mat, at=(0.0, 0.0)):
    """The faces turned to the front take the face's printing; at: where the part stands on it."""
    paint(obj, mat, lambda co: FACE(co.x + at[0] + HALF, LONG - at[1] - co.z), lambda c, n, kind: n.y < -0.9)
    return obj


def half_at(up):
    """Half the remote's width at a height: its ends' corners are round."""
    r, end = R["corner"], min(up, LONG - up)
    return HALF if end >= r else HALF - r + math.sqrt(max(0.0, r * r - (r - end) ** 2))


def depth_at(up):
    """How deep it is at a height: its foot is a quarter round, the rest straight between the points measured."""
    (_, d0), (u1, d1) = R["depth"][:2]
    return d0 + (d1 - d0) * math.sqrt(1 - (1 - up / u1) ** 2) if up < u1 else L.along(R["depth"][1:], up)


def section(up, grow=0.0):
    """The back's outline at a height, (x, D), from the seam on the right round the back to the seam on the left."""
    half, deep, seam = half_at(up), depth_at(up), R["seam"] + 0.25
    r = min(R["round"], deep - seam - SLOT - 0.4, half - 0.5)
    right = [(half - 0.3, seam - 0.25), (half, seam), (half, seam + SLOT), (half, (seam + SLOT + deep - r) / 2)]
    right += [(half - r + r * math.cos(a), deep - r + r * math.sin(a)) for a in [math.pi / 2 * k / 7 for k in range(8)]]
    right.append(((half - r) / 2, deep))
    out = right + [(0.0, deep)] + [(-x, d) for x, d in reversed(right)]
    return [(x * (1 + grow / half), d + grow * max(0.0, d - seam) / deep) for x, d in out]


def shell(m):
    """The front shell: its sides, its rounded edge and its printed face."""
    mat, e, seam = m["remote"], R["edge"], R["seam"]
    around = rounded(0.0, LONG / 2, WIDE, LONG, R["corner"], 6)

    def ring(by, d):
        return [(x, d, z) for x, z in (inset(around, by) if by else around)]
    rows = [ring(0.3, seam), ring(0.0, seam - 0.25)]
    rows += [ring(e * (1 - math.cos(math.radians(a))), e * (1 - math.sin(math.radians(a)))) for a in (0, 22.5, 45, 67.5, 90)]
    edge = tint(smoothed(strip("remote_edge", rows, mat, closed=True)), mat, "remote")
    rim = [(x, z) for x, _, z in rows[-1]]
    sheet = CutSheet()
    sheet.line(rim, lambda x, y: 0.0, closed=True)
    sheet.fill(lambda x, y: inside(rim, x, y), lambda x, y: 0.0, 9.0)
    face = sheet.build("remote_face", lambda x, y: inside(rim, x, y), mat, lambda x, z, h: (x, 0.0, z))
    return [edge, printed(tint(face, mat, "remote"), mat)]


def back(m):
    """The back shell, lofted up its length, and its two ends."""
    mat, r = m["remote"], R["corner"]
    ends = [r * (1 - math.cos(math.pi / 2 * k / 5)) for k in range(6)]
    ups = sorted({round(u, 3) for u in ends + [6.5] + [u for u, _ in R["depth"][2:-1]] + [LONG - u for u in ends]
                  + [15.0 + 9.0 * k for k in range(9)]})
    rows = [[(x, d, up) for x, d in section(up)] for up in ups]
    body = tint(smoothed(strip("remote_back", rows, mat), 40.0), mat, "remote")
    seam = R["seam"]
    paint(body, mat, MEDIA.swatch("seam"), lambda c, n, kind: seam + 0.2 < c.y < seam + 0.2 + SLOT and 6.5 < c.z < 100.2)
    foot, top = ([(x, d, up) for x, d in section(up)] for up in (0.0, LONG))
    ends = tint(quads("remote_ends", [(foot, DOWN), (top, UP)], mat), mat, "remote")
    dark = m["remote"]
    window = [(-9.0, LONG + 0.05, seam + 0.2), (9.0, LONG + 0.05, seam + 0.2), (9.0, LONG + 0.05, 14.6), (7.0, LONG + 0.05, 16.6),
              (-7.0, LONG + 0.05, 16.6), (-9.0, LONG + 0.05, 14.6)]
    socket = [(-6.6, -0.05, seam + 1.4), (6.6, -0.05, seam + 1.4), (6.6, -0.05, 14.2), (-6.6, -0.05, 14.2)]
    holes = [([(x, d, up) for x, up, d in window], UP), ([(x, d, up) for x, up, d in socket], DOWN)]
    return [body, ends, tint(quads("remote_holes", holes, dark), dark, "lens")]


def lines(m):
    """The battery door's edge, down each side and round the back."""
    mat, (deep, top, low) = m["remote"], R["battery"]
    out, thin = HALF + 0.1, []
    for side in (-1, 1):
        way = (side, 0, 0)
        place = lambda up, d, side=side: (side * out, d, up)  # noqa: E731
        arc = [(2.2 * math.cos(a), 2.2 * (1 - math.sin(a))) for a in (0.0, 0.52, 1.05, math.pi / 2)]
        path = [(low + 2.2 - u, deep + d) for u, d in arc] + [(top - 2.2 + u, deep + d) for u, d in reversed(arc)]
        for (u0, d0), (u1, d1) in zip(path, path[1:]):
            n = Vector((d1 - d0, u0 - u1)).normalized() * 0.22
            thin.append(([place(u0 - n.x, d0 - n.y), place(u1 - n.x, d1 - n.y), place(u1 + n.x, d1 + n.y), place(u0 + n.x, d0 + n.y)], way))
    parts = [tint(quads("remote_line", thin, mat), mat, "seam")]
    for up in (top, low):                                      # its ends, round the back
        ring = [p for p in section(up, 0.1) if p[1] > deep + 0.1]
        ribbon = strip("remote_line", [[(x, d, up + s * 0.22) for x, d in ring] for s in (-1, 1)], mat)
        parts.append(tint(ribbon, mat, "seam"))
    return parts


def round_button(name, spec, mat, tone, dish=0.0):
    """A round button, its origin on the face at its middle: its side, its rounded edge, its top."""
    x, up, r, high = spec
    e = min(0.6, high * 0.6)
    rows = [(r, 0.3), (r, -high + e), (r - e * 0.3, -high + e * 0.3), (r - e, -high)]
    if dish:
        rows += [(r * 0.6, -high + dish * 0.7), (r * 0.25, -high + dish)]
    rings = [[(a * math.cos(2 * math.pi * k / 24), d, a * math.sin(2 * math.pi * k / 24)) for k in range(24)] for a, d in rows]
    part = printed(tint(solid(name, rings, mat), mat, tone), mat, (x, up))
    return smoothed(part, 40.0), (x, 0.0, up)


def cross(mat):
    """The cross, its arms sloping up to their ends."""
    x, up, reach, half, high = R["cross"]

    def ring(by, d):
        a, b = reach - by, half - by
        points = [(a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b), (-b, -a), (b, -a), (b, -b)]
        return [(px, d + (0.7 if max(abs(px), abs(pz)) < reach / 2 and d < -1.0 else 0.0), pz) for px, pz in points]
    part = solid("cross", [ring(0.0, 0.3), ring(0.0, -high + 0.6), ring(0.2, -high + 0.18), ring(0.6, -high)], mat)
    paint(tint(part, mat, "button"), mat, lambda co: FACE(co.x + x + HALF, LONG - up - co.z), lambda c, n, kind: n.y < -0.8)
    return smoothed(part, 30.0), (x, 0.0, up)


def trigger(mat):
    """B, on the back, its origin at its top, where it swings from."""
    half, outline = R["trigger_half"], R["trigger"]
    points = [(u, d) for u, d in outline] + [(outline[-1][0], 17.0), (outline[0][0], 17.0)]
    rings = [[(x, d - (0.5 if abs(x) == half and d > 18.0 else 0.0), u) for u, d in points] for x in (-half, 0.7 - half, half - 0.7, half)]
    part = smoothed(tint(solid("trigger", rings, mat), mat, "remote"), 40.0)
    pin = Vector((0.0, 18.0, outline[-1][0]))
    part.data.transform(Matrix.Translation(-pin))
    return part, tuple(pin)


def remote(m):
    """The remote, its origin at its grip (HELD). Returns its body, and its moving parts: {name: (object, place)}."""
    mat = m["remote"]
    fixed = shell(m) + back(m) + lines(m)
    fixed += [part_at(*round_button(name, R[name], mat, "button")) for name in ("home", "minus", "plus", "two")]
    moving = {"r_" + name: round_button(name, R[name], mat, tone, dish)
              for name, tone, dish in (("power", "button", 0.0), ("a", "clear", 0.5), ("one", "button", 0.0))}
    moving["r_cross"], moving["r_b"] = cross(mat), trigger(mat)
    xs, up, side = R["lights"]
    s = side / 2 + 0.15
    for k, x in enumerate(xs):
        lit = quads("light", [([(-s, 0.0, -s), (s, 0.0, -s), (s, 0.0, s), (-s, 0.0, s)], FRONT)], mat)
        moving[f"r_light{k + 1}"] = (tint(lit, mat, "led"), (x, -0.08, up))
    for name, (part, _) in moving.items():
        part.name = part.data.name = name
    shade(fixed, fixed, reach=10.0, strength=0.6)
    body = join(fixed, "remote")
    body.data.transform(Matrix.Translation(-HELD))
    return body, {name: (part, tuple(Vector(at) - HELD)) for name, (part, at) in moving.items()}


def part_at(part, at):
    part.data.transform(Matrix.Translation(at))
    return part
