"""The CX40, Atari's joystick, for the cards it stands on: the 2600's (atari_2600.py), the Atari 800's (atari800.py) and the XE
Game System's (xegs.py). Blender's Python.

Built from cx40_layout.py, about the middle of its base: the lid with its rounded edge over the base's seam and step, the glossy
bezel sunk in it (its marks printed: cx40_print.py), the button in its round end, and, down in the ring, the rubber boot, three
rings of it, with the six-sided stick standing out of the last. The stick leans about a point near its foot, and the boot's
inner rings go with it, the middle one a little over half as far, so its rubber gives as the real one's does (lean()).

build() returns the base and the moving parts, coloured by the card's own tint(object, tone): shell (the base), bezel, rubber,
button, well (the hollow round the boot), dark (gaps and holes). lead() is its cord, from its far side to the plug at the end of it (plugs.cx40).
"""

import math

from mathutils import Matrix, Vector

import cx40_layout as S
import plugs
from amiga import paint, solid
from card import curve, smoothed
from clip import Pose
from mega_drive_cartridge import join
from nes_kit import CutSheet
from relief import inside, lathe, strip


def flat(name, outline, holes, z, mat, step=9.0):
    """A level sheet at z, holes cut in it."""
    sheet = CutSheet()
    keep = lambda x, y: inside(outline, x, y) and not any(inside(h, x, y) for h in holes)  # noqa: E731
    sheet.cut([(outline, True)] + [(h, True) for h in holes], lambda x, y: z)
    sheet.fill(keep, lambda x, y: z, step)
    return sheet.build(name, keep, mat)


def rows(name, rings, mat):
    """A wall through closed outlines, each (outline, z), bottom first."""
    return strip(name, [[(x, y, z) for x, y in ring] for ring, z in rings], mat, closed=True)


def base(mat, tint, uv):
    """The base, its lid and the bezel."""
    b, r = S.BASE, S.RING
    at = lambda z, inset=0.0: (S.base_outline(inset, tuple(h + (f - h) * (b["seam"] - z) / b["seam"] for h, f in zip(b["half"], b["foot"]))), z)  # noqa: E731
    body = [at(0.0, b["round"]), at(b["round"] * 0.3, b["round"] * 0.3), at(b["round"]), at(b["step"] - 1.2, b["under"] - 0.8), at(b["step"]),
            at(b["seam"] - 0.4)]
    lid = [(S.base_outline(0.15), b["seam"]), (S.base_outline(), b["seam"] + 0.4), (S.base_outline(), b["side"] - 0.4),
           (S.base_outline(0.3), b["side"]), (S.base_outline(b["bevel"]), b["top"])]
    seam = [(S.base_outline(), b["seam"] - 0.4), (S.base_outline(0.7), b["seam"] - 0.4), (S.base_outline(0.7), b["seam"]), (S.base_outline(0.15), b["seam"])]
    edge, channel = S.bezel_outline(), S.circle(r["at"], r["channel"])
    hole, low = S.circle(S.BUTTON["at"], S.BUTTON["hole"], 28), b["top"] - r["sunk"]
    parts = [tint(smoothed(o, 40.0), "shell") for o in (rows("base", body, mat), rows("lid", lid, mat), flat("lid", S.base_outline(b["bevel"]), [edge], b["top"], mat))]
    parts.append(tint(rows("seam", seam, mat), "dark"))
    parts.append(tint(rows("sunk", [(edge[::-1], low), (edge[::-1], b["top"])], mat), "shell"))
    bezel = smoothed(flat("bezel", edge, [channel, hole], low, mat))
    paint(bezel, mat, lambda co: uv(co.x - S.VIEW[0], S.VIEW[3] - co.y), lambda c, n, kind: True)
    parts.append(bezel)
    parts.append(tint(rows("channel", [(channel[::-1], r["floor"]), (channel[::-1], low)], mat), "well"))
    parts.append(tint(flat("floor", channel, [S.circle(r["at"], 20.0, 24)], r["floor"], mat), "well"))
    parts.append(tint(rows("hole", [(hole[::-1], low - 4.0), (hole[::-1], low)], mat), "dark"))
    parts.append(tint(flat("hole", hole, [], low - 4.0, mat), "dark"))
    return parts


def stick(mat):
    """The stick, about the ring's middle: six-sided, its corners rounded, wider at its foot, its end dished round a small stud."""
    def ring(r, z):
        out = []
        for k in range(6):
            for off in (-6.0, 6.0):
                a = math.radians(S.STICK["turn"] + 60 * k + off)
                out.append((r * 0.985 * math.cos(a), r * 0.985 * math.sin(a), z))
        return out
    (z0, r0), (z1, r1), cap, high = S.STICK["foot"], S.STICK["top"], S.STICK["cap"], S.STICK["high"]
    return solid("stick", [ring(r0, z0), ring(r1, z1), ring(cap, high), ring(cap * 0.45, high - 0.7), ring(1.4, high - 0.8), ring(1.2, high - 0.3)], mat)


def moving(mat, tint):
    """The parts that move, {name: (object, where it moves from)}: the stick with the boot's inmost ring, its middle ring, the button."""
    x, y = S.RING["at"]
    rubber = {name: smoothed(lathe(name, points, mat, 40), 60.0) for name, points in S.BOOT.items()}
    lift = Matrix.Translation((0.0, 0.0, -S.PIVOT))
    shaft = join([tint(rubber["shaft"], "rubber"), tint(smoothed(stick(mat), 25.0), "rubber")], "shaft")
    for obj in (shaft, rubber["bellows"]):
        obj.data.transform(lift)
    b = S.BUTTON
    fire = smoothed(lathe("fire", [(b["r"], -4.6), (b["r"], -0.7), (b["r"] - 0.2, -0.2), (b["r"] - 0.8, 0.0), (b["r"] - 1.6, -0.25),
                                   (b["r"] * 0.5, -b["dish"]), (0.0, -b["dish"])], mat, 28), 50.0)
    still = tint(rubber["boot"], "rubber")
    still.data.transform(Matrix.Translation((x, y, 0.0)))
    pivot = Vector((x, y, S.PIVOT))
    return still, {"shaft": (shaft, pivot), "bellows": (tint(rubber["bellows"], "rubber"), pivot),
                   "fire": (tint(fire, "button"), Vector((*b["at"], b["top"])))}


def build(mat, tint, uv, place):
    """The joystick where place (a matrix) stands it: its still parts, as one object, and the moving ones, their meshes turned with it.
    uv(a, b) maps its bezel's print."""
    still, parts = moving(mat, tint)
    whole = join(base(mat, tint, uv) + [still], "joystick")
    whole.data.transform(place)
    out = {}
    for name, (obj, where) in parts.items():
        obj.data.transform(place.to_3x3().to_4x4())
        out[name] = (obj, place @ where)
    return whole, out


def lean(pitch, roll, press):
    """The parts' poses: the stick leaning (degrees; pitch towards the player, roll to the right), the button pressed 0 to 1."""
    return {"shaft": Pose(pitch=pitch, roll=roll), "bellows": Pose(pitch=pitch * 0.6, roll=roll * 0.6), "fire": Pose(z=-S.BUTTON["press"] * press)}


def lead(mat, tint, place, port, out, path):
    """The cord from the joystick, along path, to its plug standing on port, out its face's direction: path(start, end) gives the
    points between where the cord leaves the joystick and where it leaves the plug."""
    x, z = S.CORD["at"]
    start, away = place @ Vector((x, S.BASE["half"][1] - 1.0, z)), place.to_3x3() @ Vector((0.0, 1.0, 0.0))
    paint_ = lambda o: tint(o, "rubber")  # noqa: E731
    plug, end, way = plugs.place(*plugs.cx40(paint_), mat, port, out)
    points = [start, start + away * 5.0] + path(start, end) + [end + way * 2.5, end - way * 2.0]
    line, rings, normal = [Vector(p) for p in curve(points, 5)], [], Vector((0.0, 0.0, 1.0))
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * S.CORD["r"]) for a in [2 * math.pi * j / 8 for j in range(8)]])
    return [paint_(smoothed(strip("cord", rings, mat, closed=True), 60.0))] + [smoothed(o, 32.0) for o in plug]
