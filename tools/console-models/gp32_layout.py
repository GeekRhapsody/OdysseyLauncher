"""The GP32 card's measurements, shared by gp32_print.py (which draws its printing and screens) and gp32.py (which
builds it). Plain Python: Blender's Python imports it too.

Game Park's GP32 (2001), the white unit: 147 x 88 x 34 mm (the maker's figures), its face's outline and parts placed
from Taras's photograph of it square on (0.42 mm a pixel across, 0.41 up, against its width and height), its back from
Neuroblaster's photograph of that (both on Wikimedia Commons). Its screen the 3.5-inch TFT's 320 x 240 pixels.
Millimetres in handheld.py's frame: x from its middle (left to right), z up from its bottom edge, y back from its face.

Its face (RIGHT: its outline's right half traced from the photograph, mirrored; the grips at its bottom corners a little
lower than its middle): the greige frame standing proud round the screen (FRAME, GAME PARK in an oval under the
window), the D-pad (a disc with a cross on it, in a ring) and START on the left, A, B and SELECT on the right, a
speaker's holes under each, L and R along its top corners, the power light on its top edge. Its back: the raised middle
(BLOCK: the label and the batteries' door), a round grip behind each side, the SmartMedia card's slot at its top (the
card goes in from the top edge, its label out of the back, and shows through a window there).

Two textures: the print (ATLAS square, REGIONS: `face` from the front, `rear` the raised middle seen from behind,
`card` and `pads` the card's label and its contacts, and swatches) and the screens (MEDIA_REGIONS: the start-up screen,
a made-up game's title and two moments of it). A region is (x, y, width, height) in pixels.
"""

ATLAS = 1024

WIDTH, HEIGHT, DEPTH = 147.0, 87.3, 21.0
HALF = WIDTH / 2
# The right half of the face's outline, from its bottom's middle round to its top's middle.
RIGHT = [(0.0, 1.2), (13.4, 1.2), (26.9, 0.8), (40.3, 0.4), (47.0, 0.0), (53.8, 0.0), (57.1, 0.4), (60.5, 2.9),
         (63.8, 5.8), (67.2, 9.5), (70.6, 14.8), (72.0, 21.4), (72.9, 26.3), (73.3, 31.2), (73.5, 36.2), (73.1, 41.1),
         (72.9, 46.0), (72.0, 51.0), (71.2, 55.9), (70.1, 60.8), (68.7, 65.8), (66.6, 70.7), (65.3, 73.2), (63.8, 75.6),
         (62.4, 78.1), (60.5, 80.6), (57.1, 83.0), (53.8, 83.8), (47.0, 84.9), (40.3, 85.5), (33.6, 85.9), (26.9, 86.3),
         (20.2, 86.7), (13.4, 87.1), (6.7, 87.3), (0.0, 87.3)]


def outline():
    """The face's outline, anticlockwise from its bottom's middle."""
    left = [(-x, z) for x, z in reversed(RIGHT[1:-1])]
    return RIGHT[:-1] + [(0.0, RIGHT[-1][1])] + left


SPAN = (-HALF, HALF, 0.0, HEIGHT)
FRAME = dict(rect=(-43.0, 43.0, 11.5, 80.0), r=7.0, proud=1.4)
WINDOW = dict(rect=(-37.5, 37.5, 19.5, 74.5), r=2.5)
SCREEN = dict(size=(71.0, 53.3), at=(0.0, 47.0), pixels=(320, 240))
EMBLEM = dict(at=(0.0, 15.6), size=(17.0, 4.6))            # GAME PARK in its oval, on the frame under the window
DPAD = dict(at=(-56.7, 60.4), r=8.0, ring=12.6, arm=6.8, half=2.6)
BUTTONS = dict(a=(59.2, 65.8), b=(51.7, 58.4), r=4.6, start=(-53.3, 42.3), select=(52.5, 42.3), small=4.0)
SPEAKERS = [(-56.7, 25.5), (57.1, 25.5)]
SPEAKER = dict(rings=[(0.0, 1), (2.4, 6), (4.8, 12), (7.2, 18)], hole=0.55)   # (radius, holes) of each ring
SHOULDER = dict(along=(21, 27), out=2.2, y=(4.0, 17.0))    # the outline's points between which R runs (L mirrors it)
LED = dict(at=(0.0, 10.0), r=1.4)                          # x and y on the top edge
BLOCK = dict(rect=(-40.0, 40.0, 3.0, 86.0), r=5.0, out=4.0)  # the raised middle of the back, standing out of it
GRIPS = dict(at=(55.0, 60.0), r=14.0, out=12.0)            # a round grip behind each side (x mirrored), from the back
LABEL = dict(rect=(-31.0, 31.0, 49.5, 70.5))               # on the raised middle, as seen from behind
DOOR = dict(rect=(-34.0, 34.0, 7.0, 47.0))
CARD = dict(size=(37.0, 0.8, 45.0), out=1.5, y=22.8)       # SmartMedia: width, thickness, height; its top's lift
WINDOW_BACK = 7.0                                          # how far down the back the card shows through its window

PALETTE = None
MADE_UP = ("Springheel Sam (Europe)", "snes")

COLOURS = dict(body="#E6E2D8", frame="#9C9480", button="#8E8A7A", lcd="#26292A", dark="#141515", print="#8C877C",
               led="#6E2622", led_on="#FF4A3A", gold="#C9A548", card="#2A2C30")

REGIONS = dict(face=(0, 0, 1020, 606), rear=(0, 614, 420, 300), card=(430, 614, 185, 225), pads=(625, 614, 185, 225))
SWATCHES = {name: (836 + 32 * (k % 5), 630 + 32 * (k // 5)) for k, name in enumerate(COLOURS)}
MEDIA_REGIONS = dict(boot=(0, 0, 320, 240), title=(328, 0, 320, 240), game1=(656, 0, 320, 240),
                     game2=(0, 248, 320, 240))

FPS = 30
LENGTH = 240                 # 8 s
