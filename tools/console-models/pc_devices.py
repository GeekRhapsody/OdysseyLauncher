"""The IBM PC card's display, keyboard, cord and disk (pc.py builds the card), each at its place; pc_layout.py has the measurements.
Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import pc_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from mega_drive_cartridge import bevel, boolean, box, join, prism_x
from relief import lathe
from retro_pc_kit import barrel, grid, tube

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, bounds, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region that shows bounds (across from, to, up from, to); place(co)
    gives where a corner stands in it."""
    a0, a1, b0, b1 = bounds
    uv = ATLAS.uv(region, a1 - a0, b1 - b0)

    def at(co):
        a, b = place(co)
        return uv(min(a1 - 0.3, max(a0 + 0.3, a)) - a0, b1 - min(b1 - 0.3, max(b0 + 0.3, b)))
    paint(obj, mat, at, lambda c, n, kind: keep(c, n))
    return obj


def dome(name, mat, x, y, z, r, out):
    """A light's lens on a front at y, facing the viewer."""
    rings = [[(x + q * math.cos(2 * math.pi * k / 12), y - t, z + q * math.sin(2 * math.pi * k / 12)) for k in range(12)]
             for q, t in ((r, -0.3), (r, out * 0.4), (r * 0.6, out))]
    return smoothed(solid(name, rings[::-1], mat), 60.0)


# ---- The display -----------------------------------------------------------------------------------------------------

def inset(r, t):
    """How far a rounded edge of radius r is drawn in, t behind the face it starts from."""
    return 0.0 if t >= r else r - math.sqrt(r * r - (r - t) ** 2)


def display(mat, video):
    """The display's parts at its place, and its glass. Its own millimetres until the last step."""
    d = L.DISPLAY
    wide, high, deep = d["wide"], d["high"], d["deep"]
    middle = wide / 2

    def section(half, z0, z1, y, lean=0.0):
        return [(x, y + lean * z, z) for x, z in rounded(middle, (z0 + z1) / 2, 2 * half, z1 - z0, 4.0, 3)]
    rings = [section(middle - inset(d["side_r"], t), inset(d["foot_r"], t), high - inset(d["top_r"], t), t, d["lean"])
             for t in (0.0, 1.5, 5.0, 11.0, 19.0, 29.0)]
    rings.append(section(middle, 0.0, high, d["seam"], d["lean"]))
    for t in (32.0, 20.0, 11.0, 5.0, 1.5, 0.0):
        s = 1 - t / (deep - d["seam"])
        rings.append(section(middle - d["taper"] * s - inset(12.0, t), inset(26.0, t), high - d["drop"] * s - inset(32.0, t), deep - t))
    case = solid("display", rings, mat)
    x0, x1, z0, z1, r = L.OPENING
    leaned = lambda outline, t: [(x, t + d["lean"] * z, z) for x, z in outline]  # noqa: E731
    hole = rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, r, 4)
    boolean(case, solid("opening", [leaned(hole, t) for t in (-20.0, L.PANEL["back"])], mat))
    tb = L.TUBE
    mouth, rim = barrel(*tb["mouth"], 8.0, 0.0), barrel(*tb["glass"], tb["r"], tb["swell"])
    boolean(case, solid("funnel", [leaned(mouth, L.PANEL["back"] - 0.5), leaned(rim, tb["back"]), leaned(rim, tb["back"] + 9.0)], mat))
    grid(case, 60.0, "yz")
    behind = lambda c: c.y - d["lean"] * c.z  # noqa: E731
    within = lambda c: x0 - 0.2 < c.x < x1 + 0.2 and z0 - 0.2 < c.z < z1 + 0.2 and 0.05 < behind(c) < tb["back"] + 10.0  # noqa: E731
    tint(case, mat, "display_side")
    tint(case, mat, "display_top", lambda c, n: n.z > 0.55)
    tint(case, mat, "brow", lambda c, n: n.y < -0.3 and not within(c))
    tint(case, mat, "display", lambda c, n: n.y < -0.85 and not within(c))
    printed(case, mat, "display_top", L.DISPLAY_TOP_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.95 and c.y > d["seam"] + 45.0)
    printed(case, mat, "display_side", L.DISPLAY_SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.9 and not within(c))
    printed(case, mat, "display_back", L.DISPLAY_BOX, lambda co: (wide - co.x, co.z), lambda c, n: n.y > 0.9)
    tint(case, mat, "surround", lambda c, n: within(c))
    printed(case, mat, "display", L.DISPLAY_BOX, lambda co: (co.x, co.z), lambda c, n: within(c) and behind(c) > L.PANEL["back"] - 0.2)
    tint(case, mat, "tube", lambda c, n: within(c) and behind(c) > tb["back"] + 0.2)
    gx, gz, w, h = tb["glass"]
    glass = curved("glass", w + 9.0, h + 9.0, tb["bulge"], lambda a, b: (a, 1 - b), video, 12, 10)
    glass.data.transform(Matrix.Translation((gx, tb["back"] + 8.5 + d["lean"] * gz, gz)) @ Matrix.Rotation(-math.atan(d["lean"]), 4, "X"))
    parts = [smoothed(case, 32.0)]
    k = L.KNOBS
    for z, name in zip(k["z"], ("contrast", "brightness")):
        ring = lambda t, r, z=z: [(k["x"] + r * math.cos(2 * math.pi * i / 20), t + d["lean"] * z, z + r * math.sin(2 * math.pi * i / 20))  # noqa: E731
                                  for i in range(20)]
        knob = tint(solid("knob", [ring(-k["out"], k["r"] - 0.8), ring(-k["out"] + 0.8, k["r"]), ring(L.PANEL["back"] + 0.5, k["r"])], mat), mat, "cap")
        printed(knob, mat, name, L.KNOB_BOX, lambda co, z=z: (co.x - k["x"], co.z - z), lambda c, n: n.y < -0.9)
        parts.append(smoothed(knob, 40.0))
    lift = d["at"][2] - L.UNIT["high"]
    for x in (68.0, wide - 68.0):
        for y in (62.0, 280.0):
            foot = lathe("foot", [(9.0, -lift - 0.2), (11.0, 2.0)], mat, 14)
            foot.data.transform(Matrix.Translation((x, y, 0.0)))
            parts.append(smoothed(tint(foot, mat, "display_side"), 40.0))
    for part in parts + [glass]:
        part.data.transform(Matrix.Translation(d["at"]))
    return parts, glass


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def key_solid(mat, key):
    """A key: its skirt out of the well, tapering to its top; a wide one is a low shelf with an ordinary key's top standing on it."""
    name, _, x0, x1, row, last, colour, middle, _ = key
    a0, a1, b0, b1 = L.cap(key)
    y0, y1 = L.ROW_Y[last] - L.U / 2 + 0.4, L.ROW_Y[row] + L.U / 2 - 0.4
    low, high = L.ROW_TOP[row]
    at = lambda x, y, h: (x, y, L.deck(y, h))  # noqa: E731
    box_ = lambda xa, xb, ya, yb, ha, hb: [at(xa, ya, ha), at(xb, ya, ha), at(xb, yb, hb), at(xa, yb, hb)]  # noqa: E731
    parts = []
    if name == "enter":                                  # its top is over the upper of its two rows
        b0, b1 = b0 + 8.0, b1 + 8.0
    if middle is None:
        foot = box_(x0 + 0.4, x1 - 0.4, y0, y1, -L.WELL_DEEP + 0.5, -L.WELL_DEEP + 0.5)
    else:
        shelf = 2.2
        parts.append(solid("shelf", [box_(x0 + 0.4, x1 - 0.4, y0, y1, -L.WELL_DEEP + 0.5, -L.WELL_DEEP + 0.5),
                                     box_(x0 + 1.3, x1 - 1.3, y0 + 1.0, y1 - 1.0, shelf, shelf)], mat))
        foot = box_(a0 - 2.0, a1 + 2.0, b0 - 2.4, b1 + 1.4, shelf - 1.0, shelf - 1.0)
    parts.append(solid("key", [foot, box_(a0, a1, b0, b1, low, high)], mat))
    part = join(parts, "key") if len(parts) > 1 else parts[0]
    tint(part, mat, colour + "_side")
    tint(part, mat, colour + "_front", lambda c, n: n.y < -0.5)
    printed(part, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.8)
    return part


def body_side():
    """The keyboard's side outline, (y, z), anticlockwise from its foot's front."""
    k = L.KEYBOARD
    y, z, rise = L.DECK
    r, big = z / 2 - 0.4, 17.0
    points = [(y + 1.0 + r * math.cos(a), z - r + r * math.sin(a)) for a in (math.radians(v) for v in range(260, 95, -27))]
    back = k["deep"] - big
    points += [(back + big * math.cos(a), L.deck(back) - big + 0.3 + big * math.sin(a)) for a in (math.radians(v) for v in range(100, -100, -20))]
    return points


def keyboard(mat):
    """The keyboard at its place: its body's parts, its still keys, and those the clip presses, {node: (key, its middle)}."""
    k = L.KEYBOARD
    body = prism_x("keyboard", body_side(), 0.0, k["wide"], mat)
    bevel(body, 2.6, segments=2, angle=50.0)
    functions, others, front, back = L.WELLS
    for x0, x1 in (functions, others):
        boolean(body, prism_x("well", [(front, L.deck(front, 12.0)), (back, L.deck(back, 12.0)), (back, L.deck(back, -L.WELL_DEEP)),
                                       (front, L.deck(front, -L.WELL_DEEP))], x0, x1, mat))
    grid(body, 60.0, "x")
    tint(body, mat, "keyboard_side")
    tint(body, mat, "well", lambda c, n: front - 0.1 < c.y < back + 0.1 and functions[0] - 0.1 < c.x < others[1] + 0.1 and c.z < L.deck(c.y, -0.05)
         and c.z > L.deck(c.y, -L.WELL_DEEP - 0.3))
    printed(body, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.75 and c.z > L.deck(c.y, -1.0))
    x0, x1, y0, y1, tall = k["ridge"]
    ridge = prism_x("ridge", [(y0, L.deck(y0, -0.5)), (y0 + 0.9, L.deck(y0, tall)), (y1 - 1.5, L.deck(y1, tall - 0.8)), (y1, L.deck(y1, -0.5))], x0, x1, mat)
    parts = [smoothed(body, 32.0), tint(ridge, mat, "keyboard")]
    tint(ridge, mat, "keyboard_side", lambda c, n: n.y < -0.5)
    y, z, r = k["knob"]
    for side, x in ((-1, 0.0), (1, k["wide"])):
        ring = lambda out, q, x=x, side=side: [(x + side * out, y + q * math.cos(2 * math.pi * i / 22), z + q * math.sin(2 * math.pi * i / 22))  # noqa: E731
                                               for i in range(22)]
        disc = smoothed(tint(solid("disc", [ring(-0.5, r), ring(3.0, r), ring(3.8, r - 0.8)], mat), mat, "knob"), 40.0)
        bar = box("bar", -k["knob_out"], k["knob_out"], -4.0, 4.0, -r + 0.6, r - 0.6, mat)
        bevel(bar, 1.2, segments=1)
        bar.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(-14.0), 4, "X"))
        leg = box("leg", x - side * 11.0 - 4.0, x - side * 11.0 + 4.0, -7.5, 7.5, -z + 0.2, 0.0, mat)
        leg.data.transform(Matrix.Translation((0.0, y, z)))
        parts += [disc, tint(bar, mat, "knob"), tint(leg, mat, "knob")]
    still, moving, pressed = [], {}, L.presses()
    place = Vector((*k["at"], 0.0))
    for key in L.keys():
        part = key_solid(mat, key)
        if key[0] in pressed:
            row = (L.ROW_Y[key[4]] + L.ROW_Y[key[5]]) / 2
            middle = Vector(((key[2] + key[3]) / 2, row, L.deck(row)))
            part.data.transform(Matrix.Translation(-middle))
            moving["key_" + key[0]] = (part, middle + place)
        else:
            still.append(part)
    for part in parts + still:
        part.data.transform(Matrix.Translation(place))
    return parts, still, moving


# ---- The cord and the disk ---------------------------------------------------------------------------------------------

def coiled(points, turns, radius, steps=6):
    """A coiled cord's path: a helix round a line of points."""
    line = [Vector(p) for p in curve(points, 20)]
    far = [0.0]
    for a, b in zip(line, line[1:]):
        far.append(far[-1] + (b - a).length)
    count, out, j, normal = turns * steps, [], 0, Vector((0.0, 0.0, 1.0))
    for k in range(count + 1):
        at = far[-1] * k / count
        while j < len(far) - 2 and far[j + 1] < at:
            j += 1
        tangent = (line[j + 1] - line[j]).normalized()
        p = line[j] + (line[j + 1] - line[j]) * ((at - far[j]) / (far[j + 1] - far[j]))
        normal = (normal - tangent * normal.dot(tangent)).normalized()
        a = 2 * math.pi * k / steps
        fade = min(1.0, k / steps, (count - k) / steps)
        out.append(p + (normal * math.cos(a) + tangent.cross(normal) * math.sin(a)) * radius * fade)
    return out


def cord(mat):
    """The keyboard's cord: straight out of its back, coiled along the unit's left side, and into its socket behind (its plug left out:
    it would stand out behind and make the whole card smaller)."""
    dull = lambda obj: tint(obj, mat, "cord")  # noqa: E731
    k, deep = L.KEYBOARD, L.UNIT["deep"]
    out, z = L.CORD_AT
    start = Vector((k["at"][0] + out, k["at"][1] + k["deep"], z))
    lead = [start - Vector((0.0, 3.0, 0.0)), start + Vector((-6.0, 6.5, -3.0)), start + Vector((-40.0, 8.0, -18.0)), (-16.0, -4.0, 12.0), (-20.0, 24.0, 11.0)]
    coil = coiled([(-20.0, 24.0, 11.0), (-20.0, 150.0, 11.0), (-20.0, 380.0, 11.0)], 36, 8.2)
    tail = [(-20.0, 380.0, 11.0), (-10.0, 414.0, 8.0), (60.0, 418.0, 7.0), (160.0, 418.0, 12.0), (228.0, 418.0, 28.0), (240.0, deep - 1.0, 30.0)]
    paths = [curve(lead, 5), coil, curve(tail, 5)]
    return [smoothed(dull(tube("cord", [Vector(p) for p in path], r, mat, 5)), 60.0) for path, r in zip(paths, (2.6, 2.6, 2.6))]


def disk(mat):
    """The disk lying as the slot takes it, its outer edge's middle at its origin, its label up."""
    size, t = L.DISK["size"], L.DISK["thick"]
    part = tint(box("disk", -size / 2, size / 2, 0.0, size, -t / 2, t / 2, mat), mat, "disk")
    return printed(part, mat, "disk", L.DISK_BOX, lambda co: (co.x + size / 2, co.y), lambda c, n: n.z > 0.9)
