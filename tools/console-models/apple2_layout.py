"""The Apple II card's measurements, shared by apple2_print.py (which draws its printing), apple2_screens.py and
apple2_video.py (which draw the monitor's picture), and apple2_computer.py and apple2_devices.py (which build the machines
for apple2.py). Plain Python: Blender's Python imports it too.

The set: an Apple IIe (the Enhanced one, UK layout), two Disk II drives on its lid and a Monitor II on them. Everything is
measured from photographs whose cameras were solved with the machines' own points:

- The computer: the Bibliotheque nationale de France's five (Wikimedia Commons, public domain: from above, in front, behind
  and each end), solved together (medians 0.2 to 1.7 pixels of 1,920). Scaled between its keys' 19.05 mm pitch and Museums
  Victoria's 383 mm across, which are 0.6% apart: 112.7 mm high. The UK keys' legends and the power light's window are from
  four more photographs on Commons (CC BY and CC BY-SA, only measured).
- A drive: two of the library's and one from the front (medians 0.7 to 3.0), scaled to 155.6 mm across, the size an owner
  and a museum give; its flap's two positions from the library's photographs of it open, shut and with a disk half in.
- The monitor: seven (Apple Rescue of Denver's and the CRT Database's, medians 0.6 to 2.3 of 800 to 1,325).
- The stack: a photograph of them all on Commons (Mystere Martin's, CC BY-SA, medians 1.3 to 4.2 of 2,048), which gives the
  monitor 377 mm across against the computer's 385, and where each stands.

Millimetres. The computer: x from its middle (left to right), y back from its front edge, z up from the table. Its deck is a
plane at SLOPE: a place on it is (x, s, h), s up the slope from y = 0 and h off it. A Key's top leans its own way in each
row (TOPS). A drive: x from its middle, y back from its front, z up from its case's underside. The monitor: the same, from
its front's foot. They stand at DRIVE["at"] and MONITOR["at"].

The words are apple2_lettering.svg's (`outlines`). Everything printed is one texture (ATLAS square, REGIONS, SWATCHES). The
glass's still, at VIDEO_PX, is a second one. The clip's timing is at the end.
"""

import math
import os
import re
from collections import namedtuple

# ---- The computer ----------------------------------------------------------------------------------------------------

HEIGHT, DEPTH = 112.7, 457.0
HALF = (190.4, 192.8)                           # half its width, at its front and at its back
CORNERS = (21.0, 17.0)                          # its corners' radii seen from above, the front's and the back's
CHAMFER = (5.0, 7.0)                            # its top edges' slant: in, and down
DECK, RISE = 58.6, 0.22                         # the deck's height at y = 0, and its rise
SLOPE = math.atan(RISE)
CREST, VALLEY, STEP, FOLD = 134.0, (143.0, 161.3), 166.1, 236.9     # along y: the deck's end, the channel before the lid, the
#                                                 lid's slope's foot, and where the lid levels
VALLEY_Z, STEP_Z = (85.8, 90.1), 97.0
UNDERCUT = (63.2, 7.8, 48.0)                    # the case's underside: level from this y back, at this height; its front's height
PLATE = 1.6                                     # the metal base under it


def top_z(y):
    """The height of the computer's top at y."""
    knots = [(0.0, DECK), (CREST, DECK + RISE * CREST), (VALLEY[0], VALLEY_Z[0]), (VALLEY[1], VALLEY_Z[1]), (STEP, STEP_Z),
             (FOLD, HEIGHT), (DEPTH + 50.0, HEIGHT)]
    for (y0, z0), (y1, z1) in zip(knots, knots[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return HEIGHT


def foot_z(y):
    """The height of the case's lower edge at y."""
    back, low, high = UNDERCUT
    return low if y >= back else low + (high - low) * (back - y) / back


LID = dict(x=((143.9, 149.6), (161.3, 149.8), (166.1, 150.8), (236.9, 150.8), (432.2, 149.8), (457.0, 149.0)), front=143.9)     # (y, x)
PANEL = dict(half=170.5, y=(256.0, 433.0), r=8.0)                 # the shallow panel let into its flat top
RECESS = dict(x=(-167.8, 167.6), y=(20.6, 116.6), r=6.0)          # and the one round its keyboard
VENTS = dict(first=254.0, last=430.4, count=18, width=4.6, foot=77.7, reach=13.8)    # each side's slots; how far they run in over the top
BADGE = dict(apple=(-139.85, -77.85), model=(-75.7, -51.2), y=(179.25, 203.95), r=2.0)
WORDS = dict(rainbow=((-135.4, -118.7), (181.45, 201.5)), apple=((-120.61, -82.5), (185.36, 197.32)),
             iie=((-71.57, -57.45), (187.35, 197.37)))            # each one's ends across, and its foot and top, y

# The back: what each opening is, its middle x and z seen from behind, left to right.
BACK_PANEL = dict(x=(-150.0, 150.0), z=(9.0, 86.0))
POWER_PANEL = dict(x=(77.0, 149.0), z=(9.0, 55.0))

# ---- The keyboard ----------------------------------------------------------------------------------------------------

U = 19.05                                       # a key's pitch
MAIN = -138.6                                   # the block's left edge
FEET = {5: 22.6, 4: 41.7, 3: 60.7, 2: 79.8, 1: 98.8}              # each row's front edge, up the slope
WELL = dict(x=(-139.2, 139.4), s=(22.4, 120.4), deep=11.0)
RESET = dict(x=(143.6, 160.0), s=(101.4, 118.0), well=(142.4, 161.6, 100.0, 120.2), deep=5.8)
SIDE = 3.0                                      # how far a key's sides lean in, foot to top
# Each row's top, in its key's own frame: (its front's distance from the foot's front, its height), and the same for its back.
TOPS = {5: ((1.6, 9.2), (14.4, 8.2)), 4: ((1.8, 10.4), (14.8, 7.6)), 3: ((1.8, 9.8), (14.8, 8.6)), 2: ((1.8, 9.6), (14.8, 8.8)),
        1: ((1.8, 9.8), (14.8, 9.2))}
SKIRT = 7.4                                     # how far a key's foot is under the deck

Key = namedtuple("Key", "name x row w legend")  # x: its left edge, w: its width in units


def _row(row, start, items):
    keys, x = [], MAIN + start * U
    for name, w, legend in items:
        keys.append(Key(name, x, row, w, legend))
        x += w * U
    return keys


RETURN = (13.5, 13.75, 14.5)                    # Return's left edges, in its upper row and its lower, and its right edge, in units
LIGHT = Key("light", MAIN + 2 * U, 5, 1.0, "Enhanced")            # the power light's window, among the keys


def keyboard():
    """Every key but Return and Reset."""
    pairs = lambda text: [("k" + p[-1], 1.0, p[:-1] + "\n" + p[-1]) for p in text.split()]  # noqa: E731
    letters = lambda text: [(c.lower(), 1.0, c) for c in text]  # noqa: E731
    return (_row(1, 0.0, [("esc", 1.0, "Esc")] + pairs("!1 @2 £#3 $4 %5 ^6 &7 *8 (9 )0 _- +=") + [("delete", 1.5, "Del")])
            + _row(2, 0.0, [("tab", 1.5, "tab")] + letters("QWERTYUIOP") + pairs("{[ }]"))
            + _row(3, 0.0, [("control", 1.75, "Ctrl")] + letters("ASDFGHJKL") + pairs(":; \"' ~`"))
            + _row(4, 0.0, [("lshift", 1.25, "shift")] + pairs("|\\") + letters("ZXCVBNM") + pairs("<, >. ?/") + [("rshift", 2.25, "shift")])
            + _row(5, 0.0, [("caps", 2.0, "caps")])
            + _row(5, 3.0, [("open_apple", 1.0, "open"), ("space", 5.5, ""), ("solid_apple", 1.0, "solid")]
                   + [(name, 1.0, name) for name in ("left", "right", "down", "up")]))


# ---- The Disk II -----------------------------------------------------------------------------------------------------

DRIVE = dict(
    size=(155.6, 222.0, 92.5), at=((-104.6, 247.0), (104.6, 247.0)), feet=3.0,
    panel=dict(half=75.8, z=(3.4, 91.0), r=2.5, y=1.2),           # its black front, let into the case
    band=dict(z=(46.5, 61.3), out=-1.6), slot=dict(half=68.5, z=(52.2, 57.8), deep=150.0), lip=(71.0, 49.2, 5.0),
    gap=dict(x=(-19.9, 19.5), z=(21.9, 85.2), deep=36.0),         # the flap's opening, and the finger's hollow under it
    ramp=((1.2, 21.9), (4.0, 23.6), (20.0, 52.1)),                # the hollow's floor, (y, z)
    flap=dict(x=(-19.6, 19.2), z=(46.9, 84.9), thick=2.4),
    lamp=(-46.8, 26.3, 2.7), hole=4.2,                            # IN USE's light: its middle and its radius, and its hole's
    vents=dict(first=113.0, last=195.9, count=9, width=3.6, foot=64.0, reach=14.0),
    panels=((-53.5, 53.0, 113.0, 197.0), (-53.5, 53.0, 16.0, 94.0)))             # the two let into its top: x and y
FLAP_IN, FLAP_DOWN = 30.0, 2.8                  # open, it lies level: how far in its top edge has gone, and how far down
DRIVE_WORDS = dict(disk_ii=((-70.54, -43.39), (8.93, 16.84)), rainbow=((37.0, 58.3), (10.1, 36.3)), number=(-71.0, -59.4, 75.2, 77.8),
                   digit=(-55.4, -53.2, 73.4, 80.8), use=(-70.3, -60.7, 24.4, 27.2), arrow=(-57.9, -53.5, 23.6, 28.4), patch=(-75.6, -47.0, 62.0))

# ---- The Monitor II --------------------------------------------------------------------------------------------------

MONITOR = dict(
    at=(0.0, 254.0), half=188.4, tall=275.0, r=3.0,               # its front's middle, in the computer's (x, y)
    front=27.2, case=((134.4, 275.0), (198.0, 143.2), (204.9, 9.0)), low=3.0,    # the front's depth; behind it, (y, z) down its back
    window=dict(x=(-171.4, 135.8), z=(18.2, 257.0), deep=30.0),   # the opening the screen's surround stands in
    surround=dict(gap=2.6, out=6.0, slant=8.0),                   # how far off its edges, how far out, and its rim's slant
    opening=dict(x=(-156.0, 122.0), z=(31.0, 240.0)), tube=dict(x=-19.5, z=136.0, size=(252.0, 193.0), r=20.0, swell=6.0, deep=19.0),
    glass=dict(size=(262.0, 203.0), bulge=10.0),
    strip=154.9, notch=dict(x=(162.6, 182.0), z=266.4, deep=9.0), light=(166.6, 174.4, 268.0, 273.6),
    signs=((172.0, 253.5), (172.0, 134.5)), badge=(164.6, 180.0, 13.0, 28.4),
    knob=dict(y=(9.0, 26.0), z=(123.0, 145.0), out=1.6),
    housing=dict(x=(-142.7, 86.8), z=(100.6, 181.8), y=307.0))    # the box standing out of its back

# ---- The floppy ------------------------------------------------------------------------------------------------------

DISK = dict(size=133.35, thick=1.6)
SEAT = (DRIVE["at"][0][0], DRIVE["at"][0][1] + 8.0 + DISK["size"] / 2, HEIGHT + DRIVE["feet"] + 54.4)       # its middle, when it's in

# ---- The printing ----------------------------------------------------------------------------------------------------

# `front` is the case's colour for the faces towards the viewer: the launcher's lights redden those, so it leans to green, as the
# drives' blacks and the surround do.
COLOURS = dict(case="#C6BE9F", front="#C0C79C", key="#99906F", key_side="#898162", well="#6B6450", space="#988D6C", space_side="#857A5C",
               base="#5E5547", badge="#6A6356", white="#ECEBE6", ink="#33312B", black="#1B1B1D", panel="#25312E", rough="#30332F",
               ledge="#3A3029", inside="#0E0E10", surround="#969B76", wall="#8F8664", gap="#4A4536", housing="#8F8D78", lens="#D6D8BE",
               green="#7CFF5A", unlit="#5A1216", red="#FF3A2C", jacket="#1E1E21", metal="#A9A8A2", vent="#6B6656")
RAINBOW = ("#5DB04A", "#F5C32F", "#EE7F2D", "#DB3B44", "#A64B9E", "#3E9BD8")       # the badge's bands, top to bottom
BANDS = (3.62, 4.90, 6.17, 7.45, 8.73)          # where they meet, in the lettering's units
ATLAS = 2048
TOP_BACK = 250.0                                # where the top's sharp region ends and the lid's starts, y
REGIONS = dict(top=(4, 4, 1388, 900), rear=(1402, 4, 606, 444), lid=(1402, 458, 580, 312), drive1=(4, 914, 700, 418), drive2=(714, 914, 700, 418),
               strip=(1424, 780, 116, 830), disk_top=(1552, 780, 300, 300), disk_bottom=(1552, 1090, 300, 300), side=(4, 1342, 1004, 250),
               drive_side=(1018, 1342, 396, 166), back=(4, 1602, 770, 226), housing=(784, 1602, 352, 124), drive_top=(1146, 1620, 232, 332))
SWATCHES = {name: (1408 + 44 * (k % 9), 1642 + 44 * (k // 9)) for k, name in enumerate(COLOURS)}

HERE = os.path.dirname(os.path.abspath(__file__))
_PATHS = {}


def outlines(name):
    """A word's or the apple's loops, [(x, down)], 10 high, from apple2_lettering.svg."""
    if not _PATHS:
        with open(os.path.join(HERE, "apple2_lettering.svg"), encoding="utf-8") as f:
            for key, d in re.findall(r'<path id="([^"]+)" d="([^"]*)"', f.read()):
                _PATHS[key] = [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()]
                               for loop in d.split("z") if loop.strip()]
    return _PATHS[name]


# The video's frames and the glass's still: hi-res's 280 x 192 pixel for pixel, in the dark border the stack's photograph shows round it.
PICTURE = (280, 192)
VIDEO_PX = (328, 232)
PICTURE_AT = (24, 18)

# -- The focused clip, in frames at FPS --------------------------------------------------------------------------------

FPS = 30
LENGTH = 480                     # 16 s
FLAP_UP = (8, 18)
DISK_IN = (14, 24, 34, 44, 60)   # the floppy appears in front of drive 1; shows its label; levels at the slot; slides in
FLAP_SHUT = (62, 71)
BOOT = 82                        # Control, Open Apple and Reset
READS = ((92, 160), (372, 392))  # IN USE lit
CLEAR = 88                       # the screen blank, then the banner again, then hi-res, its lines arriving
BANNER = 96
LOADING = (112, 158)
START = 196                      # the space bar starts the game
PLAY = 202
RESET_AGAIN = 360
QUIT = 366
FLAP_AGAIN = (392, 402)
DISK_OUT = (402, 424, 436, 446)  # it slides out; lifts, showing its label; is gone
FLAP_LAST = (450, 459)
FIRE = (214, 236, 258, 280, 302, 322, 342)
STEER = dict(right=((206, 222), (262, 290), (330, 346)), left=((232, 254), (298, 322)))
