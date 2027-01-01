"""The console theme's Triforce card (godot/themes/console/models/systems/triforce.glb): Sega's F-Zero AX Deluxe, the cockpit most photographs of the
board's best known game show.

triforce_layout.py has the cabinet's measurements and the clip's timing, triforce_print.py draws the printing, and arcade_kit.py and its two
companions have what the arcade cabinets share. On a long black base stand, at the back, a black body between two silver struts that holds the blue
fin; and at the front the coin box and a leg with the blue shell on them, round a silver bezel with the tube, under its instruction card and its lit
sign. Two red pipes join fin and shell. Between them is the beam that swings: the seat, the pedals, and the post with the wheel.

The tube is the one material `video`: while the card is focused the launcher plays videos/triforce.mp4 there, drawn by triforce_video.py, starting it
again each time the clip loops (A6 Card videos); otherwise it shows its own texture, the game's title.

A node tree: a root (the turn to a three-quarter view from the cabinet's right, as in Sega's own photograph, then the model spec's fit) holding the
set, and in it the beam, which holds the wheel, which holds the BOOST button; START; and the coin. The `focused` clip (12 s, looping): a coin, START, and the
race, in which the machine on the screen follows the wheel and BOOST, and the seat swings out round the bends; then the title is back.

Five materials (case, metal, gloss, lit, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/triforce_print.py artifacts/console-paintings artifacts/triforce
    blender -b --factory-startup --python tools/console-models/triforce.py -- artifacts/triforce godot/themes/console/models/systems/triforce.glb
    blender -b --factory-startup --python tools/console-models/triforce_game.py -- artifacts/console-paintings artifacts/triforce/play
    python tools/console-models/triforce_video.py artifacts/console-paintings artifacts/triforce/play godot/themes/console/videos/triforce.mp4
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import triforce_layout as L  # noqa: E402
from amiga import curved, paint, solid  # noqa: E402
from arcade_kit import pressed  # noqa: E402
from arcade_kit_build import Parts, alight, bevelled, diced, dropped, smoothed, trimmed  # noqa: E402
from card import finish  # noqa: E402
from clip import Pose  # noqa: E402
from colecovision import tube as pipe  # noqa: E402
from mega_drive_cartridge import box, join, material, prism_x  # noqa: E402
from model2 import turned  # noqa: E402
from relief import lathe, shade  # noqa: E402

TILT_YAW = -36.0      # degrees about the vertical: the cabinet's right side comes towards the viewer
TILT_PITCH = 15.0     # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.5, metal=0.42, gloss=0.32, lit=0.9, video=0.6)      # the lit parts catch no reflection of the launcher's sky
P = Parts(L)


def mirrored(points):
    """A half's points (x, y, z) and then their mirror images, so that the two make a ring."""
    return list(points) + [(-x, y, z) for x, y, z in reversed(points)]


def along(path):
    """How far along a path of points each one is."""
    at = [0.0]
    for a, b in zip(path, path[1:]):
        at.append(at[-1] + math.dist(a, b))
    return at


def up_the(foot, top):
    """How far up a slope from foot to top, both (y, z), a corner is."""
    (y0, z0), (y1, z1) = foot, top
    long = math.hypot(y1 - y0, z1 - z0)
    return lambda co: ((co.y - y0) * (y1 - y0) + (co.z - z0) * (z1 - z0)) / long


# ---- The base and the black body -------------------------------------------------------------------------------------------

def base(m):
    b = L.BASE
    block = diced(bevelled(box("base", -b["x"], b["x"], *b["y"], *b["z"], m["case"]), 5.0), 160.0)
    P.plain(block, m["case"], "base")
    P.plain(block, m["case"], "top", lambda c, n, kind: n.z > 0.9)
    parts, t, top = [block], L.TREAD, b["z"][1]
    for side in (-1, 1):
        x0, x1 = sorted(side * a for a in t["x"])
        step = diced(bevelled(box("step", x0, x1, *t["y"], top - 2.0, top + t["high"], m["case"]), 3.0), 160.0, "xy")
        parts.append(P.plain(P.plain(step, m["case"], "base"), m["case"], "mat", lambda c, n, kind: n.z > 0.9))
        e0, e1 = sorted((side * (t["x"][1] - t["edge"]), side * (t["x"][1] + 2.0)))
        parts.append(P.plain(box("edge", e0, e1, t["y"][0] + 4.0, t["y"][1] - 4.0, top + 2.0, top + t["high"] + 2.0, m["metal"]), m["metal"], "steel"))
    for x, y in L.FEET:
        parts.append(P.rod("foot", (x, y, 1.0), 26.0, 12.0, m["case"], "rubber", n=12))
        parts.append(P.rod("screw", (x, y, 8.0), 9.0, 52.0, m["metal"], "steel", n=8))
    return parts


def body(m):
    """The black wall behind the seat and the two side panels that lean in from it, each with its silver strut."""
    parts = []
    inner = 26.0
    wall = solid("wall", [mirrored([(x, y, z), (x, y + inner, z)]) for z, x, y, _, _ in L.PANEL], m["case"])
    parts.append(P.plain(diced(wall, 150.0, "xz"), m["case"], "black"))
    for side in (-1, 1):
        rings = [[(side * x0, y0, z), (side * x1, y1, z), (side * (x1 - inner), y1, z), (side * (x0 - inner), y0, z)] for z, x0, y0, x1, y1 in L.PANEL]
        panel = P.plain(solid("panel", rings, m["case"]), m["case"], "black")
        paint(panel, m["case"], P.view("panel", lambda co: (co.y, co.z)), lambda c, n, kind, side=side: n.x * side > 0.5 and c.z > 605.0)
        parts.append(panel)
        rows = []
        for z, x0, y0, x1, y1 in L.STRUT:
            a, b = Vector((side * x0, y0, z)), Vector((side * x1, y1, z))
            rows.append((a, b))
        rings = []
        for k, (a, b) in enumerate(rows):
            (a0, _), (a1, _) = rows[max(0, k - 1)], rows[min(len(rows) - 1, k + 1)]
            out = (a1 - a0).cross(b - a).normalized()
            out = (out if out.x * side > 0 else -out) * L.STRUT_OUT
            rings.append([tuple(q) for q in (a - out * 0.6, a + out, b + out, b - out * 0.6)])
        strut = P.plain(solid("strut", rings, m["metal"]), m["metal"], "silver")
        face = rows[1:]
        foot, across = (face[0][0] + face[0][1]) / 2, face[0][1] - face[0][0]
        up = (face[1][0] + face[1][1]) / 2 - foot
        skew = Matrix(((across.dot(across), across.dot(up)), (across.dot(up), up.dot(up)))).inverted()          # the face is a leaning parallelogram

        def on_strut(co, side=side, foot=foot, across=across, up=up, skew=skew):
            a, b = skew @ Vector(((co - foot).dot(across), (co - foot).dot(up)))
            return side * (100.0 + 200.0 * a), 1060.0 * b
        name = "strut_right" if side > 0 else "strut_left"
        paint(strut, m["metal"], P.view(name, on_strut),
              lambda c, n, kind, side=side: n.x * side > 0.4 and n.z > 0.3 and c.z > 620.0)
        parts.append(bevelled(strut, 3.0))
    (z0, z1), (y0, y1) = L.PLATE["z"], L.PLATE["y"]
    plate = solid("plate", [[(-h, y - 16.0, z), (h, y - 16.0, z), (h, y + 60.0, z), (-h, y + 60.0, z)] for h, y, z in ((L.PLATE["half"], y1, z0), (L.PLATE["half"] - 20.0, y0, z1))], m["case"])
    P.plain(plate, m["case"], "ink")
    paint(plate, m["case"], P.view("plate", lambda co: (co.x, co.z - z0)), lambda c, n, kind: n.y < -0.8)
    return parts + [plate]


# ---- The fin ---------------------------------------------------------------------------------------------------------------

def fin_ring(row, bulge):
    """A section of the fin: the flat band behind, the sides swelling from it to the front edge, and the hollow face in front."""
    y0, z0, half, y1, z1, wide = row
    at = []
    for t, k in ((0.0, 0.0), (0.06, 0.34 + bulge), (0.34, 0.72 + bulge), (0.72, 0.95), (1.0, 1.0)):
        at.append((half + (wide - half) * k, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t))
    x, y, z = at[-1]
    return mirrored(at + [(x - 34.0, y - 4.0, z), (x * 0.5, y - 30.0, z)])


def fin(m):
    """The fin in its three pieces, the lower blade, the swollen middle and the cone that holds the pipes, with the lip over the struts."""
    parts = []
    lengths = along([(y, z) for y, z, *_ in L.BLADE + L.HELM[1:] + L.CONE[1:]])
    path = [(y, z) for y, z, *_ in L.BLADE + L.HELM[1:] + L.CONE[1:]]

    def run(co):
        best = min(range(len(path) - 1), key=lambda k: gap(path[k], path[k + 1], co)[0])
        return lengths[best] + gap(path[best], path[best + 1], co)[1]
    for name, rows, bulge in (("blade", L.BLADE, 0.0), ("helm", L.HELM, 0.06), ("cone", L.CONE, 0.0)):
        piece = solid(name, [fin_ring(row, bulge) for row in rows], m["gloss"])
        P.plain(piece, m["gloss"], "blue")
        P.plain(piece, m["gloss"], "deep", lambda c, n, kind: n.y > 0.5)
        if name != "blade":
            for side, region in ((1, "fin_right"), (-1, "fin_left")):
                paint(piece, m["gloss"], P.view(region, lambda co, side=side: (side * co.y, co.z)), lambda c, n, kind, side=side: n.x * side > 0.35 and n.y < 0.6)
        paint(piece, m["gloss"], P.view("band", lambda co: (co.x, run(co))), lambda c, n, kind: abs(c.x) < 20.0 and (n.y < -0.25 or n.z > 0.55) and n.z > -0.75)
        parts.append(smoothed(piece, 34.0))
    lip = solid("hook", [[(half, y, z0), (half, y, z1), (-half, y, z1), (-half, y, z0)] for y, z0, z1, half in L.HOOK], m["gloss"])
    parts.append(P.plain(bevelled(lip, 6.0), m["gloss"], "blue"))
    for side in (-1, 1):
        line = [Vector((side * x, y, z)) for x, y, z in L.PIPES["path"]]
        parts.append(smoothed(P.plain(pipe("pipe", line, L.PIPES["r"], 10, m["gloss"]), m["gloss"], "pipe"), 60.0))
    return parts


def gap(a, b, co):
    """How far a corner is from the stretch a to b of a (y, z) path, and how far along it."""
    (y0, z0), (y1, z1) = a, b
    long = math.dist(a, b)
    t = ((co.y - y0) * (y1 - y0) + (co.z - z0) * (z1 - z0)) / long
    t = min(long, max(0.0, t))
    return math.hypot(co.y - y0 - (y1 - y0) * t / long, co.z - z0 - (z1 - z0) * t / long), t


# ---- The shell and the screen ----------------------------------------------------------------------------------------------

def shell(m):
    """The blue shell round the screen, its two flanges, its lip and the caps the lip runs into."""
    rings = []
    for near, flange, side, ridge in L.SHELL:
        x, y, z = near
        rings.append(mirrored([(x - 26.0, y + 130.0, z), (x - 14.0, y, z), near, flange, side, ((side[0] + ridge[0]) / 2 + 22.0, (side[1] + ridge[1]) / 2 + 30.0, (side[2] + ridge[2]) / 2), ridge]))
    hull = solid("shell", rings, m["gloss"])
    P.plain(hull, m["gloss"], "blue")
    P.plain(hull, m["gloss"], "deep", lambda c, n, kind: n.z < -0.9 or (abs(c.x) < 300.0 and n.y > 0.2))
    for side, region in ((1, "side_right"), (-1, "side_left")):
        paint(hull, m["gloss"], P.view(region, lambda co, side=side: (side * co.y, co.z)), lambda c, n, kind, side=side: n.x * side > 0.3 and abs(c.x) > 340.0 and n.y > -0.1)
    parts = [smoothed(hull, 30.0)]
    for side in (-1, 1):
        rings = []
        for k, (x, y, z1, z0) in enumerate(L.LIP):
            inner = (x - 90.0, y + (4.0 if k < 2 else 0.0)) if k else (x, y)
            rings.append([(side * x, y, z0 + 14.0), (side * (x + (5.0 if k > 1 else 0.0)), y, (z0 + z1) / 2 + 20.0), (side * x, y, z1), (side * inner[0], inner[1] + 60.0, z1), (side * inner[0], inner[1] + 60.0, z0)])
        parts.append(smoothed(P.plain(solid("lip", rings, m["gloss"]), m["gloss"], "blue"), 34.0))
    floor = box("floor", -380.0, 380.0, 1370.0, 2030.0, 1100.0, 1200.0, m["case"])                 # what closes it off underneath
    return parts + [P.plain(floor, m["case"], "ink")]


def screen(m):
    """The silver bezel with its two wings, the black behind it, the instruction card, and the sign on top."""
    b, t = L.BEZEL, L.TUBE
    (wide, high), (z0, z1) = t["size"], b["z"]
    face = t["y"] - 14.0
    outer = [(-b["half"], z0), (b["half"], z0), (b["half"], z1), (-b["half"], z1)]
    w = b["wing"]
    frame = solid("bezel", [[(x, t["y"] + 40.0, z) for x, z in outer], [(x, b["y"], z) for x, z in outer],
                            [(math.copysign(w, x), face, z + math.copysign(18.0, 1500.0 - z)) for x, z in outer],
                            [(math.copysign(wide / 2 + 4.0, x), face + 2.0, t["z"] + math.copysign(high / 2 + 4.0, z - 1500.0)) for x, z in outer],
                            [(math.copysign(wide / 2 - 8.0, x), t["y"] + 6.0, t["z"] + math.copysign(high / 2 - 8.0, z - 1500.0)) for x, z in outer]], m["metal"])
    P.plain(frame, m["metal"], "silver")
    P.plain(frame, m["metal"], "ink", lambda c, n, kind: c.y > face and abs(c.x) < wide / 2 and abs(c.z - t["z"]) < high / 2 + 3.0)
    parts = [frame]
    (x1, y1, h1), (x0, y0, h0) = L.CARD["top"], L.CARD["foot"]
    card = solid("card", [[(-x0, y0, h0), (x0, y0, h0), (x0, y0 + 60.0, h0), (-x0, y0 + 60.0, h0)], [(-x1, y1, h1), (x1, y1, h1), (x1, y1 + 60.0, h1 + 4.0), (-x1, y1 + 60.0, h1 + 4.0)]], m["case"])
    P.plain(card, m["case"], "black")
    climb = up_the((y0, h0), (y1, h1))
    paint(card, m["case"], P.view("card", lambda co: (co.x, climb(co))), lambda c, n, kind: n.y < -0.3 and n.z < 0.2)
    parts.append(card)
    (x1, y1, h1), (x0, y0, h0), deep = L.SIGN["top"], L.SIGN["foot"], L.SIGN["deep"]
    hood = solid("sign", [[(-x, y, z), (x, y, z), (x - 6.0, y + deep, z), (-x + 6.0, y + deep, z)] for x, y, z in ((x0, y0, h0), (x1, y1, h1))], m["case"])
    parts.append(P.plain(bevelled(hood, 4.0), m["case"], "hood"))
    climb = up_the((y0, h0), (y1, h1))
    k = 7.0                                                    # the hood's rim round the lit face
    lit = solid("lit", [[(-x, y - 3.0, z), (x, y - 3.0, z), (x, y + 2.0, z), (-x, y + 2.0, z)] for x, y, z in ((x0 - k, y0 - k * 0.3, h0 + k), (x1 - k, y1 + k * 0.3, h1 - k))], m["lit"])
    paint(lit, m["lit"], P.view("sign", lambda co: (co.x, climb(co))), lambda c, n, kind: True)
    return parts, lit


def picture(m):
    """The tube, its video kept half a pixel inside its edge."""
    t, (wide, high) = L.TUBE, L.VIDEO_PX
    glass = curved("tube", *t["size"], t["bulge"], lambda a, b: ((0.5 + a * (wide - 1)) / wide, 1 - (0.5 + b * (high - 1)) / high), m["video"], 14, 10)
    glass.data.transform(Matrix.Translation((0.0, t["y"], t["z"])))
    return glass


def dashboard(m):
    """The dashboard under the screen, its plates and stickers printed, with the four view buttons and the red motion stop button."""
    d = L.DASH
    (y0, y1), (z0, z1) = d["y"], d["z"]
    lean = (z1 - z0) * math.tan(math.radians(d["lean"]))
    block = solid("dash", [[(-d["half"], y, z), (d["half"], y, z), (d["half"], y1, z), (-d["half"], y1, z)] for y, z in ((y0, z0), (y0 + lean, z1))], m["case"])
    P.plain(block, m["case"], "dash")
    paint(block, m["case"], P.view("dash", lambda co: (co.x, co.z - z0)), lambda c, n, kind: n.y < -0.9)
    parts = [block]
    for x, colour in L.VIEWS_AT:
        y = y0 + (L.START_AT[1] - z0) * math.tan(math.radians(d["lean"]))
        parts.append(P.plain(bevelled(box("view", x - 11.0, x + 11.0, y - 7.0, y + 3.0, L.START_AT[1] - 15.0, L.START_AT[1] + 15.0, m["lit"]), 1.5), m["lit"], colour if colour != "blue" else "view"))
    return parts, round_key(m, "stop", "red", (L.STOP_AT[0], y0 + 7.0, L.STOP_AT[1]), 14.0)


def round_key(m, name, colour, at, r):
    """A round button facing the player, its foot at a place."""
    key = lathe(name, [(r, -2.0), (r, 7.0), (r - 3.0, 10.0), (0.0, 11.0)], m["lit"], 18)
    key.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    return smoothed(P.plain(key, m["lit"], colour))


def front(m):
    """What the shell stands on: the coin box with its door, the leg, the box that joins them, and the licence cards' box."""
    c = L.COIN_BOX
    coins = diced(bevelled(box("coins", *c["x"], *c["y"], *c["z"], m["case"]), 6.0), 150.0)
    P.plain(coins, m["case"], "black")
    paint(coins, m["case"], P.view("door", lambda co: (co.x, co.z)), lambda a, n, kind: n.y < -0.9)
    leg = P.plain(diced(box("leg", *L.LEG["x"], *L.LEG["y"], *L.LEG["z"], m["case"]), 150.0, "yz"), m["case"], "black")
    yoke = P.plain(diced(box("yoke", *L.YOKE["x"], *L.YOKE["y"], *L.YOKE["z"], m["case"]), 150.0, "xz"), m["case"], "black")
    d = L.DISPENSER
    (y0, y1), (z0, z1, z2) = d["y"], d["z"]
    profile = [(y0, z0), (y1, z0), (y1, z1), (y1 - 10.0, z2 - 60.0), (y1 - 70.0, z2), (y1 - 130.0, z2), (y0 + 20.0, z1)]
    case = P.plain(bevelled(prism_x("cards", profile, *d["x"], m["case"]), 3.0), m["case"], "white")
    (ya, za), (yb, zb) = profile[6], profile[5]
    paint(case, m["case"], P.view("paper", lambda co: (co.x, up_the((ya, za), (yb, zb))(co))), lambda a, n, kind: n.y < -0.5 and a.z > z1)
    return [coins, leg, yoke, case]


# ---- What swings -----------------------------------------------------------------------------------------------------------

def seat(m):
    """The seat: the blue shell with its printed back, the padding between its wings, and the cushion."""
    def ring(row):
        z, rear, half, front_, wide, pad = row
        inner = wide * 0.84 if wide > 130.0 else wide - 26.0
        return mirrored([(half, rear, z), (half + 0.45 * (wide - half), rear + 0.28 * (front_ - rear), z), (wide, front_ - 0.30 * (front_ - rear), z), (wide + 3.0, front_ - 10.0, z), (wide - 12.0, front_, z),
                         (min(wide - 24.0, inner), front_ - 14.0, z), (inner * 0.72, pad, z), (inner * 0.3, pad - 6.0, z)])
    hull = solid("hull", [ring(row) for row in L.SEAT], m["gloss"])
    P.plain(hull, m["gloss"], "blue")
    P.plain(hull, m["gloss"], "foam", lambda c, n, kind: n.y > 0.35 or abs(n.z) > 0.9)
    paint(hull, m["gloss"], P.view("seat", lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.3 and abs(c.x) < 20.0)
    half = L.CUSHION_HALF

    def cushion_ring(y, foot, middle, bolster):
        side = [(0.0, middle), (0.5 * half, middle + 0.06 * (bolster - middle)), (0.72 * half, middle + 0.8 * (bolster - middle)), (0.88 * half, bolster), (half, bolster - 0.3 * (bolster - foot)), (0.96 * half, foot)]
        return [(x, y, z) for x, z in side] + [(-x, y, z) for x, z in reversed(side[1:])]
    cushion = solid("cushion", [cushion_ring(*row) for row in L.CUSHION], m["case"])
    return [smoothed(hull, 36.0), smoothed(P.plain(cushion, m["case"], "foam"), 50.0)]


def beam(m):
    """The beam the seat rides on, with its bright strip, its slide and the pedals, and the wheel's post: about its pivot."""
    b, r, s = L.BEAM, L.RAIL, L.SLIDE
    z0, z1 = L.STRIP
    parts = [P.plain(diced(bevelled(box("beam", -b["x"], b["x"], *b["y"], *b["z"], m["case"]), 4.0), 160.0, "y"), m["case"], "black")]
    rail = P.plain(diced(box("rail", -r["x"], r["x"], *r["y"], z0 - 8.0, z1, m["case"]), 160.0, "y"), m["case"], "ink")
    paint(rail, m["case"], P.view("strip", lambda co: (co.y - r["y"][0], co.z - z0 + 4.0)), lambda c, n, kind: n.x > 0.9)
    paint(rail, m["case"], P.view("strip", lambda co: (r["y"][1] - co.y, co.z - z0 + 4.0)), lambda c, n, kind: n.x < -0.9)
    parts += [rail, P.plain(bevelled(box("slide", -s["x"], s["x"], *s["y"], *s["z"], m["metal"]), 4.0), m["metal"], "silver")]
    c = L.COLUMN
    post = solid("post", [[(-c["x"], y, z), (c["x"], y, z), (c["x"] * 0.9, y + c["deep"], z), (-c["x"] * 0.9, y + c["deep"], z)] for y, z in c["path"]], m["case"])
    parts.append(smoothed(P.plain(post, m["case"], "rubber"), 40.0))
    h = L.SHIELD
    (y0, y1), (foot, top) = h["y"], h["z"]
    arch = [(-h["half"], foot), (h["half"], foot), (h["half"], foot + 84.0), (h["half"] - 34.0, top - 56.0), (h["half"] - 108.0, top), (-h["half"] + 108.0, top), (-h["half"] + 34.0, top - 56.0), (-h["half"], foot + 84.0)]
    shield = solid("shield", [[(x, y, z) for x, z in arch] for y in (y1, y0)], m["metal"])
    P.plain(shield, m["metal"], "steel")
    paint(shield, m["metal"], P.view("shield", lambda co: (co.x, co.z)), lambda a, n, kind: n.y < -0.9)
    parts.append(shield)
    lean = Matrix.Rotation(math.radians(-26.0), 4, "X")
    for x, wide, p0, p1 in L.PEDALS:
        plate = bevelled(box("pedal", x - wide / 2, x + wide / 2, -6.0, 6.0, (p0 - p1) / 2, (p1 - p0) / 2, m["metal"]), 2.5)
        plate.data.transform(Matrix.Translation((0.0, 1560.0, (p0 + p1) / 2)) @ lean)
        parts += [P.plain(plate, m["metal"], "pale"), P.rod("arm", (x, 1598.0, z1 - 2.0), 9.0, 110.0, m["metal"], "steel", n=8)]
    return parts


def wheel(m):
    """The wheel, its middle at the origin, facing the player: the black body with its printed ring, the two padded grips on their silver arms, and the
    yellow paddles behind them."""
    outline = [(-84.0, -62.0), (-66.0, -84.0), (-40.0, -92.0), (-34.0, -122.0), (34.0, -122.0), (40.0, -92.0), (66.0, -84.0), (84.0, -62.0), (84.0, 34.0), (62.0, 62.0), (60.0, 112.0), (40.0, 126.0),
               (-40.0, 126.0), (-60.0, 112.0), (-62.0, 62.0), (-84.0, 34.0)]
    body_ = solid("wheel", [[(x * k, y, z * k) for x, z in outline] for y, k in ((58.0, 0.88), (4.0, 1.0), (-14.0, 0.97), (-26.0, 0.84))], m["gloss"])
    parts = [smoothed(P.plain(body_, m["gloss"], "ink"), 30.0)]
    ring = lathe("ring", [(74.0, 0.0), (74.0, 5.0), (71.0, 8.0), (0.0, 8.0)], m["gloss"], 28)
    ring.data.transform(Matrix.Translation((0.0, -25.0, -14.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    P.plain(ring, m["gloss"], "ink")
    paint(ring, m["gloss"], P.view("hub", lambda co: (co.x, co.z + 14.0)), lambda c, n, kind: n.y < -0.9)
    parts.append(smoothed(ring))
    for side in (-1, 1):
        for z in (84.0, -76.0):
            arm = bevelled(box("arm", *sorted((side * 52.0, side * 132.0)), -12.0, 14.0, z - 15.0, z + 15.0, m["metal"]), 3.0)
            parts.append(P.plain(arm, m["metal"], "pale"))
        line = [Vector(q) for q in ((side * 118.0, 0.0, 92.0), (side * 142.0, -3.0, 94.0), (side * 160.0, -6.0, 78.0), (side * 166.0, -9.0, 40.0), (side * 164.0, -9.0, -28.0), (side * 156.0, -6.0, -72.0), (side * 138.0, -3.0, -86.0),
                (side * 116.0, 0.0, -84.0))]
        parts.append(smoothed(P.plain(pipe("grip", line, 20.0, 9, m["case"]), m["case"], "rubber"), 60.0))
        flap = bevelled(box("paddle", *sorted((side * 80.0, side * 126.0)), 34.0, 40.0, -34.0, 52.0, m["gloss"]), 3.0)
        parts.append(P.plain(flap, m["gloss"], "paddle"))
    return tilted(join(parts, "wheel"))


def boost(m):
    """The wheel's BOOST button, lit blue, its foot at the origin."""
    key = lathe("boost", [(36.0, -2.0), (35.0, 6.0), (28.0, 13.0), (14.0, 17.0), (0.0, 18.0)], m["lit"], 24)
    key.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
    return tilted(smoothed(P.plain(key, m["lit"], "glow")))


def tilted(obj):
    obj.data.transform(Matrix.Rotation(math.radians(-L.WHEEL["lean"]), 4, "X"))
    return obj


# ---- The moving parts, and the clip ------------------------------------------------------------------------------------------

def place_on_dash(x, z):
    return (x, L.DASH["y"][0] + (z - L.DASH["z"][0]) * math.tan(math.radians(L.DASH["lean"])) - 1.0, z)


def timeline(f):
    """The clip at frame f: the coin, START, BOOST, and the wheel and the seat that the machine on the screen answers."""
    out = math.radians(-L.WHEEL["lean"])
    push = 7.0 * L.boost_pressed(f)
    return dict(beam=Pose(spin=L.swing(f)), wheel=turned(L.steer(f), L.WHEEL["lean"]), boost=Pose(y=push * math.cos(out), z=push * math.sin(out)),
                start=Pose(y=5.0 * pressed(f, [(L.START_PRESS, L.START_PRESS + 3)])), coin=dropped(f, *L.COIN_IN, -92.0, 0.0))


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else (TILT_YAW, TILT_PITCH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed, still = (bpy.data.images.load(os.path.join(images, f"triforce_{name}.png")) for name in ("print", "still"))
    m = {name: material(name, "#FFFFFF", r, still if name == "video" else printed) for name, r in ROUGHNESS.items()}
    m["rail"] = m["metal"]                                     # what the kit calls bare metal

    framed, lit = screen(m)
    dash, stop = dashboard(m)
    solids = base(m) + body(m) + fin(m) + shell(m) + framed + dash + front(m)
    swung = beam(m) + seat(m)
    lights = [lit, stop, picture(m)]
    shade(solids + swung, solids + swung + lights, reach=320.0, strength=0.62, rays=48, ground=0.0)
    moving = join(swung, "beam")
    at = Vector(L.PIVOT)
    moving.data.transform(Matrix.Translation(-at))
    hub = Matrix.Rotation(math.radians(-L.WHEEL["lean"]), 3, "X") @ Vector((0.0, -33.0, -14.0))
    parts = dict(beam=(moving, tuple(at)), wheel=(wheel(m), tuple(Vector(L.WHEEL["at"]) - at), "beam"), boost=(boost(m), tuple(hub), "wheel"),
                 start=(round_key(m, "start", "lamp", (0.0, 0.0, 0.0), L.START_R), place_on_dash(*L.START_AT)),
                 coin=(P.coin(m), (L.COIN["slot"][0], L.COIN_BOX["y"][0] + L.COIN["money"] / 2 + 3.0, L.COIN["slot"][1])))
    for name, spec in parts.items():
        spec[0].name = name
    shade(lights + [spec[0] for name, spec in parts.items() if name != "beam"], [], strength=0.0)
    whole = trimmed(join(solids + lights, "triforce"))
    alight(whole, "lit", 12.0)
    finish("triforce", whole, parts, timeline, L.LENGTH, yaw, pitch, out, "Triforce", shaded=True)


if __name__ == "__main__":
    main()
