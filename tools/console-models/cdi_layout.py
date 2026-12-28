"""The Philips CD-i 220's measurements, shared by cdi_print.py (which draws its printing) and cdi.py (which builds it). Plain Python:
Blender's Python imports it too.

The CD-i 220, the best of Philips's 200 series, and its gamepad, plugged in at the front. Millimetres: x from its middle (left to right), y
back from the front's foremost line, z up from the table. Solved from Evan-Amos's photographs on Wikimedia Commons: five views of it, their
cameras from its keys, its vents and its corners (medians 0.5 to 1.4 pixels of 1,920), scaled to the manual's 420 mm across; it then comes
out 291 deep and 90 high (the manual's: 286 and 90). The front's profile is read off its ends and its grooves, the back's sockets off the
two views from behind.

What opens: the front's left end is a door that falls forward DOOR["opens"] degrees about a pivot by its foot, and the tray slides out over
it, both from a video of a 220 loading a disc, its camera solved from the keys. The flap under the display is down, as it is with a pad
plugged in: it turns a quarter about FLAP["pivot"] (from the photograph with the gamepad).

The gamepad, in its own frame: x across from its middle, y away from the player, from its ring's middle, z up from the table; its plan from a
photograph from above, its camera solved from the thumbpad's round ring. PAD_SCALE makes it 157 mm across, as standing on the table beside
the console in the photograph of both puts it; a CD-i 450 with the same pad gives 163 to 172, its cord's thickness about 125.

One texture (ATLAS square, REGIONS, each a window of the model in VIEWS, and SWATCHES).
"""

import math
import os
import re

HALF, DEEP, TOP, LOW = 210.0, 290.8, 90.3, 1.5              # the case: half its width, its back, its top, its underside
SEAM = 35.0                                                 # where the steel cover begins, behind the plastic front
BAND = dict(y=10.6, z=89.6, thick=1.5)                      # the strip along the front's top: its front edge, its height there, its lip

# The front's profile, (y, z) from its top down: a shallow curve. The groove along its foot
# (2 mm deep) is printed: cut, it broke into dashes in the grid.
PROFILE = ((10.4, 88.0), (6.2, 87.7), (4.2, 86.5), (3.0, 84.4), (1.5, 78.0), (0.9, 71.0), (0.3, 60.0), (0.0, 50.0), (0.1, 40.0), (0.35, 34.0), (0.5, 24.0),
           (0.6, 18.5), (1.5, 16.4), (4.0, 15.4))
FOOT = dict(back=27.0)                                      # the front stands clear of the table back to here
GROOVE = 0.55                                               # half the gap between the front's parts
PARTS = dict(door=(-210.0, -29.6), keys=(-29.6, 20.2), window=(20.2, 165.3), right=(165.3, 210.0))

DOOR = dict(thick=12.5, pivot=(14.8, 6.0), opens=51.0)
RECESS = dict(y=13.6, z=(16.0, 87.6), opening=(-178.5, -49.5, 55.4, 79.6), deep=150.0)      # the wall behind the door, and the tray's opening in it
TRAY = dict(x=(-177.0, -51.0), z=(56.6, 78.4), front=(14.4, 18.0), deep=148.0, bed=74.6, sunk=3.0, well=61.2, travel=138.0)
DISC = dict(r=60.0, hole=7.5, thickness=1.2, at=(-114.0, 81.0))

GLASS = dict(z=(43.2, 88.0))                                # the display's window
FLAP = dict(top=43.0, pivot=(13.45, 18.05), thick=10.4)
PORTS = dict(y=12.0, z=(14.6, 43.2), input=(55.6, 30.6, 7.2), phones=(81.6, 28.9, 3.6), volume=(108.2, 29.4, 5.0))     # the plate behind the flap: x, z, radius

# The keys, (x0, x1, z0, z1) of their openings; each stands KEY_OUT proud, KEY_GAP smaller all round.
KEYS = dict(previous=(1.8, 15.1, 70.0, 76.5), play=(1.6, 14.9, 52.7, 59.1), next=(1.7, 14.9, 36.3, 42.7), open=(-24.6, -11.4, 36.3, 42.7),
            on_off=(168.6, 207.9, 69.4, 76.2), pause=(169.2, 182.6, 35.6, 42.0), stop=(194.4, 207.8, 35.6, 42.0))
KEY_OUT, KEY_GAP = 1.7, 0.5

VENTS = dict(columns=((154.0, 165.6), (171.2, 182.9), (188.4, 200.0)), y=(93.5, 270.5), count=36, width=2.0)
SCREWS = ((69.5, 20.5), (218.5, 20.5))                      # the cover's screws, in each side: y, z

# The display, on the glass's plane: its characters' middles run from BASE by PITCH, their foot, their size; what else lights.
VFD = dict(base=70.2, pitch=7.95, foot=59.0, size=(4.9, 6.2), slant=0.2, play=73.4, disc=137.4)
SHOWN = dict(dashes=(80.0, 122.0, 56.5, 68.0), name=(80.0, 122.0, 56.5, 68.0), mark=(129.0, 146.0, 57.0, 71.0), play=(70.5, 77.5, 56.5, 68.0))     # the pieces of glass that light

# ---- The gamepad ------------------------------------------------------------------------------------------------------------------
PAD_SCALE = 1.05
PAD_MIDDLE = 38.6                                           # its middle, from the ring's middle, before scaling
# Its right half, before scaling (x from its middle), from its back's middle round to its front's: the shell, the raised part on it.
SHELL = ((0.0, 28.4), (22.0, 27.0), (42.0, 22.0), (57.0, 16.4), (64.0, 12.6), (69.4, 7.4), (72.4, 0.4), (74.0, -9.0), (74.7, -20.0), (74.0, -31.0), (71.4, -41.6), (67.0, -48.8),
         (61.4, -52.8), (55.6, -53.6), (49.0, -51.4), (42.0, -47.2), (30.0, -40.6), (15.0, -36.2), (0.0, -34.8))
RAISED = ((0.0, 29.6), (22.0, 28.0), (42.0, 23.0), (54.0, 19.4), (60.2, 16.0), (64.0, 10.6), (66.2, 2.0), (67.4, -10.0), (67.0, -22.0), (65.0, -31.6), (61.0, -36.4), (55.4, -37.6),
          (49.0, -35.4), (40.0, -31.0), (28.0, -26.6), (14.0, -23.8), (0.0, -23.0))
PAD_Z = dict(foot=0.0, seam=11.0, shoulder=17.0, shell=20.0, raised=25.0)
RING = dict(r=22.0, slope=16.5, disc=13.0, deep=1.6, high=2.6)                          # the thumbpad's: its ring's edge, where that slopes in, the pad
BUTTONS = dict(at=((20.0, -9.7), (33.3, -1.0), (46.4, 7.8)), r=6.6, slot=9.6, deep=1.4, high=2.4)
PAD_AT, PAD_TURN = (114.0, -94.0), 4.0                      # where its ring's line's middle stands on the card, and its turn
CORD_R = 2.1
CORD = ((104.0, -48.0, 9.0), (80.0, -39.0, 3.4), (44.0, -41.0, 2.4), (16.0, -52.0, 2.4), (13.0, -68.0, 2.6), (30.0, -72.0, 7.0), (48.0, -60.0, 21.0))

YAW, PITCH = -12.0, 30.0                                    # the card's turn (its right end to the viewer) and tip


def depth(z):
    """How far back the front's face is at a height."""
    if z >= PROFILE[0][1]:
        return PROFILE[0][0]
    for (y1, z1), (y0, z0) in zip(PROFILE, PROFILE[1:]):
        if z0 <= z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0) if z1 > z0 else y0
    return PROFILE[-1][0]


def outlines(name, scale=1.0, at=(0.0, 0.0)):
    """A marking's outlines from cdi_lettering.svg: closed lines of (x, up) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cdi_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    loops = [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z")]
    return [[(at[0] + x * scale, at[1] - y * scale) for x, y in loop] for loop in loops if len(loop) > 2]


# ---- The light in its plastic: what faces a lamp is lighter ----------------------------------------------------------------------
AMBIENT = 0.18
LAMPS = (((0.0, 0.10, 1.0), 0.42, 2.0), ((0.0, -0.62, 0.78), 0.74, 9.0), ((0.0, -1.0, 0.0), 0.45, 2.0), ((0.9, -0.2, 0.1), 0.04, 2.0), ((-0.9, -0.2, 0.2), 0.10, 2.0),
         ((0.0, 1.0, 0.1), 0.24, 1.5))


def lit(n):
    """How much of its colour plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, total)


def cast(n):
    """The tint that takes the launcher's lights' own colours back out of dark plastic: warm from below on what faces forwards, blue from above."""
    ahead, up, down = max(0.0, -n[1]), max(0.0, n[2]), max(0.0, -n[2])
    return 1.0 - 0.24 * ahead * (1.0 - up) - 0.45 * down, 1.0, 1.0 - 0.10 * up - 0.12 * ahead * (1.0 - up) - 0.25 * ahead * up


# ---- The texture ------------------------------------------------------------------------------------------------------------------
COLOURS = dict(cover="#66686B", front="#6A6B6D", band="#7A7B7D", key="#747577", gap="#17181A", under="#2C2D2F", recess="#3A3B3D", inside="#0D0D0E", tray="#3E3F42", bed="#4A4B4E",
               glass="#282024", ports="#3C3D3F", back="#232426", pad="#797978", pad_ring="#57585A", pad_seat="#5A5B5D", pad_button="#747574", cord="#5C5D5F", metal="#B4B4B0",
               steel="#84868A", knob="#202123", silver="#C6C8CC", lit="#A6F6F2",
               red="#B23A3E", yellow="#D3C24A", white="#D6D6D0")
INKS = dict(white="#E9EAEB", grey="#C9CACB", faint="#A9AAAB", pink="#B0305C", label="#D9D0D6")

ATLAS = 2048
MARGIN = 12                                                 # the pixels each region's edges are carried out round it
VIEWS = dict(front=(-210.0, 210.0, 15.0, 89.0), back=(-210.0, 210.0, 1.0, 91.0), vents=(149.0, 205.0, 88.0, 276.0), ports=(20.0, 166.0, 14.0, 44.0), pad=(-80.0, 80.0, -58.0, 34.0),
             disc=(-60.0, 60.0, -60.0, 60.0), **SHOWN)
REGIONS = dict(front=(12, 12, 2024, 357), back=(12, 393, 1500, 321), vents=(1536, 393, 224, 752), pad=(12, 738, 900, 517), disc=(936, 738, 480, 480), ports=(12, 1279, 876, 180),
               dashes=(12, 1483, 420, 115), name=(456, 1483, 420, 115), mark=(900, 1483, 204, 168), play=(1128, 1483, 70, 115))
SWATCHES = {name: (1810 + 44 * (k % 5), 420 + 44 * (k // 5)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
