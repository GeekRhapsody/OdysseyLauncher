"""The Game Gear's moulded surface: how deep its front, its back and its controls are at each point of their plan, and how
a studio's light falls on them. game_gear.py builds its sheets from it and game_gear_print.py draws the light on them, so
the two agree. The measurements are game_gear_layout.py's. numpy only: Blender's Python and the system's alike; every
function takes numbers or arrays of them.

It's a black console on a dark grid: its shape shows only by how the light falls on it. So the light is in its print, as
bright as in a studio photograph where the surface faces a lamp over the viewer's left shoulder, and black elsewhere. It's
in the texture, not in the vertex colours, as the launcher's shader gives a triangle one vertex's colour, not a blend.
"""

import math

import numpy as np

import game_gear_layout as L

LIGHT = np.array((-0.38, -0.55, 0.74)) / math.sqrt(0.38 ** 2 + 0.55 ** 2 + 0.74 ** 2)     # towards the lamp


def mix(a, b, t):
    return a + (b - a) * t


def ramp(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def nearest(points, x, z, closed=False):
    """How far each point is from a line, and the ends of the segment of it that's nearest: distance, (x0, z0, x1, z1)."""
    line = np.array(points if not closed else [points[-1]] + list(points), dtype=float)
    p, d = line[:-1], np.diff(line, axis=0)
    x, z = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(z, dtype=float))
    far, ends = [], []
    for part in np.array_split(np.stack([x.ravel(), z.ravel()], axis=1), x.size // 1000 + 1):
        t = np.clip(((part[:, None] - p) * d).sum(-1) / (d * d).sum(-1), 0.0, 1.0)
        gap = ((p + d * t[..., None] - part[:, None]) ** 2).sum(-1)
        at = gap.argmin(1)
        far.append(np.sqrt(gap[np.arange(len(at)), at]))
        ends.append(np.concatenate([p[at], p[at] + d[at]], axis=1))
    return np.concatenate(far).reshape(x.shape), np.concatenate(ends).T.reshape((4,) + x.shape)


def within(outline, x, z):
    """Whether each point is inside a closed outline."""
    hit = np.zeros(np.shape(x), dtype=bool)
    for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]):
        if z0 != z1:
            hit ^= ((z0 > z) != (z1 > z)) & (x < x0 + (x1 - x0) * (z - z0) / (z1 - z0))
    return hit


def side_of(line, x, z):
    """Each point's distance from an open line, positive on its left."""
    best, (x0, z0, x1, z1) = nearest(line, x, z)
    return np.where((x1 - x0) * (z - z0) - (z1 - z0) * (x - x0) > 0, best, -best)


# ---- The plan ----------------------------------------------------------------------------------------------------------

def case_outline():
    """The outline with the two points where the island's groove meets the top edge in it, and their places in it."""
    points, out = L.outline(), []
    for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1]):
        out.append((x0, z0))
        for x in (L.ISLAND_TOP, -L.ISLAND_TOP):
            if z0 > 100 and x1 < x < x0:
                out.append((x, z0 + (z1 - z0) * (x - x0) / (x1 - x0)))
    return out, *(next(i for i, p in enumerate(out) if p[0] == x) for x in (L.ISLAND_TOP, -L.ISLAND_TOP))


def open_loop(points, per=2):
    """A smooth line through points, from the first to the last."""
    return L.smooth_loop(points, per)[:per * (len(points) - 1) + 1]


OUTLINE, RIGHT, LEFT = case_outline()
DEEP = (88.0, 18.0, 94.0)                                  # |x| under, z between: further in than the edges reach
GROOVE = open_loop([OUTLINE[LEFT]] + [(-x, z) for x, z in L.ISLAND_HALF[::-1]] + L.ISLAND_HALF[1:] + [OUTLINE[RIGHT]])
ISLAND = GROOVE + OUTLINE[RIGHT + 1:LEFT]
HOLLOW = L.smooth_loop(L.HOLLOW, 2)
CRESCENT = open_loop([(-65.6, 80.0)] + L.CRESCENT + [(-97.0, 34.4)])


def top_edge(x):
    """The height of the top edge at x."""
    points = [p for p in L.HALF if p[1] > 100.0][::-1]
    return float(np.interp(abs(x), [p[0] for p in points], [p[1] for p in points]))


# ---- The depths --------------------------------------------------------------------------------------------------------

def edge_of(x, z, reach):
    """How far a point is from the outline, how far in the rounded edge reaches there, and which way it faces. Well inside
    (DEEP), where nothing depends on how far, it's just 20 mm, which saves most of the work on a grid."""
    x, z = np.broadcast_arrays(np.asarray(x, dtype=float), np.asarray(z, dtype=float))
    half, low, high = DEEP
    near = (np.abs(x) > half) | (z < low) | (z > high)
    best, ends = np.full(x.shape, 20.0), np.ones((4,) + x.shape) * np.array((0.0, 0.0, 1.0, 0.0)).reshape((4,) + (1,) * x.ndim)
    best[near], ends[:, near] = nearest(OUTLINE, x[near], z[near], closed=True)
    x0, z0, x1, z1 = ends
    n = np.hypot(x1 - x0, z1 - z0)
    nx, nz = (z1 - z0) / n, (x0 - x1) / n                  # outwards, the outline running anticlockwise
    return best, reach["side"] * nx * nx + np.where(nz > 0, reach["top"], reach["bottom"]) * nz * nz, (nx, nz)


def rounded(face, rim, x, z, reach):
    """The face's depth, falling away to the belt's edge (rim) at the outline in a quarter of an ellipse."""
    t, a, _ = edge_of(x, z, reach)
    return face + (rim - face) * (1 - np.sqrt(1 - np.clip(1 - t / a, 0.0, 1.0) ** 2))


def plate_depth(x):
    """The grips' upper plates: falling away outwards, 1 mm in every 7, level beside the island."""
    return np.maximum(np.where(np.asarray(x) > 0, -2.0, -0.95), 0.15 * (np.abs(x) - 83.0))


def swell_depth(x):
    """The swelling along the bottom: 4.2 mm in front of the lens across the middle, falling away to the ends."""
    u = np.abs(x) / 87.7
    return np.where(u < 1, -4.2 * (1 - u ** 6), 0.29 * (np.abs(x) - 87.7))


def swollen(x, z):
    """The swelling, rising out of the island's groove."""
    width = mix(9.0, 4.5, ramp((np.abs(x) - 38.0) / 20.0))
    return mix(-1.2, swell_depth(x), ramp(nearest(GROOVE, x, z)[0] / width))


def left_grip(x, z):
    px, pz = L.DPAD["at"]
    top = plate_depth(x) + 0.8 * ramp((17.8 - np.hypot(x - px, z - pz)) / 4.6)     # with the dish round the D-pad
    ridge = mix(swollen(x, z), plate_depth(x), ramp((z - 54.0) / 20.0))
    return mix(ridge, top, ramp(-side_of(CRESCENT, x, z) / 4.4))


def right_grip(x, z):
    a, b = (59.6, 41.6), (98.6, 75.4)                      # the hollow's length: the plate above it, the swelling below
    above = ((b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0])) / math.dist(a, b)
    face = mix(swollen(x, z), plate_depth(x), ramp(0.5 + above / 9.0) * ramp((z - 38.0) / 16.0))
    floor = np.maximum(-1.9, 0.145 * (x - 86.0)) + 0.3
    steep = np.maximum(ramp(0.5 + above / 6.0), ramp((71.0 - x) / 9.0))
    deep = ramp(nearest(HOLLOW, x, z, closed=True)[0] / mix(7.5, 2.4, steep))
    return np.where(within(HOLLOW, x, z), mix(face, floor, deep), face)


def front_depth(x, z):
    """The matt front round the island."""
    face = np.where(np.asarray(x) < 0, left_grip(x, z), right_grip(x, z))
    return rounded(face, L.BELT[0], x, z, L.ROUND)


def island_depth(x, z):
    return rounded(L.ISLAND_FACE, L.BELT[0], x, z, L.ROUND)


def valley(z):
    """Half the width of the back's sunk middle at a height."""
    return np.interp(z, [p[1] for p in L.VALLEY], [p[0] for p in L.VALLEY])


def back_depth(x, z):
    x = np.abs(x)
    sunk = ramp((valley(z) - x) / 5.0) * (1 - ramp((x - 34.0) / 6.0) * ramp((np.asarray(z) - 60.0) / 32.0))
    return rounded(mix(L.BACK, L.PANEL, sunk), L.BELT[1], x, z, L.BACK_ROUND)


def dpad_depth(x, z):
    """The D-pad: a dished disc, the quarters between its cross's arms a step lower."""
    d = L.DPAD
    u, v = np.asarray(x) - d["at"][0], np.asarray(z) - d["at"][1]
    low = np.minimum(np.abs(u), np.abs(v)) - d["arm"]
    return mix(d["face"], d["rim"], (u * u + v * v) / d["r"] ** 2) + d["step"] * ramp(low / 0.8)


def button_depth(r):
    """1 and 2 at r from their middle: a dish inside a rounded rim."""
    b = L.BUTTON
    rim = b["r"] - 0.8
    return b["top"] + np.where(np.asarray(r) < rim, b["dish"] * (1 - (np.asarray(r) / rim) ** 2), 1.1 * (np.maximum(r - rim, 0) / 0.8) ** 2)


# ---- The light ---------------------------------------------------------------------------------------------------------

def turned_out(normal, x, z, face, edge):
    """Normals with those within edge of the outline turned outwards: there the surface runs down to the belt, more steeply
    than any step across it shows."""
    t, _, (ox, oz) = edge_of(x, z, L.ROUND)
    at = (t < edge) | ~within(OUTLINE, x, z)
    return np.where(at, 0.97 * ox, normal[0]), np.where(at, 0.25 * face, normal[1]), np.where(at, 0.97 * oz, normal[2])


def normals(depth, x, z, face=-1.0, e=0.7):
    """The surface's normals where depth(x, z) is a front (face -1, towards the viewer) or a back (1): (x, y, z) arrays,
    from a step of e either side, less near the outline, where it curves faster."""
    e = np.minimum(e, 0.12 + 0.25 * edge_of(x, z, L.ROUND)[0])
    dx = (depth(x + e, z) - depth(x - e, z)) / (2 * e)
    dz = (depth(x, z + e) - depth(x, z - e)) / (2 * e)
    n = np.sqrt(1 + dx * dx + dz * dz)
    return turned_out((-face * dx / n, face / n, -face * dz / n), x, z, face, 0.2)


def studio(normal, black, start, full):
    """How bright the plastic is: black of its colour where it faces away from the lamp, all of it where it faces it
    squarely (start and full: how squarely, as the cosine), some where it turns towards the sides or the floor, so that
    the case's outline shows against a dark background."""
    nx, ny, nz = normal
    lit = ramp((nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2] - start) / (full - start))
    rim = 0.6 * ramp((np.abs(nx) - 0.55) / 0.42) + 0.22 * ramp((-nz - 0.5) / 0.5)
    return black + (1 - black) * np.minimum(1.0, lit + rim)
