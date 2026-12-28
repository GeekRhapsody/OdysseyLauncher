"""The Windows card's PC (windows_pc.py): a glass-sided mid-tower and what stands inside it. Blender's Python.

Built in the tower's own frame (windows_pc_layout.py): x across from its left side, the glass one, to its right, y back
from its front, z up from the desk. The chassis is a shell, open behind both panes; in front of it stand two rails whose
inner faces slope in to the glass, and a skirt whose ends are the front feet; a lid lies over it all. The panes are the
`glass` material, see-through (glTF's alphaMode BLEND, which the launcher draws in its clear pass), each a slab whose
print is the smoke, a sheen and the dark band round its edge, which hides the chassis's frame. Inside: the shroud, the
motherboard on its tray with its metal covers, the memory, the cooler's pump, its two tubes and its radiator, the
graphics card, the cables' bar and the front fans' bracket, and the leads between them. Each fan is a frame and a rotor
(its lit blades printed on both faces) that spins.
"""

import math

from mathutils import Matrix, Vector

import windows_pc_layout as L
from amiga import paint, solid
from card import Atlas, coloured, curve
from mega_drive_cartridge import bevel, boolean, box, prism_x
from retro_pc_kit import grid, slab, tube

CASE = Atlas(L.CASE_ATLAS, L.CASE_REGIONS, L.CASE_SWATCH_AT)
TW, TD, TH = L.TOWER["width"], L.TOWER["depth"], L.TOWER["height"]
SKIN = 4.5                                                   # the chassis's left side, behind the pane


def tinted(obj, mat, name):
    return coloured(obj, mat, CASE, name)


def block(name, part, mat, tone, edge=1.0):
    """A box of the layout's, its edges bevelled, in one tone."""
    body = box(name, *part["x"], *part["y"], *part["z"], mat)
    if edge:
        bevel(body, edge, segments=1)
    return tinted(body, mat, tone)


def edged(body, mat, tone="edge"):
    """The faces a bevel made, a tone lighter: a moulded edge catches the light."""
    paint(body, mat, CASE.swatch(tone), lambda c, n, kind: max(abs(v) for v in n) < 0.95)
    return body


# ---- The case --------------------------------------------------------------------------------------------------------

def chassis(mat):
    """The shell, open at its left side and its front, its back printed, the fan's hole in it."""
    side = L.SIDE_OPENING
    body = tinted(box("chassis", SKIN, TW, L.FRONT, TD, L.FLOOR, L.ROOF, mat), mat, "steel")
    boolean(body, tinted(box("hollow", SKIN + 4, TW - 4, L.FRONT + 4, TD - 4, L.FLOOR + 4, L.ROOF - 2, mat), mat,
                         "inside"))
    boolean(body, tinted(box("side", 0, SKIN + 5, *side["y"], *side["z"], mat), mat, "inside"))
    boolean(body, tinted(box("front", 27, TW - 27, 0, L.FRONT + 5, 42, 444, mat), mat, "inside"))
    hole, x, z = L.FAN["hole"], L.REAR_FAN["x"], L.REAR_FAN["z"]
    vent = solid("vent", [[(x + hole * math.cos(2 * math.pi * k / 32), y, z + hole * math.sin(2 * math.pi * k / 32))
                           for k in range(32)] for y in (TD - 5, TD - 2)], mat)
    boolean(body, tinted(vent, mat, "dark"))
    back = CASE.uv("back", TW, L.ROOF - L.FLOOR)
    paint(body, mat, lambda co: back(TW - co.x, L.ROOF - co.z), lambda c, n, kind: n.y > 0.9 and c.y > TD - 1)
    return grid(body, 90.0)


def lid(mat):
    """The top: flat, its front dipping to the glass, the dust filter, the buttons and the ports printed on it."""
    z = L.ROOF
    body = prism_x("lid", [(0.0, z - 1.0), (TD, z - 1.0), (TD, TH), (30.0, TH), (0.0, TH - 4.0)], 0.0, TW, mat)
    bevel(body, 1.6, segments=2, angle=50.0)
    tinted(body, mat, "steel")
    uv = CASE.uv("top", TW, TD)
    paint(body, mat, lambda co: uv(co.x, TD - co.y), lambda c, n, kind: n.z > 0.95)
    return grid(body, 60.0, "xy")


def front(mat):
    """The rails either side of the glass, their inner faces sloping in to it, and the skirt under it, its ends the
    front feet."""
    left = solid("rail", [[(x, y, z) for x, y in L.RAIL] for z in (26.0, L.ROOF)], mat)
    right = solid("rail", [[(TW - x, y, z) for x, y in L.RAIL] for z in (26.0, L.ROOF)], mat)
    parts = [tinted(left, mat, "steel"), tinted(right, mat, "steel")]
    for part in parts:
        paint(part, mat, CASE.swatch("edge"), lambda c, n, kind: abs(n.x) > 0.3 and abs(n.y) > 0.3)
        grid(part, 60.0, "z")
    skirt = slab("skirt", L.SKIRT, 0.0, L.SKIRT_DEPTH, mat)
    bevel(skirt, 1.5, segments=1, angle=60.0)
    parts.append(tinted(skirt, mat, "steel"))
    w, (y0, y1) = L.REAR_FOOT["x"], L.REAR_FOOT["y"]
    for x0, x1 in ((0.0, w), (TW - w, TW)):
        foot = prism_x("foot", [(y0 + 6, 0.0), (y1, 0.0), (y1, L.FLOOR + 1), (y0, L.FLOOR + 1)], x0, x1, mat)
        bevel(foot, 1.5, segments=1)
        parts.append(edged(tinted(foot, mat, "steel"), mat))
    return parts


def panes(mat):
    """The glass on the left side and the front, every face printed by its region seen from outside (its edges take the
    pale line round the print)."""
    p = L.SIDE_PANE
    (y0, y1), (z0, z1) = p["y"], p["z"]
    side = box("glass_side", *p["x"], y0, y1, z0, z1, mat)
    side_uv = CASE.uv("glass_side", y1 - y0, z1 - z0)
    paint(side, mat, lambda co: side_uv(y1 - co.y, z1 - co.z), lambda c, n, kind: True)
    p = L.FRONT_PANE
    (x0, x1), (z0, z1) = p["x"], p["z"]
    face = box("glass_front", x0, x1, *p["y"], z0, z1, mat)
    face_uv = CASE.uv("glass_front", x1 - x0, z1 - z0)
    paint(face, mat, lambda co: face_uv(co.x - x0, z1 - co.z), lambda c, n, kind: True)
    return [side, face]


# ---- Inside ----------------------------------------------------------------------------------------------------------

def sideways(obj, mat, region, part):
    """A part's face to the glass printed by its region, its back edge at the region's left."""
    (y0, y1), (z0, z1) = part["y"], part["z"]
    uv = CASE.uv(region, y1 - y0, z1 - z0)
    paint(obj, mat, lambda co: uv(y1 - co.y, z1 - co.z), lambda c, n, kind: n.x < -0.9)
    return obj


def inside(mat):
    """What stands behind the glass, dark: (the parts light and shade fall on, the lit ones)."""
    parts, lights = [], []
    parts.append(tinted(box("tray", L.TRAY, L.TRAY + 2, 60.0, TD - 4, 120.0, L.ROOF - 2, mat), mat, "inside"))
    board = dict(L.BOARD, x=(L.BOARD["x"], L.TRAY))
    parts.append(grid(sideways(block("board", board, mat, "pcb", 0), mat, "board", board), 40.0, "yz"))
    parts.append(grid(edged(block("shroud", L.SHROUD, mat, "shroud", 2.0), mat), 60.0, "y"))
    parts += [edged(block("sink", s, mat, "metal", 2.5), mat) for s in L.SINKS]
    parts += [grid(edged(block("bar", b, mat, "bar", 2.0), mat), 60.0, "z") for b in L.BARS]
    parts.append(grid(edged(block("radiator", L.RADIATOR, mat, "dark", 2.0), mat, "bar"), 60.0, "y"))

    g = L.GPU
    gpu = edged(block("gpu", g, mat, "shroud", 2.0), mat, "metal")
    sideways(gpu, mat, "gpu", g)
    uv = CASE.uv("gpu_top", g["y"][1] - g["y"][0], g["x"][1] - g["x"][0])
    paint(gpu, mat, lambda co: uv(g["y"][1] - co.y, co.x - g["x"][0]), lambda c, n, kind: n.z > 0.9)
    lights.append(gpu)

    p, half = L.PUMP, L.PUMP["size"] / 2
    pump = dict(x=p["x"], y=(p["y"] - half, p["y"] + half), z=(p["z"] - half, p["z"] + half))
    lights.append(sideways(block("pump", pump, mat, "dark", 1.5), mat, "pump", pump))

    r = L.RAM
    pitch = (r["y"][1] - r["y"][0] - r["thick"]) / (r["sticks"] - 1)
    for k in range(r["sticks"]):
        stick = dict(r, y=(r["y"][0] + k * pitch, r["y"][0] + k * pitch + r["thick"]))
        ram = sideways(block("ram", stick, mat, "bar", 0), mat, "ram", stick)
        lights.append(ram)
    return parts, lights


def lead(mat, path, r, sides):
    """A cable or a tube through points."""
    return tinted(tube("lead", [Vector(p) for p in curve(path, 4)], r, mat, sides=sides), mat, "tube")


def leads(mat):
    """The cooler's two tubes from the pump up to the radiator, and the leads: the motherboard's from the cables' bar,
    and the graphics card's."""
    out = []
    p = L.PUMP
    for k, z in enumerate((p["z"] - 12.0, p["z"] + 10.0)):
        path = [(p["x"][0] + 14, p["y"] + 28, z), (p["x"][0] + 4, p["y"] + 52, z - 14 + 8 * k),
                (p["x"][0] - 14, p["y"] + 78 - 15 * k, z + 16), (128.0, 368.0 - 18 * k, L.RADIATOR["z"][0] + 6)]
        out.append(lead(mat, path, 5.6, 8))
    bar = L.BARS[0]
    for k in range(4):
        z = 356.0 - k * 7
        path = [(bar["x"][0] + 6, bar["y"][1] - 4, z - 34), (170.0, bar["y"][1] + 5, z - 8), (192.0, 176.0, z)]
        out.append(lead(mat, path, 2.9, 6))
    for k in range(3):
        y = 184.0 + k * 7
        path = [(L.GPU["x"][0] + 10, y, L.GPU["z"][1] - 6), (L.GPU["x"][0] + 14, y - 4, L.GPU["z"][1] + 20),
                (128.0, 168.0, L.GPU["z"][1] + 18), (bar["x"][0] + 4, bar["y"][1] - 4, L.GPU["z"][1] - 24)]
        out.append(lead(mat, path, 2.9, 6))
    return out


# ---- The fans --------------------------------------------------------------------------------------------------------

def fan_frame(mat, name):
    """A fan's frame, its middle at the origin, its face towards -y: a square with its round hole."""
    s, d, hole, n = L.FAN["size"], L.FAN["depth"], L.FAN["hole"], 40
    frame = box(name, -s / 2, s / 2, -d / 2, d / 2, -s / 2, s / 2, mat)
    cutter = solid("hole", [[(hole * math.cos(2 * math.pi * k / n), y, hole * math.sin(2 * math.pi * k / n))
                             for k in range(n)] for y in (-d, d)], mat)
    boolean(tinted(frame, mat, "dark"), tinted(cutter, mat, "dark"))
    face = CASE.uv("frame", s, s)
    paint(frame, mat, lambda co: face(co.x + s / 2, s / 2 - co.z), lambda c, n_, kind: n_.y < -0.9)
    paint(frame, mat, lambda co: face(s / 2 - co.x, s / 2 - co.z), lambda c, n_, kind: n_.y > 0.9)
    return frame


def rotor(mat, name):
    """A fan's rotor, its middle at the origin, turning about y: a disc near the frame's face, its lit blades printed on
    both sides (each as seen from its own)."""
    r, n = L.FAN["rotor"], 40
    disc = solid(name, [[(r * math.cos(2 * math.pi * k / n), y, r * math.sin(2 * math.pi * k / n))
                         for k in range(n)] for y in (-1.0, 1.0)], mat)
    tinted(disc, mat, "dark")
    face = CASE.uv("rotor", 2 * r, 2 * r)
    paint(disc, mat, lambda co: face(co.x + r, r - co.z), lambda c, n_, kind: n_.y < -0.9)
    paint(disc, mat, lambda co: face(r - co.x, r - co.z), lambda c, n_, kind: n_.y > 0.9)
    return disc


def fans(mat):
    """Every fan in the tower's frame: [(frame, rotor, the rotor's middle, whole turns)], each frame placed."""
    d = L.FAN["depth"]
    places = [((TW / 2, L.FRONT_FAN_Y + d / 2, z), L.FAN_TURNS["front"], f"fan_front{k + 1}")
              for k, z in enumerate(L.FRONT_FANS)]
    places.append(((L.REAR_FAN["x"], TD - 4 - d / 2, L.REAR_FAN["z"]), L.FAN_TURNS["rear"], "fan_rear"))
    out = []
    for middle, turns, name in places:
        frame, spinner = fan_frame(mat, name + "_frame"), rotor(mat, name)
        frame.data.transform(Matrix.Translation(middle))
        ahead = Vector((0.0, d / 2 - 4.0, 0.0))              # the blades 4 mm behind the frame's face
        out.append((frame, spinner, Vector(middle) - ahead, turns))
    return out
