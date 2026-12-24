"""The Virtual Boy's controller, for virtualboy.py: the two lobes standing a little over its face with a d-pad on each, SELECT and START,
B and A, the power switch between them, the middle with VIRTUAL BOY and its sloping foot, the battery pack behind it and the two
grips. The measurements are virtualboy_layout's, in its face's frame (x across, y up it, z out of it); its face, with the light on it, is
virtualboy_print.py's. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import virtualboy_layout as L
from amiga import paint, solid
from card import Atlas, coloured
from mega_drive import finished
from mega_drive_cartridge import bevel, join
from relief import lathe, strip

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
X0, X1, Y0, Y1 = L.PAD_VIEW
FACE_UV = ATLAS.uv("face", X1 - X0, Y1 - Y0)
MOVING = ("dpad_left", "start", "a", "b")


def plain(part, m, tone="body", mat="satin"):
    return coloured(part, m[mat], ATLAS, tone)


def faced(part, m):
    """The part in black, what of it looks straight out in the face's printing."""
    plain(part, m)
    paint(part, m["satin"], lambda co: FACE_UV(co.x - X0, Y1 - co.y), lambda c, n, kind: n.z > 0.75)
    return part


def mirrored(points, side):
    """Points of the right half put on a side, still running the same way round."""
    return points if side > 0 else [(-p[0], *p[1:]) for p in reversed(points)]


def lobe(d=0.0, steps=18):
    """The right lobe's outline, d inside it, anticlockwise: a large round and a small one with straight lines between them."""
    (x0, y0, r0), (x1, y1, r1) = L.LOBE["big"], L.LOBE["small"]
    way = math.atan2(y0 - y1, x0 - x1)
    open_ = math.acos((r1 - r0) / math.hypot(x0 - x1, y0 - y1))
    arc = lambda x, y, r, a, b: [(x + (r - d) * math.cos(a + (b - a) * k / steps), y + (r - d) * math.sin(a + (b - a) * k / steps)) for k in range(steps + 1)]  # noqa: E731
    return arc(x0, y0, r0, way - math.pi + open_, way + math.pi - open_) + arc(x1, y1, r1, way + math.pi - open_, way + math.pi + open_)


def rings(outline, heights):
    """Rings of an outline(d) at (d, z)."""
    return [[(x, y, z) for x, y in outline(d)] for d, z in heights]


def body(m):
    parts, over, under = [], L.LOBE["over"], L.LOBE["under"]
    for side in (-1, 1):
        line = lambda d, side=side: mirrored(lobe(d), side)  # noqa: E731
        plate = faced(solid("lobe", rings(line, ((5.0, under), (1.4, under + 5.0), (0.6, -5.0), (0.6, 0.0), (0.0, 0.2), (0.0, over - 0.7), (0.7, over))), m["satin"]), m)
        paint(plate, m["satin"], ATLAS.swatch("gap"), lambda c, n, kind: -0.1 < c.z < over - 0.7 and abs(n.z) < 0.7)      # the joint round it
        parts.append(finished(plate, 40.0))
        parts.append(finished(plain(strip("grip", grip(side), m["satin"], closed=True), m), 70.0))
    (top_half, half), (top, fold, foot) = L.BLOCK["half"], L.BLOCK["y"]
    slope, low = L.BLOCK["slope"], L.BLOCK["under"]
    front = [(-half + 2.6, fold), (half - 2.6, fold), (top_half, -20.0), (top_half, top - 1.2), (-top_half, top - 1.2), (-top_half, -20.0)]
    edge = [(-half, foot), (half, foot), (half, -20.0), (half, top), (-half, top), (-half, -20.0)]
    middle = solid("middle", [[(x, y, low) for x, y in edge], [(x, y, -slope if y == foot else -1.4) for x, y in edge], [(x, y, 0.0) for x, y in front]], m["satin"])
    bevel(middle, 0.7, 2, 30.0)
    faced(middle, m)
    paint(middle, m["satin"], lambda co: FACE_UV(co.x - X0, Y1 - co.y), lambda c, n, kind: n.z > 0.5 and c.y < fold)
    parts.append(finished(middle, 35.0))
    half, (top, foot), (back, near) = L.PACK["half"], L.PACK["y"], L.PACK["z"]
    pack = solid("pack", [[(x, y, z) for x, y in ((-half + d, foot + d), (half - d, foot + d), (half - d, top - d), (-half + d, top - d))] for d, z in ((0.0, near), (0.0, near - 5.0), (0.4, near - 5.0), (0.4, near - 5.6), (0.0, near - 5.6), (1.2, back))],
                 m["satin"])
    bevel(pack, 1.6, 2, 50.0)
    parts.append(finished(plain(pack, m), 35.0))
    (x, y), (w, h) = L.SWITCH["at"], L.SWITCH["size"]
    bar = [(x - w / 2 + 2.6, y + h / 2 - 0.4), (x - w / 2 + 6.2, y - h / 2 + 0.4), (x + w / 2 - 3.6, y - h / 2 + 0.4), (x + w / 2 - 0.4, y + h / 2 - 0.4)]
    parts.append(plain(solid("switch", [[(a, b, z) for a, b in bar] for z in (-0.6, 1.6)], m["satin"]), m, "pale", "red"))
    return parts


def grip(side):
    """A grip's rings from its end up into the lobe, each an oval across the way it runs."""
    path, out = L.GRIPS, []
    for k, (x, y, z, wide, deep) in enumerate(path):
        (xa, ya, za, *_), (xb, yb, zb, *_) = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
        way = Vector((xb - xa, yb - ya, zb - za)).normalized()
        across = Vector((-way.y, way.x, 0.0)).normalized()
        out_ = across.cross(way)
        ring = [Vector((x, y, z)) + across * (wide * math.cos(a)) + out_ * (deep * math.sin(a)) for a in (2 * math.pi * j / 20 for j in range(20))]
        out.append([(side * p.x, p.y, p.z) for p in (ring if side > 0 else reversed(ring))])
    last = out[-1]
    middle = tuple(sum(p[i] for p in last) / len(last) for i in range(3))
    return out + [[(middle[0], middle[1] - 0.4, middle[2])] * len(last)]


def round_button(m, name, tone):
    r, high = L.BUTTON
    return finished(plain(lathe(name, [(r, -1.0), (r, high - 0.9), (r - 0.4, high - 0.3), (r - 1.2, high), (0.0, high)], m["red"], 24), m, tone, "red"), 50.0)


def cross(m, name):
    a, r, high = L.PADS["arm"], L.PADS["reach"], L.PADS["high"]
    plan = lambda d: [(a - d, a - d), (a - d, r - d), (-a + d, r - d), (-a + d, a - d), (-r + d, a - d), (-r + d, -a + d), (-a + d, -a + d), (-a + d, -r + d), (a - d, -r + d), (a - d, -a + d), (r - d, -a + d), (r - d, a - d)]  # noqa: E731
    part = plain(solid(name, rings(plan, ((0.0, -1.0), (0.0, high - 0.8), (0.8, high))), m["satin"]), m, "gloss")
    dimple = plain(lathe("dimple", [(2.0, high - 0.2), (1.8, high + 0.25), (0.0, high + 0.35)], m["satin"], 16), m, "gloss")
    return join([finished(part, 30.0), finished(dimple, 50.0)], name)


def place():
    """The face's frame to the stand's: standing on its grips' ends, leaning back, turned to the viewer."""
    (x, y), turn, lean = L.PAD_AT["at"], L.PAD_AT["turn"], L.PAD_AT["lean"]
    stand = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(90.0 - lean), 4, "X")
    low = min((stand @ Vector(p)).z for p in grip(1)[-1:][0] + grip(1)[-3])
    return Matrix.Translation((x, y, -low)) @ stand


def build(m):
    """The controller where it stands: its still part, the parts of it the clip moves {name: (object, place)}, the way out of its face, and
    where its cable leaves it and which way. Nothing is lit yet."""
    at = place()
    out = (at.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    still, parts, (x, y) = body(m), {}, L.PADS["at"]
    for part in still:
        part.data.transform(at)
    over = L.LOBE["over"]
    seats = dict(dpad_left=(cross(m, "dpad_left"), (-x, y)), dpad_right=(cross(m, "dpad_right"), (x, y)))
    for name, where in L.BUTTONS.items():
        seats[name] = (round_button(m, name, "red" if name in "ab" else "pale"), where)
    for name, (part, (a, b)) in seats.items():
        where = at @ Matrix.Translation((a, b, over - 0.4))
        part.data.transform(where)
        if name in MOVING:
            parts[name] = (part, where.to_translation())
        else:
            still.append(part)
    return join(still, "controller"), parts, out, at @ Vector((0.0, L.BLOCK["y"][0] - 1.0, -7.0)), (at.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
