"""The console theme's Bally Astrocade system model (godot/themes/console/models/systems/astrocade.glb): the Bally Professional Arcade of 1978 under its smoked
cover, one of its pistol-grip controllers lying in front of it on its cord.

Built in Blender from the real one's measurements (astrocade_layout.py: four photographs' cameras solved with its shape). The walnut is three flat faces that lean in to
the black rim and its gold line; inside it the deck slopes up between two leaning sides to the storage bin, which is open at the top and the back. The cover is clear brown
plastic and is drawn so: a see-through material (alphaMode BLEND, docs/ARCHITECTURE.md A7, "See-through materials"), its opacity the print's alpha, and the bin with
its fins shows through it. The badge on it is solid. The keypad, RESET and EJECT stand on two plates sunk in one gold frame; the cassette's well runs on, deeper, under INSERT
CASSETTE's lip, as the spring under the Videocade needs.

Black plastic disappears on the launcher's dark grid, so the way each face turns to the light (astrocade_layout.lit) and the shade in the hollows (relief.shade) are baked into
the vertex colours.

A node tree (card.finish()): the root holding the set; the set holding the Videocade (home in its well, shrunk to nothing), RESET, EJECT, the keypad's 1 and =, the
controller's knob and its trigger. No photograph shows a light on the console, so there is none.

The `focused` clip (9 s, looping) plays a Videocade (Hive Hustle, a made-up game): it slides in under the lip, tilted, and is pressed down flat, as the machine asks; RESET, 1 and = start
it; the knob is tilted as a stick and turned as a paddle, the trigger pulled; then EJECT lifts it, and it slides out again.

Three materials (print, gloss, smoke) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/astrocade_print.py <images>
    blender --background --python tools/console-models/astrocade.py -- <images> godot/themes/console/models/systems/astrocade.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import astrocade_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, wall  # noqa: E402
from mega_drive_cartridge import join  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from props import tube  # noqa: E402
from relief import inside, shade  # noqa: E402

ROUGHNESS = dict(print=0.6, gloss=0.55, smoke=0.2)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
SLOPE = math.radians(L.PANEL["slope"])
UP, OFF = Vector((0.0, math.cos(SLOPE), math.sin(SLOPE))), Vector((0.0, -math.sin(SLOPE), math.cos(SLOPE)))       # up the panel, and off it
LEAN = math.radians(L.FACE)
OUT = Vector((0.0, -math.sin(LEAN), math.cos(LEAN)))        # off the cover's face


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def on(x, s, h=0.0):
    """A point on the panel's plane (or h off it) in the set."""
    return (x, *L.panel(s, h))


def in_panel(co):
    """Where a point is on the panel's print."""
    return co.x, (co - Vector(on(0.0, 0.0))).dot(UP)


def on_panel(obj, mat, faces=lambda c, n, kind: True):
    return printed(obj, mat, "panel", in_panel, faces)


def both(corners):
    """A right side's corners, and the left's."""
    return [corners, [(-x, y, z) for x, y, z in corners]]


LEDGE, STEP = L.KNEE["z"] - 2.6, L.COVER["top"][0] + 1.6    # what the cover lies on, on each side: its height, and where the case steps down to it


def bin_half(z):
    """Half the storage bin's width at a height."""
    (top, low), floor = L.BIN["half"], L.BIN["floor"]
    return low + (top - low) * (z - floor) / (LEDGE - floor)


# ---- The case ----------------------------------------------------------------------------------------------------------------------

def walnut(m):
    """The three walnut faces, the grain level along each."""
    mat, f, k, foot = m["print"], L.FRONT, L.KNEE, L.FOOT
    front = [(-foot["half"], 0.0, L.BASE), (foot["half"], 0.0, L.BASE), (f["half"], f["y"], f["z"]), (-f["half"], f["y"], f["z"])]
    parts = [printed(quads("walnut", [(front, (0, -1, 0.4))], mat), mat, "wood", lambda co: (co.x, (co.z - L.BASE) * 1.14))]
    line = [(0.0, L.BASE), (foot["back"], L.BASE), (L.REAR, k["z"]), (k["y"], k["z"]), (f["y"], f["z"])]
    for way, face in zip((1, -1), both([(L.side(z), y, z) for y, z in line])):
        parts.append(printed(quads("walnut", [(face, (way, 0, 0.3))], mat), mat, "flank", lambda co: (co.y, (co.z - L.BASE) * 1.033)))
    return parts


def base(m):
    """The black base leaning in under the walnut, its back in the case's opening with the sockets, and the case's own back."""
    mat, foot, t = m["print"], L.FOOT, L.TRAY
    (a, low), (b, high) = L.ARCH
    y = t["y"][1] + 11.0
    rows = [[(-h, y1, z), (-h, y0, z), (h, y0, z), (h, y1, z)] for h, y0, y1, z in ((foot["half"], 0.0, y, L.BASE), (t["half"], *t["y"], 0.0))]
    parts = [tint(wall("base", rows, mat, lambda p: Vector((p.x, p.y - 140.0, 0.0))), mat, "base")]
    parts.append(flat([(rows[1], (0, 0, -1))] + [(c, (0, 0, -1)) for c in both([(a, y - 1.0, L.BASE), (foot["half"], y - 1.0, L.BASE), (foot["half"], foot["back"], L.BASE),
                                                                                 (a, foot["back"], L.BASE)])], mat, "base"))
    face = [(-b - 1.0, t["y"][1], 0.0), (b + 1.0, t["y"][1], 0.0), (b + 1.0, y, 30.0), (-b - 1.0, y, 30.0)]
    parts.append(printed(quads("back", [(face, (0, 1, 0))], mat), mat, "back", lambda co: (co.x, co.z)))
    parts.append(flat([([(-b, y - 1.0, high), (b, y - 1.0, high), (b, L.back(high), high), (-b, L.back(high), high)], (0, 0, -1))]
                      + [(c, (-c[0][0], 0, 0)) for c in both([(a, y - 1.0, low), (a, L.back(low), low), (b, L.back(high), high), (b, y - 1.0, high)])], mat, "gap"))
    top, sill, ledge, step = L.KNEE, L.BIN["sill"], LEDGE, STEP
    at = lambda x, z: (x, L.back(z), z)  # noqa: E731
    posts = both([at(a, low), at(foot["half"], low), at(top["half"], top["z"]), at(step, top["z"]), at(step, ledge), at(bin_half(ledge), ledge),
                  at(bin_half(sill), sill)])
    band = [at(-bin_half(sill), sill), at(-a, low), at(-b, high), at(b, high), at(a, low), at(bin_half(sill), sill)]
    parts.append(flat([(face, (0, 1, 0.3)) for face in posts + [band]], mat, "case"))
    return parts


def edge(d, up=0.0):
    """The rim's line on the right, d in from the walnut: the front's corner, the knee and the back."""
    f, k = L.FRONT, L.KNEE
    return [(f["half"] - d * 1.135, f["y"] + d, f["z"] + up), (k["half"] - d, k["y"], k["z"] + up), (k["half"] - d, L.REAR, k["z"] + up)]


def rim(m):
    """The black rim round the case with its gold line, printed across it, a little proud."""
    mat, (a, b), wide, parts = m["print"], L.RIM["gold"], L.RIM["wide"], []
    rows = [(0.0, -0.9), (0.9, 0.0), (a, 0.0), (a + 0.5, 0.45), (b - 0.5, 0.45), (b, 0.0), (wide, 0.0)]
    f, k = L.FRONT, L.KNEE

    def along_side(co):
        half = k["half"] + (f["half"] - k["half"]) * max(0.0, 1.0 - (co.y - f["y"]) / (k["y"] - f["y"]))
        return 0.34 * (1.0 - (co.y - f["y"]) / (L.REAR - f["y"])), half - abs(co.x)
    front = [[(-edge(d, up)[0][0], *edge(d, up)[0][1:]), edge(d, up)[0]] for d, up in rows]
    parts.append(printed(wall("rim", front, mat, (0, -0.2, 1)), mat, "rim", lambda co: (0.5 + co.x / 1200.0, co.y - f["y"])))
    for way in (1, -1):
        lines = [[(x * way, y, z) for x, y, z in edge(d, up)] for d, up in rows]
        parts.append(printed(wall("rim", lines, mat, (0, -0.2, 1)), mat, "rim", along_side))
    end = L.REAR - L.RIM["end"]
    parts.append(flat([(c, (0, 0, 1)) for c in both([(k["half"] - d, y, k["z"] + 0.5) for d, y in ((a, end), (b, end), (b, L.REAR), (a, L.REAR))])], mat, "rim"))
    return [smoothed(p, 30.0) for p in parts]


def deck(m):
    """The deck between its creases with the panel's hole in it, the slopes up to the rim, and the frame the cover stands in."""
    mat, c = m["print"], L.CREASE
    corner, knee, _ = edge(L.RIM["wide"])
    outline = [(-corner[0], corner[1]), (corner[0], corner[1]), (c["half"], c["y"]), (-c["half"], c["y"])]
    p = L.PANEL
    (x0, x1), (s0, s1), wide = p["x"], p["s"], p["border"]
    hole = rect(x0 - wide, x1 + wide, L.panel(s0 - wide)[0], min(c["y"] - 0.4, L.panel(s1 + wide)[0]))
    piece = CutSheet()
    piece.cut([(outline, True), (hole, True)], lambda x, y: L.deck(y))
    keep = lambda x, y: inside(outline, x, y) and not inside(hole, x, y)  # noqa: E731
    piece.fill(keep, lambda x, y: L.deck(y), 11.0)
    parts = [tint(piece.build("deck", keep, mat), mat, "case")]
    ring = [(x, y, L.deck(y)) for x, y in hole]
    parts.append(on_panel(wall("border", [ring, [on(x, s) for x, s in rect(x0, x1, s0, s1)]], mat, OFF, closed=True), mat))
    crease = (c["half"], c["y"], c["z"])
    (a, low), (b, high) = L.FRAME
    top = (b, *L.face(high))
    slopes = both([corner, crease, top, knee])
    parts.append(tint(sliced(slopes, mat), mat, "slope"))
    (fa, fs), (ta, ts) = L.COVER["foot"], L.COVER["top"]
    at = lambda x, s: (x, *L.face(s))  # noqa: E731
    faces = [([at(-a, low), at(a, low), at(fa, fs), at(-fa, fs)], OUT)] + [(q, OUT) for q in both([at(a, low), at(b, high), at(ta, high), at(fa, fs)])]
    parts.append(flat(faces, mat, "frame"))
    front = L.BIN["front"][0]
    ridge = L.face(fs)[1] + 1.0
    parts.append(flat([([at(-fa - 1.0, fs), at(fa + 1.0, fs), (fa + 1.0, front, ridge), (-fa - 1.0, front, ridge)], (0, 0, 1))], mat, "frame"))
    return parts


def sliced(faces, mat, count=6):
    """Four-cornered faces cut into strips between their first two and last two corners, so that the shade in them runs smoothly."""
    out = []
    for a, b, c, d in ([Vector(p) for p in face] for face in faces):
        way = Vector((-a.x, 0.0, 60.0))
        for i in range(count):
            for j in range(count):
                u, v, du, dv = i / count, j / count, 1 / count, 1 / count
                at = lambda s, t: a.lerp(b, s).lerp(d.lerp(c, s), t)  # noqa: E731
                out.append(([at(u, v), at(u + du, v), at(u + du, v + dv), at(u, v + dv)], way))
    piece = quads("slope", out, mat)
    return smoothed(piece, 20.0)


def bin_(m):
    """The storage bin: its floor, the fins and ribs that part the cassettes, its sides with the ledge the cover lies on, the sill and the corners' webs."""
    mat, b, k = m["print"], L.BIN, L.KNEE
    top, (y0, y1), floor, (r0, r1), sill = b["half"][0], b["front"], b["floor"], b["back"], b["sill"]
    ridge, ledge, out, half = L.face(L.COVER["foot"][1])[1] + 1.0, LEDGE, L.back(sill), bin_half
    level = lambda y, z: [(-half(z), y, z), (half(z), y, z)]  # noqa: E731
    faces = [(level(y1, floor) + level(r0, floor)[::-1], (0, 0, 1)), (level(y0, ridge) + level(y1, floor)[::-1], (0, 1, 0)), (level(r0, floor) + level(r1, sill)[::-1], (0, -1, 0)),
             (level(r1, sill) + level(out, sill)[::-1], (0, 0, 1))]
    s = L.COVER["top"][1]
    sides = [(floor, y1), (ridge, y0), (L.face(s)[1], L.face(s)[0]), (ledge, L.KNEE["y"] + 1.0), (ledge, L.back(ledge)), (sill, out), (sill, r1), (floor, r0)]
    faces += [(side, (-side[0][0], 0, 0)) for side in both([(half(z), y, z) for z, y in sides])]
    parts = [flat(faces, mat, "bin")]
    rim_in, step, a, z = k["half"] - L.RIM["wide"], STEP, k["y"], k["z"]
    parts.append(flat([(c, (0, 0, 1)) for c in both([(rim_in, a, z), (step, a, z), (step, L.REAR, z), (rim_in, L.REAR, z)])], mat, "case"))
    parts.append(flat([(c, (-c[0][0], 0, 0)) for c in both([(step, a, z), (step, L.REAR, z), (step, L.REAR, ledge), (step, a, ledge)])]
                      + [(c, (0, 0, 1)) for c in both([(step, a, ledge), (top, a, ledge), (top, L.REAR, ledge), (step, L.REAR, ledge)])], mat, "case"))
    web = b["gusset"]
    p, q, foot, corner = (half(66.0), 255.0, 66.0), (half(sill) - web, out - 3.0, sill), (half(floor), r0, floor), (half(sill), out - 0.5, sill)
    parts.append(flat([(t, (-t[0][0], -40, 0)) for t in both([p, q, foot])] + [(t, (0, 1, 0)) for t in both([p, q, corner])], mat, "case"))
    f = L.FINS
    fins = []
    for n in range(f["count"]):
        x = f["first"] + n * f["pitch"]
        for middle in (x - f["gap"] / 2, x + f["gap"] / 2):
            fins += block(middle, f["thick"], r0 - f["deep"], r1, *f["z"])
        if n < f["count"] - 1:
            fins += block(x + f["pitch"] / 2, 2.4, y0 + 2.0, y1 + 3.0, floor, ridge - 9.0)
    parts.append(flat(fins, mat, "case"))
    return parts


def block(x, thick, y0, y1, z0, z1):
    """An upright fin's sides, front, back and top."""
    a, b = x - thick / 2, x + thick / 2
    return [([(a, y0, z0), (a, y1, z0), (a, y1, z1), (a, y0, z1)], (-1, 0, 0)), ([(b, y0, z0), (b, y1, z0), (b, y1, z1), (b, y0, z1)], (1, 0, 0)),
            ([(a, y0, z0), (b, y0, z0), (b, y0, z1), (a, y0, z1)], (0, -1, 0)), ([(a, y1, z0), (b, y1, z0), (b, y1, z1), (a, y1, z1)], (0, 1, 0)),
            ([(a, y0, z1), (b, y0, z1), (b, y1, z1), (a, y1, z1)], (0, 0, 1))]


def cover(m):
    """The smoked cover, clear: its face, the bend, its top and the flap down its back with the gap for a hand; and the solid badge on it."""
    mat, c = m["smoke"], L.COVER
    (fa, fs), (ta, ts), sink = c["foot"], c["top"], -c["sink"]
    y, z = L.face(ts, sink)
    high = z + 1.0
    line = [(fa, *L.face(fs, sink))] + [(fa + (ta - fa) * t, *L.face(fs + (ts - 3.0 - fs) * t, sink)) for t in (0.5, 1.0)]
    bend = [(ta, y - 0.5, high - 1.3), (ta, y + 0.9, high - 0.3), (ta, y + 2.8, high)]
    across = lambda half: [half * t for t in (-1.0, -0.5, 0.0, 0.5, 1.0)]  # noqa: E731
    face = wall("cover", [[(x, q, h) for x in across(half)] for half, q, h in line + bend], mat, OUT)
    parts = [printed(smoothed(face, 60.0), mat, "face", lambda co: (co.x, (co - Vector((0.0, L.CREASE["y"], L.CREASE["z"]))).dot(Vector((0.0, math.cos(LEAN), math.sin(LEAN))))))]
    back = c["back"]
    lid = quads("cover", [([(-ta, y + 2.8, high), (ta, y + 2.8, high), (ta, back, high), (-ta, back, high)], (0, 0, 1))], mat)
    parts.append(printed(lid, mat, "top", lambda co: (co.x, co.y)))
    (fy, fz), (g0, g1), low = c["flap"]
    lean = lambda h: back + (fy - back) * (high - h) / (high - fz)  # noqa: E731
    at = lambda x, h: (x, lean(h), h)  # noqa: E731
    flap = [([at(-ta, fz), at(ta, fz), at(ta, high), at(-ta, high)], (0, 1, 0.3))]
    flap += [([at(a, low + 1.5), at(b, low + 1.5), at(b, fz), at(a, fz)], (0, 1, 0.3)) for a, b in ((-ta + 3.0, g0), (g1, ta - 3.0))]
    parts.append(printed(quads("cover", flap, mat), mat, "top", lambda co: (co.x, 200.0 + (co.z - 45.0) * 0.4)))
    b, solid_ = L.BADGE, m["print"]
    (x0, x1), (s0, s1) = b["x"], b["s"]
    rings = [[(x, *L.face(s, h)) for x, s in rect(x0, x1, s0, s1)] for h in (sink, b["out"])]
    plate = tint(solid("badge", rings, solid_), solid_, "silver")
    way = Vector((0.0, math.cos(LEAN), math.sin(LEAN)))
    foot = Vector((x0, *L.face(s0)))
    parts.append(printed(plate, solid_, "badge", lambda co: (co.x - x0, (co - foot).dot(way)), lambda c_, n, kind: n.dot(OUT) > 0.9))
    return parts


# ---- The panel ---------------------------------------------------------------------------------------------------------------------

def scoop():
    """The finger's hollow in front of the well: along its edge, (x, s, how deep the well's front wall is cut away there)."""
    (x0, x1), low, s = L.SCOOP["x"], L.SCOOP["s"], L.WELL["s"][0]
    out = []
    for k in range(13):
        t = -math.cos(math.pi * k / 12)
        k_ = (1.0 - t * t) ** 0.6
        out.append((x0 + (x1 - x0) * (t + 1) / 2, s - (s - low) * k_, 6.4 * k_))
    return out


def panel(m):
    """The gold frame, the two plates sunk in it, and the cassette's well with its lip."""
    mat, p = m["print"], L.PANEL
    (x0, x1), (s0, s1), t, mid = p["x"], p["s"], p["line"], p["middle"]
    q = lambda corners, h=0.0: [on(x, s, h) for x, s in corners]  # noqa: E731
    bars = [(x0, x1, s0, s0 + t), (x0, x1, s1 - t, s1), (x0, x0 + t, s0 + t, s1 - t), (x1 - t, x1, s0 + t, s1 - t), (mid - t / 2, mid + t / 2, s0 + t, s1 - t)]
    parts = [on_panel(quads("frame", [(q(rect(*bar)), OFF) for bar in bars], mat), mat)]
    for a, b, h, tone in ((x0 + t, mid - t / 2, L.PLATE["keys"], "trough"), (mid + t / 2, x1 - t, L.PLATE["right"], "gap")):
        ring = rect(a, b, s0 + t, s1 - t)
        for i, way in enumerate((UP, Vector((-1.0, 0.0, 0.0)), -UP, Vector((1.0, 0.0, 0.0)))):      # the one at the back, a pixel high in the grid, is nearly the line's tone
            (u, v), (w, z) = ring[i], ring[(i + 1) % 4]
            parts.append(flat([([on(u, v, h), on(w, z, h), on(w, z), on(u, v)], way)], mat, tone + ("back" if i == 2 else "")))
    a, b = x0 + t, mid - t / 2
    parts.append(on_panel(quads("plate", [(q(rect(a, b, s0 + t, s1 - t), L.PLATE["keys"]), OFF)], mat), mat))
    h, (wx0, wx1), (ws0, ws1), floor = L.PLATE["right"], L.WELL["x"], L.WELL["s"], L.WELL["floor"]
    arc = scoop()
    hole = [(wx0, ws0)] + [(x, s) for x, s, _ in arc] + [(wx1, ws0), (wx1, ws1), (wx0, ws1)]
    outline = rect(mid + t / 2, x1 - t, s0 + t, s1 - t)
    piece = CutSheet()
    piece.cut([(outline, True), (hole, True)], lambda x, s: h)
    keep = lambda x, s: inside(outline, x, s) and not inside(hole, x, s)  # noqa: E731
    piece.fill(keep, lambda x, s: h, 11.0)
    parts.append(on_panel(piece.build("plate", keep, mat, on), mat))
    lip = [[on(x, s, h) for x, s, _ in arc], [on(x, ws0 + 0.2, h - d) for x, _, d in arc]]
    parts.append(tint(smoothed(wall("scoop", lip, mat, Vector((0.0, 0.6, 1.0))), 60.0), mat, "right"))
    front = [(wx0, 0.0)] + [(x, d) for x, _, d in arc] + [(wx1, 0.0)]
    parts.append(tint(wall("well", [[on(x, ws0 + 0.2, h - d) for x, d in front], [on(x, ws0 + 0.6, floor) for x, _ in front]], mat, UP), mat, "well"))
    deep0, deep1, deep = L.WELL["deep"]
    top, (ps0, ps1) = L.LIP[-1][1] - 0.4, L.WELL["plate"]
    faces = [(q(rect(wx0, wx1, ws0, ps0), floor), OFF, "well"), (q(rect(wx0 + 4.0, wx1 - 4.0, ps0, ps1), floor + 0.1), OFF, "metal"), (q(rect(wx0, wx1, ps0, deep0), floor), OFF, "dark"),
             (q(rect(wx0, wx1, deep0, deep1), deep), OFF, "dark"), (q(rect(wx0, wx1, L.LIP[-1][0], deep1), top), -OFF, "dark"),
             ([on(wx0, deep0, floor), on(wx1, deep0, floor), on(wx1, deep0, deep), on(wx0, deep0, deep)], UP, "dark")]
    x, r = L.WELL["hole"]
    faces.append(([on(x + r * math.cos(a), ps0 + 1.3 * r * math.sin(a), floor + 0.25) for a in (math.pi * k / 8 for k in range(9))], OFF, "dark"))
    for x, way in ((wx0, 1), (wx1, -1)):
        faces.append(([on(x, ws0, h), on(x, ws0, floor), on(x, deep0, floor), on(x, L.LIP[-1][0], floor), on(x, L.LIP[-1][0], top), on(x, ws1, h)], (way, 0, 0), "well"))
        faces.append(([on(x, deep0, deep), on(x, deep1, deep), on(x, deep1, top), on(x, deep0, top)], (way, 0, 0), "dark"))
    parts += [flat([(corners, way)], mat, tone) for corners, way, tone in faces]
    contacts = quads("pins", [([on(wx0, deep1, deep), on(wx1, deep1, deep), on(wx1, deep1, top), on(wx0, deep1, top)], -UP)], mat)
    parts.append(printed(contacts, mat, "pins", lambda co: (co.x, (co - Vector(on(0.0, 0.0))).dot(OFF))))
    slope = [[on(wx0, s, d), on(wx1, s, d)] for s, d in L.LIP] + [[on(wx0, L.LIP[-1][0] + 0.6, top), on(wx1, L.LIP[-1][0] + 0.6, top)]]
    parts.append(on_panel(smoothed(wall("lip", slope, mat, OFF), 25.0), mat))
    return parts


def standing(name, m, foot, top, high, low, x, s, h, sides):
    """A key on a plate: its foot and its top, (width, length up the panel); high in front, low behind; its origin at its foot's middle. Its top is printed where it stands,
    if it has words."""
    mat = m["gloss"]
    lean = L.KEYS["lean"] if name.startswith("key") else 0.0
    ring = lambda w, d, a, b, shift=0.0: [Vector((u, 0.0, 0.0)) + UP * (v + shift) + OFF * (a if v < 0 else b) for u, v in rect(-w / 2, w / 2, -d / 2, d / 2)]  # noqa: E731
    rings = [ring(*foot, -0.8, -0.8), ring(*foot, high - 0.9, low - 0.9), ring(*top, high, low, lean)]
    part = tint(solid(name, rings, mat), mat, sides)
    at = Vector(on(x, s, h))
    if name in L.BUTTONS:
        paint(part, mat, lambda co: _print_uv(co + at), lambda c, n, kind: n.dot(OFF) > 0.9)
    return part, at


def _print_uv(co):
    x0, x1, y0, y1 = L.VIEWS["panel"]
    x, s = in_panel(co)
    return ATLAS.uv("panel", x1 - x0, y1 - y0)(x - x0, y1 - s)


def keys(m):
    """The keypad's keys and the two buttons: the still ones where they stand, and those the clip presses."""
    fixed, moving, k = [], {}, L.KEYS
    names = {"1": "key_1", "=": "key_equals"}
    for legend, x, s in L.keys():
        part, at = standing(names.get(legend, "key"), m, k["foot"], k["top"], k["high"], k["high"], x, s, L.PLATE["keys"], "key")
        if legend in names:
            moving[names[legend]] = (part, at)
        else:
            part.data.transform(Matrix.Translation(at))
            fixed.append(part)
    for name, ((a, b), (c, d), (front, back)) in L.BUTTONS.items():
        h = L.PLATE["right"]
        size = (b - a, d - c)
        moving[name] = standing(name, m, (size[0] + 0.6, size[1] + 0.6), size, front - h, back - h, (a + b) / 2, (c + d) / 2, h, "button")
    return fixed, moving


# ---- The Videocade -----------------------------------------------------------------------------------------------------------------

def videocade(m):
    """The Videocade, its origin at its middle, lying as the panel slopes."""
    mat, (w, d, t) = m["print"], L.VIDEOCADE["size"]
    ring = lambda grow, h: [Vector((x, 0.0, 0.0)) + UP * v + OFF * h for x, v in rect(-w / 2 + grow, w / 2 - grow, -d / 2 + grow, d / 2 - grow)]  # noqa: E731
    part = tint(solid("videocade", [ring(0.8, -t / 2), ring(0.0, -t / 2 + 0.8), ring(0.0, t / 2 - 0.8), ring(0.8, t / 2)], mat), mat, "shell")
    printed(part, mat, "cart", lambda co: (co.x, co.dot(UP)), lambda c, n, kind: n.dot(OFF) > 0.95)
    s = L.VIDEOCADE["seat"]
    return part, Vector(on(s[0], s[1], L.VIDEOCADE["rise"] + t / 2))


# ---- The controller ----------------------------------------------------------------------------------------------------------------

def held():
    """Where the controller lies: its own frame (u along it to the knob, v away from the trigger, its Bally side up) in the set."""
    x, y, turn = L.PAD
    return Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((-66.0, 0.0, L.GRIP["half"][0]))


def thick(u):
    """Half the grip's thickness, thinner in its head."""
    (a, b), (u0, u1) = L.GRIP["half"], L.GRIP["thin"]
    return a + (b - a) * smooth(max(0.0, min(1.0, (u - u0) / (u1 - u0))))


def grip(m):
    """The controller's body: its outline through a round-edged section, the knurled side printed."""
    mat, r = m["gloss"], L.GRIP["round"]
    outline = [(u, -v) for u, v in L.OUTLINE]
    outline = outline if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) > 0 else outline[::-1]
    steps = [math.pi / 2 * k / 4 for k in range(5)]
    section = [(r * 0.8 * (1 - math.cos(a)), r * (1 - math.sin(a))) for a in steps]
    rows = [[(u, v, thick(u) - down) for u, v in inset(outline, d)] for d, down in reversed(section)]
    under = [[(u, v, -thick(u) + down) for u, v in inset(outline, d)] for d, down in section]
    body = wall("grip", rows + under, mat, lambda p: Vector((p.x - 66.0, p.y + 2.0, 0.0)), closed=True)
    parts = [tint(smoothed(body, 38.0), mat, "padside")]
    plan = inset(outline, section[-1][0])
    for way in (1, -1):
        piece = CutSheet()
        piece.cut([(plan, True)], lambda u, v: way * thick(u))
        side = smoothed(piece.build("side", lambda u, v: inside(plan, u, v), mat, flip=way < 0), 30.0)
        parts.append(printed(side, mat, "grip", lambda co: (co.x, co.y)))
    return parts


def trigger(m):
    """The trigger under the head, its origin at its middle."""
    mat, w = m["gloss"], L.GRIP["trigger"]
    middle = Vector((87.0, -31.0, 0.0))
    outline = [(u - middle.x, -v - middle.y) for u, v in L.TRIGGER]
    ring = lambda d, h: [(u, v, h) for u, v in inset(outline[::-1], d)]  # noqa: E731
    part = tint(solid("trigger", [ring(0.8, -w), ring(0.0, -w + 1.0), ring(0.0, w - 1.0), ring(0.8, w)], mat), mat, "trigger")
    return part, middle


def knob(m):
    """The brown knob, fluted, its origin where it comes out of the grip."""
    mat, g, count = m["print"], L.GRIP, 40
    start = g["knob"][0][0]
    rows = []
    for u, r in g["knob"]:
        ridged = u > 137.0
        ring = [(r * (0.90 if ridged and k % 4 == 0 else 1.0), 2 * math.pi * k / count) for k in range(count)]
        rows.append([(u - start, q * math.cos(a), q * math.sin(a)) for q, a in ring])
    body = tint(smoothed(wall("knob", rows, mat, lambda p: Vector((0.0, p.y, p.z)), closed=True), 25.0), mat, "knob")
    grooves = lambda c, n, kind: c.x > 6.0 and math.hypot(c.y, c.z) < 8.45 and n.x < 0.5  # noqa: E731
    paint(body, mat, ATLAS.swatch("knobdark"), grooves)
    neck = [(-3.0, 8.0 * math.cos(2 * math.pi * k / count), 8.0 * math.sin(2 * math.pi * k / count)) for k in range(count)]
    parts = [body, tint(wall("neck", [neck, rows[0]], mat, lambda p: Vector((0.0, p.y, p.z)), closed=True), mat, "knobdark"), flat([(rows[-1], (1, 0, 0))], mat, "knob")]
    return join(parts, "knob"), Vector((start, -g["axis"], 0.0))


def lead(m):
    """The controller's cord, from the relief in its foot round the console's left side to the first socket in its back."""
    mat, frame = m["print"], held()
    cord = lambda o: tint(o, mat, "cord")  # noqa: E731
    ribs = [(1.6, 4.4), (1.4, 4.4), (0.8, 3.5), (2.4, 4.2), (0.8, 3.4), (2.4, 4.0), (0.8, 3.2), (2.4, 3.8), (0.8, 3.0), (2.4, 3.5), (0.0, 2.7)]
    relief, end = plugs.ribbed("relief", -0.4, ribs, None)
    parts, start, out = plugs.place([(cord, relief)], end, mat, frame @ Vector((0.0, -L.GRIP["relief"], 0.0)), frame.to_3x3() @ Vector((-1.0, 0.0, 0.0)))
    socket = (L.PORTS[0], L.TRAY["y"][1] + 5.5, 15.5)
    plug, plug_end, way = plugs.place(*plugs.dsub(cord, cord, 11.0), mat, socket, (0.0, 1.0, 0.0))
    path = [start - out, start + out * 7.0 + Vector((0.0, 0.0, -2.0)), *[Vector(p) for p in L.CORDS], plug_end + way * 9.0 + Vector((0.0, 0.0, -2.0)), plug_end]
    turned = Matrix.Rotation(math.radians(-90.0), 4, "X")   # tube() twists where a path runs along y, as this one does beside the console: it's made with that upright
    run = tube("cord", [turned @ Vector(p) for p in curve(path, 7)], L.CORD, mat, 8)
    run.data.transform(turned.inverted())
    return [smoothed(p, 40.0) for p in parts + plug] + [cord(smoothed(run, 60.0))]


# ---- The light in it ---------------------------------------------------------------------------------------------------------------

PART_LIT = {"panel", "badge", "cart", "rim"}                # the prints that have their own colours take less of the light
# The least light and the most shade, where a dark line would break up in the grid.
LEAST = dict(gap=(0.8, 0.9), trough=(0.8, 0.9), gapback=(0.8, 0.95), troughback=(0.8, 0.95), frame=(0.0, 0.8), panel=(0.0, 0.9))


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one printed from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def region_at(mesh, polygon):
    """The region a face is printed from, or None."""
    corners = [mesh.uv_layers.active.data[i].uv for i in polygon.loop_indices]
    x, y = (sum(c[k] for c in corners) / len(corners) for k in (0, 1))
    x, y = x * L.ATLAS, (1 - y) * L.ATLAS
    return next((name for name, (a, b, w, h) in L.REGIONS.items() if a <= x <= a + w and b <= y <= b + h), None)


def lit(objects):
    """Bakes the way each part faces in the set (astrocade_layout.lit) over its shade; the clear cover keeps its print's own light."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            clear = mesh.materials[p.material_index].name == "smoke"
            part = region_at(mesh, p) in PART_LIT
            light, sky = LEAST.get(tone_at(mesh, p) or region_at(mesh, p), (0.0, 0.0))
            for i in p.loop_indices:
                v, open_ = max(light, L.lit(normals[i])), max(sky, layer.data[i].color[0])
                v = 1.0 if clear else open_ * (0.75 + 0.25 * v if part else v)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip --------------------------------------------------------------------------------------------------------------

TILT = 25.0          # degrees the Videocade leans, its front end up, as it slides in
AWAY = 74.0          # how far out of the slot it waits
OVER = 40.0          # and how much higher it appears


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def resting(tilt):
    """Where the Videocade's middle is while its back end is home and it leans by tilt degrees, against its seat: (up the panel, off it). Its front end just clears the
    well's front wall, its top the lip."""
    (_, d, t), (edge_s, edge_h) = L.VIDEOCADE["size"], L.LIP[-1]
    a = math.radians(tilt)
    s = L.WELL["s"][0] + 0.3 + d * math.cos(a) + 1.7 * (1 - tilt / TILT)
    h = edge_h - 0.8 - t / math.cos(a) - (s - edge_s) * math.tan(a)
    middle = s - d / 2 * math.cos(a) + t / 2 * math.sin(a), h + d / 2 * math.sin(a) + t / 2 * math.cos(a)
    return middle[0] - L.VIDEOCADE["seat"][1], middle[1] - (L.VIDEOCADE["rise"] + t / 2)


def videocade_at(f):
    if f < 8 or f >= 262:
        return Pose(scale=HIDDEN)
    tilt = TILT * (1 - smooth(phase(f, 48, 57))) if f < 150 else TILT * ease_out(phase(f, 229, 234))
    s, h = resting(tilt)
    out = AWAY * (1 - smooth(phase(f, 28, 46))) if f < 150 else AWAY * smooth(phase(f, 236, 251))
    a = math.radians(TILT)
    s, h = s - out * math.cos(a), h + out * math.sin(a)
    h += OVER * (1 - smooth(phase(f, 14, 28))) if f < 150 else OVER * ease_in(phase(f, 251, 262))
    scale = HIDDEN + (1 - HIDDEN) * back_out(phase(f, 8, 16)) if f < 150 else max(HIDDEN, 1 - ease_in(phase(f, 253, 262)))
    at = UP * s + OFF * h
    return Pose(at.x, at.y, at.z, pitch=-tilt, scale=scale)


def timeline(f):
    t = phase(f, 104, 218)
    k = math.sin(math.pi * t) ** 0.5 if 0.0 < t < 1.0 else 0.0
    a = math.radians(L.PAD[2])
    rock, sway = 7.0 * k * math.sin(2 * math.pi * 3.0 * t), 7.0 * k * math.sin(2 * math.pi * 2.0 * t + 0.5)
    twist = 55.0 * k * math.sin(2 * math.pi * 2.5 * t + 0.9)
    pull = held().to_3x3() @ Vector((0.0, 2.6, 0.0)) * max(tap(f, f0, 3) for f0 in (116, 134, 152, 176, 200))
    poses = {"videocade": videocade_at(f), "trigger": Pose(pull.x, pull.y, pull.z),
             "knob": Pose(spin=rock, pitch=twist * math.cos(a), roll=twist * math.sin(a) + sway)}
    for name, f0, down in (("reset", 72, 1.6), ("key_1", 84, 1.2), ("key_equals", 94, 1.2), ("eject", 226, 1.6)):
        push = -OFF * down * tap(f, f0)
        poses[name] = Pose(push.x, push.y, push.z)
    return poses


# ---- Main --------------------------------------------------------------------------------------------------------------------------

def see_through(mat):
    """The cover's opacity is its print's alpha; Blended is what the glTF exporter writes as alphaMode BLEND."""
    nodes = mat.node_tree.nodes
    mat.node_tree.links.new(nodes["Image Texture"].outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])
    mat.surface_render_method = "BLENDED"


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "astrocade_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))
    see_through(m["smoke"])

    fixed, parts = keys(m)
    clear = cover(m)
    solids = walnut(m) + base(m) + rim(m) + deck(m) + bin_(m) + panel(m) + fixed + [clear.pop()]
    pad = grip(m)
    for part in pad:
        part.data.transform(held())
    solids += pad + lead(m)
    for name, (part, at) in (("trigger", trigger(m)), ("knob", knob(m))):
        part.data.transform(held().to_3x3().to_4x4())
        parts[name] = (part, held() @ at)
    parts["videocade"] = videocade(m)
    for part, where in parts.values():
        part.location = where
    rest = [spec[0] for name, spec in parts.items() if name != "videocade"]
    shade(solids + rest, solids + rest, reach=26.0, strength=0.62, rays=56, ground=0.0)
    shade([parts["videocade"][0]] + clear, [], strength=0.0)
    lit(solids + rest + clear + [parts["videocade"][0]])
    finish("astrocade", join(solids + clear, "astrocade"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Bally Astrocade", shaded=True)


if __name__ == "__main__":
    main()
