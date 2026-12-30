"""The Commodore Plus/4 card's measurements, shared by plus4_print.py (which draws its printing), plus4_screens.py (the
monitor's screens), plus4_video.py (which draws the card's video), plus4_devices.py (the Datassette and the monitor) and
plus4.py (which builds it). Plain Python: Blender's Python imports it too.

The set: the Plus/4 (1984) in front, behind it Commodore's charcoal colour monitor, as in Commodore's own advertisement
for it, and a 1531 Datassette. The computer is measured from three photographs whose cameras were solved together
(Wikimedia Commons' Commodore Plus-4 (T Conté) (1) and (angle left), and one of the-liberator.net's; medians 0.4 to 0.7
mm), scaled by the keys' 19.05 mm pitch, and from Commons' photographs of its sides and its back, straight on: 335 mm
wide, 208 deep with its fins, 65 high (a museum's 335 x 205 x 57). The 1531 is measured from the photograph straight
down on it on its box, scaled by the 42.5 mm between a cassette's hubs, and two owners' photographs for its height; the
monitor from one photograph of it, scaled by its 13-inch tube: 359 x 327 mm (Commodore's 1703, which owners count among
the Plus/4's monitors, is listed at 368 x 330).

Millimetres. The computer: x from its middle (left to right), y back from its front, z up from the table. The 1531 and the
monitor have their own frames (DECK, MONITOR), and stand in the set at AT, at their real sizes: the monitor on
monitor_stand.py's plain stand, which lifts its whole front over the computer, the 1531 beside the computer.

The words on the badge, the Datassette and the monitor are plus4_lettering.svg (`outlines`). Everything printed is one texture
(ATLAS square, REGIONS); `screen` is the glass with the start-up screen, the video's first frame.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import os
import re
from collections import namedtuple

import monitor_stand

# ---- The case --------------------------------------------------------------------------------------------------------
WIDTH, DEPTH, HEIGHT = 335.0, 207.6, 65.2
W = WIDTH / 2


def border_z(y):
    """The height of the flat border round the raised part."""
    return 26.1 + 0.132 * (y - 5.8)


def deck_z(y):
    """The height of the deck the keys stand in."""
    return 30.3 + 0.1235 * (y - 19.0)


def block_z(y):
    """The height of the raised block behind the keys."""
    return 55.0 + 0.132 * (y - 141.1)


def seam_z(y):
    """The height of the groove round it, between the case's halves."""
    return 17.7 + 0.1174 * (y - 5.8)


REAR = 199.8                                     # the case's back, under its fins (y)
LIP = 5.8                                        # how deep the lower half's front lip is, in front of the top half
SHELL = [(LIP, 17.0), (REAR + 0.8, 40.0), (198.3, 51.5), (LIP, 26.1)]                        # the top half's side (y, z)
BAND = [(0.0, 23.0), (1.0, 13.0), (3.4, 11.5), (13.4, 12.7), (201.0, 36.7), (201.4, 40.8), (LIP + 0.8, 17.7), (LIP + 0.8, 26.0), (2.4, 25.8)]
UNDER = [(13.4, 13.2), (201.0, 37.2), (199.7, 30.1), (13.9, 7.9)]                            # the slope in under it, to the base
BASE = [(18.5, 9.0), (20.3, 1.8), (197.7, 1.8), (197.7, 31.0)]
BASE_X, UNDER_X = 149.7, 165.5
FEET = [(34.0, 126.0), (181.0, 126.0)]           # (y, x either side)

# The raised part: its corners, left ones (x, y, z), mirrored for the right: its foot on the border, the deck's edge, the chamfer's
# foot and its top edge, and the block's back.
RAISED = dict(foot=(-159.2, 14.4), deck=(-155.8, 17.6), chamfer=(-157.8, 129.3), ridge=(-147.9, 141.1), back=(-147.9, 195.0),
              heel=(-159.0, 198.0))
PLATE = [(-153.1, 20.4), (153.1, 20.4), (156.9, 125.2), (-156.9, 125.2)]                     # the fine line round the keys
BADGE = (-132.2, 143.5, 148.6, 10.6)             # its left and its foot (x, y); its width, and its height up the block
LIGHT = (-129.0, 25.5, 6.4, 2.5)                 # the power light's middle (x, y), width and depth

FINS = dict(count=48, first=-144.4, pitch=6.09, thick=2.5, floor=1.4,
            side=[(159.6, 57.0), (165.3, 60.1), (205.0, 65.2), (207.6, 41.5), (206.8, 35.2), (200.5, 30.4), (197.0, 30.4), (196.0, 58.0),
                  (163.0, 55.0)])
FKEYS = dict(first=-132.9, pitch=38.6, width=32.8, foot=(1.8, 9.5), top=(4.3, 9.2), out=2.8, names=("F1/F4", "F2/F5", "F3/F6", "HELP/F7"))
# The cursor keys: their middle, and an arrow pointing away from the viewer from there (across, out).
ARROWS = dict(at=(134.9, 39.4), high=2.6,
              shape=[(0.0, 17.4), (6.7, 10.6), (4.4, 7.2), (1.3, 9.7), (1.3, 3.2), (-1.3, 3.2), (-1.3, 9.7), (-4.4, 7.2), (-6.7, 10.6)])

# ---- The keys --------------------------------------------------------------------------------------------------------
U = 19.05
KEYS_X = -152.45
# Each row: its skirts' front (y), its tops' front and back edge (y, z), and its keys and how many units wide; the back row first.
Row = namedtuple("Row", "foot front back keys")
ROWS = [
    Row(99.9, (103.6, 49.4), (118.0, 51.3), [("esc", 1)] + [("d" + c, 1) for c in "1234567890"]
        + [("plus", 1), ("minus", 1), ("equals", 1), ("clear", 1), ("inst", 1)]),
    Row(80.9, (84.5, 45.9), (98.9, 46.6), [("control", 1.5)] + [(c, 1) for c in "qwertyuiop"]
        + [("at", 1), ("pound", 1), ("star", 1), ("control2", 1.5)]),
    Row(61.8, (65.5, 42.7), (79.7, 42.6), [("run", 1), ("lock", 1)] + [(c, 1) for c in "asdfghjkl"]
        + [("colon", 1), ("semi", 1), ("return", 2)]),
    Row(42.8, (45.6, 41.0), (59.4, 40.6), [("cbm", 1), ("shift", 1.5)] + [(c, 1) for c in "zxcvbnm"]
        + [("comma", 1), ("stop", 1), ("slash", 1), ("shift2", 1.5)]),
    Row(22.3, (24.0, 39.4), (38.0, 37.4), [("space", 9.04)]),
]
SPACE_X = -85.7
SKIRT = 18.0                                     # how deep a skirt is
KEY_FOOT = 2.4                                   # how far under the deck it ends
PRESS = 3.4                                      # how far a key goes down
Key = namedtuple("Key", "name row x w foot front back")               # x its left edge, w its width in units


def keyboard():
    """Every key, the rows from the back to the front."""
    out = []
    for r, row in enumerate(ROWS):
        x = SPACE_X if r == 4 else KEYS_X
        for name, w in row.keys:
            out.append(Key(name, r, x, w, row.foot, row.front, row.back))
            x += w * U
    return out


# The opening the keys stand in (x, y), and its depth under the deck.
WELL = [(-86.6, 21.0), (87.4, 21.0), (87.4, 41.4), (115.6, 41.4), (115.6, 60.5), (134.4, 60.5), (134.4, 79.6), (153.3, 79.6), (153.3, 122.7),
        (-153.3, 122.7), (-153.3, 41.4), (-86.6, 41.4)]
WELL_DEEP = 9.0

# What's on the keys' fronts: colours' and words' two lines, the signs traced for the Commodore 64's card, or "pi" and "arrow".
FRONT_WORDS = dict(d1="Blk Orng", d2="Wht Brn", d3="Red Yl_Grn", d4="Cyn Pink", d5="Pur Bl_Grn", d6="Grn L_Blu", d7="Blu D_Blu",
                   d8="Yel L_Grn", d9="Rvs On", d0="Rvs Off", comma="Flash On", stop="Flash Off")
FRONT_SIGNS = {name: name for name in list("qwertyuiopasdfghjklzxcvbnm") + ["at", "star", "pound", "plus", "minus"]}
FRONTS = list(FRONT_WORDS) + list(FRONT_SIGNS) + ["equals"]
FRONT_CELL, FRONT_TALL = (80, 52), 10.0         # a front's cell, pixels, and how far down from the top's edge it's drawn

# ---- The 1531 Datassette ---------------------------------------------------------------------------------------------
# x from its left, y back from its front, z up from the table.
DECK = dict(
    size=(190.0, 149.5, 33.0), r=16.0, seam=20.5,
    plate=(20.0, 143.4, 22.6, 135.8), arms=((19.6, 26.9), (136.2, 143.4)), arm_z=31.4,         # the silver plate; beside the keys
    lid=(22.4, 141.0, 57.4, 133.6), lid_plate=(22.2, 141.2, 57.2, 133.8), thick=2.6, open=52.0,
    window=[(28.8, 74.6), (44.6, 74.6), (47.0, 69.6), (116.4, 69.6), (119.0, 74.6), (134.2, 74.6), (134.2, 115.8), (119.0, 115.8),
            (116.4, 121.0), (47.0, 121.0), (44.6, 115.8), (28.8, 115.8)],
    well=16.0, hubs=((60.4, 97.6), (102.9, 97.6)), sticker=(70.4, 93.6, 87.6, 105.2),
    band=(21.6, 105.4, 33.4, 54.6), stripes=[(106.4, 110.2), (112.2, 115.8), (117.8, 121.0), (123.6, 126.6), (129.4, 131.8), (135.4, 137.0),
                                              (141.0, 142.2)],
    keys=dict(x=27.4, pitch=18.12, count=6, y=(-0.6, 24.6), z=(9.0, 31.0), nose=27.6, names=("RECORD", "PLAY", "REWIND", "F.FWD", "STOP", "EJECT")),
    counter=(143.4, 171.8, 57.4, 73.2), digits=(145.2, 162.2, 63.8, 70.2), button=(163.8, 170.0, 62.6, 70.2),
    save=(143.4, 171.8, 42.2, 50.8), light=(151.2, 46.6, 1.6),
)
CASSETTE = dict(size=(100.4, 63.8, 10.2), above=92.0)           # w, d, thickness; how far out in front of the lid it waits

# ---- The monitor -----------------------------------------------------------------------------------------------------
# x from its middle, y back from its front, z up from the table.
MONITOR = dict(
    half=179.5, foot=15.3, height=327.3, cabinet=118.0, tail=(150.0, 40.0, 300.0, 212.0),
    panel=(-174.0, 174.0, 30.0, 319.0), opening=(-162.4, 162.4, 60.0, 306.7), tube=(-144.6, 144.6, 73.5, 291.1), recess=28.0,
    corner=5.6, r=9.0, bulge=11.0, badge=(-140.4, -60.8, 34.3, 54.0), light=(27.5, 39.6), knobs=((77.0, 31.2), (126.7, 31.2)), knob=14.6,
    knob_out=13.0, plinth=173.0)
MONITOR_STRIP = (12.0, 60.0)                     # the foot of its front, up to the opening, which `strip` prints finer: its badge is there
STAND_HIGH = 69.0                                # the stand it's on

AT = dict(deck=(176.0, 50.0, 0.0), monitor=(0.0, 227.0, STAND_HIGH))

COLOURS = dict(case="#403F42", front="#353F41", fin="#454548", groove="#313135", hollow="#3C3C40", key="#C8C6BC", keyside="#B6B4AB",
               keyfront="#B2B6A9", ink="#2B2A2A", sign="#8B8A88", fkey="#85868A", arrow="#8E8E8E", well="#171C1D",
               dark="#0F0F10", white="#EDEDEA", lit="#FF3A2C", unlit="#6A1A16", deck="#3E3D41", plate="#B4B4B6",
               band="#36363A", piano="#A3A19D", pianofront="#83827F", sticker="#E08A2A", cassette="#1D1D21", frame="#66686C",
               framefront="#57666A", panel="#2A3A3D", opening="#232C2F", knob="#283231", metal="#A8A8A6", gold="#B49A5C", shelf=monitor_stand.COLOUR)

# The front of a part is printed greener than its top (front, keyfront, framefront, panel, opening, well), as the launcher's
# light reddens it there.

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1675, 1040), fkeys=(1683, 0, 360, 336), fronts=(0, 1048, 2000, 104), deck=(0, 1160, 760, 600), monitor=(768, 1160, 500, 457),
               cassette=(1276, 1160, 500, 318), right=(1276, 1486, 520, 165), left=(1276, 1659, 520, 165), back=(0, 1768, 737, 143),
               strip=(0, 1912, 1005, 134))
SWATCHES = {name: (790 + 52 * (k % 9), 1645 + 50 * (k // 9)) for k, name in enumerate(COLOURS)}


def front_cells():
    """The keys whose fronts have a legend, each with its cell in REGIONS["fronts"], (x, y, w, h) pixels."""
    fx, fy, fw, _ = REGIONS["fronts"]
    cw, ch = FRONT_CELL
    across = fw // cw
    return {name: (fx + cw * (k % across), fy + ch * (k // across), cw, ch) for k, name in enumerate(FRONTS)}


HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A word's loops, [(x, down)], from plus4_lettering.svg, in the badge's millimetres from its top left corner."""
    if not _PATHS:
        with open(os.path.join(HERE, "plus4_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS.get(name, [])


# The badge's 37 stripes: the first one's left, their pitch, width, top and foot; how many there are of each colour, left to right.
STRIPES = dict(x=60.77, pitch=1.613, w=0.73, y=(3.02, 7.55),
               colours=[("#1E9FF0", 5), ("#3FBE3A", 7), ("#EDE93E", 16), ("#F47A14", 3), ("#E8152F", 6)])

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 360                   # 12 s
EJECT = (4, 306)               # EJECT pressed, and the lid opens
LID_OPEN = ((8, 18), (308, 318))
LID_SHUT = ((48, 56), (338, 348))
TAPE_IN = (14, 23, 30, 44)     # appears, level; tips up as it slides into the lid; home
LOAD = (60, 64, 68, 72)        # L, O, A, D
RETURN = (77, 163)
PRESS_PLAY = 80                # PRESS PLAY ON TAPE
PLAY = (90, 94)                # PLAY goes down, and stays down
BLANK = 96                     # the screen blanks while the tape is read
FOUND = 112                    # FOUND ODYSSEY
CBM = 124                      # the Commodore key loads it
BLANK_2 = 128
READY = 146
RUN = (150, 154, 158)          # R, U, N
TITLE = 166
GAME = 196
UP = ((200, 214), (250, 262))  # the cursor keys held, from and to
DOWN = ((222, 240), (272, 288))
RIGHT = ((208, 226),)
LEFT = ((254, 270),)
RESET = 300                    # the reset button, on its right side: BASIC again
STOP = 300                     # STOP lets PLAY up
TAPE_OUT = (318, 330, 338)     # slides out; gone

# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX = (320, 200)        # the TED's picture, in its border as the Commodore 64's card's monitor shows one
FRAME_PX, PICTURE_AT = (384, 272), (32, 36)
SCREEN_PX = (800, 600)         # the video's frames and the glass's still
