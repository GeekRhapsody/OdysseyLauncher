"""The console theme's N-Gage system model (godot/themes/console/models/systems/ngage.glb): Nokia's N-Gage of 2003, the
first one, standing up.

Built in Blender from ngage_layout.py's measurements (its docstring has the photographs they're from). The shell is one
wall of rows round the outline (shell()): the front's edge rolls into the sides, a small round along the top and a deep
leaning one along the bottom, and the back's the same. The face is a flat sheet that falls away to the ends (relief.py),
with the lens let into it; every key is a plate cut to its own outline and laid on it, 5 and 7 domed; the D-pad a spun
disc, dished, standing 2 mm out. The keys' dark gaps are in the print, on the keys' own feet too, so that the thin lines
stay whole in the grid. The lamp's light and the shade in the hollows are baked into the vertex colours
(ngage_layout.plastic(), relief.shade()). The printing is ngage_print.py's: the face and the back square on, the sides
unrolled.

The LCD is the `video` material (A6 Card videos): while the card is focused the launcher plays the theme's video for it
there (godot/themes/console/videos/ngage.mp4, drawn by ngage_video.py), frame for frame with the clip, starting it again
each time the clip loops; otherwise, and where there's no decoder, it shows its own texture, the screen switched off.

A node tree (card.finish()): the root holding the set; the set holding the power key on the right end, the D-pad, and
the keys the game is played on, 5 and 7.

The `focused` clip (10 s, looping; its timing is ngage_layout.py's, which the video follows): the power key; NOKIA; the
menu, the D-pad moving to the game's icon and its middle pressed; the made-up game's title, 5; the game, flown on the
D-pad, 5 firing and 7 dropping its bombs; the power key again, and the screen goes dark.

Three materials (case, glass, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/ngage_print.py artifacts/ngage
    python tools/console-models/ngage_video.py artifacts/made-up-games godot/themes/console/videos/ngage.mp4
    blender -b --factory-startup --python tools/console-models/ngage.py -- artifacts/ngage godot/themes/console/models/systems/ngage.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handheld as H  # noqa: E402
import ngage_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from relief import Sheet, inside, lathe, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

ROUGHNESS = dict(case=0.5, glass=0.22, video=0.3)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
FACE = H.face_uv(ATLAS, "face", L.FACE_BOX)
BACK = H.back_uv(ATLAS, "back", L.FACE_BOX)
TURNED = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()
OUTLINE = L.outline()
ROUND, WHOLE = L.around(OUTLINE)


# ---- The shell -------------------------------------------------------------------------------------------------------

def outward(points):
    """Each point's way out of a closed line running anticlockwise."""
    out = []
    for (ax, az), (bx, bz) in zip(points[-1:] + points[:-1], points[1:] + points[:1]):
        length = math.hypot(bx - ax, bz - az)
        out.append(((bz - az) / length, (ax - bx) / length))
    return out


def side_uv(s, y, top):
    """Where a point of the sides is in the print: s round from the top's middle, y back."""
    region, start, span = ("side_top", -L.SPLIT - 1.0, 2 * L.SPLIT + 2.0) if top else ("side_foot", L.SPLIT - 1.0, WHOLE - 2 * L.SPLIT + 2.0)
    y0, y1 = L.SIDE_Y
    return ATLAS.uv(region, span, y1 - y0)((s if top else s % WHOLE) - start, y - y0)


def shell(m):
    """The sides, from the back's flat to the face's: rows round the outline, their print unrolled. Also the back's row
    and the face's, (x, y, z) each."""
    ways = outward(OUTLINE)
    fronts, backs = ([L.roll(rolls, s) for s in ROUND] for rolls in (L.FRONT_ROLLS, L.BACK_ROLLS))

    def row(k, rolls, place):
        points = [(x - nx * r[k][0], z - nz * r[k][0], r[k][1]) for (x, z), (nx, nz), r in zip(OUTLINE, ways, rolls)]
        return [(x, place(x, deep), z) for x, z, deep in points]
    rows = [row(k, backs, lambda x, deep: L.BACK - deep) for k in range(len(backs[0]))]
    rows += [row(k, fronts, lambda x, deep: L.face_y(x) + deep) for k in range(L.ROLL)]
    part = strip("sides", rows, m["case"], closed=True)
    count = len(OUTLINE)
    uv = part.data.uv_layers.new(name="UVMap").data
    for i, p in enumerate(part.data.polygons):
        r = i // count
        plan = BACK if r < 2 else FACE if r >= len(rows) - 4 else None                   # the inner rows face the back, or the front
        s = [ROUND[part.data.loops[k].vertex_index % count] for k in p.loop_indices]
        if max(s) - min(s) > WHOLE / 2:                    # the bottom's middle, where the count starts again
            s = [v % WHOLE for v in s]
        top = abs(sum(s) / len(s)) < L.SPLIT
        for k, along in zip(p.loop_indices, s):
            co = part.data.vertices[part.data.loops[k].vertex_index].co
            uv[k].uv = plan(co) if plan else side_uv(along, co.y, top)
    return part, rows[0], rows[-1]


def grown(outline, by):
    return [(x + nx * by, z + nz * by) for (x, z), (nx, nz) in zip(outline, outward(outline))]


def face(m, row):
    """The face from its edge's last row, sloping down to the lens; the lens; and the LCD in it."""
    rim, lens = [(x, z) for x, _, z in row], L.lens_outline()
    slope = grown(lens, 0.55)
    x0, x1, z0, z1 = L.SCREEN
    lcd = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    height = lambda x, z: -L.face_y(x)                                                    # noqa: E731
    stand = lambda x, z, h: (x, -h, z)                                                    # noqa: E731

    sheet = Sheet()
    sheet.line(rim, height, closed=True)
    sheet.line(slope, height, closed=True)
    sheet.line(lens, lambda x, z: -L.LENS_Y, closed=True)
    around = lambda x, z: inside(rim, x, z) and not inside(slope, x, z)                    # noqa: E731
    sheet.fill(around, height, 5.0)
    top = sheet.build("face", lambda x, z: inside(rim, x, z) and not inside(lens, x, z), m["case"], place=stand)
    paint(top, m["case"], FACE, lambda c, n, kind: True)

    glass = Sheet()
    glass.line(lens, lambda x, z: -L.LENS_Y, closed=True)
    glass.line(lcd, lambda x, z: -L.LENS_Y, closed=True)
    pane = glass.build("lens", lambda x, z: inside(lens, x, z) and not inside(lcd, x, z), m["glass"], place=stand)
    paint(pane, m["glass"], FACE, lambda c, n, kind: True)

    screen = Sheet()
    screen.line(lcd, lambda x, z: -L.LENS_Y, closed=True)
    lit_ = screen.build("lcd", lambda x, z: inside(lcd, x, z), m["video"], place=stand)
    paint(lit_, m["video"], lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)), lambda c, n, kind: True)
    return [smoothed(part, 25.0) for part in (top, pane, lit_)]


def back(m, row):
    rim = [(x, z) for x, _, z in row]
    sheet = Sheet()
    sheet.line(rim, lambda x, z: L.BACK, closed=True)
    sheet.fill(lambda x, z: inside(rim, x, z), lambda x, z: L.BACK, 11.0)
    part = sheet.build("back", lambda x, z: inside(rim, x, z), m["case"], place=lambda x, z, h: (x, h, z), flip=True)
    paint(part, m["case"], BACK, lambda c, n, kind: True)
    return smoothed(part)


# ---- The keys --------------------------------------------------------------------------------------------------------

def key(name, m):
    """A key on the face, cut to its outline: its foot in its dark gap, a small round to its top; 5's and 7's domes."""
    ring = L.shapes("key_" + name)[0]
    if sum(ax * bz - bx * az for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1])) < 0:
        ring = ring[::-1]
    at = lambda x, z, out: (x, L.face_y(x) - out, z)                                     # noqa: E731
    rings = [(grown(ring, 0.3), -0.25), (grown(ring, 0.16), L.KEY_OUT * 0.6), (ring, L.KEY_OUT * 0.88), (inset(ring, 0.35), L.KEY_OUT)]
    parts = [solid("key_" + name, [[at(x, z, out) for x, z in points] for points, out in rings[::-1]], m["case"])]
    if name in L.DOMES:
        (cx, cz), r, high = L.DOMES[name]
        circles = [(r * math.cos(a), high * math.sin(a)) for a in (math.pi / 2 * k / 5 for k in range(5))]
        parts.append(solid("dome", [[at(x, z, L.KEY_OUT - 0.05 + up) for x, z in H.circle(cx, cz, q, 32)] for q, up in circles[::-1]], m["case"]))
    part = join(parts, "key_" + name) if len(parts) > 1 else parts[0]
    paint(part, m["case"], FACE, lambda c, n, kind: True)
    return smoothed(part, 50.0)


def dpad(m):
    """The disc, lying on the slope of the face, its middle at its origin."""
    d = L.DPAD
    part = lathe("dpad", L.DPAD_PROFILE, m["case"], 48)
    part.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))                      # its axis towards the viewer
    r = d["r"]
    uv = ATLAS.uv("dpad", 2 * r, 2 * r)
    paint(part, m["case"], lambda co: uv(co.x + r, r - co.z), lambda c, n, kind: True)
    paint(part, m["case"], ATLAS.swatch("key"), lambda c, n, kind: n.y > -0.3)
    part.data.transform(Matrix.Rotation(math.radians(d["tilt"]), 4, "Z"))
    x, z = d["at"]
    return smoothed(part, 50.0), Vector((x, L.face_y(x), z))


def power(m):
    """The power key: an oval standing a little out of the right end, its middle at its origin."""
    p = L.POWER
    i = min(range(len(ROUND)), key=lambda k: abs(ROUND[k] - p["s"]))
    (x, z), (nx, nz) = OUTLINE[i], outward(OUTLINE)[i]
    along, out = Vector((nz, 0.0, -nx)), Vector((nx, 0.0, nz))
    oval = [(p["r"][0] * math.cos(a), p["r"][1] * math.sin(a)) for a in (2 * math.pi * k / 24 for k in range(24))]
    place = Vector((x, p["y"], z)) + along * (p["s"] - ROUND[i])

    def ring(k, up):
        return [tuple(along * (a * k) + Vector((0.0, b * k, 0.0)) + out * up) for a, b in oval]
    part = solid("power", [ring(0.9, 0.5), ring(1.0, 0.35), ring(1.0, -0.4)], m["case"])
    paint(part, m["case"], lambda co: side_uv(p["s"] + co.dot(along), p["y"] + co.y, True), lambda c, n, kind: True)
    return smoothed(part, 50.0), place, out


# ---- The focused clip ------------------------------------------------------------------------------------------------

def press(f, f0, hold=2):
    """A press at f0: in over two frames, held, out over three."""
    return L.smooth((f - f0) / 2) * (1 - L.smooth((f - f0 - 2 - hold) / 3))


def pushed(f):
    """Which way the D-pad is rocked at f, (across, up) from -1 to 1: through the menu, then after the plane."""
    across = sum(press(f, f0) for f0, way in L.MOVES if way == "right")
    up = -sum(press(f, f0) for f0, way in L.MOVES if way == "down")
    if L.GAME <= f < L.OFF:
        across = max(-1.0, min(1.0, (L.steer(f + 1) - L.steer(f - 2)) / 5.0))
    return across, up


def timeline(f, out):
    held = max(L.smooth((f - a) / 3) * (1 - L.smooth((f - b) / 3)) for a, b in (L.POWER_ON, L.POWER_OFF))
    across, up = pushed(f)
    fire = max([press(f, L.START, 3)] + [press(f, f0) for f0 in L.FIRE])
    return {
        "power": Pose(x=-0.45 * held * out.x, z=-0.45 * held * out.z),
        "dpad": Pose(spin=5.0 * across, pitch=-5.0 * up, y=0.7 * press(f, L.OPEN, 3)),
        "key_k5": Pose(y=0.5 * fire),
        "key_k7": Pose(y=0.5 * max(press(f, f0, 3) for f0 in L.BOMB)),
    }


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printing = bpy.data.images.load(os.path.join(images, "ngage_print.png"))
    m = materials(dict(case="#FFFFFF", glass="#FFFFFF", video="#FFFFFF"), ROUGHNESS,
                  dict(case=printing, glass=printing, video=bpy.data.images.load(os.path.join(images, "ngage_screen.png"))))

    sides, rear, front = shell(m)
    still = [key(name, m) for name in L.KEYS if name not in L.DOMES]
    whole = join([smoothed(sides, 40.0)] + face(m, front) + [back(m, rear)] + still, "ngage")
    disc, disc_at = dpad(m)
    button, button_at, way = power(m)
    parts = {"dpad": (disc, disc_at), "power": (button, button_at)}
    for name, (at, _, _) in L.DOMES.items():
        part, where = key(name, m), Vector((at[0], L.face_y(at[0]), at[1]))
        part.data.transform(Matrix.Translation(-where))
        parts["key_" + name] = (part, where)
    for part, where in parts.values():
        part.location = where
    objects = [whole] + [part for part, _ in parts.values()]
    shade(objects, objects, reach=6.0, strength=0.6, rays=64)
    lit(objects, L.plastic, TURNED)
    finish("ngage", whole, parts, lambda f: timeline(f, way), L.LENGTH, L.YAW, L.PITCH, out, "N-Gage", shaded=True)


if __name__ == "__main__":
    main()
