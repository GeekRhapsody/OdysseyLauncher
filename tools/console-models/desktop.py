"""The console theme's Desktop Apps system model (godot/themes/console/models/systems/desktop.glb): an unbranded
aluminium laptop, open, its screen showing a made-up desktop of shortcuts.

Desktop Apps is the shortcuts on the user's desktop, so it has no hardware of its own: its card is a laptop, measured
from a real one's photographs (desktop_layout.py: Huawei's MateBook 16s), as Windows' is a tower and a monitor. It
stands turned a little, its left side forward, tipped up so that the lid is square to the viewer: the screen is what says
shortcuts, and the fit draws it as large as it can.

The base is its outline, the finger's notch in its front edge, through its upright band and the slope under it; the
keyboard's well, the touchpad's, the hinge's slot and the sockets are cut into it. 80 keys float over the well's floor,
each its measured outline. The hinge's bar turns about its axis with the lid, which leans back from behind it: a thin
shell with rounded edges, the black glass, the webcam. The printing is one atlas (desktop_print.py): the well, the keys
and the deck each take theirs from straight above, their sides too, so that nothing breaks into dots in the grid.

The launcher draws no shadows, so the shade is baked: how much of the room each corner sees (relief.shade) and the way
each face is turned (lit()). The glass is left as it is.

The glass's material is `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/desktop.mp4, drawn by desktop_video.py), starting it again each time the clip loops (A6
Card videos); otherwise, and where there's no decoder, it shows its own texture, the desktop.

A node tree (card.finish()): the root (the turn to a three-quarter view, then the model spec's fit) holding the set; the
set holding the touchpad and the keys the clip presses.

The `focused` clip (11 s, looping; its timing is desktop_layout.py's, which the video follows frame for frame): the
touchpad dips for the double-click on the game's shortcut and for the click on its window's close button, the space bar
starts the game and fires, and the arrow keys steer the ship.

Three materials (body, bezel, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/desktop_print.py artifacts/desktop
    blender -b --factory-startup --python tools/console-models/desktop.py -- artifacts/desktop godot/themes/console/models/systems/desktop.glb
    python tools/console-models/desktop_video.py godot/themes/console/videos/desktop.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import Pose, phase, smooth  # noqa: E402
from mega_drive_cartridge import boolean, box, join  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

ROUGHNESS = dict(body=0.5, bezel=0.9, video=0.75)       # matt: a glossy screen washes the desktop out
PRINT = Atlas(L.ATLAS, L.REGIONS, L.SWATCH_AT)
FLOOR = L.TOP - L.WELL["depth"]


def tinted(obj, mat, name):
    return coloured(obj, mat, PRINT, name)


def above(region, mm):
    """A point on the deck to its place in a region drawn from straight above, whatever its height."""
    x0, x1, y0, y1 = mm
    uv = PRINT.uv(region, x1 - x0, y1 - y0)
    return lambda co: uv(min(x1, max(x0, co.x)) - x0, y1 - min(y1, max(y0, co.y)))


KEYS_UV, DECK_UV = above("keys", L.KEYS_MM), above("deck", L.DECK_MM)


# ---- The base --------------------------------------------------------------------------------------------------------

def outline(inset, notched=1.0):
    """The base's outline from above, inset from its sides, with the finger's notch in its front edge."""
    ring = rounded(0.0, L.DEPTH / 2, L.WIDTH - 2 * inset, L.DEPTH - 2 * inset, max(1.0, L.CORNER - inset * 0.4), 6)
    n, front = L.NOTCH, inset
    cut = [(-n["half"] - n["slope"], front), (-n["half"], front + n["depth"] * notched),
           (n["half"], front + n["depth"] * notched), (n["half"] + n["slope"], front)]
    return ring[:21] + cut + ring[21:]                           # after the front left corner


def socket(kind, y, side, mat):
    """A socket's cutter, its middle at y on the left (-1) or right (1) side, and the tongue in it."""
    z, face = L.TOP - L.PORT_DROP, side * L.WIDTH / 2
    if kind == "hdmi":
        shape = [(-7.6, 2.75), (-7.6, -0.7), (-5.6, -2.75), (5.6, -2.75), (7.6, -0.7), (7.6, 2.75)]
    else:
        w, h, r = dict(usb_c=(9.0, 3.2, 1.55), usb_a=(13.2, 5.7, 0.4), jack=(4.6, 4.6, 2.29))[kind]
        shape = rounded(0.0, 0.0, w, h, r, 5)
    cutter = solid("socket", [[(x, y + a, z + b) for a, b in shape] for x in (face - side * 3.5, face + side * 2.0)], mat)
    tinted(cutter, mat, "socket")
    tongue = dict(usb_c=(3.1, 0.35, 0.0), hdmi=(5.6, 0.7, 0.4), usb_a=(5.5, 1.0, 1.1)).get(kind)
    if not tongue:
        return cutter, None
    half, thick, up = tongue
    x0, x1 = sorted((face - side * 3.4, face - side * 0.8))
    return cutter, tinted(box("tongue", x0, x1, y - half, y + half, z + up - thick, z + up + thick, mat), mat, "tongue")


def base(m):
    """The base, its wells and sockets cut into it, the sockets' tongues and its feet."""
    mat, low = m["body"], lambda y: L.TOP - L.BAND[0] - (L.BAND[1] - L.BAND[0]) * y / L.DEPTH
    body = solid("desktop", [[(x, y, 0.0) for x, y in outline(L.TUCK, 0.4)]]
                 + [[(x, y, low(y) + dz) for x, y in outline(i)] for i, dz in ((0.6, -0.5), (0.0, 0.3))]
                 + [[(x, y, z) for x, y in outline(i)] for i, z in ((0.0, L.TOP - 0.9), (0.3, L.TOP - 0.3),
                                                                      (0.9, L.TOP))], mat)
    tinted(body, mat, "side")
    paint(body, mat, PRINT.swatch("under"), lambda c, n, kind: n.z < -0.3)
    paint(body, mat, PRINT.swatch("edge"), lambda c, n, kind: 0.1 < n.z <= 0.8)
    paint(body, mat, DECK_UV, lambda c, n, kind: n.z > 0.8)
    parts = []
    for side, sockets in ((-1, L.PORTS["left"]), (1, L.PORTS["right"])):
        for kind, y in sockets:
            cutter, tongue = socket(kind, y, side, mat)
            boolean(body, cutter)
            parts += [tongue] if tongue else []

    def well(name, x0, x1, y0, y1, r, depth, uv):
        cutter = solid(name, [[(x, y, z) for x, y in rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r, 5)]
                              for z in (L.TOP - depth, L.TOP + 4.0)], mat)
        paint(cutter, mat, uv, lambda c, n, kind: True)
        boolean(body, cutter)
    (wx0, wx1), (wy0, wy1) = L.WELL["x"], L.WELL["y"]
    well("well", wx0, wx1, wy0, wy1, L.WELL["corner"], L.WELL["depth"], KEYS_UV)
    half, (py0, py1), gap = L.PAD["half"], L.PAD["y"], L.PAD["gap"]
    well("pad_well", -half - gap, half + gap, py0 - gap, py1 + gap, L.PAD["corner"] + gap, L.PAD["depth"], DECK_UV)
    slot, (hy, _hz) = L.HINGE["half"] + L.HINGE["gap"], L.HINGE["at"]
    boolean(body, tinted(box("slot", -slot, slot, hy - L.HINGE["r"] - L.HINGE["gap"], L.DEPTH + 5.0, 1.0, L.TOP + 5.0,
                             mat), mat, "under"))
    (fw, fd), h = L.FEET["size"], L.FEET["height"]
    for x in L.FEET["x"]:
        for y in L.FEET["y"]:
            parts.append(tinted(solid("foot", [[(a, b, z) for a, b in rounded(x, y, fw, fd, 3.4, 4)] for z in (-h, 0.3)],
                                      mat), mat, "rubber"))
    return [grid(body, 28.0, "xy")] + parts


def touchpad(m):
    """The touchpad's plate, its middle at the origin, its top level with the deck."""
    half, (y0, y1), r = L.PAD["half"], L.PAD["y"], L.PAD["corner"]
    middle = Vector((0.0, (y0 + y1) / 2, L.TOP))
    plate = solid("touchpad", [[(x, y, z) for x, y in rounded(0.0, middle.y, 2 * half, y1 - y0, r, 5)]
                               for z in (L.TOP - 0.9, L.TOP)], m["body"])
    paint(grid(plate, 28.0, "xy"), m["body"], DECK_UV, lambda c, n, kind: True)
    plate.data.transform(Matrix.Translation(-middle))
    return plate, middle


# ---- The keys --------------------------------------------------------------------------------------------------------

def softened(points, r, segments=2):
    """An outline with each of its corners rounded, inner ones too."""
    out = []
    for before, at, after in zip(points[-1:] + points[:-1], points, points[1:] + points[:1]):
        a, b = (Vector(p) - Vector(at) for p in (before, after))
        a, b = a.normalized() * r, b.normalized() * r
        middle = Vector(at) + a + b
        for k in range(segments + 1):
            t = math.pi / 2 * k / segments
            out.append(tuple(middle - b * math.cos(t) - a * math.sin(t)))
    return out


def inward(points, d):
    """An outline moved in by d all round (its corners softened already, so by each point's own normal)."""
    out = []
    for before, at, after in zip(points[-1:] + points[:-1], points, points[1:] + points[:1]):
        along = (Vector(after) - Vector(before)).normalized()
        out.append((at[0] - along.y * d, at[1] + along.x * d))
    return out


def keycap(name, points, m):
    """A key floating over the well's floor, its top edge rounded in."""
    k = L.KEY
    ring = softened(points, k["corner"] if name not in ("up", "down") else 1.0)
    z0, top = FLOOR + k["lift"], FLOOR + k["lift"] + k["thick"]
    cap = solid("key_" + name, [[(x, y, z0) for x, y in ring], [(x, y, top - 0.35) for x, y in ring],
                                [(x, y, top) for x, y in inward(ring, k["inset"])]], m["body"])
    paint(cap, m["body"], KEYS_UV, lambda c, n, kind: True)
    return cap


# ---- The lid ---------------------------------------------------------------------------------------------------------

def lid(m):
    """The lid in its own frame (its hinge's axis the origin, upright, its screen facing -y), turned to its angle on the
    base: the hinge's bar, the shell, the webcam; and its glass."""
    mat, (y0, y1), (z0, z1) = m["body"], L.LID["y"], L.LID["z"]
    w, h, r = L.LID["width"], z1 - z0, L.LID["corner"]
    shell = solid("lid", [[(x, y, z) for x, z in rounded(0.0, (z0 + z1) / 2, w - 2 * i, h - 2 * i, r - i / 2, 6)]
                          for y, i in ((y0, 0.7), (y0 + 0.5, 0.1), (y0 + 1.0, 0.0), (y1 - 1.3, 0.0), (y1 - 0.4, 0.5),
                                       (y1, 1.5))], mat)
    tinted(shell, mat, "lid")
    paint(shell, mat, PRINT.swatch("rim"), lambda c, n, kind: n.y < 0.5)      # dark: a light line this thin breaks up
    paint(shell, m["bezel"], PRINT.swatch("bezel"), lambda c, n, kind: n.y < -0.95)
    grid(shell, 45.0, "xz")
    cam = L.CAMERA
    camera = tinted(solid("camera", [[(cam["r"] * math.cos(a), y, cam["z"] + cam["r"] * math.sin(a)) for a in
                                      [2 * math.pi * k / 12 for k in range(12)]] for y in (y0 - 0.06, y0 + 0.3)], m["bezel"]),
                    m["bezel"], "lens")
    r, half = L.HINGE["r"], L.HINGE["half"]
    bar = tinted(solid("hinge", [[(x, r * math.cos(a) * s, r * math.sin(a) * s) for a in
                                  [2 * math.pi * k / 24 for k in range(24)]]
                                 for x, s in ((-half, 0.93), (-half + 0.6, 1.0), (half - 0.6, 1.0), (half, 0.93))], mat), mat,
                 "hinge")
    sw, sh = L.SCREEN_MM
    glass = solid("glass", [[(x, y, z) for x, z in ((-sw / 2, L.SCREEN_Z), (sw / 2, L.SCREEN_Z), (sw / 2, L.SCREEN_Z + sh),
                                                     (-sw / 2, L.SCREEN_Z + sh))] for y in (y0 - 0.08, y0 + 0.3)], m["video"])
    paint(glass, m["video"], lambda co: (min(1.0, max(0.0, co.x / sw + 0.5)), min(1.0, max(0.0, (co.z - L.SCREEN_Z) / sh))),
          lambda c, n, kind: True)
    hy, hz = L.HINGE["at"]
    opened = Matrix.Translation((0.0, hy, hz)) @ Matrix.Rotation(math.radians(90.0 - L.OPEN), 4, "X")
    for part in (shell, camera, bar, glass):
        part.data.transform(opened)
    return [shell, camera, bar], glass


# ---- The light on it -------------------------------------------------------------------------------------------------

def lit(objects):
    """Bakes the way each part faces over its shade: faces turned up or to the left get the most light, those turned to
    the right or down the least."""
    tilt = (Matrix.Rotation(math.radians(L.TILT_PITCH), 3, "X") @ Matrix.Rotation(math.radians(L.TILT_YAW), 3, "Z"))
    for obj in objects:
        mesh, layer = obj.data, obj.data.color_attributes["Shade"]
        for loop, normal in zip(mesh.loops, mesh.corner_normals):
            n = tilt @ Vector(normal.vector)
            light = min(1.0, 0.80 + 0.24 * max(0.0, n.z) + 0.10 * max(0.0, -n.x) - 0.15 * max(0.0, n.x)
                        - 0.30 * max(0.0, -n.z))
            layer.data[loop.index].color = (*(layer.data[loop.index].color[k] * light for k in range(3)), 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

def press(f, f0, f1):
    """A key or the touchpad pressed at f0 and held until f1: down in two frames, back up in three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f1, f1 + 3)))


def timeline(f):
    poses = {"touchpad": Pose(z=-L.PAD["press"] * max(press(f, f0, f0 + L.CLICK) for f0 in L.CLICKS))}
    for name in L.PRESSED:
        poses["key_" + name] = Pose(z=-L.KEY["press"] * max(press(f, f0, f1) for f0, f1 in L.KEY_PRESSES[name]))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    printed = load("desktop_print.png")
    m = materials({name: "#FFFFFF" for name in ROUGHNESS}, ROUGHNESS,
                  dict(body=printed, bezel=printed, video=load("desktop_screen.png")))
    still = base(m)
    plate, where = touchpad(m)
    parts = {"touchpad": (smoothed(plate), where)}
    caps = {name: smoothed(keycap(name, points, m), 30.0) for name, points in L.key_outlines().items()}
    parts.update({"key_" + name: (caps[name], Vector()) for name in L.PRESSED})
    cover, glass = lid(m)
    still += cover
    for part in still:
        smoothed(part)
    for obj, place in parts.values():
        obj.location = place
    # The keys and the touchpad don't darken the wells they stand in, nor the keys each other much: their print has the
    # gaps, and holds in the grid.
    whole, keys = still + [plate], list(caps.values())
    shade(whole, still, reach=45.0, strength=0.5, rays=48, ground=-L.FEET["height"])
    shade(keys, whole + keys, reach=45.0, strength=0.3, rays=48)
    lit(whole + keys)
    shade([glass], [], strength=0.0)
    still += [cap for name, cap in caps.items() if name not in L.PRESSED]
    finish("desktop", join(still + [glass], "desktop"), parts, timeline, L.LENGTH, L.TILT_YAW, L.TILT_PITCH, out,
           "Desktop Apps", shaded=True)


if __name__ == "__main__":
    main()
