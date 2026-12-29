"""The PC-98 card's display, keyboard, cord and disk (pc98.py builds the card), each at its place; pc98_layout.py has the measurements.
Blender's Python.
"""

from mathutils import Matrix, Vector

import pc98_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured, curve, smoothed
from mega_drive_cartridge import bevel, boolean, box, join, prism_x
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


# ---- The display -----------------------------------------------------------------------------------------------------

def between(points, y):
    """A value along (y, value) points, straight between them."""
    for (y0, v0), (y1, v1) in zip(points, points[1:]):
        if y <= y1:
            return v0 + (v1 - v0) * (y - y0) / (y1 - y0)
    return points[-1][1]


def shell(mat):
    """The display's case behind its joint: its sides drawn in towards the back and in at its foot, its top down a step to the rear."""
    d = L.DISPLAY
    stops = [d["seam"], d["hood"], d["step"], d["rear"]]
    half = [(y, w) for y, w, _ in stops] + [d["back"]]
    top = [(y, z) for y, _, z in stops]

    def section(y, drop=0.4, draw=0.5):
        w, z = between(half, y) - draw, between(top, y) - drop
        r = 4.0
        return [(x, y, h) for x, h in ((-w + 16.0, d["foot"] + drop), (w - 16.0, d["foot"] + drop), (w, 0.0), (w, z - r), (w - r * 0.3, z - r * 0.3), (w - r, z),
                                       (-w + r, z), (-w + r * 0.3, z - r * 0.3), (-w, z - r), (-w, 0.0))]
    ys = [d["seam"][0], 86.0, 129.0, d["hood"][0] - 2.0]
    rings = [section(y) for y in ys] + [section(d["hood"][0], 2.0, 1.0), section(d["step"][0] + 1.5)]
    rings += [section(y) for y in (226.0, 270.0, d["rear"][0] - 5.0)] + [section(d["rear"][0], 1.5, 1.5), section(d["back"][0], 6.0, 6.0)]
    return solid("shell", rings, mat)


def hump(mat):
    """The case round the tube's neck, out of the display's back."""
    h, y = L.HUMP, L.DISPLAY["rear"][0] - 8.0
    ring = lambda at, w, z0, z1: [(x, at, z) for x, z in rounded(0.0, (z0 + z1) / 2, 2 * w, z1 - z0, 6.0, 2)]  # noqa: E731
    (w0, w1), (t0, t1), (f0, f1) = h["half"], h["top"], h["foot"]
    return solid("hump", [ring(y, w0, f0, t0), ring(h["back"] - 4.0, w1, f1 - 2.0, t1), ring(h["back"], w1 - 4.0, f1 + 2.0, t1 - 4.0)], mat)


def front_case(mat):
    """The display's front: its frame, the opening the surround runs back from to the tube cut into it."""
    d, t = L.DISPLAY, L.TUBE
    seam, wide, tall = d["seam"]
    high, half = d["high"], d["half"]
    under = lambda y: 0.0 if y < 4.0 else -16.0 * (y - 4.0) / (seam - 4.0)  # noqa: E731

    def ring(y, inset, r):
        k = y / seam
        w, z1, z0 = half + (wide - half) * k - inset, high + (tall - high) * k - inset, under(y)
        return [(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, 2 * w, z1 - z0, r, 3)]
    frame = solid("frame", [ring(0.0, 1.6, 3.0), ring(1.6, 0.0, 4.0), ring(seam, 0.0, 4.0)], mat)
    pane, foot, top = L.FILTER
    boolean(frame, box("pane", -pane, pane, -5.0, 1.6, foot, top, mat))
    outer = barrel(0.0, (foot + top) / 2 - 2.0, 2 * pane - 28.0, top - foot - 22.0, 4.0, 0.0)
    rim = barrel(t["x"], t["z"], t["wide"], t["high"], t["r"], t["swell"])
    at = lambda outline, y: [(x, y, z) for x, z in outline]  # noqa: E731
    boolean(frame, solid("funnel", [at(outer, 1.0), at(outer, 4.0), at(rim, t["back"]), at(rim, seam + 9.0)], mat))
    return frame


def display(mat, video):
    """The display's parts at its place, and its glass. Its own millimetres until the last step."""
    d, t = L.DISPLAY, L.TUBE
    pane, foot, top = L.FILTER
    seam = d["seam"][0]
    frame, case, neck = front_case(mat), shell(mat), hump(mat)
    base = solid("base", [[(-w, y, z0), (w, y, z0), (w + 8.0, y, -2.0), (-w - 8.0, y, -2.0)] for w, y, z0 in
                          ((d["base"] - 4.0, 29.0, -14.0), (d["base"], d["under"], d["foot"] + 2.0), (d["base"] + 6.0, seam + 3.0, d["foot"]))], mat)
    for part in (frame, case):
        grid(part, 70.0, "xz")
    inside = lambda c: -pane - 0.2 < c.x < pane + 0.2 and foot - 0.2 < c.z < top + 0.2 and c.y > 0.5  # noqa: E731
    place = lambda co: (co.x, co.z)  # noqa: E731
    for part in (frame, case, neck, base):
        tint(part, mat, "display_side")
        tint(part, mat, "display_top", lambda c, n: n.z > 0.55)
    printed(frame, mat, "face", L.FACE_BOX, place, lambda c, n: n.y < -0.5 and not inside(c))
    tint(frame, mat, "display_edge", lambda c, n: -0.95 < n.y < -0.3 and n.z > 0.3)       # lit from both sides, it would break into dashes
    tint(frame, mat, "brown", lambda c, n: inside(c))
    printed(frame, mat, "face", L.FACE_BOX, place, lambda c, n: inside(c) and n.y < -0.2)
    tint(frame, mat, "tube", lambda c, n: inside(c) and c.y > t["back"] - 0.5)
    printed(base, mat, "face", L.FACE_BOX, place, lambda c, n: n.y < -0.5)
    printed(case, mat, "display_side", L.DISPLAY_SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.9 and c.z > 0.5)
    tint(case, mat, "tube", lambda c, n: n.y < -0.9)                          # what shows round the glass
    for part in (case, neck):
        printed(part, mat, "display_top", L.DISPLAY_TOP_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
        printed(part, mat, "display_back", L.FACE_BOX, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.9)
    parts = [smoothed(part, 32.0) for part in (frame, case, neck, base)]
    for side, z in L.CLIPS:
        parts.append(tint(box("clip", side * pane - 4.0, side * pane + 4.0, -0.6, 1.9, z - 11.0, z + 11.0, mat), mat, "clip"))
    for x in (-110.0, 110.0):
        for y in (70.0, 270.0):
            parts.append(tint(box("foot", x - 11.0, x + 11.0, y - 9.0, y + 9.0, d["foot"] - 4.6, d["foot"] + 1.0, mat), mat, "foot"))
    glass = curved("glass", t["wide"] + 2 * t["swell"] + 2.0, t["high"] + 2 * t["swell"] + 2.0, t["bulge"], lambda a, b: (a, 1 - b), video, 14, 10)
    glass.data.transform(Matrix.Translation((t["x"], t["back"] + t["bulge"], t["z"])))
    x, y = d["at"]
    where = Matrix.Translation((x, y, L.UNIT["high"] + (4.6 - d["foot"]) * L.SHOWN - 0.2)) @ Matrix.Scale(L.SHOWN, 4)
    for part in parts + [glass]:
        part.data.transform(where)
    return parts, glass


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def key_solid(mat, key):
    """A key: its skirt out of the well, tapering to its top; a wide one is a low shelf with an ordinary key's top standing on it."""
    name, _, x0, x1, row, last, dark, middle = key
    a0, a1, b0, b1 = L.cap(key)
    y0, y1 = L.ROW[last] - L.U / 2 + 0.5, L.ROW[row] + L.U / 2 - 0.5
    low, high = L.KEY_TOP
    at = lambda x, y, h: (x, y, L.deck(y, h))  # noqa: E731
    box_ = lambda xa, xb, ya, yb, ha, hb: [at(xa, ya, ha), at(xb, ya, ha), at(xb, yb, hb), at(xa, yb, hb)]  # noqa: E731
    colour, sunk = "dark" if dark else "light", -L.WELL_DEEP + 0.4
    parts = []
    if middle is None:
        foot = box_(x0 + 0.5, x1 - 0.5, y0, y1, sunk, sunk)
    else:
        shelf = 2.6
        parts.append(solid("shelf", [box_(x0 + 0.5, x1 - 0.5, y0, y1, sunk, sunk), box_(x0 + 1.2, x1 - 1.2, y0 + 1.0, y1 - 1.0, shelf, shelf)], mat))
        foot = box_(a0 - 2.0, a1 + 2.0, b0 - 2.4, b1 + 1.2, shelf - 1.0, shelf - 1.0)
    parts.append(solid("key", [foot, box_(a0, a1, b0, b1, low, high)], mat))
    part = join(parts, "key") if len(parts) > 1 else parts[0]
    tint(part, mat, colour + "_side")
    tint(part, mat, colour + "_front", lambda c, n: n.y < -0.5)
    return printed(part, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.8)


def body(mat):
    """The keyboard's case: a wedge, its front lip rounded, its wells cut."""
    k = L.KEYBOARD
    front, deep, foot = k["front"], k["deep"], k["foot"]
    back = L.deck(deep - 6.0)
    side = [(0.0, foot), (0.0, front - 4.5), (0.7, front - 1.6), (2.4, L.deck(2.4)), (deep - 6.0, back), (deep - 1.6, back - 1.6), (deep, back - 6.0),
            (deep, foot + 2.0), (deep - 2.0, foot)]
    half = k["wide"] / 2
    case = prism_x("keyboard", side, -half, half, mat)
    bevel(case, 2.2, segments=2, angle=50.0)
    for x0, x1, y0, y1 in L.WELLS:
        boolean(case, prism_x("well", [(y0, L.deck(y0, 12.0)), (y1, L.deck(y1, 12.0)), (y1, L.deck(y1, -L.WELL_DEEP)), (y0, L.deck(y0, -L.WELL_DEEP))], x0, x1, mat))
    in_well = lambda c: any(x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.1 < c.y < y1 + 0.1 for x0, x1, y0, y1 in L.WELLS)  # noqa: E731
    tint(case, mat, "keyboard_side")
    tint(case, mat, "lip", lambda c, n: n.z < -0.2 and n.y < -0.1)             # no light comes from below: its lower edge would go to dashes
    printed(case, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.75)
    tint(case, mat, "well", lambda c, n: in_well(c) and L.deck(c.y, -L.WELL_DEEP - 0.3) < c.z < L.deck(c.y, -0.1))
    under = tint(box("under", -half + 12.0, half - 12.0, 9.0, deep - 6.0, 0.0, foot + 1.0, mat), mat, "foot")
    return smoothed(case, 32.0), under


def keyboard(mat):
    """The keyboard at its place: its body's parts, its still keys, and those the clip presses, {node: (key, its middle)}."""
    still, moving, pressed = [], {}, L.presses()
    parts = list(body(mat))
    x, y = L.KEYBOARD["at"]
    place = Vector((x, y, L.UNIT["foot"] - L.FEET))
    for key in L.keys():
        part = key_solid(mat, key)
        if key[0] in pressed:
            row = (L.ROW[key[4]] + L.ROW[key[5]]) / 2
            middle = Vector(((key[2] + key[3]) / 2, row, L.deck(row)))
            part.data.transform(Matrix.Translation(-middle))
            moving["key_" + key[0]] = (part, middle + place)
        else:
            still.append(part)
    for part in parts + still:
        part.data.transform(Matrix.Translation(place))
    return parts, still, moving


# ---- The cord and the disk ---------------------------------------------------------------------------------------------

def cord(mat):
    """The keyboard's cord: out of its back, along the unit's left side and its back to its socket there (coiled on the real one; here it lies plain)."""
    k, u = L.KEYBOARD, L.UNIT
    table = u["foot"] - L.FEET
    x, y = k["at"][0] + L.CORD_AT, k["at"][1] + k["deep"]
    left, back = u["x"][0], u["back"]
    path = [(x, y - 3.0, table + 22.0), (x - 6.0, y + 5.0, table + 14.0), (x - 40.0, y + 6.0, table + 3.0), (left - 2.0, y + 6.0, table + 2.6), (left - 6.0, 30.0, table + 2.6),
            (left - 6.0, 180.0, table + 2.6), (left - 6.0, back - 10.0, table + 2.6), (left + 6.0, back + 6.0, table + 4.0), (left + 90.0, back + 6.0, table + 3.0),
            (60.0, back + 6.0, table + 4.0), (125.0, back + 7.0, 10.0), (143.6, back - 1.0, 18.0)]
    return smoothed(tint(tube("cord", [Vector(p) for p in curve(path, 5)], 2.6, mat, 6), mat, "cord"), 60.0)


def disk(mat):
    """The disk lying as the slot takes it, its outer edge's middle at its origin, its label up."""
    size, t = L.DISK["size"], L.DISK["thick"]
    part = tint(box("disk", -size / 2, size / 2, 0.0, size, -t / 2, t / 2, mat), mat, "disk")
    return printed(part, mat, "disk", L.DISK_BOX, lambda co: (co.x + size / 2, co.y), lambda c, n: n.z > 0.9)
