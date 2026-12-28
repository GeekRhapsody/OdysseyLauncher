"""The console theme's Fairchild Channel F system model (godot/themes/console/models/systems/channelf.glb): the first model of 1976, its two hand
controllers lying in front of it on their cords.

Built in Blender from the real one's measurements (channelf_layout.py: its photographs' cameras solved with its shape). The walnut is three flat faces that
lean out to the foot; the black tub between them has its level rim, the slopes down its sides, the front deck with its well of keys, and the cartridge's bay,
a floor a little higher behind a guide wall. The lid is one piece: its top, its round nose, and the apron that leans down to the deck and is cut away over
the bay, where the ribbed door hangs. What is thinner than a pixel in the grid (the white lines, the door's and the controllers' ribs) is printed, so that
the mipmaps soften it.

Black plastic disappears on the launcher's dark grid, so the way each face turns to the light (channelf_layout.lit) and the shade in the hollows
(relief.shade) are baked into the vertex colours.

A node tree (card.finish()): the root holding the set; the set holding the Videocart (home in its slot, shrunk to nothing), the door (hinged along its top),
RESET and 1, the Press to Eject bar, and the nearer controller's knob. The console has no light, so there is none.

The `focused` clip (9 s, looping) plays a Videocart (a made-up game): it slides in under the lid, pushing the door up out of its way; RESET and 1 are
pressed; the knob is tilted, twisted, pulled up and pushed down, as the manual shows; then Press to Eject, and the Videocart slides back out.

Two materials (case, gloss) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/channelf_print.py artifacts/made-up-games <images>
    blender --background --python tools/console-models/channelf.py -- <images> godot/themes/console/models/systems/channelf.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import channelf_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import rect, wall  # noqa: E402
from mega_drive_cartridge import bevel, box, join, prism_x  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from props import tube  # noqa: E402
from relief import inside, shade  # noqa: E402

ROUGHNESS = dict(case=0.55, gloss=0.3)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def level(x0, x1, y0, y1, z):
    """A level rectangle's corners."""
    return [(x, y, z) for x, y in rect(x0, x1, y0, y1)]


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def from_above(obj, mat, faces=lambda c, n, kind: True):
    return printed(obj, mat, "deck", lambda co: (co.x, co.y), faces)


def sheet(outline, holes, height, mat, lines=()):
    """A level or sloping sheet over an outline, with holes in it, its edges along lines."""
    piece = CutSheet()
    piece.cut([(outline, True)] + [(hole, True) for hole in holes] + [(line, False) for line in lines], height)
    return piece.build("sheet", lambda u, v: inside(outline, u, v) and not any(inside(hole, u, v) for hole in holes), mat)


# ---- The tub ---------------------------------------------------------------------------------------------------------------------

def walnut(m):
    """The three walnut faces, the grain running along each, and the narrow black underside that takes them in to the base."""
    mat, f, r = m["case"], L.FOOT, L.RIM
    front = [(-f["half"], f["front"], f["z"]), (f["half"], f["front"], f["z"]), (r["half"], 0.0, r["z"]), (-r["half"], 0.0, r["z"])]
    parts = [printed(quads("walnut", [(front, (0, -1, 0.4))], mat), mat, "wood", lambda co: (co.x + f["half"] + 8.0, 1.5 + (co.z - f["z"]) * 1.06))]
    for way in (-1, 1):
        line = [(f["front"], f["z"]), (f["back"], f["z"]), (r["back"], L.KNEE["z"]), (L.KNEE["y"], L.KNEE["z"]), (0.0, r["z"])]
        face = [(way * L.side(z), y, z) for y, z in line]
        parts.append(printed(quads("walnut", [(face, (way, 0, 0.4))], mat), mat, "flank", lambda co: (co.y - f["front"], 1.5 + (co.z - f["z"]) * 1.09)))
    top, foot = L.BASE["top"], L.BASE["foot"]
    ring = lambda half, y0, y1, z: [(-half, y0, z), (half, y0, z), (half, y1, z), (-half, y1, z)]  # noqa: E731
    rows = [ring(f["half"], f["front"], f["back"], f["z"]), ring(*top, f["z"] - 0.6), ring(*foot, 0.0)]
    middle = Vector((0.0, 155.0, 40.0))
    parts.append(tint(wall("base", rows, mat, lambda p: p - middle, closed=True), mat, "base"))
    parts.append(printed(quads("under", [(rows[-1], (0, 0, -1))], mat), mat, "under", lambda co: (-co.x, co.y)))
    high = L.side(L.KNEE["z"])
    back = [(-f["half"], f["back"], f["z"]), (f["half"], f["back"], f["z"]), (high, r["back"], L.KNEE["z"]), (-high, r["back"], L.KNEE["z"])]
    parts.append(flat([(back, (0, 1, 0.2))], mat, "case"))
    return parts


def rim_line(d):
    """The tub's rim from its back left corner round the front to its back right, d in from its edge: (x, y)."""
    knee, back = L.side(L.KNEE["z"]) - d, L.RIM["back"]
    front = L.RIM["half"] - d * 1.1
    half = [(front, d), (knee, L.KNEE["y"]), (knee, back)]
    return [(-x, y) for x, y in reversed(half)] + half


def tub(m):
    """The rim, the slopes from it to the deck, and the border along the front."""
    mat, wide, parts = m["case"], L.RIM["wide"], []
    rows = []
    for d, down in ((0.0, 0.9), (0.9, 0.0), (wide - 0.8, 0.0), (wide, 0.8)):
        rows.append([(x, y, (L.rim(max(0.0, y - d)) if y < 80 else L.KNEE["z"]) - down) for x, y in rim_line(d)])
    parts.append(tint(smoothed(wall("rim", rows, mat, (0, -0.3, 1)), 40.0), mat, "rim"))
    lf, lb, rb, rf = L.WALL
    inner = {way: [(x, y, z) for x, y, z in rows[-1] if x * way > 0] for way in (-1, 1)}
    left, right = inner[-1][::-1], inner[1]                # each from the front
    deep = [(lb[0] - 4.8, 92.0, 82.0), (rb[0] + 1.0, 92.0, 82.0)]               # on behind the lid's apron
    for way, top, feet, tone in ((1, left, (lf, lb), "wall"), (-1, right, (rf, rb), "slope")):
        foot = [(x + 0.4 * way, y, (L.DECK if way > 0 else L.floor(y)) - 0.6) for x, y in feet] + [deep[way < 0]]
        row = top[:2] + [(top[1][0], 96.0, top[1][2])]
        parts.append(tint(wall("slope", [row, foot], mat, (way, 0, 0.6)), mat, tone))
    border = [left[0], right[0], (*rf, L.floor(rf[1])), (L.GUIDE["x"][0], rf[1], L.floor(rf[1])), (L.GUIDE["x"][0], lf[1], L.DECK), (*lf, L.DECK)]
    parts.append(from_above(quads("border", [(border[:2] + [border[2], border[5]], (0, 0, 1))], mat), mat))
    return parts


def deck_height(x, y):
    """The key side of the deck: level, then up a little to the lid's foot."""
    return L.DECK + max(0.0, y - L.PANEL[0][1])


def deck(m):
    """The deck on the keys' side with their well, the bay's floor with the bar's, the step between them and the guide wall on it."""
    mat, g, parts = m["case"], L.GUIDE, []
    lf, lb, rb, rf = L.WALL
    gx, parted = g["x"][0], L.PANEL[0][1]
    keys = [lf, (gx, rf[1]), (gx, lb[1]), lb]
    hole = rect(*L.WELL["x"], *L.WELL["y"])
    parts.append(from_above(sheet(keys, [hole], deck_height, mat, [[(-130.0, parted), (gx, parted)]]), mat))
    parts += well(hole, lambda u, v, h: (u, v, L.DECK + h), L.WELL["deep"], mat, "well", "well", tint=tint)
    (x0, x1), (y0, y1) = L.EJECT["x"], L.EJECT["y"]
    pit = rect(x0, x1, y0 + 1.2, y1)
    bay = [(gx, rf[1]), rf, rb, (gx, rb[1])]
    parts.append(from_above(sheet(bay, [pit], lambda x, y: L.floor(y), mat, [[(gx, 19.0), (140.0, 19.0)]]), mat))
    parts += well(pit, lambda u, v, h: (u, v, L.floor(v) + h), 5.0, mat, "bar", "bar", tint=tint)
    parts.append(flat([([(gx, y, L.DECK - 0.5) for y in (rf[1], rb[1])] + [(gx, y, L.floor(y)) for y in (rb[1], 19.0, rf[1])], (-1, 0, 0))], mat, "case"))
    (a, b), (back, top, foot), low = g["x"], g["y"], L.DECK - 1.0
    line = [(foot, low), (back + 6.0, low), (back + 6.0, g["z"]), (top, g["z"]), (foot, L.floor(foot) + 0.3)]
    guide = prism_x("guide", line, a, b, mat)
    bevel(guide, 0.9, segments=2)
    parts.append(tint(smoothed(guide, 40.0), mat, "case"))
    return parts


# ---- The lid ---------------------------------------------------------------------------------------------------------------------

def lid(m):
    """The lid: its top, the nose along its front, the apron down to the deck on the keys' side, cut away in a round corner over the bay."""
    mat, l_, half = m["gloss"], L.LID, L.LID["half"]
    (y0, y1), z = l_["y"], l_["z"]
    top = printed(quads("lid", [(level(-half, half, y0, y1, z), (0, 0, 1))], mat), mat, "lid", lambda co: (co.x, co.y))
    nose = smoothed(wall("nose", [[(x, y, h) for x in (-half, half)] for y, h in L.NOSE], mat, (0, -1, 0.6)), 60.0)
    parts = [top, tint(nose, mat, "lid")]
    (_, foot), (_, high), (a, b), r = l_["foot"], L.NOSE[-1], l_["side"], 9.0
    on = lambda x, h: (x, L.apron(h), h)  # noqa: E731
    arch = [on(b, foot), on(b, high - r)] + [on(b + r - r * math.cos(t), high - r + r * math.sin(t)) for t in (math.pi / 2 * k / 7 for k in range(1, 8))]
    corner = [on(a + 5.0 - 5.0 * math.sin(t), foot + 5.0 - 5.0 * math.cos(t)) for t in (math.pi / 2 * k / 4 for k in range(4, -1, -1))]
    parts.append(tint(quads("apron", [([on(-half, high)] + corner + arch, (0, -1, 0.5))], mat), mat, "apron"))
    parts.append(tint(smoothed(wall("arch", [arch, [(x, y + 11.0, h) for x, y, h in arch]], mat, (1, 0, -0.6)), 40.0), mat, "lid"))
    end = L.NOSE[-1]
    parts.append(flat([(level(b, half, end[0], 100.0, end[1]), (0, 0, -1))], mat, "well"))
    rim = L.side(L.KNEE["z"]) - L.RIM["wide"]
    for way in (-1, 1):                                     # the gap down its sides
        middle = way * (half + rim) / 2
        parts.append(flat([(level(middle - 1.7, middle + 1.7, y0 - 5.0, y1 + 2.0, z - 0.4), (0, 0, 1))], m["case"], "gap"))
        edge = [(way * half, y, h) for y, h in reversed(L.NOSE)] + [(way * half, y1, z), (way * half, y1, z - 1.6), (way * half, L.NOSE[-1][0] + 2.0, z - 5.0)]
        parts.append(flat([(edge, (way, 0, 0))], mat, "lid"))
    parts.append(flat([(level(-rim - 0.6, rim + 0.6, y1, L.RIM["back"], z), (0, 0, 1))], m["case"], "rim"))
    (x0, x1), (y0, y1) = L.STRIP["x"], L.STRIP["y"]         # so thin that its edge is drawn
    plate = quads("strip", [(level(x0, x1, y0, y1, z + ON), (0, 0, 1))], mat)
    parts.append(printed(plate, mat, "strip", lambda co: (co.x, co.y)))
    return parts


def slot(m):
    """The dark of the slot under the lid, behind the door, and the narrow faces beside it."""
    mat, d = m["case"], L.DOOR
    (x0, x1), (fy, fz), (ty, tz), deep = d["x"], d["foot"], d["top"], 186.0
    high, left, right = L.NOSE[-1][1], L.LID["side"][1], L.WALL[2][0] + 4.0
    step, bed = fy + 0.8, L.floor(77.0)                     # past the door's foot the floor is lower, for it to swing over
    parts = [flat([(level(x0, x1, fy - 0.5, step, bed), (0, 0, 1)),
                   (level(x0, x1, step, deep, bed - 2.0), (0, 0, 1)),
                   ([(x0, deep, bed - 2.0), (x1, deep, bed - 2.0), (x1, deep, high), (x0, deep, high)], (0, -1, 0)),
                   (level(x0, x1, ty, deep, high), (0, 0, -1)),
                   ([(x0, fy, bed - 2.0), (x0, deep, bed - 2.0), (x0, deep, high), (x0, ty, high)], (1, 0, 0)),
                   ([(x1, fy, bed - 2.0), (x1, deep, bed - 2.0), (x1, deep, high), (x1, ty, high)], (-1, 0, 0))], mat, "dark")]
    top = ty + (high - tz) * (ty - fy) / (tz - fz)
    parts.append(flat([(level(-L.LID["half"] - 3.0, x0, 70.5, 104.0, L.DECK - 0.5), (0, 0, 1)),
                       ([(-L.LID["half"] - 3.0, 99.0, 48.0), (left, 99.0, 48.0), (left, 99.0, high), (-L.LID["half"] - 3.0, 99.0, high)], (0, -1, 0))], mat, "well"))
    for a, b in ((left, x0), (x1, right)):
        parts.append(flat([([(a, fy, fz - 3.0), (b, fy, fz - 3.0), (b, fy, fz), (b, top, high), (a, top, high), (a, fy, fz)], (0, -1, 0.4))], mat, "well"))
    return parts


def door(m):
    """The door, its origin on its hinge along its top edge; the face looks out leaning back."""
    mat, d = m["case"], L.DOOR
    (x0, x1), (fy, fz), (ty, tz), g = d["x"], d["foot"], d["top"], 0.25
    long = math.dist((fy, fz), (ty, tz))
    along = Vector((0.0, fy - ty, fz - tz)) / long          # from the hinge down
    thick = Vector((0.0, -along.z, along.y)) * 1.4          # into the slot
    if thick.y < 0:
        thick = -thick
    ends = [along * 0.3, along * (long - 0.9)]
    face = [Vector((x, 0.0, 0.0)) + p for p in ends for x in (x0 + g, x1 - g)]
    face = [face[0], face[1], face[3], face[2]]
    behind = [p + thick for p in face]
    middle, sides = sum(face, Vector()) / 4, [(face[k], face[(k + 1) % 4], behind[(k + 1) % 4], behind[k]) for k in range(4)]
    plate = quads("door", [(face, -thick), (behind, thick)] + [(side, (side[0] + side[1]) / 2 - middle) for side in sides], mat)
    tint(plate, mat, "well")
    printed(plate, mat, "door", lambda co: (co.x, long - Vector((0.0, co.y, co.z)).length), lambda c, n, kind: n.dot(thick) < -0.9)
    return plate, Vector((0.0, ty, tz))


# ---- What moves on the deck ------------------------------------------------------------------------------------------------------

def key(m, k):
    """A key: a black block narrowing to its top, its coloured cap let into it; its origin in its well's floor."""
    mat, s = m["gloss"], L.KEYS
    (fx, fy), (tx, ty), low = s["foot"], s["top"], L.DECK - 3.5
    rows = []
    for t, d in ((0.0, 0.0), (0.93, 0.0), (1.0, 0.5)):
        hx, hy, r = fx + (tx - fx) * t - d, fy + (ty - fy) * t - d, 1.5
        z, corner = low + (s["z"] - low) * t, []
        for cx, cy, a0 in ((hx - r, r - hy, -90), (hx - r, hy - r, 0), (r - hx, hy - r, 90), (r - hx, r - hy, 180)):
            corner += [(cx + r * math.cos(math.radians(a0 + a)), cy + r * math.sin(math.radians(a0 + a)), z) for a in (0, 45, 90)]
        rows.append(corner)
    body = tint(smoothed(wall("key", rows, mat, lambda p: Vector((p.x, p.y, 0.2)), closed=True), 40.0), mat, "key")
    lid_ = tint(quads("key", [(rows[-1], (0, 0, 1))], mat), mat, "key")
    c, z = s["cap"] - 0.35, s["z"] + ON
    plan = [(c * u, c * v) for u, v in ((-1.0, -0.9), (-0.9, -1.0), (0.9, -1.0), (1.0, -0.9), (1.0, 0.9), (0.9, 1.0), (-0.9, 1.0), (-1.0, 0.9))]
    cap = printed(quads("cap", [([(x, y, z) for x, y in plan], (0, 0, 1))], mat), mat, "keys", lambda co: (co.x + (k - 2) * 13.4, co.y))
    part = join([body, lid_, cap], "key")
    part.data.transform(Matrix.Translation((0.0, 0.0, -low)))
    return part, Vector((s["x"][k], s["y"], low))


def eject(m):
    """The Press to Eject bar, flush with the bay's floor; its origin under its middle."""
    mat, e, over = m["case"], L.EJECT, 0.15                  # how far it covers its hole's edge, so that no gap breaks up in the grid
    (x0, x1), (y0, y1) = e["x"], e["y"]
    a, b = y0 + 1.2 - over, y1 + over
    line = [(a, 47.5), (b, 47.5), (b, L.floor(b) + over), (19.4, L.floor(19.4) + over), (a, L.floor(a) + over)]
    part = tint(prism_x("eject", line, x0 - over, x1 + over, mat), mat, "bar")
    from_above(part, mat, lambda c, n, kind: n.z > 0.5)
    at = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 47.5))
    part.data.transform(Matrix.Translation(-at))
    return part, at


def cartridge(m):
    """The Videocart, its origin under the middle of its front end: the body and the wider grip."""
    mat, c = m["case"], L.CART
    (body, grip), (long, thick) = c["half"], c["size"]
    parts = [box("cart", -body, body, c["grip"] - 1.0, long, 0.3, thick - 0.3, mat), box("cart", -grip, grip, 0.0, c["grip"], 0.0, thick, mat)]
    for part, r in zip(parts, (1.6, 2.6)):
        bevel(part, r, segments=3)
        tint(smoothed(part, 40.0), mat, "cart")
        printed(part, mat, "cart", lambda co: (co.x, co.y), lambda c_, n, kind: n.z > 0.95)
    printed(parts[1], mat, "end", lambda co: (co.x, co.z), lambda c_, n, kind: n.y < -0.95)
    return join(parts, "videocart"), Vector((c["middle"], c["front"], c["z"]))


# ---- The controllers, in their own frame -----------------------------------------------------------------------------------------

def stood(n):
    """Where a controller lies: its own frame in the set."""
    x, y, turn = L.PADS[n]
    return Matrix.Translation((*L.seen(x, y), 0.0)) @ Matrix.Rotation(math.radians(turn - 90.0 - L.YAW), 4, "Z")


def section(k):
    """The grip's section, anticlockwise from its right side seen from its cord's end, k of its full size: (across, up from its middle)."""
    quarter = L.SECTION
    half = [(x, y) for x, y in reversed(quarter)] + [(-x, y) for x, y in quarter[1:]]
    ring = half + [(-x, -y) for x, y in half[1:-1]]
    return [(x * k, y * k) for x, y in ring]


def square_ring(hx, hy):
    """A square with very round corners, as many points as the section has, at the same places round it."""
    ring = []
    for x, y in section(1.0):
        a = math.atan2(y / L.GRIP["half"][1], x / L.GRIP["half"][0])
        c, s = math.cos(a), math.sin(a)
        ring.append((hx * math.copysign(abs(c) ** 0.6, c), hy * math.copysign(abs(s) ** 0.6, s)))
    return ring


def grip(m):
    """A controller's body: two ribbed faces and glossy round sides, closed at the cord's end; at the other the sides stop short, and the body is drawn in to
    the collar round its bore."""
    mat, gloss, g = m["case"], m["gloss"], L.GRIP
    up = g["half"][1]
    end, (tip, cx, cy), r, (stop, neck) = g["length"], g["collar"], g["bore"], g["side"]
    at = lambda ring, y: [(x, y, up + z) for x, z in ring]  # noqa: E731
    cut = [(max(-neck, min(neck, x)), z) for x, z in section(1.0)]
    collar = square_ring(cx, cy)
    rows = [at(section(0.94), 0.0), at(section(1.0), 1.4), at(section(1.0), stop - 1.6), at(section(0.985), stop), at(cut, stop + 1.6), at(cut, end - 3.0),
            at([((x + u) / 2, (z + v) / 2) for (x, z), (u, v) in zip(cut, collar)], end + 1.0), at(collar, end + 4.0), at(collar, tip - 1.2),
            at(square_ring(cx - 1.0, cy - 1.0), tip)]
    centre = lambda p: Vector((p.x, 0.0, p.z - up))  # noqa: E731
    body = smoothed(wall("pad", rows, mat, centre, closed=True), 32.0)
    tint(body, mat, "pad")
    sides = lambda c, n, kind: 1.0 < c.y < stop - 0.5 and abs(c.x) > 20.6  # noqa: E731
    body.data.materials.append(gloss)
    paint(body, gloss, ATLAS.swatch("side"), sides)
    printed(body, mat, "grip", lambda co: (co.y, co.x), lambda c, n, kind: abs(n.z) > 0.98 and 1.0 < c.y < end - 3.5)
    ring = lambda q, y: [(q * math.cos(2 * math.pi * k / 28), y, up + q * math.sin(2 * math.pi * k / 28)) for k in range(28)]  # noqa: E731
    pairs = zip(rows[-1], rows[-1][1:] + rows[-1][:1])
    face = quads("collar", [([p, q, round_at(q, r, up, tip), round_at(p, r, up, tip)], (0, 1, 0)) for p, q in pairs], mat)
    bore = wall("bore", [ring(r, tip), ring(r - 0.6, tip - 9.0)], mat, lambda p: -centre(p), closed=True)
    parts = [body, tint(face, mat, "pad"), tint(smoothed(bore, 60.0), mat, "well")]
    return parts + [flat([(ring(r - 0.6, tip - 9.0), (0, 1, 0))], mat, "dark"), flat([(rows[0], (0, -1, 0))], mat, "pad")]


def round_at(p, r, up, y):
    """The point of the bore's edge on the way from its middle to p."""
    a = math.atan2(p[2] - up, p[0])
    return (r * math.cos(a), y, up + r * math.sin(a))


def triangle(count_side=6, count_corner=5):
    """The knob's outline: a triangle with round corners and sides that bow out, one corner up: (across, up from its middle)."""
    (c, r), bow, out = L.KNOB["corner"], L.KNOB["bulge"], []
    for k in range(3):
        a = 90.0 + 120.0 * k
        middle = Vector((c * math.cos(math.radians(a)), c * math.sin(math.radians(a))))
        out += [middle + Vector((math.cos(t), math.sin(t))) * r for t in (math.radians(a - 60.0 + 120.0 * j / count_corner) for j in range(count_corner + 1))]
        b = math.radians(a + 60.0)
        n, along = Vector((math.cos(b), math.sin(b))), Vector((-math.sin(b), math.cos(b)))
        half = c * math.sin(math.radians(60.0))
        for j in range(1, count_side):
            t = 2.0 * j / count_side - 1.0
            out.append(n * (c * 0.5 + r + bow * (1 - t * t)) + along * half * t)
    return out


def knob(m, letter):
    """A controller's knob: the neck flaring into the round-cornered triangle, its dome, and the disc sunk in it with its letter; its origin where it turns, in
    the bore."""
    mat, plan, rows = m["gloss"], triangle(), []
    for along, size, circle in L.PROFILE:
        ring = []
        for p in plan:
            r = p.length * size if circle < 1.0 else size
            r = r * (1 - circle) + circle * min(r, size * 22.0 if circle < 1.0 else size)
            ring.append((p.normalized().x * r, along, p.normalized().y * r))
        rows.append(ring)
    lip = rows[-1]
    rows.append([(x * 0.97, L.PROFILE[-1][0] - 1.6, z * 0.97) for x, _, z in lip])
    body = smoothed(wall("knob", rows, mat, lambda p: Vector((p.x, (p.y + 4.0) * 0.8, p.z)), closed=True), 50.0)
    tint(body, mat, "knob")
    face = printed(quads("disc", [(rows[-1], (0, 1, 0))], mat), mat, "disc_" + letter, lambda co: (-co.x, co.z))
    part = join([body, face], "knob")
    turn = L.GRIP["collar"][0] - 6.0                        # the knob tilts about a point inside the bore
    part.data.transform(Matrix.Translation((0.0, L.KNOB["rim"] - turn, 0.0)))
    return part, Vector((0.0, turn, L.GRIP["half"][1]))


def lead(m, n):
    """A controller's cord, from the relief at its end round the console's left side into its back."""
    mat, cord, frame = m["case"], lambda o: tint(o, m["case"], "cord"), stood(n)
    ribs = [(0.4, 4.6), (2.6, 4.4), (4.2, 3.6), (2.6, 3.1), (0.0, 2.4)]
    relief, end = plugs.ribbed("relief", -0.4, ribs, None)
    parts, start, out = plugs.place([(cord, relief)], end, mat, frame @ Vector((0.0, 0.0, L.GRIP["half"][1] - 5.0)), frame.to_3x3() @ Vector((0.0, -1.0, 0.0)))
    x, z = L.EXIT[n]
    y = L.FOOT["back"] + (L.RIM["back"] - L.FOOT["back"]) * (z - L.FOOT["z"]) / (L.KNEE["z"] - L.FOOT["z"])
    path = [start - out * 1.0, start + out * 6.0 + Vector((0.0, 0.0, -3.0)), *[Vector((*L.seen(a, b), c)) for a, b, c in L.CORDS[n]], *[Vector(p) for p in L.ALONG[n]],
            Vector((x - 6.0, y + 14.0, z - 8.0)), Vector((x, y + 5.0, z)), Vector((x, y - 2.0, z))]
    return [smoothed(p, 40.0) for p in parts] + [cord(smoothed(tube("cord", curve(path, 7), L.CORD, mat, 8), 60.0))]


# ---- The light in it -------------------------------------------------------------------------------------------------------------

LEAST = dict(base=(0.62, 0.0), gap=(0.9, 0.9))              # the least light and the most shade, where a dark line would break up in the grid
GLOW = {"cart", "dark", "well"}             # the tones light is baked into only in part, as it is into the prints on the keys, the discs and the Videocart


def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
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
    """Bakes the way each part faces in the set (channelf_layout.lit) over its shade: all of it into the plastic and the wood, less into the prints that
    have their own colours."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            tone = tone_at(mesh, p)
            light, sky = LEAST.get(tone, (0.0, 0.0))
            part = tone in GLOW or region_at(mesh, p) in {"keys", "disc_l", "disc_r", "cart", "end"}
            for i in p.loop_indices:
                v, open_ = max(light, L.lit(normals[i])), max(sky, layer.data[i].color[0])
                v = open_ * (0.62 + 0.38 * v if part else v)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

OUT = 114.0          # how far in front of its seat the Videocart waits
OVER = 34.0          # how far up it appears


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def pulled(f):
    """How far out of its seat the Videocart is."""
    return OUT * (1 - smooth(phase(f, 28, 46))) if f < 60 else OUT * smooth(phase(f, 226, 242))


def cartridge_at(f):
    if f < 8 or f >= 256:
        return Pose(scale=HIDDEN)
    if f < 60:
        return Pose(y=-pulled(f), z=OVER * (1 - ease_in(phase(f, 17, 27))), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 8, 16)))
    return Pose(y=-pulled(f), z=OVER * ease_out(phase(f, 243, 252)), scale=max(HIDDEN, 1 - ease_in(phase(f, 247, 256))))


def opened(f):
    """The door's angle: as far as the Videocart's back end has pushed it, first at the door's foot, then at the Videocart's own top."""
    (fy, fz), (ty, tz) = L.DOOR["foot"], L.DOOR["top"]
    lean, long = math.atan2(ty - fy, tz - fz), math.dist((ty, tz), (fy, fz))
    top = L.CART["z"] + L.CART["size"][1]
    past = L.CART["front"] + L.CART["size"][0] - pulled(f) + 0.8 - ty          # how far past the hinge its back end is
    if not 17 <= f < 252 or past <= fy - ty:
        return 0.0
    turned = math.asin(past / long) if past < 0 else math.atan2(past, tz - top)
    return math.degrees(lean + min(turned, math.acos((tz - top - 0.6) / long)))


def timeline(f):
    t = phase(f, 82, 210)
    k = math.sin(math.pi * t) ** 0.5 if 0.0 < t < 1.0 else 0.0
    tilt, sway = 11.0 * k * math.sin(2 * math.pi * 3.0 * t), 8.0 * k * math.sin(2 * math.pi * 2.0 * t)
    twist = 24.0 * k * math.sin(2 * math.pi * 2.0 * t + 0.6)
    push = -4.0 * tap(f, 118, 3) + 3.5 * tap(f, 150, 3) - 4.0 * tap(f, 188, 3)
    frame = stood(1).to_3x3()
    way = frame @ Vector((0.0, push, 0.0))
    return {"videocart": cartridge_at(f), "door": Pose(pitch=opened(f)), "reset": Pose(z=-2.6 * tap(f, 54)), "one": Pose(z=-2.6 * tap(f, 66)),
            "eject": Pose(z=-2.4 * tap(f, 219, 4)), "knob": Pose(x=way.x, y=way.y, z=way.z, spin=tilt, pitch=twist, roll=sway)}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "channelf_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    everything = walnut(m) + tub(m) + deck(m) + lid(m) + slot(m)
    for k in (2, 3, 4):
        part, at = key(m, k)
        part.data.transform(Matrix.Translation(at))
        everything.append(part)
    knobs = [knob(m, letter) for letter in "rl"]
    for n in range(2):
        still = grip(m)
        if n == 0:
            knobs[0][0].data.transform(Matrix.Translation(knobs[0][1]))
            still.append(knobs[0][0])
        for part in still:
            part.data.transform(stood(n))
        everything += still + lead(m, n)

    parts = {"videocart": cartridge(m), "door": door(m), "reset": key(m, 0), "one": key(m, 1), "eject": eject(m)}
    part, at = knobs[1]
    part.data.transform(stood(1).to_3x3().to_4x4())
    parts["knob"] = (part, stood(1) @ at)
    for part, where in parts.values():
        part.location = where
    resting = [spec[0] for name, spec in parts.items() if name != "videocart"]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.60, rays=56, ground=0.0)
    shade([parts["videocart"][0]], [], strength=0.0)
    lit(everything + resting + [parts["videocart"][0]])
    finish("channelf", join(everything, "channelf"), parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Channel F", shaded=True)


if __name__ == "__main__":
    main()
