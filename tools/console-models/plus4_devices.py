"""The Commodore Plus/4 card's other machines (plus4.py builds the card): the 1531 Datassette, its lid, its keys and the cassette,
and Commodore's charcoal monitor, each in its own frame (plus4_layout.DECK and MONITOR have their measurements). Blender's Python.

The 1531 is a low case with big round edges, the cassette's well cut into its silver plate under the lid; the lid is a plate round
its window, hinged at its back; six piano keys stand in the gap at its front. The monitor is a light frame round a dark panel that
slopes in to its 13-inch tube, its badge, its light and two knobs under it. It is cut short behind: from in front that's hardly seen,
and the card's fit takes its depth.
"""

from mathutils import Matrix, Vector

import plus4_layout as L
from amiga import curved, paint, rounded, solid
from amstrad_cpc_computer import split
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean, box
from retro_pc_kit import barrel, cylinder, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
D, M = L.DECK, L.MONITOR


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co)
    gives where a corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


# ---- The Datassette --------------------------------------------------------------------------------------------------

def plan(inset, z):
    """The case's outline from above, inset all round, at z."""
    w, d, _ = D["size"]
    return [(x, y, z) for x, y in rounded(w / 2, d / 2, w - 2 * inset, d - 2 * inset, max(2.0, D["r"] - inset * 0.6), 5)]


def deck_print(obj, mat, keep):
    w, d, _ = D["size"]
    return printed(obj, mat, "deck", 0.0, d, w, d, lambda co: (co.x, co.y), keep)


def datassette(mat):
    """The case with its well and the gap for its keys, what's in the well, and its feet."""
    w, _, h = D["size"]
    body = solid("deck", [plan(9.0, 2.0), plan(3.4, 3.8), plan(0.6, 8.0), plan(0.0, 13.0), plan(0.8, 20.0), plan(3.4, 26.6),
                          plan(7.6, 30.8), plan(12.6, 32.7), plan(17.0, h)], mat)
    x0, x1, _, _ = D["plate"]
    front = D["arm_z"]
    # The front of the plate, square and upright between the round corners.
    nose = box("nose", x0 - 0.4, x1, -1.0, 24.0, 2.0, front, mat)
    bevel(nose, 0.7, segments=1)
    k = D["keys"]
    a, b = k["x"] - 0.5, k["x"] + k["pitch"] * k["count"] + 0.5
    lx0, lx1, ly0, ly1 = D["lid"]
    for part in (body, nose):
        boolean(part, box("gap", a, b, -5.0, k["y"][1] + 0.2, k["z"][0] - 5.0, h + 5.0, mat))
    boolean(nose, box("under", a, b, -5.0, k["y"][1] + 0.2, -5.0, k["z"][0], mat))     # what shows under the keys is the dark case
    boolean(body, box("well", lx0, lx1, ly0, ly1, h - D["well"], h + 5.0, mat))
    grid(body, 40.0, "xy")
    tint(body, mat, "deck")
    deck_print(body, mat, lambda c, n: n.z > 0.9 and c.z > h - 1.5)
    tint(body, mat, "pianofront", lambda c, n: a - 0.1 < c.x < b + 0.1 and c.y < 25.4 and n.z < 0.95 and 4.0 < c.z < h - 0.1)
    tint(body, mat, "dark", lambda c, n: lx0 - 0.1 < c.x < lx1 + 0.1 and ly0 - 0.1 < c.y < ly1 + 0.1 and c.z < h - 0.3 and c.z > 10.0)
    tint(nose, mat, "plate")
    tint(nose, mat, "dark", lambda c, n: a - 0.1 < c.x < b + 0.1 and n.y > -0.5)
    floor = h - D["well"]
    parts = [body, nose]
    for x, y in D["hubs"]:
        hub = solid("hub", [[(x + r * dx, y + r * dy, z) for dx, dy in rounded(0.0, 0.0, 2.0, 2.0, 1.0, 3)]
                            for r, z in ((5.0, floor - 0.5), (5.0, floor + 1.0), (3.0, floor + 1.4), (2.4, floor + 9.0))], mat)
        parts.append(tint(hub, mat, "opening"))
    a, b, c, e = D["sticker"]
    parts.append(tint(box("sticker", a, b, c, e, floor - 0.5, floor + 0.2, mat), mat, "sticker"))
    parts += [tint(box("deck_foot", x - 8.0, x + 8.0, y - 5.0, y + 5.0, 0.0, 3.0, mat), mat, "dark")
              for x in (32.0, w - 32.0) for y in (24.0, 126.0)]
    a, b, c, e = D["button"]
    button = box("button", a, b, c, e, h - 1.0, h + 2.6, mat)
    bevel(button, 0.6, segments=1)
    return parts + [tint(button, mat, "piano")]


def piano(mat):
    """The six keys, by name: each a lever whose top falls away to its nose, its middle at its origin."""
    k, out = D["keys"], {}
    (y0, y1), (z0, z1) = k["y"], k["z"]
    for n, name in enumerate(k["names"]):
        x0, x1 = k["x"] + k["pitch"] * n + 0.45, k["x"] + k["pitch"] * (n + 1) - 0.45
        side = [(y0 + 1.6, z0), (y0, k["nose"] - 1.6), (y0 + 1.4, k["nose"]), (y1 - 3.0, z1), (y1, z1), (y1, z0)]
        key = solid(name, [[(x, y, z) for y, z in side] for x in (x0, x1)], mat)
        bevel(key, 0.5, segments=1, angle=30)
        tint(key, mat, "piano")
        tint(key, mat, "pianofront", lambda c, n_: n_.y < -0.8 and c.z < k["nose"] - 1.0)
        middle = Vector(((x0 + x1) / 2, (y0 + y1) / 2, z1))
        key.data.transform(Matrix.Translation(-middle))
        out[name] = (key, middle)
    return out


def lid(mat):
    """The cassette's lid: the plate round its window, its hinge's middle at its origin."""
    x0, x1, y0, y1 = D["lid_plate"]
    top, t = D["size"][2] + 0.2, D["thick"]
    plate = box("lid", x0, x1, y0, y1, top - t, top, mat)
    bevel(plate, 0.4, segments=1)
    boolean(plate, solid("window", [[(x, y, z) for x, y in D["window"]] for z in (top - t - 2.0, top + 2.0)], mat))
    tint(plate, mat, "front")
    deck_print(plate, mat, lambda c, n: n.z > 0.9)
    rails = [box("rail", x - 1.2, x + 1.2, 68.0, 128.0, top - t - 11.6, top - t + 0.4, mat) for x in (29.4, 134.0)]
    hinge = Vector(((x0 + x1) / 2, y1, top - t))
    for part in [plate] + rails:
        part.data.transform(Matrix.Translation(-hinge))
    return [plate] + [tint(rail, mat, "opening") for rail in rails], hinge


def cassette(mat):
    """The cassette, lying flat, its middle at its origin: its label up, and on its underside too, which shows as it slides in."""
    w, d, t = L.CASSETTE["size"]
    part = box("cassette", -w / 2, w / 2, -d / 2, d / 2, -t / 2, t / 2, mat)
    bevel(part, 1.2, segments=2)
    tint(part, mat, "cassette")
    printed(part, mat, "cassette", -w / 2, d / 2, w, d, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    return printed(part, mat, "cassette", -w / 2, d / 2, w, d, lambda co: (-co.x, co.y), lambda c, n: n.z < -0.9)


# ---- The monitor -----------------------------------------------------------------------------------------------------

def tube(y, grow=0.0):
    """The tube's outline, its sides a little bowed, at y back."""
    x0, x1, z0, z1 = M["tube"]
    c = M["corner"]
    return [(x, y, z) for x, z in barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 2 * c + 2 * grow, z1 - z0 - 2 * c + 2 * grow, M["r"], c, 4, 6)]


def cabinet(mat):
    """The case, the opening to the tube cut into its front, printed."""
    half, foot, high = M["half"], M["foot"], M["height"]
    body = box("cabinet", -half, half, 0.0, M["cabinet"], foot, high, mat)
    bevel(body, 3.0, segments=2)
    x0, x1, z0, z1 = M["opening"]
    outer = [(x, y, z) for y in (-5.0, 0.6) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    boolean(body, solid("step", [outer[:4], outer[4:]], mat))
    ring = barrel((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 6.0, z1 - z0 - 6.0, 3.0, 0.01, 4, 6)
    boolean(body, solid("walls", [[(x, y, z) for x, z in ring] for y in (-5.0, 0.6)] + [tube(M["recess"]), tube(M["recess"] + 14.0)], mat))
    grid(body, 60.0, "xz")
    low, top = L.MONITOR_STRIP
    split(body, top, 2)
    tint(body, mat, "frame")
    front = lambda c, n: n.y < -0.9 and c.y < 1.0  # noqa: E731
    printed(body, mat, "monitor", -half, high, 2 * half, high, lambda co: (co.x, co.z), front)
    printed(body, mat, "strip", -half, top, 2 * half, top - low, lambda co: (co.x, co.z), lambda c, n: front(c, n) and c.z < top)
    return tint(body, mat, "opening", lambda c, n: x0 - 0.1 < c.x < x1 + 0.1 and z0 - 0.1 < c.z < z1 + 0.1 and 0.2 < c.y < 60.0
                and not (n.y < -0.9 and c.y < 1.0))


def monitor(mat, video):
    """The monitor: its parts, and its glass."""
    half, z0, z1, end = M["tail"]
    ring = lambda a, low, high, y: [(x, y, z) for x, z in rounded(0.0, (low + high) / 2, 2 * a, high - low, 12.0, 3)]  # noqa: E731
    tail = solid("tail", [ring(M["half"] - 6.0, M["foot"] + 4.0, M["height"] - 5.0, M["cabinet"] - 1.0),
                          ring(M["half"] - 9.0, M["foot"] + 6.0, M["height"] - 9.0, M["cabinet"] + 40.0), ring(half, z0, z1, end)], mat)
    parts = [cabinet(mat), tint(tail, mat, "deck")]
    parts.append(tint(box("plinth", -M["plinth"], M["plinth"], 12.0, M["cabinet"] + 60.0, 0.0, M["foot"] + 2.0, mat), mat, "deck"))
    for x, z in M["knobs"]:
        knob = cylinder("knob", x, z, M["knob"], -M["knob_out"], 1.0, mat, 20)
        bevel(knob, 1.6, segments=2, angle=50)
        parts.append(tint(knob, mat, "knob"))
    x0, x1, z0, z1 = M["tube"]
    glass = curved("glass", x1 - x0 + 5.0, z1 - z0 + 4.0, M["bulge"], lambda a, b: (a, 1 - b), video, 16, 12)
    glass.data.transform(Matrix.Translation(Vector((0.0, M["recess"] + 3.0, (z0 + z1) / 2))))
    return parts, glass
