"""The Bally Astrocade card's measurements, shared by astrocade_print.py (which draws its printing) and astrocade.py (which builds it). Plain Python:
Blender's Python imports it too.

The Bally Professional Arcade of 1978, the machine later sold as the Bally Computer System and the Astrocade, with its first badge. Millimetres: x from its
middle (to its right), y back from the walnut's foot at the front, z up from the table. Measured from Evan-Amos's four photographs of one console from its
corners (Wikimedia Commons, public domain), their cameras solved together with its shape: medians 1.0 to 1.1 pixels of 1,920. The scale is the Bally Alley
FAQ's width, 15 inches (381 mm); the depth then comes out at 274.7 mm (it says 10 3/4 inches, 273). The height of the black base under the walnut is from two
more photographs, one of it upside down: 18 mm, so 114 mm in all without the feet (the FAQ says 4 3/4 inches, 121).

The case: walnut on its front and its sides, all leaning in as they rise (side()); a black rim round their upper edges with a gold line in it (RIM), low along
the front, rising to the KNEE and level from there; the deck sloping up from the front (DECK), and from its two creases the black slopes up to the rim. The
storage bin (BIN) fills the back half, open at the top and the back, with the smoked cover (COVER) over it: its front stands in a sloping frame (FACE).
On the deck, in one gold frame (PANEL), the keypad and the cassette's well (WELL, LIP), RESET and EJECT, all measured on the panel's own plane: x across, s up it from its
front edge, h off it.

The hand controller (GRIP) lies on its side, as Evan-Amos's photograph of the set has it: u along it from its foot, v across it towards its trigger. Its outline is
from his photograph of one; its length, 152 mm, from a museum's photograph of a console and its controllers from above, whose camera is solved.

One texture (ATLAS square): each region of it is a view (VIEWS, in millimetres) drawn into a rectangle (REGIONS, in pixels), and SWATCHES are the flat tones.
"""

import math

YAW, PITCH = -19.0, 38.0                                    # degrees: the right end towards the viewer, then the top tipped up

BASE = 18.0                                                 # the black base's height, under the walnut
FOOT = dict(half=190.5, back=274.7)                         # the walnut's lower edge, at BASE
FRONT = dict(half=184.9, y=12.25, z=40.0)                   # its upper edge along the front
KNEE = dict(half=166.4, y=149.3, z=112.2)                   # where that edge stops rising
REAR = 245.3                                                # and where it ends, level; the back leans from here to the foot
TRAY = dict(half=157.5, y=(32.0, 252.0))                    # the base's own foot: its sides lean in to it
RIM = dict(wide=6.4, gold=(2.7, 5.9), end=4.0)              # the black rim, the gold line across it, and how short of the back that ends

CREASE = dict(half=155.5, y=122.7, z=61.8)                  # the deck's back corners, where the side slopes and the cover's frame meet it
FACE = 62.05                                                # degrees: how steep the cover's front and its frame are
FRAME = ((155.5, 0.0), (160.2, 57.8))                       # the frame's outer edge, up the face from the crease: half its width, how far up
COVER = dict(foot=(149.6, 5.3), top=(154.6, 57.0), back=242.0, sink=0.8, flap=((256.6, 66.0), (-115.0, 118.0), 45.0))
BADGE = dict(x=(-9.5, 110.0), s=(16.2, 45.7), out=1.0)      # on the cover, up its face

BIN = dict(half=(152.5, 146.5), front=(131.0, 139.0), floor=28.4, back=(236.0, 243.0), sill=46.0, gusset=20.0)
FINS = dict(first=-124.6, pitch=19.25, count=14, gap=5.0, thick=1.6, deep=8.0, z=(28.4, 45.0))      # the pairs that part the cassettes along the bin's back; a rib stands between them in front
ARCH = ((149.0, 18.0), (141.0, 29.4))                       # the back's opening over the base: half its width, how high
PORTS = (-69.0, -36.0, 72.0, 108.0)                         # controllers 1, 2, 4 and 3

PANEL = dict(at=(24.46, 41.15), slope=10.17, x=(-81.8, 122.6), s=(0.0, 98.7), line=1.5, middle=-15.5, border=4.5)
PLATE = dict(keys=-4.6, right=-3.0)                         # how far the two plates lie under the gold frame
KEYS = dict(x=-67.8, s=82.3, step=(12.86, 14.54), foot=(10.4, 6.8), top=(9.2, 4.6), high=2.3, lean=0.5)
LEGENDS = ("C", "up", "down", "%", "MR", "MS", "CH", "÷", "7", "8", "9", "x", "4", "5", "6", "-", "1", "2", "3", "+", "CE", "0", ".", "=")
YELLOW = dict(x=(-35.7, -22.4), s=74.6)                     # the operators' column, down from here
FENCE = dict(x=(-76.8, -20.6), s=76.4)                      # the line round the keys under the top row

WELL = dict(x=(0.0, 105.0), s=(35.0, 95.0), floor=-21.0, plate=(52.0, 70.0), hole=(52.5, 3.2), deep=(71.0, 101.8, -31.0))      # the metal plate and the hole in its edge; how deep it is under the lip
LIP = ((95.0, -3.0), (79.6, -7.2), (78.5, -8.2))            # INSERT CASSETTE's slope and its rounded edge (s, h)
SCOOP = dict(x=(20.0, 86.0), s=27.6)                        # for a finger, in front of the well
BUTTONS = dict(reset=((8.5, 26.3), (10.7, 21.2), (0.2, -1.7)), eject=((37.0, 68.4), (10.7, 22.3), (0.8, -1.1)))        # x, s, how high in front and behind
TAB = ((36.5, 69.0), (3.9, 9.7))                            # the metal that shows in front of EJECT

VIDEOCADE = dict(size=(100.4, 64.0, 11.6), seat=(52.5, 69.0), rise=-20.6, label=((-44.3, 43.0), (-24.0, 16.0)))      # an audio cassette's size; its label

# The controller: its side's outline from the foot of its back round by the knob, then its parts.
OUTLINE = ((0.0, -33.4), (6.4, -33.7), (16.5, -32.6), (28.8, -32.2), (43.4, -32.5), (59.1, -32.6), (74.0, -31.2), (86.0, -28.7), (97.2, -24.7), (106.2, -21.9),
           (116.4, -19.9), (123.6, -17.6), (128.4, -14.0), (131.4, -9.0), (132.0, 0.0), (132.2, 9.6), (131.0, 15.6), (128.4, 21.4), (123.6, 27.6), (116.1, 34.0),
           (109.0, 38.2), (101.5, 41.6), (99.2, 38.2), (97.9, 33.2), (93.9, 29.6), (88.1, 27.3), (81.8, 26.2), (75.8, 26.6), (71.4, 27.2), (59.3, 28.4), (40.6, 30.8),
           (22.3, 33.7), (6.0, 35.0), (0.0, 34.6))
KNURL = ((12.7, -26.6), (7.8, -22.7), (6.2, -22.4), (9.4, 16.5), (12.2, 17.8), (15.6, 21.8), (36.0, 21.6), (55.3, 20.2), (69.8, 17.2), (83.1, 15.1), (91.5, 16.5), (99.5, 23.7),
         (102.6, 23.0), (99.3, -16.0), (91.1, -20.3), (72.2, -23.4), (52.9, -24.4), (30.0, -24.6))
TRIGGER = ((75.2, 24.0), (75.4, 34.8), (82.5, 35.0), (89.4, 35.8), (97.7, 38.0), (99.0, 34.0), (94.0, 27.0), (86.0, 24.0))
GRIP = dict(half=(16.5, 13.5), thin=(70.0, 104.0), round=7.0, circle=(113.6, 14.5, 6.8), axis=-0.6,
            knob=((132.0, 9.0), (133.4, 10.4), (136.4, 10.4), (138.0, 8.9), (150.6, 8.6), (151.6, 7.8)),
            relief=-15.0, trigger=7.5)
PAD = (-52.0, -58.0, 14.0)                                  # its middle on the table and its turn from the console's front
CORD = 2.5
CORDS = ((-157.0, -72.0, 2.9), (-176.0, -34.0, 2.9), (-197.0, 24.0, 2.9), (-202.0, 110.0, 2.9), (-200.0, 220.0, 2.9), (-172.0, 296.0, 2.9), (-108.0, 312.0, 6.0))        # to the first socket


def face(s, h=0.0):
    """The cover's face, s up it from the crease and h off it: (y, z)."""
    a = math.radians(FACE)
    return CREASE["y"] + s * math.cos(a) - h * math.sin(a), CREASE["z"] + s * math.sin(a) + h * math.cos(a)


def panel(s, h=0.0):
    """The panel's plane, s up it from its front edge and h off it: (y, z)."""
    a, (y, z) = math.radians(PANEL["slope"]), PANEL["at"]
    return y + s * math.cos(a) - h * math.sin(a), z + s * math.sin(a) + h * math.cos(a)


def side(z):
    """Half the console's width over the walnut at a height."""
    return FOOT["half"] - (FOOT["half"] - KNEE["half"]) * (z - BASE) / (KNEE["z"] - BASE)


def back(z):
    """How far back the console's back is at a height."""
    return FOOT["back"] - (FOOT["back"] - REAR) * (z - BASE) / (KNEE["z"] - BASE)


def deck(y):
    """The deck's height."""
    front = FRONT["y"] + RIM["wide"]
    return FRONT["z"] + (y - front) * (CREASE["z"] - FRONT["z"]) / (CREASE["y"] - front)


def keys():
    """The keypad's keys, row by row from the back: (legend, x, s)."""
    (dx, ds) = KEYS["step"]
    return [(legend, KEYS["x"] + dx * (k % 4), KEYS["s"] - ds * (k // 4)) for k, legend in enumerate(LEGENDS)]


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness), from the photographs' own shade.
AMBIENT = 0.40
LAMPS = (((0.0, 0.0, 1.0), 0.34, 1.5), ((0.0, -0.80, 0.60), 0.20, 3.0), ((0.85, -0.30, 0.42), 0.26, 2.0), ((0.0, -0.45, 0.89), 0.16, 12.0),
         ((-0.8, -0.3, 0.5), 0.10, 1.0), ((0.0, 0.85, 0.52), 0.18, 3.0))                    # the last for its back, when it's turned round


def lit(n):
    """How much of its colour a face shows where it faces n, one of the set's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, total)


COLOURS = dict(case="#383935", rim="#44453F", slope="#373833", frame="#3C3D37", bin="#2C2D2D", base="#38393A", dark="#121213", well="#2B2C2E", gap="#4A4B45",
               trough="#8A8062", troughback="#D2D2A2", gapback="#868A74", right="#41423C", gold="#D2BB6A", plate="#E8DCB2", yellow="#EAB644", ink="#3A2F22",
               key="#33353A", metal="#787A70", button="#26272A", silver="#C2C7A0", white="#EAF4D4", red="#D8161A", pad="#2C2D2F", padside="#212D2F",
               knurl="#393A3C", trigger="#1E2A2C", knob="#A6682A", knobdark="#824E20", cord="#343433", shell="#2B2D2D", label="#EAF4D4", blue="#3E9FCC",
               wood="#6B4726", woodDark="#33200F", woodLight="#946834", smoke="#1C1711")

ATLAS = 2048
VIEWS = dict(panel=(-86.5, 127.5, -5.0, 103.5), badge=(0.0, 119.5, 0.0, 29.5), flank=(0.0, 275.0, 0.0, 98.0), wood=(-191.0, 191.0, 0.0, 26.0), grip=(0.0, 135.0, -43.0, 35.0),
             cart=(-50.2, 50.2, -32.0, 32.0), face=(-155.0, 155.0, 5.0, 57.0), top=(-155.0, 155.0, 150.0, 243.0), rim=(0.0, 1.0, 0.0, 6.4), back=(-142.0, 142.0, 0.0, 30.0),
             pins=(0.0, 105.0, -21.0, -8.0))                # each region's millimetres: x0, x1, y0, y1 (the rim's length as a share)
REGIONS = dict(panel=(16, 16, 1380, 680), cart=(1428, 16, 602, 384), face=(1428, 436, 602, 102), top=(1428, 574, 602, 180), badge=(16, 732, 1076, 266), grip=(1128, 790, 675, 390),
               flank=(16, 1034, 1076, 384), wood=(16, 1454, 1390, 96), rim=(16, 1586, 1390, 64), back=(16, 1686, 1136, 120), pins=(1188, 1686, 525, 66))
MARGIN = 16                                                 # the pixels each region's edges are carried out round it
SWATCHES = {name: (1450 + 44 * (k % 13), 1240 + 44 * (k // 13)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 270                 # 9 s
