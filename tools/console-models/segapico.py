"""The console theme's Sega Pico system model (godot/themes/console/models/systems/segapico.glb): Sega's Pico, the
Western one, open like a laptop, a Storyware book in its lid and the Magic Pen on its pad.

Built in Blender (segapico_layout.py has the measurements, estimated from photographs): the teal base, its edges rounded
(handheld.py's shell laid flat), the pen's channel cut along its right with the red clip at its end; the yellow pad
standing a little proud of it; the red button and the four direction buttons (white, blue, green, orange) as flat-topped
domes; the hinge along its back; the violet lid standing open on it, leaning back, the book's bed sunk into its inner
face, the red power switch on its right edge; the Storyware book in the bed, its binder's rings down its middle, and the
leaf that turns; the pen, yellow with its blue grip, lying on the pad. The printing is one texture drawn by
segapico_print.py (the base's top, the lid's two faces, the book's four pages, swatches). The pen's cord is left out: it
would have to follow the pen through the clip.

A node tree (card.finish()): the root holding the set; the set holding the pen (its origin at its tip), the red button,
the four direction buttons and the book (turned as the lid leans), the book holding the leaf (turning about the binder).

The `focused` clip (8 s, looping): the pen rises off the pad and taps the book's right page twice; the leaf turns over
to the next spread; the pen goes back to the pad and draws a loop on it, then lies down again; the red button and the
direction buttons are pressed in turn; the leaf turns back.

Four materials (case, pad, pages, pen) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/segapico_print.py artifacts/made-up-games artifacts/segapico
    blender -b --factory-startup --python tools/console-models/segapico.py -- artifacts/segapico godot/themes/console/models/systems/segapico.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handheld as H  # noqa: E402
import segapico_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import Pose, phase, smooth  # noqa: E402
from devices import tap  # noqa: E402
from emblems import plate  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join  # noqa: E402
from props import lathe, tube  # noqa: E402

TILT_YAW = -22.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 24.0    # degrees about the horizontal: seen from above, as it's used
ROUGHNESS = dict(case=0.5, pad=0.55, pages=0.7, pen=0.35)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
LID_W, LID_H = L.LID["size"]
PAD_TOP = L.THICK + L.PAD["proud"]
TOP = ATLAS.uv("top", L.WIDTH, L.DEPTH)


def top_uv(co):
    return TOP(co.x + L.WIDTH / 2, L.DEPTH - co.y)


def flat(outline, z0, z1, name, mat, bottom=2.0, top=3.0):
    """A solid from an (x, y) outline in plan from z0 up to z1, its bottom and top edges rounded (handheld.py's shell,
    laid down)."""
    part = H.body(name, [(x, -y) for x, y in outline], z1 - z0, mat, front=bottom, back=top)
    part.data.transform(Matrix.Translation((0.0, 0.0, z0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    return part


def button(name, r, h, m, swatch):
    """A flat-topped dome of radius r standing h up from its foot at its origin."""
    profile = [(r, -2.0)] + [(r * math.cos(math.radians(70.0) * k / 4), h * math.sin(math.radians(70.0) * k / 4))
                             for k in range(5)]
    return coloured(lathe(name, profile, m["case"], 24), m["case"], ATLAS, swatch)


# ---- The base --------------------------------------------------------------------------------------------------------

def base(m):
    """The base with the pen's channel cut in, the pad on it, the clip and the hinge."""
    shell = flat(rounded(0.0, L.DEPTH / 2, L.WIDTH, L.DEPTH, L.CORNER, 6), 0.0, L.THICK, "segapico", m["case"],
                 bottom=3.0, top=6.0)
    cx0, cx1, cy0, cy1 = L.CHANNEL["rect"]
    floor = L.THICK - L.CHANNEL["depth"]
    boolean(shell, solid("channel", [[(x, y, z) for x, y in rounded((cx0 + cx1) / 2, (cy0 + cy1) / 2, cx1 - cx0,
                                                                    cy1 - cy0, (cx1 - cx0) / 2 - 0.5, 4)]
                                     for z in (floor, L.THICK + 5.0)], m["case"]))
    coloured(shell, m["case"], ATLAS, "teal")
    paint(shell, m["case"], top_uv, lambda c, n, kind: n.z > 0.9 and c.z > L.THICK - 0.5)
    paint(shell, m["case"], ATLAS.swatch("dark"), lambda c, n, kind: c.z < L.THICK - 0.5 and cx0 - 0.5 < c.x < cx1
          + 0.5 and cy0 - 0.5 < c.y < cy1 + 0.5 and n.z < 0.9)

    x0, x1, y0, y1 = L.PAD["rect"]
    pad = solid("pad", [[(x, y, z) for x, y in rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, L.PAD["r"], 4)]
                        for z in (L.THICK - 1.0, PAD_TOP)], m["pad"])
    bevel(pad, 0.8, segments=2, angle=50)
    coloured(pad, m["pad"], ATLAS, "yellow")
    paint(pad, m["pad"], top_uv, lambda c, n, kind: n.z > 0.9)

    kx0, kx1, ky0, ky1 = L.CLIP["rect"]
    clip = box("clip", kx0, kx1, ky0, ky1, floor + 1.0, floor + L.CLIP["h"], m["case"])
    bevel(clip, 2.0, segments=2)
    coloured(clip, m["case"], ATLAS, "red")

    hinge = lathe("hinge", [(L.HINGE["r"], -L.HINGE["half"]), (L.HINGE["r"], L.HINGE["half"])], m["case"], 20)
    hinge.data.transform(Matrix.Translation((0.0, L.HINGE["y"], L.HINGE["z"])) @ Matrix.Rotation(math.radians(90.0),
                                                                                                    4, "Y"))
    coloured(hinge, m["case"], ATLAS, "violet")
    return [shell, pad, clip, hinge]


# ---- The lid ---------------------------------------------------------------------------------------------------------

def lid_outline():
    """The lid's outline in (u, h), anticlockwise: its bottom corners small, its top ones large."""
    rb, rt = L.LID["corners"]
    out = []
    for cu, ch, r, a0 in ((LID_W / 2 - rt, LID_H - rt, rt, 0), (-LID_W / 2 + rt, LID_H - rt, rt, 90),
                          (-LID_W / 2 + rb, rb, rb, 180), (LID_W / 2 - rb, rb, rb, 270)):
        out += [(cu + r * math.cos(math.radians(a0 + 90 * k / 6)), ch + r * math.sin(math.radians(a0 + 90 * k / 6)))
                for k in range(7)]
    return out


def lid_frame():
    """The lid's frame: its (u, -w, h) to the model's."""
    y0 = L.HINGE["y"] - L.LID["thick"] / 2
    return Matrix.Translation((0.0, y0, L.HINGE["z"])) @ Matrix.Rotation(-L.lean(), 4, "X")


def lid(m):
    """The lid, its book's bed sunk into its inner face, the switch on its right edge; in the model's frame."""
    part = H.body("lid", lid_outline(), L.LID["thick"], m["case"], front=3.0, back=4.0)
    u0, u1, h0, h1 = L.RECESS["rect"]
    bed = plate("bed", rounded(0.0, (h0 + h1) / 2, u1 - u0, h1 - h0, L.RECESS["r"], 4), -2.0, L.RECESS["depth"],
                m["case"])
    boolean(part, bed)
    coloured(part, m["case"], ATLAS, "violet")
    H.paint_face(part, m["case"], H.face_uv(ATLAS, "lid", (-LID_W / 2, LID_W / 2, 0.0, LID_H)),
                 keep=lambda c, n, kind: n.y < -0.9)
    paint(part, m["case"], H.back_uv(ATLAS, "lid_back", (-LID_W / 2, LID_W / 2, 0.0, LID_H)),
          lambda c, n, kind: n.y > 0.9)
    (s0, s1), out, (y0, y1) = L.SWITCH["h"], L.SWITCH["out"], L.SWITCH["w"]
    switch = box("switch", LID_W / 2 - 2.0, LID_W / 2 + out, y0, y1, s0, s1, m["case"])
    bevel(switch, 1.5, segments=2)
    coloured(switch, m["case"], ATLAS, "red")
    whole = join([part, switch], "lid")
    whole.data.transform(lid_frame())
    return whole


# ---- The book --------------------------------------------------------------------------------------------------------

def page_plate(name, region, u0, u1, y, m, back=False):
    """A page's printed face from u0 to u1 across the book, at y (towards the viewer is -y)."""
    w, h = L.PAGE
    part = box(name, u0, u1, y - 0.2, y + 0.2, -h / 2, h / 2, m["pages"])
    coloured(part, m["pages"], ATLAS, "page")
    uv = ATLAS.uv(region, w, h)
    paint(part, m["pages"], lambda co: uv(co.x - u0, h / 2 - co.z), lambda c, n, kind: n.y < -0.9)
    if back:
        other = ATLAS.uv(back, w, h)
        paint(part, m["pages"], lambda co: other(u1 - co.x, h / 2 - co.z), lambda c, n, kind: n.y > 0.9)
    return part


def book(m):
    """The Storyware book in the lid's frame (u across, -w towards the viewer, h up), its spine's middle on its front at
    its origin: its board, the first spread's left page and the second's right page (under the leaf), the rings."""
    bw, bh = L.BOOK["size"]
    board = box("book", -bw / 2, bw / 2, 0.0, L.BOOK["thick"], -bh / 2, bh / 2, m["pages"])
    bevel(board, 1.5, segments=2)
    coloured(board, m["pages"], ATLAS, "white")
    pw = L.PAGE[0]
    parts = [board, page_plate("page_l1", "page_l1", -pw - 2.0, -2.0, -0.3, m),
             page_plate("page_r2", "page_r2", 2.0, pw + 2.0, -0.3, m)]
    r, count = L.RINGS["r"], L.RINGS["count"]
    for k in range(count):
        z = (k - (count - 1) / 2) * (bh - 24.0) / (count - 1)
        arc = [(r * math.cos(math.pi * j / 8), -r * math.sin(math.pi * j / 8) - 0.2, z) for j in range(9)]
        parts.append(coloured(tube("ring", arc, 0.9, m["pages"], 8), m["pages"], ATLAS, "ring"))
    return join(parts, "book")


def leaf(m):
    """The leaf that turns: the first spread's right page on its front, the second's left page on its back; its
    binder edge at its origin."""
    pw = L.PAGE[0]
    part = page_plate("leaf", "page_r1", 2.0, pw + 2.0, 0.0, m, back="page_l2")
    part.data.transform(Matrix.Scale(L.LEAF / 0.4, 4, (0.0, 1.0, 0.0)))
    return part


# ---- The pen ---------------------------------------------------------------------------------------------------------

def pen(m):
    """The Magic Pen lying in plan, its tip at its origin."""
    r, length = L.PEN["r"], L.PEN["length"]
    profile = [(0.4, 0.0), (1.6, 1.5), (r * 0.7, 10.0), (r, 14.0), (r, length - 8.0), (r * 0.8, length - 3.0),
               (r * 0.45, length)]
    part = lathe("pen", profile, m["pen"], 18)
    g0, g1 = L.PEN["grip"]
    coloured(part, m["pen"], ATLAS, "pen")
    paint(part, m["pen"], ATLAS.swatch("grip"), lambda c, n, kind: g0 < c.z < g1 or c.z < 10.0)
    paint(part, m["pen"], ATLAS.swatch("white"), lambda c, n, kind: c.z < 2.0)
    part.data.transform(Matrix.Rotation(math.radians(L.pen_dir()), 4, "Z") @ Matrix.Rotation(math.radians(90.0), 4,
                                                                                             "Y"))
    return smoothed(part, 50.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

REST_TIP = Vector((*L.PEN["tip"], PAD_TOP + L.PEN["r"] * 0.9))
UPRIGHT = -90.0 - L.pen_dir()      # the spin that points the pen's back end at the viewer


def towards(point, spin, pitch):
    """A pen pose with its tip at a point of the model, turned by spin and pitch: (x, y, z, spin, pitch)."""
    d = Vector(point) - REST_TIP
    return d.x, d.y, d.z, spin, pitch


PAGE_TAP = towards(L.lid_point(72.0, 114.0, L.BOOK["thick"] - L.RECESS["depth"] + 1.6), UPRIGHT, -32.0)
DRAW = (20.0, 100.0)                # the middle of the loop drawn on the pad
HOVER = towards((DRAW[0], DRAW[1], PAD_TOP + 30.0), UPRIGHT, -55.0)
REST = (0.0, 0.0, 0.0, 0.0, 0.0)


def between(a, b, t):
    t = smooth(t)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def lifted(a, b, t, height):
    """From pose a to pose b, rising height on the way."""
    x, y, z, spin, pitch = between(a, b, t)
    return x, y, z + height * math.sin(math.pi * t), spin, pitch


def drawing(f):
    """The pen's tip round its loop on the pad, frames 108 to 150."""
    t = phase(f, 108, 150)
    a = 2 * math.pi * t
    point = (DRAW[0] + 26.0 * math.sin(a), DRAW[1] + 18.0 * math.sin(2 * a), PAD_TOP + 0.5)
    return towards(point, UPRIGHT, -55.0)


def pen_pose(f):
    if f < 18 or f >= 178:
        return REST
    if f < 36:
        return lifted(REST, PAGE_TAP, phase(f, 18, 36), 40.0)
    if f < 84:
        x, y, z, spin, pitch = PAGE_TAP
        back = 7.0 * max(tap(f, f0, 1) for f0 in (40, 48))
        n = Vector(L.lid_point(0.0, 0.0, 1.0)) - Vector(L.lid_point(0.0, 0.0, 0.0))
        return x + n.x * back, y + n.y * back, z + n.z * back, spin, pitch
    if f < 100:
        return lifted(PAGE_TAP, HOVER, phase(f, 84, 100), 10.0)
    if f < 108:
        return between(HOVER, drawing(108), phase(f, 100, 108))
    if f < 150:
        return drawing(f)
    if f < 160:
        return between(drawing(150), HOVER, phase(f, 150, 160))
    return lifted(HOVER, REST, phase(f, 160, 178), 6.0)


def timeline(f):
    x, y, z, spin, pitch = pen_pose(f)
    turned = -180.0 * (smooth(phase(f, 54, 80)) - smooth(phase(f, 204, 230)))
    poses = {"pen": Pose(x=x, y=y, z=z, spin=spin, pitch=pitch), "leaf": Pose(spin=turned),
             "red": Pose(z=-2.5 * max(tap(f, f0, 2) for f0 in (166, 176)))}
    for k, name in enumerate(("up", "right", "down", "left")):
        poses["arrow_" + name] = Pose(z=-2.0 * tap(f, 184 + 5 * k, 1))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed_image = bpy.data.images.load(os.path.join(images, "segapico_print.png"))
    m = materials({name: "#FFFFFF" for name in ROUGHNESS}, ROUGHNESS, {name: printed_image for name in ROUGHNESS})

    whole = smoothed(join(base(m) + [lid(m)], "segapico"), 40.0)
    for p in whole.data.polygons:
        p.use_smooth = p.area < 300.0               # the big flat faces flat: no streaks across the top and the lid

    rx, ry = L.RED["at"]
    parts = {"pen": (pen(m), REST_TIP),
             "red": (smoothed(button("red", L.RED["r"], L.RED["h"], m, "red"), 50.0), Vector((rx, ry, L.THICK)))}
    ax, ay = L.ARROWS["at"]
    step = L.ARROWS["step"]
    for name, (dx, dy) in (("up", (0, 1)), ("right", (1, 0)), ("down", (0, -1)), ("left", (-1, 0))):
        part = button("arrow_" + name, L.ARROWS["r"], L.ARROWS["h"], m, L.ARROW_COLOURS[name])
        parts["arrow_" + name] = (smoothed(part, 50.0), Vector((ax + dx * step, ay + dy * step, L.THICK)))

    front = L.BOOK["thick"] - L.RECESS["depth"]
    the_book = book(m)
    the_book.rotation_mode = "QUATERNION"
    the_book.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), -L.lean())
    parts["book"] = (the_book, Vector(L.lid_point(L.BOOK["at"][0], L.BOOK["at"][1], front)))
    parts["leaf"] = (leaf(m), Vector((0.0, -1.0, 0.0)), "book")
    finish("segapico", whole, parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "Sega Pico")


if __name__ == "__main__":
    main()
