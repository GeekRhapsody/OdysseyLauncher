"""The BBC Micro card's other machines (bbcmicro.py builds the card): the Viglen twin disc drive with its levers and its light, the
Microvitec Cub, and the floppy, each in its own frame (bbcmicro_layout.py has the measurements). Blender's Python.

The drive is a plain box with its two half-height fronts let into it, a slot in each and a lever that turns down over the slot. The
Cub's bezel stands in front of a groove and a frame, its steel case behind them; its face lies in behind its rim, the tube's curved
glass in the opening in it; the badge and the lit power button stand out at its foot. Fronts, sides and words are printed
(bbcmicro_print.py).
"""

import math

from mathutils import Matrix

import bbcmicro_layout as L
from amiga import curved, rounded
from bbcmicro_computer import printed, tint
from card import smoothed
from mega_drive_cartridge import bevel, boolean, box, join
from retro_pc_kit import barrel, cylinder, grid, slab

D, M = L.DRIVE, L.MONITOR
W, DEEP, TALL = D["size"]


# ---- The Viglen ------------------------------------------------------------------------------------------------------

def drive(mat):
    """The drive: its solids but for drive 0's lever."""
    shell = slab("drive", rounded(0.0, TALL / 2, W, TALL, D["r"], 3), 0.0, DEEP, mat)
    f, slot = D["front"], D["slot"]
    (z0, z1), y = f["z"], f["deep"]
    boolean(shell, slab("front", rounded(0.0, (z0 + z1) / 2, 2 * f["half"], z1 - z0, 1.0, 2), -5.0, y, mat))
    for n in (0, 1):
        foot = z0 + n * D["tall"]
        boolean(shell, box("slot", -slot["half"], slot["half"], -5.0, slot["deep"] if n == 0 else 12.0, foot + slot["z"][0], foot + slot["z"][1], mat))
    tint(grid(shell, 30.0), mat, "viglen")
    printed(shell, mat, "vig", (W, TALL), lambda co: (co.x + W / 2, TALL - co.z), lambda c, n: n.y < -0.5 and c.y < y + 0.1)
    tint(shell, mat, "viglen_front", lambda c, n: abs(n.y) < 0.5 and c.y < y and abs(c.x) < f["half"] + 0.1 and z0 - 0.1 < c.z < z1 + 0.1)
    tint(shell, mat, "black", lambda c, n: c.y > y + 0.1 and abs(c.x) < slot["half"] + 0.1 and any(
        z0 + k * D["tall"] + slot["z"][0] - 0.1 < c.z < z0 + k * D["tall"] + slot["z"][1] + 0.1 for k in (0, 1)))
    second = lever(mat)
    second.data.transform(Matrix.Translation(hub(1)))
    feet = [tint(box("foot", x - 7.0, x + 7.0, b - 7.0, b + 7.0, -D["feet"], 0.5, mat), mat, "foot") for x in (-58.0, 58.0) for b in (20.0, 224.0)]
    return [smoothed(shell, 32.0), second] + feet


def hub(n):
    """Where drive n's lever turns, in the drive's frame."""
    x, z, _ = D["hub"]
    return x, D["front"]["deep"], D["front"]["z"][0] + n * D["tall"] + z


def lever(mat):
    """A drive's lever, open (its handle to the right), its axle at its origin on the front's face."""
    r, reach = D["hub"][2], D["handle"]
    axle = cylinder("axle", 0.0, 0.0, r, -8.0, 0.0, mat, n=16)
    handle = slab("handle", [(-4.0, -4.6), (reach - 3.0, -2.6), (reach, -0.8), (reach, 2.2), (reach - 2.0, 3.6), (-3.0, 5.0)], -11.0, -5.0, mat)
    bevel(handle, 0.8, segments=1)
    for part in (axle, handle):
        tint(part, mat, "lever")
    mark = tint(box("mark", 8.0, reach - 2.0, -11.2, -10.8, -0.1, 1.1, mat), mat, "mark")
    return smoothed(join([axle, handle, mark], "lever"), 32.0)


def lamp(mat):
    """Drive 0's light, lit: a sliver in front of its window; and where it is in the drive."""
    x0, x1, z0, z1 = D["lamp"]
    half, tall = (x1 - x0) / 2 + 0.4, (z1 - z0) / 2 + 0.4
    part = tint(box("lamp", -half, half, -0.5, 0.0, -tall, tall, mat), mat, "lamp")
    return part, ((x0 + x1) / 2, D["front"]["deep"], D["front"]["z"][0] + (z0 + z1) / 2)


# ---- The Cub ---------------------------------------------------------------------------------------------------------

def bezel(mat):
    """The bezel's front frame, its face in behind its rim, the opening for the tube."""
    r, o = M["recess"], M["opening"]
    (z0, z1), (w, h) = r["z"], o["size"]
    front = slab("bezel", rounded(0.0, M["tall"] / 2, 2 * M["half"], M["tall"], M["r"], 3), 0.0, M["lip"], mat)
    bevel(front, 1.6, segments=2, angle=60)
    boolean(front, slab("recess", rounded(0.0, (z0 + z1) / 2, 2 * r["half"], z1 - z0, r["r"], 3), -5.0, r["deep"], mat))
    boolean(front, slab("opening", barrel(0.0, o["z"], w, h, o["r"], o["swell"]), -5.0, 60.0, mat))
    tint(grid(front, 32.0, "xz"), mat, "bezel")
    printed(front, mat, "bezel", (2 * M["half"], M["tall"]), lambda co: (co.x + M["half"], M["tall"] - co.z), lambda c, n: n.y < -0.4)
    tint(front, mat, "black", lambda c, n: c.y > r["deep"] + 0.1 and abs(c.x) < w / 2 + o["swell"] + 1.0 and abs(c.z - o["z"]) < h / 2 + o["swell"] + 1.0)
    return front


def tube(mat, video):
    """The glass, and the dark behind its edges."""
    g, z = M["glass"], M["opening"]["z"]
    w, h = g["size"]
    glass = curved("glass", w, h, g["bulge"], lambda u, v: (u, 1 - v), video, 20, 14)
    glass.data.transform(Matrix.Translation((0.0, g["y"], z)))
    return tint(box("tube", -w / 2, w / 2, g["y"] + 0.6, g["y"] + 2.0, z - h / 2, z + h / 2, mat), mat, "black"), glass


def housing(mat):
    """What's behind the bezel: the groove, the frame and the steel case."""
    f, c, (inset, end) = M["flange"], M["case"], M["groove"]
    groove = box("groove", -M["half"] + inset, M["half"] - inset, M["lip"] - 1.0, end, inset, M["tall"] - inset, mat)
    frame = slab("frame", rounded(0.0, sum(f["z"]) / 2, 2 * f["half"], f["z"][1] - f["z"][0], M["r"], 3), end - 1.0, f["y"] + 1.0, mat)
    body = box("case", -c["half"], c["half"], f["y"], c["y"], *c["z"], mat)
    bevel(body, 1.8, segments=2)
    tint(groove, mat, "groove")
    tint(grid(frame, 34.0, "xz"), mat, "bezel")
    tint(grid(body, 34.0), mat, "cub")
    tint(body, mat, "bezel", lambda p, n: n.y < -0.3 and p.y < f["y"] + 3.0)   # a pale edge there breaks into dots
    size = (c["y"] - f["y"], c["z"][1] - c["z"][0])
    printed(body, mat, "cub_side", size, lambda co: (co.y - f["y"], c["z"][1] - co.z), lambda p, n: abs(n.x) > 0.7)
    return [groove, frame, body]


def monitor(mat, video):
    """The Cub's solids, and its glass."""
    b, k, back = M["badge"], M["light"], M["recess"]["deep"]
    (x0, x1), (z0, z1) = b["x"], b["z"]
    behind, glass = tube(mat, video)
    badge = box("badge", x0, x1, -b["out"], back + 1.0, z0, z1, mat)
    bevel(badge, 0.6, segments=1)
    tint(badge, mat, "groove")
    printed(badge, mat, "badge", (x1 - x0, z1 - z0), lambda co: (co.x - x0, z1 - co.z), lambda c, n: n.y < -0.9)
    collar = tint(box("collar", k["x"] - k["half"] - 1.4, k["x"] + k["half"] + 1.4, -0.8, back + 1.0, k["z"] - k["half"] - 1.4, k["z"] + k["half"] + 1.4,
                      mat), mat, "groove")
    light = box("light", k["x"] - k["half"], k["x"] + k["half"], -k["out"], 1.0, k["z"] - k["half"], k["z"] + k["half"], mat)
    bevel(light, 0.6, segments=1)
    tint(light, mat, "lamp")
    feet = [tint(cylinder("foot", 0.0, 0.0, 12.0, -M["feet"], 8.0, mat, n=16), mat, "foot") for _ in range(4)]
    for foot, (x, y) in zip(feet, ((-126.0, 30.0), (126.0, 30.0), (-126.0, 126.0), (126.0, 126.0))):
        foot.data.transform(Matrix.Translation((x, y, M["case"]["z"][0])) @ Matrix.Rotation(math.radians(-90), 4, "X"))
    return [smoothed(part, 32.0) for part in [bezel(mat), behind, badge, collar, light] + housing(mat) + feet], glass


# ---- The floppy ------------------------------------------------------------------------------------------------------

def floppy(mat):
    """The floppy, its middle at its origin, lying flat, the edge that goes in first towards +y, its label up."""
    s, t = L.DISK["size"], L.DISK["thick"]
    jacket = box("floppy", -s / 2, s / 2, -s / 2, s / 2, -t / 2, t / 2, mat)
    bevel(jacket, 0.4, segments=1)
    tint(jacket, mat, "jacket")
    printed(jacket, mat, "disk_top", (s, s), lambda co: (co.x + s / 2, s / 2 - co.y), lambda c, n: n.z > 0.9)
    printed(jacket, mat, "disk_bottom", (s, s), lambda co: (s / 2 - co.x, s / 2 - co.y), lambda c, n: n.z < -0.9)
    return smoothed(jacket)
