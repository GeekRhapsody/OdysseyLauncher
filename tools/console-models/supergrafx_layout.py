"""The SuperGrafx card's measurements, shared by supergrafx_print.py (which draws its printing) and supergrafx.py (which builds
it). Plain Python: Blender's Python imports it too.

NEC's PC Engine SuperGrafx (PI-TG4, 1989), a HuCard and its PI-PD6 pad, in millimetres: x from the console's middle (left to right),
y back from its front, z up from the table. Measured from photographs on Wikimedia Commons, their cameras solved together with the
console's rivets, bolts and caps (medians 1.4 to 2.2 pixels of 3,840, and 3.8 for the loosest): Evan-Amos's of the console and of its
back, and two from above; a HuCard's 54 mm sets the scale.

The console is styled on an engine: a spine down the middle, its deck sloping up to the back; a wing low on either side with three
pipes, each ending in a round cap; a block at the back of each wing, hollowed down behind; behind the spine a tail that runs down to
the expansion connector's step; three rods along each side. The HuCard lies in a channel cut in the deck, whose floor slopes down to
the slot under the logo's plate, and POWER, in the left block, pushes a green tab out of the channel's wall over the card's corner.
"""

import math

import pc_engine_layout as P

SEAM, BAND = 19.6, 4.0                                                # the gap between the halves, drawn on a band this far above and below it:
                                                                      # it's half a pixel wide in the grid, where a modelled one broke up into dots

# ---- The wings and their blocks ------------------------------------------------------------------------------------------------
WING = dict(half=146.9, y=(18.4, 185.5), r=4.0)
UNDER = ((0.0, 8.0), (1.2, 6.6), (7.6, 6.4))                          # the foot under it: z, how far in
WING_LOW = ((7.4, 1.4), (8.6, 0.3), (12.0, 0.0), (SEAM, 0.0))      # the lower half
WING_TOP = ((SEAM, 0.0, 0.0), (35.4, 0.2, 0.2), (36.9, 0.9, 0.9), (37.6, 2.4, 2.2),            # the upper: z, in at the sides, in front
            (38.0, 5.6, 4.0), (38.8, 6.3, 4.6), (43.2, 13.6, 8.0), (43.8, 15.4, 9.6))
INSIDE = 43.8                                                         # the ribbed floor the pipes lie on
PIPES = dict(y=(110.0, 77.9, 45.6), half=6.4, top=46.5, x=(58.0, 122.0))
CAPS = dict(x=129.6, r=12.9, disc=8.75, top=49.2, dimple=10.9)        # each at the end of its pipe
VENTS = dict(x=(68.8, 105.1), y=((117.8, 120.7), (121.2, 124.3), (125.0, 128.2)), deep=1.5)
RODS = dict(z=(29.2, 20.2, 11.2), y=(18.6, 176.6), x=(146.0, 151.4), half=1.85)
BLOCK = dict(x=(69.4, 147.0), lean=1.9,                               # its outer side leans in this much over the wing
             profile=((130.4, 40.0), (130.4, 43.8), (132.6, 62.4), (166.2, 67.4), (168.0, 65.4), (170.6, 61.6), (174.0, 54.3), (177.5, 47.4), (181.0, 41.8),
                      (185.7, 38.4), (185.7, SEAM - 3.0)))
LINK = dict(x=(60.0, 71.0), profile=((131.8, 40.0), (131.8, 43.8), (133.4, 60.6), (166.6, 65.6), (170.0, 59.6), (173.4, 52.3), (176.9, 45.4), (180.4, 39.8), (182.0, 30.0)))
PLATE = dict(x=(69.9, 144.4), y=(134.7, 166.0), corner=(6.2, 6.7), up=0.7)   # on each block: raised but at its corners, where the rivets are
RIVETS = dict(x=(72.8, 141.7), y=(137.4, 162.5), r=2.2)
POWER = dict(window=(-103.4, -85.6, 145.6, 156.0), deep=2.6, knob=(-102.6, 146.3, 155.3), size=8.2, travel=8.4)
AERIAL = dict(y=163.0, z=21.0, r=(8.4, 10.2), out=150.9)              # the round socket in the right side, through two of the rods


def block_z(y):
    """A block's top."""
    return 62.4 + (67.4 - 62.4) * (y - 132.6) / (166.2 - 132.6)


# ---- The spine and its tail -----------------------------------------------------------------------------------------------------
SLOPE = 0.1343                                                        # the deck's: 7.6 degrees
SPINE = dict(half=65.0, lean=2.0, low=10.3, r=2.0,
             profile=((0.0, SEAM - 3.0), (0.0, SEAM + 0.5), (0.4, 44.4), (168.4, 67.0), (171.2, 65.2), (174.5, 62.2), (177.6, 58.4), (181.0, 54.6), (185.4, 51.8), (190.5, 49.7), (199.3, 46.9),
                      (212.9, 44.5), (228.0, 43.2), (242.6, 42.4), (244.4, 36.0), (244.4, 30.0), (200.0, 30.0), (200.0, SEAM - 3.0)))
STEP = dict(half=70.0, y=(150.0, 248.8), rows=((8.0, 3.6), (9.4, 1.0), (12.0, 0.0), (SEAM, 0.0)),   # what the tail stands on
            top=((SEAM, 0.0), (36.2, 0.3), (37.5, 1.0), (38.0, 2.6)))
RIBS = dict(x=(26.0, 33.4, 41.0, 48.5, 56.0), width=4.0, y=(12.4, 152.7), up=1.9, short=106.3)          # the inmost stop at the channel
STRIP = dict(half=18.7, y=(12.4, 106.3), up=1.9)                      # the logo's plate
BOLTS = dict(x=41.0, y=(40.4, 126.4), r=6.2, out=2.9, hex=4.1, well=8.6, deep=3.6)
CHANNEL = dict(lip=109.1, slot=113.2, half=(27.6, 29.6), gap=2.4, end=76.0)   # its front: the lip, the slot at its foot and how far
                                                                      # that runs on under the plate; its floor and top half widths
FLOOR = (40.0, 0.305)                                                 # its height at the slot, its slope: 17 degrees
SCOOP = dict(y=(137.0, 156.0, 192.0), rim=17.8, half=15.9, deep=8.6)  # the finger's, open behind
HOLE = ((-27.8, 159.6), (-27.8, 168.8), (-21.8, 168.8), (-21.8, 165.4), (-26.8, 165.4))                 # where the lock's tab comes out
TAB = dict(x=(-28.5, -22.8), y=(158.4, 166.4), z=(2.5, 6.2))          # out, over the card: z off the floor
EXPANSION = dict(x=37.6, z=(12.4, 27.6), deep=8.0)
FINS = dict(x=(-33.8, 33.8), count=23, width=1.1)                     # over the connector
JACK = dict(y=(199.2, 209.8), z=(13.5, 26.6), deep=7.0)               # AC ADAPTER, in the step's left side

# ---- The front of the right wing ------------------------------------------------------------------------------------------------
PANEL = dict(x=(71.6, 128.6), z=(11.4, 37.0), deep=0.8)
DOOR = dict(x=(73.4, 109.4), z=(13.4, 32.0), gap=0.7)                 # drawn on the panel
SOCKET = dict(x=119.8, z=23.6, r=(5.4, 6.9, 8.0))


def deck_z(y):
    return 44.4 + SLOPE * (y - 0.4)


def floor_z(y):
    return FLOOR[0] + FLOOR[1] * (y - CHANNEL["slot"])


# ---- The HuCard and the pad -------------------------------------------------------------------------------------------------------
CARD = dict(back=159.6, out=52.0, up=30.0)                            # where its back edge lies once in, how far back up the slope and over it it waits
TILT = math.degrees(math.atan(FLOOR[1]))
_half = P.CARD["size"][1] / 2 * math.cos(math.radians(TILT))
SEAT = (0.0, CARD["back"] - _half, floor_z(CARD["back"] - _half) + (P.CARD["thickness"] / 2 + 0.1) / math.cos(math.radians(TILT)))
PAD_AT, PAD_TURN = (2.0, -54.0), 5.0                                 # the pad's middle, in front, and how far it is turned
CABLE = [(50.0, -9.0, 3.0), (80.0, -15.0, 3.0), (95.0, -40.0, 3.0), (104.0, -62.0, 3.4), (115.0, -66.0, 8.0)]
YAW, PITCH = -20.0, 40.0                                              # the right end towards the viewer, the top tipped up

COLOURS = dict(case="#65686D", dark="#101113", blue="#6BBEE2", green="#12A673")
PAD_COLOURS = dict(shell=COLOURS["case"], plate="#454648", ink=COLOURS["blue"], label="#DCDEE2", ring="#5F6164", button="#74767A", cross="#74767A", pill="#4C4D50",
                   well="#1A1B1D", cable="#1C1C1F", hem="#424448")

# ---- The light in it ----------------------------------------------------------------------------------------------------------------
# Dark plastic loses its shape on a dark grid, so the way each face turns to the light is baked in, by the photographs' own tones: what faces up
# is light, the fronts a little less, and the ends fall away.
LAMPS = (((0.0, -0.05, 1.0), 0.54, 2.2), ((0.0, -0.80, 0.60), 0.30, 4.0), ((-0.80, -0.45, 0.35), 0.14, 4.0), ((0.88, -0.40, 0.20), 0.10, 4.0), ((0.0, 0.70, 0.70), 0.12, 6.0))
AMBIENT = 0.38


def plastic(n):
    """How much of its colour the case's plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, total)


# ---- The textures ------------------------------------------------------------------------------------------------------------------
ATLAS = 1024
VIEWS = dict(strip=(-STRIP["half"], STRIP["half"], *STRIP["y"]), left=(-PLATE["x"][1], -PLATE["x"][0], *PLATE["y"]), right=(*PLATE["x"], *PLATE["y"]),
             panel=(*PANEL["x"], *PANEL["z"]), vents=(*VENTS["x"], VENTS["y"][0][0], VENTS["y"][-1][1]), cap=(-12.4, 12.4, -12.4, 12.4),
             seam=(0.0, 10.0, SEAM - BAND, SEAM + BAND), ledge=(72.0, 130.0, 19.6, 22.8), floor=(-29.0, 29.0, CHANNEL["slot"], 178.0),
             back=(-EXPANSION["x"], EXPANSION["x"], *EXPANSION["z"]), adapter=(-60.0, -32.0, 199.6, 207.6), jack=(*JACK["y"], *JACK["z"]))   # x0, x1, y0, y1
REGIONS = dict(strip=(4, 4, 374, 939), left=(390, 4, 596, 250), right=(390, 262, 596, 250), panel=(390, 520, 285, 128), vents=(8, 958, 218, 60), seam=(272, 952, 80, 64), cap=(792, 760, 120, 120), ledge=(690, 520, 320, 18), floor=(390, 680, 290, 324),
               back=(690, 680, 326, 66), adapter=(690, 560, 280, 80), jack=(690, 760, 84, 104))
SWATCHES = {name: (712 + 40 * (k % 8), 900 + 40 * (k // 8)) for k, name in enumerate((
    "case", "edge", "lip", "well", "dark", "slot", "green", "green_deep", "under", "metal", "inside"))}
PARTS = dict(pad=(0, 0, 1010, 464), card=(0, 470, 352, 554))
PART_SWATCHES = {name: (384 + 40 * (k % 12), 494 + 40 * (k // 12)) for k, name in enumerate((
    "shell", "hem", "well", "button", "cross", "dimple", "pill", "cable", "plug", "card", "metal"))}

FPS = 30
LENGTH = 240                 # 8 s
