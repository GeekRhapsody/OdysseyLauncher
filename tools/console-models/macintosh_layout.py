"""The Macintosh card's measurements, shared by macintosh_print.py (its printing and the glass's still),
macintosh_screens.py (what the screen shows), macintosh_video.py (the video) and macintosh.py (which builds the card).
Plain Python: Blender's Python imports it too.

The original Macintosh (model M0001, 1984: the 128K, "Macintosh" alone on its back's badge) with the keyboard and the mouse
that came with it (M0110, without a numeric keypad, and M0100). Millimetres: x from the middle (left to right), y back from
the front face's foot, z up from the case's foot (it stands on feet FEET high).

Measured from photographs, their cameras and the machine's own measurements solved together: front, left side and back of a
512K (the same case; Mac512k-front, -side and -rear on Wikimedia Commons, CC BY-SA 4.0) and the whole set from above on both
sides (Apple Museum (Prague) Macintosh 128K (1984), 1 and 2, CC0), 0.6 to 1.3 pixels off in the middle; scaled by its 9.6
inches across, which puts its keys 19.05 mm apart, as they are. The keyboard also from the Computer History Museum's and
the Cappellaro collection's, the mouse from a close photograph from behind (CC BY 2.0). With its feet it comes to 343 mm
high (Apple's 13.6 inches are 345).

The head leans back LEAN, its front face, its top and its foot square to each other: face() gives a point u across the front
face from its middle, v up it and w out of it. The keyboard's deck() has its own frame: x across, s up the slope from the
deck's front edge, h off it; its y counts from the keyboard's front edge, as the mouse's from its middle.

One texture (ATLAS square, REGIONS, and SWATCHES for plain colours); the glass has its own, the video's first frame
(SCREEN_PX: a pixel to each of the Macintosh's 512 x 342, with the black round them).

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
import os
import re

U = 19.05

# ---- The Macintosh ---------------------------------------------------------------------------------------------------
FEET = 6.5
WIDTH, BACK = 243.8, 271.7
LEAN = math.atan(0.11)
FACE_Z = 70.0                                    # where v is 0 on the front face, at y = 0

FACE = dict(half=115.5, v=(-4.4, 253.2), r=2.5)                  # the flat of the front face
RIM = dict(v=(-19.4, 268.7), w=-5.3, r=8.5)                      # the outer edge its wide chamfer slopes back to
SEAM = -18.6                                                     # w: where the front moulding meets the back one
SEAM_SIDE = [(54.0, 64.0), (56.6, 0.0)]                          # its way on down the sides, (y, z)
CHIN = [(35.7, 0.0), (37.2, 37.5), (36.3, 42.6), (33.4, 46.2), (29.0, 47.9)]           # up to the head's foot
TAIL = [(247.9, 312.9), (BACK, 269.5)]                           # the top's end, and the foot of the slope behind it
OPENING = dict(half=100.0, v=(85.2, 237.4), r=2.6)               # the screen's frame, at the face
MASK = dict(half=(95.0, 72.0), v=162.0, w=-15.0, r=14.0, barrel=(0.027, 0.055), bulge=5.0)     # the tube's edge
# The drive's slot with the finger notch at its right end: its sloping rim at the face, the opening inside it, and that
# deeper down, (u, v) round from the lower left.
SLOT_RIM = [(-8.0, 35.0), (57.6, 35.0), (57.6, 29.0), (99.6, 29.0), (99.6, 52.0), (57.6, 52.0), (57.6, 46.2), (-8.0, 46.2)]
SLOT = [(1.2, 38.6), (65.0, 38.6), (65.0, 33.0), (92.4, 33.0), (92.4, 48.8), (65.0, 48.8), (65.0, 43.3), (1.2, 43.3)]
SLOT_IN = [(1.2, 38.6), (65.0, 38.6), (65.0, 35.4), (92.4, 35.4), (92.4, 44.2), (65.0, 44.2), (65.0, 43.3), (1.2, 43.3)]
SLOT_DEEP = (-4.6, -12.0, -17.4)
PINHOLE = (96.0, 35.4, 0.95)
BADGE = (-100.0, -84.2, 12.2, 28.0)                              # the rainbow apple's plate, (u0, u1, v0, v1)
HANDLE = dict(half=(48.4, 52.0), y=154.0, z=269.9, under=(130.0, 299.0))     # half its floor and its top; the grip's back
RIBS = dict(x=(64.0, 108.0), t=(30.0, 194.0), step=3.5, frame=(60.0, 113.0, 26.0, 198.0))      # on the top, t back along it
VENTS = dict(y=(71.0, 261.0), z=(12.7, 17.2, 21.8, 26.3, 30.8), wide=1.7)
BACK_VENTS = dict(x=(62.0, 108.0), z=(279.0, 283.8, 288.6, 293.4, 298.2, 303.0), wide=1.9)
SUN = (-101.3, -89.1, 15.7, 27.8)                                # moulded in the chin over the brightness wheel, (x0, x1, z0, z1)
JACK_PLATE = (57.4, 102.1, 10.1, 31.9)                           # the keyboard's jack in its sunk plate
JACK = (84.3, 96.3, 16.0, 30.1)

# ---- The keyboard ----------------------------------------------------------------------------------------------------
KEYBOARD = dict(half=168.2, depth=146.0, foot=5.0, seam=18.0, edge=(26.0, 53.0), r=9.0,   # its chamfer's foot, front and back
                deck=162.8, front=16.9, long=117.3, high=30.8, slope=0.2, at=(-40.0, -4.0))   # at: its back edge's middle
WELL = dict(front=9.6, gap=0.9, deep=7.0)
EMBLEM = (-7.25 * U - 0.5, 14.6, WELL["front"] + U - 2.6)        # the apple moulded under Shift: its left, its size, its top (s)
# Each row from the back: where it starts in units from the keys' left, its keys, how far off the deck its keys' tops' front
# and back edges are.
ROWS = [
    (0.0, [("~`", 1.0), ("!1", 1.0), ("@2", 1.0), ("#3", 1.0), ("$4", 1.0), ("%5", 1.0), ("^6", 1.0), ("&7", 1.0), ("*8", 1.0),
           ("(9", 1.0), (")0", 1.0), ("_-", 1.0), ("+=", 1.0), ("Backspace", 1.5)], (9.6, 12.4)),
    (0.0, [("Tab", 1.5)] + [(c, 1.0) for c in "QWERTYUIOP"] + [("{[", 1.0), ("}]", 1.0), ("|\\", 1.0)], (8.2, 10.2)),
    (0.0, [("Caps Lock", 1.75)] + [(c, 1.0) for c in "ASDFGHJKL"] + [(":;", 1.0), ("\"'", 1.0), ("Return", 1.75)], (7.8, 8.7)),
    (0.0, [("Shift", 2.25)] + [(c, 1.0) for c in "ZXCVBNM"] + [("<,", 1.0), (">.", 1.0), ("?/", 1.0), ("Shift", 2.25)],
     (8.4, 8.6)),
    (1.0, [("Option", 1.0), ("⌘", 1.5), ("", 7.5), ("Enter", 1.5), ("Option", 1.0)], (9.4, 9.2)),
]
KEY = dict(inset=3.4, front=4.6, back=1.1, dish=0.8)             # its top in from its unit's sides, front and back

# ---- The mouse and the floppy ----------------------------------------------------------------------------------------
MOUSE = dict(half=30.6, long=93.0, foot=2.5, seam=9.6, rim=(24.6, 34.1), rim_half=29.4,          # its walls' tops, back and front
             deck=dict(half=23.5, back=-30.5, z=(32.0, 38.6)), button=(18.2, 13.5, 35.3), emblem=(-18.0, -14.5, 10.0),
             at=(168.0, -62.0, -5.0))                             # its middle, and its turn
FLOPPY = dict(width=90.0, long=94.0, thick=3.3, shutter=(46.0, 30.0), wait=72.0, eject=38.0)

# The launcher's lights redden what faces the viewer and cool what faces left: `front`, `under` and `inner` are the case's
# colour with that taken back, `deck` what faces up.
COLOURS = dict(case="#CEC9A6", front="#D4D6A1", deck="#C9C498", under="#C6D3B8", inner="#D6D09A", key="#8E8866", floppy="#2F3A50", shutter="#A9ABAE", cord="#6F6656", dark="#14130F",
               well="#2B2820", button="#8C8468", plate="#CFCAB6", grey="#8D897B", label="#E9E5D8", black="#1B1B1B", metal="#A3A29B",
               ink="#2A2823", glass="#20262A")

# ---- The texture -----------------------------------------------------------------------------------------------------
ATLAS = 2048
FACE_BOX = (-WIDTH / 2, WIDTH / 2, -20.0, 269.0)                 # what each region shows, (across from, to, up from, to)
SIDE_BOX = (0.0, BACK, 0.0, 337.0)
TOP_BOX = (-WIDTH / 2, WIDTH / 2, 0.0, 222.0)
BACK_BOX = (-WIDTH / 2, WIDTH / 2, 0.0, 315.0)
CHIN_BOX = (-WIDTH / 2, WIDTH / 2, 0.0, 40.0)
KEYS_BOX = (-170.0, 170.0, -5.0, 123.0)
REGIONS = dict(face=(4, 4, 830, 982), side=(842, 4, 700, 870), back=(1550, 4, 490, 632), chin=(842, 882, 700, 116),
               keys=(4, 1004, 1360, 512), top=(1372, 1004, 586, 534), mouse=(1550, 644, 224, 340), floppy=(1782, 644, 256, 268),
               edge=(1780, 920, 80, 72))
SWATCHES = {name: (28 + 44 * (k % 16), 1552 + 44 * (k // 16)) for k, name in enumerate(COLOURS)}

# ---- The screen ------------------------------------------------------------------------------------------------------
MAC_PX = (512, 342)
SCREEN_PX = (536, 404)                                           # what the video's frames show: the glass, with the picture
GLASS_MM = (190.0, 144.0)                                        # in its middle

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 300                   # 10 s
BLINK = 15                     # the question mark's frames on, then off
FLOPPY_IN = (8, 15, 20, 36)    # appears; waits; slides in until
HAPPY, WELCOME, GAME = 44, 74, 106
PLAY = (112, 226)              # the mouse is moved between these
CLICKS = (128, 148, 170, 190, 212)
EJECT = (236, 246, 258, 268)   # the drive pushes it out; it waits; it's taken away until
ASKS = 240                     # the question mark's back


def face(u, v, w=0.0):
    """The front face's (u, v, w) as (x, y, z)."""
    s, c = math.sin(LEAN), math.cos(LEAN)
    return u, v * s - w * c, FACE_Z + v * c + w * s


def deck(s, h):
    """The keyboard's deck: (y, z) at s up it and h off it."""
    k, c, n = KEYBOARD, math.cos(KEYBOARD["slope"]), math.sin(KEYBOARD["slope"])
    return k["front"] + s * c - h * n, k["high"] + s * n + h * c


def keys():
    """Every key: (legend, x0, x1, s, front, back): its unit's sides, its row's front edge up the deck, how far off the deck its
    top's front and back edges are."""
    out = []
    for r, (start, row, (front, back)) in enumerate(ROWS):
        x, s = (start - 7.25) * U, WELL["front"] + (4 - r) * U
        for legend, wide in row:
            out.append((legend, x, x + wide * U, s, front, back))
            x += wide * U
    return out


def mouse_at(f):
    """How far the hand has moved the mouse at a frame, (x, y), clear of the keyboard: the ship on the screen follows it."""
    a, b = PLAY
    if not a < f < b:
        return 0.0, 0.0
    t = (f - a) / (b - a)
    k = min(1.0, 5 * t, 5 * (1 - t))
    return k * (5.0 + 10.0 * math.sin(2 * math.pi * 1.5 * t)), k * 9.0 * math.sin(2 * math.pi * 2.5 * t + 0.6)


HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """The back's badge's traced word's loops, [(x, down)], from macintosh_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "macintosh_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])
