"""The console theme's Windows system model (godot/themes/console/models/systems/windows.glb): a gaming PC of the 2020s,
its monitor, keyboard and mouse.

Windows has no hardware of its own, so its card is the PC a game is played on now, unbranded, its parts measured from
photographs of real ones (windows_pc_layout.py): a black mid-tower with a glass side and a glass front, its insides lit
(windows_pc_tower.py), a 27-inch monitor before it, a tenkeyless mechanical keyboard and a gaming mouse in front.

They stand close together, so that the card's largest side is as small as it can be and everything draws as large as it
can: the tower behind on the right, turned so its glass side faces the viewer over the monitor's corner and its three
front fans show beside it, the monitor low on its stand, the keyboard and the mouse tucked under it.

The monitor is a thin panel, its glass the `video` material, its housing behind, on a neck and an eight-sided base. The
keyboard is a wedge, its 87 keys floating over the board, each tapering to its top, the legends lit in a band of colour
and the light between the keys on the board. The mouse is lofted through its measured outline and profile, its top
printed. The printing is three textures drawn by windows_pc_atlas.py: the tower's (`windows_case.png`, which the glass
panes share, the only part of it with alpha), the desk's (`windows_desk.png`) and the monitor's glass's still
(`windows_screen.png`).

The launcher draws no shadows, so the shade is baked: how much of the room each corner sees (relief.shade), and the way
each face is turned (cast()), which is what keeps black plastic and steel from being one flat shape on a dark grid. What
is lit is left as it's printed.

The monitor's glass's material is `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/windows.mp4, drawn by windows_pc_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the desktop.

A node tree (card.finish()): the root (the turn to a three-quarter view, the layout's TILT_YAW and TILT_PITCH, then the
model spec's fit) holding the set; the set holding the four fans' rotors, the mouse and the keys the clip presses.

The `focused` clip (12 s, looping; its timing is windows_pc_layout.py's, which the video follows frame for frame):
the fans spin all the while, whole turns in a loop; the mouse moves as the screen's pointer does (the pointer's path
scaled down to the desk, along the mouse's own axes) and dips at each click: the game's icon double-clicked, Continue
on its title, two spear thrusts, Quit to Desktop. W goes down and stays down while the hero runs, Shift while she
sprints, A and D as she steps aside, E as she takes the spoils, Esc for the pause menu.

Four materials (case, desk, video, glass) and three textures, within the system model budget. Run from the repo root:

    python tools/console-models/windows_pc_atlas.py artifacts/windows-pc
    blender -b --factory-startup --python tools/console-models/windows_pc.py -- artifacts/windows-pc godot/themes/console/models/systems/windows.glb
    python tools/console-models/windows_pc_video.py artifacts/made-up-games godot/themes/console/videos/windows.mp4
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import windows_pc_layout as L  # noqa: E402
import windows_pc_tower as tower  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import Pose, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, join, new_object, prism_x  # noqa: E402
from pointer_path import mouse_offset  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import cylinder, grid  # noqa: E402

ROUGHNESS = dict(case=0.5, desk=0.55, video=0.5, glass=0.15)
DESK = Atlas(L.DESK_ATLAS, L.DESK_REGIONS, L.DESK_SWATCH_AT)


def tinted(obj, mat, name):
    return coloured(obj, mat, DESK, name)


def edged(body, mat, tone="edge"):
    """The faces a bevel made, a tone lighter: a moulded edge catches the light."""
    paint(body, mat, DESK.swatch(tone), lambda c, n, kind: max(abs(v) for v in n) < 0.95)
    return body


def tower_frame():
    """The tower's frame in the set's: turned about its middle, standing at TOWER["at"]."""
    ax, ay = L.TOWER["at"]
    return (Matrix.Translation((ax, ay, 0.0)) @ Matrix.Rotation(math.radians(L.TOWER["turn"]), 4, "Z")
            @ Matrix.Translation((-L.TOWER["width"] / 2, -L.TOWER["depth"] / 2, 0.0)))


# ---- The monitor -----------------------------------------------------------------------------------------------------

M = L.MONITOR


def upright(name, corners, y, mat, uv):
    """A quad standing at y, facing the viewer, from its (x, z) corners, anticlockwise from its lower left."""
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    face = bm.faces.new([bm.verts.new((x, y, z)) for x, z in corners])
    for loop, (x, z) in zip(face.loops, corners):
        loop[layer].uv = uv(x, z)
    return new_object(name, bm, mat)


def octagon(w, d, cut, y, z):
    """The base's outline from above: a rectangle, its corners cut."""
    (cx, cy), x, h = cut, w / 2, d / 2
    return [(px, y + py, z) for px, py in ((x, -h + cy), (x, h - cy), (x - cx, h), (-x + cx, h), (-x, h - cy),
                                           (-x, -h + cy), (-x + cx, -h), (x - cx, -h))]


def monitor(m):
    """The panel, the housing behind it, the neck and the base; and its glass."""
    desk, w, h, b = m["desk"], M["width"], M["height"], M["bottom"]
    mid = b + h / 2
    panel = solid("panel", [[(x, y, z) for x, z in rounded(0.0, mid, w - 2 * i, h - 2 * i, M["corner"], 3)]
                            for y, i in ((0.0, 1.2), (1.6, 0.0), (M["edge"], 0.0))], desk)
    tinted(panel, desk, "black")
    paint(panel, desk, DESK.swatch("edge"), lambda c, n, kind: c.y < M["edge"] - 0.1 and n.y > -0.9)
    paint(panel, desk, DESK.swatch("bezel"), lambda c, n, kind: n.y < -0.9)
    hw, hh, hd = M["housing"]
    housing = solid("housing", [[(x, y, z) for x, z in rounded(0.0, mid, ww, zh, rr, 5)]
                                for y, ww, zh, rr in ((M["edge"] - 1.0, hw, hh, 24.0),
                                                      (M["edge"] + hd, hw - 70.0, hh - 60.0, 30.0))], desk)
    tinted(housing, desk, "black")
    back = DESK.uv("back", hw, hh)
    paint(housing, desk, lambda co: back(hw / 2 - co.x, mid + hh / 2 - co.z), lambda c, n, kind: n.y > 0.9)
    (nw, nd), ny = M["neck"], M["neck_y"]
    bw, bd, bt = M["base"]
    neck = solid("neck", [[(x * s, ny + y, z) for x, y in ((nw / 2, -nd / 2), (nw / 2, nd / 2), (-nw / 2, nd / 2),
                                                          (-nw / 2, -nd / 2))]
                          for z, s in ((bt - 1.0, 1.0), (mid, 0.78))], desk)
    bevel(neck, 3.0, segments=2)
    tinted(neck, desk, "stand")
    base = solid("base", [octagon(bw + g, bd + g, M["base_corner"], M["base_y"], z)
                          for z, g in ((0.0, -3.0), (4.0, 0.0), (bt - 3.0, -14.0), (bt, -24.0))], desk)
    grid(tinted(base, desk, "foot"), 45.0, "xy")
    paint(base, desk, DESK.swatch("stand"), lambda c, n, kind: n.z > 0.95)
    gw, gh = L.SCREEN_MM
    z0 = b + M["chin"]
    glass = upright("glass", [(-gw / 2, z0), (gw / 2, z0), (gw / 2, z0 + gh), (-gw / 2, z0 + gh)], -0.4, m["video"],
                    lambda x, z: ((x + gw / 2) / gw, (z - z0) / gh))
    return [panel, housing, neck, base], glass


# ---- The keyboard, in its deck's frame: x from its left edge, s up the board from its front, h off the board ---------

K = L.KEYBOARD
KX0 = K["at"][0] - K["width"] / 2
SLOPE = math.atan2(K["back"] - K["front"], K["depth"])
DECK = Matrix.Translation((KX0, K["at"][1], K["front"])) @ Matrix.Rotation(SLOPE, 4, "X")
DOWN = DECK.to_3x3() @ Vector((0.0, 0.0, -1.0))
KEYS_UV = DESK.uv("keys", K["width"], K["depth"])


def keys_uv(co):
    """A point on the deck (in the deck's frame) to the keys' region: seen from above, the back edge at the top."""
    return KEYS_UV(co.x, K["depth"] - co.y)


def keyboard_case(m):
    """The wedge, its top the board, printed (the light between the keys), its sides black."""
    y0, y1 = K["at"][1], K["at"][1] + K["depth"]
    body = prism_x("keyboard", [(y0, 0.0), (y1, 0.0), (y1, K["back"]), (y0, K["front"])], KX0, KX0 + K["width"],
                   m["desk"])
    bevel(body, 2.0, segments=2)
    grid(edged(tinted(body, m["desk"], "black"), m["desk"]), 60.0, "xy")
    to_deck = DECK.inverted()
    paint(body, m["desk"], lambda co: keys_uv(to_deck @ co),
          lambda c, n, kind: (DECK.to_3x3().inverted() @ n).z > 0.99 and (to_deck @ c).z > -0.3)
    return body


def keycap(name, rect, m):
    """A key floating over the board: from its base (lift above it) tapering to its top, all of it
    printed from above: its legend on its top, and the light between the keys on its sides."""
    x0, y0, x1, y1 = rect
    cap = K["cap"]
    tw, td = cap["top"]
    lift, height = cap["lift"], cap["height"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    iw = (x1 - x0 - (cap["base"] - tw))
    idp = (y1 - y0 - (cap["base"] - td))
    ring = lambda w, d, h, dy=0.0: [(cx - w / 2, cy - d / 2 + dy, h), (cx + w / 2, cy - d / 2 + dy, h),  # noqa: E731
                                    (cx + w / 2, cy + d / 2 + dy, h), (cx - w / 2, cy + d / 2 + dy, h)]
    body = solid(name, [ring(x1 - x0, y1 - y0, lift), ring(x1 - x0 - 0.6, y1 - y0 - 0.6, lift + 1.6),
                        ring(iw, idp, lift + height, 0.8)], m["desk"])
    paint(body, m["desk"], keys_uv, lambda c, n, kind: True)
    body.data.transform(DECK)
    return body


def keys(m):
    """Every key on the deck: the ones the clip presses apart."""
    static, moving = [], {}
    for name, x, row, w, _legend, tall in L.KEYS:
        cap = keycap("key_" + name, L.key_rect(x, row, w, tall), m)
        if name in L.PRESSED:
            moving["key_" + name] = cap
        else:
            static.append(cap)
    return static, moving


# ---- The mouse -------------------------------------------------------------------------------------------------------

def mouse(m):
    """The mouse, its middle at the origin, its buttons forward (+y): sections across it along its length, its width from
    the plan and its height from the profile, its shoulders full and its skirt tucked in; and the wheel."""
    w, length, h = L.MOUSE["size"]
    sections, n, full = [], 14, 2.7
    for back, half, low, high in L.MOUSE_SHAPE:
        y, waist = length / 2 - back, low + (high - low) * 0.3
        ring = [(half * 0.9, y, low), (-half * 0.9, y, low)]
        for i in range(n + 1):
            a = math.pi * (1 - i / n)
            x = half * math.copysign(abs(math.cos(a)) ** (2 / full), math.cos(a))
            ring.append((x, y, waist + (high - waist) * math.sin(a) ** (2 / full)))
        sections.append(ring)
    body = solid("mouse", sections, m["desk"])
    uv, side = DESK.uv("mouse", w, length), DESK.uv("mouse_side", length, h)
    paint(body, m["desk"], lambda co: uv(co.x + w / 2, length / 2 - co.y), lambda c, n_, kind: True)
    paint(body, m["desk"], lambda co: side(length / 2 - co.y, h - co.z), lambda c, n_, kind: n_.x < -0.8)
    wheel = L.WHEEL
    turned = tinted(cylinder("wheel", 0.0, 0.0, wheel["r"], -wheel["width"] / 2, wheel["width"] / 2, m["desk"], n=24),
                    m["desk"], "wheel")
    turned.data.transform(Matrix.Translation((0.0, length / 2 - wheel["y"], wheel["z"]))
                          @ Matrix.Rotation(math.radians(90.0), 4, "Z"))
    return join([body, turned], "mouse")


# ---- The light on it -------------------------------------------------------------------------------------------------

def cast(n, height):
    """The light a face gets, (red, green, blue), by the way it's turned on the card (n: its normal there, x right, y
    away from the viewer, z up) and by its height on the card (0 at the foot, 1 at the top). A face towards the viewer
    is a little green, as the launcher's lights turn it violet, and one facing up a little red, as they turn it teal."""
    facing = 0.68 + 0.32 * max(0.0, n.z) + 0.16 * max(0.0, -n.x) - 0.10 * max(0.0, n.x) - 0.25 * max(0.0, -n.z)
    light, front, top = min(1.0, facing) * (0.84 + 0.16 * height), max(0.0, -n.y), max(0.0, n.z)
    return light * (1.0 - 0.10 * front), light * (1.0 - 0.06 * top), light * (1.0 - 0.14 * front - 0.08 * top)


def lit(objects):
    """Bakes the way each part faces over its shade."""
    tilt = (Matrix.Rotation(math.radians(L.TILT_PITCH), 3, "X") @ Matrix.Rotation(math.radians(L.TILT_YAW), 3, "Z"))
    for obj in objects:
        mesh, layer = obj.data, obj.data.color_attributes["Shade"]
        world = obj.matrix_world
        for loop, normal in zip(mesh.loops, mesh.corner_normals):
            height = min(1.0, (world @ mesh.vertices[loop.vertex_index].co).z / L.TOWER["height"])
            seen = layer.data[loop.index].color[0]
            tones = cast(tilt @ (world.to_3x3() @ Vector(normal.vector)), height)
            layer.data[loop.index].color = (*(seen * v for v in tones), 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

class Spin(Pose):
    """A pose turning degrees about an axis in the parent's frame (a fan's rotor about its own axis)."""

    def __init__(self, axis, degrees):
        super().__init__()
        self.axis, self.degrees = Vector(axis), degrees

    def rotation(self):
        return Quaternion(self.axis, math.radians(self.degrees))


def press(f, f0, f1=None):
    """A key or a button pressed at f0 (and held until f1): down in two frames, back up in three."""
    f1 = f0 + 2 if f1 is None else f1
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f1, f1 + 3)))


def timeline(f):
    poses = {}
    axis = Matrix.Rotation(math.radians(L.TOWER["turn"]), 3, "Z") @ Vector((0.0, 1.0, 0.0))
    for name, turns in FAN_SPINS:
        poses[name] = Spin(axis, 360.0 * turns * f / L.LENGTH)
    x, y = mouse_offset(L.POINTER.at(f), L.REST, L.GAIN, L.MOUSE["turn"])
    click = max(press(f, f0, f0 + L.CLICK) for f0 in L.CLICKS)
    poses["mouse"] = Pose(x=x, y=y, z=-1.2 * click, squash=0.035 * click)
    for name in L.PRESSED:
        depth = K["press"] * max(press(f, f0, f1) for f0, f1 in L.KEY_PRESSES[name])
        d = DOWN * depth
        poses["key_" + name] = Pose(x=d.x, y=d.y, z=d.z)
    return poses


FAN_SPINS = []


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    case = load("windows_case.png")
    m = materials(dict(case="#FFFFFF", desk="#FFFFFF", video="#FFFFFF", glass="#FFFFFF"), ROUGHNESS,
                  dict(case=case, desk=load("windows_desk.png"), video=load("windows_screen.png"), glass=case))
    # The glass's opacity is its print's alpha; Blended is what the glTF exporter writes as alphaMode BLEND.
    nodes = m["glass"].node_tree.nodes
    m["glass"].node_tree.links.new(nodes["Image Texture"].outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])
    m["glass"].surface_render_method = "BLENDED"

    # The tower: what the light falls on, and what is lit or clear and keeps its print's colours.
    frame = tower_frame()
    shaded = [tower.chassis(m["case"]), tower.lid(m["case"])] + tower.front(m["case"]) + tower.leads(m["case"])
    dark, bright = tower.inside(m["case"])
    shaded += dark
    parts = {}
    for fan_frame, spinner, middle, turns in tower.fans(m["case"]):
        bright.append(fan_frame)
        spinner.data.transform(Matrix.Rotation(math.radians(L.TOWER["turn"]), 4, "Z"))
        parts[spinner.name] = (smoothed(spinner, 30.0), frame @ middle)
        FAN_SPINS.append((spinner.name, turns))
    clear = tower.panes(m["glass"])
    for part in shaded + bright + clear:
        part.data.transform(frame)

    screen, glass = monitor(m)
    static, moving = keys(m)
    shaded += screen + [keyboard_case(m)] + static
    rodent = smoothed(mouse(m), 50.0)
    rodent.data.transform(Matrix.Rotation(math.radians(L.MOUSE["turn"]), 4, "Z"))
    parts["mouse"] = (rodent, Vector((*L.MOUSE["at"], 0.0)))
    parts.update({name: (smoothed(obj, 35.0), Vector()) for name, obj in moving.items()})
    for obj, where, *_ in parts.values():
        obj.location = where
    for part in shaded:
        smoothed(part, 35.0)
    resting = [rodent] + list(moving.values())
    blockers = shaded + bright + resting
    shade(shaded + resting, blockers, reach=70.0, strength=0.55, rays=48, ground=0.0)
    lit(shaded + resting)
    shade(bright + clear + [glass] + [parts[name][0] for name, _turns in FAN_SPINS], [], strength=0.0)
    whole = join(shaded + bright + clear + [glass], "windows")
    finish("windows", whole, parts, timeline, L.LENGTH, L.TILT_YAW, L.TILT_PITCH, out, "Windows", shaded=True)


if __name__ == "__main__":
    main()
