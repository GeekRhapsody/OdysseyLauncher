"""The MSX card's computer (msx.py builds the card): the Philips VG-8020, its keys, the lid over its cartridge slots, its power
switch, its two lights and a cartridge, in the computer's own frame (msx_layout.py has the measurements). Blender's Python.

The case is the real one's mouldings: the light base, stepping in under itself to its foot, with the joystick ports in a
recess in its front; the dark deck, sloping up to the back; the silver back, square and level, the black lid let into it; and the
strip between the two. The wells are cut into the deck, the slots into the bay under the lid. The 69 keys taper to their
tops, hollowed from side to side; Return has the step beside it, and the four cursor keys slope down to the plug they stand
round. The words, the lights' windows, the vents and the sockets are printed (msx_print.py).
"""

import math

import bmesh
from mathutils import Matrix, Vector

import msx_layout as L
from amiga import paint, rounded, solid
from atari_st_computer import hollowed
from card import Atlas, coloured, smoothed
from mega_drive_cartridge import bevel, boolean, box, join, prism_x
from retro_pc_kit import grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)

# The deck's frame: x across, s up the slope, h off it.
DECK = Matrix.Translation((0.0, 0.0, L.DECK)) @ Matrix.Rotation(L.SLOPE, 4, "X")
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -L.PRESS))       # a key's travel, in the model's frame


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


def seen_from_above(obj, mat, keep):
    return printed(obj, mat, "top", -L.HALF, L.DEPTH, L.WIDTH, L.DEPTH, lambda co: (co.x, co.y), keep)


# ---- The case --------------------------------------------------------------------------------------------------------

def round_corners(obj, r, keep):
    """Rounds the upright edges whose middle keep() accepts: the case's corners, seen from above."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    edges = [e for e in bm.edges if keep((e.verts[0].co + e.verts[1].co) / 2)
             and abs(e.verts[0].co.z - e.verts[1].co.z) > 0.95 * e.calc_length()]
    bmesh.ops.bevel(bm, geom=edges, offset=r, segments=4, profile=0.5, affect="EDGES")
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def deck(mat):
    """The deck's shell, its wells cut."""
    body = prism_x("deck", L.SHELL, -L.HALF, L.HALF, mat)
    round_corners(body, L.CORNER, lambda p: p.y < 5.0 and abs(p.x) > L.HALF - 1.0)
    bevel(body, 2.0, segments=2, angle=40)
    for outline in L.wells():
        boolean(body, solid("well", [[DECK @ Vector((x, s, h)) for x, s in outline] for h in (-L.WELL, 16.0)], mat))
    grid(body, 24.0)
    tint(body, mat, "deck")
    return tint(body, mat, "well", lambda c, n: abs(c.x) < L.HALF - 7.0 and 10.0 < c.y < 137.0 and -L.WELL - 0.5 < off(c) < -0.3)


def off(p):
    """How far off the deck a point stands."""
    return (DECK.inverted() @ Vector(p)).z


def silver(mat):
    """The raised back: the lid's place cut through its top, its front and its back, and into the bay's floor the two slots
    and the trough its back edge turns in."""
    body = prism_x("silver", L.BACK, -L.HALF, L.HALF, mat)
    round_corners(body, L.CORNER, lambda p: p.y > L.DEPTH - 5.0 and abs(p.x) > L.HALF - 1.0)
    bevel(body, 1.8, segments=2, angle=40)
    (x0, x1), (y0, y1), b, over = L.LID["x"], L.LID["y"], L.BAY, L.TOP + 5.0
    boolean(body, box("lid's", x0, x1, y0 - 3.0, y1 + 3.0, b["wall"], over, mat))
    boolean(body, box("bay", *b["x"], *b["y"], b["floor"], over, mat))
    boolean(body, box("behind", x0, x1, y1 - 3.0, y1 + 3.0, b["floor"], over, mat))
    holes = [box("slot", *L.SLOTS["x"], *ys, L.SLOTS["bottom"], over, mat) for ys in L.SLOTS["y"]]
    boolean(body, join(holes + [box("trough", *b["x"], *b["behind"], over, mat)], "holes"))
    grid(body, 26.0)
    tint(body, mat, "silver")
    seen_from_above(body, mat, lambda c, n: n.z > 0.5 and c.z > L.TOP - 2.5 and not x0 < c.x < x1)
    printed(body, mat, "back", -L.HALF, 63.0, L.WIDTH, 63.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > L.DEPTH - 2.5)
    tint(body, mat, "black", lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and y0 - 0.5 < c.y < y1 + 0.5 and c.z < L.TOP - 0.2
         and not (n.y > 0.7 and c.y > L.DEPTH - 2.5))
    return body


def base(mat):
    """The base, its rings up from its foot, the joystick ports' recess cut into its front."""
    def ring(z, front, rear, side):
        half, deep = L.HALF - side, L.DEPTH - front - rear
        return [(x, y, z) for x, y in rounded(0.0, front + deep / 2, 2 * half, deep, L.CORNER, 4)]
    body = solid("base", [ring(*entry) for entry in L.BASE], mat)
    r = L.RECESS
    boolean(body, box("recess", *r["x"], -5.0, r["face"], -1.0, r["top"], mat))
    grid(body, 40.0)
    tint(body, mat, "base")
    printed(body, mat, "nose", -L.HALF, 42.0, L.WIDTH, 42.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.7)
    return printed(body, mat, "back", -L.HALF, 63.0, L.WIDTH, 63.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7)


def ends(part, mat):
    """The groove round the case's ends."""
    printed(part, mat, "right", 0.0, 63.0, L.DEPTH, 63.0, lambda co: (co.y, co.z), lambda c, n: n.x > 0.7 and c.x > L.HALF - 12.0)
    return printed(part, mat, "left", 0.0, 63.0, L.DEPTH, 63.0, lambda co: (L.DEPTH - co.y, co.z),
                   lambda c, n: n.x < -0.7 and c.x < 12.0 - L.HALF)


def case(mat):
    """The whole case but its lid, tinted and printed."""
    r, s = L.RIB, L.SWITCH
    rib = tint(grid(box("rib", -r["half"], r["half"], *r["y"], *r["z"], mat), 40.0, "x"), mat, "dark")
    seat = box("switch", L.HALF - 2.0, L.HALF + s["out"], *s["y"], *s["z"], mat)
    bevel(seat, 0.6, segments=2)
    return [ends(deck(mat), mat), rib, ends(silver(mat), mat), ends(base(mat), mat), tint(seat, mat, "black")]


# ---- The keys --------------------------------------------------------------------------------------------------------

def capped(name, foot, top, mat, deep):
    """A key: from its foot's box (x0, x1, s0, s1) in the well up to its top's, its corners round, its top let in by deep."""
    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up, with a corner in the middle of its front and its back."""
        x0, x1, s0, s1 = (a + (b - a) * t for a, b in zip(foot, top))
        x0, x1, s0, s1 = x0 + inset, x1 - inset, s0 + inset, s1 - inset
        points = rounded((x0 + x1) / 2, (s0 + s1) / 2, x1 - x0, s1 - s0, 0.7 + 0.9 * t, 2)
        points = points[:3] + [((x0 + x1) / 2, s1)] + points[3:9] + [((x0 + x1) / 2, s0)] + points[9:]
        return [(x, s, -L.WELL + (L.HIGH + L.WELL) * t + up) for x, s in points]
    return hollowed(solid(name, [ring(0.0), ring(0.93), ring(1.0, 0.45, 0.05)], mat), deep)


def key_solid(key, mat):
    x0, x1, s0, s1 = L.place(key)
    i = L.INSET["foot"]
    return capped("key_" + key.name, (x0 + i, x1 - i, s0 + i, s1 - i), L.key_top(x0, x1, s0, s1), mat,
                  {1: 0.8, 1.5: 0.6, 1.75: 0.5}.get(key.w, 0.0))


def return_key(mat):
    """Return, over two rows, and the low step beside its upper half."""
    a, b, c, d = (L.MAIN + u * L.U for u in L.RETURN)
    s0, s1, s2 = L.FEET[3], L.FEET[2], L.FEET[2] + L.U
    i, side = L.INSET["foot"], L.INSET["side"]
    tall = capped("key_return", (b + i, d - i, s0 + i, s2 - i),
                  (c + side, d - side, s0 + L.INSET["front"], s2 - L.INSET["back"]), mat, 0.6)
    low = lambda t: ((a + i + t, s1 + i + t), (c + 3.0, s1 + i + t), (c + 3.0, s2 - i - t), (a + i + t, s2 - i - t))  # noqa: E731
    step = solid("step", [[(x, s, h) for x, s in low(t)] for h, t in ((-L.WELL, 0.0), (L.HIGH - 3.4, 1.6))], mat)
    return join([tall, step], "key_return")


def cursor_keys(mat):
    """The four cursor keys, each a wedge sloping up from the well's edge to its top and down to the plug; and the plug."""
    c = L.CURSOR
    keys = {}
    for name in ("up", "down", "left", "right"):
        rings = [[(x, s, h) for x, s in L.cursor_outline(name, outer, inner)]
                 for h, outer, inner in ((-L.WELL, c["foot"], 0.8), (1.0, c["foot"], 0.8), (c["high"], c["top"], 4.0))]
        keys[name] = key = solid("key_" + name, [gapped(ring, c["gap"] / 2) for ring in rings], mat)
        bevel(key, 0.7, segments=2, angle=25)
    x0, x1, s0, s1 = c["square"]
    plug = solid("plug", [[(x, s, h) for x, s in ((x0, s0), (x1, s0), (x1, s1), (x0, s1))] for h in (-L.WELL, c["plug"])], mat)
    return keys, plug


def gapped(ring, d):
    """A cursor key's outline moved in along its two mitred sides, so its neighbours stand clear of it."""
    (a, b, c, e), h = [Vector(p[:2]) for p in ring], ring[0][2]
    along = (b - a).normalized()
    k = d * math.sqrt(2)
    return [(*p, h) for p in (a + along * k, b - along * k, c - along * k, e + along * k)]


def keys(mat, pressed):
    """The keys in their wells: the ones the clip presses apart, by name."""
    arrows, plug = cursor_keys(mat)
    caps = [(key.name, key_solid(key, mat), key.tone) for key in L.KEYS]
    caps += [("return", return_key(mat), "dark"), ("plug", plug, "dark")] + [(name, key, "dark") for name, key in arrows.items()]
    static, moving = [], {}
    for name, key, tone in caps:
        tint(key, mat, tone + "_side")
        key.data.transform(DECK)
        seen_from_above(key, mat, lambda c, n: n.z > 0.9)
        smoothed(key, 38.0)
        if name in pressed:
            moving[name] = key
        else:
            static.append(key)
    return static, moving


# ---- The lid, the cartridge, the switch and the lights ---------------------------------------------------------------

def lid(mat):
    """The lid shut, its origin on its pin: a cover bent down at its front and its back."""
    (x0, x1), (y0, y1), t = L.LID["x"], L.LID["y"], L.LID["t"]
    outline = [(y0, L.LID["front"]), (y0 + t, L.LID["front"]), (y0 + t, L.TOP - t), (y1 - t, L.TOP - t), (y1 - t, L.LID["back"]),
               (y1, L.LID["back"]), (y1, L.TOP), (y0, L.TOP)]
    body = prism_x("lid", outline, x0 + 0.35, x1 - 0.35, mat)
    bevel(body, 0.9, segments=2, angle=40)
    grid(body, 32.0, "x")
    tint(body, mat, "lid")
    seen_from_above(body, mat, lambda c, n: n.z > 0.9 and c.z > L.TOP - 0.5)
    pin = Vector((0.0, *L.LID["pin"]))
    body.data.transform(Matrix.Translation(-pin))
    return smoothed(body, 32.0), pin


def cartridge(mat):
    """The cartridge, its foot's middle at its origin, its front towards the keyboard."""
    w, d, h = L.CART["size"]
    body = box("cartridge", -w / 2, w / 2, -d / 2, d / 2, 0.0, h, mat)
    bevel(body, 1.2, segments=2)
    tint(body, mat, "cart")
    return smoothed(printed(body, mat, "cart", 0.0, h, w, h, lambda co: (co.x + w / 2, co.z), lambda c, n: n.y < -0.9))


def rocker(mat):
    """The power switch's rocker, off, its middle at its origin."""
    y0, y1, z0, z1 = L.SWITCH["rocker"]
    x = L.HALF + L.SWITCH["out"]
    body = box("rocker", x - 1.6, x + 0.9, y0, y1, z0, z1, mat)
    bevel(body, 0.4, segments=1)
    tint(body, mat, "rocker")
    printed(body, mat, "rocker", y0, z1, y1 - y0, z1 - z0, lambda co: (co.y, co.z), lambda c, n: n.x > 0.9)
    middle = Vector((x, (y0 + y1) / 2, (z0 + z1) / 2))
    body.data.transform(Matrix.Translation(-middle))
    return body, middle


def light(name, colour, mat):
    """One of the lights lit: a bar just over its printed window, its middle at its origin; and its place."""
    (x, y), (w, h) = L.LIGHTS[name], L.LIGHTS["size"]
    return tint(box(name + "_light", -w / 2, w / 2, -h / 2, h / 2, 0.05, 0.3, mat), mat, colour), Vector((x, y, L.TOP))
