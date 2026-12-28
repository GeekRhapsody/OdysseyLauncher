"""The Commodore 64 card's other machines (commodore_64.py builds the card): the 1541 disk drive, its lever, its light and
the floppy, and the 1702 monitor, each in its own frame. Blender's Python.

The 1541 is its case's outline at each height, widest at the seam, its top rounded over at the front and the back
(commodore_64_layout.DRIVE_RINGS); the drive's brown bezel stands in its front, its hollows for the disk's edges, the
fingers and the lever cut into it. The 1702 is its case, the head hanging over the strip with the badge and the button, the
dark frame let into its front with its walls sloping back to the curved tube; its ribbed lid, and the tube's dark
housing.
"""

import math

from mathutils import Matrix, Vector

import commodore_64_layout as L
from amiga import curved, paint, rounded, solid
from card import Atlas, coloured
from mega_drive_cartridge import bevel, boolean, box, join, prism_x
from retro_pc_kit import barrel, cylinder, grid, loft

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def tint(obj, mat, name):
    return coloured(obj, mat, ATLAS, name)


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co)
    gives where a corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


# ---- The 1541 --------------------------------------------------------------------------------------------------------

D = L.DRIVE


def ring(z, side, front, back, r=5.0):
    w, d = D["width"] - 2 * side, D["depth"] - front - back
    return [(x, y, z) for x, y in rounded(D["width"] / 2, front + d / 2, w, d, r, 4)]


def drive(mat):
    """The case, the bezel in its front, the ring round its green light and the rubber feet."""
    case = solid("drive", [ring(*spec) for spec in L.DRIVE_RINGS], mat)
    (b0, b1), (z0, z1) = L.BEZEL["x"], L.BEZEL["z"]
    boolean(case, box("bay", b0 + 0.6, b1 - 0.6, -6.0, 146.0, z0 + 0.6, z1 - 0.6, mat))
    grid(case, 34.0)
    tint(case, mat, "drive")
    tall = D["height"] + 1.0
    printed(case, mat, "drive_top", 0.0, D["depth"], D["width"], D["depth"], lambda co: (co.x, co.y),
            lambda c, n: n.z > 0.45)
    printed(case, mat, "drive_front", 0.0, tall, D["width"], tall, lambda co: (co.x, co.z),
            lambda c, n: n.y < -0.5 and n.z <= 0.45 and c.y < 40.0)
    printed(case, mat, "drive_side", 0.0, tall, D["depth"], tall, lambda co: (co.y, co.z),
            lambda c, n: abs(n.x) > 0.6 and (c.x < 8.0 or c.x > D["width"] - 8.0))
    printed(case, mat, "drive_back", 0.0, tall, D["width"], tall, lambda co: (D["width"] - co.x, co.z),
            lambda c, n: n.y > 0.5 and n.z <= 0.45 and c.y > 330.0)
    inner = lambda c, n: b0 < c.x < b1 and z0 < c.z < z1 and 1.0 < c.y < 150.0  # noqa: E731
    paint(case, mat, ATLAS.swatch("dark"), lambda c, n, name: inner(c, n))
    x, z = L.GREEN["x"], L.GREEN["z"]
    collar = tint(cylinder("collar", x, z, L.GREEN["ring"], 1.0, 8.0, mat, 20), mat, "dark")
    light = tint(cylinder("power", x, z, L.GREEN["r"], 0.2, 8.0, mat, 16, tip=L.GREEN["r"] * 0.6), mat, "green")
    feet = [tint(cylinder_up("foot", fx, fy, 7.0, -L.DRIVE["foot"], 3.0, mat), mat, "dark")
            for fx in (24.0, 176.0) for fy in (28.0, 340.0)]
    return [case, collar, light] + bezel(mat) + feet


def cylinder_up(name, x, y, r, z0, z1, mat, n=14):
    return solid(name, [[(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), z)
                         for k in range(n)] for z in (z0, z1)], mat)


def bezel(mat):
    """The drive's own front: a brown plate with the slot through it, a hollow at each of the slot's ends, one for the
    fingers, its floor sloping in, and two shallower ones behind the lever."""
    (x0, x1), (z0, z1), face = L.BEZEL["x"], L.BEZEL["z"], L.BEZEL["face"]
    plate = box("bezel", x0, x1, face, 26.0, z0, z1, mat)
    bevel(plate, 0.8, segments=1)
    for a, b, low, high in L.LEAD_INS:
        middle = (low + high) / 2
        boolean(plate, loft("lead", [(face - 1.0, rect(a, b, low, high)), (face, rect(a, b, low, high)),
                                     (face + 7.0, rect(a + 1.6, b - 1.6, middle - 1.6, middle + 1.6))], mat))
    (fa, fb, flow, fhigh), (la, lb, llow, lhigh), (ha, hb, hlow, hhigh) = L.POCKET
    boolean(plate, box("behind", ha - 0.5, hb + 0.5, face - 1.0, face + 2.4, hlow, hhigh, mat))
    boolean(plate, box("lamp", la, lb, face - 1.0, face + 3.6, llow, lhigh, mat))
    cut = solid("fingers", [[(x, y, z) for y, z in ((face - 1.0, flow - 0.4), (face + 15.0, 33.0), (face + 15.0, fhigh),
                                                    (face - 1.0, fhigh))] for x in (fa, fb)], mat)
    boolean(plate, cut)
    s0, s1 = L.SLOT["x"]
    boolean(plate, box("slot", s0, s1, face - 1.0, 30.0, *L.SLOT["z"], mat))
    grid(plate, 26.0, "xz")
    tint(plate, mat, "bezel")
    deep = L.SLOT["z"]
    paint(plate, mat, ATLAS.swatch("dark"),
          lambda c, n, name: deep[0] - 0.01 < c.z < deep[1] + 0.01 and s0 - 0.01 < c.x < s1 + 0.01 and c.y > face + 0.5)
    w, h = L.DRIVE_LIGHT["size"]
    x, z = L.DRIVE_LIGHT["x"], L.DRIVE_LIGHT["z"]
    lens = tint(box("lens", x - w / 2, x + w / 2, face + 3.2, face + 5.0, z - h / 2, z + h / 2, mat), mat, "unlit")
    return [plate, lens]


def rect(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def lever(mat):
    """The lever, its pivot at its origin: the round knob standing out of the bezel, and the handle to its right, under
    its middle, as it is while the drive is open."""
    r, out = L.LEVER["knob"], L.LEVER["out"]
    length, thick, stands, under = L.LEVER["handle"]
    knob = cylinder("knob", 0.0, 0.0, r, -out, 0.5, mat, 20)
    bevel(knob, 0.7, segments=2, angle=50)
    handle = box("handle", 0.0, length, -stands, -0.3, under - thick / 2, under + thick / 2, mat)
    bevel(handle, 0.8, segments=2)
    part = tint(join([knob, handle], "lever"), mat, "lever")
    return part, Vector((L.LEVER["x"], L.BEZEL["face"], L.LEVER["z"]))


def drive_light(mat):
    """The red light lit, over its lens."""
    w, h = L.DRIVE_LIGHT["size"]
    part = tint(box("drive_light", -w / 2 - 0.1, w / 2 + 0.1, -0.5, 0.3, -h / 2 - 0.1, h / 2 + 0.1, mat), mat, "lit")
    return part, Vector((L.DRIVE_LIGHT["x"], L.BEZEL["face"] + 3.0, L.DRIVE_LIGHT["z"]))


def floppy(mat):
    """The 5.25-inch floppy, its middle at its origin, lying flat, its leading edge towards +y (into the drive), its
    label up at its trailing edge; and its place in the drive."""
    s, t = L.DISK["size"], L.DISK["thickness"]
    part = box("disk", -s / 2, s / 2, -s / 2, s / 2, -t / 2, t / 2, mat)
    bevel(part, 0.35, segments=1)
    tint(part, mat, "disk")
    printed(part, mat, "floppy", 0.0, s, s, s, lambda co: (co.x + s / 2, co.y + s / 2), lambda c, n: n.z > 0.9)
    printed(part, mat, "floppy_under", 0.0, s, s, s, lambda co: (s / 2 - co.x, co.y + s / 2), lambda c, n: n.z < -0.9)
    return part, Vector((sum(L.SLOT["x"]) / 2, L.DISK["behind"] + s / 2, sum(L.SLOT["z"]) / 2))


# ---- The 1702 --------------------------------------------------------------------------------------------------------

M = L.MONITOR


def middle(x, z):
    """(middle x, middle z, width, height) of a part of its front."""
    return (x[0] + x[1]) / 2, (z[0] + z[1]) / 2, x[1] - x[0], z[1] - z[0]


def case(mat, video):
    """The case, its head hanging over the strip: the dark frame let into its front, the walls to the ledge round the
    tube, the glass; its top and its sides printed."""
    w, h, deep, y1, low = M["width"], M["height"], M["joint"], M["back"], M["base"]
    body = prism_x("case", [(0.0, M["head"]), (deep, M["head"]), (deep, low), (y1, low), (y1, h), (0.0, h)], 0.0, w, mat)
    bevel(body, 2.2, segments=3)
    f, o, s, t = M["frame"], M["opening"], M["ledge"], M["tube"]
    boolean(body, box("frame", *f["x"], -5.0, f["recess"], *f["z"], mat))
    cx, cz, ow, oh = middle(o["x"], o["z"])
    lx, lz, lw, lh = middle(s["x"], s["z"])
    outer, inner = rounded(cx, cz, ow, oh, 3.0, 3), rounded(lx, lz, lw, lh, 7.0, 3)
    boolean(body, loft("walls", [(-5.0, outer), (f["recess"], outer), (s["y"], inner), (deep + 36.0, inner)], mat))
    mx, mz, tw, th = middle(t["x"], t["z"])
    c = t["corner"]
    hole = barrel(mx, mz, tw - 2 * c, th - 2 * c, t["r"], c, 4, 8)
    plate = box("ledge", s["x"][0] - 3.0, s["x"][1] + 3.0, s["y"] - 0.8, t["y"], s["z"][0] - 6.0, s["z"][1] + 6.0, mat)
    boolean(plate, loft("tube", [(s["y"] - 6.0, wider(hole, mx, mz, 1.04)), (t["y"] + 1.0, hole)], mat))
    grid(body, 28.0)
    tint(body, mat, "monitor")
    printed(body, mat, "monitor_top", 0.0, 230.0, w, 230.0, lambda co: (co.x, co.y), lambda n_, n: n.z > 0.7 and n_.z > h - 5.0)
    printed(body, mat, "monitor_side", deep, h, y1 - deep, h, lambda co: (co.y, co.z),
            lambda n_, n: abs(n.x) > 0.7 and not 5.0 < n_.x < w - 5.0)
    x0, x1, z0, z1 = f["x"][0] - 0.1, f["x"][1] + 0.1, f["z"][0] - 0.1, f["z"][1] + 0.1
    paint(body, mat, ATLAS.swatch("frame"),
          lambda n_, n, name: x0 < n_.x < x1 and z0 < n_.z < z1 and 0.3 < n_.y < y1 - 5.0)
    tint(grid(plate, 24.0, "xz"), mat, "frame")
    glass = curved("glass", tw + 4.0, th + 3.0, t["bulge"], lambda a, b: (a, 1 - b), video, 20, 15)
    glass.data.transform(Matrix.Translation((mx, t["y"] + 3.0, mz)))
    return [body, plate], glass


def wider(outline, cx, cz, k):
    return [(cx + (x - cx) * k, cz + (z - cz) * k) for x, z in outline]


def chin(mat):
    """Under the head: the strip sloping out to the door, the badge standing out of it, the button and the sockets."""
    w, low = M["width"], M["base"]
    z0, z1 = M["strip"]["z"]
    strip = prism_x("strip", [(M["strip"]["set"], z1 + 1.0), (1.2, z0), (1.2, low), (30.0, low), (30.0, z1 + 1.0)],
                    1.0, w - 1.0, mat)
    bevel(strip, 1.0, segments=2, angle=60)
    b = M["badge"]
    badge = box("badge", *b["x"], b["y"], 16.0, *b["z"], mat)
    parts = [grid(strip, 26.0, "xz"), badge]
    for part in parts:
        tint(part, mat, "monitor")
        printed(part, mat, "monitor_front", 0.0, 66.0, w, 66.0, lambda co: (co.x, co.z), lambda c, n: n.y < -0.5)
    b = M["button"]
    button = box("button", *b["x"], b["y"], 14.0, *b["z"], mat)
    bevel(button, 0.8, segments=2)
    parts.append(tint(button, mat, "band"))
    for x, z in M["jacks"]:
        parts.append(tint(cylinder("jack", x, z, 2.0, -1.0, 3.0, mat, 10), mat, "steel"))
    return parts


def rest(mat):
    """The ribbed lid, the base the case stands on and the tube's dark housing behind it."""
    w, h, y1, low = M["width"], M["height"], M["back"], M["base"]
    lid = M["lid"]
    (a, b), (c, d), z = lid["x"], lid["y"], lid["z"]
    cover = solid("lid", [[(a, c, h - 2.0), (b, c, h - 2.0), (b, d, h - 2.0), (a, d, h - 2.0)],
                          [(a, c, h), (b, c, h), (b, d, h), (a, d, h)],
                          [(a + 11.0, c + 9.0, z), (b - 11.0, c + 9.0, z), (b - 11.0, d, z), (a + 11.0, d, z)]], mat)
    grid(cover, 34.0, "xy")
    tint(cover, mat, "monitor")
    printed(cover, mat, "monitor_top", 0.0, 230.0, w, 230.0, lambda co: (co.x, co.y), lambda n_, n: n.z > 0.9)
    base = tint(box("base", 14.0, w - 14.0, 12.0, y1 - 10.0, 2.0, low + 1.0, mat), mat, "monitor")
    feet = [tint(cylinder_up("foot", fx, fy, 9.0, 0.0, 3.0, mat), mat, "dark") for fx in (36.0, w - 36.0)
            for fy in (30.0, y1 - 30.0)]
    rear = loft("rear", [(y, rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 14.0, 3))
                         for y, x0, x1, z0, z1 in L.MONITOR["rear"]], mat)
    y, x0, x1, z0, z1 = M["hump"]
    hump = box("hump", x0, x1, 300.0, y, z0, z1, mat)
    for part in (rear, hump):
        bevel(part, 2.0, segments=1, angle=50)
        tint(grid(part, 40.0), mat, "rear")
    printed(hump, mat, "monitor_back", 0.0, z1 - 20.0, 160.0, 120.0, lambda co: (x1 - co.x - 12.0, co.z),
            lambda n_, n: n.y > 0.9)
    return [cover, base, rear, hump] + feet


def monitor(mat, video):
    parts, glass = case(mat, video)
    return parts + chin(mat) + rest(mat), glass
