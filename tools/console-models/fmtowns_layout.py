"""The FM Towns card's measurements, shared by its model (fmtowns.py), its print (fmtowns_print.py), its screens
(fmtowns_screens.py) and its video (fmtowns_video.py). Millimetres: x to the right from the tower's left side, y back from its
front, z up from the table.

Fujitsu's FM TOWNS 2F (November 1989) in Towns grey, with its display and its pad. The pad came in the box and the keyboard was
bought apart (Fujitsu's own table of the models); a mouse came too, a square one with this model, but no photograph of one was found.

The tower comes from six photographs whose cameras were solved together (medians 0.5 to 1.3 pixels): Wikimedia Commons' of a
2F, four of one with the same front in a shop in Akihabara, and a museum's of a later one in the same case. The recorded 150 x
400 x 328 mm give the scale; the floppy drives then come out 25.4 mm high, as real ones are. The display and the pad come from
three photographs of a whole set of the first model's, whose case, display and pad are the same but for the front's lower part and
the pad's FUJITSU, scaled by the tower beside them: the display's glass comes out 345 mm across the corners, a 14-inch tube's.

The CD door is hinged along its foot and its top falls towards you (a book of 1992 says so, and a video of a first model shows it,
at about 50 degrees, with the drive's hub in the opening behind it). The meter's ten lamps are seven green and three red (a
photograph of the panel's board); CD, the meter and POWER are lit green in photographs of running machines.

The display is drawn at DISPLAY["k"] of its size and set back: the computer is the star of its card.
"""

import math
import os
import re

# ---- The tower -------------------------------------------------------------------------------------------------------
WIDE, DEEP, HIGH = 150.0, 400.0, 328.0
CORNER, BROW = 5.0, 14.0                                 # its upright edges, and the round of its front into its top
SEAM = 232.2                                             # the top cover's joint across the front
FLOPPIES = dict(rim=(9.5, 143.0, 242.5, 311.5), inside=(20.5, 132.5, 247.2, 306.2), deep=12.0, x=(22.5, 126.0), z=(279.6, 248.0),
                high=25.4, out=1.2, strip=(127.0, 131.6))       # the bay's sides, foot and top at the front and inside; the drives
MAKER = (14.0, 32.4, 315.0, 319.6)                       # FUJITSU: its sides, its foot and top (its loops go above)
OPEN = (127.7, 216.6, 6.7)                               # the OPEN button

DOOR = dict(x=(9.6, 142.6), z=(76.8, 200.8), arch=(38.0, 114.4), r=64.3, thick=4.5, gap=-0.12, deep=26.0, opens=50.0)
DISC = (76.2, 149.0)                                     # the middle of the door's ring, and of the disc
RING, HUB = 54.7, 26.9                                   # the black ring's radius, and the grey disc's in it
WINDOW = (33.0, 49.5, 90.0, 224.0)                       # the ring's clear part: its radii, and from where to where (degrees)

PANEL = (8.8, 142.3, 36.3, 72.0)                         # the thin line round the controls
CD = (22.4, 40.4, 60.0, 65.6)                            # the CD sign
METER = (59.3, 126.2, 62.5, 64.7)                        # the meter's slot
VOLUME, POWER = (55.6, 92.0, 41.4, 51.6), (104.3, 135.4, 41.3, 51.4)
LAMP = (109.4, 54.4)
KEYBOARD_JACK, MIC, PHONES = (21.5, 15.7), (41.4, 14.5), (57.1, 14.4)
PORTS = ((77.0, 104.5, 7.5, 23.4), (110.7, 138.8, 7.5, 23.4))

SIDE_PANEL = (25.6, 383.0, 26.6, 301.0, 8.0)             # the side's big panel: y, z, and its corners' radius
SPEAKER = (90.3, 144.5, 180.4, 232.6)                    # the first and last holes' middles, 11 by 11
SIDE_NAME = (149.0, 294.0, 155.0, 177.6)                 # FM TOWNS on the side: its sides, its foot and top
KNOB, SCREW = (71.4, 71.6, 7.4), (185.0, 18.9, 3.4)

VENTS = [73.0 + 6.1 * k for k in range(6)]               # the top's slots, y
VENTS_X = (22.0, 138.0)
HANDLE = (62.6, 95.2, 124.0, 304.0)                      # the long plate over the memory card's slot, on top

# ---- The display, its own millimetres from the middle of its front's foot -------------------------------------------------
DISPLAY = dict(k=0.68, at=(-131.0, 34.0), half=180.0, foot=38.0, high=345.0, deep=390.0, glass=(-139.0, 139.0, 101.5, 305.5),
               frame=(-154.0, 154.0, 88.0, 318.0), sunk=13.0, bulge=6.0, bow=9.0, seam=73.0)
SWITCH = (147.0, 52.0, 28.0, 10.0)                       # POWER: its middle, its size

# ---- The pad ------------------------------------------------------------------------------------------------
PAD = dict(at=(-106.0, -62.0), turn=6.0, wide=128.0, deep=54.0, high=13.0, cross=(-36.0, -1.0), a=(40.0, -5.0), b=(23.5, -5.0),
           select=(19.5, 10.5), run=(33.5, 10.5))

# ---- The CD ----------------------------------------------------------------------------------------------------------------
CD_R, CD_HOLE, CD_LABEL, CD_THICK = 60.0, 7.5, (20.0, 58.5), 1.2
CD_AT = 7.0                                              # its face behind the tower's front, on the hub
CD_WAIT = (0.0, -118.0, 134.0)                           # where it appears, over the open door, from its place on the hub

# ---- Colours -------------------------------------------------------------------------------------------------------------
COLOURS = dict(case="#5D6167", front="#6F776A", top="#6C6D6C", side="#5D6167", leftward="#687068", brow="#686E6C", bay="#677063",
               drive="#73725A", drive_top="#7A7868", dark="#141515", cavity="#1B1D1E", key="#2B2E2C", green="#34BE7C", white="#D8DAD6",
               blue="#7FB2E8", ring="#0B0C0D", hub="#6A7367", steel="#8E918C", lens="#2C4433", lit="#7CFF3C", red="#FF4A32",
               display="#5E6264", display_front="#687065", display_top="#686966", recess="#5E675B", glass="#0B0D0F", foot="#262C30",
               pad="#7C7E6E", pad_side="#75786C", pad_key="#262826", plug="#26282A",
               cable="#303335", disc="#C4C8CC", spindle="#9A9D9C", inner="#50585A")

# ---- The atlas: a region shows a box in millimetres -------------------------------------------------------------------------
ATLAS = 2048
FRONT_BOX = (0.0, WIDE, 0.0, HIGH)
SIDE_BOX = (0.0, DEEP, 0.0, HIGH)
TOP_BOX = (0.0, WIDE, 0.0, DEEP)
DISPLAY_BOX = (-180.0, 180.0, 38.0, 345.0)
CD_BOX = (-60.0, 60.0, -60.0, 60.0)
PAD_BOX = (-65.0, 65.0, -28.0, 28.0)
REGIONS = dict(front=(4, 4, 800, 1750), side=(808, 4, 1000, 820), top=(808, 828, 382, 1018), back=(1194, 828, 270, 590),
               display=(1468, 828, 576, 491), disc=(1468, 1323, 330, 330), dim=(1194, 1422, 270, 270), pad=(1468, 1657, 340, 146), left=(1194, 1696, 270, 221), sign=(1812, 1559, 232, 72), display_side=(1812, 4, 232, 820))
SWATCHES = {name: (836 + 44 * (k % 27), 1941 + 44 * (k // 27)) for k, name in enumerate(COLOURS)}
DISPLAY_SIDE_BOX = (0.0, 390.0, 38.0, 345.0)

# ---- The screen ----------------------------------------------------------------------------------------------------------
GAME = ("Canopy Runners (Europe)", "megadrive")          # a made-up game (tools/made-up-games)
GAME_PX, SCREEN_PX = (320, 224), (656, 480)              # the game's picture, twice its size on the glass

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------------
FPS = 30
LENGTH = 330                   # 11 s
OVER = 150                     # the game's played until here
OPENS = (156, 176)             # OPEN pressed at the first, the door down at the second
TAKEN = (178, 188, 202)        # the CD comes off the hub, waits, goes
COMES = (206, 214, 220, 238)   # a CD appears, waits, goes in until
SHUTS = (240, 254)             # the door swings up and shuts
READS = (258, 296)             # the CD sign is lit
LOGO, TITLE = 264, 292         # the start-up panel; the game's title
PRESSES = dict(right=((16, 30), (62, 80), (108, 126)), left=((38, 54), (88, 100)), a=((31, 36), (81, 86), (127, 132)), b=((55, 60), (101, 106)))
SPIN = 4                       # the turns the CD makes in the drive while the game is played, and after


def door_outline(gap=0.0):
    """The CD door's outline, (x, z), anticlockwise from its foot's left end, drawn in by gap."""
    (x0, x1), (z0, z1), (a0, a1) = DOOR["x"], DOOR["z"], DOOR["arch"]
    cx, cz, r = DISC[0], DISC[1], DOOR["r"] - gap
    top = z1 - gap
    points = [(x0 + gap, z0 + gap), (x1 - gap, z0 + gap)]
    points += [(x1 - gap - 3.0 + 3.0 * math.cos(a), top - 3.0 + 3.0 * math.sin(a)) for a in (math.radians(30 * k) for k in range(4))]
    start = math.degrees(math.asin((top - cz) / r))
    points += [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in (math.radians(start + (180 - 2 * start) * k / 16) for k in range(17))]
    points += [(x0 + gap + 3.0 + 3.0 * math.cos(a), top - 3.0 + 3.0 * math.sin(a)) for a in (math.radians(90 + 30 * k) for k in range(4))]
    return points


def window_outline(grow=0.0, steps=16):
    """The ring's clear part, (x, z) from the disc's middle, anticlockwise."""
    r0, r1, a0, a1 = WINDOW
    arc = lambda r, b0, b1: [(r * math.cos(a), r * math.sin(a)) for a in (math.radians(b0 + (b1 - b0) * k / steps) for k in range(steps + 1))]  # noqa: E731
    return arc(r1 + grow, a0, a1) + arc(r0 - grow, a1, a0)


HERE = os.path.dirname(os.path.abspath(__file__))


def lettering(name):
    """A name's loops, [(x, down)] over its height, from fmtowns_lettering.svg (`fm`, `fujitsu`)."""
    with open(os.path.join(HERE, "fmtowns_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'<path id="{name}" d="([^"]*)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()] for loop in d.split("z") if loop.strip()]
