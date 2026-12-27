"""The PC Engine Duo's measurements, shared by pcenginecd_print.py (which draws its printing) and pcenginecd.py (which
builds it). Plain Python: Blender's Python imports it too.

The PC Engine Duo (PI-TG8, 1991). Millimetres: x from its middle (left to right), y back from its front, z up from the table. The
shape is seven photographs' by Evan-Amos on Wikimedia Commons, their cameras solved together with it, to 1.3 to 2.4 pixels (medians)
of 1,920: six of the TurboDuo (the same case, public domain: from straight above, in front, both front corners, both sides) and one of
the Duo with its pad; the open lid and the CD's bay are off an eighth, with its flaps up. The size is the HuCard door's: 58 mm for
the 54 mm card gives a width of 290 mm. No maker's dimensions were found.

The case: a flat body, its sides rippled from front to back, its top level but rolling down to the front (deck_z). In it, in a
recess, two panels side by side that rise from the deck in one long curve to a flat top and run out over the back (panel_z): the left
one (PC Engine DUO) and the CD's lid, its slot of a window near its front. Three grooves run along the left panel. On the front's
strip: the POWER line, which turns into the zigzag on the HuCard's door, then BUSY, LOCK and OPEN. In the front: POWER, the door's
tab, the pad's socket.

Two textures (ATLAS square): REGIONS is the case's (the strip and the front in halves, the logo), PARTS the rest (the pad's face,
the CD's label, small prints). A region is (x, y, width, height) in pixels; VIEWS is what each covers: (x0, x1, up0, up1).
"""

import math

HALF, DEPTH = 145.0, 197.2                                  # half its width over the ripples' crests; the ripples' end
RIPPLE = dict(first=3.7, pitch=7.9, deep=1.75, steps=6)     # the first crest's y; crest to crest; how deep; corners a wave
BOTTOM = 9.0                                                # the sides' foot, over the base
BASE = ((9.4, 2.4), (0.5, 11.4), (0.0, 12.2))               # the base's section: (z, how far in)
DECK, ROLL, FALL = 39.1, 52.0, 5.7                          # the deck; where it starts to roll down; how far by the front

RECESS = dict(x=(-131.3, 130.5), y=53.2, floor=32.6, r=3.0)
GROOVES = dict(x=((-138.9, -136.8), (-135.1, -133.0)), y=53.6, deep=3.6)
PANELS = dict(left=(-128.6, -14.9), lid=(-12.9, 128.6), y=(54.7, 205.2), z=(38.4, 47.0), rise=118.0, r=2.2)
BLOCK = dict(x=128.7, y=(186.0, 205.2), z=(2.6, 44.85), shelf=199.5)      # the back, under the panels, and where its top starts
LID = dict(rim=2.2, under=2.3, wall=2.6, foot=37.6, hinge=(202.0, 42.5), open=-57.0)      # its rim, its shell; how far it opens
WINDOW = dict(x=(10.3, 102.8), y=(77.1, 82.3), deep=1.3)    # the lid's
BAY = dict(x=(-9.8, 125.5), y=(57.6, 201.6), front=35.7, back=40.5, step=150.0, floor=33.0, disc=(56.5, 132.0), r=63.0)
HUB = dict(r=14.4, spindle=7.3, z=(34.2, 37.6))
LENS = dict(x=(74.0, 125.0), y=(127.0, 136.5), at=(80.0, 131.7), r=3.0)

LINE = dict(y=(26.7, 30.6), power=(-116.0, -112.1))         # the line along the strip; where POWER's end turns down to the front
ZIGZAG = dict(peaks=(-84.8, -72.9, -61.1), half=5.95, flat=1.3, upper=(33.3, 28.6, -88.4, -53.1), lower=(28.5, 23.5, -86.7, -51.3))      # three
                                                            # teeth; each edge's peak, its dip, and where on the line it starts and ends
DOOR = dict(x=(-101.1, -41.0), foot=(-99.6, -42.5), step=24.7, tab=((-87.6, -54.4), (-86.5, -55.5)), low=16.0)
BUSY = dict(x=(-0.2, 9.6), y=(27.6, 29.6))
LOCK = dict(x=(56.1, 75.7), y=(27.0, 30.4), deep=1.6, slider=(56.5, 68.1), out=2.3)
OPEN = dict(at=(105.3, 28.7), r=9.9, ring=12.1, well=10.4, deep=4.8, out=1.5)
POWER = dict(frame=(-127.7, -104.6, 12.2, 26.2), hole=(-125.8, -105.8, 14.6, 24.6), deep=2.6, knob=(-125.2, -114.6, 14.8, 24.4), out=2.9,
             travel=8.5)
PORT = dict(x=-30.0, z=18.6, r=6.4, ring=7.9)
JACKS = dict(av=(166.5, 24.7, 10.8), panel=(103.1, 142.5, 9.0, 20.8))                   # the left side's: y, z, r; y0, y1, z0, z1
SEAT = (*BAY["disc"], HUB["z"][0] + 1.4)                    # the CD's middle, home

DISC = dict(diameter=120.0, hole=15.0, thickness=1.2)

YAW, PITCH = -20.0, 35.0                                    # the card's turn (its right side to the viewer) and tip
PAD_AT, PAD_TURN = (66.0, -68.0), 9.0                       # the pad in front of it
CABLE = ((46.0, -15.0, 6.0), (12.0, -15.0, 3.0), (-10.0, -34.0, 2.8), (-12.0, -66.0, 2.8), (-22.0, -84.0, 5.0))     # to its plug

COLOURS = dict(case="#626264", dark="#151517", lavender="#9C9CD2", teal="#07A0AB", logo="#767FE4", light="#C9CACD")
PAD_COLOURS = dict(shell=COLOURS["case"], plate="#26272B", ink="#6C80E6", button="#8A8C90", cross="#909296", pill="#76787C", ring="#4A4B4F",
                   well="#121214", cable="#38393C", hem="#232427", label="#D3D6DA")


def deck_z(y):
    return DECK - FALL * (max(0.0, ROLL - y) / ROLL) ** 2


def panel_z(y):
    low, top = PANELS["z"]
    return top - (top - low) * (max(0.0, PANELS["rise"] - y) / (PANELS["rise"] - PANELS["y"][0])) ** 2


def ripple(y):
    """How far in from HALF the side is at y."""
    return RIPPLE["deep"] * (1 - math.cos(2 * math.pi * (y - RIPPLE["first"]) / RIPPLE["pitch"])) / 2


def zigzag(edge):
    """The line's `upper` or `lower` edge over the HuCard's door: three teeth."""
    z, base = ZIGZAG, LINE["y"][edge == "upper"]
    peak, dip, x0, x1 = z[edge]
    out = [(DOOR["x"][0], base), (x0, base)]
    for x in z["peaks"]:
        out += [(x - z["flat"], peak), (x + z["flat"], peak), (x + z["half"] - 0.4, dip), (x + z["half"] + 0.4, dip)]
    return out + [(x1, base), (DOOR["x"][1], base)]


# ---- The light in it ------------------------------------------------------------------------------------------------------------
# Dark plastic loses its shape on a dark grid, so the way each face turns to the light is baked in, by the photographs' own tones: the
# front about half as bright as the top; what rolls towards the front brightest; the ripples light on their near sides, dark on the far.
LAMPS = (((0.0, 0.35, 0.94), 0.26, 2.0), ((0.0, -0.36, 0.93), 0.46, 16.0), ((0.80, -0.55, 0.20), 0.42, 3.0), ((-0.80, -0.55, 0.20), 0.42, 3.0))
AMBIENT, LEVEL = 0.30, 1.0


def plastic(n):
    """How much of its colour the case's plastic shows where it faces n."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, LEVEL * total)


# ---- The textures ---------------------------------------------------------------------------------------------------------------
ATLAS = 1024
VIEWS = dict(strip_l=(-146.0, 0.0, -1.0, 53.2), strip_r=(0.0, 146.0, -1.0, 53.2), front=(-146.0, 0.0, 8.0, 34.0), logo=(-126.0, -37.0, 193.4, 201.8),
             disc=(-60.0, 60.0, -60.0, 60.0), he=(126.6, 140.4, 8.6, 17.0), nec=(107.6, 123.4, 192.4, 199.2), cd=(90.0, 104.0, 83.4, 90.4),
             push=(102.6, 122.6, 58.4, 62.6), dc=(-101.0, -67.0, 9.0, 41.0), av=(-9.0, 9.0, -9.0, 9.0), phones=(-142.5, -103.1, 9.0, 20.8),
             avout=(-174.6, -158.4, -142.2, -139.3))
REGIONS = dict(strip_l=(0, 0, 1022, 379), strip_r=(0, 381, 1022, 379), front=(0, 762, 1022, 182), logo=(0, 946, 850, 78))
SWATCHES = {name: (874 + 36 * k, 984) for k, name in enumerate(("case", "groove", "dark", "under"))}
PAD_FACE = (0, 0, 962, 442)
PARTS = dict(pad=PAD_FACE, disc=(0, 446, 420, 420), he=(424, 446, 138, 84), nec=(424, 534, 158, 68), cd=(424, 606, 168, 84), push=(424, 694, 200, 42),
             avout=(424, 740, 130, 28), dc=(628, 446, 238, 224), av=(870, 446, 150, 150), phones=(628, 674, 392, 118))
PART_SWATCHES = {name: (446 + 40 * (k % 14), 820 + 40 * (k // 14)) for k, name in enumerate((
    "shell", "hem", "well", "button", "cross", "dimple", "pill", "cable", "plug", "lavender", "lavender_deep", "teal", "teal_deep", "lit",
    "silver", "hub", "metal", "glass", "bay", "black", "inner"))}

FPS = 30
LENGTH = 240                 # 8 s
