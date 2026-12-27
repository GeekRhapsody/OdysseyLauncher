"""The Panasonic FZ-1's measurements, shared by threedo_print.py (which draws its printing), threedo.py and threedo_pad.py
(which build it). Plain Python: Blender's Python imports it too.

The FZ-1 R.E.A.L. 3DO Interactive Multiplayer (1993) and its FZ-JP1X controller. Millimetres: x from the console's middle (left
to right), y back from the front pods' front, z up from the table. Solved from Evan-Amos's four corner photographs on Wikimedia
Commons (public domain): one adjustment gave the front two's cameras with the case, to 0.9 pixels (median) of 1,920; the shape
then met the back two, which it hadn't seen. Scaled to 284 mm wide it comes out 267 deep and 88 high: the size Panasonic's
technical guide gives (284 x 268 x 88). The controller, 173 mm wide, is measured where it lies on one table with the console in a
museum's photograph (Commons), its details from the bundle's photograph there.

The console: a body on a fluted pod at each corner, the pods running up into its top, each flute 12 degrees round; on the top a
raised plate, Panasonic sunk into it over R.E.A.L.; in the front the disc tray's door over a flat strip with the marks, the light
guides of READY and ACCESS along the strip's top edge, and the CONTROLLER port set back under it; POWER and OPEN/CLOSE bronze bars
round the front pods; vents down both sides, the video cartridge's door in the right one, the sockets at the back.

Two textures: `print` (ATLAS square: REGIONS, each a window of the case in VIEWS, and SWATCHES) and `disc` (the CD's label).
"""

import math
import os
import re

WIDTH, DEPTH = 284.0, 267.2
POD = dict(r=34.9, flute=0.95, step=12.0, foot=8.5)        # the pods' radius; how deep a flute is and its degrees; the foot under them
FOOT = ((34.3, 8.5), (34.3, 7.4), (33.8, 3.6), (32.8, 1.0), (31.6, 0.0))      # the foot's radius and height, from the flutes down
POD_X = WIDTH / 2 - POD["r"]
PODS = [(sx * POD_X, y) for y in (POD["r"], DEPTH - POD["r"]) for sx in (-1, 1)]
SIDE, FRONT = 135.6, 5.4                                   # the walls between the pods: x, and y (the back one as far in)
DECK, EDGE = 82.4, 0.8                                      # the top's height, and how much its edge is rounded
SEAM = 53.5                                                 # where the two halves of the case meet
LOW = dict(front=12.7, side=130.5, top=28.6, bottom=11.5)   # the walls set back below z = top: their y and x; the underside
PLATE = dict(x=121.3, y=(20.4, 245.0), r=24.0, z=86.2, crown=1.6, flare=1.6)  # the raised plate: its outline at its top edge
NAME = dict(at=(0.0, 136.6), width=134.4, deep=1.7)         # Panasonic, sunk into the plate
DOOR = dict(x=65.7, z=(56.0, 79.5), hole=(67.0, 54.4, 80.0), out=0.1, deep=14.0)  # the tray's door; its hole in the front
STRIP = dict(x=86.3, z=(28.6, 52.3), lean=1.2)              # the flat strip with the marks; its top edge leans back up to the seam
LIGHTS = dict(ready=(-86.3, -62.6), access=(62.6, 86.3), z=(52.35, 54.3))    # the light guides, each a bar the length of its window
PORT = dict(at=(32.8, 20.6), top=17.2, bottom=13.6, h=12.4, deep=6.0)         # the CONTROLLER port, a D
TABS = dict(r=(33.0, 37.2), z=(49.6, 57.2), half=25.5)      # POWER and OPEN/CLOSE, each round its pod's front
RAIL = dict(z=(54.8, 59.0), out=0.7)                        # the bar along each side, over the seam
VENTS = dict(z=(60.4, 75.4), width=3.1, first=69.0, step=5.95, group=5, apart=35.6, groups=4)    # down each side
LOW_VENTS = ((33.0, 48.4, 109.6), (13.6, 23.0, 100.6))      # more down the left side: z, z and the first one's y, nine of each
MOVIE = dict(door=(79.0, 189.0, 28.6, 33.4), notch=(124.6, 142.6, 31.6, 38.0))   # the right side's door for the video cartridge
TRAY = dict(x=61.5, depth=138.0, z=(57.6, 62.0), well=(66.0, 60.7), sunk=1.6, travel=132.0)
DISC = dict(r=60.0, hole=7.5, thickness=1.2)

# The controller, in its own frame: its bosses' middles on y = 0, z up from the table.
PAD = dict(boss=54.2, top=24.6, middle=18.4, r=33.6, back=(42.0, 157.0), front=(-25.3, 3.2 / 900.0),
           rims=((27.0, 0.0), (31.6, 2.4), (33.6, 8.0), (33.3, 14.0), (32.8, 19.0), (31.9, 22.0), (30.4, 23.9), (28.4, 24.6)),
           slab=((9.0, 0.0), (3.4, 1.8), (1.2, 6.0), (0.7, 10.0), (1.1, 14.0), (2.0, 16.8), (3.8, 18.2), (5.0, 18.4)),
           ring=(-47.2, 5.9, 20.0, 14.6), dpad=dict(r=13.9, arm=8.4), abc=((39.7, -5.7), (54.2, 6.0), (69.2, 15.7)), abc_r=6.8,
           pills=((-13.1, 4.9), (13.1, 4.9)), pill=(9.6, 3.8), logo=(0.2, 25.3, 35.2), mark=(0.0, -8.6), jack=-4.2, wheel=16.7,
           shoulders=(36.0, 66.0), socket=13.0, lead=-24.0)
PAD_AT, PAD_TURN = (-61.0, -57.0), -14.0                    # where it lies, in front of the console and beside its plug, and how it's turned
CABLE = ((-58.0, -6.0, 3.4), (-30.0, -3.0, 2.6), (6.0, -2.5, 2.6), (44.0, -5.0, 2.6), (63.0, -20.0, 2.6), (61.0, -41.0, 2.6), (45.0, -49.0, 4.0))   # to its plug
CABLE_R = 2.3

YAW, PITCH = 20.0, 34.0                                     # the card's turn (its left side to the viewer) and tip

COLOURS = dict(case="#56575B", strip="#3A3A3E", door="#343438", dark="#131315", gold="#DCC98A", ink="#A9AAAE", ink_top="#C2C4C4",
               bronze="#8E7B69", taupe="#978B82", pad="#4E4F54", ring="#2A2B2F", red="#FF2A3C", green="#3CF06A", guide="#29292C")


# ---- Shapes ----------------------------------------------------------------------------------------------------------------------

def outlines(name, scale=1.0, at=(0.0, 0.0)):
    """A marking's outlines from threedo_lettering.svg: closed lines of (x, up) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "threedo_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [[(at[0] + x * scale, at[1] - y * scale) for x, y in loop] for loop in loops if len(loop) > 2]


def flute(angle):
    """The radius of a pod at an angle (degrees): a ridge every 12, hollow between them, one ridge on the corner's diagonal."""
    t = 2 * (((angle - 225.0) / POD["step"]) % 1.0) - 1
    return POD["r"] - POD["flute"] * (1 - t * t)


def arc(first, last, steps=4):
    """The angles round a pod's flutes from first to last (degrees), the ridges among them."""
    size = POD["step"] / steps
    k = math.ceil((first - 225.0) / size + 0.3)
    out = [first]
    while 225.0 + k * size < last - 0.3 * size:
        out.append(225.0 + k * size)
        k += 1
    return out + [last]


def plate_line(d=0.0):
    """The plate's outline from above, d outside its top edge, anticlockwise from its front's middle."""
    x, (y0, y1), r = PLATE["x"] + d, PLATE["y"], PLATE["r"] + d
    y0, y1 = y0 - d, y1 + d
    out = [(-60.0, y0), (0.0, y0), (60.0, y0)]
    for cx, cy, a0, side in ((x - r, y0 + r, 270, [(x, 90.0), (x, 135.0), (x, 180.0)]), (x - r, y1 - r, 0, [(60.0, y1), (0.0, y1), (-60.0, y1)]),
                             (r - x, y1 - r, 90, [(-x, 180.0), (-x, 135.0), (-x, 90.0)]), (r - x, y0 + r, 180, [])):
        out += [(cx + r * math.cos(math.radians(a0 + 11.25 * k)), cy + r * math.sin(math.radians(a0 + 11.25 * k))) for k in range(9)] + side
    return out


def plate_z(x, y):
    """The plate's height: its edge, and a slight crown to its middle."""
    y0, y1 = PLATE["y"]
    u, v = x / PLATE["x"], (y - (y0 + y1) / 2) / ((y1 - y0) / 2)
    return PLATE["z"] + PLATE["crown"] * max(0.0, 1 - u * u) * max(0.0, 1 - v * v)


# ---- The light in it ------------------------------------------------------------------------------------------------------------
# Dark plastic loses its shape on a dark grid, so the way each face turns to the light is baked in, by the photographs' own tones: the
# front about half as bright as the top, the flutes light on one side and dark on the other.
LAMPS = (((0.0, 0.25, 0.97), 0.36, 2.0), ((0.0, -0.42, 0.90), 0.34, 14.0), ((0.85, -0.52, 0.10), 0.40, 3.0), ((-0.80, -0.55, 0.20), 0.36, 6.0))
AMBIENT, LEVEL = 0.27, 1.0


def plastic(n):
    """How much of its colour the case's plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, LEVEL * total)


# ---- The textures ---------------------------------------------------------------------------------------------------------------
ATLAS, DISC_ATLAS = 1024, 512
VIEWS = dict(front=(-87.0, 87.0, 28.6, 52.3), pad=(-88.0, 88.0, -34.4, 42.6), back=(-88.4, 88.4, 11.5, 81.7), real=(-35.0, 35.0, 98.6, 113.5),
             door=(-24.0, 22.0, 63.0, 71.6), power=(-15.0, 15.0, -2.7, 2.7), open=(-15.0, 15.0, -2.7, 2.7), word=(45.0, 71.0, 13.4, 17.4))
REGIONS = dict(front=(0, 0, 1010, 138), pad=(0, 142, 986, 431), back=(0, 577, 598, 237), real=(602, 577, 420, 89), door=(602, 670, 322, 60),
               power=(602, 734, 208, 37), open=(814, 734, 208, 37), word=(602, 775, 182, 28))
SWATCHES = {name: (24 + 44 * (k % 22), 850 + 44 * (k // 22)) for k, name in enumerate((
    "case", "under", "seam", "strip", "door", "dark", "guide", "bronze", "taupe", "taupe_low", "pad", "ring", "metal", "cable", "plug", "red",
    "green", "tray", "silver", "name"))}

FPS = 30
LENGTH = 240                 # 8 s
