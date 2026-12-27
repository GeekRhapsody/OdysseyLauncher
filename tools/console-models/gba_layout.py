"""The Game Boy Advance card's measurements, shared by gba_print.py (which draws its printing and its screen),
gba_video.py (which draws the screen through the clip) and gba.py (which builds it). Plain Python: Blender's Python
imports it too.

Nintendo's indigo Game Boy Advance, AGB-001 (2001): 144.5 x 82 x 24.5 mm (Nintendo's figures, over the white ends), its
2.9-inch screen 240 x 160 pixels. The rest is measured from the BnF's photographs of an indigo one (Charles Cros
collection, Wikimedia Commons, public domain): the face from the straight one, set square by the cameras of three more
(three-quarter, from above, from below), solved from the face itself to 2.3 to 2.6 pixels of 3840 (about 0.12 mm); the
depths from the ones from above and below, redrawn square on at each edge's height; the back's middle from
dimensions.com's elevations. Millimetres in handheld.py's frame: x from its middle (left to right), z up from its bottom
edge's lowest point, y back from its face.

The face is flat, its edge rounded all round (EDGE). Behind the seam the back swells (back_depth()): 24.5 mm deep across
the middle, falling away to the ends; at the top it drops to the case's 14.4 mm along a ridge that is the mouth of the
cartridge's bay in the middle and runs out over the grips; at the bottom the battery's box stands out of it. The white
ends are two bands each: the bumper round the end (BUMPER), a tongue at its foot, and the L or R button over the top corner (SHOULDER), its
back edge swelling out for a finger, its inner end a leaf's tip.

The lens is the dark plastic over the screen, standing a little off the face; the screen's 240 x 160 pixels (61.2 x 40.8
mm) sit in its window, GAME BOY ADVANCE is printed under them. The whole lens is the card's `video` material: each frame
of the video (VIDEO_PX, the lens's box at VIDEO_SCALE pixels a screen pixel) is the lens with its printing and the screen
as it is at that moment, so the screen switches on, boots and plays inside the video.

Two textures: the print (ATLAS square, REGIONS: `face` from the front, `back` from behind, the cartridge's `label` side
and `plain` side, the tops of A, B, the D-pad, L and R, and swatches) and the video's still (the lens with the screen
off). A region is (x, y, width, height) in pixels, drawn with a margin of its own edge's pixels round it (PAD).
"""

import math

# ---- The body ----------------------------------------------------------------------------------------------------------

WIDTH, HEIGHT, DEPTH = 144.5, 82.4, 24.5
EDGE = dict(into=3.2, deep=3.0, back=2.0, top=1.0)     # the face's rounded edge: how far in and how deep; the back's
SEAM = 7.6                        # where the two halves of the case meet
TOP_DEPTH = 14.4                  # the case along its top edge, in front of the bay's mouth

# The face's outline, right half, from the bottom edge's middle anticlockwise to the top edge's middle (traced from the
# straight front photograph; mirrored for the left).
_RIGHT = [(0.0, 0.0), (11.8, 0.3), (20.6, 1.0), (26.5, 1.7), (32.4, 2.5), (38.3, 4.2), (44.1, 6.6), (50.0, 8.4),
          (55.9, 10.2), (61.8, 12.2), (65.7, 13.8), (68.5, 16.3), (70.1, 19.7), (70.9, 26.4), (70.6, 33.4),
          (69.4, 48.8), (68.1, 62.7), (66.8, 69.1), (64.6, 72.1), (61.8, 73.0), (58.9, 73.7), (55.9, 74.4),
          (53.0, 75.1), (50.0, 76.0), (47.1, 77.0), (44.1, 78.2), (41.2, 79.8), (38.3, 81.2), (35.3, 82.0),
          (32.4, 82.3), (23.5, 82.4), (11.8, 82.4)]


def catmull_rom(points, per, closed=True):
    """A smooth curve through points (a Catmull-Rom spline, per points to each span)."""
    n = len(points)
    out = []
    spans = n if closed else n - 1
    for i in range(spans):
        p = [points[(i + k) % n] if closed else points[max(0, min(n - 1, i + k))] for k in (-1, 0, 1, 2)]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * t
                                    + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * t * t
                                    + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * t ** 3) for c in (0, 1)))
    if not closed:
        out.append(tuple(points[-1]))
    return out


def outline(per=3):
    """The face's outline (x, z), anticlockwise from the bottom edge's middle."""
    left = [(-x, z) for x, z in reversed(_RIGHT[1:])]
    return catmull_rom(_RIGHT + [(0.0, 82.4)] + left, per)


def bottom_z(x):
    """The bottom edge's height at x (the face's outline, below its nose)."""
    ax = min(abs(x), _RIGHT[12][0])
    for (x0, z0), (x1, z1) in zip(_RIGHT, _RIGHT[1:13]):
        if x0 <= ax <= x1:
            return z0 + (z1 - z0) * (ax - x0) / (x1 - x0)
    return _RIGHT[12][1]


def top_z(x):
    """The top edge's height at x (|x| up to 63)."""
    ax = abs(x)
    top = list(reversed(_RIGHT[19:])) + [(0.0, 82.4)]
    top = sorted(top)
    for (x0, z0), (x1, z1) in zip(top, top[1:]):
        if x0 <= ax <= x1:
            return z0 + (z1 - z0) * (ax - x0) / (x1 - x0)
    return top[-1][1]


# ---- The back -----------------------------------------------------------------------------------------------------------

_MIDDLE = [(0.0, 24.5), (36.0, 24.5), (40.0, 24.1), (45.0, 23.2), (50.0, 22.0), (55.0, 20.3), (60.0, 17.8), (64.0, 15.8),
           (68.0, 14.2), (73.0, 13.2)]                    # its depth across its middle, by |x|
_FOOT = [(0.0, 24.3), (32.6, 24.2), (34.0, 23.0), (36.0, 19.4), (38.5, 17.3), (45.0, 16.4), (55.0, 15.0), (62.0, 14.0),
         (73.0, 13.2)]                                     # and along its foot: the battery's box, then the grips
BAY = dict(x=30.5, z=74.5)        # the mouth of the cartridge's bay: half its width, its height
BOX_LINES = (32.6, 34.0, 36.0, 38.5)                       # the box's sides, for the mesh's edges to follow


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def along(points, x):
    """A line's height at |x|, straight between its points."""
    ax = abs(x)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if ax <= x1:
            return y0 + (y1 - y0) * (ax - x0) / (x1 - x0)
    return points[-1][1]


def ridge(x):
    """Where the back starts to fall towards the top edge at x, and where it has: the bay's mouth in the middle."""
    low = min(BAY["z"], top_z(x) - 4.0)
    return low - 0.08 - 7.0 * smooth((abs(x) - BAY["x"]) / 16.0), low


def back_depth(x, z):
    """How far back the back is at a point of its plan, its rounded edge apart."""
    foot = along(_FOOT, x)
    depth = foot + (along(_MIDDLE, x) - foot) * smooth((z - bottom_z(x) - 3.0) / 34.0)
    z0, z1 = ridge(x)
    return depth + (min(depth, TOP_DEPTH) - depth) * smooth((z - z0) / (z1 - z0))


SLOT = dict(x=28.7, y=(15.0, 23.0), z=39.0)      # the bay's hole in its mouth, and its floor

# ---- The cartridge ------------------------------------------------------------------------------------------------------

CART = dict(width=57.0, height=35.0, thickness=7.6, step=(1.7, 4.8))   # its body narrower than its grip by step (in, down)
SEAT = (0.0, (SLOT["y"][0] + SLOT["y"][1]) / 2, BAY["z"] + 5.0 - CART["height"])   # its bottom's middle, seated
HOVER = HEIGHT + 4.0 - SEAT[2]    # how far above its seat it waits: its bottom 4 mm over the top edge
LABEL = dict(rect=(-22.6, 22.6, 5.0, 26.4), r=1.6)    # the label on its back, x and z from its bottom's middle

# ---- The lens and the screen ----------------------------------------------------------------------------------------------

SCREEN_PX = (240, 160)
PITCH = 0.255                     # a screen pixel, mm: 61.2 x 40.8 mm
VIDEO_SCALE = 2                   # video pixels a screen pixel
PX_MM = VIDEO_SCALE / PITCH       # video pixels a millimetre
VIDEO_PX = (616, 520)             # the lens's box, even sides for H.264's 4:2:0
LENS_BOX = (-VIDEO_PX[0] / PX_MM / 2, VIDEO_PX[0] / PX_MM / 2, 7.8, 7.8 + VIDEO_PX[1] / PX_MM)   # x0, x1, z0, z1
SCREEN_CENTRE = (0.0, 45.3)       # the pixels' middle
# The screen's top-left pixel in the video frame, whole pixels.
SCREEN_AT = (round((SCREEN_CENTRE[0] - LENS_BOX[0]) * PX_MM - SCREEN_PX[0] * VIDEO_SCALE / 2),
             round((LENS_BOX[3] - SCREEN_CENTRE[1]) * PX_MM - SCREEN_PX[1] * VIDEO_SCALE / 2))
WINDOW = (63.6, 43.2, 0.9)        # the clear window round the pixels (its LCD's dark border): width, height, corners
LENS_OUT = 0.45                   # how far the lens stands off the face

# The lens's outline, right half, from the bottom's middle anticlockwise to the top's middle (mirrored for the left).
_LENS_RIGHT = [(0.0, 8.4), (11.8, 9.2), (17.7, 10.0), (21.6, 10.6), (25.5, 11.4), (30.4, 12.3), (33.4, 13.3), (35.9, 15.2),
               (37.7, 18.2), (38.4, 21.6), (38.1, 39.8), (37.6, 49.8), (36.8, 59.8), (36.3, 65.7), (35.5, 69.0),
               (33.9, 71.1), (31.4, 72.2), (22.6, 73.0), (11.8, 73.5)]
LENS_GAP = 0.55                   # the dark line round it
LOGO = dict(at=(0.0, 17.0), width=41.4)                    # GAME BOY ADVANCE: its middle, its width with its black edge


def lens_outline(per=3):
    """The lens's outline (x, z), anticlockwise from its bottom's middle."""
    right = _LENS_RIGHT
    left = [(-x, z) for x, z in reversed(_LENS_RIGHT[1:])]
    return catmull_rom(right + [(0.0, 73.6)] + left, per)


def lens_px(x, z):
    """A point on the face (mm) to the video frame's pixels (from its top left)."""
    return (x - LENS_BOX[0]) * PX_MM, (LENS_BOX[3] - z) * PX_MM


# ---- The controls --------------------------------------------------------------------------------------------------

DPAD = dict(at=(-53.5, 48.6), arm=8.95, half=2.98, height=2.2, gap=0.55)
BUTTONS = dict(b=(46.6, 45.75), a=(59.75, 50.35), r=4.5, height=2.1, gap=0.3)
SMALL = dict(start=(-43.6, 28.25), select=(-43.6, 20.1), r=2.15, height=1.5, gap=0.25)
LED = dict(at=(46.5, 68.35), r=1.25)
SPEAKER = dict(at=[(49.6, 18.95 + 3.08 * k) for k in range(5)], size=(16.6, 1.25), slant=14.0)
POWER_SWITCH = dict(x=-49.8, y=(6.4, 11.0), half=6.3, slider=(-3.9, 3.6), travel=3.6)     # its window's middle, depth and half
# its length along the bottom edge; the slider's middle at OFF and half its length; how far it goes to ON
PHONES = dict(x=41.6, y=13.0, r=2.5)
VOLUME = dict(x=54.2, y=(7.4, 11.4), half=4.6)
EXT = dict(x=(3.1, 13.6), y=(1.9, 8.7))                               # the link port in the top edge, right of its middle
LUGS = dict(x=27.2, half=2.7, y=(4.3, 10.8))                          # the square holes either side of it

# The white ends, right one (mirrored for the left). The bumper: a band along the outline from its foot (x) up to `top` (z),
# out of the outline by `out`, a tongue over its first `tongue` mm.
BUMPER = dict(foot=61.5, top=66.0, out=1.45, y=(3.2, 11.7), round=1.5, tongue=6.0, behind=(69.4, 0.5))
# The R button: its outer edge seen from the front, from its foot over the corner to its tip, and its front and back edges
# by x.
SHOULDER = [(68.4, 69.9), (68.0, 71.2), (67.0, 73.2), (65.4, 75.2), (63.0, 77.0), (60.0, 78.0), (56.0, 78.7), (52.5, 79.2),
            (49.0, 79.8), (45.5, 80.5), (42.5, 81.1), (40.9, 81.4), (39.8, 81.5), (39.2, 81.5)]
SHOULDER_FRONT = [(0.0, 6.9), (39.2, 6.9), (39.4, 6.1), (39.8, 5.5), (40.9, 4.7), (42.5, 4.2), (45.5, 3.9), (50.0, 3.6), (60.0, 3.3), (73.0, 3.3)]
SHOULDER_BACK = [(0.0, 8.3), (39.2, 8.3), (39.4, 9.2), (39.8, 9.9), (40.9, 11.0), (42.5, 12.0), (45.5, 13.9), (49.0, 15.9), (52.5, 16.8), (56.0, 15.7),
                 (60.0, 13.1), (63.0, 11.9), (73.0, 11.7)]
SHOULDER_BOX = (38.0, 70.0, 2.0, 18.0)                     # x0, x1, y0, y1 of the L and R buttons' regions, seen from above

# ---- How it stands, and the light baked into its plastic ---------------------------------------------------------------

YAW = -30.0          # degrees about the vertical: its right end comes towards the viewer
PITCH = 13.0         # degrees about the horizontal: seen a little from above
LAMPS = (((-0.42, -0.74, 0.52), 0.50, 1.6), ((0.10, -0.10, 0.99), 0.40, 1.4), ((0.90, -0.42, 0.10), 0.10, 1.0),
         ((0.0, 0.95, 0.31), 0.30, 1.0))                                         # the last for its back, when it's turned round
AMBIENT, LEVEL = 0.38, 1.18
WHITE_LEVEL = 1.22   # the white controls catch a little more of it than the case


def plastic(n):
    """How much of its colour the case shows where it faces n, one of the card's own directions."""
    return min(1.0, LEVEL * (AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
                                           for lamp, power, sharp in LAMPS)))


# ---- Colours ---------------------------------------------------------------------------------------------------------

COLOURS = dict(case="#676EB4", grey="#E0E1E4", dark="#17171C", lens="#2B2D31", window="#141517", lcd_off="#636863",
               lit="#52FF6A", led_off="#33362F", metal="#A8A9A6", cart="#5F6263", slot="#0E0E12", label_paper="#F3F1EA",
               sticker="#3C3E42", ink="#D4D5D4")

# ---- The atlas -----------------------------------------------------------------------------------------------------

ATLAS = 1024
PAD = 4
FACE_BOX = (-72.0, 72.0, -1.0, 83.0)          # x0, x1, z0, z1 of the face and back regions
REGIONS = dict(face=(0, 0, 1024, 597), back=(0, 606, 512, 298), label=(522, 606, 456, 280),
               plain=(522, 896, 208, 128), btn_a=(740, 896, 64, 64), btn_b=(814, 896, 64, 64),
               dpad=(888, 896, 128, 128), btn_l=(4, 948, 136, 68), btn_r=(150, 948, 136, 68))
SWATCH_NAMES = ("case", "deep", "grey", "gap", "dark", "lens", "lit", "led_off", "cart", "slot", "black", "metal")
SWATCHES = {name: (16 + 32 * k, 928) for k, name in enumerate(SWATCH_NAMES)}

# ---- What is moulded in the plastic, traced over the straight photograph ------------------------------------------------------

# START's and SELECT's pads: the middles of their two ends and their radius; where each word starts (its first letter's
# bottom left corner), how wide it is and how it slopes.
PADS = dict(start=(-54.1, 30.85, -43.6, 28.1, 2.67), select=(-54.2, 22.75, -43.6, 19.98, 2.67),
            words=dict(start=(-54.45, 29.75), select=(-54.6, 21.7)), widths=dict(start=6.5, select=7.0), slant=-14.5)
POWER_NAME = ((49.95, 67.1), 8.35, 2.5, 0.52)              # where it starts, its width and height, its strokes' width
NINTENDO = dict(at=(-0.15, 77.65), height=4.5)
LETTERS = dict(a=(-1.75, -2.85, 2.8, 4.4), b=(-1.95, -2.65, 2.55, 4.4))      # A's and B's: from the button's middle, width, height
DPAD_ARROW = (4.3, 7.15, 1.65)                             # its base and its tip from the D-pad's middle, half its base
GAME_BOY = dict(at=(-0.2, 20.8), height=4.5)              # the battery cover's

# ---- The made-up game --------------------------------------------------------------------------------------------------

MADE_UP = ("Kaleidrop (Europe)", "snes")

# ---- The focused clip's timing (frames at FPS), which the video follows frame for frame ---------------------------------

FPS = 30
LENGTH = 300                       # 10 s
CART_IN = (8, 16, 36, 48)          # it grows above the slot, turns round, drops, is seated
POWER_ON = (60, 64)                # the switch slides to ON; the light comes on at its end
BOOT = 66                          # the screen lights: the start-up
TITLE = 132                        # the game's title screen
START = 158                        # START pressed
GAME = 166                         # play
POWER_OFF = (262, 266)             # the switch slides to OFF; the light and the screen go
CART_OUT = (276, 290, 298)         # it rises out, waits, shrinks away

# The game's inputs, in step with the screen: (frame, button, frames held).
INPUTS = [(176, "left", 3), (182, "left", 3), (188, "a", 3), (196, "down", 9), (230, "b", 3), (236, "r", 4)]
