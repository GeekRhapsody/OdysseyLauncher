"""The Pokémon mini's measurements, shared by pokemini_print.py (which draws its printing), pokemini_video.py (which draws
its screen through the clip) and pokemini.py (which builds it). Plain Python: Blender's Python imports it too.

The Pokémon mini (Nintendo, MIN-001, 2001) in Wooper Blue: by Nintendo's figures 58 mm wide, 74 high and 23 deep. The rest
is measured from photographs. digandrescue.com's of one on its back and one on its face lie on a mat ruled in
centimetres, which gives their cameras (to 0.4 of a pixel) and the scale; the three-quarter one on Wikimedia Commons
(Pokemon mini.png) is solved with them from 17 points on the face. Flattened to millimetres, the case comes out at
57.4 x 73.4 mm, a hundredth under Nintendo's, and is kept so. The top, the side and C are also from asahi-net's small
photographs (ua4s-njm's Hardware of POKeMON mini), and the inside from digandrescue's teardown.

Millimetres in handheld.py's frame: x from the middle (left to right, seen from the front; the infrared window, POWER
and the battery's screw are on it), z up from the lowest point, y back from the face.

Three textures: `shell` (SHELL square, with alpha: the clear front half), `case` (ATLAS square: everything solid) and
the screen's still, the `video` material's (VIDEO). A region is (x, y, width, height) in pixels.
"""

import math

# ---- The body ---------------------------------------------------------------------------------------------------------

WIDTH, HEIGHT, DEPTH = 57.4, 73.4, 23.0
SEAM = 8.0                        # the clear front half's depth
BACK = 21.4                       # the back, but for the battery's bulge, which reaches DEPTH
WALL = 14.2                       # where the back half's sides start to round over
WALL_CLEAR = 1.7                  # from the clear plastic's outside to what's inside

# Anticlockwise from the right side.
OUTLINE = [(28.7, 24.3), (28.8, 30.7), (28.4, 40.7), (28.0, 47.6), (27.3, 54.6), (26.3, 61.7), (25.0, 65.8), (22.7, 69.2),
           (19.0, 71.6), (14.1, 72.8), (7.0, 73.3), (0.0, 73.4), (-6.3, 73.2), (-11.9, 72.7), (-16.8, 71.7),
           (-20.3, 69.7), (-22.8, 67.0), (-24.3, 64.1), (-25.7, 58.3), (-26.9, 52.2), (-27.7, 46.2), (-28.3, 40.6),
           (-28.7, 35.0), (-28.8, 29.4), (-28.7, 24.1), (-28.2, 18.9), (-27.5, 15.7), (-26.0, 13.0), (-23.6, 11.0),
           (-20.1, 9.5), (-15.4, 8.2), (-10.2, 7.3), (-4.0, 6.5), (0.7, 5.8), (5.3, 5.0), (9.9, 3.5), (14.1, 1.8),
           (17.5, 0.5), (20.1, 0.0), (22.7, 0.4), (24.8, 1.9), (26.3, 4.5), (27.2, 8.6), (27.8, 13.8), (28.3, 19.0)]
EDGE = dict(front=(4.6, 4.8), back=(6.0, 7.2))     # how far in each edge rounds, and how deep: quarter ellipses

# ---- The face, (x, z) ------------------------------------------------------------------------------------------------

OVAL = dict(at=(0.0, 47.3), r=(20.8, 15.8), ring=1.9, proud=0.35)   # the black lens in its groove
WINDOW = dict(x=(-14.2, 14.1), z=(37.5, 56.7), bow=0.45, corner=0.9, sunk=1.3)
BADGE = (-5.8, 5.75, 58.35, 61.4)                    # Nintendo's frame: x0, x1, z0, z1
NAME = (-9.95, 9.95, 34.0, 36.75)                   # Pokémon mini's letters
DPAD = dict(at=(-13.6, 21.5), size=14.8, arm=5.1, height=2.3, disc=8.6, well=9.7)
POWER = dict(at=(0.0, 22.75), r=1.65, hole=2.4, ring=4.1, height=0.9)
RESET = dict(at=(0.0, 14.4), r=0.95, ring=3.5)
BUTTONS = dict(a=(18.95, 25.7), b=(9.25, 18.35), r=3.3, well=4.7, height=2.1)
TABS = dict(a=(150.0, 225.0, 315.0), b=(90.0, 0.0, 232.0))          # the three lugs that key each button, degrees
POSTS = [(-10.9, 68.2, 2.2), (11.1, 68.3, 2.2), (-21.9, 34.0, 2.6), (22.9, 34.7, 2.6), (-19.6, 12.8, 2.3),
         (20.5, 9.9, 2.4), (-19.4, 64.2, 1.9), (19.0, 64.3, 1.9)]
IR = dict(half=9.6, depth=5.4)                       # the infrared window in the top: half its width, from the seam

# C, a lobe over the right shoulder that runs down to a point: rows of (z, front edge, back edge), from its top.
C = dict(rows=[(69.0, 1.9, 13.6), (68.2, 1.4, 14.0), (65.0, 1.3, 13.9), (61.0, 1.6, 13.6), (57.5, 2.3, 13.0),
               (54.5, 3.5, 12.0), (52.3, 4.9, 10.7), (50.8, 6.4, 9.3), (50.2, 7.5, 8.2)], out=0.8, letter=58.4,
         dots=(67.6, 65.7, 63.8))

# ---- The back, (x, z), x as from the front ----------------------------------------------------------------------------

BAY = dict(x=(-16.9, 17.1), foot=61.8, floor=9.6, slot=18.6, deep=39.0)     # the cartridge's, open at the back and the top
SCOOP = dict(at=(0.0, 61.8), r=(9.6, 8.2), deep=2.4)
LATCH = dict(at=(-16.4, 58.7), size=(11.2, 5.7), knob=(-14.7, 7.0))
PLATE = (-16.0, 17.0, 35.8, 50.4)                    # the rating label
SPEAKER = [(3.2, 34.0), (0.2, 34.0), (-2.75, 34.0)]
DOOR = dict(box=(-24.4, 18.2, 15.6, 29.2), tab=(0.0, 13.7, 4.9))
SCREW = dict(at=(0.0, 13.7), r=3.3)
HOLES = [(21.0, 9.9, 2.0), (-20.2, 12.8, 2.0), (19.2, 64.6, 1.7), (-19.7, 64.7, 1.7)]
LUG = [(19.9, 6.6), (24.6, 6.7), (23.0, 4.8), (19.9, 3.2)]                  # the strap's hole
BEHIND_C = (43.0, 64.0, 1.5)                         # the back is narrower behind C: from this z up to this one, by this much
BULGE = dict(z=(18.6, 24.0, 34.0))                   # the battery's: its foot, its height, where it has died away

# ---- The cartridge, its foot's middle at its origin, its label to the back --------------------------------------------

CART = dict(width=33.2, body=31.6, height=33.0, cap=11.0, thick=(8.4, 6.6), foot=4.0, label=(30.2, 5.4, 21.4))
SEAT = (0.1, 14.6, HEIGHT - 0.7 - CART["height"])

# ---- Colours ----------------------------------------------------------------------------------------------------------

COLOURS = dict(clear="#C6D3DA", blue="#0A6AC6", key="#0962BE", lens="#0B0B0E", nub="#8F8C92", board="#CBD6CC",
               green="#2C7A5C", rubber="#78827F", lcd="#9CB794", ink="#18221C", cap="#C3CFCF", yellow="#FFCB1F")

# ---- The textures -----------------------------------------------------------------------------------------------------

PAD = 4
SHELL = 1024
FACE_BOX = (-30.5, 30.5, -1.0, 75.0)
SHELL_REGIONS = dict(front=(4, 4, 812, 1012))
ATLAS = 1024
OVAL_BOX = (-22.0, 22.0, 30.7, 64.5)
REGIONS = dict(oval=(4, 4, 480, 369), inside=(494, 4, 350, 436), back=(4, 383, 380, 473), plate=(4, 866, 380, 154),
               label=(394, 450, 360, 358), plain=(394, 818, 200, 199), dpad=(854, 4, 166, 166), a=(854, 180, 88, 88),
               b=(854, 278, 88, 88), c=(764, 450, 120, 200), screw=(854, 376, 70, 64))
SWATCH_NAMES = ("blue", "key", "black", "nub", "board", "green", "rubber", "silver", "gold", "cap", "dark", "rim",
                "white", "core")
SWATCHES = {n: (624 + 26 * (k % 7), 850 + 26 * (k // 7)) for k, n in enumerate(SWATCH_NAMES)}

LCD_PX = (96, 64)
PITCH = 0.262                     # a pixel of the LCD
SCALE = 4                         # video pixels to one of the LCD's
VIDEO = tuple(2 * round(d / PITCH * SCALE / 2) for d in (WINDOW["x"][1] - WINDOW["x"][0], WINDOW["z"][1] - WINDOW["z"][0]))

# ---- The focused clip's timing (frames at FPS), which the video follows frame for frame ----------------------------------

FPS = 30
LENGTH = 360                      # 12 s
CART_IN = (8, 18, 42, 53)         # it grows over the top showing its label, turns round, drops, is seated
POWER_ON = 62
BOOT = 66
START = 104                       # A, at the title
GAME = 110
SHAKE = (206, 234)                # the console shaken: its shock sensor sets off the bomb
BLAST = 224                       # the rocks go, and it rumbles
RUMBLE = 246
WARP = (262, 292)                 # C, and the ship jumps away
POWER_OFF = 300
CART_OUT = (312, 326, 338)

STEER = [(116, "up", 14), (140, "down", 26), (174, "up", 14), (250, "down", 5)]     # (frame, way, frames held)
FIRE = (122, 134, 150, 162, 176, 190)


def held(f, way):
    """How far the D-pad is pressed a way at frame f, 0 to 1."""
    return max([min(1.0, max(0.0, min(f - start, start + n - f) / 3)) for start, w, n in STEER if w == way])


def ship_y(f):
    """The ship's height on the LCD at frame f, in pixels from its middle, by the presses."""
    y = 0.0
    for g in range(GAME, min(f, WARP[1])):
        y += 1.05 * (held(g, "down") - held(g, "up"))
    return y


def smooth_loop(points, per=3):
    """A smooth closed curve through points: a Catmull-Rom spline, per points to a span."""
    out, n = [], len(points)
    for i in range(n):
        p = [points[(i + k) % n] for k in (-1, 0, 1, 2)]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p)))
    return out


def window_outline(grow=0.0, n=6):
    """The lens's clear window: its corners rounded, its four sides bowed out a little; grown by grow."""
    (x0, x1), (z0, z1), bow, r = WINDOW["x"], WINDOW["z"], WINDOW["bow"], WINDOW["corner"]
    cx, cz, hw, hh = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2 - bow + grow, (z1 - z0) / 2 - bow + grow
    arcs = []
    for sx, sz, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        turn = [math.radians(a0 + 90 * k / n) for k in range(n + 1)]
        arcs.append([(cx + sx * (hw - r) + r * math.cos(a), cz + sz * (hh - r) + r * math.sin(a)) for a in turn])
    out = []
    for arc, following, (nx, nz) in zip(arcs, arcs[1:] + arcs[:1], ((1, 0), (0, 1), (-1, 0), (0, -1))):
        out += arc
        (ax, az), (bx, bz) = arc[-1], following[0]
        for k in range(1, n):
            t = k / n
            b = 4 * bow * t * (1 - t)
            out.append((ax + (bx - ax) * t + nx * b, az + (bz - az) * t + nz * b))
    return out
