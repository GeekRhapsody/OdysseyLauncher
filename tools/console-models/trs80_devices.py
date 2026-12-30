"""The TRS-80 card's other machines (trs80.py builds the card): the Video Display, and the cassette recorder with its lid, its keys and
the cassette, each in its own frame (trs80_layout.DISPLAY and RECORDER have their measurements). Blender's Python.

The display is the TRS-80's first, made by RCA: a silver case, open at its front and top, round a black front that rolls over into a brown
metal lid; the tube at its left, the badge's panel at its right. Its case rises and narrows towards its back, whose cover is by eye. The
recorder is the Realistic CTR-80, without its maker's name: a black case on a narrower foot, the loudspeaker's holes at its back, the
lid between two steel strips, hinged at its back, and six keys, RECORD's red.
"""

from mathutils import Matrix, Vector

import trs80_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured
from mega_drive_cartridge import arc, bevel, boolean, box, prism_x
from retro_pc_kit import barrel, cylinder, grid

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
D, R = L.DISPLAY, L.RECORDER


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


# ---- The display -----------------------------------------------------------------------------------------------------

def upright(name, outline, y0, y1, mat):
    """A solid from an outline seen from the front, (x, z), between two depths."""
    return solid(name, [[(x, y, z) for x, z in outline] for y in (y0, y1)], mat)


def window(box_, r):
    x0, x1, z0, z1 = box_
    return rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, r, 5)


def from_front(obj, mat, keep):
    return printed(obj, mat, "display", -D["half"], 311.7, 2 * D["half"], 311.7, lambda co: (co.x, co.z), keep)


def shell(mat):
    """The silver case: its ends' outline drawn in towards its back, open at its front and its top."""
    half, high, r = D["half"], D["front_h"], D["corner"]
    outline = ([(0.0, 5.0)] + arc(r, high - r + 0.6, r, 180, 95, 5) + [(D["top_y"], D["back_h"]), (267.6, 6.0), (262.0, 0.0), (5.0, 0.0)])
    case = prism_x("shell", outline, -half, half, mat)
    x0, x1, z0, _ = D["opening"]
    boolean(case, upright("opening", window((x0, x1, z0, 420.0), D["opening_r"]), -5.0, D["lid"][3], mat))
    grid(case, 60.0, "y")
    for v in case.data.vertices:
        v.co.x *= 1 - (1 - D["back_half"] / half) * max(0.0, v.co.y) / 267.6
    tint(case, mat, "dispside")
    tint(case, mat, "display", lambda c, n: n.z > 0.5 or c.y > 0.1 and n.y < -0.3)
    cut = lambda c, n: abs(c.x) < 199.5 and 0.3 < c.y < D["lid"][3] + 0.5 and c.z > z0 - 0.5 and n.z < 0.99  # noqa: E731
    tint(case, mat, "black", cut)
    tint(case, mat, "lid", lambda c, n: cut(c, n) and n.y < -0.9)
    tint(case, mat, "ledge", lambda c, n: abs(c.x) < 199.5 and 0.3 < c.y < D["lid"][3] and c.z < z0 + 15.0 and n.z > 0.3)
    return from_front(case, mat, lambda c, n: n.y < -0.6 and c.y < r)


def insert(mat):
    """The black front, rolling over into the lid: the tube's hollow at its left, the badge's panel standing out at its right."""
    front, (x0, x1, low, _) = D["sunk"], D["opening"]
    _, _, lid0, lid1 = D["lid"]
    roll = arc(front + 10.0, 274.6, 10.0, 180, 85, 5)
    face = prism_x("front", [(front, low - 0.4)] + roll + [(lid1, 291.6), (lid1, low - 0.4)], x0 + 0.4, x1 - 0.4, mat)
    a, b, c, e = D["tube"]
    s = D["swell"]
    deep = front + D["recess"]
    tube = lambda y: [(x, y, z) for x, z in barrel((a + b) / 2, (c + e) / 2, b - a - 2 * s, e - c - 2 * s, D["tube_r"], s, 4, 6)]  # noqa: E731
    m0, m1, m2, m3 = D["mask"]
    outer = lambda y: [(x, y, z) for x, z in barrel((m0 + m1) / 2, (m2 + m3) / 2, m1 - m0, m3 - m2, D["mask_r"], 0.01, 4, 6)]  # noqa: E731
    boolean(face, solid("hollow", [outer(front - 4.0), outer(front + 0.4), tube(deep), tube(deep + 20.0)], mat))
    grid(face, 60.0, "xz")
    tint(face, mat, "black")
    tint(face, mat, "blackfront", lambda c_, n: n.y < -0.5)
    from_front(face, mat, lambda c_, n: n.y < -0.5 and c_.y < front + 9.0)
    inside = lambda c_, n: m0 < c_.x < m1 and m2 < c_.z < m3 and front + 0.05 < c_.y < 60.0 and n.y < 0.5  # noqa: E731
    tint(face, mat, "mask", inside)
    tint(face, mat, "masklow", lambda c_, n: inside(c_, n) and n.z > 0.35)
    tint(face, mat, "lid", lambda c_, n: n.z > 0.9 and c_.z > 280.0 and c_.y > lid0 and abs(c_.x) < D["lid"][1])
    panel = upright("panel", window(D["panel"], D["panel_r"]), front - 2.2, front + 1.0, mat)
    bevel(panel, 0.8, segments=1)
    tint(panel, mat, "blackfront")
    return [face, from_front(panel, mat, lambda c_, n: n.y < -0.9)]


def display(mat, video):
    """The display's parts, and its glass."""
    front, z = D["sunk"], D["knob_z"]
    half, high = D["plinth"]
    cover = solid("cover", [[(x * w, y, h) for x, h in ((-1, low), (1, low), (1, top), (-1, top))]
                            for y, w, low, top in ((205.0, 172.0, 14.0, 276.0), (258.0, 160.0, 14.0, 262.0), (D["depth"], 118.0, 34.0, 214.0))], mat)
    bevel(cover, 8.0, segments=2, angle=30)
    parts = [shell(mat)] + insert(mat) + [tint(cover, mat, "dispside")]
    parts.append(tint(box("plinth", -half, half, 24.0, 240.0, -high, 1.0, mat), mat, "dispside"))
    x, up, ring, button = D["power"]
    parts.append(tint(cylinder("ring", x, up, ring, front - 4.6, front + 1.0, mat, 20, ring - 1.6), mat, "metal"))
    parts.append(tint(cylinder("button", x, up, button + 0.8, front - 7.6, front, mat, 16, button), mat, "button"))
    for x, _ in D["knobs"]:
        knob = tint(cylinder("knob", x, z, D["knob_r"], -11.0, 1.0, mat, 18, D["knob_r"] - 0.8), mat, "metal")
        parts += [knob, tint(cylinder("cap", x, z, 4.4, -11.6, -9.0, mat, 14), mat, "black")]
    a, b, c, e = D["tube"]
    glass = curved("glass", b - a + 5.0, e - c + 5.0, D["bulge"], lambda i, j: (i, 1 - j), video, 16, 12)
    glass.data.transform(Matrix.Translation(Vector(((a + b) / 2, front + D["recess"] + 4.0, (c + e) / 2))))
    for part in parts + [glass]:
        part.data.transform(Matrix.Translation((0.0, 0.0, high)))
    return parts, glass


# ---- The recorder ----------------------------------------------------------------------------------------------------

def from_above(obj, mat, keep):
    return printed(obj, mat, "recorder", -R["half"], R["depth"], 2 * R["half"], R["depth"], lambda co: (co.x, co.y), keep)


def top_height(y):
    """The recorder's top, off the table: level at its back, falling towards its keys."""
    (z0, z1), a, b = (R["low"], R["high"]), 62.0, 140.0
    return z0 + (57.6 - z0) * y / a if y < a else 57.6 + (z1 - 57.6) * min(1.0, (y - a) / (b - a))


def slab(name, rings, mat):
    """A solid through rounded rectangles: each its height, half its width, its front and its back."""
    return solid(name, [[(x, y, z) for x, y in rounded(0.0, (f + b) / 2, 2 * h, b - f, 5.0, 3)] for z, h, f, b in rings], mat)


def recorder(mat):
    """The case, its well under the lid, and what's in it."""
    d, half = R["depth"], R["half"]
    z0, z1 = R["band"]
    foot = slab("foot", [(2.0, R["foot_half"], 12.0, d - 12.0), (z0, R["foot_half"] + 4.0, 7.0, d - 6.0)], mat)
    band = slab("band", [(z0, half - 1.0, 1.0, d - 1.0), (z0 + 2.0, half, 0.0, d), (z1, half, 0.0, d)], mat)
    side = [(0.6, z1 - 1.0)] + [(y, top_height(y)) for y in (0.6, 62.0, 140.0)] + [(d - 4.0, R["high"]), (d - 0.6, z1 - 1.0)]
    body = prism_x("body", side, -half + 1.0, half - 1.0, mat)
    for v in body.data.vertices:
        v.co.x *= 1 - 0.09 * max(0.0, v.co.z - z1) / (R["high"] - z1)
    bevel(body, 1.6, segments=2, angle=30)
    k = R["keys"]
    end = k["x0"] + 6 * k["pitch"]
    boolean(body, box("gap", k["x0"] - 0.8, end + 0.8, -3.0, k["y"][1] + 1.0, k["z"][0] - 5.0, 90.0, mat))
    boolean(band, box("gap", k["x0"] - 0.8, end + 0.8, -3.0, k["y"][1] + 1.0, k["z"][0] - 5.0, 90.0, mat))
    a, b, c, e = R["well"]
    boolean(body, box("well", a, b, c, e, R["floor"], 90.0, mat))
    for part, colour in ((foot, "dark"), (band, "recside"), (body, "recside")):
        tint(part, mat, colour)
    from_above(body, mat, lambda c_, n: n.z > 0.7 and c_.z > 44.5 and not (a < c_.x < b and c < c_.y < e))
    tint(body, mat, "floor", lambda c_, n: a - 0.2 < c_.x < b + 0.2 and c - 0.2 < c_.y < e + 0.2 and c_.z < 61.0 and (n.z > 0.9 or abs(n.z) < 0.1))
    parts = [foot, band, body]
    for x, y in R["hubs"]:
        parts.append(tint(solid("hub", [[(x + r * i, y + r * j, z) for i, j in ((1, 0.4), (0.4, 1), (-0.4, 1), (-1, 0.4), (-1, -0.4),
                                                                                (-0.4, -1), (0.4, -1), (1, -0.4))]
                                        for r, z in ((4.2, R["floor"] - 0.5), (4.2, R["floor"] + 1.0), (2.4, R["floor"] + 9.0))], mat), mat, "steel"))
    parts.append(tint(box("sticker", -8.0, 8.0, 88.0, 99.0, R["floor"] - 1.0, R["floor"] + 0.3, mat), mat, "orange"))
    x, z, up = R["handle"]
    bar = box("handle", -x, x, -5.0, 1.0, z, up, mat)
    bevel(bar, 1.2, segments=2)
    tint(bar, mat, "steel")
    return parts + [tint(bar, mat, "steelfront", lambda c_, n: n.y < -0.5)]


def piano(mat):
    """The six keys, by name: each a sloping black block, RECORD's red, its middle at its origin."""
    k, out = R["keys"], {}
    (y0, y1), (z0, _) = k["y"], k["z"]
    for n, name in enumerate(k["names"]):
        x = k["x0"] + k["pitch"] * (n + 0.5)
        side = [(y0, z0), (y0, top_height(y0) - 3.0), (y0 + 2.0, top_height(y0) - 0.6), (y1, top_height(y1) + 1.0), (y1, z0)]
        key = prism_x(name, side, x - k["w"] / 2, x + k["w"] / 2, mat)
        bevel(key, 0.6, segments=1, angle=30)
        tint(key, mat, "red" if name == "RECORD" else "reckey")
        middle = Vector((x, (y0 + y1) / 2, z0))
        key.data.transform(Matrix.Translation(-middle))
        out[name] = (key, middle)
    return out


def lid(mat):
    """The cassette's lid: a frame round its clear window, its hinge's middle at its origin, lying on the case's top."""
    x0, x1, y0, y1 = R["lid"]
    t, tilt = R["thick"], (top_height(y1) - top_height(y0)) / (y1 - y0)
    plate = box("lid", x0, x1, y0, y1, -0.6, t - 0.6, mat)
    bevel(plate, 0.4, segments=1)
    a, b, c, e = R["window"]
    boolean(plate, box("window", a, b, c, e, -5.0, 5.0, mat))
    tint(plate, mat, "rectop")
    from_above(plate, mat, lambda c_, n: n.z > 0.9)
    hinge = Vector((0.0, y1, top_height(y1)))
    for v in plate.data.vertices:
        v.co.z += (v.co.y - y1) * tilt
        v.co.y -= y1
    return plate, hinge


def cassette(mat):
    """The cassette, lying flat, its middle at its origin: its label up."""
    w, d, t = L.CASSETTE["size"]
    part = box("cassette", -w / 2, w / 2, -d / 2, d / 2, -t / 2, t / 2, mat)
    bevel(part, 1.2, segments=2)
    tint(part, mat, "cassette")
    return printed(part, mat, "cassette", -w / 2, d / 2, w, d, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
