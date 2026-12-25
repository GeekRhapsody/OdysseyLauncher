"""The Famicom Disk System's measurements, shared by fds_print.py (which draws its printing), fds.py (which builds it) and the parts
fds.py stands on each other: famicom.py, famicom_pad.py and ram_adapter.py. Plain Python: Blender's Python imports it too.

The Family Computer (HVC-001) with its RAM adapter (HVC-023) in the slot and both controllers docked, standing on the disk drive
(HVC-022). Millimetres, x right from the middle, y back, z up. Each part has its own frame:

- the drive's (DRIVE, BAND, BAY...): y from its front edge, z from its underside, its feet below that;
- the Famicom's (SHELL, TUB, PAD...): y from its rim's front, z from the foot of the dark red rim. It stands at STAND in the drive's;
- the adapter's (ADAPTER...): y from its body's front, z from its underside. It stands at SEAT in the Famicom's.

Where they come from: Evan-Amos's public domain photographs on Wikimedia Commons, their cameras solved from points and straight edges
of each part. The drive from five (Nintendo-Famicom-Disk-System-Deck-01, -02, -04 and -05, and the set, Nintendo-Famicom-Disk-System):
33 points, half of each photograph's within 0.7 to 1.2 pixels of 1920, 0.1 to 0.2 mm; sized by Nintendo's 150 mm across, its depth
comes out at 246.4, the published 246. The Famicom from seven (Nintendo-Famicom-Console-Bare-FL, -FR, -BL and -BR, and -Console-FL,
-FR and -BR): 0.2 to 0.5 pixels, 150 mm across. The adapter from two (-RAM-Adapter-1 and -3). The set's photograph then places them
on each other, and sizes the adapter; the Famicom's back comes out flush with the drive's, and the adapter's underside 1 mm over the
deck. What a flat view gives best is off the front-on photograph of a drive (Nintendo HVC-022 front 20191228.jpg, CC BY-SA:
measured, nothing copied).

The disk card is 76 x 90 mm, published; how deep the slot and the bay's floor go isn't known beyond what the photographs show.
"""

import math
import os
import re

FPS = 30
LENGTH = 240                                               # 8 s
YAW, PITCH = -32.0, 35.0                                   # how the card is turned: its right side, with controller II, to the viewer

# -- The drive ----------------------------------------------------------------------------------------------------------------------

# Its outline at each height, (z, half its width, its front's y, its back's y); the seam's lips are SEAM. All of it is round by `r`
# at its upright corners. Its front (up to `split`) is a piece of its own, a groove round it.
DRIVE = dict(rows=[(0.0, 69.4, 4.6, 241.5), (0.7, 70.3, 3.8, 242.2), (9.3, 73.9, 0.2, 245.4), (15.3, 74.4, -0.9, 245.7), (36.9, 74.9, -0.9, 246.2),
                   (39.4, 75.0, -0.9, 246.4), (62.7, 74.3, -0.9, 245.7), (66.9, 74.0, -0.6, 245.4), (68.2, 73.6, -0.1, 245.0), (69.0, 72.8, 0.8, 244.2),
                   (69.35, 71.6, 2.0, 243.0)], r=2.2, split=(15.3, 16.9), groove=1.4, height=69.35)
SEAM = (36.9, 39.4, 1.3)                                   # its lips' heights, and how deep it is
DRIVE_FEET = dict(at=((-45.0, 45.0), (43.0, 200.0)), r=8.8, down=3.7)

BAND = dict(z=(15.3, 62.7), y=-0.95, x=73.7, r=1.2, side=13.8)       # the black front: its face, where its corners start, how far back
# Its ends' grooves, round the corners: (z, how deep). `ribs` and `panel` start at these x, a groove's width from the middle's edge.
RIBS = dict(z=(18.6, 31.2), x=(-55.2, 30.4), rows=[(18.6, 0.0), (18.9, 1.1), (19.5, 1.1), (19.85, 0.2), (20.2, 0.0), (22.1, 0.0), (22.45, 0.2), (22.8, 1.1),
            (23.3, 1.1), (23.65, 0.2), (24.0, 0.0), (25.9, 0.0), (26.25, 0.2), (26.6, 1.1), (27.1, 1.1), (27.45, 0.2), (27.8, 0.0), (29.7, 0.0),
            (30.05, 0.2), (30.4, 1.1), (30.9, 1.1), (31.2, 0.0)])
ENDS = dict(z=(34.8, 61.4), x=(-56.5, 45.4), rows=[(34.8, 0.0), (35.1, 0.9), (35.7, 0.9), (36.1, 0.15), (36.5, 0.0), (59.7, 0.0), (60.1, 0.15), (60.5, 0.9),
            (61.1, 0.9), (61.4, 0.0)])
GAP = 0.8                                                  # the upright grooves at their inner ends
BAY = dict(x=(-50.3, 40.0), z=(35.5, 60.6), deep=2.0)      # the slot's bay, sunk in the band
MOUTH = dict(outer=((-45.3, 36.2), (45.6, 56.2)), inner=((-42.4, 33.8), (47.6, 53.6)), deep=4.5)      # the slot's funnel in the bay's floor
THUMB = dict(outer=(-16.5, 7.7), z=(38.0, 60.0))           # where a thumb reaches the card: the funnel's lips cut away
SLOT = dict(deep=98.0)
EJECT = dict(x=(11.0, 26.3), z=(38.2, 41.8), proud=1.2, long=14.0, out=11.2)     # the yellow button; how far a card in the drive pushes it out
LAMP = (55.0, 41.6, 1.55)                                  # the operating lamp, the card's only light: x, z, radius

RECESS = dict(x=61.0, y=236.0, z=34.0)                     # the hollow in its back
PORT = dict(x=(-52.4, -30.2), z=(20.5, 31.0), deep=3.0)    # the RAM adapter's socket in it
JACK = dict(x=(34.2, 43.8), z=(19.5, 31.5))                # the power jack
TAGS = dict(ram=((-53.2, -28.0), (8.6, 15.6)), ac=((27.6, 51.2), (8.6, 15.6)))
LID = dict(x=62.0, z=59.6)                                 # the battery lid's lower edge in the back

# -- The Famicom ---------------------------------------------------------------------------------------------------------------------

STAND = (0.0, 30.6, 82.85)
RIM = 5.4                                                  # where the white shell meets the dark red rim
SHELL = dict(edge=19.05, deck=35.3, crease=30.2, r=4.5, soft=0.7)      # the front face's top; the deck; where the slope meets it
FRONT = ((RIM, 0.0), (19.05, 1.75))                        # its front, sides and back at each height: (z, y), (z, half its width), (z, y)
SIDE = ((RIM, 75.0), (19.05, 74.1), (35.3, 70.0))
BACK = ((RIM, 215.0), (19.5, 214.6), (35.3, 211.5))
DOCK = dict(y=(66.3, 194.4), steps=(65.0, 61.0, 2.4), floor=8.8, lip=(73.4, 10.4), jamb=(70.7, 32.0, 0.7))      # the controllers' docks, cut in its sides
WELL = dict(x=(40.0, 36.5), y=156.0, z=29.0, slots=(13, 5.0, 2.0, 174.0))      # the hollow behind the slot, its vents: count, pitch, width, from y
TUB = dict(rows=[(RIM, 74.3, 0.6, 214.4), (0.5, 73.8, 1.0, 213.8), (0.0, 73.2, 1.6, 213.2), (-12.0, 59.0, 18.0, 210.6)], r=5.0, feet=(48.0, (34.0, 196.0), 6.5, -13.5))

BANDS = dict(x=64.7, b=(0.1, 12.9), r=0.9)                 # the red band on the slope; b: up it from SLOPE_AT
SLOPE_AT = (12.6, 25.25)                                   # the band's foot, (y, z)
SLOPE = math.atan2(31.6 - 25.25, 23.7 - 12.6)

PANELS = dict(power=(-60.0, -23.6, 33.6, 57.6), eject=(-21.3, 21.0, 33.6, 102.4), reset=(23.6, 60.0, 33.6, 57.6))      # sunk a little in the deck
SUNK = 0.5
POWER = dict(hole=(-44.4, -28.6, 36.6, 52.6), deep=1.8, long=10.8, travel=4.7, up=3.0)       # slid to the front it's off; to the back, on: orange shows
RESET = dict(hole=(27.6, 43.6, 36.6, 53.2), up=0.75)
CHANNEL = dict(hole=(-20.7, 20.0, 47.0, 101.4), deep=2.6, rail=(-5.0, 0.2, 98.6), slit=(-1.9, -0.7), slot=(16.4, 19.0, 95.4))     # EJECT's way
LEVER = dict(foot=(-20.4, 19.7, 47.3, 67.4), lip=(52.6, 34.9), top=(-16.7, 16.7, 59.2, 65.5), z=50.8)
WARNINGS = dict(left=-40.8, right=40.8)                    # the stickers' middles
STICKER = dict(half=12.6, y=(65.2, 101.4))
COVER = dict(x=(5.0, 37.5), z=(1.0, 11.6), out=2.6, r=2.2)  # the expansion port's cover

LEADS = dict(x=58.3, z=(4.2, 15.5), half=4.0)              # where the controllers' cords go in
SOCKETS = dict(jack=((24.6, 35.0), (-0.4, 10.4)), switches=((0.6, 8.6), (-19.8, -11.8)), rf=(-28.8, 5.4))

# -- The controllers -------------------------------------------------------------------------------------------------------------------

# Docked on edge, the face outwards. Sections from the face in: (x, how far its outline stands out of `body`'s).
PAD = dict(body=((70.5, 189.2), (11.0, 58.3)), r=5.0,
           sections=[(78.3, -1.3), (78.1, -0.75), (77.6, -0.3), (76.9, 0.0), (70.4, 0.0), (70.2, 0.4), (69.9, 1.2), (69.3, 1.75), (68.5, 1.95), (66.2, 1.95),
                     (65.4, 1.7), (64.9, 1.1), (64.7, 0.2), (64.5, 0.2), (64.2, 0.6), (63.4, 0.8), (62.6, 0.6), (61.9, 0.0), (61.5, -0.9)])
FACE = 78.3
FACE_VIEW = (70.5, 189.5, 10.9, 58.4)                      # what `pad1` and `pad2` show: y, z
CROSS = dict(z=29.6, reach=10.8, half=4.4, out=2.4, dish=2.7)      # the D-pad; its middle's y is CROSS_AT
CROSS_AT = dict(I=171.1, II=89.4)
BUTTONS = dict(z=23.7, r=5.1, ring=6.45, out=2.5, I=(104.5, 88.5), II=(154.9, 171.0))      # B, A
PILLS = dict(z=23.6, y=(143.0, 126.8), size=(10.2, 3.6), out=1.0, bed=(37.2, 72.4, 17.7, 30.0))      # SELECT, START
MICROPHONE = dict(y=(118.6, 143.0), z=(37.4, 52.8), out=1.4)
VOLUME = dict(y=(87.6, 95.6), z=(49.2, 51.7), out=1.3)
SCREWS = dict(at=((74.7, 52.5), (133.6, 52.5), (182.3, 52.5)), r=1.9)      # the holes in its back
CORD = dict(at=(70.0, 45.5), r=2.3)                        # where a controller's cord leaves its back end: x, z

# -- The RAM adapter --------------------------------------------------------------------------------------------------------------------

SEAT = (0.0, 103.2, 36.5)
ADAPTER = dict(half=61.0, foot=60.4, depth=107.0, seam=8.2, top=21.3, r=5.8)
GROOVES = dict(at=(57.9, 61.9, 65.9, 69.9, 73.9), wide=1.9, deep=1.5)
BADGE = dict(x=(10.0, 49.8), y=(59.6, 73.2), gap=1.2)      # Nintendo's plate, across the ribs
LIP = dict(y=(-3.3, -0.4), z=14.6, half=60.2, r=3.0)       # its front: a wall standing before the lid's rounded edge, a groove between
BEZEL = dict(x=(6.0, 50.2), z=(-1.0, 18.0), out=2.0, hole=((19.4, 45.6), (0.8, 12.4)))      # the socket in its back
BOOT = dict(at=(-39.6, 10.0), r=4.6)                       # where its cord leaves
LEAD = 2.6                                                 # its cord's radius

# -- The disk card ----------------------------------------------------------------------------------------------------------------------

DISK = dict(size=(76.0, 90.0), thick=3.2, x=-4.3, z=50.5, inside=6.5)      # its middle in the slot; how far in its edge rests

# -- The printing -----------------------------------------------------------------------------------------------------------------------

# Two textures, each ATLAS square. A region is (x, y, width, height) in pixels; VIEWS what it shows: across, then up, in millimetres.
ATLAS = 1024
REGIONS = dict(pad1=(0, 0, 726, 290), pad2=(0, 296, 726, 290), band=(0, 592, 792, 84), left=(732, 0, 189, 272), right=(732, 278, 189, 272), plate=(0, 682, 570, 44),
               power=(804, 592, 105, 32), reset=(804, 630, 105, 32), eject=(804, 668, 105, 32), grille=(804, 706, 146, 92), cross=(804, 804, 140, 140))
VIEWS = dict(pad1=FACE_VIEW, pad2=FACE_VIEW, band=(-66.0, 66.0, -0.5, 13.5), left=(-13.5, 13.5, 64.0, 102.86), right=(-13.5, 13.5, 64.0, 102.86),
             cross=(-10.8, 10.8, -10.8, 10.8), grille=(119.1, 142.5, 37.9, 52.3), plate=(-46.6, 46.6, 12.4, 19.4), power=(-59.4, -45.4, 43.0, 47.27), reset=(45.0, 59.0, 43.0, 47.27), eject=(-7.0, 7.0, 39.0, 43.27),
             front=(-53.0, 27.0, 17.0, 34.0), lamp=(52.0, 72.5, 37.6, 45.6), badge=(10.0, 49.8, 59.6, 73.2), words=(-21.6, 50.9, 51.4, 56.4),
             ram=(0.0, 25.2, 0.0, 7.0), ac=(0.0, 23.6, 0.0, 7.0))
DARK_REGIONS = dict(side_a=(0, 0, 456, 540), side_b=(464, 0, 456, 540), front=(0, 548, 720, 153), lamp=(728, 548, 184, 72), badge=(0, 708, 358, 122),
                    words=(0, 838, 725, 50), ram=(366, 708, 202, 56), ac=(576, 708, 189, 56))
SWATCHES = {name: (20 + 34 * k, 760) for k, name in enumerate(("white", "shade", "red", "maroon", "orange", "gold", "ink"))}
DARK_SWATCHES = {name: (940 + 34 * (k % 3), 20 + 34 * (k // 3)) for k, name in enumerate(
    ("black", "band", "deep", "yellow", "lamp", "lit", "cord", "steel", "rubber", "disk", "ledge", "ramp"))}

COLOURS = dict(white="#E0DBCD", shade="#CFC9BA", red="#A10F22", maroon="#5E0D14", orange="#D8501E", gold="#C3A566", ink="#17171A",
               black="#2B2B2D", band="#262628", ledge="#57585C", ramp="#36363A", deep="#060607", yellow="#F2B705", lamp="#3A0A0E", lit="#FF3A26", cord="#18181A", steel="#9C9EA2", rubber="#4B4B4E",
               disk="#F3B700", print="#EFEDE6", gilt="#E3D3A6")


def lettering(name):
    """One of fds_lettering.svg's words: its loops, in millimetres (y up)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fds_lettering.svg"), encoding="utf-8") as f:
        path = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in loop.split())] for loop in path.replace("M", "").split("z") if loop.strip()]


def between(points, z):
    """A height's value from (z, value) points, straight between them."""
    for (z0, v0), (z1, v1) in zip(points, points[1:]):
        if z <= z1 or (z1, v1) == points[-1]:
            return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return points[-1][1]


def top(y):
    """The Famicom's top at y: the slope, then the deck."""
    y0, z0 = SLOPE_AT
    return min(SHELL["deck"], z0 + (y - y0) * math.tan(SLOPE))
