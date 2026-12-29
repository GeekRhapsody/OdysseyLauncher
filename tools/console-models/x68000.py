"""The console theme's X68000 system model (godot/themes/console/models/systems/x68000.glb): Sharp's X68000 (CZ-600C, 1987) in
office grey, its handle up; behind it its display, in front its keyboard and its mouse.

Built in Blender from the real machine's measurements (x68000_layout.py has them, and the photographs they come from). A tower is
its plan drawn up, its front's scoop cut out of it; the plinth is a plan too, drawn in where the red switch stands. The keyboard's
side runs across its width, its keys tapering to their printed tops; the display is a loft from its bezel back, the glass in its
sloping frame; the mouse is its tapering body and its dome. relief.shade() bakes how much of the sky each corner sees, and the
light falls off down the towers and the display. The printing is one texture drawn by x68000_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays
the theme's video for it there (godot/themes/console/videos/x68000.mp4, drawn by x68000_video.py), starting it again each time the
clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the game's title.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the
viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the disk (in the drive, shrunk to
nothing), drive 0's lamps and the keys the clip presses.

The `focused` clip (10 s, looping; its timing is x68000_layout.py's, which the video follows frame for frame): the game's played
on the keys; the drive pushes its disk out by itself, as the real one does, and it's taken away; a disk goes in, the drive drawing
in its last part, its lamp flickers red while Human68k starts, and the game's title is back.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/x68000_print.py artifacts/made-up-games artifacts/x68000
    python tools/console-models/x68000_video.py artifacts/made-up-games godot/themes/console/videos/x68000.mp4
    blender -b --factory-startup --python tools/console-models/x68000.py -- artifacts/x68000 godot/themes/console/models/systems/x68000.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugs  # noqa: E402
import x68000_layout as L  # noqa: E402
from amiga import curved, paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from relief import lathe, shade  # noqa: E402
from retro_pc_kit import grid, tube  # noqa: E402

TILT_YAW = -16.0     # degrees about the vertical: the right end comes towards the viewer
TILT_PITCH = 20.0    # degrees about the horizontal: the top tips up towards the viewer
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


# ---- The towers ------------------------------------------------------------------------------------------------------

def scoop(mat, z0, z1):
    """What the finger scoop takes out of a tower's front: a bar across it, a little less than half a circle deep."""
    half, deep = (z1 - z0) / 2, L.SCOOPS["deep"]
    r = (half * half + deep * deep) / (2 * deep)
    points = [(deep - r + r * math.cos(a), (z0 + z1) / 2 + r * math.sin(a)) for a in (2 * math.pi * k / 28 for k in range(28))]
    return prism_x("scoop", points, -20.0, L.WIDE + 20.0, mat)


def tower(mat, sides, cut):
    """A tower: its plan drawn up, its top's edge eased, its scoop."""
    x0, x1 = sides
    plan = lambda d, z: [(x, y, z) for x, y in rounded((x0 + x1) / 2, L.DEEP / 2, x1 - x0 - 2 * d, L.DEEP - 2 * d,  # noqa: E731
                                                       L.CORNER - d, 6)]
    part = solid("tower", [plan(0.0, L.FOOT), plan(0.0, L.HIGH - 1.6), plan(0.5, L.HIGH - 0.5), plan(1.6, L.HIGH)], mat)
    boolean(part, scoop(mat, *cut))
    grid(part, 45.0, "yz")
    tint(part, mat, "case")
    middle, half = (x0 + x1) / 2, (x1 - x0) / 2
    outside = 1 if middle > L.WIDE / 2 else -1
    tint(part, mat, "inner", lambda c, n: n.x * outside < -0.75)
    printed(part, mat, "side", L.SIDE_BOX, lambda co: (co.y, co.z), lambda c, n: n.x * outside > 0.95 and abs(c.x - middle) > half - 0.2)
    printed(part, mat, "front", L.FRONT_BOX, lambda co: (co.x, co.z), lambda c, n: c.y < L.CORNER and (n.y < -0.25 or 0.3 < c.y < 8.0
            and abs(c.x - middle) < half - 1.0 and c.z < L.HIGH - 3.0))
    tint(part, mat, "turned", lambda c, n: 0.4 < n.x < 0.85 and c.y < L.CORNER)          # the launcher's lights tint each way
    tint(part, mat, "leftward", lambda c, n: n.x < -0.4 and c.y < L.CORNER and c.x < x0 + L.CORNER)      # a face turns
    printed(part, mat, "top", L.TOP_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9 and c.z > L.HIGH - 1.0)
    printed(part, mat, "back", L.BACK_BOX, lambda co: (co.x, co.z), lambda c, n: n.y > 0.7 and c.y > L.DEEP - 5.0)
    return smoothed(part, 32.0)


def plinth_plan(d, z):
    """The plinth's plan drawn in by d: a rounded oblong, anticlockwise, its front drawn in where the switch stands."""
    p = L.PLINTH
    x1, y0, y1, r = L.WIDE, p["front"], L.DEEP, p["r"]
    points = []
    for cx, cy, a0 in ((x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (r, y1 - r, 90), (r, y0 + r, 180)):
        points += [(cx + (r - d) * math.cos(a), cy + (r - d) * math.sin(a), z)
                   for a in (math.radians(a0 + 18 * k) for k in range(6))]
    return points + [(x, y + d, z) for x, y in L.RECESS]


def plinth(mat):
    """The plinth, its top's edge rounded, with the red bar, and the necks the towers stand on."""
    p = L.PLINTH
    high = p["high"]
    body = solid("plinth", [plinth_plan(0.0, 0.0), plinth_plan(0.0, high - 2.6), plinth_plan(0.8, high - 0.8), plinth_plan(2.6, high)], mat)
    grid(body, 45.0, "y")
    tint(body, mat, "plinth")
    tint(body, mat, "plinth_top", lambda c, n: n.z > 0.6)
    printed(body, mat, "plinth", L.PLINTH_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.2 and n.z < 0.6 and c.y < 12.0)
    printed(body, mat, "back", L.BACK_BOX, lambda co: (co.x, co.z), lambda c, n: n.y > 0.7 and c.y > L.DEEP - 5.0)
    d, necks = p["neck"], []
    for x0, x1 in (L.LEFT, L.RIGHT):
        ring_ = lambda z, x0=x0, x1=x1: [(x, y, z) for x, y in rounded((x0 + x1) / 2, L.DEEP / 2, x1 - x0 - 2 * d,  # noqa: E731
                                                                      L.DEEP - 2 * d, L.CORNER - d, 4)]
        necks.append(smoothed(tint(solid("neck", [ring_(high - 1.0), ring_(L.FOOT + 0.5)], mat), mat, "neck"), 32.0))
    x0, x1, y0, z0, z1 = L.SWITCH
    switch = box("switch", x0, x1, y0, 12.0, z0, z1, mat)
    bevel(switch, 0.7, segments=1)
    return [smoothed(body, 32.0), tint(switch, mat, "red")], necks


def joints(mat):
    """What joins the towers, and the handle, up."""
    out = []
    for y, z in L.POSTS:
        ring = lambda x, r, y=y, z=z: [(x, y + r * math.cos(2 * math.pi * k / 18), z + r * math.sin(2 * math.pi * k / 18))  # noqa: E731
                                       for k in range(18)]
        out.append(tint(solid("post", [ring(L.LEFT[1] - 1.0, L.POST_R), ring(L.RIGHT[0] + 1.0, L.POST_R)], mat), mat, "post"))
    h = L.HANDLE
    (y0, y1), top, r = h["y"], h["top"], h["turn"]
    path = [Vector((h["x"], y0, h["foot"]))]
    for cy, a0 in ((y0 + r, 180), (y1 - r, 90)):
        path += [Vector((h["x"], cy + r * math.cos(math.radians(a)), top - r + r * math.sin(math.radians(a))))
                 for a in (a0 - 15 * k for k in range(7))]
    path.append(Vector((h["x"], y1, h["foot"])))
    out.append(tint(tube("handle", path, h["r"], mat, 12), mat, "handle"))
    return [smoothed(part, 45.0) for part in out]


# ---- The keyboard ----------------------------------------------------------------------------------------------------

def key_solid(mat, key):
    """A key: its foot in the well, its sides leaning in to its top, which is printed."""
    _, x0, x1, y0, y1, row = key
    a0, a1, b0, b1 = L.key_top(key)
    high = L.KEY["high"][row] if y1 - y0 > L.U - 1.0 else 5.5
    at = lambda x, y, h: (x, y, L.deck(y, h))  # noqa: E731
    foot = [(x0 + 0.5, y0 + 0.5), (x1 - 0.5, y0 + 0.5), (x1 - 0.5, y1 - 0.5), (x0 + 0.5, y1 - 0.5)]
    lip = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    rings = [[at(x, y, 0.2) for x, y in foot], [at(x, y, high - (0.5 if y == b0 else 0.0)) for x, y in lip]]
    part = solid("key", rings, mat)
    tint(part, mat, "key_side")
    printed(part, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.9)
    return part


def keyboard(mat):
    """The keyboard at its place, and the keys the clip moves, {node: (key, its middle)}."""
    k = L.KEYBOARD
    body = prism_x("keyboard", k["side"], 0.0, k["wide"], mat)
    bevel(body, 2.4, segments=2, angle=50.0)
    grid(body, 60.0, "x")
    tint(body, mat, "deck_front")
    printed(body, mat, "keys", L.KEYS_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.75)
    x, y = k["at"]
    still, moving = [smoothed(body, 32.0)], {}
    for key in L.keys():
        part = key_solid(mat, key)
        if key[0] in L.MOVING and (len(key[0]) == 1 and key[1] < k["left"] + L.KP * L.U):
            middle = Vector(((key[1] + key[2]) / 2, (key[3] + key[4]) / 2, L.deck((key[3] + key[4]) / 2)))
            part.data.transform(Matrix.Translation(-middle))
            moving[L.MOVING[key[0]]] = (part, middle + Vector((x, y, 0.0)))
        else:
            still.append(part)
    for part in still:
        part.data.transform(Matrix.Translation((x, y, 0.0)))
    return still, moving


# ---- The display -----------------------------------------------------------------------------------------------------

def display(mat, video):
    """The display at its place and size: its case, its frame's slope, its foot; and its glass."""
    d = L.DISPLAY
    ring = lambda y, half, z0, z1, r: [(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, 2 * half, z1 - z0, r, 5)]  # noqa: E731
    case = solid("display", [ring(*spec) for spec in d["rings"]], mat)
    half, z0, z1, r = d["frame"]
    g_half, g0, g1, g_r = d["glass"]
    front = d["rings"][0][0]
    boolean(case, solid("frame", [ring(front - 3.0, half + 1.0, z0 - 1.0, z1 + 1.0, r), ring(front, half, z0, z1, r),
                                  ring(front + d["sunk"], g_half + 1.5, g0 - 1.5, g1 + 1.5, g_r),
                                  ring(front + d["sunk"] + 6.0, g_half + 1.5, g0 - 1.5, g1 + 1.5, g_r)], mat))
    grid(case, 60.0, "yz")
    tint(case, mat, "display")
    inside = lambda c: abs(c.x) < half + 0.5 and z0 - 0.5 < c.z < z1 + 0.5 and front + 0.05 < c.y < 30.0  # noqa: E731
    printed(case, mat, "display", L.DISPLAY_BOX, lambda co: (co.x, co.z), lambda c, n: n.y < -0.7 and c.y < front + 0.5)
    printed(case, mat, "vents", L.VENTS_BOX, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.8 and c.y > L.VENTS_BOX[0])
    printed(case, mat, "display_back", L.DISPLAY_BOX, lambda co: (co.x, co.z), lambda c, n: n.y > 0.8 and c.y > 340.0)
    tint(case, mat, "leftward", lambda c, n: n.x < -0.3 and c.y < d["seam"])
    tint(case, mat, "recess", lambda c, n: inside(c))
    tint(case, mat, "glass", lambda c, n: inside(c) and c.y > front + d["sunk"] + 0.5)
    wide, y0, y1 = d["foot"]
    foot = tint(box("foot", -wide, wide, y0, y1, 0.0, 24.0, mat), mat, "display_foot")
    w, h = 2 * g_half + 3.0, g1 - g0 + 3.0
    glass = curved("glass", w, h, d["bulge"], lambda a, b: (a, 1 - b), video, 12, 10)
    glass.data.transform(Matrix.Translation((0.0, front + d["sunk"] + 5.0, (g0 + g1) / 2)))
    x, y = d["at"]
    for part in (case, foot, glass):
        part.data.transform(Matrix.Translation((x, y, 0.0)) @ Matrix.Scale(d["k"], 4))
    return [smoothed(case, 32.0), foot], glass


# ---- The mouse, the disk, the lamps, the cords ----------------------------------------------------------------------------

def mouse_plan(d, z):
    """The mouse's outline: a round heel, its sides running in to its square nose."""
    m = L.MOUSE
    r, nose, end = m["wide"] / 2, m["nose"] / 2, m["long"] / 2
    points = []
    for k in range(17):                                  # round the heel, anticlockwise from its right
        a = math.radians(10.0 - 200.0 * k / 16)
        points.append(((r - d) * math.cos(a), r - end + (r - d) * math.sin(a), z))
    for x, y in ((-nose, end - 3.0), (-nose + 3.0, end), (nose - 3.0, end), (nose, end - 3.0)):
        points.append((x - d * (1 if x > 0 else -1), y - d, z))
    return points[::-1]


def mouse(mat):
    m = L.MOUSE
    body = solid("mouse", [mouse_plan(1.0, 1.5), mouse_plan(0.0, 3.0), mouse_plan(0.0, m["body"] - 2.0), mouse_plan(1.2, m["body"])], mat)
    tint(body, mat, "mouse")
    printed(body, mat, "mouse", L.MOUSE_BOX, lambda co: (co.x, co.y), lambda c, n: n.z > 0.95 and c.z > m["body"] - 1.0)
    r, z, tall = m["wide"] / 2 - 1.4, m["body"], m["dome"] - m["body"]
    profile = [(r - 0.6, z - 1.0), (r, z + 0.6), (r, z + 4.0), (r - 1.2, z + 6.4)]
    profile += [((r - 1.2) * math.cos(a), z + 6.4 + (tall - 6.4) * math.sin(a)) for a in (math.radians(v) for v in (25, 50, 70))]
    dome = tint(lathe("dome", profile + [(0.0, z + tall)], mat, 32), mat, "mouse_dome")
    dome.data.transform(Matrix.Translation((0.0, m["wide"] / 2 - m["long"] / 2, 0.0)))
    for part in (body, dome):
        tint(part, mat, "mouse_front", lambda c, n: n.y < -0.35 and n.z < 0.6)
    x, y = m["at"]
    turn = Matrix.Rotation(math.radians(m["turn"]), 4, "Z")
    for part in (body, dome):
        part.data.transform(Matrix.Translation((x, y, 0.0)) @ turn)
    nose = Matrix.Translation((x, y, 0.0)) @ turn @ Vector((0.0, m["long"] / 2, 9.0))
    return [smoothed(body, 32.0), smoothed(dome, 50.0)], nose, turn.to_3x3() @ Vector((0.0, 1.0, 0.0))


def disk(mat):
    """The disk standing as the slot takes it, its outer edge's middle at its origin, its label to the right."""
    size, t = L.DISK["size"], L.DISK["thick"]
    part = box("disk", -t / 2, t / 2, 0.0, size, -size / 2, size / 2, mat)
    tint(part, mat, "disk")
    printed(part, mat, "disk", L.DISK_BOX, lambda co: (co.y, co.z + size / 2), lambda c, n: n.x > 0.9)
    return part


def spot(name, mat, colour, x, z, r):
    """A lamp's light on the front, just off it."""
    ring = lambda y: [(x + r * math.cos(2 * math.pi * k / 10), y, z + r * math.sin(2 * math.pi * k / 10)) for k in range(10)]  # noqa: E731
    return tint(solid(name, [ring(-0.35), ring(0.2)], mat), mat, colour)


def coiled(points, turns, radius, steps=7):
    """A coiled cord's path: a helix round a line of points, straight where it plugs in."""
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


def cords(mat, nose, ahead):
    """The keyboard's coiled cord from its jack to the keyboard's back, the mouse's cable from its own."""
    body, dull = (lambda obj: tint(obj, mat, "plug")), (lambda obj: tint(obj, mat, "cord"))
    front = L.PLINTH["front"]
    x, z = L.JACKS["keyboard"]
    kx, ky = L.KEYBOARD["at"]
    k_plug, k_end, k_way = plugs.place(*plugs.din(body, dull, 5.0), mat, (x, front, z), (0.0, -1.0, 0.0))
    back = Vector((kx + 372.0, ky + L.KEYBOARD["deep"], 16.0))
    b_plug, b_end, b_way = plugs.place(*plugs.modular(body, dull), mat, back, (0.0, 1.0, 0.0))
    way = coiled([k_end, k_end + k_way * 5.0, (108.0, -36.0, 7.0), (92.0, -46.0, 6.2), b_end + b_way * 6.0, b_end], 22, 4.2)
    cord = dull(tube("keyboard_cord", way, 1.7, mat, 5))
    x, z = L.JACKS["mouse"]
    m_plug, m_end, m_way = plugs.place(*plugs.din(body, dull, 5.0), mat, (x, front, z), (0.0, -1.0, 0.0))
    relief, r_end, r_way = plugs.place(*plugs.grommet(dull, 3.4), mat, nose, ahead)
    path = curve([m_end, m_end + m_way * 5.0, (152.0, -34.0, 5.0), (184.0, -30.0, 2.0), (216.0, -20.0, 2.0),
                  r_end + r_way * 14.0 + Vector((0.0, 0.0, -3.0)), r_end], 7)
    cable = dull(tube("mouse_cable", [Vector(p) for p in path], 1.9, mat, 6))
    return [smoothed(part, 40.0) for part in k_plug + b_plug + m_plug + relief + [cord, cable]]


# ---- The focused clip ------------------------------------------------------------------------------------------------

IN = 4.0                                                 # how far inside the slot the disk's outer edge rests


def disk_out(f):
    """How far out of the slot the disk's outer edge is, and its size."""
    e0, e1, e2, e3 = L.EJECT
    a, b, c, d = L.LOAD
    size, half = L.DISK["size"], L.DISK["out"]
    far = size + L.DISK["wait"]
    if f < e0 or f >= d:
        return -IN, HIDDEN
    if f < e1:
        return -IN + (half + IN) * smooth(phase(f, e0, e1)), 1.0
    if f < e2:
        return half, 1.0
    if f < e3:
        return half + (far - half) * smooth(phase(f, e2, e3)), max(HIDDEN, 1 - ease_in(phase(f, e2 + 6, e3)))
    if f < a:
        return far, HIDDEN
    if f < b:
        return far, max(HIDDEN, back_out(phase(f, a, b), 1.2))
    if f < c + 11:                                       # pushed in as far as fingers go
        return far + (14.0 - far) * smooth(phase(f, c, c + 11)), 1.0
    return 14.0 - (14.0 + IN) * smooth(phase(f, c + 13, d - 1)), 1.0


def lamps(f):
    """Drive 0's lamp: green with a disk in it, red while it reads."""
    inside = f < L.EJECT[0] or f >= L.LOAD[3] - 2
    a, b = L.READS
    reading = a <= f < b and (f * 7) % 11 > 3
    return inside and not reading, reading


def timeline(f):
    out, scale = disk_out(f)
    green, red = lamps(f)
    poses = {"disk": Pose(y=-out, scale=scale), "lamp_green": Pose(scale=1.0 if green else HIDDEN),
             "lamp_red": Pose(scale=1.0 if red else HIDDEN)}
    for name, spans in L.PRESSES.items():
        down = max(smooth(phase(f, a - 2, a)) * (1 - smooth(phase(f, b, b + 3))) for a, b in spans)
        poses[name] = Pose(z=-3.2 * down)
    return poses


def lit_from_above(obj, foot, z0, z1):
    """Lets the baked light fall off from z1 down to foot of it at z0: flat sides would otherwise come out one even tone."""
    layer = obj.data.color_attributes.active_color
    for corner, colour in zip(obj.data.loops, layer.data):
        z = obj.data.vertices[corner.vertex_index].co.z
        k = foot + (1 - foot) * smooth(min(1.0, max(0.0, (z - z0) / (z1 - z0))))
        colour.color = tuple(k * v for v in colour.color[:3]) + (1.0,)


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.6, video=0.4),
                  dict(print=load("x68000_print.png"), video=load("x68000_screen.png")))
    mat = m["print"]

    towers = [tower(mat, L.LEFT, L.SCOOPS["left"]), tower(mat, L.RIGHT, L.SCOOPS["right"])]
    keys, moving = keyboard(mat)
    screen, glass = display(mat, m["video"])
    pointer, nose, ahead = mouse(mat)
    base, necks = plinth(mat)
    whole = towers + base + joints(mat) + screen + pointer + cords(mat, nose, ahead)
    slot = Vector((L.SLOT_X[0], 0.0, sum(L.SLOT_Z) / 2))
    floppy, origin = disk(mat), Vector((0.0, 0.0, 0.0))
    green, red = (spot(name, mat, colour, L.SLOT_X[0], L.DOTS_Z, 1.35) for name, colour in (("lamp_green", "lamp"), ("lamp_red", "ruby")))
    parts = {"disk": (floppy, slot), "lamp_green": (green, origin), "lamp_red": (red, origin), **moving}
    for obj, where in parts.values():
        obj.location = where
    pressed = [part for part, _ in moving.values()]
    solids = whole + keys + pressed
    shade(whole, solids, reach=70.0, strength=0.8, ground=0.0)
    shade(keys + pressed, solids, reach=26.0, strength=0.5, ground=0.0)     # gentler: dark gaps between keys break up in the grid
    for part in towers:
        lit_from_above(part, 0.8, L.FOOT, L.HIGH)
    lit_from_above(screen[0], 0.82, 0.0, L.DISPLAY["high"] * L.DISPLAY["k"])
    shade([glass, floppy, green, red] + necks, [], strength=0.0)             # the necks too: shaded, their thin line goes to dots
    finish("x68000", join(whole + necks + keys + [glass], "x68000"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "X68000", shaded=True)


if __name__ == "__main__":
    main()
