"""The Apple II card's computer (apple2.py builds the card): the Apple IIe and its keys (apple2_layout.py has the
measurements). Blender's Python.

The case is one moulding with rounded corners, its top edges slanting off: the deck with the keyboard, the channel behind
it, the lid's slope up to the flat top; its front undercut down to the metal base. The keys stand in their well, each row's
tops leaning its own way and hollowed from side to side, with the UK legends, the power light's window among them. The
vents, the lid's joints, the shallow panels, the badge and the sockets are printed (apple2_print.py): cut ones would break
into dots in the grid.
"""

import math

from mathutils import Matrix, Vector

import apple2_layout as L
from amiga import paint, rounded, solid
from atari_st_computer import hollowed
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, box
from relief import Sheet, inside, strip
from retro_pc_kit import grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
WIDE = 2 * L.HALF[1]

# The deck's frame: x across, s up the slope, h off it.
DECK = Matrix.Translation((0.0, 0.0, L.DECK)) @ Matrix.Rotation(L.SLOPE, 4, "X")
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -3.0))           # a key's travel, in the model's frame


def tint(obj, mat, name, keep=None):
    """Gives a part a swatch's colour; keep(centre, normal), if given, says which of its faces."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co) gives where a
    corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


# ---- The case --------------------------------------------------------------------------------------------------------

LEVELS = [30.0, 48.0, 63.2, 80.0, 98.0, 116.0, L.CREST, L.VALLEY[0], L.VALLEY[1], L.STEP, 190.0, 214.0, L.FOLD, L.TOP_BACK, 275.0, 300.0,
          325.0, 350.0, 375.0, 400.0, 425.0]           # where the sides have a corner, along y: every crease, and enough between for the shade


def outline(inset=0.0):
    """The case seen from above, anticlockwise from its front's right corner, inset from its edge; the same points whatever the inset."""
    half = lambda y: L.HALF[0] + (L.HALF[1] - L.HALF[0]) * y / L.DEPTH - inset  # noqa: E731
    front, rear = (r - inset for r in L.CORNERS)
    turn = lambda cx, cy, r, a0: [(cx + r * math.cos(math.radians(a0 + 15 * k)), cy + r * math.sin(math.radians(a0 + 15 * k)))  # noqa: E731
                                  for k in range(7)]
    across = [-150.0 + 25.0 * k for k in range(13)]
    low, high = front + inset, L.DEPTH - rear - inset
    right = turn(half(0.0) - front, low, front, -90)
    right += [(half(y), y) for y in LEVELS] + turn(half(L.DEPTH) - rear, high, rear, 0)
    left = [(-x, y) for x, y in reversed(right)]
    return [(x, inset) for x in across] + right + [(-x, L.DEPTH - inset) for x in across] + left


def holes():
    """The keyboard's well and Reset's, each its outline seen from above, anticlockwise, and how deep it is."""
    level = lambda s: s * math.cos(L.SLOPE)  # noqa: E731
    out = []
    for (x0, x1), (s0, s1), deep in ((L.WELL["x"], L.WELL["s"], L.WELL["deep"]), (L.RESET["well"][:2], L.RESET["well"][2:], L.RESET["deep"])):
        n = max(1, round((x1 - x0) / 24.0))
        row = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
        y0, y1 = level(s0), level(s1)
        out.append(([(x, y0) for x in row] + [(x, y1) for x in reversed(row)], deep))
    return out


def lid_top(mat):
    """The case's top, as one sheet with its creases, the wells left open; and the wells' walls and floors."""
    rim, wells, sheet = outline(L.CHAMFER[0]), holes(), Sheet()
    height = lambda x, y: L.top_z(y)  # noqa: E731
    sheet.line(rim, height, closed=True)
    for y in (L.CREST, L.VALLEY[0], L.VALLEY[1], L.STEP, L.FOLD, L.TOP_BACK):
        ends = sorted(x for x, b in rim if abs(b - y) < 1e-6)
        sheet.line([(x, y) for x in ends], height)
    for hole, _ in wells:
        sheet.line(hole, height, closed=True)
    open_ = lambda x, y: inside(rim, x, y) and not any(inside(hole, x, y) for hole, _ in wells)  # noqa: E731
    sheet.fill(open_, height, 24.0)
    parts = [sheet.build("top", open_, mat)]
    for hole, deep in wells:
        rows = [[(x, y, L.top_z(y) - d) for x, y in hole] for d in (0.0, deep)]
        parts.append(tint(strip("well", rows, mat, closed=True), mat, "well" if deep > 6.0 else "case"))
        xs, ys = [x for x, _ in hole], [y for _, y in hole]
        corners = [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))]
        floor = solid("floor", [[(x, y, L.top_z(y) - deep - d) for x, y in corners] for d in (0.4, 0.0)], mat)
        parts.append(tint(grid(floor, 24.0, "xy"), mat, "well" if deep > 6.0 else "case"))
    return parts


def walls(mat):
    """The case's walls and the slant round its top, and the metal base under it."""
    edge, rim = outline(), outline(L.CHAMFER[0])
    levels = lambda t: [(x, y, L.foot_z(y) + t * (L.top_z(y) - L.CHAMFER[1] - L.foot_z(y))) for x, y in edge]  # noqa: E731
    side = strip("walls", [levels(t) for t in (0.0, 0.34, 0.68, 1.0)], mat, closed=True)
    slant = strip("slant", [levels(1.0), [(x, y, L.top_z(y)) for x, y in rim]], mat, closed=True)
    under, sheet = outline(1.6), Sheet()
    low = lambda x, y: L.foot_z(y) - L.PLATE  # noqa: E731
    sheet.line(under, low, closed=True)
    back = L.UNDERCUT[0]
    sheet.line([(x, back) for x in sorted(x for x, y in under if abs(y - back) < 1e-6)], low)
    keep = lambda x, y: inside(under, x, y)  # noqa: E731
    sheet.fill(keep, low, 45.0)
    base = sheet.build("base", keep, mat, flip=True)
    lip = strip("lip", [[(x, y, L.foot_z(y) - L.PLATE) for x, y in under], [(x, y, L.foot_z(y)) for x, y in edge]], mat, closed=True)
    feet = [box("foot", x - 9.0, x + 9.0, y - 9.0, y + 9.0, 0.0, 7.0, mat) for x in (-158.0, 158.0) for y in (92.0, 432.0)]
    for part in [base, lip]:
        tint(part, mat, "base")
    for foot in feet:
        tint(foot, mat, "black")
    return [side, slant], [base, lip] + feet


def case(mat):
    """The case's solids, tinted and printed; and the wells' apart, whose shade is lighter."""
    top, *wells = lid_top(mat)
    shell, under = walls(mat)
    for part in [top] + shell:
        tint(part, mat, "case")
        tint(part, mat, "front", lambda c, n: n.y < -0.5 and n.z < 0.6)
        printed(part, mat, "top", -WIDE / 2, L.TOP_BACK, WIDE, L.TOP_BACK, lambda co: (co.x, co.y),
                lambda c, n: n.z > 0.35 and c.y < L.TOP_BACK and abs(n.x) < 0.5)
        printed(part, mat, "lid", -WIDE / 2, L.DEPTH, WIDE, L.DEPTH - L.TOP_BACK, lambda co: (co.x, co.y),
                lambda c, n: n.z > 0.35 and c.y > L.TOP_BACK and abs(n.x) < 0.5)
        printed(part, mat, "side", 0.0, L.HEIGHT, L.DEPTH, L.HEIGHT, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.5)
        printed(part, mat, "back", -WIDE / 2, L.HEIGHT, WIDE, L.HEIGHT, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.5 and c.y > 440.0)
    return [smoothed(part, 24.0) for part in [top] + shell] + under, wells


# ---- The keys --------------------------------------------------------------------------------------------------------

def key_solid(key, mat):
    """A key: its foot in the well, its sides leaning in to its top, whose corners are round; hollowed from side to side, but for the
    long ones."""
    x0, x1, foot = key.x + 0.5, key.x + key.w * L.U - 0.5, L.FEET[key.row]
    (sf, hf), (sb, hb) = L.TOPS[key.row]
    s1, lean = foot + L.U - 1.0, L.SIDE - 0.5

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the foot to the top, with a corner in the middle of its front and its back."""
        a, b = x0 + lean * t + inset, x1 - lean * t - inset
        front, back = foot + sf * t + inset, s1 + (foot + sb - s1) * t - inset
        level = lambda s: -L.SKIRT + (hf + (hb - hf) * (s - foot - sf) / (sb - sf) + L.SKIRT) * t + up  # noqa: E731
        points = rounded((a + b) / 2, (front + back) / 2, b - a, back - front, 0.9 + 1.1 * t, 2)
        points = points[:3] + [((a + b) / 2, back)] + points[3:9] + [((a + b) / 2, front)] + points[9:]
        return [(x, s, level(s)) for x, s in points]
    rings = [ring(0.0), ring(0.95), ring(1.0, 0.7, 0.1)]
    return hollowed(solid("key_" + key.name, rings, mat), {1.0: 0.9, 1.25: 0.7, 1.5: 0.6}.get(key.w, 0.0))


def return_solid(mat):
    """Return: an L over two rows, its top one plane."""
    a, b, c = (L.MAIN + u * L.U for u in L.RETURN)
    s0, s1, s2 = L.FEET[3], L.FEET[2], L.FEET[2] + L.U - 1.0
    (sf, hf), (sb, hb) = L.TOPS[3][0], L.TOPS[2][1]
    front, rear, low = s0 + sf, s1 + sb, -L.SKIRT

    def ring(t, inset=0.0, up=0.0):
        d = 0.5 + (L.SIDE - 0.5) * t + inset
        f, k, r = s0 + sf * t + inset, s1 - 1.0 + (sf + 1.0) * t + inset, s2 + (rear - s2) * t - inset
        points = [(b + d, f), (c - d, f), (c - d, r), (a + d, r), (a + d, k), (b + d, k)]
        return [(x, s, low + (hf + (hb - hf) * (s - front) / (rear - front) - low) * t + up) for x, s in points]
    return solid("key_return", [ring(0.0), ring(0.95), ring(1.0, 0.7, 0.1)], mat)


def window(mat):
    """The power light's window: a pale frame with a lens in it."""
    x0, x1, s0 = L.LIGHT.x + 0.4, L.LIGHT.x + L.U - 0.4, L.FEET[5] - 0.2
    frame = box("window", x0, x1, s0, s0 + L.U - 1.4, -L.SKIRT, 4.2, mat)
    bevel(frame, 0.8, segments=2)
    return tint(frame, mat, "case")


def keys(mat, pressed):
    """The keys in their wells: the ones the clip presses apart, by name."""
    static, moving = [], {}
    for name, cap in [(key.name, key_solid(key, mat)) for key in L.keyboard()] + [("return", return_solid(mat)), ("reset", reset(mat)),
                                                                                  ("light", window(mat))]:
        if name != "light":
            tint(cap, mat, "space_side" if name == "space" else "key_side")
        cap.data.transform(DECK)
        printed(cap, mat, "top", -WIDE / 2, L.TOP_BACK, WIDE, L.TOP_BACK, lambda co: (co.x, co.y), lambda c, n: n.z > 0.86)
        smoothed(cap, 38.0)
        if name in pressed:
            moving[name] = cap
        else:
            static.append(cap)
    return static, moving


def reset(mat):
    """Reset: a low, flat key in a well of its own."""
    (x0, x1), (s0, s1) = L.RESET["x"], L.RESET["s"]
    ring = lambda d, h: [(x, s, h) for x, s in rounded((x0 + x1) / 2, (s0 + s1) / 2, x1 - x0 - 2 * d, s1 - s0 - 2 * d, 1.2, 2)]  # noqa: E731
    return solid("key_reset", [ring(0.0, 3.4 - L.RESET["deep"]), ring(0.9, 3.0), ring(1.6, 3.3)], mat)
