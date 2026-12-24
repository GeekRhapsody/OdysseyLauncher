"""The Master System card's measurements, shared by master_system_print.py (which draws its printing) and master_system.py and
master_system_pad.py (which build it). Plain Python: Blender's Python imports it too.

Millimetres: x from the console's middle (left to right), y back from its deck's front edge, z up from the table.

The console is the first Master System (1986). Seven photographs had their cameras solved together with ten corners, taken to be
the same left and right, and 20 corners of its printed boxes, scaled by its 365 mm width (the Computer History Museum's record):
three of Evan-Amos's on Wikimedia Commons (Sega-Master-System-Console-FL, -FR and -BL.jpg), the Home Computer Museum's from above
and behind, and the Centre for Computing History's of its two ends. They agree to 1 to 3 pixels, a fifth of a millimetre in the
largest, and the depth then comes out at 169 mm, against the record's 168. The photographs were then flattened onto each face and
read off:

- PLANES: the upper shell is flat faces: the front, leaning in; the deck, brushed black, with the legends; the hood; the ridge, a
  broad flat strip; the back's slope; the two hips from the ridge to the ends; the back and the ends, leaning in. BASE is the lower
  shell, set in under the lip, its front cut away.
- INSERT: the piece let into the hood, the ridge and the back's slope, a gap round it: the red panel, the buttons, the slot.
- SLOT, FLAP, LUGS: the cartridge slot, its dust flap 6.5 mm down, and the two blocks that key a cartridge.
- WELL: the card slot, cut out of the deck and the front. POWER, PORTS: the front's button and sockets.
- VENTS, REAR, COMB: the back's three rows of 53 holes on a 5 mm grid, its sockets, the notches along its foot.
- RIBS: 29 grooves down each end, open at the top, which make its edge a saw's.

The back is the European one's, with no channel switch. The POWER ON window is a green lens: Sega's service manual lists its light,
a green LED.

The Control Pad (PAD): three photographs solved the same way to 1 to 1.5 pixels: Evan-Amos's of two pads, and the ones that give the
scale, as the pad is beside a console: Commons' Sega Master System 20190714a.jpg and the Science Museum's. x from its middle, y away from
the player, z up from the table. The cartridge (CART) is the community's 108 x 69 x 16 mm, its front read off Evan-Amos's photograph.

The lettering is master_system_lettering.svg (MASTER SYSTEM/Power Base and CONTROL PAD, traced off the photographs) and SEGA's
mark sega_logo.svg.

Each print is a texture; a region is (x, y, width, height) in pixels, a swatch a block's middle.
"""

import math

HEIGHT = 67.05                               # the ridge

# ---- The upper shell: the corners its faces' planes go through ----------------------------------------------------------
LIP = 14.8                                   # its foot, over the base
DECK = ((0.0, 34.5), (24.85, 42.5))          # the deck, front to back: (y, z)
HOOD = ((24.85, 42.5), (105.2, HEIGHT))      # the hood, from the deck to the ridge
RIDGE = (105.2, 137.7)
SLOPE = ((137.7, HEIGHT), (165.9, 43.8))     # the back's slope
FRONT = ((-1.35, LIP), (0.0, 34.5))          # the front and the back, leaning in: (y, z)
BACK = ((167.6, LIP), (165.9, 43.8))
SIDE = ((182.5, LIP), (180.8, 43.8))         # the ends, leaning in: (x, z)
HIP = ((180.8, 43.8), (131.9, HEIGHT))       # the hips, from the ends to the ridge: (x, z)
EDGE = 0.9                                   # its edges' rounding
BASE = dict(side=((180.4, 0.0), (181.6, LIP)), front=((8.3, 0.0), (-0.2, LIP)), back=((165.1, 0.0), (166.6, LIP)), edge=0.8)


def line(points, t):
    """The height at t on a straight line through two (t, height) points."""
    (a, za), (b, zb) = points
    return za + (zb - za) * (t - a) / (b - a)


def deck_z(y):
    return line(DECK, y)


def hood_z(y):
    return line(HOOD, y)


def slope_z(y):
    return line(SLOPE, y)


def front_y(z):
    (y0, z0), (y1, z1) = FRONT
    return y0 + (y1 - y0) * (z - z0) / (z1 - z0)


def back_y(z):
    (y0, z0), (y1, z1) = BACK
    return y0 + (y1 - y0) * (z - z0) / (z1 - z0)


# ---- The deck and the front ----------------------------------------------------------------------------------------------
OVERLAY = dict(x=180.2, y=(3.1, 24.2))       # the brushed black sheet on the deck
STRIPE = (21.75, 22.55)                      # its red stripe, along y
STEP = (24.7, 25.3)                          # the bright line where the deck meets the hood
SHEET = 26.6                                 # how far back what is printed of them goes, on to the hood
WELL = dict(x=(55.6, 110.0), y=18.6, sill=20.2, floor=19.5, shelf=15.2, trim=1.2, label=(63.5, 99.5, 1.0, 11.8))
#                                              the card slot: its floor, and how far back that goes before the slot's gap
POWER = dict(x=(-152.6, -124.2), z=(14.4, 29.8), hole=(-153.1, -123.7, 30.6), out=3.0, on=1.9)
PORTS = dict(x=(-31.6, 31.6), z=(18.9, 32.4), deep=1.0, at=(-16.3, 16.3), middle=26.2, size=(18.8, 10.0), hole=8.0)

# ---- The insert ------------------------------------------------------------------------------------------------------------
INSERT = dict(x=(2.7, 123.0), y=(27.9, 142.8), gap=0.9)
PANEL = dict(x=(3.7, 122.1), y=(28.6, 104.9), up=0.35)                  # the red panel, standing a little out of the hood
BUTTONS = dict(reset=(9.2, 29.7), pause=(95.6, 116.1), y=(85.0, 91.0), up=2.6)
WINDOW = [(41.0, 55.2), (42.1, 59.6), (50.5, 57.4)]                     # the green lens in POWER ON's arrow
SEAM = 133.6                                                           # the line across the insert behind the slot
SLOT = dict(x=(5.6, 119.4), y=(107.3, 130.0), floor=60.5, back=126.2, deep=22.0)
FLAP = dict(x=(6.6, 118.4), y=(107.7, 125.9), thick=1.0, lines=(19.6, 105.9))
LUGS = dict(wide=8.4, y=122.9, down=0.6)
CART = dict(size=(108.0, 16.0, 69.0), y=115.9, inserted=41.0, above=66.0, label=(-52.4, 52.4, 53.8), grooves=(51.4, 49.4, 47.4),
            key=(43.0, 4.6, 45.0))       # its keyed corners at the back: from which x, how deep, how far up

# ---- The back and the ends ---------------------------------------------------------------------------------------------------
VENTS = dict(first=-129.8, pitch=5.0, count=53, rows=(146.7, 151.7, 156.6), hole=(2.7, 2.7))
REAR = dict(x=(-147.0, -62.2), z=(LIP + 0.2, 41.0), label=19.3, din=(-77.3, 29.4, 9.2), rf=(-117.8, 26.7, 6.8), dc=(-137.9, 25.7, 5.2))
COMB = dict(first=-10.0, pitch=5.0, count=25, wide=2.3, high=4.7)
COVER = (18.6, 108.0, 9.5)                   # the expansion port's cover in the base's back: left, right and top
RIBS = dict(first=40.6, pitch=3.98, count=29, width=2.0, foot=19.6, deep=1.3)

# ---- The print: the console's -------------------------------------------------------------------------------------------------
ATLAS = 1024
REGIONS = dict(panel=(0, 0, 840, 541), words=(0, 578, 768, 63), power=(0, 664, 250, 66), control1=(254, 664, 250, 66),
               control2=(508, 664, 250, 66), card=(762, 664, 262, 57), rear=(0, 748, 680, 39), label=(0, 810, 700, 196),
               deck=(800, 756, 96, 248))
WORDS = (-133.2, -28.2, 86.4, 95.0)          # SEGA MASTER SYSTEM/Power Base on the hood: x0, x1, y0, y1
SEGA = (-131.9, -110.6, 88.0, 94.2)          # SEGA's own place in it
LABELS = dict(power=(-154.6, -122.8, 3.4, 11.8), control1=(-32.6, -0.8, 3.4, 11.8), control2=(0.0, 31.8, 3.4, 11.8),
              card=(116.6, 153.7, 5.0, 11.8 + 1.27))
CART_LABEL = (104.8, 29.4)                   # the cartridge's label, w x h: over its front's top and its end
SWATCHES = {name: (862 + 36 * (k % 4), 20 + 36 * (k // 4)) for k, name in enumerate(
    ("body", "deck", "dark", "red", "line", "white", "steel", "brown", "lens", "lit", "cart", "grey", "pin", "stem"))}
# A black part's swatch is its brightest: the light baked into the vertex colours takes it down to black.
COLOURS = dict(body="#74767B", deck="#0F0F11", dark="#060607", red="#C4302B", line="#8B8D90", white="#E6E6E2", steel="#A9ABAE",
               brown="#8A5A34", lens="#1E4A40", lit="#38DE74", cart="#232326", grey="#3A3B3E", pin="#808286", stem="#1A1A1C")

# ---- The Control Pad ---------------------------------------------------------------------------------------------------------------
PAD = dict(half=(59.5, 23.7), wide=(60.0, 25.0), r=2.6, seam=7.4, face=14.75, top=16.8,      # half its top; half its seam
           bar=(-53.8, -51.6),                                                             # its raised parts' tops and feet: x
           block=((-5.2, -7.5), (11.6, 8.6)), ledge=((-6.0, -7.6), (-18.0, -16.6)),            # x, y
           dpad=dict(at=(-29.2, 0.0), well=(31.8, 11.0), size=(28.4, 10.2), top=16.7, dip=5.0),   # its well and itself: width, corner
           buttons=((22.4, -6.1), (42.7, -6.1)), well=7.4, r_button=6.1, up=17.3,
           cable=(11.6, 7.0), lead=2.3, at=(-92.0, -76.0, -7.0))                          # where it leaves; where the pad lies, its turn
PAD_ATLAS = (1024, 512)
PAD_REGIONS = dict(face=(0, 0, 1024, 408))
PAD_VIEW = (-60.0, 60.0, -23.9, 23.9)        # what `face` shows: x and y
PAD_SWATCHES = {name: (20 + 36 * k, 460) for k, name in enumerate(("body", "dark", "cable"))}
PAD_COLOURS = dict(body="#74767B", dark="#060607", cable="#2B2C2F")

FPS = 30
LENGTH = 240                                 # 8 s

# ---- The light in it -----------------------------------------------------------------------------------------------------------------
# What a studio's lamps would leave on its black plastic, seen as the card is seen (mega_drive_layout.sheen()): it stays black, and
# its faces and edges tell apart. Each lamp: where it is as the viewer sees it (x right, y up, z towards them), how bright, how sharp.
YAW, PITCH = -8.0, 50.0                      # how the card is turned: its right end to the viewer, its top up
LAMPS = (((-0.20, 0.92, 0.33), 0.055, 4.0), ((0.0, 0.72, 0.70), 0.27, 45.0), ((0.0, -0.05, 1.0), 0.32, 50.0),
         ((-0.66, 0.50, 0.56), 0.20, 14.0), ((0.72, 0.48, 0.50), 0.22, 12.0), ((0.0, 0.99, 0.12), 0.18, 20.0),
         ((0.0, -0.72, 0.69), 0.12, 5.0), ((0.22, 0.54, 0.81), 0.40, 300.0), ((-0.24, 0.57, 0.79), 0.40, 300.0))


def unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)
