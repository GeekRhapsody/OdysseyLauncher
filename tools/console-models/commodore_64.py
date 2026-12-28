"""The console theme's Commodore 64 system model (godot/themes/console/models/systems/c64.glb): a C64, the breadbin, in
front of a Commodore 1702 colour monitor, a Commodore 1541 disk drive at the monitor's left, the C64's start-up screen
on the monitor's glass.

Built in Blender from the real machines' measurements (commodore_64_layout.py has them, and the photographs they come
from). The breadbin is its side outline across its width: the straight back leaning in from the seam, the level top with
its six grooves, the sloping deck and the round front; its wells cut into the deck, the recess in its right end (the
control ports, the power switch, the socket) and the openings in its back; its 66 keys stand in their wells, each row's
tops leaning its own way, dished, with the real legends on their tops and fronts; the power light in its collar. The
other two machines are commodore_64_devices.py's. The seams, the grooves and the sockets are printed: cut, lines so thin
break into dots in the grid. relief.shade() bakes how much of the sky each corner sees. The printing is one texture
drawn by commodore_64_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the
launcher plays the theme's video for it there (godot/themes/console/videos/c64.mp4, drawn by commodore_64_video.py),
starting it again each time the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own
texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards
the viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the floppy (waiting in the
drive, shrunk to nothing), the drive's lever and its lit light (shrunk to nothing), the computer's power switch and its
lit power light, and the keys the clip presses.

The `focused` clip (10 s, looping; its timing is commodore_64_layout.py's, which the video follows frame for frame)
loads a game from disk: a floppy (a made-up game, Deep Fathom) appears in front of the drive tipped to show its label,
levels at the slot and slides in, and the lever turns down; LOAD"*",8,1 is typed, each key going down as its character
appears (SHIFT with 2 for the quotes), and RETURN; SEARCHING FOR *, the drive's light on, LOADING, then the loader
fills the screen with the game's picture a character cell at a time while the border flickers; f1 starts the game, the
space bar fires its torpedoes. Then the lever turns up, the floppy pops out and goes, and the switch goes off and on
again: the screen goes dark and comes back to the start-up screen.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/commodore_64_print.py artifacts/made-up-games artifacts/c64
    python tools/console-models/commodore_64_video.py artifacts/made-up-games godot/themes/console/videos/c64.mp4
    blender -b --factory-startup --python tools/console-models/commodore_64.py -- artifacts/c64 godot/themes/console/models/systems/c64.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commodore_64_devices as devices  # noqa: E402
import commodore_64_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from commodore_64_devices import ATLAS, cylinder_up, printed, tint  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, new_object, prism_x  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -12.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 28.0    # degrees about the horizontal: the top tips up towards the viewer

# The deck's frame: x across, s up the slope, h off it.
DECK = Matrix.Translation((0.0, 0.0, L.DECK)) @ Matrix.Rotation(L.SLOPE, 4, "X")
PRESS = DECK.to_3x3() @ Vector((0.0, 0.0, -1.0))           # a key's travel, in the model's frame
PRESSED = ("l", "o", "a", "d", "lshift", "d2", "star", "comma", "d8", "d1", "return", "f1", "space")


# ---- The C64 ---------------------------------------------------------------------------------------------------------

def end_cutter(mat):
    """The recess in its right end: a plate a little in, its rim sloping out to the case's side."""
    r, x = L.RECESS, L.WIDTH / 2
    (y0, y1), (z0, z1) = r["y"], r["z"]

    def outline(grow, at):
        w, h = y1 - y0 + 2 * grow, z1 - z0 + 2 * grow
        return [(at, y, z) for y, z in rounded((y0 + y1) / 2, (z0 + z1) / 2, w, h, r["r"] + grow, 4)]
    return solid("recess", [outline(0.0, x - r["depth"]), outline(r["rim"], x + 0.01), outline(r["rim"], x + 5.0)], mat)


def computer(mat):
    """The case: its outline across its width, the wells, the recess and the back's openings cut; its top, its ends and
    its back printed, and its front, the seam's line across it."""
    w = L.WIDTH / 2
    body = prism_x("c64", L.profile(), -w, w, mat)
    bevel(body, 2.4, segments=3)
    for outline in L.WELLS:
        boolean(body, solid("well", [[DECK @ Vector((x, s, h)) for x, s in outline] for h in (-L.WELL, 16.0)], mat))
    boolean(body, end_cutter(mat))
    for x0, x1, z0, z1 in L.BACK_PORTS:
        boolean(body, box("port", x0, x1, L.DEPTH - 14.0, L.DEPTH + 5.0, z0, z1, mat))
    grid(body, 21.0)
    tall = L.HEIGHT + 2.8
    inside = lambda c: abs(c.x) < w - 9.0 and deck_height(c) < -0.4 and 24.0 < c.y < 131.0  # noqa: E731
    tint(body, mat, "case")
    paint(body, mat, lambda co: ATLAS.uv("seams", 18.0, tall)(9.0, tall - co.z), lambda c, n, name: n.z <= 0.3 and c.z < L.HEIGHT)
    printed(body, mat, "back", -w, tall, 2 * w, tall, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > 190.0)
    printed(body, mat, "top", -w, L.DEPTH, 2 * w, L.DEPTH, lambda co: (co.x, co.y), lambda c, n: n.z > 0.3 and c.z > 44.0)
    printed(body, mat, "right", 0.0, tall, L.DEPTH, tall, lambda co: (co.y, co.z), lambda c, n: n.x > 0.9 and c.x > w - 9.0)
    printed(body, mat, "left", 0.0, tall, L.DEPTH, tall, lambda co: (L.DEPTH - co.y, co.z),
            lambda c, n: n.x < -0.9 and c.x < 9.0 - w)
    paint(body, mat, ATLAS.swatch("well"), lambda c, n, name: inside(c) and c.z > 30.0)
    paint(body, mat, ATLAS.swatch("dark"), lambda c, n, name: L.DEPTH - 14.1 < c.y < 211.0 and c.z < L.SEAM
          and abs(c.x) < w - 9.0 and n.z > -0.9 or c.y < 211.0 and c.y > 201.0 and n.z < -0.9 and c.z > 12.0)
    feet = [tint(cylinder_up("foot", x, y, 6.0, -L.FOOT, 1.0, mat), mat, "dark") for x in (-160.0, 160.0)
            for y in (38.0, 176.0)]
    return [body] + feet


def deck_height(p):
    """How far off the deck a point stands."""
    return (DECK.inverted() @ Vector(p)).z


def key_solid(key, mat, cell):
    """A key: its skirt in the well, its sides leaning in to its top, whose corners are round and whose middle is
    dished; its top and its front printed with its legends."""
    (sf, hf), (sb, hb) = key.top
    foot, low = key.foot
    x0, x1 = key.x + 0.6, key.x + key.w * L.U - 0.6
    side = 2.7

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the skirt to the top."""
        a, b = x0 + side * t + inset, x1 - side * t - inset
        front, back = foot + (sf - foot) * t + inset, foot + L.SKIRT + (sb - foot - L.SKIRT) * t - inset
        height = lambda s: low + (hf + (hb - hf) * (s - sf) / (sb - sf) - low) * t + up  # noqa: E731
        r = 1.2 + 1.8 * t
        return [(x, s, height(s)) for x, s in rounded((a + b) / 2, (front + back) / 2, b - a, back - front, r, 2)]
    rings = [ring(0.0), ring(0.55, -0.35), ring(0.96), ring(1.0, 0.7, 0.15)]
    cap = dished(solid("key_" + key.name, rings, mat), 0.7 if key.row != 5 else 0.0)
    tint(cap, mat, "fkey" if key.x > 141.0 and key.row != 5 else "key")
    if cell is not None:
        length = math.hypot(sf - foot, hf - low)
        uv = lambda co: ((cell[0] + (co.x - key.x) / (key.w * L.U) * cell[2]) / L.ATLAS,  # noqa: E731
                         1 - (cell[1] + max(0.02, hf - co.z) / (hf - low) * length / L.FRONT_TALL * cell[3]) / L.ATLAS)
        paint(cap, mat, uv, lambda c, n, name: n.y < -0.6 and n.z < 0.8)
    cap.data.transform(DECK)
    w = L.WIDTH / 2
    printed(cap, mat, "top", -w, L.DEPTH, 2 * w, L.DEPTH, lambda co: (co.x, co.y), lambda c, n: n.z > 0.86)
    return cap


def dished(obj, deep):
    """The top's face made a shallow dish."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    top = max(bm.faces, key=lambda f: f.calc_center_median().z if len(f.verts) > 4 else -1e9)
    middle = bmesh.ops.poke(bm, faces=[top])["verts"][0]
    middle.co.z -= deep
    name, mat = obj.name, obj.data.materials[0]
    mesh = obj.data
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    return new_object(name, bm, mat)


def keys(mat):
    """The keys in their wells: the ones the clip presses apart."""
    cells = L.front_cells()
    static, moving = [], {}
    for key in L.keyboard():
        cap = smoothed(key_solid(key, mat, cells.get(key.name)), 40.0)
        if key.name in PRESSED:
            moving["key_" + key.name] = cap
        else:
            static.append(cap)
    return static, moving


def dome(name, r, tall, mat, colour):
    """A light's round-ended lens, standing on its origin."""
    rings = [(r, -1.0), (r, tall * 0.5), (r * 0.86, tall * 0.78), (r * 0.5, tall * 0.96)]
    part = solid(name, [[(q * math.cos(math.pi * k / 7), q * math.sin(math.pi * k / 7), z) for k in range(14)]
                        for q, z in rings], mat)
    return smoothed(tint(part, mat, colour), 60.0)


def power_light(mat):
    """The power light in its collar, dark, and lit, a hair larger."""
    p = L.POWER
    at = Vector((p["light"], p["y"], L.HEIGHT))
    collar = tint(cylinder_up("collar", at.x, at.y, p["ring"], at.z - 1.0, at.z + 1.7, mat, 20), mat, "dark")
    bevel(collar, 0.5, segments=1, angle=50)
    off = dome("light_off", p["r"], 4.6, mat, "unlit")
    off.data.transform(Matrix.Translation(at + Vector((0.0, 0.0, 1.0))))
    return [collar, off], dome("power_light", p["r"] + 0.12, 4.75, mat, "lit"), at + Vector((0.0, 0.0, 1.0))


def rocker(mat):
    """The power switch's rocker, standing out of the recess's plate, its middle at its origin (it rocks about y)."""
    (y0, y1), (z0, z1), out = L.PORTS["switch"], L.SWITCH["z"], L.SWITCH["out"]
    x = L.WIDTH / 2 - L.RECESS["depth"]
    part = box("rocker", -1.0, out, (y0 - y1) / 2, (y1 - y0) / 2, (z0 - z1) / 2, (z1 - z0) / 2, mat)
    bevel(part, 0.6, segments=1)
    return tint(part, mat, "dark"), Vector((x, (y0 + y1) / 2, (z0 + z1) / 2))


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def presses():
    """The frames each key the clip presses goes down at: LOAD"*",8,1 typed, RETURN, f1, the space bar's shots."""
    typed = {"L": "l", "O": "o", "A": "a", "D": "d", '"': "d2", "*": "star", ",": "comma", "8": "d8", "1": "d1"}
    out = {}
    for k, ch in enumerate(L.COMMAND):
        out.setdefault(typed[ch], []).append(L.TYPED + k * L.PER_KEY)
    out["return"] = [L.RETURN]
    out["f1"] = [L.F1]
    out["space"] = list(L.FIRE)
    return out


PRESSES = presses()
SHIFTED = [L.TYPED + k * L.PER_KEY for k, ch in enumerate(L.COMMAND) if ch == '"']
OUT_Y, LIFT, TIP = 154.0, 62.0, 40.0       # where the floppy appears: in front of its seat, above it, tipped up
MOUTH = L.DISK["size"] + L.DISK["behind"] - L.BEZEL["face"] + 2.0   # its leading edge just outside the slot
POP = 45.0                                  # how far the spring pushes it out when the lever opens


def disk_pose(f):
    a, b, c, d, e = L.DISK_IN
    o0, o1, o2, o3, o4 = L.DISK_OUT
    if f < a or f >= o4:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    if f < b:
        return Pose(y=-OUT_Y, z=LIFT, pitch=TIP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, a, b), 1.4))
    if f < c:
        return Pose(y=-OUT_Y, z=LIFT + 2.0 * math.sin(math.pi * phase(f, b, c)), pitch=TIP)
    if f < d:
        t = smooth(phase(f, c, d))
        return Pose(y=-OUT_Y + (OUT_Y - MOUTH) * t, z=LIFT * (1 - t), pitch=TIP * (1 - t))
    if f < e:
        return Pose(y=-MOUTH * (1 - smooth(phase(f, d, e))))
    if f < o0:
        return Pose(y=1.5 * math.sin(math.pi * phase(f, e, e + 4)))    # pushed home, and settles
    if f < o1:
        return Pose(y=-POP * back_out(phase(f, o0, o1), 1.6))
    if f < o2:
        return Pose(y=-POP - (OUT_Y - POP) * smooth(phase(f, o1, o2)))
    if f < o3:
        t = smooth(phase(f, o2, o3))
        return Pose(y=-OUT_Y, z=LIFT * t, pitch=TIP * t)
    t = phase(f, o3, o4)
    return Pose(y=-OUT_Y, z=LIFT + 12.0 * ease_out(t), pitch=TIP, scale=max(HIDDEN, 1 - ease_in(t)))


def switched_on(f):
    """1 while the computer is on, 0 while it's off; the rocker takes two frames each way."""
    return 1 - smooth(phase(f, L.POWER_OFF, L.POWER_OFF + 2)) * (1 - smooth(phase(f, L.POWER_ON, L.POWER_ON + 2)))


def timeline(f):
    shut = back_out(phase(f, *L.LEVER_SHUT), 1.6) * (1 - smooth(phase(f, *L.LEVER_OPEN)))
    on = switched_on(f)
    reading = L.DRIVE_ON[0] <= f < L.DRIVE_ON[1] and f % 11 != 5
    poses = {"disk": disk_pose(f), "lever": Pose(roll=90.0 * shut),
             "drive_light": Pose() if reading else Pose(scale=HIDDEN),
             "power_light": Pose() if on > 0.5 else Pose(scale=HIDDEN),
             "rocker": Pose(roll=L.SWITCH["rock"] * (2 * on - 1))}
    for name, frames in PRESSES.items():
        d = L.PRESS * max(tap(f, f0) for f0 in frames)
        poses["key_" + name] = Pose(x=PRESS.x * d, y=PRESS.y * d, z=PRESS.z * d)
    held = max(smooth(phase(f, f0 - 3, f0)) * (1 - smooth(phase(f, f0 + 5, f0 + 8))) for f0 in SHIFTED)
    poses["key_lshift"] = Pose(x=PRESS.x * L.PRESS * held, y=PRESS.y * L.PRESS * held, z=PRESS.z * L.PRESS * held)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def stand(parts, name):
    """Parts of one of the machines moved to its place in the set."""
    for part in parts:
        part.data.transform(Matrix.Translation(L.AT[name]))
    return parts


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.55, video=0.7),
                  dict(print=load("c64_print.png"), video=load("c64_screen.png")))
    mat = m["print"]

    static, moving = keys(mat)
    lamp, lit, lit_at = power_light(mat)
    switch, switch_at = rocker(mat)
    case = [smoothed(part, 35.0) for part in computer(mat)]
    monitor, glass = devices.monitor(mat, m["video"])
    whole = stand(case + lamp + static, "computer") + stand([smoothed(p, 35.0) for p in devices.drive(mat)], "drive")
    whole += stand([smoothed(p, 35.0) for p in monitor], "monitor")
    stand([glass], "monitor")
    stand(moving.values(), "computer")

    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    placed = {"disk": (*devices.floppy(mat), "drive"), "lever": (*devices.lever(mat), "drive"),
              "drive_light": (*devices.drive_light(mat), "drive"), "power_light": (lit, lit_at, "computer"),
              "rocker": (switch, switch_at, "computer")}
    for name, (obj, at, machine) in placed.items():
        obj.location = at + Vector(L.AT[machine])
        parts[name] = (smoothed(obj, 40.0), obj.location.copy())
    solids = whole + list(moving.values()) + [placed["lever"][0]]
    shade(solids + [placed["rocker"][0]], solids, reach=70.0, strength=0.8, ground=0.0)
    shade([glass] + [placed[name][0] for name in ("disk", "drive_light", "power_light")], [], strength=0.0)
    finish("c64", join(whole + [glass], "c64"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Commodore 64",
           shaded=True)


if __name__ == "__main__":
    main()
