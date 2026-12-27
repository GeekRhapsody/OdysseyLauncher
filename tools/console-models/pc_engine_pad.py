"""The PC Engine's pad (PI-PD001), for the PC Engine's card and any whose pad has its shell (supergrafx.py). Blender's Python;
its measurements are pc_engine_pad_layout.py's, its face's printing pc_engine_pad_print.py's.

shell() is what never moves, parts() what does: the D-pad (a cross on a round disc), II, I and RUN, each about where it rests.
Both are in the pad's own frame, lying on the table; stand() puts it on a card, and cable() runs its cable to a plug. A card gives
the material, the face's uv (across from VIEW's left, down from its back) and tint(obj, mat, tone), which colours a part from the
card's swatches: `shell`, `hem` (the gap between its halves), `well`, `button`, `cross`, `pill`, `cable`.
"""

import math

from mathutils import Matrix, Vector

import pc_engine_pad_layout as L
from amiga import paint, solid
from card import curve, smoothed
from mega_drive_cartridge import bevel
from nes_kit import CutSheet, well
from relief import inside, strip

SINK = 2.6                                         # how deep its wells are


def printed(obj, mat, uv, faces=lambda c, n, name: True):
    """Maps an object's faces onto the face's print, from above."""
    paint(obj, mat, lambda co: uv(co.x - L.VIEW[0], L.VIEW[3] - co.y), faces)
    return obj


def ring(z, inset):
    return [(x, y, z) for x, y in L.outline(inset)]


def shell(mat, uv, tint):
    """The two halves, the gap between them, the wells, SELECT and the cable's hump."""
    under = strip("pad_under", [ring(*row) for row in L.UNDER], mat, closed=True)
    gap = strip("pad_gap", [ring(L.UNDER[-1][0], 0.0), ring(L.UNDER[-1][0], 0.7), ring(L.EDGE[0][0], 0.7), ring(*L.EDGE[0])], mat,
                closed=True)
    parts = [tint(smoothed(under, 50.0), mat, "shell"), tint(gap, mat, "hem")]
    parts.append(printed(strip("pad_edge", [ring(*row) for row in L.EDGE], mat, closed=True), mat, uv,
                         lambda c, n, name: c.z > L.EDGE[1][0]))
    tint_low(parts[-1], mat, tint)
    outer = L.outline(L.EDGE[-1][1])
    wells = [(L.round_(L.DPAD["at"], L.DPAD["well"], 36), "well"), *((L.round_(L.BUTTONS[n], L.BUTTONS["well"], 22), "well") for n in ("ii", "i")),
             *((L.pill(L.PILLS["well"], L.PILLS[n]), "well") for n in ("select", "run"))]
    sheet = CutSheet()
    sheet.cut([(line, True) for line in [outer] + [w for w, _ in wells]], lambda x, y: L.TOP)
    keep = lambda x, y: inside(outer, x, y) and not any(inside(w, x, y) for w, _ in wells)  # noqa: E731
    sheet.fill(keep, lambda x, y: L.TOP, 11.0, clear=0.5)
    parts.append(printed(sheet.build("pad_face", keep, mat), mat, uv))
    for line, tone in wells:
        parts += well(line, lambda u, v, h: (u, v, L.TOP + h), SINK, mat, tone, tone, tint=tint)
    hump = solid("pad_hump", [[(x, y, z) for x, y in L.hump()] for z in (L.HUMP["low"], L.HUMP["top"])], mat)
    bevel(hump, 1.7, segments=3, angle=40)
    parts.append(tint(smoothed(hump, 50.0), mat, "shell"))
    printed(hump, mat, uv, lambda c, n, name: n.z > 0.99)
    parts.append(pressed("select", L.pill(L.PILLS["size"]), 1.3, 0.8, mat, tint, "pill", L.PILLS["select"]))
    return parts


def tint_low(edge, mat, tint):
    """The upright part of the upper half: plain, as seen from above its print would smear down it."""
    low = {p.index for p in edge.data.polygons if p.center.z <= L.EDGE[1][0]}
    uvs = edge.data.uv_layers.active.data
    keep = {i: tuple(uvs[i].uv) for p in edge.data.polygons if p.index not in low for i in p.loop_indices}
    tint(edge, mat, "shell")
    uvs = edge.data.uv_layers.active.data
    for i, value in keep.items():
        uvs[i].uv = value
    smoothed(edge, 50.0)


def pressed(name, outline, out, r, mat, tint, tone, at=None):
    """A button: out of the face by `out`, its rim rounded by r; about its middle, or stood at a place."""
    part = solid(name, [[(x, y, z) for x, y in outline] for z in (-1.3, out)], mat)
    bevel(part, r, segments=2, angle=50)
    if at:
        part.data.transform(Matrix.Translation((*at, L.TOP)))
    return tint(smoothed(part, 40.0), mat, tone)


def cross(mat, tint):
    """The D-pad: a cross, a dimple in its middle, on a dished disc."""
    d = L.DPAD
    disc = solid("dpad", [[(x, y, z) for x, y in L.round_((0.0, 0.0), r, 28)] for z, r in
                          ((-1.2, d["disc"]), (0.1, d["disc"]), (0.5, d["disc"] - 0.7), (-0.4, 6.0))], mat)
    a, b = d["half"], d["reach"]
    plan = [(a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a), (-b, a), (-b, -a), (-a, -a), (-a, -b)]
    arms = solid("arms", [[(x, y, z) for x, y in plan] for z in (-0.6, 2.3)], mat)
    bevel(arms, 0.8, segments=2, angle=50)
    dimple = solid("dimple", [[(x, y, z) for x, y in L.round_((0.0, 0.0), r, 16)] for z, r in ((2.32, d["dimple"]), (2.34, d["dimple"] - 0.5))], mat)
    return [tint(smoothed(disc, 40.0), mat, "cross"), tint(smoothed(arms, 40.0), mat, "cross"), tint(dimple, mat, "dimple")]


def parts(mat, tint, join):
    """{name: (object, its place on the pad)}: dpad, ii, i, run."""
    out = {"dpad": (join(cross(mat, tint), "dpad"), Vector((*L.DPAD["at"], L.TOP)))}
    for name in ("ii", "i"):
        out[name] = (pressed(name, L.round_((0.0, 0.0), L.BUTTONS["r"], 22), 1.9, 0.7, mat, tint, "button"), Vector((*L.BUTTONS[name], L.TOP)))
    out["run"] = (pressed("run", L.pill(L.PILLS["size"]), 1.3, 0.8, mat, tint, "pill"), Vector((*L.PILLS["run"], L.TOP)))
    return out


def stand(at, turn):
    """The pad's frame on a card: its middle at (x, y), turned by degrees about the vertical."""
    return Matrix.Translation((*at, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def cable(frame, path, mat, tint, sides=10):
    """The cable, from the hump's back through path's points (the card's frame) to a plug's end."""
    start = Vector((0.0, L.HUMP["y"][1] - 1.0, L.CABLE["z"]))
    line = [Vector(p) for p in curve([frame @ start, frame @ (start + Vector((0.0, 6.0, -0.5)))] + [Vector(p) for p in path], 6)]
    rings, normal = [], Vector((0.0, 0.31, 0.95))
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * L.CABLE["r"])
                      for a in [2 * math.pi * j / sides for j in range(sides)]])
    return tint(smoothed(strip("cable", rings, mat, closed=True), 70.0), mat, "cable")
