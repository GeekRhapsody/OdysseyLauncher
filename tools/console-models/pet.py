"""The console theme's Commodore PET system model (godot/themes/console/models/systems/pet.glb): the PET 2001, the first
model, its keyboard, cassette deck and monitor in one case.

Built in Blender (pet_layout.py has the measurements, from a museum's figures and photographs): the case is its side
outline extruded across its width on a black plinth set in under it, the black band printed on its leaning face; the
monitor's hood a frustum on a grey neck, its front sunk round the tube, whose faces are curved screens; on the deck, in
its own frame, the cassette deck's housing with the door's well cut into it, its five piano keys and its door, and the
keyboard's and the numeric pad's keys standing in their dark plates. The printing is two textures drawn by pet_print.py
(the band, the keys' tops, the cassette deck, the cassette; the screens).

A node tree (card.finish()): the root holding the set; the set holding the screens (each shrunk to nothing until it's
shown), the keys the clip types (L, O, A, D, R, U, N and RETURN), PLAY and STOP/EJECT, and the door (turned to the
deck's slope, hinged along its front edge), the door holding the cassette (shrunk to nothing until it comes).

The `focused` clip (10 s, looping): STOP/EJECT tilts the door open, a cassette (a made-up game) comes down into it and
the door shuts; LOAD is typed key by key and RETURN; PRESS PLAY ON TAPE #1; PLAY goes down and stays down through OK,
SEARCHING, FOUND and LOADING to READY.; RUN and RETURN, and the game plays in the PET's quarter-block graphics; STOP
lets PLAY up; then STOP/EJECT opens the door again, the cassette rises out and goes, and the screen starts afresh.

Four materials (case, keys, glass, dark) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/pet_print.py artifacts/made-up-games artifacts/pet
    blender -b --factory-startup --python tools/console-models/pet.py -- artifacts/pet godot/themes/console/models/systems/pet.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pet_layout as L  # noqa: E402
from amiga import curved, paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, phase, smooth  # noqa: E402
from devices import showing_poses, tap  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, prism_x  # noqa: E402

TILT_YAW = -24.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 14.0    # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.55, keys=0.45, glass=0.25, dark=0.6)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
MEDIA = Atlas(L.ATLAS, L.MEDIA_REGIONS)
SLOPE = L.slope()
NORMAL = Vector(L.deck_point(0.0, 0.0, 1.0)) - Vector(L.deck_point(0.0, 0.0, 0.0))      # off the deck
OUT = Vector(L.face_point(0.0, 0.0, 1.0)) - Vector(L.face_point(0.0, 0.0, 0.0))         # out of the hood's front
SCREENS = L.SCREENS


def deck_frame(co):
    """A point's (x, s, h) in the deck's frame."""
    y0, z0 = L.DECK_FOOT
    c, k = math.cos(SLOPE), math.sin(SLOPE)
    return co.x, (co.y - y0) * c + (co.z - z0) * k, -(co.y - y0) * k + (co.z - z0) * c


def on_deck(name, outline, h0, h1, mat, outline1=None):
    """A solid from an (x, s) outline on the deck, from h0 off it to h1 (its outline there outline1)."""
    return solid(name, [[L.deck_point(x, s, h0) for x, s in outline],
                        [L.deck_point(x, s, h1) for x, s in (outline1 or outline)]], mat)


def rect(x0, x1, s0, s1, inset=0.0):
    return [(x0 + inset, s0 + inset), (x1 - inset, s0 + inset), (x1 - inset, s1 - inset), (x0 + inset, s1 - inset)]


def on_top(h):
    """Keeps the faces facing off the deck at h or above."""
    return lambda c, n, kind: n.dot(NORMAL) > 0.9 and deck_frame(c)[2] > h - 0.3


# ---- The case and the hood -------------------------------------------------------------------------------------------

def case(m):
    """The case on its plinth, the band printed on its leaning face, and the neck under the hood."""
    body = prism_x("pet", L.PROFILE, -L.HALF, L.HALF, m["case"])
    bevel(body, 3.0, segments=2, angle=30)
    coloured(body, m["case"], ATLAS, "case")
    (y0, z0), (y1, z1) = L.BAND
    length = math.hypot(y1 - y0, z1 - z0)
    band = ATLAS.uv("band", L.WIDTH, length)
    paint(body, m["case"], lambda co: band(co.x + L.HALF, (z1 - co.z) / (z1 - z0) * length),
          lambda c, n, kind: n.y < -0.9 and z0 + 0.5 < c.z < z1 - 0.5 and abs(c.x) < L.HALF - 1.0)
    i = L.PLINTH["inset"]
    plinth = coloured(box("plinth", -L.HALF + i, L.HALF - i, i, L.DEPTH - i, 0.0, L.PLINTH["z"] + 1.0, m["dark"]),
                      m["dark"], ATLAS, "plinth")
    nx0, nx1, ny0, ny1 = L.NECK["rect"]
    neck = coloured(box("neck", nx0, nx1, ny0, ny1, *L.NECK["z"], m["case"]), m["case"], ATLAS, "neck")
    return [body, plinth, neck]


def hood(m):
    """The monitor's hood, its front sunk round the tube."""
    (yf0, yf1), yb, z0 = L.HOOD["front"], L.HOOD["back"], L.HOOD["z0"]
    (wf, wb), (zf, zb) = L.HOOD["width"], L.HOOD["top"]
    front = [(-wf / 2, yf0, z0), (wf / 2, yf0, z0), (wf / 2, yf1, zf), (-wf / 2, yf1, zf)]
    back = [(-wb / 2, yb, z0), (wb / 2, yb, z0), (wb / 2, yb, zb), (-wb / 2, yb, zb)]
    part = solid("hood", [front, back], m["case"])
    bevel(part, 6.0, segments=3, angle=30)
    b, depth, h = L.RECESS["border"], L.RECESS["depth"], L.face_height()
    ring = [(-wf / 2 + b, b), (wf / 2 - b, b), (wf / 2 - b, h - b), (-wf / 2 + b, h - b)]
    boolean(part, solid("recess", [[L.face_point(u, v, w) for u, v in ring] for w in (6.0, -depth)], m["case"]))
    coloured(part, m["case"], ATLAS, "case")
    base = Vector(L.face_point(0.0, 0.0, 0.0))
    paint(part, m["dark"], ATLAS.swatch("dark"), lambda c, n, kind: (c - base).dot(OUT) < -1.0
          and abs(c.x) < wf / 2 - b + 0.5)
    return part


def screens(m):
    """The tube's faces, each its middle at its origin, leaning with the hood's front, the later a hair in front."""
    w, h = L.TUBE["size"]
    out = {}
    for k, name in enumerate(SCREENS):
        part = curved("screen_" + name, w, h, L.TUBE["bulge"], MEDIA.uv(name, 1.0, 1.0), m["glass"], 16, 12)
        part.data.transform(Matrix.Rotation(-L.hood_lean(), 4, "X"))
        where = Vector(L.face_point(0.0, L.TUBE["v"], L.TUBE["w"])) + OUT * 0.12 * (k + 1)
        out["screen_" + name] = (part, where)
    return out


# ---- The deck --------------------------------------------------------------------------------------------------------

def plates(m):
    x0, x1, s0, s1 = L.keys_span()
    gap = (L.PAD_X - (L.KEYS["x"] + 11 * L.U)) / 2
    parts = []
    for a, b in ((x0, L.PAD_X - gap), (L.PAD_X - 3.0, x1)):
        plate = on_deck("plate", rect(a, b, s0, s1), -1.0, L.KEYS["plate"], m["keys"])
        parts.append(coloured(plate, m["keys"], ATLAS, "plate"))
    return parts


SPAN = L.keys_span()
KEYS_UV = ATLAS.uv("keys", SPAN[1] - SPAN[0], SPAN[3] - SPAN[2])


def keys_uv(co):
    return KEYS_UV(co.x - SPAN[0], SPAN[3] - deck_frame(co)[1])


def key(legend, x0, x1, s0, s1, m):
    """A key standing on its plate, its cap's top printed; built in place on the deck."""
    top = (L.U - L.KEYS["cap"][1]) / 2
    plate, height = L.KEYS["plate"], L.KEYS["height"]
    part = on_deck("key_" + legend, rect(x0, x1, s0, s1, 0.8), plate - 0.5, plate + height, m["keys"],
                   rect(x0, x1, s0, s1, top))
    coloured(part, m["keys"], ATLAS, L.KEY_COLOURS.get(legend, "key"))
    paint(part, m["keys"], keys_uv, on_top(plate + height))
    return part


def housing(m):
    """The cassette deck's housing, the door's well cut into it, its top printed round the well."""
    (x0, x1), (s0, s1), h = L.CASSETTE_DECK["x"], L.CASSETTE_DECK["s"], L.CASSETTE_DECK["h"]
    part = on_deck("housing", rect(x0, x1, s0, s1), -2.0, h, m["dark"])
    bevel(part, 2.0, segments=2, angle=30)
    (dx0, dx1), (ds0, ds1) = L.DOOR["x"], L.DOOR["s"]
    boolean(part, on_deck("well", rect(dx0 - 1.0, dx1 + 1.0, ds0 - 1.0, ds1 + 1.0), h - L.DOOR["t"] - 2.0, h + 5.0,
                          m["dark"]))
    coloured(part, m["dark"], ATLAS, "dark")
    uv = ATLAS.uv("housing", x1 - x0, s1 - s0)
    paint(part, m["dark"], lambda co: uv(co.x - x0, s1 - deck_frame(co)[1]), on_top(h))
    return part


def piano(name, x0, x1, m):
    p0, p1 = L.PIANO["s"]
    h = L.CASSETTE_DECK["h"]
    part = on_deck("piano_" + name, rect(x0, x1, p0, p1), h - 4.0, h + L.PIANO["h"], m["dark"])
    bevel(part, 1.0, segments=1)
    return coloured(part, m["dark"], ATLAS, "piano")


def door(m):
    """The door in its own frame (x across, y up the deck's slope from its hinge, z off the deck), its top printed."""
    (x0, x1), (s0, s1), t = L.DOOR["x"], L.DOOR["s"], L.DOOR["t"]
    w, d = x1 - x0, s1 - s0
    part = box("door", -w / 2, w / 2, 0.0, d, 0.0, t, m["dark"])
    bevel(part, 1.5, segments=2)
    coloured(part, m["dark"], ATLAS, "piano")
    uv = ATLAS.uv("door", w, d)
    paint(part, m["dark"], lambda co: uv(co.x + w / 2, d - co.y), lambda c, n, kind: n.z > 0.9)
    return part


def cassette(m):
    """The cassette in the door's frame, its label up, its near end's middle at its origin."""
    w, d, t = L.CASSETTE["size"]
    part = box("cassette", -w / 2, w / 2, 0.0, d, 0.0, t, m["keys"])
    bevel(part, 1.0, segments=1)
    coloured(part, m["keys"], ATLAS, "cassette")
    uv = ATLAS.uv("cassette", w, d)
    paint(part, m["keys"], lambda co: uv(co.x + w / 2, d - co.y), lambda c, n, kind: n.z > 0.9)
    return part


# ---- The focused clip ------------------------------------------------------------------------------------------------

TYPING = dict(L=[66], O=[74], A=[82], D=[90], R=[194], U=[200], N=[206], RETURN=[100, 214])
SHOWN = [(67, "boot"), (75, "l"), (83, "lo"), (91, "loa"), (101, "load"), (120, "play"), (150, "search"),
         (186, "found"), (207, "ready"), (216, "run")]      # each screen until the frame given


def showing(f):
    if f < 0 or f >= 280:
        return "boot"
    for until, name in SHOWN:
        if f < until:
            return name
    return "game1" if ((f - 216) // 10) % 2 == 0 else "game2"


def door_pose(f):
    opening = smooth(phase(f, 12, 24)) - smooth(phase(f, 46, 58)) + smooth(phase(f, 264, 276)) - smooth(
        phase(f, 288, 298))
    return Pose(pitch=40.0 * opening)


def cassette_pose(f):
    above = 110.0
    if f < 20 or f >= 290:
        return Pose(y=above, scale=HIDDEN)
    if f < 28:
        return Pose(y=above, scale=max(HIDDEN, back_out(phase(f, 20, 28))))
    if f < 42:
        return Pose(y=above * (1 - ease_in(phase(f, 28, 42))))
    if f < 276:
        return Pose()
    return Pose(y=above * smooth(phase(f, 276, 286)), scale=max(HIDDEN, 1 - ease_in(phase(f, 284, 290))))


def pressed(depth):
    d = -NORMAL * depth
    return Pose(x=d.x, y=d.y, z=d.z)


def timeline(f):
    poses = showing_poses(SCREENS, showing, f)
    for legend, frames in TYPING.items():
        poses["key_" + legend] = pressed(4.0 * max(tap(f, f0, 2) for f0 in frames))
    poses["piano_play"] = pressed(4.0 * smooth(phase(f, 116, 119)) * (1 - smooth(phase(f, 221, 224))))
    poses["piano_stop"] = pressed(4.0 * max(tap(f, f0, 2) for f0 in (8, 219, 262)))
    poses["door"] = door_pose(f)
    poses["cassette"] = cassette_pose(f)
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    printed_image = bpy.data.images.load(os.path.join(images, "pet_print.png"))
    m = materials(dict(case="#FFFFFF", keys="#FFFFFF", glass="#FFFFFF", dark="#FFFFFF"), ROUGHNESS,
                  dict(case=printed_image, keys=printed_image, dark=printed_image,
                       glass=bpy.data.images.load(os.path.join(images, "pet_media.png"))))

    moving = {}
    fixed = case(m) + [hood(m), housing(m)] + plates(m)
    for legend, x0, x1, s0, s1 in L.key_rects():
        part = key(legend, x0, x1, s0, s1, m)
        if legend in L.TYPED and "key_" + legend not in moving and x0 < L.PAD_X:
            middle = Vector(L.deck_point((x0 + x1) / 2, (s0 + s1) / 2, 0.0))
            part.data.transform(Matrix.Translation(-middle))
            moving["key_" + legend] = (part, middle)
        else:
            fixed.append(part)
    for name, x0, x1 in L.piano_rects():
        part = piano(name, x0, x1, m)
        if name in ("play", "stop"):
            middle = Vector(L.deck_point((x0 + x1) / 2, L.PIANO["s"][0], 0.0))
            part.data.transform(Matrix.Translation(-middle))
            moving["piano_" + name] = (part, middle)
        else:
            fixed.append(part)
    whole = smoothed(join(fixed, "pet"), 30.0)
    for p in whole.data.polygons:
        p.use_smooth = p.area < 300.0               # the big flat faces flat: no streaks across the case

    (dx0, dx1), (ds0, _) = L.DOOR["x"], L.DOOR["s"]
    hinge = L.deck_point((dx0 + dx1) / 2, ds0, L.CASSETTE_DECK["h"] - L.DOOR["t"])
    the_door = door(m)
    the_door.rotation_mode = "QUATERNION"
    the_door.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), SLOPE)
    moving["door"] = (the_door, Vector(hinge))
    moving["cassette"] = (cassette(m), Vector((0.0, L.CASSETTE["s"], L.CASSETTE["h"])), "door")
    moving.update(screens(m))
    finish("pet", whole, moving, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "PET")


if __name__ == "__main__":
    main()
