"""The console theme's ZX81 system model (godot/themes/console/models/systems/zx81.glb): a ZX81 with the 16K RAM pack in its
slot, in front of a portable television on a plain stand, its K cursor on the screen.

Built in Blender from the real computer's measurements (zx81_layout.py has them, and the photographs they come from). The
case is one skin through rings round it: the lower shell drawing in under the seam, the upper one leaning in to rounded edges,
and the top between them following the real outline: the keyboard's rim, the fold, the long slope and the turn up at the back.
The left end's openings and the back's slot are cut, with the sockets and the RAM pack's connector in them. The membrane, its
keys and the moulded names are printed. relief.shade() bakes how much of the sky each corner sees. The television is
zx81_tv.py's, its stand monitor_stand.py's. The printing is one texture drawn by zx81_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the
launcher plays the theme's video for it there (godot/themes/console/videos/zx81.mp4, drawn by zx81_video.py), starting it
again each time the clip loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the K
cursor. The real computer has no light, so the card has none.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end, the RAM
pack's, towards the viewer, the top tipped up; then the model spec's fit) holding the set; the set holding the keys the clip
presses. A membrane doesn't travel, so each is a copy of the key's printing dimpled as under a finger, which appears over it
while it's held and is shrunk to nothing otherwise.

The `focused` clip (11 s, looping; its timing is zx81_layout.py's, which the video follows frame for frame) loads a game from
tape: J types LOAD, SHIFT and P twice the quotes, then NEW LINE; the tape's bands drift over the screen, the game comes up
and 5 and 8 steer its ship; then the computer is switched off and on again.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/zx81_print.py artifacts/zx81
    python tools/console-models/zx81_video.py godot/themes/console/videos/zx81.mp4
    blender -b --factory-startup --python tools/console-models/zx81.py -- artifacts/zx81 godot/themes/console/models/systems/zx81.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zx81_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose  # noqa: E402
from mega_drive_cartridge import boolean, box, join, new_object  # noqa: E402
from relief import shade  # noqa: E402
from zx81_tv import ATLAS, television, tint  # noqa: E402

TILT_YAW = -15.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 31.0    # degrees about the horizontal: the top tips up towards the viewer
ACROSS = (1.0, 0.6, 0.2, -0.2, -0.6, -1.0)                     # where the top is sampled across the case, for the shade


# ---- The case ----------------------------------------------------------------------------------------------------------

def ring(front, side, back, height):
    """The right half of the case from above, front to back, drawn in by so much at the front, the ends and the back;
    height(y) gives each point's z. A corner drawn in tightens, down to a small round."""
    w, points = L.WIDTH / 2, []
    turn = [math.radians(a) for a in (0, 22.5, 45, 67.5, 90)]

    def corner(y, inward, way):
        r = max(0.8, L.CORNER - min(inward, side(y)))
        return [(w - side(y) - r + r * math.sin(a), y + way * (inward + r - r * math.cos(a))) for a in turn]
    points += corner(0.0, front(0.0), 1) + [(w - side(y), y) for y in L.STATIONS]
    points += corner(L.DEPTH, back(L.DEPTH), -1)[::-1]
    return [(x, y, height(y)) for x, y in points]


def rings():
    """The case's rings, from the table up."""
    def at(value):
        return lambda y: value
    out = [ring(at(f), at(s), at(b), lambda y, k=k: k * L.between(L.SEAM, y)) for k, f, s, b in reversed(L.LOWER)]
    lean = L.LEAN
    for a in (0, 30, 60, 90):
        def edge(start, a=a):
            return lambda y: start + L.arc(L.between(L.EDGE, y), a)[0]
        out.append(ring(edge(lean["front"]), edge(lean["side"]), edge(lean["back"]),
                        lambda y, a=a: L.between(L.DECK, y) - L.arc(L.between(L.EDGE, y), a)[1]))
    return out


def skin(mat):
    """The case: the rings joined up its sides, the bottom, and the top in strips across it."""
    bm = bmesh.new()
    loops = []
    for half in rings():
        right = [bm.verts.new(p) for p in half]
        left = [bm.verts.new((-x, y, z)) for x, y, z in half]
        loops.append((right, left))
    for (r0, l0), (r1, l1) in zip(loops, loops[1:]):
        a, b = r0 + l0[::-1], r1 + l1[::-1]
        for i in range(len(a)):
            j = (i + 1) % len(a)
            bm.faces.new([a[i], a[j], b[j], b[i]])
    right, left = loops[0]
    bm.faces.new(left + right[::-1])
    right, left = loops[-1]
    rows = [[r] + [bm.verts.new((r.co.x * k, r.co.y, r.co.z)) for k in ACROSS[1:-1]] + [l] for r, l in zip(right, left)]
    for a, b in zip(rows, rows[1:]):
        for i in range(len(ACROSS) - 1):
            bm.faces.new([a[i], b[i], b[i + 1], a[i + 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_object("case", bm, mat)


def round_hole(name, y, z, r, x0, x1, mat, n=20):
    """A cylinder along x."""
    return solid(name, [[(x, y + r * math.cos(2 * math.pi * k / n), z + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
                        for x in (x0, x1)], mat)


def computer(mat):
    """The case, its openings, and the sockets in them."""
    body = skin(mat)
    w, hole, jacks = L.WIDTH / 2, L.TV_HOLE, L.JACKS
    y0, y1, z0, z1 = jacks["panel"]
    boolean(body, box("jacks", -w - 5.0, -w + jacks["sunk"], y0, y1, z0, z1, mat))
    (a, b), (c, d) = hole["y"], hole["z"]
    square = rounded((a + b) / 2, (c + d) / 2, b - a, d - c, hole["r"], 3)
    boolean(body, solid("tv_hole", [[(x, y, z) for y, z in square] for x in (-w - 5.0, -w + hole["deep"])], mat))
    for y in jacks["y"].values():
        boolean(body, round_hole("jack", y, jacks["z"], jacks["r"], -w - 5.0, -w + jacks["deep"], mat))
    x0, x1, z0, z1 = L.SLOT
    boolean(body, box("slot", x0, x1, L.DEPTH - 12.0, L.DEPTH + 5.0, z0, z1, mat))

    long, tall = L.DEPTH + 2 * L.MARGIN, 42.0
    tint(body, mat, "case")
    tint(body, mat, "lower", lambda c, n: c.z < L.between(L.SEAM, c.y) - 0.1)
    left, right = ATLAS.uv("left", long, tall), ATLAS.uv("right", long, tall)
    paint(body, mat, lambda co: left(L.DEPTH + L.MARGIN - co.y, tall - co.z), lambda c, n, kind: n.x < -0.5 and c.x < -w + 9.0)
    paint(body, mat, lambda co: right(co.y + L.MARGIN, tall - co.z), lambda c, n, kind: n.x > 0.5 and c.x > w - 9.0)
    top = ATLAS.uv("top", L.WIDTH + 2 * L.MARGIN, long)
    paint(body, mat, lambda co: top(co.x + w + L.MARGIN, L.DEPTH + L.MARGIN - co.y),
          lambda c, n, kind: n.z > 0.5 and c.z > L.between(L.DECK, c.y) - 4.5)
    tint(body, mat, "dark", lambda c, n: x0 < c.x < x1 and z0 - 0.1 < c.z < z1 + 0.1 and L.DEPTH - 12.5 < c.y < L.DEPTH - 0.8)
    tint(body, mat, "dark", lambda c, n: -w + jacks["sunk"] + 0.05 < c.x < -w + jacks["deep"] + 0.1 and y0 < c.y < b + 0.1
         and 5.0 < c.z < d + 0.1 and (abs(n.x) < 0.3 or c.x > -w + 4.5))
    return [body] + sockets(mat)


def sockets(mat):
    """The television's phono socket and the three jacks."""
    w, s, jacks = L.WIDTH / 2, L.SOCKET, L.JACKS
    parts = [tint(round_hole("socket", s["y"], s["z"], s["r"], -w + 0.8, -w + 5.2, mat), mat, "metal")]
    parts.append(tint(round_hole("socket_ring", s["y"], s["z"], s["r"] * 0.78, -w + 0.6, -w + 1.5, mat), mat, "ring"))
    parts.append(tint(round_hole("socket_hole", s["y"], s["z"], s["hole"], -w + 0.5, -w + 1.5, mat, 12), mat, "dark"))
    for y in jacks["y"].values():
        parts.append(tint(round_hole("jack", y, jacks["z"], 3.7, -w + 2.0, -w + 6.2, mat), mat, "socket"))
        parts.append(tint(round_hole("jack_hole", y, jacks["z"], 1.8, -w + 1.9, -w + 3.0, mat, 12), mat, "dark"))
    return parts


def pack(mat):
    """The RAM pack: two shells that draw in a little from their joint, and the connector in the computer's slot."""
    (x0, x1), (z0, z1), (face, joint, back) = L.PACK["x"], L.PACK["z"], L.PACK["y"]
    draft, r = L.PACK["draft"], L.PACK["r"]

    def section(y, inset):
        return [(x, y, z) for x, z in rounded((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 2 * inset, z1 - z0 - 2 * inset, r, 3)]
    round_off = [(0.0, 1.1), (0.35, 0.45), (1.1, 0.0)]                                  # the faces' edges: (in from the face, in)
    front = solid("pack_front", [section(face + d, draft + i) for d, i in round_off] + [section(joint, 0.0)], mat)
    rear = solid("pack_back", [section(joint - 0.2, 0.3)]
                 + [section(back - d, draft + 0.3 + i) for d, i in reversed(round_off)], mat)
    tint(front, mat, "pack")
    tint(rear, mat, "pack")
    print_ = ATLAS.uv("pack", x1 - x0, z1 - z0)
    paint(front, mat, lambda co: print_(co.x - x0, z1 - co.z), lambda c, n, kind: n.y < -0.9)
    a, b, c, d = L.CONNECTOR
    return [front, rear, tint(box("connector", a, b, L.DEPTH - 11.0, face + 1.0, c, d, mat), mat, "socket")]


# ---- The keys ----------------------------------------------------------------------------------------------------------

def pressed_keys(mat):
    """Each key the clip presses, as it looks with a finger on it: its printing on a film just over the membrane."""
    parts = {}
    w, d = L.KEY["width"], L.KEY["depth"]
    for name in L.PRESSED:
        x, y = L.keys()[name]
        rx, ry, rw, rh = L.pressed_region(name)
        film = solid("key_" + name, [[(a, b, L.between(L.DECK, y + b) - L.between(L.DECK, y) + up)
                                      for a, b in rounded(0.0, 0.0, w, d, L.KEY["radius"], 3)] for up in (0.02, 0.16)], mat)
        paint(film, mat, lambda co, at=(rx, ry, rw, rh): ((at[0] + (co.x / w + 0.5) * at[2]) / L.ATLAS,
                                                          1 - (at[1] + (0.5 - co.y / d) * at[3]) / L.ATLAS), lambda c, n, kind: True)
        parts["key_" + name] = (film, Vector((x, y, L.between(L.DECK, y))))
    return parts


# ---- The focused clip --------------------------------------------------------------------------------------------------

def timeline(f):
    return {"key_" + name: Pose(scale=1.0 if L.held(name, f) else HIDDEN) for name in L.PRESSED}


# ---- Main --------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.56, video=0.6),
                  dict(print=load("zx81_print.png"), video=load("zx81_screen.png")))
    mat = m["print"]
    machine = [smoothed(part, 24.0) for part in computer(mat)] + [smoothed(part, 40.0) for part in pack(mat)]
    behind, glass = television(mat, m["video"])
    behind = [smoothed(part, 35.0) for part in behind]
    keys = pressed_keys(mat)
    shade(machine + behind, machine + behind, reach=50.0, strength=0.7, ground=0.0)
    shade([glass] + [film for film, _ in keys.values()], [], strength=0.0)
    finish("zx81", join(machine + behind + [glass], "zx81"), keys, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "ZX81",
           shaded=True)


if __name__ == "__main__":
    main()
