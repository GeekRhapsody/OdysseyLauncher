"""The Dreamcast card's controller, for dreamcast.py: the disc with its two wings running down into the grips, the grey
plate holding the VMU, its screen down in the plate's window, the stick in its crater, the D-pad, A B X Y and START. The
measurements are dreamcast_layout.PAD's; the printing (the badge, the letters, the groove round the disc) is
dreamcast_print.py's `media` texture, projected from above. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import dreamcast_layout as L
import plugs
from amiga import paint, rounded, solid
from card import smoothed
from mega_drive_cartridge import box, join
from relief import Sheet, distance, inside, lathe, shade, strip
from saturn import inset, smooth_outline

P = L.PAD
EDGE = 6.5                                                # the face's edge's rounding
FLOOR = 5.0                                               # how far down the plate's window the VMU's screen is


def outline():
    """The controller's outline, anticlockwise from above."""
    start, r = math.atan2(P["wing"][0][1], P["wing"][0][0]), P["r"]
    head = [(r * math.cos(a), r * math.sin(a)) for a in [start + (math.pi / 2 - start) * k / 7 for k in range(1, 8)]]
    right = [P["crotch"]] + P["wing"][::-1] + head        # up the right side, from the crotch to the head's middle
    left = [(-x, y) for x, y in right[1:-1]][::-1]
    return smooth_outline(right + left, per=2)


def face_z(x, y):
    """The face's height before its edge is rounded."""
    r = math.hypot(x, y)
    z = P["height"] - 2.4 * (min(r, 56.0) / 56.0) ** 2 - 0.2 * max(0.0, r - 56.0) - 0.12 * max(0.0, -40.0 - y)
    ridge = 31.0 + 0.42 * max(0.0, -47.0 - y)               # the grips' inner ridges; between them the face dips
    if y < -46.0 and abs(x) < ridge:
        z -= 3.0 * min(1.0, (-46.0 - y) / 14.0) * min(1.0, (ridge - abs(x)) / 4.0)
    return z


def body(m, around):
    """The body: its face, with the plate's window sunk into it, and its sides."""
    mat, edges = m["media"], list(zip(around, around[1:] + around[:1]))

    def top(x, y):
        d = min(EDGE, distance(edges, x, y))
        return face_z(x, y) - EDGE + math.sqrt(max(0.0, EDGE ** 2 - (EDGE - d) ** 2))
    x0, x1, y0, y1 = P["window"]
    middle, w, h = ((x0 + x1) / 2, (y0 + y1) / 2), x1 - x0, y1 - y0
    rim, floor = rounded(*middle, w, h, 5.0, 4), rounded(middle[0], middle[1] - 0.6, w - 4.0, h - 5.0, 1.5, 2)
    sheet = Sheet()
    sheet.line(around, top, closed=True)
    sheet.line(rim, top, closed=True)
    sheet.line(floor, [P["height"] - FLOOR] * len(floor), closed=True)
    for d in (0.5, 1.8, 4.2, 7.5):                          # rows near the edge, so its rounding is smooth
        for x, y in inset(around, d):
            if inside(around, x, y) and distance(edges, x, y) > 0.92 * d:
                sheet.points.append(Vector((x, y)))
                sheet.heights.append(top(x, y))
    sheet.fill(lambda x, y: inside(around, x, y) and distance(edges, x, y) > 9.0 and not inside(rim, x, y), top, 7.0)
    face = sheet.build("pad_face", lambda x, y: inside(around, x, y), mat)
    paint(face, mat, m["pad_uv"], lambda c, n, kind: True)
    rows = []
    for d, k in ((1.8, 0.1), (1.0, 0.3), (0.2, 0.75), (0.0, 1.0)):
        rows.append([(x, y, k * top(*around[i])) for i, (x, y) in enumerate(inset(around, d) if d else around)])
    side = strip("pad_side", rows, mat, closed=True)
    paint(side, mat, m["pad_case"], lambda c, n, kind: True)
    foot, below = [(x, y) for x, y, _ in rows[0]], Sheet()
    below.line(foot, [z for _, _, z in rows[0]], closed=True)
    under = below.build("pad_under", lambda x, y: inside(foot, x, y), mat, flip=True)
    paint(under, mat, m["pad_case"], lambda c, n, kind: True)
    return [face, side, under]


def capped(name, shape, z, height, mat, soft=0.9):
    """A button from its outline: straight sides and a softened top."""
    return solid(name, [[(x, y, z - 2.5) for x, y in shape], [(x, y, z + height - soft) for x, y in shape],
                        [(x, y, z + height - soft * 0.3) for x, y in inset(shape, soft * 0.3)],
                        [(x, y, z + height) for x, y in inset(shape, soft)]], mat)


def controls(m):
    """The parts that stand on the face: the set's (the crater, the D-pad, B, Y, START), then the moving ones by name,
    each (object, its place in the controller's frame)."""
    mat, still, moving = m["media"], [], {}

    def printed(part, at=(0.0, 0.0)):
        paint(part, mat, lambda co: m["pad_uv"](Vector((co.x + at[0], co.y + at[1], 0.0))), lambda c, n, kind: True)
        return part
    (sx, sy), wide, cap = P["stick"]
    base = face_z(sx, sy)
    crater = lathe("crater", [(wide, -3.0), (wide - 0.6, 2.6), (wide - 2.0, 3.9), (wide - 3.4, 3.7), (wide - 4.4, 0.4),
                              (0.0, 0.2)], mat, 32)
    printed(crater, (sx, sy)).data.transform(Matrix.Translation((sx, sy, base)))
    still.append(crater)
    stick = lathe("stick", [(5.0, -1.0), (5.5, 3.0), (cap - 0.6, 5.2), (cap, 6.4), (cap, 7.6), (cap - 0.9, 9.0),
                            (cap - 3.4, 9.9), (0.0, 10.3)], mat, 28)
    moving["stick"] = (printed(stick, (sx, sy)), Vector((sx, sy, base)))
    (dx, dy), reach, arm = P["dpad"]
    a = arm / 2
    cross = [(reach, -a), (reach, a), (a, a), (a, reach), (-a, reach), (-a, a), (-reach, a), (-reach, -a), (-a, -a),
             (-a, -reach), (a, -reach), (a, -a)]
    cross = [(dx + x, dy + y) for x, y in cross]
    still.append(printed(capped("dpad", cross, face_z(dx, dy), 2.8, mat)))
    for name, (x, y) in P["buttons"].items():
        r = P["button_r"]
        button = lathe(name, [(r, -2.6), (r, 1.7), (r - 0.5, 2.5), (r - 1.7, 3.0), (0.0, 3.3)], mat, 24)
        printed(button, (x, y))
        if name in ("a", "x"):
            moving[name] = (button, Vector((x, y, face_z(x, y))))
        else:
            button.data.transform(Matrix.Translation((x, y, face_z(x, y))))
            still.append(button)
    apex, half, foot = P["start"]
    middle = (apex + foot) / 2
    shape = smooth_outline([(half, foot), (half * 0.55, middle), (0.0, apex), (-half * 0.55, middle), (-half, foot),
                            (0.0, foot - 0.6)], per=3)
    still.append(printed(capped("start", shape, face_z(0.0, -56.0), 1.8, mat, 0.5)))
    x0, x1, y0, y1 = P["screen"]
    for name in ("vmu_off", "vmu_on"):
        screen = box(name, x0, x1, y0, y1, -0.4, 0.0, mat)
        face = m[name]
        paint(screen, mat, lambda co, face=face: face(co.x - x0, y1 - co.y), lambda c, n, kind: True)
        moving[name] = (screen, Vector((0.0, 0.0, P["height"] - FLOOR + 0.5)))
    return still, moving


def controller(m):
    """The controller lying at its place, tipped towards the player: the set's part, the moving parts (each an object
    turned as the controller is, and its place), and where its cable leaves it, with the way it goes."""
    around = outline()
    still, moving = controls(m)
    shell = [smoothed(p) for p in body(m, around)]
    shade(shell, shell, strength=0.9)
    still = [smoothed(p) for p in still]
    shade(still, shell + still, reach=8.0, strength=0.5)
    whole = join(shell + still, "controller")
    x, y, turn = P["at"]
    lie = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(P["tip"]), 4, "X")
    rise = -min((lie @ v.co).z for v in whole.data.vertices)
    place = Matrix.Translation((x, y, rise)) @ lie
    whole.data.transform(place)
    placed = {}
    for name, (part, at) in moving.items():
        part.data.transform(lie)
        placed[name] = (smoothed(part), place @ at)
    cx, cy = P["crotch"]
    leaves = place @ Vector((cx, cy + 3.0, 0.5 * face_z(cx, cy)))
    relief, start, way = plugs.place(*plugs.grommet(m["cable"], 4.6), m["case"], leaves,
                                      lie.to_3x3() @ Vector((0, -1, 0)))
    relief = [smoothed(r) for r in relief]
    shade(relief, relief, strength=0.0)
    return [whole] + relief, placed, start, way
