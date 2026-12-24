"""The Neo Geo CD card's controller, for neogeocd.py: its waisted body, the short stick in its pit, SELECT and START, the four coloured
buttons, and the cable to its plug in the console's first port. The measurements are neogeocd_layout.PAD's and those after it; its
face, with the light on it, is neogeocd_print.py's neogeocd_pad.png. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import neogeocd_layout as L
import plugs
from amiga import paint, rounded, solid
from card import Atlas, coloured, curve
from mega_drive import finished, lit
from mega_drive_cartridge import join
from neogeo_stick import tube
from nes_kit import CutSheet, quads
from relief import inside, lathe, strip
from saturn import smooth_outline

ATLAS = Atlas(L.ATLAS, L.PAD_REGIONS, L.PAD_SWATCHES)
P = L.PAD
CABLE = 2.6


def plain(part, m, tone="body", mat="pad"):
    return coloured(part, m[mat], ATLAS, tone)


def plan():
    """The body's outline, anticlockwise, each point with its outward normal."""
    ring = [tuple(p) for p in smooth_outline([L.on_pad(*p) for p in L.PAD_LINE], per=2)]
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(ring, ring[1:] + ring[:1])) < 0:
        ring.reverse()
    out = []
    for k, (x, y) in enumerate(ring):
        (x0, y0), (x1, y1) = ring[k - 1], ring[(k + 1) % len(ring)]
        size = math.hypot(x1 - x0, y1 - y0)
        out.append((x, y, (y1 - y0) / size, -(x1 - x0) / size))
    return out


def body(m):
    """The face, printed, the round along its edge, the two halves' sides with the seam between them, the stick's pit."""
    points, high, r, foot = plan(), P["high"], P["edge"], P["foot"]
    ring = lambda d, z: [(x - nx * d, y - ny * d, z) for x, y, nx, ny in points]  # noqa: E731
    rows = [ring(r * (1 - math.cos(a)), high - r * (1 - math.sin(a))) for a in (math.radians(v) for v in (0, 22, 45, 68, 90))]
    face = [p[:2] for p in rows[-1]]
    pit = [(L.RING[0] + P["pit"] * math.cos(2 * math.pi * k / 40), L.RING[1] + P["pit"] * math.sin(2 * math.pi * k / 40)) for k in range(40)]
    sheet = CutSheet()
    sheet.cut([(face, True), (pit, True)], lambda x, y: high)
    keep = lambda x, y: inside(face, x, y) and not inside(pit, x, y)  # noqa: E731
    top = sheet.build("face", keep, m["pad"])
    x0, x1, y0, y1 = L.PAD_VIEW
    uv = ATLAS.uv("face", x1 - x0, y1 - y0)
    paint(top, m["pad"], lambda co: uv(co.x - x0, y1 - co.y), lambda c, n, kind: True)
    under = [ring(foot * (1 - math.cos(a)), foot * (1 - math.sin(a))) for a in (math.radians(v) for v in (80, 50, 25, 0))]
    seam = P["seam"]
    parts = [top, finished(plain(strip("edge", [ring(0.0, seam)] + rows, m["pad"], closed=True), m), 60.0), finished(plain(strip("side", under + [ring(0.0, seam)], m["pad"], closed=True), m), 60.0)]
    parts.append(plain(strip("seam", [ring(-0.03, seam - 0.25), ring(-0.03, seam + 0.25)], m["pad"], closed=True), m, "gap"))
    parts.append(plain(quads("under", [(under[0], (0, 0, -1))], m["pad"]), m, "dark"))
    wall = [[(L.RING[0] + (x - L.RING[0]) * k, L.RING[1] + (y - L.RING[1]) * k, high - d) for x, y in reversed(pit)] for k, d in ((0.90, P["well"]), (0.96, P["well"] * 0.5), (1.0, 0.0))]
    parts.append(finished(plain(strip("pit", wall, m["pad"], closed=True), m, "gap"), 60.0))
    parts.append(plain(quads("floor", [(wall[0], (0, 0, 1))], m["pad"]), m, "dark"))
    return parts


def button(m, name):
    r, up = P["r"], P["over"]
    return finished(plain(lathe(name, [(r, -1.0), (r, up - 0.9), (r - 0.3, up - 0.3), (r - 1.0, up), (0.0, up + 0.15)], m["keys"], 26), m, dict(a="red", b="yellow", c="green", d="blue")[name], "keys"), 35.0)


def pill(m):
    """SELECT or START: long, pointed at its ends, round-backed."""
    w, h, _ = P["pill"]
    rows = [[(x, y, z) for x, y in rounded(0.0, 0.0, w - 2 * d, h - 2 * d, (h - 2 * d) / 2 - 0.01, 4)] for d, z in ((0.0, -0.6), (0.0, 0.3), (0.6, 0.9), (1.5, 1.2))]
    return finished(plain(solid("pill", rows, m["keys"]), m, "pill", "keys"), 60.0)


def stick(m):
    """The stick about where it leans, in the pit: its collar and its cap, hollowed a little."""
    (r, tall), (wide, up) = P["cap"], P["collar"]
    deep = P["deep"]
    profile = [(wide, 0.4), (wide, up + 1.0), (wide - 1.0, up + 2.0), (r + 0.4, up + 2.6), (r, deep + 1.0), (r, deep + tall - 1.4), (r - 0.5, deep + tall - 0.4), (r - 1.5, deep + tall), (r * 0.5, deep + tall - 0.4),
               (0.0, deep + tall - 0.6)]
    return finished(plain(lathe("stick", profile, m["pad"], 30), m, "body"), 45.0), Vector((*L.RING, P["high"] - deep))


def lead(m, place):
    """The cable: out of the controller's back, over the table to the left, and into its plug in the console's first port."""
    black = lambda o: plain(o, m, "cable")  # noqa: E731
    plug, end = plugs.neogeo(lambda o: plain(o, m), black)
    Q = L.PORT
    plug, into, _ = plugs.place(plug, end, m["pad"], Vector((-Q["x"], L.FRONT[0][1] - 0.95, Q["z"])), Vector((0.0, -1.0, 0.0)))
    p, q, table = place @ Vector((*L.on_pad(4.0, 37.0), 8.4)), Vector(into), L.TABLE + CABLE + 0.1
    way = place.to_3x3() @ Vector((0.0, 1.0, 0.0))
    path = [tuple(p), tuple(p + way * 4.0)] + [(a, b, table + c) for a, b, c in L.PAD_LEAD]
    path += [(q.x + 1.6, q.y - 13.0, table + 5.0), (q.x, q.y - 8.0, q.z - 9.0), (q.x, q.y - 3.4, q.z - 2.0), tuple(q)]
    return plug + [black(tube(m["pad"], curve(path, 5), CABLE))]


def build(m):
    """The controller where it lies: the set's part, its light baked, and its moving parts {name: (object, place)}, with the way out of
    its face under each button."""
    x, y, turn = L.PAD_AT
    place = Matrix.Translation((x, y, L.TABLE)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    still = body(m)
    for at in L.PILLS.values():
        part = pill(m)
        part.data.transform(Matrix.Translation((*at, P["high"])) @ Matrix.Rotation(math.radians(P["pill"][2]), 4, "Z"))
        still.append(part)
    whole = join(still, "controller")
    whole.data.transform(place)
    moving = {name: (button(m, name), Vector((*at, P["high"]))) for name, at in L.KEYS.items()}
    moving["stick"] = stick(m)
    parts = {}
    for name, (part, where) in moving.items():
        part.location = place @ where
        parts[name] = (part, place @ where)
    cable = finished(join(lead(m, place), "lead"), 50.0)
    lit([whole, cable] + [part for part, _ in parts.values()], [whole], *L.VIEW, L.PAD_SWATCHES, (L.ATLAS, L.ATLAS), reach=12.0, strength=0.6, rays=40, boxes=L.BOXES, lamps=L.PAD_LAMPS)
    up = Vector((0.0, 0.0, 1.0))
    return join([whole, cable], "controller"), parts, {name: up for name in L.KEYS}
