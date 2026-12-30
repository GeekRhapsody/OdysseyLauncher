"""The console theme's TRS-80 system model (godot/themes/console/models/systems/trs-80.glb): a TRS-80 Model I in front of its Video Display
on a plain stand, a cassette recorder beside it, BASIC's start on the glass.

Built in Blender from the real machine's measurements (trs80_layout.py has them, and the photographs they come from). The computer's
case is one outline drawn across its width (its round front, its slope, the step down to the shelf at its back), with a panel standing
proud at each end. The black rim is let into the slope and the panel the keys stand in is raised in it; the keys, each a skirt leaning
in to a dished top, stand in openings cut to their rows' outline. The badge, the ventilation slots, the line between the case's halves
and the sockets are printed. trs80_devices.py makes the display and the recorder, monitor_stand.py the stand. relief.shade() bakes how
much of the sky each corner sees. The printing is one texture drawn by trs80_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/trs-80.mp4, drawn by trs80_video.py), starting it again each time the clip loops
(A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up screen.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH; then the model spec's fit) holding the
set; the set holding the recorder's lid, the cassette (seated, shrunk to nothing), its three keys, the power light and the computer's
keys that the clip presses.

The `focused` clip (12 s, looping; its timing is trs80_layout.py's, which the video follows frame for frame) loads a game from tape:
EJECT, the lid swings up, a cassette slides in under it and the lid shuts; PLAY goes down; CLOAD and ENTER, then RUN and ENTER; the
game, Odyssey, which is made up, begins on the space bar and is played on the arrow keys. Then STOP lets PLAY up, the power is switched
off and on again (its button is at the back: only the power light and the screen show it), ENTER answers MEMORY SIZE?, and the cassette
comes out.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/trs80_print.py artifacts/trs80
    python tools/console-models/trs80_video.py godot/themes/console/videos/trs-80.mp4
    blender -b --factory-startup --python tools/console-models/trs80.py -- artifacts/trs80 godot/themes/console/models/systems/trs-80.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monitor_stand  # noqa: E402
import trs80_layout as L  # noqa: E402
from amiga import rounded, solid  # noqa: E402
from card import curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from commodore_64 import dished, tap  # noqa: E402
from mega_drive_cartridge import arc, bevel, boolean, box, join, prism_x  # noqa: E402
from pc98 import evened  # noqa: E402
from relief import lathe, shade  # noqa: E402
from retro_pc_kit import grid, tube  # noqa: E402
from trs80_devices import cassette, display, lid, piano, printed, recorder, tint  # noqa: E402

TILT_YAW = -12.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 37.0    # degrees about the horizontal: the top tips up towards the viewer

PRESSED = {key for key, _ in L.COMMAND + L.RUN} | {"enter", "space", "left", "down", "up", "right"}
SLOPE = math.radians(L.TILT)
DECK = Matrix.Translation(L.place(0.0, 0.0, 0.0)) @ Matrix.Rotation(SLOPE, 4, "X")       # the deck's frame, stood on the table
UNDECK = DECK.inverted()


# ---- The computer ----------------------------------------------------------------------------------------------------

def on_deck(obj, mat, keep, frame=None):
    """Prints the deck's region on faces: of an object in the deck's frame, or of one on the table (frame: UNDECK)."""
    place = (lambda co: (co.x, co.y)) if frame is None else lambda co: (frame @ co)[:2]
    return printed(obj, mat, "deck", -L.CHEEK, 176.0, 2 * L.CHEEK, 178.0, place, keep)


def plan(box_, r):
    x0, x1, s0, s1 = box_
    return rounded((x0 + x1) / 2, (s0 + s1) / 2, x1 - x0, s1 - s0, r, 5)


def in_deck(c, s0, s1, low, high):
    """Whether a point on the table stands between these bounds of the deck's frame."""
    _, s, h = UNDECK @ c
    return s0 < s < s1 and low < h < high


def deck_cutter(name, outline, low, mat):
    """A hole down through the slope: an outline in the deck's frame, to a depth."""
    cutter = solid(name, [[(x, s, h) for x, s in outline] for h in (low, 30.0)], mat)
    cutter.data.transform(DECK)
    return cutter


def outline():
    """The case's outline from its end, (y, z), its front at the left."""
    front, back, base = L.FRONT_R, L.BACK_R, L.BASE_R
    top = L.place(0.0, 20.0, L.DECK_H)[2] - front * math.cos(SLOPE) - (L.place(0.0, 20.0, 0.0)[1] - front) * math.tan(SLOPE)
    y, z = L.SHELF
    return (arc(base, L.FOOT + base, base, 270, 180, 3) + arc(front, top, front, 180, 90 + L.TILT, 7) + [L.RIDGE, (y, z)]
            + arc(L.DEPTH - back, z - 1.6 - back, back, 86, 0, 6) + arc(L.DEPTH - base, L.FOOT + base, base, 0, -90, 3))


def case(mat):
    """The computer's case, without its keys, on the table."""
    body = prism_x("case", outline(), -L.HALF, L.HALF, mat)
    boolean(body, deck_cutter("rim", plan(L.RIM, L.RIM_R), L.RIM_H, mat))
    for well in L.WELLS:
        boolean(body, deck_cutter("well", well, -L.WELL_DEEP, mat))
    grid(body, 24.0, "x")
    tint(body, mat, "side")
    front = lambda part, keep: printed(part, mat, "front", -L.CHEEK, 54.0, 2 * L.CHEEK, 47.0, lambda co: (co.x, co.z), keep)  # noqa: E731
    front(body, lambda c, n: n.y < -0.3 and c.y < 14.0)
    tint(body, mat, "case", lambda c, n: n.z > 0.2)
    w = 2 * L.CHEEK
    printed(body, mat, "shelf", -L.CHEEK, 206.0, w, 30.0, lambda co: (co.x, co.y), lambda c, n: n.z > 0.45 and c.y > L.SHELF[0])
    printed(body, mat, "back", -L.CHEEK, 54.0, w, 47.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.7 and c.y > L.SHELF[0] + 5.0)
    on_deck(body, mat, lambda c, n: n.z > 0.45 and c.y < L.RIDGE[0], UNDECK)
    tint(body, mat, "rimwall", lambda c, n: abs(n.z) < 0.4 and abs(c.x) < 194.0 and c.z > 40.0 and in_deck(c, 27.0, 161.5, -30.0, L.DECK_H - 0.05))
    tint(body, mat, "well", lambda c, n: abs(c.x) < 175.5 and in_deck(c, 45.0, 142.0, -L.WELL_DEEP - 0.2, L.RIM_H - 0.2))
    parts = [body]

    for side in (-1, 1):                         # the end panels, a groove's width off the body
        a, b = sorted((side * (L.HALF + 0.9), side * L.CHEEK))
        z0, z1, r = L.FOOT, L.CHEEK_Z, L.CHEEK_R
        ring = arc(r, z1 - r, r, 180, 90, 5) + arc(L.DEPTH - r, z1 - r, r, 90, 0, 5) + arc(L.DEPTH - 9.0, z0 + 9.0, 9.0, 0, -90, 4) + arc(9.0, z0 + 9.0, 9.0, 270, 180, 4)
        cheek = prism_x("end", ring, a, b, mat)
        bevel(cheek, 0.9, segments=1, angle=60)
        tint(cheek, mat, "case")
        printed(cheek, mat, "end", 0.0, z1, L.DEPTH, z1 - z0, lambda co: (co.y, co.z), lambda c, n: abs(n.x) > 0.8 or abs(n.y) > 0.8)
        front(cheek, lambda c, n: n.y < -0.5)
        parts.append(cheek)
        a, b = sorted((side * (L.HALF - 1.0), side * (L.HALF + 1.4)))
        filler = prism_x("groove", [(0.5, 15.0), (0.5, 42.0), (12.0, 53.0), (194.0, 53.0), (205.6, 42.0), (205.6, 15.0)], a, b, mat)
        parts.append(tint(filler, mat, "groove"))
    for x, y, half in L.FEET:
        parts.append(tint(box("foot", x - half, x + half, y - 5.0, y + 5.0, 0.0, L.FOOT + 1.0, mat), mat, "dispside"))
    return parts


def deck(mat):
    """What stands on the slope, in the deck's frame: the raised panel, its openings cut to the keys, and the badge."""
    x0, x1, s0, s1 = L.PANEL
    rings = [(L.RIM_H - 0.4, 0.0), (L.RIM_H + 0.1, 0.1), (-0.5, 1.7), (0.0, 3.4)]
    panel = solid("panel", [[(x, s, h) for x, s in plan((x0 + i, x1 - i, s0 + i, s1 - i), L.PANEL_R - i / 2)] for h, i in rings], mat)
    for well in L.WELLS:
        boolean(panel, solid("well", [[(x, s, h) for x, s in well] for h in (-6.0, 6.0)], mat))
    grid(panel, 24.0, "xy")
    tint(panel, mat, "panelside")
    on_deck(panel, mat, lambda c, n: n.z > 0.4)
    a, b, c, e = L.BADGE
    badge = box("badge", a, b, c, e, -2.0, 0.9, mat)
    tint(badge, mat, "badge")
    on_deck(badge, mat, lambda c_, n: n.z > 0.9)
    return [panel, badge]


def key_solid(key, mat):
    """A key: its skirt in its opening, its sides leaning in to its top, whose corners are round and whose middle is dished."""
    x0, x1, s0, s1, front, back = L.cell(key)
    gap, cream = 0.45, key.name in L.CREAM

    def ring(t, inset=0.0, up=0.0):
        """The outline part of the way (t) up from the skirt to the top."""
        a, b = x0 + gap + (L.TOP_IN - gap) * t + inset, x1 - gap - (L.TOP_IN - gap) * t - inset
        c, d = s0 + gap + (front - s0 - gap) * t + inset, s1 - gap - (s1 - gap - back) * t - inset
        return [(x, s, L.KEY_FOOT + (L.KEY_H - L.KEY_FOOT) * t + up) for x, s in rounded((a + b) / 2, (c + d) / 2, b - a, d - c, 1.0 + 0.9 * t, 2)]
    cap = dished(solid("key_" + key.name, [ring(0.0), ring(0.5, -0.5), ring(0.95, -0.1), ring(1.0, 0.7, 0.1)], mat), 0.05 if key.name == "space" else 0.8)
    tint(cap, mat, "creamside" if cream else "keyside")
    tint(cap, mat, "creamside" if cream else "keyfront", lambda c, n: n.y < -0.6)
    on_deck(cap, mat, lambda c, n: n.z > 0.8 and c.z > 4.0)
    return smoothed(cap, 40.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

def opening(f):
    """How far open the recorder's lid is, from 0 to 1."""
    (a, b), (c, d) = L.LID_OPEN
    (e, g), (h, k) = L.LID_SHUT
    if f < c:
        return back_out(phase(f, a, b), 1.2) if f < e else 1 - ease_in(phase(f, e, g))
    return back_out(phase(f, c, d), 1.2) if f < h else 1 - ease_in(phase(f, h, k))


def tape_pose(f):
    """The cassette against its seat: level all the way, out in front of the lid and above the keys, then under the lid, then down."""
    (a, b, c, d), (o0, o1, o2) = L.TAPE_IN, L.TAPE_OUT
    if f < a or f >= o2:
        return Pose(scale=HIDDEN)                              # in its seat, so the rest pose's bounds are the set's
    size = back_out(phase(f, a, b), 1.3) if f < b else 1 - ease_in(phase(f, o1, o2))
    away = 1 - smooth(phase(f, c, d)) if f < o0 else smooth(phase(f, o0, o1))
    slid, lifted = phase(away, 0.3, 1.0), smooth(phase(away, 0.0, 0.3))
    return Pose(y=-L.CASSETTE["above"] * slid, z=15.0 * lifted + 14.0 * slid, scale=max(HIDDEN, size))


def held(f, spans):
    return max(smooth(phase(f, a - 3, a)) * (1 - smooth(phase(f, b, b + 4))) for a, b in spans)


def pressed(down):
    """A key of the computer so far down, from 0 to 1: straight into its deck."""
    return Pose(y=L.PRESS * down * math.sin(SLOPE), z=-L.PRESS * down * math.cos(SLOPE))


def timeline(f):
    down = smooth(phase(f, *L.PLAY)) * (1 - smooth(phase(f, L.STOP, L.STOP + 3)))
    poses = {"lid": Pose(pitch=-L.RECORDER["open"] * opening(f)), "cassette": tape_pose(f), "play": Pose(z=-4.0 * down),
             "stop": Pose(z=-4.0 * tap(f, L.STOP - 3)), "eject": Pose(z=-4.0 * max(tap(f, at - 3) for at in L.EJECT)),
             "light": Pose(scale=HIDDEN if L.OFF <= f < L.ON else 1.0)}
    taps = {name: () for name in sorted(PRESSED - {"left", "down", "up", "right"})}
    for name, at in L.COMMAND + L.RUN + [("enter", L.ENTER), ("enter", L.ENTER2), ("enter", L.ENTER3), ("space", L.START)]:
        taps[name] += (at,)
    for name, frames in taps.items():
        poses["key_" + name] = pressed(max(tap(f, at - 3, 1) for at in frames))
    for name, spans in dict(up=L.UP, down=L.DOWN, left=L.LEFT, right=L.RIGHT).items():
        poses["key_" + name] = pressed(held(f, spans))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def stand(parts, name):
    """Parts of one of the machines moved to its place in the set."""
    for part in parts:
        part.data.transform(Matrix.Translation(L.AT[name]))
    return parts


def leads(mat):
    """The display's lead, from the V socket on its front to VIDEO on the computer's back, and the recorder's, from TAPE to its left side."""
    k = L.DISPLAY
    dx, dy, high = L.AT["display"]
    rx, ry, _ = L.AT["recorder"]
    x, z = dx + k["socket"][0], high + k["plinth"][1] + k["knob_z"]
    _, video, tape = L.SOCKETS["din"]
    port, back = L.SOCKETS["din_z"], L.DEPTH
    left = rx - L.RECORDER["half"]
    # The first hangs in front of the stand's shelf; the second runs in front of its leg, then between the computer and the recorder.
    hang, end = dy - 18.0, L.CHEEK + 8.5
    paths = [[(x, dy + 1.0, z), (x, dy - 9.0, z), (x - 0.5, dy - 16.0, z - 7.0), (x - 1.0, hang, z - 24.0), (x - 1.0, hang, 14.0), (x - 4.0, hang, 7.0),
              (video + 0.5, hang, 14.0), (video, back + 12.0, port - 4.0), (video, back + 9.0, port), (video, back - 1.0, port)],
             [(tape, back - 1.0, port), (tape, back + 10.0, port), (tape + 3.0, back + 11.0, 14.0), (tape + 16.0, back + 6.0, 2.6),
              (video + 22.0, back + 5.0, 2.4), (end - 11.0, back + 5.0, 2.4), (end, back - 4.0, 2.4), (end, ry + 152.0, 2.4), (end + 1.0, ry + 124.0, 9.0),
              (left - 4.0, ry + 112.0, 21.0), (left + 1.0, ry + 112.0, 22.0)]]
    parts = [tint(tube("lead", [Vector(p) for p in curve([Vector(q) for q in path], 5)], 1.7, mat, 6), mat, "lead") for path in paths]
    parts += [tint(tube("plug", [Vector((at, back - 1.0, port)), Vector((at, back + 9.0, port))], 6.4, mat, 10), mat, "dark") for at in (video, tape)]
    return parts + [tint(tube("plug", [Vector((x, dy + 1.0, z)), Vector((x, dy - 5.0, z))], 3.4, mat, 10), mat, "dark")]


def light(mat):
    """The power light's dome, in the deck's frame."""
    x, s, r = L.LED
    dome = lathe("light", [(r - 0.8, -0.3), (r - 0.9, 0.7), (r - 1.6, 1.5), (0.0, 1.8)], mat, 12)
    tint(dome, mat, "lit")
    return dome, Vector(L.place(x, s, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.7),
                  dict(print=load("trs80_print.png"), video=load("trs80_screen.png")))
    mat = m["print"]

    whole = [smoothed(part, 35.0) for part in deck(mat)]
    parts = {}
    for key in L.KEYS:
        cap = key_solid(key, mat)
        if not key.pad and key.name in PRESSED:
            parts["key_" + key.name] = (cap, Vector())
        else:
            whole.append(cap)
    for part in whole + [spec[0] for spec in parts.values()]:
        part.data.transform(DECK)
    whole += [smoothed(part, 35.0) for part in case(mat) + leads(mat)]
    whole += stand([smoothed(part, 35.0) for part in recorder(mat)], "recorder")
    set_, glass = display(mat, m["video"])
    whole += stand([smoothed(part, 35.0) for part in set_], "display")
    stand([glass], "display")
    shelf = monitor_stand.stand(2 * L.DISPLAY["half"], L.DISPLAY["depth"], L.STAND_HIGH, L.AT["display"][:2], mat)
    whole.append(smoothed(tint(shelf, mat, "shelf"), 35.0))

    at = Vector(L.AT["recorder"])
    levers = piano(mat)
    for name, (obj, middle) in levers.items():
        smoothed(obj, 35.0)
        if name in ("PLAY", "STOP", "EJECT"):
            obj.location = at + middle
            parts[name.lower()] = (obj, at + middle)
        else:
            obj.data.transform(Matrix.Translation(at + middle))
            whole.append(obj)
    flap, hinge = lid(mat)
    smoothed(flap, 35.0).location = at + hinge
    parts["lid"] = (flap, at + hinge)
    tape = smoothed(cassette(mat), 35.0)
    hubs = L.RECORDER["hubs"][0][1]
    seat = at + Vector((0.0, hubs - (L.CASSETTE["size"][1] / 2 - 38.0), L.RECORDER["floor"] + L.CASSETTE["size"][2] / 2 + 0.2))
    lamp, spot = light(mat)
    lamp.location = spot

    solids = whole + [spec[0] for spec in parts.values()]
    # The lid lies on the case and would blacken it, and the well shows through its window.
    shade(solids, [part for part in solids if part is not flap], reach=60.0, strength=0.8, ground=0.0)
    shade([glass, tape, lamp], [], strength=0.0)
    # Edges and gaps under a pixel wide in the grid would come out as rows of dots: the lip behind the display's lid, and between the recorder's keys.
    back = L.AT["display"][1] + L.DISPLAY["lid"][3]
    evened(set_[0], 1.0, lambda c, n: n.y < -0.9 and abs(c.y - back) < 0.1)
    for obj, _ in levers.values():
        evened(obj, 0.9, lambda c, n: abs(n.x) > 0.5)
    parts["cassette"] = (tape, seat)
    parts["light"] = (lamp, spot)
    finish("trs-80", join(whole + [glass], "trs-80"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "TRS-80", shaded=True)


if __name__ == "__main__":
    main()
