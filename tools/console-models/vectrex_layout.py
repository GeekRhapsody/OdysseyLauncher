"""The Vectrex's measurements, shared by vectrex_print.py (which draws its printing, its tube's still and the pictures of its video),
vectrex_video.py (which draws the video) and vectrex.py (which builds it). Plain Python: Blender's Python imports it too.

Milton Bradley's Vectrex (model 3000-GI - EURO, by its name plate), its controller resting on the edge of its bay, as in one of the photographs.
Millimetres: x from its middle (left to right), y back from the front edge of the hood's underside, z up from the table. Measured from
six photographs on Wikimedia Commons, all public domain, whose cameras were solved together (the middle point of each misses by 0.7 to 2.1
pixels of 1,920): the Bibliothèque nationale de France's of an MB one (Collection Charles Cros, btv1b55009930f: its front, right side, back and
underside) and Evan-Amos's of a GCE one (GCE-Vectrex-Bare-FL and BR, the same mouldings). The scale is the 362 mm (14.25 inches) the Museum of the
Moving Image gives for its height; the hood then comes out 246 mm wide and the case 285 to 289 deep, for the museum's 248 and 292.

The case is two halves, moulded to leave their moulds: both narrow away from the SEAM round their middle, at the sides, the top and the
underside. Over the front half lies the hood, a slab a few millimetres proud of it, open at the front, its tail running on over the back half to a
rounded end; behind the back half the housing of the tube's neck, narrowing and falling to the back, under a hand hold right across. The front half
stands on two legs, and the bay between them is where the controller docks.
"""

import math
import os
import re

from retro_pc_layout import phase, smooth

HEIGHT, SEAM = 362.0, 129.7


def between(a, b):
    """The line through two (at, value) points."""
    return lambda t: a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])


# ---- The case ------------------------------------------------------------------------------------------------------------------------
# Side views, (y, z), each corner with the round of its edge.
FRONT = [((24.5, 14.9), 13.0), ((SEAM, 9.0), 0.0), ((SEAM, HEIGHT), 0.0), ((25.0, 355.9), 11.0)]
REAR = [((SEAM, 9.0), 0.0), ((195.8, 13.3), 14.0), ((198.0, 357.8), 14.0), ((SEAM, HEIGHT), 0.0)]
HOOD = [((0.0, 96.6), 1.2), ((SEAM, 89.6), 0.0), ((SEAM, 339.5), 0.0), ((21.4, 334.1), 1.2)]
TAIL = [((SEAM, 89.6), 0.0), ((160.0, 91.5), 10.0), ((160.6, 338.6), 10.0), ((SEAM, 339.5), 0.0)]
HOUSING = [((176.0, 12.0), 0.0), ((283.2, 16.1), 14.0), ((285.4, 288.8), 14.0), ((176.0, 320.4), 0.0)]
SOFT = 2.0                                                  # the round of the cases' other edges


def front_half(y, z):
    """Half the front half's width: it narrows forwards from the seam, and a little downwards."""
    return between((SEAM, 118.3 + (z - 9.0) * 0.0037), (24.5, 111.5 + (z - 9.0) * 0.0043))(y)


def rear_half(y, z):
    return between((SEAM, 118.3 + (z - 9.0) * 0.0037), (197.0, 115.0 + (z - 9.0) * 0.0037))(y)


def hood_half(y, z):
    return between((SEAM, 123.0), (10.0, 115.2))(y)


def tail_half(y, z):
    return between((SEAM, 123.0), (160.0, 121.2))(y)


def housing_half(y, z):
    return between((198.0, 100.3), (285.0, 76.6))(y)


# The hood's face leans back; so does the frame at the bottom of its recess, a flat rim round the mask, which slopes to the tube.
face = between((96.6, 0.0), (334.1, 21.4))                  # the face's y at height z
frame = between((107.1, 42.2), (309.9, 59.9))               # the frame's
LEAN = math.atan2(17.7, 202.8)                              # how far the frame leans back
RECESS = dict(front=(-106.2, 106.2, 105.0, 325.2), back=(-80.0, 80.0, 107.1, 309.9), r=(10.0, 8.0))      # x0, x1, z0, z1, as the front shows them

# The picture's sheet, all the `video` material's: the frame's rim, the mask's slopes and the tube behind it. (u, v): across from the middle, and
# up the frame from its foot; its depth is how far behind the frame it is.
SCREEN = dict(half=79.4, z=(107.8, 309.2), rim=3.9, r=4.0)
CENTRE = 98.7                                               # the tube's middle, up from the sheet's foot (z 206.5)
TUBE_R = 343.0                                              # the round of its face, from how the mask's edge falls back round it
TUBE_DEEP, LIP = 1.4, 2.2                                   # how far behind the frame its middle is; how far the mask stands before it


def tube_deep(u, v):
    return TUBE_DEEP + (u * u + (v - CENTRE) ** 2) / (2 * TUBE_R)


def opening(n=7):
    """The mask's opening, the tube's own barrel shape: (u, v) points anticlockwise from the right side's foot."""
    side, top = (67.6, 71.4), (190.2, 194.7)                # the right side's x at the corners and the middle; the top's v
    low = (6.8, 2.7)                                        # and the foot's v
    out = []
    bow = lambda a, t: a[1] - (a[1] - a[0]) * t * t         # noqa: E731
    for k in range(n):
        t = -0.84 + 1.68 * k / (n - 1)
        out.append((bow(side, t), CENTRE + 94.0 * t))
    a, b, c = out[-1], (66.9, 190.0), (54.0, bow(top, 0.8))
    corner = [tuple(p * (1 - t) ** 2 + q * 2 * t * (1 - t) + r * t * t for p, q, r in zip(a, b, c)) for t in (0.25, 0.5, 0.75)]
    upper = [(54.0 * (1 - 2 * k / n), bow(top, 0.8 * (1 - 2 * k / n))) for k in range(n + 1)]
    out += corner + upper + [(-u, v) for u, v in reversed(corner)] + [(-u, v) for u, v in reversed(out[:n])]
    d = (-out[0][0], out[0][1])
    e, f = (-66.9, 7.0), (-54.0, bow(low, 0.8))
    foot = [tuple(p * (1 - t) ** 2 + q * 2 * t * (1 - t) + r * t * t for p, q, r in zip(d, e, f)) for t in (0.25, 0.5, 0.75)]
    lower = [(-54.0 * (1 - 2 * k / n), bow(low, 0.8 * (1 - 2 * k / n))) for k in range(n + 1)]
    return out + foot + lower + [(-u, v) for u, v in reversed(foot)]


STRIP = (-106.0, 106.0, 335.4, 345.0)                       # the sunk strip across the lid's front: x0, x1, z0, z1
STRIP_AT = dict(z=340.3, vectrex=(0.9, 37.6), mb=(-89.4, 0.95), dots=((-82.0, -21.5), (22.0, 84.0)), pitch=3.92, r=0.45)

# ---- The bay, the slot, the back -----------------------------------------------------------------------------------------------------
BAY = dict(half=100.4, top=91.0, back=66.9, r=6.0)
SLOTS = dict(x=-79.9, pitch=5.66, w=2.0, n=12)              # the bay's vents, their first's middle; each row's in vectrex_print
PORTS = dict(x=(70.2, 16.5), z=51.0)                        # the first player's and the second's
RESET = dict(at=(16.5, 26.9), r=7.2, high=7.0)
VOLUME = dict(at=(43.4, 26.9), r=8.2, high=9.0)
FEET = dict(front=(91.3, 73.0), rear=(70.0, 249.8), r=9.0, high=12.0)
SLOT = dict(outer=(91.5, 177.6, 34.0, 69.5), hole=(96.8, 172.2, 38.6, 64.4), r=4.0, proud=2.2, deep=30.0)       # y0, y1, z0, z1
HOLD = dict(half=99.5, z=(313.0, 339.6), r=12.5, deep=34.0)                                                     # the hand hold
ARCH = (-62.0, 10.0, 30.0, 262.0)                           # the mains lead's way in, under the housing's back: x0, x1, its top, its y
CART = dict(wide=71.5, thick=21.5, out=46.0, into=28.0, step=3.0, y=133.4, z=49.7, travel=110.0, seam=46.6, r=3.0)          # stepped in where it goes in

# ---- The controller ------------------------------------------------------------------------------------------------------------------
# Its own frame: x from its middle, y back from its middle, z up from its underside. From Evan-Amos's two photographs of a GCE one and the
# Bibliothèque's of an MB one, solved together; its length is a mean of two: 194 mm where it's docked in the bay's front, and 200 where it lies
# before the solved console.
PAD = dict(half=97.7, deep=74.0, high=27.6, r=4.0, x=-1.2, front=-18.6, tip=14.9)       # where its front edge lies on the table; its back's on the bay's
PLATE = (-90.5, 90.5, -23.2, 29.3)                          # its sunk plate
PLATE_Z = 26.4
NOTCH = dict(x=6.9, half=9.4, y=17.6)                       # the cord's, in its back edge
STICK = dict(at=(-48.4, 2.5), ring=16.4, dish=10.5, high=24.0, tilt=16.0)
BUTTONS = dict(x=[-5.4, 19.6, 44.3, 69.0], y=2.5, r=7.6, collar=8.5, high=3.0, press=1.8)
RINGS = dict(stick=(18.8, 16.8), button=(10.8, 8.9), bar=1.05)                           # the white rings' outer and inner radius; the bar's half width
CORD = dict(wire=1.8, coil=5.4, pitch=4.2, a=(-13.0, 55.6, 57.6), b=(-78.0, 55.6, 57.6))     # the coil's ends, in the bay behind the controller

# ---- The prints ----------------------------------------------------------------------------------------------------------------------
# How much of its colour black plastic shows where it faces n (one of the set's own directions), over the launcher's own lights, which draw no
# shadows.
LAMPS = (((-0.2, -0.45, 0.87), 0.66, 2.0), ((0.75, -0.55, 0.36), 0.27, 2.0), ((0.0, 0.75, 0.66), 0.28, 2.0), ((-0.9, 0.0, 0.44), 0.26, 2.0))
AMBIENT = 0.21


def lit(n):
    total = AMBIENT + 0.07 * max(0.0, -n[1]) + 1.1 * n[1] * abs(n[0]) ** 3               # the back half's sides catch more than the front half's
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / math.sqrt(sum(p * p for p in lamp))) ** sharp
    return min(1.0, max(0.1, total))


def cast(n):
    """The tint that takes the launcher's lights' own colours back out of dark plastic: warm from below on what faces forwards, blue from above."""
    ahead, up, down = max(0.0, -n[1]), max(0.0, n[2]), max(0.0, -n[2])
    return 1.0 - 0.15 * ahead * (1.0 - 0.6 * up) - 0.08 * up - 0.55 * down, 1.0 - 0.13 * up, 1.0 - 0.30 * up - 0.47 * ahead * (1.0 - up)


# The bay's back wall and the slot's wall that faces forwards (well) are yellower than they show, against the blue light that falls on them.
COLOURS = dict(case="#616265", low="#56575A", joint="#46474A", recess="#48494C", strip="#444548", bay="#3B3C34", well="#4A4B40", rail="#38393B", hold="#2A2B2D", dark="#0C0C0D", rubber="#2C2D2E", pad="#4C4D50", plate="#2A2B2D",
               gloss="#2C2D30", metal="#94959A", plug="#303134", cord="#2F3033", cart="#3A3C40", frame="#404144", label="#A9ABAF", lines="#DADBDD",
               white="#DDDEE0", red="#E0403A", blue="#4AA4E8", orange="#F08A24", ink="#1A1A1C", black="#101012", moulded="#3F4043", panel="#5A5B5E", words="#4A4B4E", paper="#D8D8D4", board="#1F6A66",
               mask="#24251E", rim="#3B3C30")                # the last two, the picture's, yellower than they show: it isn't tinted as the case is

ATLAS = 2048
MARGIN = 14                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(back=(-119.0, 119.0, 8.0, 322.0), plate=PLATE, strip=(-114.0, 114.0, 334.0, 345.4), bay=(-101.0, 101.0, 8.0, 91.4), slot=(96.0, 173.0, 38.0, 65.0),
             label=(-31.0, 31.0, 0.0, 38.0), grip=(0.0, 12.0, 0.0, 21.5))               # each region's millimetres: x0, x1, y0, y1
REGIONS = dict(back=(18, 18, 952, 1256), plate=(1002, 18, 1028, 298), strip=(1002, 350, 1028, 52), bay=(1002, 436, 1028, 424), slot=(1002, 894, 462, 162),
               label=(1498, 894, 532, 326), grip=(1002, 1090, 96, 172))
SWATCHES = {name: (1022 + 44 * (k % 22), 1310 + 44 * (k // 22)) for k, name in enumerate(COLOURS)}

# The picture, in the sheet's proportions, even sides for H.264: the video's frames and the still. About a texel a pixel on the details screen at
# 1080p, and minified as little as can be in the grid, where the launcher draws a card's video without mipmaps.
VIDEO_PX = (256, 324)
SHEET = (2 * SCREEN["half"], SCREEN["z"][1] - SCREEN["z"][0])                           # its size in millimetres: the pictures' (x, y down)


def outlines(name):
    """A word's outlines from vectrex_lettering.svg: closed lines of (x, y down) points, in millimetres from its middle."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectrex_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [loop for loop in loops if len(loop) > 2]


YAW, PITCH = -27.0, 11.0                                    # the card's three-quarter view

# ---- The focused clip, in frames at FPS ------------------------------------------------------------------------------
FPS = 30
LENGTH = 240                 # 8 s
CART_SHOW = (12, 17)         # the cartridge grows in out to the right of its slot
CART_IN = (18, 36)           # it slides in, and nudges as it seats
CART_OUT = (196, 214)        # it slides out
CART_GONE = (214, 220)       # and shrinks away
OVERLAY_IN = (46, 60)        # the overlay slides down into place over the power-on screen
ON = 64                      # the tube flickers on (FLICKER) behind it, and the game starts
FLICKER = (0.6, 0.0, 0.35)   # how lit the tube is on the first frames after it comes on
PLAY = (67, 168)             # the game: the joystick rocks, the ship following it
SHOTS = (84, 101, 134)       # button 1 pressed: a bolt each, as the ship turns at an end of its weave, meeting a rock
SHIELDS = (118, 151)         # button 4 pressed: the ship's shield
PRESS = 5                    # frames a button takes to go down and come up
OFF = (162, 168)             # the picture fades, and the tube's off from 168
OVERLAY_OUT = (176, 190)     # the overlay slides up and out
LOGO = (224, 236)            # the cartridge out, the tube flickers on to the power-on screen, its rays rising


def stick(f):
    """The joystick's lean at frame f, in degrees (roll: its top to the right; pitch: towards the player), rocking
    while the game plays. The ship moves as it rolls."""
    if not PLAY[0] <= f < PLAY[1]:
        return 0.0, 0.0
    t = (f - PLAY[0]) / FPS
    tilt = STICK["tilt"] * smooth(phase(f, PLAY[0], PLAY[0] + 7)) * (1 - smooth(phase(f, PLAY[1] - 7, PLAY[1])))
    return tilt * math.sin(2 * math.pi * 0.9 * t), 0.5 * tilt * math.sin(2 * math.pi * 1.7 * t)


def pressed(f, f0):
    """How far down a button pressed at f0 is at frame f, 0 to 1."""
    return math.sin(math.pi * phase(f, f0, f0 + PRESS)) if f0 <= f < f0 + PRESS else 0.0
