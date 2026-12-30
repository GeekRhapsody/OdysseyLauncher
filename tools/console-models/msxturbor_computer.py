"""The MSX turbo R card's machine (msxturbor.py builds the card): Panasonic's FS-A1GT, its disk, and the TH-14G2 behind it.
msxturbor_layout.py has the measurements. Blender's Python.

The keyboard's deck is a rounded slab on its slope, cut for the keys' wells; 78 keys taper to hollowed tops, the function keys fold along
a ridge, the cursor keys are four plates round a point. The band across the machine is one surface through its side outline, its top
drooping and its corners rounding towards its ends (the grey flank, the black face, the roof, the lip), closed by its two ends. The back
is its own side-to-side outline run back over a falling top, the drive's ledge at its right, cut for the grooves over its rear edge. A
dark tray lies under it all. The words, the drive's slot, the sockets, the seams and the lid are printed (msxturbor_print.py).
"""

import math

from mathutils import Matrix, Vector

import msxturbor_layout as L
from amiga import curved, paint, rounded, solid
from atari_st_computer import hollowed
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, boolean, box, join
from monitor_stand import stand
from relief import strip
from retro_pc_kit import barrel, grid, loft, slab

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
DECK = Matrix.Translation((0.0, 0.0, L.LINE)) @ Matrix.Rotation(L.SLOPE, 4, "X")        # the deck's frame: x, s, h
FACE = Matrix.Translation((0.0, *L.FACE[0])) @ Matrix.Rotation(L.FACE_SLOPE, 4, "X")    # the black face's: x, b up it, h off it
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -2.6))        # a key's travel
FACE_IN = FACE.to_3x3() @ Vector((0.0, 0.0, -1.0))
FEET = Matrix.Translation((0.0, 0.0, L.FEET))


def tint(obj, mat, name, keep=None):
    """Gives a part a swatch's colour; keep(centre, normal), if given, says which of its faces."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, place, keep, span=None):
    """The faces keep(centre, normal) accepts, printed with a region; place(co) gives where a corner stands in it. Corners past its edges
    take its edge."""
    x0, x1, y0, y1 = L.SPAN[span or region]
    uv = ATLAS.uv(region, x1 - x0, y1 - y0)

    def at(co):
        a, b = place(co)
        return uv(min(x1, max(x0, a)) - x0, y1 - min(y1, max(y0, b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def from_above(obj, mat, keep):
    return printed(obj, mat, "deck", lambda co: (co.x, L.up_deck(co.y, co.z)), keep)


def ends(obj, mat, past):
    """The faces that look out past x = past at either end, printed as seen from the side."""
    printed(obj, mat, "right", lambda co: (co.y, co.z), lambda c, n: n.x > 0.7 and c.x > past, "end")
    return printed(obj, mat, "left", lambda co: (292.0 - co.y, co.z), lambda c, n: n.x < -0.7 and c.x < -past, "end")


# ---- The deck and its keys -------------------------------------------------------------------------------------------

def well(x0, x1, s0, s1, mat):
    outline = rounded((x0 + x1) / 2, (s0 + s1) / 2, x1 - x0, s1 - s0, 1.4, 2)
    return solid("well", [[DECK @ Vector((x, s, h)) for x, s in outline] for h in (-L.WELL, 30.0)], mat)


def deck(mat):
    """The deck: its outline from above run up to its slope, its edge rounded, the wells cut into it."""
    d = L.DECK
    r, half = d["corner"], d["half"]
    corner = [(half - r + r * math.sin(a), r - r * math.cos(a)) for a in (math.radians(9 * k) for k in range(11))]
    right = corner + [(half, d["back"])]
    plan = right + [(-x, y) for x, y in reversed(right)]
    top = lambda y: L.LINE + y * math.tan(L.SLOPE)  # noqa: E731

    def ring(into, z):
        return [(x, y, z(y)) for x, y in L.inset(plan, into)]
    rings = [ring(1.0, lambda y: d["foot"]), ring(0.0, lambda y: d["foot"] + 1.2), ring(0.0, lambda y: top(y) - 4.4), ring(0.5, lambda y: top(y) - 2.4),
             ring(1.8, lambda y: top(y) - 0.8), ring(4.2, top)]
    body = solid("deck", rings, mat)
    up, across = L.CURSOR_WELL["up"], L.CURSOR_WELL["across"]
    for x0, x1, s0, s1 in L.WELLS:
        boolean(body, well(x0, x1, s0, s1, mat))
    boolean(body, well(*up, mat))
    boolean(body, well(*across, mat))
    grid(body, 30.0, "xy")
    tint(body, mat, "flank")
    ends(body, mat, 200.0)
    from_above(body, mat, lambda c, n: n.z > 0.75)
    inside = lambda c: L.LINE + c.y * math.tan(L.SLOPE) - c.z  # noqa: E731
    within = lambda c: 22.0 < c.y < 160.0 and abs(c.x) < 192.0  # noqa: E731
    tint(body, mat, "edge", lambda c, n: within(c) and 0.2 < inside(c) < L.WELL + 0.2 and abs(n.z) < 0.6)
    return smoothed(tint(body, mat, "well", lambda c, n: within(c) and L.WELL - 0.4 < inside(c) < L.WELL + 1.0 and n.z > 0.6))


def keycap(key, mat):
    """A key: from its foot in the well up to its top, its corners round, its top let in from side to side."""
    foot, top = key.foot(), key.top()

    def ring(t, h, into=0.0):
        x0, x1, s0, s1 = (a + (b - a) * t for a, b in zip(foot, top))
        x0, x1, s0, s1 = x0 + into, x1 - into, s0 + into, s1 - into
        points = rounded((x0 + x1) / 2, (s0 + s1) / 2, x1 - x0, s1 - s0, 0.7 + 0.8 * t, 2)
        points = points[:3] + [((x0 + x1) / 2, s1)] + points[3:9] + [((x0 + x1) / 2, s0)] + points[9:]
        return [(x, s, h) for x, s in points]
    body = solid("key", [ring(0.0, L.KEY_FOOT), ring(0.93, L.KEY_TOP - 0.7), ring(1.0, L.KEY_TOP, 0.35)], mat)
    return hollowed(body, 0.0 if key.name in ("SPACE", "PAUSE", "RETURN") else 0.8 if key.box[1] - key.box[0] < 1.1 * L.U else 0.5)


def function_key(x0, mat):
    """A function key: its side outline between its two ends."""
    a, b = x0 + 0.2, x0 + L.F_STEP - 0.2
    return solid("fkey", [[(a, s, h) for s, h in L.F_PROFILE], [(b, s, h) for s, h in L.F_PROFILE]], mat)


def cursor_key(name, mat):
    outline = L.CURSOR[name]
    body = solid("cursor", [[(x, s, h) for x, s in (L.inset(outline, into) if into else outline)]
                            for h, into in ((L.KEY_FOOT, 0.0), (L.CURSOR_TOP - 1.2, 0.0), (L.CURSOR_TOP, 0.9))], mat)
    return body


def keys(mat, pressed):
    """The keys, in the machine's frame: the ones the clip presses apart, by name."""
    a, b = (L.MAIN + u * L.U for u in L.STEP)
    s0 = L.ROW + 3 * L.U
    made = [(key.name, keycap(key, mat), key.tone + "_side" if key.tone != "house" else "house") for key in L.KEYS]
    made += [("step", box("step", a + 0.5, b + 5.0, s0 + 0.6, s0 + L.U - 1.0, L.KEY_FOOT, 2.4, mat), "dark_side")]
    made += [("function", function_key(x0, mat), "dark_side") for x0, _, _ in L.FUNCTION]
    made += [(name, cursor_key(name, mat), "dark_side") for name in L.CURSOR]
    static, moving = [], {}
    for name, cap, side in made:
        tint(cap, mat, side)
        cap.data.transform(DECK)
        if name != "step":
            from_above(cap, mat, lambda c, n: n.z > 0.86)
        smoothed(cap, 38.0)
        if name in pressed:
            moving[name] = cap
        else:
            static.append(cap)
    return static, moving


# ---- The band --------------------------------------------------------------------------------------------------------

def bent(x, y, z, turns):
    """A point of the band's side outline where it stands at x: drooping towards the ends, its front going back there."""
    droop, back = L.end(x)
    share = max(0.0, (z - L.DROOP_FROM) / (L.ROOF[1][1] - L.DROOP_FROM))
    return (x, y + back * turns, z - droop * share)


def band(mat, gloss):
    """The surface across the machine, from the flank's foot over the roof to its back edge, and its two ends."""
    across = [x for x, _, _ in L.ENDS]
    across = [-x for x in reversed(across[1:])] + across
    parts = {}
    for name, line, turns in (("flank", L.FLANK, 1.0), ("face", L.FACE, 1.0), ("roof", L.ROOF, 0.0), ("lip", L.LIP + [L.BEHIND], -0.6)):
        rows = [[bent(x, y, z, turns) for x in across] for y, z in line]
        own = gloss if name == "face" else mat
        seen = (lambda row, column: row >= 2 or abs(across[column] + across[column + 1]) > 400.0) if name == "flank" else (lambda row, column: True)
        parts[name] = strip(name, rows, own, keep=seen)
        if name == "face":
            up = {tuple(round(v, 3) for v in p): b for row, b in zip(rows, L.lengths(line)) for p in row}
            printed(parts[name], gloss, "band", lambda co: (co.x, up[tuple(round(v, 3) for v in co)]), lambda c, n: True)  # noqa: B023
    tint(parts["flank"], mat, "flank")
    tint(parts["roof"], mat, "roof")
    tint(parts["lip"], mat, "case")
    printed(parts["lip"], mat, "top", lambda co: (co.x, co.y), lambda c, n: n.z > 0.5)
    whole = [smoothed(part, 50.0) for part in parts.values()]
    for sign in (-1, 1):                                    # an end: the outline closed
        x = sign * L.HALF
        points = [bent(x, y, z, turns) for line, turns in ((L.FLANK, 1.0), (L.FACE, 1.0), (L.ROOF[1:], 0.0), (L.LIP[1:], -0.6)) for y, z in line]
        points.append((x, *L.BEHIND))
        cap = solid("end", [points, [(x - sign * 6.0, y, z) for _, y, z in points]], mat)
        tint(cap, mat, "flank")
        whole.append(ends(cap, mat, 212.0))
    return whole


def on_face(name, x0, x1, b0, b1, h0, h1, mat):
    """A block on the black face: x0..x1 across it, b0..b1 up it, from h0 to h1 off it."""
    return solid(name, [[FACE @ Vector((x, b, h)) for x, b in ((x0, b0), (x1, b0), (x1, b1), (x0, b1))] for h in (h0, h1)], mat)


def slider(mat):
    """The autofire's slider at its left end: a plate, its ribbed grip at its right."""
    r = L.RATE
    (x0, x1), (b0, b1) = r["x"], r["b"]
    plate = tint(on_face("rate", x0, x1, b0, b1, -0.5, 0.7, mat), mat, "knob")
    ribs = [tint(on_face("rib", x1 - r["grip"] + 3.0 * k, x1 - r["grip"] + 3.0 * k + 1.7, b0 + 1.0, b1 - 1.0, 0.5, 2.0, mat), mat, "tray") for k in range(5)]
    return smoothed(join([plate] + ribs, "rate"))


def reset(mat):
    r = L.RESET
    part = on_face("reset", *r["x"], *r["b"], -0.5, r["out"], mat)
    bevel(part, 0.5, segments=1)
    return smoothed(tint(part, mat, "cream"))


def light(name, mat):
    """One of the lights lit: a bar just over its printed window, its middle at its origin; and its place."""
    at, (w, h) = L.LIGHTS, L.LIGHTS["size"]
    x = at["first"] + at["step"] * at["names"].index(name)
    droop = L.end(x)[0]
    lit = tint(on_face(name, x - w / 2, x + w / 2, at["b"] - h / 2, at["b"] + h / 2, 0.0, 0.5, mat), mat, "lit_red")
    middle = FACE @ Vector((x, at["b"], 0.0))
    lit.data.transform(Matrix.Translation(-middle))
    return lit, middle - Vector((0.0, 0.0, droop * 0.6))


# ---- The back --------------------------------------------------------------------------------------------------------

def back(mat):
    """The block behind the band: its side-to-side outline run back under its falling top, the grooves cut over its rear edge."""
    foot, flat = L.BACK_FOOT, 54.6
    outline = L.SHOULDER["right"] + [(150.0, flat), (75.0, flat), (0.0, flat), (-75.0, flat), (-150.0, flat)] + list(reversed(L.SHOULDER["left"]))

    def ring(y):
        tall = L.back_top(y) - foot
        place = lambda h: y + ((L.BACK_DEEP - 286.0) * (1 - h / flat) if y > 285.5 else 0.0)  # noqa: E731
        return [(x, place(h), foot + h + (tall - flat) * min(1.0, h / 44.0)) for x, h in outline]
    body = solid("back", [ring(y) for y, _ in L.BACK_TOP], mat)
    t = L.TEETH
    (y0, y1), half = t["y"], t["width"] / 2
    for k in range(t["count"]):
        x = (k - (t["count"] - 1) / 2) * t["step"]
        rows = [(y0, t["floor"]), (y1, t["floor"]), (y1, t["foot"]), (300.0, t["foot"]), (300.0, 90.0), (y0, 90.0)]
        boolean(body, solid("groove", [[(a, y, z) for y, z in rows] for a in (x - half, x + half)], mat))
    grid(body, 34.0, "xy")
    tint(body, mat, "side")
    ends(body, mat, 203.0)
    printed(body, mat, "back", lambda co: (-co.x, co.z), lambda c, n: n.y > 0.8)
    printed(body, mat, "top", lambda co: (co.x, co.y), lambda c, n: n.z > 0.6)
    in_groove = lambda c: abs((c.x / t["step"] + (t["count"] - 1) / 2) - round(c.x / t["step"] + (t["count"] - 1) / 2)) * t["step"] < half + 0.02  # noqa: E731
    tint(body, mat, "groove", lambda c, n: abs(c.x) < 180.0 and in_groove(c) and c.y > y0 - 0.1 and (abs(c.z - t["floor"]) < 0.1 or abs(c.y - y1) < 0.1
                                                                                                 or abs(n.x) > 0.9 or c.y < y0 + 0.1 or abs(c.z - t["foot"]) < 0.1))
    return smoothed(body)


def housings(mat):
    """What stands out of the back's foot: the sockets' housing and the second cartridge slot's rim."""
    out = []
    for spec, chamfer in ((L.PORTS, 5.0), (L.SLOT_2, 1.0)):
        (x0, x1), (z0, z1), y = spec["x"], spec["z"], spec["out"]
        rows = [(270.0, z0), (y, z0), (y, z1), (y - 4.0, z1 + chamfer), (270.0, z1 + chamfer)]
        part = solid("housing", [[(x, a, b) for a, b in rows] for x in (x0, x1)], mat)
        tint(part, mat, "side")
        out.append(smoothed(printed(part, mat, "back", lambda co: (-co.x, co.z), lambda c, n: n.y > 0.9)))
    return out


def tray(mat):
    """The dark tray under the machine, its underside rising to its front, and its feet."""
    t = L.TRAY
    a, b, f, half = t["front_half"], t["half"], t["front"], 14.0
    rows = [(f, t["foot"]), (t["level"], 0.4), (t["y"], 0.4), (t["y"], L.BACK_FOOT + 4.0), (f, L.BACK_FOOT + 1.0)]
    body = solid("tray", [[(x, y, z) for y, z in rows] for x in (-b, -a, a, b)], mat)
    for v in body.data.vertices:
        if abs(v.co.x) > b - 0.1 and v.co.y < f + 0.1:
            v.co.y += 10.0
    feet = [box("foot", x - half, x + half, y - half, y + half, -L.FEET, 7.0, mat) for x in (-160.0, 160.0) for y in (36.0, 250.0)]
    tint(body, mat, "tray")
    return [grid(body, 50.0, "xy")] + [tint(foot, mat, "black") for foot in feet]


def switch(mat):
    """The power switch, a pale rocker in the left end."""
    p = L.POWER
    part = box("switch", -L.HALF - p["out"], -L.HALF + 1.0, *p["y"], *p["z"], mat)
    bevel(part, 0.6, segments=1)
    return smoothed(tint(part, mat, "cream"))


def eject(mat):
    e = L.EJECT
    part = box("eject", L.HALF - 1.0, L.HALF + e["out"], *e["y"], *e["z"], mat)
    bevel(part, 0.6, segments=1)
    return smoothed(tint(part, mat, "roof"))


def computer(mat, gloss):
    """The machine's solids that don't move, standing on their feet; its keys are keys()'s."""
    return [deck(mat)] + band(mat, gloss) + [back(mat), switch(mat)] + housings(mat) + tray(mat)


# ---- The disk --------------------------------------------------------------------------------------------------------

def disk(mat):
    """The 3.5-inch disk, its middle at its origin, lying flat, its shutter's end towards -x (into the drive)."""
    (w, long), t = L.DISK["size"], L.DISK["thickness"]
    part = box("disk", -long / 2, long / 2, -w / 2, w / 2, -t / 2, t / 2, mat)
    bevel(part, 0.6, segments=1)
    tint(part, mat, "rim")
    for name, sign in (("disk_top", 1), ("disk_bottom", -1)):
        uv = ATLAS.uv(name, w, long)
        paint(part, mat, lambda co: uv(w / 2 + sign * co.y, co.x + long / 2), lambda c, n, kind: n.z * sign > 0.9)  # noqa: B023
    return part


# ---- The display -----------------------------------------------------------------------------------------------------

def display(mat, video):
    """The TH-14G2 at its place in the set, on its stand: their solids, and its glass."""
    s, o, t, g = L.SET, L.SET["opening"], L.SET["tube"], L.SET["glass"]
    half, tall, (cx, cz) = s["half"], s["tall"], s["cut"]
    front = slab("front", [(-half, 0.0), (half, 0.0), (half, tall - cz), (half - cx, tall), (-half + cx, tall), (-half, tall - cz)], 0.0, s["deep"], mat)
    bevel(front, 2.4, segments=2)
    (a, b) = o["z"]
    outer = barrel(0.0, (a + b) / 2, 2 * o["half"], b - a, o["r"], 0.0)
    inner = barrel(0.0, t["z"], *t["size"], t["r"], t["swell"])
    boolean(front, loft("walls", [(-5.0, outer), (0.0, outer), (t["deep"], inner), (120.0, inner)], mat))
    tint(grid(front, 48.0, "xz"), mat, "set")
    tint(front, mat, "set_dark", lambda c, n: abs(c.x) < o["half"] + 1.0 and a - 1.0 < c.z < b + 1.0 and c.y > 0.1)
    printed(front, mat, "chin", lambda co: (co.x, co.z), lambda c, n: n.y < -0.9 and c.z < s["chin"] + 4.0)
    glass = curved("glass", *g["size"], g["bulge"], lambda u, v: (u, 1 - v), video, 18, 12)
    glass.data.transform(Matrix.Translation((0.0, t["deep"] + 3.0, t["z"])))
    behind = tint(box("tube", -g["size"][0] / 2 - 4.0, g["size"][0] / 2 + 4.0, t["deep"] + 3.4, t["deep"] + 5.0, 46.0, 272.0, mat), mat, "black")
    case = loft("case", [(y, rounded(0.0, (low + high) / 2, 2 * w, high - low, 12.0, 3)) for y, w, low, high in s["case"]], mat)
    tint(grid(case, 48.0), mat, "set")
    printed(case, mat, "rear", lambda co: (-co.x, co.z), lambda c, n: n.y > 0.8)
    foot = tint(box("foot", -half + 18.0, half - 18.0, 14.0, 220.0, -s["foot"], 9.0, mat), mat, "set_dark")
    solids = [front, behind, case, foot]
    for part in solids + [glass]:
        part.data.transform(Matrix.Translation((*L.SET_AT, L.STAND_HIGH + s["foot"])))
    shelf = tint(stand(2 * half, s["case"][-1][0], L.STAND_HIGH, L.SET_AT, mat), mat, "shelf")
    return [smoothed(part, 32.0) for part in solids + [shelf]], glass
