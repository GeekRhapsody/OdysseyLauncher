"""The first Nintendo 3DS's measurements, shared by n3ds_print.py (which draws its printing), n3ds.py (which builds it) and
n3ds_screens.py (which draws what it plays). Plain Python: Blender's Python imports it too.

The Nintendo 3DS (CTR-001, 2011) in Aqua Blue, open. Millimetres: x from its middle (left to right), y back from its front, z up
from its underside. One adjustment solved the cameras of five photographs of open ones together with their two faces: Evan-Amos's
aqua one (Wikimedia Commons, public domain) and one from above there (CC BY-SA 3.0), both open to the hinge's last stop, and three
of iFixit's black one, open to its earlier stop. The screens' own sizes (3.53 inches at 5:3, 3.02 at 4:3) set the scale; it comes out
at Nintendo's 134 mm without being told. The two aqua ones agree to about 1.2 pixels (medians) of 1920. Its sides are off three
photographs of a closed one (Commons, CC BY 2.0), at 74 mm deep and 21 closed.

It is a stack of three: the base, the palest; the middle, a shade darker, whose top is the lower face; and the lid, glossy and
nearly black along its free edge. The lid is given flat, in its own frame: x, v out from the hinge's axis, w off its face towards
the viewer; OPEN degrees up from flat. The hinge is faceted, not round: END is the section of the middle's two ends (y, z), BARREL
the lid's part between them (v, w).

Two textures, n3ds_print.png (REGIONS) and n3ds_parts.png (PARTS), and the screens' (both in one picture, the upper above the
lower, as the card's video has them). A region is (x, y, width, height) in pixels.
"""

import math

from clamshell_layout import stacked

HALF, DEPTH = 67.0, 74.0
OPEN = 16.0
SEAM, FACE = 8.3, 13.3                          # where the base ends and the middle begins; the middle's top, the lower face
BASE = dict(inset=0.55, corner=7.0, bottom=3.0, top=0.35)       # how far in from the lid it stands, the base's corners seen from above, its edges' rounding
MIDDLE = dict(inset=0.85, corner=6.6, top=1.0, back=63.5)       # how far in from the lid; where its face ends, in front of the hinge

PANEL = dict(half=35.7, y=(1.7, 63.1), r=1.4, up=0.55)          # the step round the touch screen's frame
FRAME = dict(half=34.3, y=(2.9, 62.3), r=1.0, up=1.1)           # and the frame on it
STRIP = 9.9                                     # the line over SELECT, HOME and START
SCREEN = dict(half=31.5, y=(12.0, 59.2), down=0.9, r=0.4)       # the touch screen's window, and how far its glass lies under the frame

HINGE = dict(y=68.85, z=17.05, seam=53.9)
END = ((62.7, 13.3), (64.7, 17.9), (66.3, 19.3), (68.3, 19.9), (70.4, 19.5), (72.0, 18.2), (72.7, 16.2), (72.2, 8.4), (62.7, 8.4))
FLARE = ((62.0, 0.0), (65.5, 0.55), (67.0, 2.1))                # along an end from where it flares: x, how far its edges draw in
BARREL = ((4.5, 2.17), (3.4, 3.05), (1.6, 3.6), (-0.8, 3.7), (-3.1, 3.15), (-5.0, 1.1), (-5.6, -2.0), (-4.3, -3.9), (-1.5, -4.0))
NOTICE = dict(x=61.0, r=0.95)                   # the notification light, unlit, on the right end's top

LID = dict(v=(4.3, 69.0), face=2.17, rim=3.1, back=-4.0, corner=6.6, round=3.0, wall=2.75, lip=1.35, tab=5.0)
LID_SCREEN = dict(half=39.4, v=(6.45, 54.9), down=0.5, r=0.6)   # the window; the picture is LCD, inside it
LCD = dict(upper=(38.4, 23.04), lower=(30.68, 23.01))           # each display's own half width and half height
SPEAKERS = dict(x=52.7, v=35.8, step=3.22, r=0.62)
CAMERA = dict(v=62.2, r=2.3)
SLIDER = dict(v=(15.4, 28.7), x=(64.2, 66.9), knob=6.0, off=18.6, on=25.4)      # the 3D slider's slot, its knob's length and two places
OFF_WORD, THREE_D = (57.4, 61.3, 18.35), (53.4, 56.2, 21.95)    # x0, x1, v
MARGIN = 0.5                                    # how much further than the 3D mark its patch is drawn, so nothing shows at its edge
WEDGE = ((61.3, 25.7), (62.5, 25.7), (62.65, 18.0))
BUMPERS = dict(x=(63.1, 64.9), v=(52.4, 61.5))
EYES = dict(x=17.5, v=61.6, r=2.7)              # the two cameras on its back

PAD = dict(at=(-50.4, 45.7), r=7.2, dish=11.8, floor=10.3, down=0.9, up=1.9, travel=2.3)       # the Circle Pad in its dish
DPAD = dict(at=(-50.3, 20.7), arm=8.6, half=2.95, well=0.35, up=1.5, dash=(5.3, 3.3, 0.5))
KEYS = {n: (49.9 + dx * 7.6, 43.1 + dy * 7.6) for n, dx, dy in (("a", 1, 0), ("b", 0, -1), ("x", 0, 1), ("y", -1, 0))}
KEY = dict(r=3.55, well=3.85, up=1.5, press=0.8)
POWER = dict(at=(40.8, 8.7), half=2.45, up=0.7, press=0.5)
WORDS = dict(select=(-25.4, 7.5, 5.35), home=(-1.5, 6.5, 5.35), start=(17.5, 6.4, 5.35), power=(44.6, 7.5, 8.5))    # left end, width, middle
HOUSE = (-5.4, -2.6, 5.4)                       # HOME's little house: its sides and its middle's height

# ---- Its sides ------------------------------------------------------------------------------------------------------------------
JACK = dict(z=6.9, r=3.2, hole=1.9)
LIGHTS = dict(power=43.0, charge=55.8, z=10.8, half=(0.95, 0.8), marks=6.2)     # on the front: the lights and their marks under them
STRAPS = dict(x=60.4, z=9.1, half=(1.3, 0.75))
VOLUME = dict(y=(45.6, 57.6), z=(9.4, 11.6), knob=(53.0, 57.2))
CARD_DOOR = dict(y=(6.4, 33.7), notch=(20.3, 2.6), word=(18.4, 12.6, 5.0), mark=26.7)
WIRELESS = dict(y=(44.2, 56.1), z=(9.7, 11.9), knob=(44.5, 52.3), light=62.7)
SHOULDER = dict(x=53.0, y=(70.0, 74.0), z=(2.6, 7.7))           # L and R, round the back corners
REAR = dict(half=52.6, z=(2.4, 12.6))           # the metal strip between them, with the card's slot and the stylus's
STYLUS = dict(x=-29.0, z=6.6, r=2.3)            # its end, in the back

# ---- The light in it ------------------------------------------------------------------------------------------------------------
YAW, PITCH = -8.0, 46.0
LEVEL = 1.12                                    # how bright the case is baked, over the DS Lite's white
AQUA, PALE, DEEP = (38, 158, 188), (98, 222, 232), (24, 110, 136)                # the middle, the base, the hinge's shaded facets

# ---- The textures ---------------------------------------------------------------------------------------------------------------
ATLAS = 1024
LOWER_VIEW = (-67.0, 67.0, 0.0, 66.0)                       # x0, x1, y0, y1
UPPER_VIEW = (-67.0, 67.0, 4.0, 70.0)                       # x0, x1, v0, v1
FRONT_VIEW = (-67.0, 67.0, 0.0, 13.4)                       # x0, x1, z0, z1
SIDE_VIEW = (0.0, 74.0, 0.0, 13.4)                          # y0, y1, z0, z1
REGIONS = dict(lower=(2, 2, 980, 483), upper=(2, 489, 980, 483))
SWATCHES = {name: (16 + 32 * k, 996) for k, name in enumerate(("face", "well", "deep", "ledge", "facet", "seam", "black", "pit", "rubber", "foot"))}
PARTS = dict(front=(2, 2, 1000, 100), back=(2, 106, 1000, 100), left=(2, 210, 552, 100), right=(2, 314, 552, 100), lid=(2, 418, 520, 262), under=(2, 684, 600, 332),
             key_a=(560, 210, 90, 90), key_b=(654, 210, 90, 90), key_x=(748, 210, 90, 90), key_y=(842, 210, 90, 90),
             power=(560, 304, 90, 90), dpad=(654, 304, 180, 180), rise=(842, 304, 60, 180), three_d=(910, 304, 100, 60))
PART_SWATCHES = {name: (630 + 32 * (k % 11), 520 + 32 * (k // 11)) for k, name in enumerate((
    "pale", "mid", "navy", "aqua", "black", "pad", "pad_side", "chrome", "blue", "dark", "metal", "seam", "key", "ring"))}

SCREEN_PX = dict(upper=(400, 240), lower=(320, 240))        # each screen's own pixels
VIDEO = stacked(SCREEN_PX["upper"], SCREEN_PX["lower"], 1)  # pixel for pixel, for a video half the size: the video's size, and the upper and the lower screen in it

# ---- The clip -------------------------------------------------------------------------------------------------------------------
FPS, LENGTH = 30, 300                           # 10 s
ON, OFF = 10, 290                               # POWER, on and off: the light and the screens
MENU, PICKS, OPEN_GAME = 16, (38, 50), 62       # the menu; the D-pad's two steps along it; A opens the game
TITLE, START, PLAY = 66, 96, 100                # its title; A starts it
DEPTH_ON, DEPTH_OFF = (76, 88), (276, 286)      # the 3D slider, up and back
HOPS = ((150, 172), (226, 250))                 # A: off a ramp, and down again
FINISH = 262                                    # over the line


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def sway(f):
    """Where the rider is across the piste at a frame of the run, -1 to 1: gate to gate, straightening for the ramps and the line."""
    t = min(max(f, PLAY), FINISH) - PLAY
    return math.sin(t / 162 * math.pi * 2 * 3.0) * (0.35 + 0.65 * ease(t / 30)) * (1.0 - ease((t - 140) / 22))


def carve(f):
    """How hard the Circle Pad is pushed, -1 (left) to 1: the way he is moving across, let go in the air."""
    if not PLAY + 2 <= f <= FINISH:
        return 0.0
    held = min([ease(max(a - f, f - b) / 5) for a, b in HOPS] + [ease((f - PLAY - 2) / 4), ease((FINISH - f) / 5)])
    return held * max(-1.0, min(1.0, (sway(f + 2) - sway(f - 2)) * 2.4))


def inset(x, y, half, low, high, r):
    """How far inside a rounded rectangle about x = 0 a point is, negative outside it."""
    a, b = abs(x) - (half - r), max(low + r - y, y - (high - r))
    return r - math.hypot(max(a, 0.0), max(b, 0.0)) if max(a, b) > 0 else r - max(a, b)


def face_z(x, y):
    """The lower face at (x, y): flat, up two steps to the touch screen's frame, down into the Circle Pad's dish."""
    d, (px, py) = inset(x, y, PANEL["half"], *PANEL["y"], PANEL["r"]), PAD["at"]
    e = inset(x, y, FRAME["half"], *FRAME["y"], FRAME["r"])
    up = PANEL["up"] * min(1.0, max(0.0, d / 0.6)) + (FRAME["up"] - PANEL["up"]) * min(1.0, max(0.0, e / 0.6))
    away = math.hypot(x - px, y - py)
    return FACE + up - PAD["down"] * min(1.0, max(0.0, (PAD["dish"] - away) / (PAD["dish"] - PAD["floor"])))


def lid_w(x, v):
    """The lid's front at (x, v): its face, sunk in its rim."""
    d = inset(x, v, HALF, -60.0, LID["v"][1], LID["corner"])
    return LID["rim"] - (LID["rim"] - LID["face"]) * min(1.0, max(0.0, (d - LID["wall"] + 0.35) / 0.35))
