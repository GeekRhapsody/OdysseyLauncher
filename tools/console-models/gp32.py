"""The console theme's GP32 system model (godot/themes/console/models/systems/gp32.glb): Game Park's GP32, the white
unit, standing up.

Built in Blender with handheld.py's pieces (gp32_layout.py has the measurements, from the maker's figures and
photographs): the white shell from its face's outline, its edges rounded; on its back the raised middle (cut for the
SmartMedia card's slot and the window it shows through) and a round grip behind each side; the greige frame standing
proud round the screen, the screens over its window; the D-pad (a disc with a cross on it), START, SELECT, A and B in
greige; L and R along its top corners; the power light on its top edge. The printing is two textures drawn by
gp32_print.py (the face, the back's label and door, the card's label and contacts, swatches; the screens).

A node tree (card.finish()): the root holding the set; the set holding the card (waiting in its slot, shrunk to
nothing), the power light lit (shrunk to nothing), the screens (each shrunk to nothing until it's shown), the D-pad, A,
B and START.

The `focused` clip (8 s, looping) plays a game: the SmartMedia card (a made-up game) appears over the handheld, turns
once to show its label and drops into the slot in its top; the power light comes on, the start-up screen, the game's
title, START, and the game played on the D-pad, A and B; then the screen goes blank, the light goes off and the card
rises out and goes.

Four materials (case, frame, glass, dark) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/gp32_print.py artifacts/made-up-games artifacts/gp32
    blender -b --factory-startup --python tools/console-models/gp32.py -- artifacts/gp32 godot/themes/console/models/systems/gp32.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp32_layout as L  # noqa: E402
import handheld as H  # noqa: E402
from amiga import paint, rounded  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from devices import showing_poses, tap  # noqa: E402
from emblems import plate  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join  # noqa: E402
from props import lathe  # noqa: E402

TILT_YAW = -20.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 12.0    # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.5, frame=0.45, glass=0.3, dark=0.6)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
MEDIA = Atlas(L.ATLAS, L.MEDIA_REGIONS)
FACE = H.face_uv(ATLAS, "face", L.SPAN)
SCREENS = ("boot", "title", "game1", "game2")


def dome(name, r, h, m, swatch, towards=-1):
    """A dome of radius r standing h out of its base, facing the viewer (towards -1) or away (towards 1)."""
    # Its top a flat cap: a point there smooths its shading into a blot over the printed letter.
    profile = [(r, -1.5)] + [(r * math.cos(math.radians(72.0) * k / 5), h * math.sin(math.radians(72.0) * k / 5))
                             for k in range(6)]
    part = lathe(name, profile, m["case"], 24)
    part.data.transform(Matrix.Rotation(math.radians(-90.0 * towards), 4, "X"))
    return coloured(part, m["case"], ATLAS, swatch)


def printed(part, m, at):
    """Paints the faces of a part facing the viewer with the face's print, as it lies at `at` on the face."""
    part.data.transform(Matrix.Translation((at[0], 0.0, at[1])))
    paint(part, m["case"], FACE, lambda c, n, kind: n.y < -0.5)
    part.data.transform(Matrix.Translation((-at[0], 0.0, -at[1])))
    return part


def back(m):
    """The raised middle of the back, cut for the card's slot and its window, and the grips."""
    bx0, bx1, bz0, bz1 = L.BLOCK["rect"]
    top = L.DEPTH + L.BLOCK["out"]
    block = plate("block", rounded(0.0, (bz0 + bz1) / 2, bx1 - bx0, bz1 - bz0, L.BLOCK["r"], 4), L.DEPTH - 3.0, top,
                  m["case"])
    bevel(block, 2.5, segments=3, angle=50)
    w, t, _ = L.CARD["size"]
    y = L.CARD["y"]
    boolean(block, box("slot", -w / 2 - 0.6, w / 2 + 0.6, y - t / 2 - 0.5, y + t / 2 + 0.5, L.HEIGHT - 50.0,
                       L.HEIGHT + 5.0, m["dark"]))
    boolean(block, box("window", -w / 2 - 0.3, w / 2 + 0.3, y - t / 2 - 0.2, top + 1.0, bz1 - L.WINDOW_BACK,
                       L.HEIGHT + 5.0, m["dark"]))
    coloured(block, m["case"], ATLAS, "body")
    paint(block, m["case"], H.back_uv(ATLAS, "rear", L.BLOCK["rect"]), lambda c, n, kind: n.y > 0.9 and c.y > top - 0.5
          and kind == "case")
    grips = []
    gx, gz = L.GRIPS["at"]
    for sign in (-1, 1):
        grip = dome("grip", L.GRIPS["r"], L.GRIPS["out"], m, "body", towards=1)
        grip.data.transform(Matrix.Translation((sign * gx, L.DEPTH - 2.0, gz)))
        grips.append(grip)
    return [block] + grips


def shell(m):
    part = H.body("gp32", L.outline(), L.DEPTH, m["case"], front=3.0, back=5.0)
    coloured(part, m["case"], ATLAS, "body")
    paint(part, m["case"], FACE, lambda c, n, kind: n.y < -0.9 and kind == "case")
    return [part] + back(m)


def frame(m):
    fx0, fx1, fz0, fz1 = L.FRAME["rect"]
    part = plate("frame", rounded((fx0 + fx1) / 2, (fz0 + fz1) / 2, fx1 - fx0, fz1 - fz0, L.FRAME["r"], 5),
                 -L.FRAME["proud"], 1.0, m["frame"])
    bevel(part, 0.8, segments=2, angle=50)
    coloured(part, m["frame"], ATLAS, "frame")
    H.paint_face(part, m["frame"], FACE)
    return part


def shoulders(m):
    """L and R: bands along the top corners, standing out of the outline, mid-depth."""
    a, b = L.SHOULDER["along"]
    run = L.RIGHT[a:b + 1]
    out = []
    for p, q in zip([run[0]] + run[:-1], run[1:] + [run[-1]]):
        dx, dz = q[0] - p[0], q[1] - p[1]
        k = math.hypot(dx, dz)
        out.append((dz / k, -dx / k))                      # the outline runs anticlockwise: outwards is its right
    inner = [(x - nx * 1.0, z - nz * 1.0) for (x, z), (nx, nz) in zip(run, out)]
    outer = [(x + nx * L.SHOULDER["out"], z + nz * L.SHOULDER["out"]) for (x, z), (nx, nz) in zip(run, out)]
    parts = []
    for sign in (1, -1):
        outline = [(sign * x, z) for x, z in inner + list(reversed(outer))]
        if sign < 0:
            outline.reverse()
        part = plate("shoulder", outline, *L.SHOULDER["y"], m["frame"])
        bevel(part, 0.8, segments=2, angle=50)
        parts.append(coloured(part, m["frame"], ATLAS, "frame"))
    return parts


def led(m, swatch, r):
    part = lathe("led", [(r, -1.5), (r, 0.3), (r * 0.6, 0.8)], m["case"], 12)
    return coloured(part, m["case"], ATLAS, swatch)


def dpad(m):
    x, z = L.DPAD["at"]
    disc = plate("dpad", H.circle(x, z, L.DPAD["r"], 32), -2.0, 1.0, m["case"])
    bevel(disc, 0.6, segments=2, angle=50)
    cross = plate("cross", H.cross(x, z, L.DPAD["arm"], L.DPAD["half"]), -2.8, -1.5, m["case"])
    bevel(cross, 0.4, segments=1, angle=50)
    part = join([disc, cross], "dpad")
    coloured(part, m["case"], ATLAS, "button")
    H.paint_face(part, m["case"], FACE, keep=lambda c, n, kind: n.y < -0.5)
    part.data.transform(Matrix.Translation((-x, 0.0, -z)))
    return part


def card(m):
    """The SmartMedia card, its label out of the back, its bottom's middle at its origin."""
    w, t, h = L.CARD["size"]
    part = box("card", -w / 2, w / 2, -t / 2, t / 2, 0.0, h, m["case"])
    bevel(part, 0.25, segments=1)
    coloured(part, m["case"], ATLAS, "card")
    label, pads = ATLAS.uv("card", w, h), ATLAS.uv("pads", w, h)
    paint(part, m["case"], lambda co: label(w / 2 - co.x, h - co.z), lambda c, n, kind: n.y > 0.9)
    paint(part, m["case"], lambda co: pads(co.x + w / 2, h - co.z), lambda c, n, kind: n.y < -0.9)
    return part


# ---- The focused clip ------------------------------------------------------------------------------------------------

ABOVE = 64.0


def showing(f):
    if 50 <= f < 80:
        return "boot"
    if 80 <= f < 102:
        return "title"
    if 102 <= f < 188:
        return "game1" if ((f - 102) // 8) % 2 == 0 else "game2"
    return None


def timeline(f):
    if f < 6 or f >= 222:
        lift = Pose(scale=HIDDEN)
    elif f < 16:
        lift = Pose(z=ABOVE, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 15)))
    elif f < 32:
        lift = Pose(z=ABOVE + 6.0 * math.sin(math.pi * phase(f, 16, 32)), spin=360.0 * smooth(phase(f, 16, 32)))
    elif f < 44:
        lift = Pose(z=ABOVE * (1 - ease_in(phase(f, 32, 44))))
    elif f < 198:
        lift = Pose(z=1.0 * math.exp(-(f - 44) / 3.0) * abs(math.sin(math.pi * (f - 44) / 5.0)))
    elif f < 212:
        lift = Pose(z=ABOVE * ease_out(phase(f, 198, 212)))
    else:
        lift = Pose(z=ABOVE, scale=max(HIDDEN, 1 - ease_in(phase(f, 212, 222))))
    poses = showing_poses(SCREENS, showing, f)
    poses.update({"card": lift, "led_on": Pose() if 46 <= f < 192 else Pose(scale=HIDDEN),
                  "start": Pose(y=1.0 * tap(f, 96, 3)),
                  "button_a": Pose(y=1.4 * max(tap(f, f0) for f0 in (114, 138, 162))),
                  "button_b": Pose(y=1.4 * max(tap(f, f0) for f0 in (124, 148, 172)))})
    t = phase(f, 104, 184)
    wave = math.sin(math.pi * t)
    poses["dpad"] = Pose(pitch=6.0 * math.sin(2 * math.pi * 4 * t) * wave,
                         roll=6.0 * math.sin(2 * math.pi * 3 * t + 0.8) * wave)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed_image = bpy.data.images.load(os.path.join(images, "gp32_print.png"))
    m = materials(dict(case="#FFFFFF", frame="#FFFFFF", glass="#FFFFFF", dark=L.COLOURS["dark"]), ROUGHNESS,
                  dict(case=printed_image, frame=printed_image,
                       glass=bpy.data.images.load(os.path.join(images, "gp32_media.png"))))

    select = printed(dome("select", L.BUTTONS["small"], 2.0, m, "button"), m, L.BUTTONS["select"])
    select.data.transform(Matrix.Translation((L.BUTTONS["select"][0], 0.0, L.BUTTONS["select"][1])))
    light = led(m, "led", L.LED["r"])
    lx, ly = L.LED["at"]
    light.data.transform(Matrix.Translation((lx, ly, L.HEIGHT)))
    whole = smoothed(join(shell(m) + [frame(m), select, light] + shoulders(m), "gp32"), 40.0)

    w, t, h = L.CARD["size"]
    seat = Vector((0.0, L.CARD["y"], L.HEIGHT + L.CARD["out"] - h))
    r = L.BUTTONS["r"]
    parts = {"card": (card(m), seat),
             "led_on": (smoothed(led(m, "led_on", L.LED["r"] + 0.15), 50.0), Vector((lx, ly, L.HEIGHT + 0.05))),
             "dpad": (smoothed(dpad(m), 40.0), Vector((L.DPAD["at"][0], 0.0, L.DPAD["at"][1]))),
             "button_a": (smoothed(printed(dome("button_a", r, 3.0, m, "button"), m, L.BUTTONS["a"]), 50.0),
                          Vector((L.BUTTONS["a"][0], 0.0, L.BUTTONS["a"][1]))),
             "button_b": (smoothed(printed(dome("button_b", r, 3.0, m, "button"), m, L.BUTTONS["b"]), 50.0),
                          Vector((L.BUTTONS["b"][0], 0.0, L.BUTTONS["b"][1]))),
             "start": (smoothed(printed(dome("start", L.BUTTONS["small"], 2.0, m, "button"), m, L.BUTTONS["start"]),
                                50.0), Vector((L.BUTTONS["start"][0], 0.0, L.BUTTONS["start"][1])))}
    sw, sh = L.SCREEN["size"]
    sx, sz = L.SCREEN["at"]
    parts.update(H.screens(SCREENS, sw, sh, MEDIA, m["glass"], (sx, -L.FRAME["proud"] - 0.05, sz)))
    finish("gp32", whole, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "GP32")


if __name__ == "__main__":
    main()
