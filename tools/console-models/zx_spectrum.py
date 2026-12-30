"""The console theme's ZX Spectrum system model (godot/themes/console/models/systems/zxspectrum.glb): a ZX Spectrum 48K
in front of a portable television on a plain stand, its copyright message on the screen.

Built in Blender from the real computer's measurements (zx_spectrum_layout.py has them, and the photographs they come
from). The case is one skin through its sections, front to back: the lip and its curl under, the ends curving in, the
keyboard's metal plate folded down over them, the slope across the case, the hump; the front and the back are the same
sections stopped at each height where the real ones lean, so its corners meet in the real one's ridge. The base is set in
under the lip, on four feet; the back's openings are cut, with the sockets in them. The 40 rubber keys stand in the plate,
rounding over to their printed tops. The words, the flash and the moulded sinclair are printed. relief.shade() bakes how
much of the sky each corner sees. The television is zx_spectrum_tv.py's, its stand
monitor_stand.py's. The printing is one texture drawn by zx_spectrum_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the
launcher plays the theme's video for it there (godot/themes/console/videos/zxspectrum.mp4, drawn by
zx_spectrum_video.py), starting it again each time the clip loops (A6 Card videos); otherwise, and where there's no
decoder, it shows its own texture, the copyright message. The real computer has no light, so the card has none.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end, with the
flash running down it, towards the viewer, the top tipped up; then the model spec's fit) holding the set; the set holding
the keys the clip presses.

The `focused` clip (13 s, looping; its timing is zx_spectrum_layout.py's, which the video follows frame for frame) loads
a game from tape: J types LOAD, SYMBOL SHIFT and P twice the quotes, then ENTER; the border shows the pilot tone's
stripes and the header's, Program: SPRINGHEEL, then the loading screen comes in a third at a time and its colours after
it; SPACE starts the game, P goes right and SPACE jumps; then the computer is switched off and on again.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/zx_spectrum_print.py artifacts/made-up-games artifacts/zx
    python tools/console-models/zx_spectrum_video.py artifacts/made-up-games godot/themes/console/videos/zxspectrum.mp4
    blender -b --factory-startup --python tools/console-models/zx_spectrum.py -- artifacts/zx godot/themes/console/models/systems/zxspectrum.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zx_spectrum_layout as L  # noqa: E402
from amiga import held, paint, rounded, solid, tap  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import Pose  # noqa: E402
from mega_drive_cartridge import boolean, box, join, new_object  # noqa: E402
from monitor_stand import stand  # noqa: E402
from relief import shade  # noqa: E402
from zx_spectrum_tv import ATLAS, television, tint  # noqa: E402

TILT_YAW = -15.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 26.0    # degrees about the horizontal: the top tips up towards the viewer
PRESS = 1.7          # how far a key goes down
PLATE_FOOT = L.FOLD[0][1]                                      # the plate's lower edge, where the slope ends too
STATIONS = (24.0, 46.0, 68.0), (114.0, 128.0)                  # where the plate and the hump are sampled, for the shade


# ---- The case ----------------------------------------------------------------------------------------------------------

def section(y, plate):
    """An end's section at y back, (in from the lip's side, up), from under the lip to the top: the plate's or the
    hump's, which rise a little towards the back."""
    points, rise, level = (L.FOLD, L.PLATE_SLOPE, 0.0) if plate else (L.END, L.HUMP_SLOPE, L.DEPTH - L.BACK[-1][1])
    top = points[-1][1]
    return L.LIP + [(e, z + rise * (y - level) * (z - PLATE_FOOT) / (top - PLATE_FOOT)) for e, z in points[1:]]


def row(plate, y_of):
    """One end's points across the case, each at the y that y_of(z) gives for its height."""
    out = []
    for k in range(len(L.LIP) + len(L.FOLD) - 1):
        y = 70.0
        for _ in range(3):
            e, z = section(y, plate)[k]
            y = y_of(z)
        out.append((L.WIDTH / 2 - e, y, z))
    return out


def skin(mat):
    """The upper shell and the lip: the ends' strips, joined across the case by the front, the top, the slope and the
    back; closed under the lip."""
    slope = lambda z: L.slope_y(max(z, PLATE_FOOT))  # noqa: E731
    front = [row(True, lambda z: L.between(L.FRONT, z))] + [row(True, lambda z, y=y: y) for y in STATIONS[0]] + [row(True, slope)]
    back = [row(False, slope)] + [row(False, lambda z, y=y: y) for y in STATIONS[1]]
    back.append(row(False, lambda z: L.DEPTH - L.between(L.BACK, z)))
    bm = bmesh.new()

    def verts(points, side):
        return [bm.verts.new((side * x, y, z)) for x, y, z in points]
    right, left = ([verts(points, side) for points in front + back] for side in (1, -1))
    middle, last = len(front), len(front[0]) - 1
    for rows in (right, left):
        for r, (a, b) in enumerate(zip(rows, rows[1:])):
            for i in range(last):
                bm.faces.new([a[i], a[i + 1], b[i + 1], b[i]])
    for r in range(len(right) - 1):
        bm.faces.new([right[r][last], left[r][last], left[r + 1][last], right[r + 1][last]])
    for r in (0, len(right) - 1):
        for i in range(last):
            bm.faces.new([right[r][i], left[r][i], left[r][i + 1], right[r][i + 1]])
    bm.faces.new([rows[0] for rows in right] + [rows[0] for rows in reversed(left)])
    bmesh.ops.remove_doubles(bm, verts=[v for rows in (right, left) for r in (middle - 1, middle) for v in rows[r]], dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object("case", bm, mat)


def unfolded(co):
    """Where a point of the plate or the hump's top is in the print: across, the fold laid flat."""
    e = L.WIDTH / 2 - abs(co.x)
    along = L.between(L.arc(L.FOLD), e) if co.y < L.slope_y(co.z) + 0.2 else 0.0
    flat = min(abs(co.x), L.WIDTH / 2 - L.FOLD[-1][0]) if along else abs(co.x)
    return math.copysign(flat + along, co.x)


def computer(mat):
    """The case, its base and feet, its back's openings and what shows in them."""
    b = L.BASE
    w, d = L.WIDTH - 2 * b["side"], L.DEPTH - b["front"] - b["back"]
    base = solid("base", [[(x, y, z) for x, y in rounded(0.0, b["front"] + d / 2, w - 2 * i, d - 0.2 * i, 4.0, 3)]
                          for z, i in b["rings"]], mat)
    body = skin(mat)
    for x0, x1, z0, z1 in L.PORTS.values():
        for shell in (body, base):
            boolean(shell, box("port", x0, x1, L.DEPTH - 9.0, L.DEPTH + 5.0, z0, z1, mat))
    tint(body, mat, "case")
    tint(body, mat, "slope", lambda c, n, kind: n.y < -0.5 and c.y > 20.0)
    tint(body, mat, "front", lambda c, n, kind: n.y < -0.5 and c.y < 4.0 or c.z < PLATE_FOOT and c.y < 100.0)
    tint(base, mat, "base")
    top = ATLAS.uv("top", L.TOP_WIDTH, L.DEPTH + 4.2)
    paint(body, mat, lambda co: top(unfolded(co) + L.TOP_WIDTH / 2, L.DEPTH - co.y),
          lambda c, n, kind: c.z > PLATE_FOOT and n.y > -0.4 and c.y > 3.9
          and (c.y < L.slope_y(c.z) - 0.3 or n.z > 0.3) and n.y < 0.6)
    rear = ATLAS.uv("back", L.WIDTH, 34.0)
    paint(body, mat, lambda co: rear(L.WIDTH / 2 - co.x, 34.0 - co.z), lambda c, n, kind: n.y > 0.7 and c.y > L.DEPTH - 4.0)
    for shell in (body, base):
        tint(shell, mat, "dark", lambda c, n, kind: c.y > L.DEPTH - 9.5 and any(
            x0 - 0.05 < c.x < x1 + 0.05 and z0 - 0.05 < c.z < z1 + 0.05 and (n.y > 0.9 or abs(n.y) < 0.1)
            for x0, x1, z0, z1 in L.PORTS.values()) and not (n.y > 0.9 and c.y > L.DEPTH - 8.9))
    return [body, base] + [tint(box("foot", x - fw / 2, x + fw / 2, y - fd / 2, y + fd / 2, 0.0, 1.6, mat), mat, "foot")
                           for x, y, fw, fd in L.FEET] + sockets(mat)


def sockets(mat):
    """What shows in the back's openings: the board's edge, the television's socket, the tape's two and the power's pin."""
    x0, x1, _, _ = L.PORTS["edge"]
    parts = [tint(box("board", x0 + 1.0, x1 - 1.0, L.DEPTH - 8.8, L.DEPTH - 3.0, 6.7, 8.2, mat), mat, "metal")]
    for name, r, out, colour in (("tv", 4.0, 1.5, "metal"), ("mic", 3.6, 3.0, "socket"), ("ear", 3.6, 3.0, "socket"),
                                 ("power", 1.3, 3.0, "metal")):
        a, b, c, d = L.PORTS[name]
        x, z = (a + b) / 2, (c + d) / 2 + (2.0 if name == "tv" else 0.0)
        rings = [[(x + q * math.cos(k * math.pi / 8), y, z + q * math.sin(k * math.pi / 8)) for k in range(16)]
                 for y, q in ((L.DEPTH - 8.8, r), (L.DEPTH - out, r), (L.DEPTH - out, r * 0.55), (L.DEPTH - out - 2.0, r * 0.5))]
        plug = tint(solid(name, rings, mat), mat, colour)
        parts.append(tint(plug, mat, "dark", lambda c, n, kind: n.y > 0.9 and c.y < L.DEPTH - out - 1.0))
    return parts


# ---- The keys ----------------------------------------------------------------------------------------------------------

def keys(mat):
    """The rubber keys, standing square to the plate, each rounding over to its printed top: the ones the clip presses
    apart."""
    static, moving = [], {}
    h, d, r = L.KEY["height"], L.KEY["depth"], L.KEY["radius"]
    top = ATLAS.uv("top", L.TOP_WIDTH, L.DEPTH + 4.2)
    pressed = set(L.TYPE) | {"space"}
    for name, (cx, cy, w) in L.keys().items():
        rings = [[(x, y, L.plate_z(y) + up) for x, y in rounded(cx, cy, w - 2 * i, d - 2 * i, r - i * 0.6, 3)]
                 for i, up in ((0.0, -0.5), (0.05, h - 1.2), (0.35, h - 0.4), (1.0, h))]
        cap = tint(solid("key_" + name, rings, mat), mat, "key")
        paint(cap, mat, lambda co: top(co.x + L.TOP_WIDTH / 2, L.DEPTH - co.y), lambda c, n, kind: n.z > 0.95)
        if name in pressed:
            moving["key_" + name] = smoothed(cap, 50.0)
        else:
            static.append(smoothed(cap, 50.0))
    return static, moving


# ---- The focused clip --------------------------------------------------------------------------------------------------

def timeline(f):
    t, play = L.TYPE, L.PLAY
    down = dict(key_j=tap(f, t["j"]), key_symbol_shift=held(f, (t["symbol_shift"],)), key_enter=tap(f, t["enter"]),
                key_p=max([tap(f, at) for at in t["p"]] + [held(f, play["right"])]),
                key_space=max(tap(f, at) for at in (play["start"] - 3,) + play["jumps"]))
    return {name: Pose(z=-PRESS * depth) for name, depth in down.items()}


# ---- Main --------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.6),
                  dict(print=load("zx_spectrum_print.png"), video=load("zx_spectrum_screen.png")))
    mat = m["print"]
    static, moving = keys(mat)
    machine = [smoothed(part, 32.0) for part in computer(mat)]
    set_, glass = television(mat, m["video"])
    for part in set_ + [glass]:
        part.data.transform(Matrix.Translation(L.TV_AT))
    ledge, (x, y, high) = L.TV["lip"][1], L.TV_AT                  # the ledge along its foot stands out in front
    shelf = stand(L.TV["width"], ledge + L.TV["tail"], high, (x, y - ledge), mat)
    behind = [smoothed(part, 32.0) for part in set_ + [tint(shelf, mat, "shelf")]]
    solids = machine + static + list(moving.values()) + behind
    shade(solids, solids, reach=60.0, strength=0.7, ground=0.0)
    shade([glass], [], strength=0.0)
    parts = {name: (obj, Vector()) for name, obj in moving.items()}
    finish("zxspectrum", join(machine + static + behind + [glass], "zxspectrum"), parts, timeline, L.LENGTH, TILT_YAW,
           TILT_PITCH, out, "ZX Spectrum", shaded=True)


if __name__ == "__main__":
    main()
