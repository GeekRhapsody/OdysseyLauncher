"""The Nintendo DS Lite's measurements, shared by ds_lite_print.py (which draws its printing), ds_lite.py (which builds it) and
ds_lite_screens.py (which draws what it plays). Plain Python: Blender's Python imports it too.

The white DS Lite (USG-001, 2006), open. Millimetres: x from its middle (left to right), y back from its front, z up, the
lower half's underside at BOTTOM. One adjustment solved the cameras of Evan-Amos's two photographs of an open one (Wikimedia Commons, public domain: a black
one, whose shell is the same) together with its two faces, to 0.6 pixels (medians) of 3200 and 2400; flattened onto each of its
faces, they gave every place below, and matched against each other at each height, how high each part stands. Its edges
are too round for its underside and its lid's back to show there: those are set by its closed thickness. It comes out at
the 133 mm Nintendo gives for its width without being told; its depth and closed thickness here are Nintendo's (73.9, 21.5). The
white's colours, its embossed lid, its stylus and its back are off seven more photographs there.

The lower half: a matt face in a glossy shell, the touch screen's frame standing 2.3 mm over it, sloping down to it. The upper
half is given flat, in its own frame: x, v out from the hinge's axis, w off its face towards the viewer; OPEN degrees up from flat,
its last stop, as both photographs show it (it has an earlier one, about 42). Its face is sunk in a rim, which takes the lower half's frame when it shuts. The hinge: a
barrel, the upper half's between the seams and the lower half's caps outside them, the right one with its two lights.

Two textures, ds_lite_print.png (REGIONS) and ds_lite_parts.png (PARTS), and the screens' (SCREENS: both in one picture, the
upper above the lower, as the card's video has them). A region is (x, y, width, height) in pixels.
"""

import math

from clamshell_layout import stacked

HALF, DEPTH = 66.5, 73.9
OPEN = 14.6
FACE, FRAME_UP, BOTTOM = 9.7, 2.3, -2.6         # the lower half's face, how far the touch screen's frame stands over it, its underside
CORNER = dict(front=5.2, back=5.0)
EDGE = dict(top=0.5, bottom=4.0, lip=0.9)       # the shell's edges, and its lip round the face
FACE_BACK = 65.0                                # where the face ends, in front of the barrel
FRAME = dict(half=34.74, y=(8.0, 61.84), r=1.6, foot=dict(side=3.0, front=5.6, back=1.6))
SCREEN = dict(half=31.4, y=(11.6, 58.56), down=0.8, r=0.5)      # the touch screen's pane, and how far it lies under its frame

HINGE = dict(y=69.3, z=13.0, r=4.75, seam=50.4, end=66.3, dome=5.6)
LID = dict(v=(5.3, 69.2), face=1.45, rim=3.1, back=-5.9, corner=5.2, round=5.4, wall=1.7, cove=2.6, tab=3.9)
LID_FRAME = dict(half=34.76, v=(9.3, 63.3), r=1.3)
LID_SCREEN = dict(half=31.73, v=(12.34, 59.99), down=0.55, r=0.5)
SPEAKERS = dict(x=50.93, v=35.43, dx=5.03, dv=2.52, r=0.62)
PADS = dict(x=48.4, v=(8.9, 63.0), size=3.7)    # the squares over its screws
LATCH = dict(v=(56.6, 65.4), out=0.9)           # the ribs inside its rim

DPAD = dict(at=(-52.15, 41.0), arm=9.25, half=3.1, well=0.4, up=2.1, dash=(5.4, 3.4, 0.62))
KEYS = {n: (51.0 + dx * 7.65, 43.7 + dy * 7.65) for n, dx, dy in (("a", 1, 0), ("b", 0, -1), ("x", 0, 1), ("y", -1, 0))}
KEY = dict(r=3.45, well=3.78, up=2.5, press=1.1)
SMALL = dict(start=(41.45, 19.0), select=(41.45, 11.3))
SMALL_KEY = dict(r=1.62, well=1.85, up=1.0)
WORDS = dict(start=(44.4, 19.25, 6.4), select=(44.4, 11.5, 7.85))      # each word's left end, its middle's height, its width

# ---- Its sides ------------------------------------------------------------------------------------------------------------------
VOLUME = dict(x=(-51.3, -39.8), z=(2.0, 5.0), knob=(-50.1, -44.3), words=((-51.2, 7.7), (-46.0, 7.7), (-40.6, 7.7)))
COVER = dict(x=(-31.9, 31.9), top=5.7)          # Slot-2's
PHONES = dict(x=(40.3, 51.0), z=(1.5, 4.5), ring=(48.8, 3.3, 2.3), mark=(45.4, 7.2))
POWER = dict(y=(42.7, 55.0), z=(2.4, 5.7), knob=(43.9, 52.3), word=(49.8, 7.2), travel=1.6)
SHOULDER = dict(y=64.1, z=5.6, seam=7.5)        # L and R, round the back corners
SLOT1 = dict(x=(-17.5, 17.5), z=(0.8, 5.8))
JACK = dict(x=(-30.0, -23.0), z=(1.6, 4.9))
STRAPS = (28.6, 35.0)                           # where a strap goes through

STYLUS = dict(y=30.7, z=0.95, length=87.5, r=2.4, tip=(0.75, 2.4), cone=11.5, head=11.0, end=66.75)
LIGHT_BARS = dict(charge=(57.0, 58.3), power=(59.6, 60.9), arc=(52.0, 121.0))   # x; degrees up round the barrel from behind
MIC = dict(x=(-0.25, 0.65), arc=(60.0, 100.0), word=(2.0, 6.6), up=(70.0, 94.0))                # degrees round it from the upper half's face

# ---- The light in it ------------------------------------------------------------------------------------------------------------
# White plastic burns out under the launcher's lights: it is a light grey, shaded by the way it faces on the card.
YAW, PITCH = -10.0, 40.0
LAMPS = (((-0.42, -0.30, 0.86), 0.56, 2.8), ((-0.25, -0.95, 0.10), 0.36, 1.2), ((0.95, -0.25, 0.15), 0.10, 1.2), ((0.0, 0.35, -0.94), 0.30, 1.0))
AMBIENT, LEVEL = 0.36, 0.765


def plastic(n):
    """How much of its colour white plastic shows where it faces n, one of the card's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
    return min(1.0, LEVEL * total)


def outside(x, y, half, low, high):
    """How far a point is outside a rectangle about x = 0, (across, before it, behind it)."""
    return max(0.0, abs(x) - half), max(0.0, low - y), max(0.0, y - high)


def face_z(x, y):
    """The lower half's face at (x, y): flat, rising to the touch screen's frame."""
    foot, edge = FRAME["foot"], 0.5
    a, b, c = outside(x, y, FRAME["half"] + edge, FRAME["y"][0] - edge, FRAME["y"][1] + edge)
    t = min(1.0, math.sqrt((a / foot["side"]) ** 2 + (b / foot["front"]) ** 2 + (c / foot["back"]) ** 2))
    return FACE + FRAME_UP * (1.0 - t * t * (3.0 - 2.0 * t))


# ---- The textures ---------------------------------------------------------------------------------------------------------------
ATLAS = 1024
LOWER_VIEW = (-66.5, 66.5, 0.0, 66.0)                       # x0, x1, y0, y1
UPPER_VIEW = (-66.5, 66.5, 3.4, 69.4)                       # x0, x1, v0, v1
FRONT_VIEW = (-66.5, 66.5, -2.6, 9.9)                       # x0, x1, z0, z1
RIGHT_VIEW = (0.0, 74.0, -2.6, 9.9)                         # y0, y1, z0, z1
REGIONS = dict(lower=(2, 2, 970, 482), upper=(2, 488, 970, 482))
SWATCHES = {name: (16 + 32 * k, 996) for k, name in enumerate(("face", "well", "deep", "ledge", "key", "seam"))}
PARTS = dict(front=(2, 2, 970, 92), right=(2, 98, 540, 92), back=(2, 194, 970, 92), lid=(2, 290, 560, 290), under=(2, 584, 760, 422),
             mic=(566, 290, 92, 40), key_a=(566, 334, 80, 80), key_b=(650, 334, 80, 80), key_x=(734, 334, 80, 80), key_y=(818, 334, 80, 80),
             dpad=(766, 418, 160, 160))
PART_SWATCHES = {name: (790 + 32 * (k % 7), 610 + 32 * (k // 7)) for k, name in enumerate((
    "gloss", "matt", "seam", "dark", "bar", "green", "tip", "knob", "pen"))}

SCREEN_PX = (256, 192)                          # each screen's own pixels
VIDEO = stacked(SCREEN_PX, SCREEN_PX)           # the video's size, and the upper and the lower screen in it

# ---- The clip -------------------------------------------------------------------------------------------------------------------
FPS, LENGTH = 30, 300                           # 10 s
ON, OFF = 10, 288                               # POWER, on and off: the light and the screens
MENU, PICK, TITLE, START = 34, 72, 78, 104      # the menu; the stylus on the game's tile; its title; TOUCH TO START
PLAY = 112
DRAW = (136, 160)                               # the stylus draws the vine
WALKS = ((118, 132), (170, 180), (200, 208), (226, 240))          # the d-pad, to the right
HOPS = (182, 210)                               # A
STYLUS_OUT, STYLUS_IN = (38, 50), (178, 192)    # out of its slot, and back in once it has drawn
SEED = 242                                      # Budling has it

BUTTON = (128, 150)                             # TOUCH TO START's middle on the lower screen, in its pixels
TILE = (128, 52)                                # and the game's tile on the menu


def on_glass(px, py):
    """A place on the touch screen, in its pixels, on the console: (x, y)."""
    (y0, y1), half = SCREEN["y"], SCREEN["half"]
    return (px / SCREEN_PX[0] * 2 - 1) * half, y1 - py / SCREEN_PX[1] * (y1 - y0)


def vine(t):
    """The line the stylus draws (0 to 1 along it), in the lower screen's pixels: from the ground, up and out of its top."""
    return 112 + 74 * t + 20 * math.sin(math.pi * 2 * t), 146 - 140 * t


def stylus_stops():
    """Where the stylus is between leaving its slot and going back: (frame, the touch screen's pixel under it, how far over it)."""
    end, begin = vine(1.0), vine(0.0)
    return [(64, TILE, 14.0), (PICK - 2, TILE, 7.0), (PICK, TILE, 0.0), (PICK + 3, TILE, 0.0), (82, BUTTON, 16.0), (START - 5, BUTTON, 9.0), (START, BUTTON, 0.0), (START + 3, BUTTON, 0.0),
            (START + 10, begin, 16.0), (DRAW[0] - 6, begin, 12.0), (DRAW[0], begin, 0.0), (DRAW[1], end, 0.0), (DRAW[1] + 4, end, 10.0)]
