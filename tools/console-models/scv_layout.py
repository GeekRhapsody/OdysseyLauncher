"""The Super Cassette Vision card's measurements and what its two scripts share: scv_print.py draws the texture, scv.py builds the model. Plain Python.

Epoch's grey Super Cassette Vision of 1984 (not the pink Lady's Set, nor Yeno's French one). Millimetres: x from the console's middle, y back from its front, z up
from the table. Everything is measured from Evan-Amos's photographs on Wikimedia Commons (public domain): eight of the console, their cameras solved together (medians 1.0 to
3.1 pixels of 1,920), and one with its flap open; the controller from three with both plugged in. No size is published. The scale is from the photographs of its inside: the pins of two of its
chips, 2.54 mm apart, make it 252 and 255 mm wide, and its RF socket then comes out at the usual 8.3 mm.

The console: an upper shell whose top is level behind and falls 11 degrees in front (TOP), over a base that is set in and cut away under the front. Between two cheeks the front is a
bay, deep enough for both controllers and their cords, under a clear smoked flap (FLAP) that carries the case's line on, bent where it bends. The panel (PANEL) is one printed sheet;
in it stand the cassette's frame, POWER's slide, RESET and PAUSE, and the SELECT keys in their tray.

A controller (PAD), in its own frame: x from its middle, v from its cord's end down to its foot, z up from what it lies on.

One texture (ATLAS square): REGIONS are windows of the model, VIEWS says which (x0, x1, y0, y1), and SWATCHES colour plain parts.
"""

import math
import os
import re

HALF, HEIGHT, DEPTH = 127.2, 45.0, 200.0
BEND = 64.9                                                 # where the top starts to fall
TOP = [(0.0, 32.6), (BEND, HEIGHT), (DEPTH, HEIGHT)]        # (y, z), the front to the back
RIM, SEAM = 18.3, 24.3                                      # the upper shell's lower edge, the joint round it
EDGE = 3.6                                                  # how round its edges are
BASE = dict(half=124.6, front=(12.9, 2.9), back=199.0, round=2.4)      # its front leans out from the foot to the rim

CHEEK = 118.6                                               # the bay's sides: the cheeks' inner faces
LIP = dict(top=27.4, deep=5.0, notch=(20.0, 25.6), low=21.6)           # the bay's front wall; the cords' two notches in it
BAY = dict(back=88.8, floor=2.6)
FLAP = dict(half=118.2, line=[(87.4, 45.1), (65.2, 45.1), (0.1, 32.7), (-0.3, 27.7)], thick=2.2, pin=(86.2, 43.4), open=110.0)       # back edge, bend, front edge, skirt
CLAMP = dict(half=19.5, y=(61.0, 88.8), top=17.0)           # the block that holds both cords, in the bay's middle

PANEL = dict(half=118.4, y=(91.6, 161.9))
GREEN = (154.9, 160.3)                                      # the green stripe
GREY = (-107.8, 15.9, 96.8, 138.7)                          # the grey sheet round the cassette
RULE = (-107.8, 15.9, 142.8)                                # the orange line
SLOT = dict(frame=(-104.9, -25.6, 102.6, 133.4), hole=(-101.6, -28.9, 109.6, 127.8), proud=0.6, flaps=41.8, middle=118.4, tongue=(-79.5, -52.0, 124.9))
SWITCH = dict(frame=(24.7, 49.6, 138.5, 150.5), hole=(26.1, 48.1, 140.2, 148.9), floor=41.6, knob=(31.2, 36.8), travel=6.2)
RESET = dict(frame=(24.7, 49.6, 116.9, 128.0), hole=(26.1, 48.1, 118.4, 126.4))
PAUSE = dict(frame=(24.7, 49.6, 99.9, 110.8), hole=(26.1, 48.1, 101.4, 109.4))
BUTTON = 44.4                                               # how high RESET and PAUSE stand
TRAY = dict(frame=(62.9, 107.8, 96.5, 153.5), hole=(65.2, 105.6, 98.8, 151.2), floor=42.8)
KEYS = dict(x=(72.6, 85.4, 98.2), y=(143.9, 131.0, 118.0, 105.0), top=(7.4, 6.7), foot=(9.2, 8.6), height=45.2)
LEGENDS = (("7", "8", "9"), ("4", "5", "6"), ("1", "2", "3"), ("0", "cl", "en"))
VENTS = dict(half=118.4, rows=[181.0 + 2.0 * k for k in range(8)], slits=[(-88.3 + 9.87 * k, -81.4 + 9.87 * k) for k in range(5)])

# The controller. Its size: 46.6 mm across the label in an owner's photograph of one beside the console, 47.3 in Evan-Amos's, which are put together from two photographs each (the
# controllers need a camera of their own, 5 to 8 degrees steeper); the first is kept, as its scale can be checked.
PAD = dict(half=28.0, long=(-1.6, 88.0), top=18.1, seam=7.4, cap=(-2.2, 22.3), tab=18.4, label=(23.3, 24.2, 37.5), band=((21.3, 24.2), (18.1, 31.0)), stick=59.5, ring=14.4,
           hole=8.0, ribs=[42.2 + 3.2 * k for k in range(12)], rib=20.0, lines=[5.4 + 2.2 * k for k in range(6)])
STICK = dict(boot=[(8.0, 17.6), (7.4, 18.6), (4.3, 21.4)], knob=[(4.3, 20.0), (4.9, 23.6), (5.5, 26.0), (5.5, 27.2), (5.1, 31.8), (4.3, 33.0)])
OUT = (-66.0, -86.0, 22.0)                                  # the 1P controller's middle in front of the console, and its turn
IN = (68.6, 59.6)                                           # the 2P controller's middle in the bay, its foot to the right
CORD = 2.4                                                  # the cords' radius

CART = dict(size=(71.0, 17.0, 66.0), out=42.0, label=(60.5, 31.5, 11.6), corner=2.6)       # an ordinary cartridge; how far it stands out; its label: width, down the front, over the top

YAW, PITCH = -15.0, 40.0


def bent(line, y):
    """The height of a bent line, (y, z) points, at y."""
    for (y0, z0), (y1, z1) in zip(line, line[1:]):
        if y <= y1 or (y1, z1) == line[-1]:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    raise ValueError(line)


def outlines(name):
    """A word's outlines from scv_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scv_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop]


# The light baked into the plastic: how the launcher's own lights leave it too even. (a direction, its power, how sharp)
AMBIENT = 0.70
LAMPS = (((0.10, 0.35, 0.93), 0.26, 3.0), ((-0.55, -0.60, 0.58), 0.08, 2.0), ((0.0, -1.0, 0.15), 0.12, 2.0))


def lit(n):
    """How much of its colour the plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / math.hypot(*lamp)) ** sharp
    return min(1.0, total)


COLOURS = dict(case="#E0DED6", seam="#A3A29E", base="#D9E1E1", bay="#D4D2CA", white="#E4E2DA", panel="#161617", green="#6FB03E", grey="#4B4B46", orange="#C8602E", dim="#8E5434",
               print="#E4E3DF", key="#57585A", button="#5E5D54", slotflap="#46494B", dark="#101011", smoke="#1A1A1C", clear="#1B1B20", edge="#2B2B30", pad="#E0DED6", cap="#DE7428", label1="#BE5733", label2="#4E93D6",
               band="#3B3F43", stick="#313234", cord="#D6D4CC", tie="#2A2A2B", cart="#C2222B", cartLabel="#17171A", yellow="#EFCB1F", metal="#A4A29C", black="#1B1B1C", line="#C4C3BF")

ATLAS = 2048
VIEWS = dict(top=(-127.0, 127.0, 88.0, 200.0), pad1=(-28.0, 28.0, -2.4, 88.4), pad2=(-28.0, 28.0, -2.4, 88.4), label=(-30.25, 30.25, 0.0, 43.1), back=(-76.0, 42.0, 6.0, 38.0), ribs=(-2.4, 88.4, 0.0, 18.2), cap=(-2.4, 22.6, 0.0, 5.0), wall=(0.0, 10.0, 17.0, 46.0), smoke=(-118.2, 118.2, 0.0, 94.3))
REGIONS = dict(top=(8, 8, 2032, 896), pad1=(12, 924, 474, 768), pad2=(510, 924, 474, 768), label=(1008, 924, 605, 431), back=(1008, 1379, 1003, 272), ribs=(1634, 934, 400, 90), cap=(1634, 1050, 250, 50), wall=(1634, 1126, 80, 232), smoke=(1008, 1675, 1003, 360))
SWATCHES = {name: (32 + 44 * (k % 22), 1730 + 44 * (k // 22)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
