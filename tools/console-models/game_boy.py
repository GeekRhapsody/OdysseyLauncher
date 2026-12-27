"""The console theme's Game Boy and Game Boy Color system models (godot/themes/console/models/systems/gb.glb and
gbc.glb), standing up.

Built in Blender from game_boy_layout.py's measurements, from photographs whose cameras were solved together. The case is
game_boy_shell.py's: its two halves and their seam, its rounded edges (wide round the DMG's big corner), the DMG's groove
under its top strip and its back's ribs, the Color's face falling away at its sides, the cartridge's open bay. Let into
the face: the lens in its recess, its whole front the card's screen, its window sunk to the LCD; the D-pad's, B's and A's
wells, the dished ones of SELECT and START (the DMG's slanting), the DMG's speaker slots. On the case: the power switch
(the DMG's on its top, the Color's in its right side), the wheels, the Color's link port, and at the back the DMG's label
panel and battery cover, or the Color's batteries' bulge. The printing is two textures drawn by game_boy_print.py (the
shell's: its face, back, ends, top and bottom, the D-pad's top, the Color's buttons' letters, swatches; and the
cartridge's two sides). The light on the plastic, and the shade in its hollows, is baked into the vertex colours.

The lens's material is `video`: while the card is focused, the launcher plays the theme's video for it there
(godot/themes/console/videos/gb.mp4 and gbc.mp4, drawn by game_boy_video.py), starting it again each time the clip
loops (A6 Card videos); otherwise it shows its own texture, the lens switched off. So the power light, the start-up,
the game and the picture fading are all the video's, under the lens, frame for frame with the clip.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (waiting in its seat, shrunk to
nothing), the power switch, the D-pad, B, A and START.

The `focused` clip (10 s, looping; its timing is game_boy_layout.py's, which the video follows) plays a game: the
cartridge (a made-up game) appears above the bay showing its label, turns round and drops into the bay, settling; the
switch slides to ON (the light and the LCD come on in the video); the start-up; the game's title, START pressed; the
game played on the D-pad, A and B as the screen shows it; the switch slides OFF, and the cartridge rises out and goes.

Four materials (case, gloss, cart, video) and three textures, within the system model budget. Run from the repo root:

    python tools/console-models/game_boy_print.py artifacts/made-up-games artifacts/gameboys
    python tools/console-models/game_boy_video.py artifacts/made-up-games gb godot/themes/console/videos/gb.mp4
    blender -b --factory-startup --python tools/console-models/game_boy.py -- artifacts/gameboys gb godot/themes/console/models/systems/gb.glb

and the same with gbc.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_boy_layout as L  # noqa: E402
import game_boy_shell as shell  # noqa: E402
import handheld as H  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clamshell import lit  # noqa: E402
from clip import HIDDEN, Pose, back_in, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from emblems import plate  # noqa: E402
from mega_drive_cartridge import bevel, join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = {"gb": dict(case=0.6, gloss=0.34, cart=0.5, video=0.3),
             "gbc": dict(case=0.46, gloss=0.32, cart=0.42, video=0.26)}
HOVER = 4.0          # how far above the console's top the cartridge's bottom hovers, millimetres
PRESS = 1.0          # how far a button goes in
TILT = 6.0           # degrees the D-pad rocks
TURNED = (Matrix.Rotation(math.radians(L.PITCH), 4, "X") @ Matrix.Rotation(math.radians(L.YAW), 4, "Z")).to_3x3()


class Case:
    """What a console's parts are painted with: its measurements, its print atlas and its materials."""

    def __init__(self, kind, mats):
        self.kind, self.m, self.mats = kind, L.MODELS[kind], mats
        self.atlas = Atlas(L.PRINT_ATLAS, self.m["print_regions"], L.SWATCHES)

    def tint(self, obj, mat, tone):
        return coloured(obj, mat, self.atlas, tone)

    def printed(self, obj):
        """The case's printing on a part of it: each view where the part faces it, plain where it faces between two."""
        m, mat = self.m, self.mats["case"]
        w, h, d = m["width"], m["height"], m["depth"]
        face, back = self.atlas.uv("face", w, h), self.atlas.uv("back", w, h)
        right, left = self.atlas.uv("right", d, h), self.atlas.uv("left", d, h)
        top, bottom = self.atlas.uv("top", w, d), self.atlas.uv("bottom", w, d)
        self.tint(obj, mat, "case")
        for uv, keep in ((lambda co: face(co.x + w / 2, h - co.z), lambda c, n, k: n.y < -0.35),
                         (lambda co: back(w / 2 - co.x, h - co.z), lambda c, n, k: n.y > 0.7),
                         (lambda co: right(co.y, h - co.z), lambda c, n, k: n.x > 0.8 and c.x > w / 2 - 2.5),
                         (lambda co: left(d - co.y, h - co.z), lambda c, n, k: n.x < -0.8 and c.x < 2.5 - w / 2),
                         (lambda co: top(co.x + w / 2, d - co.y), lambda c, n, k: n.z > 0.8 and c.z > h - 2.5),
                         (lambda co: bottom(co.x + w / 2, co.y), lambda c, n, k: n.z < -0.8 and c.z < 4.0)):
            paint(obj, mat, uv, keep)
        return obj


# ---- The case --------------------------------------------------------------------------------------------------------

def slots(m):
    s = m["speaker"]
    return [H.stadium(s["first"][0] + s["step"][0] * k, s["first"][1] + s["step"][1] * k, s["length"], s["width"], s["slant"])
            for k in range(s["count"])]


def rims(c):
    """A line round each thing let into the face, a little way off, so the shade at its edge stays there."""
    m = c.m
    x, z = m["dpad"]["at"]
    arm, half = m["dpad"]["hole"]
    out = [L.lens_outline(c.kind, grow=m["lens"]["gap"] + 1.0), H.cross(x, z, arm + 1.1, half + 1.1)]
    out += [H.circle(*m["buttons"][name], m["buttons"]["hole"] + 1.1, 24) for name in ("b", "a")]
    return out + [pill_outline(m, name, m["pills"]["dish"][0] + 1.0) for name in ("select", "start")]


def pill_outline(m, name, grow=0.0):
    p = m["pills"]
    length, width = p["size"]
    return H.stadium(*p[name], length + 2 * grow, width + 2 * grow, p["slant"], n=7)


def case(c):
    """The case and the wells let into its face."""
    m, mat = c.m, c.mats["case"]
    line = shell.Outline(m)
    around, back_ring, rings = shell.walls(m, line, mat)
    d, b, dish = m["dpad"], m["buttons"], m["pills"]["dish"]
    cross = [(d["at"][0] + x, d["at"][1] + z) for x, z in H.cross(0.0, 0.0, *d["hole"])]
    rounds = [H.circle(*b[name], b["hole"], 28) for name in ("b", "a")]
    grooves = slots(m) if c.kind == "gb" else []
    recess = L.lens_outline(c.kind, grow=m["lens"]["gap"])
    dishes = [(pill_outline(m, name, 0.25 + dish[0]), pill_outline(m, name, 0.25), dish[1]) for name in ("select", "start")]
    parts = [c.printed(shell.one([around, shell.face(m, line, rings, [recess, cross] + rounds + grooves, dishes, rims(c), mat),
                                  shell.rear(m, line, back_ring, mat)]))]
    wells = shell.sunk(line, recess, 0.0, m["lens"]["recess"], mat, "gap", "gap", c.tint)
    for hole in [cross] + rounds:
        wells += shell.sunk(line, hole, 0.0, 3.6, mat, "deep", "deep", c.tint)
    for _, inner, deep in dishes:
        wells += shell.sunk(line, inner, deep, 2.9, mat, "deep", "deep", c.tint)
    for k, hole in enumerate(grooves):
        wells += slot(c, line, hole, k)
    return parts + wells


def slot(c, line, hole, k):
    """One of the DMG's speaker slots: a groove, open through its floor but for its foot, the first not open at all."""
    s, mat = c.m["speaker"], c.mats["case"]
    parts = shell.sunk(line, hole, 0.0, s["deep"], mat, "case", "case", c.tint)
    if k == 0:
        return parts
    a = math.radians(s["slant"])
    x, z = s["first"][0] + s["step"][0] * k, s["first"][1] + s["step"][1] * k
    open_ = H.stadium(x - 0.09 * s["length"] * math.cos(a), z - 0.09 * s["length"] * math.sin(a), s["length"] * 0.8, s["width"] * 0.72, s["slant"])
    return parts + [c.tint(quads("open", [([(px, s["deep"] - line.height(px, pz) - 0.06, pz) for px, pz in open_], (0, -1, 0))], mat), mat, "slot")]


def lens_part(c):
    """The lens: its rim, its front round the window, and the LCD behind it, the `video` material across the two."""
    m, lens, mat, video = c.m, c.m["lens"], c.mats["case"], c.mats["video"]
    x0, x1, z0, z1 = lens["rect"]
    outline, up = L.lens_outline(c.kind), lens["up"]
    wx0, wx1, wz0, wz1 = m["window"]
    window = L.rounded_rect(wx0, wx1, wz0, wz1, (0.5,) * 4, n=2)
    rim = strip("rim", [[(x, y, z) for x, z in points] for points, y in (
        (outline, lens["recess"]), (outline, 0.15 - up), (H.inset(outline, 0.15), -up))], mat, closed=True)
    sheet = CutSheet()
    sheet.cut([(H.inset(outline, 0.15), True), (window, True)], lambda x, z: up)

    def into(x, z):
        return inside(outline, x, z) and not inside(window, x, z)
    front = sheet.build("lens", into, video, place=lambda x, z, h: (x, -h, z))
    lcd = quads("lcd", [([(x, lens["lcd"], z) for x, z in window], (0, -1, 0))], video)
    for part in (front, lcd):
        paint(part, video, lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)), lambda s, n, k: True)
    ring = list(reversed(window))
    sides = strip("window", [[(x, lens["lcd"], z) for x, z in ring], [(x, -up, z) for x, z in ring]], mat, closed=True)
    return [smoothed(c.tint(rim, mat, "lens"), 40.0), front, lcd, c.tint(sides, mat, "wall")]


def back_plates(c):
    """What stands off the back: the DMG's label panel and its battery cover's latch; the Color's batteries' bulge and the
    shoulders either side of the bay's foot."""
    m, mat, d = c.m, c.mats["case"], c.m["depth"]

    def standing(name, rect, r, out, edge, steps=2):
        part = plate(name, L.rounded_rect(*rect, (r,) * 4, n=5), d - 0.6, d + out, mat)
        bevel(part, edge, segments=steps)
        return smoothed(c.printed(part), 40.0)
    if c.kind == "gb":
        return [standing("panel", m["panel"]["rect"], 1.5, m["panel"]["out"], 0.4),
                standing("tab", m["cover"]["tab"], 0.8, m["panel"]["out"] - 0.1, 0.3)]
    x0, x1 = m["rails"]["x"]
    z0, z1 = m["rails"]["z"]
    return [standing("bulge", m["bulge"]["rect"], m["bulge"]["r"], m["bulge"]["out"], 2.6, 4)] + [
        standing("rail", (min(s * x0, s * x1), max(s * x0, s * x1), z0, z1), 2.5, m["rails"]["out"], 0.8, 2) for s in (1, -1)]


def wheels(c):
    m, w, out = c.m, c.m["width"], []
    for wh in m["wheels"]:
        r, n, cx = wh["r"], 60, wh["side"] * (c.m["width"] / 2 - wh["r"] + wh["out"])
        outline = [(cx + (r - 0.45 * (k % 2)) * math.cos(2 * math.pi * k / n), wh["z"] + (r - 0.45 * (k % 2)) * math.sin(2 * math.pi * k / n))
                   for k in range(n)]
        # Only what stands out of the case.
        outline = [(x, z) for x, z in outline if abs(x) > w / 2 - 1.5]
        if wh["side"] < 0:
            outline.sort(key=lambda p: -p[1])
        else:
            outline.sort(key=lambda p: p[1])
        part = solid("wheel", [[(x, y, z) for x, z in outline] for y in wh["y"]], c.mats["case"])
        out.append(c.tint(part, c.mats["case"], "wheel"))
    return out


def link_port(c):
    """The Color's link port, standing out of its left side."""
    p, w, mat = c.m["port"], c.m["width"] / 2, c.mats["case"]
    (z0, z1), (y0, y1), x = p["z"], p["y"], -w - p["out"]
    rings = [[(at, y, z) for y, z in L.rounded_rect(y0 - g, y1 + g, z0 - g, z1 + g, (1.5,) * 4, n=3)] for at, g in ((-w + 0.6, 1.8), (-w - 0.1, 1.2), (x, 0.0))]
    hood = c.tint(solid("port", rings, mat), mat, "case")
    hole = [(x - 0.05, y, z) for y, z in L.rounded_rect(y0 + 0.8, y1 - 0.8, z0 + 0.8, z1 - 0.8, (1.0,) * 4, n=2)]
    return [smoothed(hood, 40.0), c.tint(quads("socket", [(hole, (-1, 0, 0))], mat), mat, "port")]


# ---- The controls ----------------------------------------------------------------------------------------------------

def dpad(c):
    d, mat = c.m["dpad"], c.mats["gloss"]
    a, half, out = d["arm"] / 2, d["width"] / 2, d["out"]
    part = plate("dpad", H.cross(0.0, 0.0, a, half), -out, 2.4, mat)
    bevel(part, 0.65, segments=2, angle=50)
    uv = c.atlas.uv("dpad", 2 * a, 2 * a)
    c.tint(part, mat, "dark")
    paint(part, mat, lambda co: uv(co.x + a, a - co.z), lambda s, n, k: n.y < -0.9)
    return smoothed(part, 50.0)


def button(c, name):
    """B or A: a flat top, hollowed a hair, its rim rounded."""
    b, mat = c.m["buttons"], c.mats["gloss"]
    r, h = b["r"], b["out"]
    profile = [(r, -2.4), (r, h - 0.75), (r - 0.12, h - 0.38), (r - 0.4, h - 0.12), (r - 0.85, h), (r * 0.5, h - 0.1), (0.0, h - 0.14)]
    part = lathe(name, profile, mat, 32)
    part.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
    c.tint(part, mat, "ab" if c.kind == "gb" else "dark")
    if c.kind == "gbc":
        uv = c.atlas.uv("btn_" + name[-1], 2 * r, 2 * r)
        paint(part, mat, lambda co: uv(co.x + r, r - co.z), lambda s, n, k: n.y < -0.8)
    return smoothed(part, 60.0)


def pill(c, name):
    p, mat = c.m["pills"], c.mats["case"]
    length, width = p["size"]
    rings = [[(x, y, z) for x, z in H.stadium(0.0, 0.0, length - 2 * g, width - 2 * g, p["slant"], n=7)]
             for y, g in ((2.4, 0.0), (0.35 - p["out"], 0.0), (0.1 - p["out"], 0.2), (-p["out"], 0.6))]
    part = solid(name, list(reversed(rings)), mat)
    return smoothed(c.tint(part, mat, "rubber" if c.kind == "gb" else "dark"), 50.0)


def switch(c):
    """The power switch at its middle: the DMG's stands on its top, the Color's in a slot in its right side."""
    s, mat = c.m["switch"], c.mats["case"]
    length, out = s["size"]
    y0, y1 = s["y"]
    if c.kind == "gb":
        rings = [[(x, y, z) for x, y in L.rounded_rect(-length / 2 + g, length / 2 - g, y0 + g, y1 - g, (1.2,) * 4, n=3)]
                 for z, g in ((-1.0, 0.0), (out - 0.5, 0.0), (out, 0.5))]
        return smoothed(c.tint(solid("switch", rings, mat), mat, "rubber"), 40.0)
    # Ridged across: a tall ridge in its middle and lower ones either side.
    side = [(-1.0, -length / 2)] + [(x, z) for z, x in ((-length / 2, 0.35), (-2.0, 0.35), (-1.9, 0.0), (-1.3, 0.0), (-1.2, out), (1.2, out),
                                                        (1.3, 0.0), (1.9, 0.0), (2.0, 0.35), (length / 2, 0.35))] + [(-1.0, length / 2)]
    return c.tint(solid("switch", [[(x, y, z) for x, z in side] for y in (y0, y1)], mat), mat, "wheel")


def cartridge(c):
    """The cartridge, its bottom edge's middle at its origin, its label towards +y (the console's back)."""
    w, hh, t = c.m["cart"]["size"]
    mat, atlas = c.mats["cart"], L.CART_ATLAS

    def uv(region):
        rx, ry, rw, rh = L.CART_REGIONS[region]
        return lambda a, b: ((rx + a / w * rw) / atlas[0], 1 - (ry + b / hh * rh) / atlas[1])
    part = plate("cartridge", L.cart_outline((w, hh, t)), -t / 2, t / 2, mat)
    bevel(part, 0.5, segments=2)
    label, front = uv("label"), uv("front")
    ex, ey = L.CART_SWATCHES["edge"]
    paint(part, mat, lambda co: (ex / atlas[0], 1 - ey / atlas[1]), lambda s, n, k: True)
    paint(part, mat, lambda co: label(w / 2 - co.x, hh - co.z), lambda s, n, k: n.y > 0.9)
    paint(part, mat, lambda co: front(co.x + w / 2, hh - co.z), lambda s, n, k: n.y < -0.9)
    return smoothed(part, 40.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def held(f, f0, frames):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + frames, f0 + frames + 2)))


def timeline(kind, m):
    T, mv = L.TIMING[kind], L.MOVES[kind]
    hh = m["cart"]["size"][1]
    lift = hh - m["cart"]["protrudes"] + HOVER       # from the seat to hovering just above the top
    travel = m["switch"]["travel"]
    play = T["play"]

    def directions(f, name):
        return sum(held(f, play + f0, n) for f0, n in mv.get(name, []))

    def poses(f):
        a0, a1 = T["appear"]
        if f < a0 or f >= T["gone"][1]:
            cart = Pose(scale=HIDDEN)                     # in its seat, so the rest pose's bounds are the console's
        elif f < T["drop"][0]:
            # Grown in above the bay, its label towards the viewer, bobbing; then turned round to go in.
            grow = HIDDEN + (1 - HIDDEN) * back_out(phase(f, a0, a1)) if f < a1 else 1.0
            bob = 1.4 * math.sin(2 * math.pi * (f - a0) / 28) * (1 - phase(f, T["turn"][0] - 8, T["turn"][0]))
            cart = Pose(z=lift + bob, spin=180.0 * (1 - smooth(phase(f, *T["turn"]))), scale=grow)
        elif f < T["out"][0]:
            settle = 0.0
            if f >= T["drop"][1]:
                t = f - T["drop"][1]
                settle = 1.0 * math.exp(-t / 3.0) * abs(math.sin(math.pi * t / 4.0))
            cart = Pose(z=lift * (1 - ease_in(phase(f, *T["drop"]))) + settle)
        else:
            g = phase(f, *T["gone"])
            cart = Pose(z=lift * ease_out(phase(f, *T["out"])) + 10.0 * g, scale=max(HIDDEN, 1 - back_in(g)))
        on = smooth(phase(f, *T["switch_on"])) * (1 - smooth(phase(f, *T["switch_off"])))
        spin = TILT * (directions(f, "right") - directions(f, "left"))
        pitch = TILT * (directions(f, "down") - directions(f, "up"))
        return {"cartridge": cart, "switch": Pose(x=travel * on) if kind == "gb" else Pose(z=travel * on), "dpad": Pose(spin=spin, pitch=pitch),
                "start": Pose(y=PRESS * tap(f, T["start"], 3)),
                "button_a": Pose(y=PRESS * max([tap(f, play + f0) for f0 in mv["a"]] + [0.0])),
                "button_b": Pose(y=PRESS * max([tap(f, play + f0) for f0 in mv["b"]] + [0.0]))}
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    m = L.MODELS[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS

    def load(name):
        return bpy.data.images.load(os.path.join(images, f"{kind}_{name}.png"))
    printed = load("print")
    c = Case(kind, materials(dict.fromkeys(ROUGHNESS[kind], "#FFFFFF"), ROUGHNESS[kind],
                             dict(case=printed, gloss=printed, cart=load("cart"), video=load("screen"))))

    w, h, d = m["width"], m["height"], m["depth"]
    p, b, s = m["pills"], m["buttons"], m["switch"]
    select = pill(c, "select")
    select.data.transform(Matrix.Translation((p["select"][0], 0.0, p["select"][1])))
    whole = join(case(c) + lens_part(c) + [select] + back_plates(c) + wheels(c) + (link_port(c) if kind == "gbc" else []), kind)

    hh, t = m["cart"]["size"][1], m["cart"]["size"][2]
    seat = Vector((0.0, d - m["cart"]["back"] - t / 2, h + m["cart"]["protrudes"] - hh))
    places = {"switch": Vector((s["x"], 0.0, h) if kind == "gb" else (w / 2, 0.0, s["z"])),
              "dpad": Vector((m["dpad"]["at"][0], 0.0, m["dpad"]["at"][1])),
              "button_b": Vector((b["b"][0], 0.0, b["b"][1])), "button_a": Vector((b["a"][0], 0.0, b["a"][1])),
              "start": Vector((p["start"][0], 0.0, p["start"][1]))}
    moving = {"switch": switch(c), "dpad": dpad(c), "button_b": button(c, "button_b"), "button_a": button(c, "button_a"),
              "start": pill(c, "start")}
    for name, part in moving.items():
        part.location = places[name]
    everything = [whole] + list(moving.values())
    shade(everything, everything, reach=7.0, strength=0.7, rays=64)
    lit(everything, L.plastic, TURNED)
    cart = cartridge(c)
    shade([cart], [], strength=0.0)
    finish(kind, whole, dict({"cartridge": (cart, seat)}, **{name: (part, places[name]) for name, part in moving.items()}),
           timeline(kind, m), L.LENGTH, L.YAW, L.PITCH, out, m["name"], shaded=True)


if __name__ == "__main__":
    main()
