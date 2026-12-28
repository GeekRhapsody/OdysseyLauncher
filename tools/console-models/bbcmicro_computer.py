"""The BBC Micro card's computer (bbcmicro.py builds the card): the Model B's case and its keys (bbcmicro_layout.py has the
measurements). Blender's Python.

The case is two mouldings that meet at a seam rising to the back: the lid, flat behind, sloping down to the front in front of its
crease, its edges round; and the lower half, leaning in to its underside. The keyboard's black plate lies in an opening in the
slope, the clear strip along its back. The keys stand on the plate, the front of each longer than its back, their tops hollowed
from side to side. The plate, the keys and the strip are printed as seen from above (bbcmicro_print.py), as are the seam and the
sockets on the case.
"""

import math

from mathutils import Matrix, Vector

import bbcmicro_layout as L
from amiga import paint, rounded, solid
from atari_st_computer import hollowed
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import box, prism_x
from relief import Sheet, inside, strip
from retro_pc_kit import grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
PANEL = (2 * L.OPENING["x"], L.OPENING["y"][1] - L.OPENING["y"][0])

# The slope's frame: x across, s up the slope from the front edge, h off it.
SLOPE = Matrix.Translation((0.0, 0.0, L.TOP - L.SLOPE * L.CREASE)) @ Matrix.Rotation(L.ANGLE, 4, "X")
PRESS = SLOPE.to_3x3() @ Vector((0.0, 0.0, -L.TRAVEL))     # a key's travel, in the model's frame


def tint(obj, mat, name, keep=None):
    """Gives a part a swatch's colour; keep(centre, normal), if given, says which of its faces."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, size, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn at size (w, h); place(co) gives where a corner stands in it,
    across from its left and down from its top. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, *size)

    def at(co):
        a, b = place(co)
        return uv(min(size[0], max(0.0, a)), min(size[1], max(0.0, b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def from_above(obj, mat, keep=lambda c, n: True):
    """Faces printed with the keyboard as seen from straight above."""
    return printed(obj, mat, "panel", PANEL, lambda co: (co.x + L.OPENING["x"], L.OPENING["y"][1] - co.y), keep)


# ---- The case --------------------------------------------------------------------------------------------------------

LEVELS = [26.0, 45.0, 64.0, 83.0, 102.0, 121.0, 140.0, 156.0, 172.0, 180.0, 188.0, 208.0, 228.0, 248.0, 268.0, 288.0, 308.0,
          326.0]                                # where the sides have a corner, along y: the crease, and enough between for the shade


def outline(inset=0.0):
    """The case seen from above, anticlockwise from its front's left corner, inset from its edge; the same points whatever the inset."""
    r, half = L.CORNER - inset, L.HALF - inset
    turn = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a0 + 18 * k)), cy + r * math.sin(math.radians(a0 + 18 * k)))  # noqa: E731
                               for k in range(6)]
    x, low, high = L.HALF - L.CORNER, L.CORNER, L.DEPTH - L.CORNER
    across = [-172.0 + 24.57 * k for k in range(15)]
    right = turn(x, low, -90) + [(half, y) for y in LEVELS] + turn(x, high, 0)
    return [(a, inset) for a in across] + right + [(-a, L.DEPTH - inset) for a in across] + [(-a, b) for a, b in reversed(right)]


def opening():
    """The keyboard's opening, anticlockwise."""
    half, (y0, y1) = L.OPENING["x"], L.OPENING["y"]
    row = [half * (2 * k / 15 - 1) for k in range(16)]
    side = [y0 + (y1 - y0) * k / 7 for k in range(1, 7)]
    return [(x, y0) for x in row] + [(half, y) for y in side] + [(x, y1) for x in reversed(row)] + [(-half, y) for y in reversed(side)]


def lid_top(mat):
    """The lid's top, one sheet with the opening left in it."""
    rim, hole, sheet = outline(L.EDGE[-1][0]), opening(), Sheet()
    height = lambda x, y: L.lid(y)  # noqa: E731
    sheet.line(rim, height, closed=True)
    sheet.line(hole, height, closed=True)
    for y in (172.0, 180.0, 188.0):
        sheet.line([(x, y) for x in sorted(x for x, b in rim if abs(b - y) < 1e-6)], height)
    keep = lambda x, y: inside(rim, x, y) and not inside(hole, x, y)  # noqa: E731
    sheet.fill(keep, height, 24.0)
    return sheet.build("top", keep, mat)


def case(mat):
    """The case's solids, tinted and printed."""
    lean = [L.DRAFT * L.seam(y) / L.SEAM[2] for _, y in outline()]
    foot = [(x + (a - x) / L.DRAFT * d, y + (b - y) / L.DRAFT * d) for (x, y), (a, b), d in zip(outline(), outline(L.DRAFT), lean)]
    levels = [[(x, y, 0.0) for x, y in foot], [(x, y, L.seam(y)) for x, y in outline()]]
    round_edge = [[(x, y, L.lid(y0) - drop) for (x, y), (_, y0) in zip(outline(inset), outline(L.EDGE[-1][0]))] for inset, drop in L.EDGE]
    middle = [(x, y, (a + b) / 2) for (x, y, a), (_, _, b) in zip(levels[1], round_edge[0])]
    walls = strip("walls", levels + [middle] + round_edge, mat, closed=True)
    base = solid("base", [[(x, y, z) for x, y in foot] for z in (-0.2, 0.0)], mat)
    top = lid_top(mat)
    for part in (walls, base, top):
        tint(part, mat, "case")
    tint(base, mat, "under")
    tint(walls, mat, "front", lambda c, n: n.y < -0.5)
    printed(walls, mat, "side", (L.DEPTH, L.TOP), lambda co: (co.y, L.TOP - co.z), lambda c, n: abs(n.x) > 0.6)
    printed(walls, mat, "back", (2 * L.HALF, L.TOP), lambda co: (L.HALF - co.x, L.TOP - co.z), lambda c, n: n.y > 0.6)
    feet = [tint(box("foot", x - 9.0, x + 9.0, y - 9.0, y + 9.0, -L.FEET, 0.0, mat), mat, "foot") for x in (-176.0, 176.0) for y in (30.0, 312.0)]
    return [smoothed(part, 40.0) for part in (walls, top)] + [base] + feet


def plate(mat):
    """The black plate with its walls, and the clear strip on it."""
    half, (y0, y1) = L.OPENING["x"], L.OPENING["y"]
    deep = L.PLATE / math.cos(L.ANGLE)
    floor = prism_x("plate", [(y0, L.lid(y0) - deep - 1.0), (y1, L.lid(y1) - deep - 1.0), (y1, L.lid(y1) - deep), (y0, L.lid(y0) - deep)],
                    -half, half, mat)
    from_above(grid(floor, 23.0, "xy"), mat)
    hole = opening()
    wall = tint(strip("wall", [[(x, y, L.lid(y)) for x, y in hole], [(x, y, L.lid(y) - deep) for x, y in hole]], mat, closed=True), mat, "under")
    s, up = L.STRIP, L.STRIP["proud"]
    (a, b), half = s["y"], half - 0.15
    clear = prism_x("strip", [(a, L.lid(a) - deep), (b, L.lid(b) - deep), (b, L.lid(b) + up), (a, L.lid(a) + up)], -half, half, mat)
    tint(grid(clear, 23.0, "x"), mat, "strip_front")
    from_above(clear, mat, lambda c, n: n.z > 0.7)
    return [floor, wall, clear]


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat):
    """A key: its foot on the plate, its sides leaning in to its top, whose corners are round."""
    k, (x0, x1, s0, s1) = L.KEY, L.foot(key)
    low, high = -L.PLATE, k["rise"]

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the foot to the top, with a corner in the middle of its front and its back."""
        a, b = x0 + k["side"] * t + inset, x1 - k["side"] * t - inset
        front, rear = s0 + k["front"] * t + inset, s1 - k["back"] * t - inset
        points = rounded((a + b) / 2, (front + rear) / 2, b - a, rear - front, 0.6 + (k["r"] - 0.6) * t, 2)
        points = points[:3] + [((a + b) / 2, rear)] + points[3:9] + [((a + b) / 2, front)] + points[9:]
        return [(x, s, low + (high - low) * t + up) for x, s in points]
    cap = solid("key_" + key.name, [ring(0.0), ring(0.94), ring(1.0, 0.5, 0.0)], mat)
    return hollowed(cap, k["hollow"] if key.w < 1.2 else 0.0)


def keys(mat, pressed):
    """The keys on their plate: the ones the clip presses apart, by name."""
    static, moving = [], {}
    for key in L.keyboard():
        cap = key_solid(key, mat)
        cap.data.transform(SLOPE)
        smoothed(from_above(cap, mat), 38.0)
        if key.name in pressed:
            moving[key.name] = cap
        else:
            static.append(cap)
    return static, moving
