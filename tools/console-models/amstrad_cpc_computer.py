"""The Amstrad CPC card's computer (amstrad_cpc.py builds the card): the CPC 464, its keys, its datacorder with the door and the
cassette, in the computer's own frame (amstrad_cpc_layout.py has the measurements). Blender's Python.

The case is the real one's two mouldings: the upper shell, its sloping deck narrower than the joint low down its sides, and the
base, drawn in to its foot. The wells, the datacorder's bay and its keys' tray, open to the front, are cut into the deck. The
keys taper to their tops, let in from side to side; ENTER has its step. The words, the vents, the counter and the sockets are
printed (amstrad_cpc_print.py).
"""

import math

import bmesh
from mathutils import Matrix, Vector

import amstrad_cpc_layout as L
from amiga import paint, rounded, solid
from atari_st_computer import hollowed
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, boolean, box, join
from relief import lathe
from retro_pc_kit import grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)

# The deck's frame: x across, s up the slope (y / LEVEL), h off it.
DECK = Matrix.Translation((0.0, 0.0, L.DECK)) @ Matrix.Rotation(L.SLOPE, 4, "X")
UP = DECK.to_3x3() @ Vector((0.0, 0.0, 1.0))       # off the deck, in the computer's frame
SPLIT = L.WINDOWS["left"][1]                       # where the deck's two printed halves meet


def deck(x, y, h):
    """A point on the deck's own frame, from its place seen from above."""
    return Vector((x, y / L.LEVEL, h))


def tint(obj, mat, name, keep=None):
    """Gives a part a swatch's colour; keep(centre, normal), if given, says which of its faces."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region over the window the layout gives it; place(co) says where in
    the window a corner stands. Corners past its edges take its edge."""
    x0, x1, y0, y1 = L.WINDOWS[region]
    uv = ATLAS.uv(region, x1 - x0, y1 - y0)

    def at(co):
        a, b = place(co)
        return uv(min(x1, max(x0, a)) - x0, y1 - min(y1, max(y0, b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def print_deck(obj, mat, keep, frame=None):
    """The faces keep(centre, normal) accepts, printed as the deck seen square on. frame: the mesh's into the deck's, if they differ."""
    turn = frame or Matrix.Identity(4)

    def place(co):
        p = turn @ co
        return p.x, p.y * L.LEVEL
    printed(obj, mat, "left", place, lambda c, n: c.x < SPLIT and keep(c, n))
    return printed(obj, mat, "right", place, lambda c, n: c.x >= SPLIT and keep(c, n))


# ---- The case --------------------------------------------------------------------------------------------------------

def outline(front, back, y, r, inset=0.0, segments=4):
    """The case seen from above: half as wide as front at its front and as back at its back, its corners round."""
    y0, y1 = y[0] + inset, y[1] - inset
    out = []
    for k, (x, s) in enumerate(rounded(0.0, (y0 + y1) / 2, 0.0, y1 - y0, r, segments)):      # its four corners, then moved apart
        half = front + (back - front) * (s - y0) / (y1 - y0) - inset
        out.append((x + half if k // (segments + 1) in (0, 3) else x - half, s))
    return out


def shell(mat):
    """The upper moulding: the deck, its edge round, down to the joint."""
    skirt, top = L.SKIRT, L.TOP
    rows = [(outline(skirt["half"], skirt["half"], skirt["y"], skirt["r"]), lambda y: L.seam(y))]
    for inset, down in ((0.0, 2.4), (0.6, 0.8), (2.0, 0.0)):
        rows.append((outline(top["half"], top["half"], top["y"], top["r"], inset), lambda y, down=down: L.deck(y) - down))
    body = solid("shell", [[(x, y, z(y)) for x, y in row] for row, z in rows], mat)
    cuts = [solid("well", [[DECK @ deck(x, y, h) for x, y in well] for h in (L.FLOOR, 16.0)], mat) for well in L.WELLS]
    cuts += [cut("bay", *L.BAY["x"], *L.BAY["y"], L.BAY["floor"], mat), cut("tray", *L.TRAY["x"], -12.0, L.TRAY["y"], L.TRAY["h"], mat),
             cut("slot", *L.SLOT["x"], *L.SLOT["y"], L.SLOT["h"], mat), cut("counter", *L.COUNTER, L.SUNK, mat)]
    for cutter in cuts:
        boolean(body, cutter)
    grid(body, 26.0, "xy")
    split(body, SPLIT)
    return paint_shell(body, mat)


def cut(name, x0, x1, y0, y1, h, mat):
    """A box out of the deck, down to h."""
    body = box(name, x0, x1, y0 / L.LEVEL, y1 / L.LEVEL, h, 20.0, mat)
    body.data.transform(DECK)
    return body


def split(obj, at, axis=0):
    """An edge right across a mesh at a place along x (or y), so that no face lies in two parts of the printing."""
    normal = Vector([1.0 if k == axis else 0.0 for k in range(3)])
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=0.01, plane_co=normal * at, plane_no=normal)
    bm.to_mesh(obj.data)
    bm.free()


def paint_shell(body, mat):
    into = DECK.inverted()
    off = lambda c: (into @ Vector(c)).z  # noqa: E731
    within = lambda c, x, y: x[0] - 0.1 < c.x < x[1] + 0.1 and y[0] - 0.6 < c.y < y[1] + 0.9  # noqa: E731
    tint(body, mat, "case")
    tint(body, mat, "front", lambda c, n: n.y < -0.5)
    print_deck(body, mat, lambda c, n: n.z > 0.5 and off(c) > -3.0, into)
    printed(body, mat, "back", lambda co: (-co.x, co.z), lambda c, n: n.y > 0.5 and c.y > 150.0)
    printed(body, mat, "end_right", lambda co: (co.y, co.z), lambda c, n: n.x > 0.5 and c.x > 270.0)
    printed(body, mat, "end_left", lambda co: (-co.y, co.z), lambda c, n: n.x < -0.5 and c.x < -270.0)
    tint(body, mat, "well", lambda c, n: off(c) < -0.4 and abs(c.x) < 130.0 and 10.0 < c.y < 153.0 and L.FLOOR - 0.5 < off(c))
    tint(body, mat, "bay", lambda c, n: off(c) < -0.4 and within(c, L.BAY["x"], L.BAY["y"]))
    tint(body, mat, "well", lambda c, n: off(c) < L.TRAY["h"] - 0.2 and within(c, L.SLOT["x"], L.SLOT["y"]))
    return smoothed(body, 50.0)


def base(mat):
    """The lower moulding, drawn in from the joint to its foot."""
    f, s = L.FOOT, L.SKIRT
    top = [(x, y, L.seam(y) + 0.6) for x, y in outline(s["half"], s["half"], s["y"], s["r"], 0.7)]
    foot = lambda inset, z: [(x, y, z) for x, y in outline(f["front"], f["back"], f["y"], f["r"], inset)]  # noqa: E731
    body = solid("base", [foot(1.2, 0.0), foot(0.0, 1.2), top], mat)
    grid(body, 40.0, "xy")
    tint(body, mat, "base")
    return smoothed(printed(body, mat, "back", lambda co: (-co.x, co.z), lambda c, n: n.y > 0.5), 35.0)


def on_light(mat):
    """The ON light's lens, lit: the photographs of a computer that's on show it red."""
    (x, y), r = L.LED, L.LED_R
    lens = lathe("led", [(r, -0.2), (r, 0.5), (r * 0.72, 1.3), (0.0, 1.7)], mat, 10)
    lens.data.transform(DECK @ Matrix.Translation(deck(x, y, 0.0)))
    return smoothed(tint(lens, mat, "lit_red"), 60.0)


def bay(mat):
    """What stands in the datacorder's bay: its two spindles, the springs behind the cassette, and the strip that shows how much
    tape is left."""
    s, floor = L.SPINDLES, L.BAY["floor"]
    parts = []
    for x in s["x"]:
        spindle = lathe("spindle", [(s["ring"], floor), (s["ring"], floor + 1.6), (s["r"], floor + 2.4), (s["r"], s["top"] - 1.0),
                                    (0.0, s["top"])], mat, 12)
        parts.append(tint(tint(spindle, mat, "piano"), mat, "metal", lambda c, n: c.z > s["top"] - 1.0))
        parts[-1].data.transform(Matrix.Translation(deck(x, s["y"], 0.0)))
    a, b, c, d = L.MIRROR
    parts.append(tint(box("mirror", a, b, c / L.LEVEL, d / L.LEVEL, floor - 0.5, floor + 0.4, mat), mat, "mirror"))
    back = L.SEAT[1] + L.CASSETTE["size"][1] / 2 + 1.0
    for x0, x1, high in L.CLIPS:
        parts.append(tint(box("spring", x0, x1, back / L.LEVEL, back / L.LEVEL + 1.0, floor - 0.5, high, mat), mat, "metal"))
    whole = join(parts, "bay")
    whole.data.transform(DECK)
    return smoothed(whole, 40.0)


def reset(mat):
    """The counter's reset button."""
    x0, x1, y0, y1 = L.RESET_KEY
    body = box("reset", x0, x1, y0 / L.LEVEL, y1 / L.LEVEL, L.SUNK - 0.2, 0.9, mat)
    body.data.transform(DECK)
    return tint(body, mat, "piano")


def case(mat):
    return [shell(mat), base(mat), bay(mat), reset(mat)]


# ---- The keys --------------------------------------------------------------------------------------------------------

def capped(name, foot, top, low, high, mat, deep=0.0):
    """A key: from its foot's box (x0, x1, y0, y1) at low up to its top's at high, its corners round, its top let in by deep."""
    def ring(t, inset=0.0):
        """The outline part of the way (t) up, with a corner in the middle of its front and its back."""
        x0, x1, y0, y1 = (a + (b - a) * t for a, b in zip(foot, top))
        x0, x1, y0, y1 = x0 + inset, x1 - inset, y0 + inset, y1 - inset
        points = rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0.8 + 0.5 * t, 2)
        points = points[:3] + [((x0 + x1) / 2, y1)] + points[3:9] + [((x0 + x1) / 2, y0)] + points[9:]
        return [deck(x, y, low + (high - low) * t) for x, y in points]
    return hollowed(solid(name, [ring(0.0), ring(0.95), ring(1.0, 0.35)], mat), deep)


def key_solid(key, left, mat):
    x0, x1, y0, y1 = L.place(key, left)
    i = L.SIDE
    return capped("key_" + key.name, (x0 + i, x1 - i, y0 + i, y1 - i), L.key_top(x0, x1, y0, y1), L.SINK, L.HIGH, mat, 0.4 if key.w == 1 else 0.0)


def enter_key(mat):
    """ENTER, over two rows, with the step at its upper left."""
    def moved(d):
        """Its outline moved in by d: each corner along both its sides."""
        points, out, n = L.ENTER_KEY, [], len(L.ENTER_KEY)
        for k, p in enumerate(points):
            before, after = (Vector(p) - Vector(points[k - 1])).normalized(), (Vector(points[(k + 1) % n]) - Vector(p)).normalized()
            out.append((p[0] - (before.y + after.y) * d, p[1] + (before.x + after.x) * d))
        return out
    rings = ((L.SIDE, L.SINK), (L.INSET - 0.2, L.HIGH - 0.4), (L.INSET + 0.2, L.HIGH))
    return solid("key_enter", [[deck(x, y, h) for x, y in moved(d)] for d, h in rings], mat)


def finished(key, tone, mat):
    """A key coloured, its top printed, and set on the deck."""
    tint(key, mat, tone + "_side")
    print_deck(key, mat, lambda c, n: n.z > 0.9)
    key.data.transform(DECK)
    return smoothed(key, 38.0)


def keys(mat, pressed):
    """The keys in their wells: the ones the clip presses apart, by name."""
    caps = [(key.name, key_solid(key, left, mat), key.tone) for key, left in L.ALL_KEYS] + [("enter", enter_key(mat), "blue")]
    k = L.PIANO_KEY
    for n, name in enumerate(L.PIANO):
        at = k["x"] + n * k["pitch"]
        foot, top = ((at + a, at + b, c, d) for a, b, c, d in (k["foot"], k["top"]))
        caps.append((name, capped("key_" + name, foot, top, *k["h"], mat), "red" if name == "rec" else "piano"))
    static, moving = [], {}
    for name, key, tone in caps:
        key = finished(key, tone, mat)
        if name in pressed:
            moving[name] = key
        else:
            static.append(key)
    return static, moving


# ---- The datacorder's door and the cassette --------------------------------------------------------------------------
# Both are built in the deck's frame: the door's node lies on the deck's slope, and the cassette moves in the door.

HINGE = deck(sum(L.DOOR["x"]) / 2, *L.DOOR["hinge"])


def door(mat, gloss):
    """The door, its origin on its hinge: the plate, the opening behind its clear window, and the rails that hold the cassette."""
    (x0, x1), (y0, y1), t = L.DOOR["x"], L.DOOR["y"], L.DOOR["t"]
    plate = box("door", x0, x1, y0 / L.LEVEL, y1 / L.LEVEL, L.DOOR["top"] - t, L.DOOR["top"], mat)
    bevel(plate, 0.5, segments=2)
    a, b, c, d = L.WINDOW["hole"]
    boolean(plate, box("window", a, b, c / L.LEVEL, d / L.LEVEL, -9.0, 9.0, mat))
    split(plate, L.WINDOW["clear"][0] / L.LEVEL, 1)
    grid(plate, 26.0, "xy")
    tint(plate, mat, "case")
    print_deck(plate, mat, lambda c, n: n.z > 0.5)
    print_deck(plate, gloss, lambda c, n: n.z > 0.5 and L.WINDOW["clear"][0] < c.y * L.LEVEL)
    low, high = L.DOOR["rail_h"]
    rails = [tint(box("rail", a, b, (y0 + 2.0) / L.LEVEL, (y1 - 4.0) / L.LEVEL, low, high, mat), mat, "piano") for a, b in L.DOOR["rails"]]
    body = join([plate] + rails, "door")
    body.data.transform(Matrix.Translation(-HINGE))
    return smoothed(body, 35.0)


def cassette(mat):
    """The cassette about its middle, side A up, its tape's edge to the front; and its two hubs, each about its own middle."""
    c = L.CASSETTE
    (w, d, t), (front, behind, deep), hubs = c["size"], c["edge"], c["hubs"] / 2
    middle = d / 2 - c["from_top"]
    shell = box("cassette", -w / 2, w / 2, -d / 2, d / 2, -t / 2, t / 2, mat)
    bevel(shell, 1.0, segments=2)
    edge = [(-front / 2, -d / 2), (front / 2, -d / 2), (behind / 2, deep - d / 2), (-behind / 2, deep - d / 2)]
    raised = solid("edge", [[(x, y, z) for x, y in edge] for z in (-c["thick"] / 2, c["thick"] / 2)], mat)
    around = lambda x, r, z: [(x + r * math.cos(math.tau * k / 16), middle + r * math.sin(math.tau * k / 16), z) for k in range(16)]  # noqa: E731
    for x in (-hubs, hubs):
        boolean(shell, solid("hole", [around(x, c["hub"] + 0.3, z) for z in (-9.0, 9.0)], mat))
    body = join([shell, raised], "cassette")
    tint(body, mat, "shell")
    printed(body, mat, "cassette", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    turning = {}
    for name, x in (("hub_l", -hubs), ("hub_r", hubs)):
        hub = lathe(name, [(c["hub"], -0.4), (c["hub"], 0.4), (c["bore"], 0.41), (c["bore"], -0.4)], mat, 16)
        printed(tint(hub, mat, "hub"), mat, "hub", lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
        turning[name] = (hub, Vector((x, middle, t / 2 - 1.0)))
    seat = Vector((L.SEAT[0], L.SEAT[1] / L.LEVEL, L.SEAT[2])) - HINGE
    return smoothed(body, 35.0), seat, turning
