"""The console theme's Oric system model (godot/themes/console/models/systems/oric.glb): an Oric Atmos in front of a portable
television on a plain stand, a cassette recorder beside it, its start-up screen on the glass.

Built in Blender from the real machine's measurements (oric_layout.py has them, and the photographs they come from), in the frame of the
Atmos's deck, which slopes up to its back. Its black top is a round-edged shell with the deck raised on it; its keys stand in an opening
cut to their rows' outline, each a skirt leaning in to a dished top, SHIFT's and RETURN's tops standing on a wider step. Under it the red
tray shows as a band all round, over the deep box that props its back up. The shiny inlay, the loudspeaker's holes, the badge, the moulded
words and the sockets are printed. oric_devices.py makes the recorder and the television, monitor_stand.py the stand. relief.shade() bakes
how much of the sky each corner sees. The printing is one texture drawn by oric_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/oric.mp4, drawn by oric_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the
top tipped up; then the model spec's fit) holding the set; the set holding the lid, and in it the cassette (seated, shrunk to nothing), the
recorder's two keys and the Atmos's keys that the clip presses.

The `focused` clip (12 s, looping; its timing is oric_layout.py's, which the video follows frame for frame) loads a game from tape as the
manual says to: STOP/EJECT, the lid swings up, the cassette slides into it and the lid shuts; CLOAD"" and RETURN; PLAY goes down; the
game, Odyssey, which is made up, starts by itself, the space bar begins it and the arrow keys play it. Then STOP/EJECT lets PLAY up, the
power is pulled out and put back (only the screen shows it), and the cassette comes out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/oric_print.py artifacts/oric
    python tools/console-models/oric_video.py godot/themes/console/videos/oric.mp4
    blender -b --factory-startup --python tools/console-models/oric.py -- artifacts/oric godot/themes/console/models/systems/oric.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monitor_stand  # noqa: E402
import oric_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import rounded, solid  # noqa: E402
from card import curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from commodore_64 import dished, tap  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402
from oric_devices import cassette, lid, piano, printed, recorder, television, tint  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import shade  # noqa: E402
from retro_pc_kit import grid, tube  # noqa: E402

TILT_YAW = -12.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 37.0    # degrees about the horizontal: the top tips up towards the viewer

PRESSED = {key for key, _ in L.COMMAND} | {"shift", "return", "space", "left", "down", "up", "right"}
SLOPE = math.radians(L.TILT)


# ---- The Atmos, in its deck's frame (x, s, h) ------------------------------------------------------------------------

def from_above(obj, mat, keep):
    return printed(obj, mat, "top", -139.5, 157.7, 279.0, 178.3, lambda co: (co.x, co.y), keep)


def layers(name, rings, mat):
    """A solid through rounded rectangles: each its height, half its width, its front and back, its corners' radius."""
    return solid(name, [[(x, y, h) for x, y in rounded(0.0, (front + back) / 2, 2 * half, back - front, r, 5)]
                        for h, half, front, back, r in rings], mat)


def case(mat):
    """The black shell and the deck raised on it with the keys' opening; the red tray and the box under it."""
    shell = layers("shell", L.SHELL, mat)
    grid(shell, 24.0, "x")
    tint(shell, mat, "shell")
    tint(shell, mat, "front", lambda c, n: n.y < -0.6)
    from_above(shell, mat, lambda c, n: n.z > 0.35)
    raised = layers("raised", L.RAISED, mat)
    for part in (raised, shell):
        boolean(part, solid("well", [[(x, s, h) for x, s in L.WELL] for h in (-L.WELL_DEEP, 20.0)], mat))
    grid(raised, 24.0, "xy")
    tint(raised, mat, "raised")
    tint(raised, mat, "wall", lambda c, n: abs(n.x) > 0.7)
    tint(raised, mat, "front", lambda c, n: n.y < -0.6)
    from_above(raised, mat, lambda c, n: n.z > 0.5)
    for part, top in ((raised, -0.1), (shell, -5.5)):
        tint(part, mat, "well", lambda c, n: -133.4 < c.x < 132.7 and 2.2 < c.y < 97.3 and -L.WELL_DEEP - 0.2 < c.z < top)
    tray = layers("tray", L.TRAY, mat)
    tint(tray, mat, "trayside")
    tint(tray, mat, "tray", lambda c, n: abs(n.y) > 0.3)
    under = prism_x("box", L.BOX, -L.BOX_X, L.BOX_X, mat)
    bevel(under, 2.0, segments=2, angle=50)
    tint(under, mat, "trayside")
    printed(under, mat, "back", -L.BOX_X, 0.0, 2 * L.BOX_X, L.BACK_TALL, lambda co: (-co.x, co.z + 17.0), lambda c, n: n.y > 0.8)
    return [shell, raised, tray, under]


def feet(mat):
    """The Atmos's rubber feet, on the table under the box, whose underside is level."""
    out = []
    for s, x in L.FEET:
        y = L.place(0.0, s, -40.0)[1]
        out += [tint(box("foot", side * x - 7.0, side * x + 7.0, y - 7.0, y + 7.0, 0.0, L.FOOT + 1.0, mat), mat, "dark") for side in (-1, 1)]
    return out


def key_solid(key, mat):
    """A key: its skirt in the opening, its sides leaning in to its top, whose corners are round and whose middle is dished, its top
    printed with its legends; SHIFT's and RETURN's stand on a wider step."""
    front, back = L.ROW_S[key.row], L.ROW_S[key.row] + L.TOP_DEEP
    red, bar = key.name in L.RED, key.name == "space"
    out, foot, (hf, hb) = L.SPREAD, -L.KEY_FOOT, L.TOP_H

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the skirt to the top."""
        x0, x1 = key.x - out["x"] * (1 - t) + inset, key.x + key.w + out["x"] * (1 - t) - inset
        y0, y1 = front - out["front"] * (1 - t) + inset, back + out["back"] * (1 - t) - inset
        height = lambda y: foot + (hf + (hb - hf) * (y - front) / L.TOP_DEEP - foot) * t + up  # noqa: E731
        return [(x, y, height(y)) for x, y in rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 1.0 + 0.8 * t, 2)]
    parts = [dished(solid("key_" + key.name, [ring(0.0), ring(0.5, -0.25), ring(0.94), ring(1.0, 0.6, 0.1)], mat), 0.05 if bar else 0.9)]
    if key.step:
        a, b = key.step
        rings = [[(x, y, h) for x, y in rounded((a + b) / 2, (front + back) / 2 - 1.9, b - a - 2 * i, back - front + 4.6 - 2 * i, 1.2, 2)]
                 for h, i in ((foot, 0.0), (L.STEP_H - 0.6, 0.2), (L.STEP_H, 0.8))]
        parts.append(solid("step", rings, mat))
    for part in parts:
        tint(part, mat, "redside" if red else "keyside")
        if not red:
            tint(part, mat, "keyfront", lambda c, n: n.y < -0.6 and n.z < 0.8)
    from_above(parts[0], mat, lambda c, n: n.z > 0.86 and c.z > 2.0)
    if key.step:
        tint(parts[1], mat, "redkey", lambda c, n: n.z > 0.86)
    return smoothed(join(parts, "key_" + key.name) if key.step else parts[0], 40.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

def opening(f):
    """How far open the recorder's lid is, from 0 to 1."""
    (a, b), (c, d) = L.LID_OPEN
    (e, g), (h, k) = L.LID_SHUT
    if f < c:
        return back_out(phase(f, a, b), 1.2) if f < e else 1 - ease_in(phase(f, e, g))
    return back_out(phase(f, c, d), 1.2) if f < h else 1 - ease_in(phase(f, h, k))


def tape_pose(f):
    """The cassette in the lid's frame, its seat at the origin: level while it's out, so that its label shows."""
    (a, b, c, d), (o0, o1, o2) = L.TAPE_IN, L.TAPE_OUT
    if f < a or f >= o2:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    size = back_out(phase(f, a, b), 1.3) if f < b else 1 - ease_in(phase(f, o1, o2))
    away = 1 - smooth(phase(f, c, d)) if f < o0 else smooth(phase(f, o0, o1))
    tilt = L.RECORDER["open"] * smooth(phase(away, 0.87, 1.0))  # tipped in line with the lid before it reaches it
    return Pose(y=-L.CASSETTE["above"] * away, pitch=tilt, scale=max(HIDDEN, size))


def held(f, spans):
    return max(smooth(phase(f, a - 3, a)) * (1 - smooth(phase(f, b, b + 4))) for a, b in spans)


def pressed(down):
    """A key of the Atmos so far down, from 0 to 1: straight into its deck."""
    return Pose(y=L.PRESS * down * math.sin(SLOPE), z=-L.PRESS * down * math.cos(SLOPE))


def timeline(f):
    down = smooth(phase(f, *L.PLAY)) * (1 - smooth(phase(f, L.STOP, L.STOP + 3)))
    poses = {"lid": Pose(pitch=-L.RECORDER["open"] * opening(f)), "cassette": tape_pose(f), "play": Pose(z=-3.2 * down),
             "eject": Pose(z=-3.0 * max(tap(f, at - 3) for at in L.EJECT + (L.STOP,)))}
    taps = dict.fromkeys(sorted(PRESSED - {"shift", "left", "down", "up", "right"}), ())
    for name, at in L.COMMAND + [("return", L.RETURN), ("space", L.START)]:
        taps[name] += (at,)
    for name, frames in taps.items():
        poses["key_" + name] = pressed(max(tap(f, at - 3, 1) for at in frames))
    for name, spans in dict(up=L.UP, down=L.DOWN, left=L.LEFT, right=L.RIGHT, shift=(L.SHIFT,)).items():
        poses["key_" + name] = pressed(held(f, spans))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def stand(parts, name):
    """Parts of one of the machines moved to its place in the set."""
    for part in parts:
        part.data.transform(Matrix.Translation(L.AT[name]))
    return parts


def lead(mat):
    """The recorder's lead: from the Atmos's TAPE socket, under the stand's shelf, round to its EAR and MIC sockets, on its left side."""
    black = lambda o: tint(o, mat, "dark")  # noqa: E731
    x, down = L.SOCKETS["tape"]
    s = 143.6
    port, up = Vector(L.place(x, s, -17.0 - down)), Vector((0.0, -math.sin(SLOPE), math.cos(SLOPE)))
    plug, end, way = plugs.place(*plugs.din(black, black, 5.0), mat, port, (0.0, math.cos(SLOPE), math.sin(SLOPE)), up)
    rx, ry, _ = L.AT["recorder"]
    parts, gap, back = plug, rx - 5.0, L.AT["tv"][1]
    for k, at in enumerate(L.RECORDER["jacks"]):
        jack = tube("jack", [Vector((rx + 0.5, ry + at, 15.0)), Vector((rx - 5.0, ry + at, 15.0))], 2.6, mat, 8)
        path = [end, end + way * 2.0, Vector((x + 7.0, back + 4.0, 20.0)), Vector((x + 24.0, back + 2.0, 4.0)), Vector((x + 70.0, back - 5.0, 2.2)),
                Vector((gap - 16.0, back - 11.0, 2.2)), Vector((gap - k * 1.8, back - 22.0, 2.2)), Vector((gap - k * 1.8, ry + at + 20.0, 3.0)),
                Vector((rx - 5.0, ry + at, 15.0))]
        parts += [tint(jack, mat, "dark"), tint(tube("lead", [Vector(p) for p in curve(path, 5)], 1.4, mat, 6), mat, "dark")]
    return parts


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7),
                  dict(print=load("oric_print.png"), video=load("oric_screen.png")))
    mat = m["print"]

    whole = [smoothed(part, 35.0) for part in case(mat)]
    tray = whole[2]
    moving = {}
    for key in L.KEYS:
        cap = key_solid(key, mat)
        if key.name in PRESSED:
            moving["key_" + key.name] = cap
        else:
            whole.append(cap)
    slope = Matrix.Translation(L.place(0.0, 0.0, 0.0)) @ Matrix.Rotation(SLOPE, 4, "X")
    for part in whole + list(moving.values()):
        part.data.transform(slope)
    whole += [smoothed(part, 35.0) for part in feet(mat) + lead(mat)]
    whole += stand([smoothed(part, 35.0) for part in recorder(mat)], "recorder")
    set_, glass = television(mat, m["video"])
    whole += stand([smoothed(part, 35.0) for part in set_], "tv")
    stand([glass], "tv")
    shelf = monitor_stand.stand(2 * L.TV["half"], L.TV["tail"][3], L.STAND_HIGH, L.AT["tv"][:2], mat)
    whole.append(smoothed(tint(shelf, mat, "shelf"), 35.0))

    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    at = Vector(L.AT["recorder"])
    for name, (obj, middle) in piano(mat).items():
        smoothed(obj, 35.0)
        if name in ("PLAY", "STOP/EJECT"):
            obj.location = at + middle
            parts["play" if name == "PLAY" else "eject"] = (obj, at + middle)
        else:
            obj.data.transform(Matrix.Translation(at + middle))
            whole.append(obj)
    plate, hinge = lid(mat)
    flap = smoothed(join(plate, "lid"), 35.0)
    flap.location = at + hinge
    parts["lid"] = (flap, at + hinge)
    tape = smoothed(cassette(mat), 35.0)
    hubs, reels = L.RECORDER["hubs"], L.CASSETTE["size"][1] / 2 - 38.0      # the hubs, and how far from its middle its reels are
    seat = Vector((0.0, hubs[0][1] - reels - hinge.y, -L.CASSETTE["size"][2] / 2 - 0.3))

    solids = whole + [spec[0] for spec in parts.values()]
    # The lid overlaps the edge of the well it lies on, and would blacken the plate round it.
    shade(solids, [part for part in solids if part is not flap], reach=60.0, strength=0.8, ground=0.0)
    shade([glass, tape], [], strength=0.0)
    evened(tray, 1.0, lambda c, n: n.y < -0.3)                   # a pixel high in the grid: shaded towards the table, it would break into dashes
    parts["cassette"] = (tape, seat, "lid")                     # it rides in the lid
    finish("oric", join(whole + [glass], "oric"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Oric", shaded=True)


if __name__ == "__main__":
    main()
