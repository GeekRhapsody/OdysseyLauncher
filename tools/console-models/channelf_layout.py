"""The Fairchild Channel F card's measurements, shared by channelf_print.py (which draws its printing) and channelf.py (which builds it). Plain Python:
Blender's Python imports it too.

The first model of 1976, the Fairchild Video Entertainment System. Millimetres: x from its middle (to its right), y back from the front edge of its top,
z up from the table. Measured from five photographs of three consoles on Wikimedia Commons, their cameras solved together with the shape: Evan-Amos's
(CC BY-SA 3.0), Jzh2074's from the front, and three of one in a travelling museum in Brazil by Sintegrity (CC BY-SA 4.0). They are only measured: nothing is
traced from them. The scale is the Computer History Museum's depth, 13 inches (330 mm); the width then comes out at 313 mm (it says 12 inches, 305) and the
height at 86 (3.5 inches, 89). The Videocart is from The wub's photograph of two lying on that museum's console (CC BY-SA 4.0, its camera solved too):
100 mm wide and 141 long, against the 102 x 137 x 22 of the 8-track tape it was made like.

The console: a black tub with walnut on its front and its sides, all three leaning out down to a foot that overhangs a narrower black base (FOOT, RIM, BASE).
The tub's rim runs level along the back half and slopes down to the front from the KNEE; the front deck lies between its slopes. The lid (LID) is one
piece of glossy black plastic: its flat top, a round nose and an apron leaning down to the deck, cut away over the cartridge's bay. On the deck, the key panel
(PANEL, KEYS) and the bay (BAY), a floor a little higher with a guide wall at its left, the ribbed door, INSERT CARTRIDGE and the Press to Eject bar.

A hand controller (GRIP, KNOB) lies on its ribbed face, its knob a rounded triangle. Its section and its knob are from US patent 4,085,301's drawings, its
size from Evan-Amos's photograph, whose camera is solved: 168 mm from end to end, against about 169 in Sintegrity's photograph from above.

One texture (ATLAS square): each region of it is a view (VIEWS, in millimetres) drawn into a rectangle (REGIONS, in pixels), and SWATCHES are the flat tones.
"""

import math

YAW, PITCH = -20.0, 40.0                                    # degrees: the right end towards the viewer, then the top tipped up

FOOT = dict(half=156.5, front=-9.0, back=320.5, z=23.6)     # the walnut's lower edge
RIM = dict(half=145.7, z=48.9, back=311.0, wide=4.2)        # its upper edge at the front; the back's; how wide the tub's rim is
KNEE = dict(y=90.0, z=86.1)                                 # where the rim stops rising
BASE = dict(top=(153.0, -5.0, 317.0), foot=(140.6, 6.2, 308.0))         # half its width, its front and its back, under the walnut and at the table
DECK = 50.5                                                 # the front deck's height
WALL = ((-129.5, 11.0), (-118.0, 71.0), (122.0, 77.0), (134.0, 10.0))   # the feet of the rim's slopes on the deck: the left's front and back, the right's back and front

LID = dict(half=122.8, y=(92.0, 309.0), z=86.1, foot=(69.3, 52.5), side=(-118.8, 3.6))      # its top; the apron's foot (y, z) and its ends there
NOSE = ((92.0, 86.1), (89.6, 85.8), (87.6, 84.9), (86.2, 83.4), (85.4, 81.6))               # its round front (y, z), from the top down
STRIP = dict(x=(-112.5, 114.5), y=(241.0, 262.3), lines=(257.9, 245.3), ends=(-108.5, 110.9), box=(-90.3, -55.5),
             words=(("VIDEO", -9.1, 17.3), ("ENTERTAINMENT", 28.1, 47.0), ("SYSTEM", 68.1, 23.9)))

PANEL = ((-116.5, 67.3), (3.0, 67.3), (3.0, 11.5), (-129.0, 11.5))      # the printed key panel's corners
WELL = dict(x=(-108.2, -11.4), y=(22.6, 43.2), deep=7.0)
KEYS = dict(x=(-97.3, -78.2, -59.1, -40.0, -20.9), y=33.0, foot=(8.9, 9.4), top=(7.1, 7.1), z=56.6, cap=6.7)
LINES = ((51.8, -87.0), (45.5, -107.1), (20.8, -107.1), (14.3, -87.0))  # the panel's white lines: y, and where each starts; they end at LINE_END
LINE_END = -10.3

GUIDE = dict(x=(9.4, 17.0), z=58.6, y=(76.0, 31.0, 24.0))   # the wall at the bay's left: its top, back to front, then down to the floor
BAY = ((4.0, 49.6), (9.1, 50.5), (19.0, 53.4), (77.0, 54.2))            # its floor from the front (y, z)
FRAME = dict(x=(32.0, 108.6), y=47.8, r=5.0)                # the line round INSERT CARTRIDGE, open at the door
EJECT = dict(x=(25.8, 114.4), y=(9.1, 29.3), words=(46.0, 91.5))
DOOR = dict(x=(19.6, 121.4), foot=(76.2, 54.4), top=(86.4, 80.0), ribs=(31.5, 109.5))

CART = dict(half=(48.5, 50.5), size=(141.0, 22.0), front=42.0, grip=25.0, z=54.8, middle=70.5, ridges=9)       # half its width behind its grip and at it

# A controller in its own frame: y along it from its cord's end, z up from the table; its section's corners from the ribbed face's middle round to the side,
# whose glossy part ends short of the body (GRIP side: where, and how wide the body is from there).
GRIP = dict(length=122.0, half=(25.5, 17.5), ribs=(7.0, 108.0, 23), side=(112.0, 21.4), collar=(131.0, 19.6, 16.8), bore=14.0)
SECTION = ((0.0, 17.5), (18.4, 17.5), (20.2, 16.9), (21.8, 15.4), (23.7, 12.6), (25.0, 9.0), (25.5, 4.8), (25.5, 0.0))
KNOB = dict(rim=155.5, corner=(20.5, 6.0), bulge=1.2, disc=5.7)
# The knob along its axis from its rim: how far, how much of its outline, and how round it is there (0 the triangle, 1 a circle that wide).
PROFILE = ((-25.0, 7.0, 1.0), (-17.0, 7.4, 1.0), (-13.0, 9.6, 1.0), (-9.0, 0.60, 0.45), (-5.0, 0.84, 0.15), (-1.6, 0.98, 0.0), (0.0, 1.0, 0.0),
           (1.8, 0.985, 0.0), (5.0, 0.90, 0.0), (8.6, 0.72, 0.12), (11.4, 0.48, 0.4), (12.8, 5.9, 1.0))
PADS = ((-45.0, -30.0, -21.0), (-131.0, -28.0, -38.0))      # each controller's cord end on the table and its turn, as the card shows them (seen)
CORD = 2.3
CORDS = (((-80.0, -13.0, 2.9), (-110.0, 6.0, 2.9), (-138.0, 30.0, 2.9), (-147.0, 64.0, 2.9)),           # their way to the console's left side, as the card
         ((-152.0, -4.0, 2.9), (-157.0, 20.0, 2.9), (-154.0, 58.0, 2.9)))                              # shows it
ALONG = (((-164.0, 130.0, 2.9), (-162.0, 300.0, 2.9), (-140.0, 338.0, 8.0)), ((-172.0, 150.0, 2.9), (-170.0, 318.0, 2.9), (-134.0, 352.0, 8.0)))   # and to its back
EXIT = ((-104.0, 40.0), (-92.0, 40.0))                      # where they leave the back (x, z)


def seen(x, y):
    """A point of the table as the card shows it (x to its right, y away from the viewer) in the console's frame."""
    a = math.radians(-YAW)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def rim(y):
    """The height of the tub's rim, and of the walnut's upper edge, y back from the front."""
    return KNEE["z"] - max(0.0, 1.0 - y / KNEE["y"]) * (KNEE["z"] - RIM["z"])


def side(z):
    """Half the console's width over the walnut at a height: its sides lean out down to the foot."""
    return FOOT["half"] - (FOOT["half"] - RIM["half"]) * (z - FOOT["z"]) / (RIM["z"] - FOOT["z"])


def apron(z):
    """How far back the lid's apron is at a height, on the slope from its foot to its nose."""
    (y0, z0), (y1, z1) = LID["foot"], NOSE[-1]
    return y0 + (y1 - y0) * (z - z0) / (z1 - z0)


def floor(y):
    """The height of the cartridge bay's floor."""
    for (y0, z0), (y1, z1) in zip(BAY, BAY[1:]):
        if y <= y1:
            break
    return z0 + (z1 - z0) * max(0.0, min(1.0, (y - y0) / (y1 - y0)))


# The light baked into the plastic: ambient, then lamps (towards it, power, sharpness), from the photographs' own shade.
AMBIENT = 0.36
LAMPS = (((0.0, 0.0, 1.0), 0.34, 1.5), ((0.0, -0.80, 0.60), 0.24, 3.0), ((0.85, -0.30, 0.42), 0.30, 2.0), ((0.0, -0.45, 0.89), 0.16, 12.0),
         ((-0.8, -0.3, 0.5), 0.10, 1.0), ((0.0, 0.85, 0.52), 0.18, 3.0))                    # the last for its back, when it's turned round


def lit(n):
    """How much of its colour a face shows where it faces n, one of the set's own directions."""
    total = AMBIENT
    for lamp, power, sharp in LAMPS:
        size = math.sqrt(sum(p * p for p in lamp))
        total += power * max(0.0, sum(p * q for p, q in zip(n, lamp)) / size) ** sharp
    return min(1.0, total)


COLOURS = dict(case="#4A4A47", lid="#4C4C4B", rim="#5D5E5A", wall="#1E1E1F", slope="#8A836C", gap="#363635", apron="#656566", panel="#454542", base="#5C5C59",
               dark="#141415", well="#232324", key="#2C2C2B", keycap="#E9E2C4", yellow="#EDC62A", door="#38383A", wing="#424246", bar="#4C4C49", pad="#373737",
               side="#3E3E3E", knob="#2A2A2A", cord="#3C3C3B", cart="#F2B21C", ink="#EFE9DA", cream="#EBDDB4", under="#2E2E2D", wood="#5E4536", woodDark="#2B1E18",
               woodLight="#7A5B48", flank="#7B5C4B", flankDark="#402C23", flankLight="#997561")

ATLAS = 2048
VIEWS = dict(deck=(-146.0, 146.0, 0.0, 80.0), strip=(-112.5, 114.5, 241.0, 262.3), wood=(0.0, 340.0, 0.0, 30.0), flank=(0.0, 340.0, 0.0, 72.0),
             lid=(-123.0, 123.0, 92.0, 309.0), door=(19.6, 121.4, 0.0, 28.0), under=(-141.0, 141.0, 6.0, 309.0), cart=(-50.5, 50.5, 0.0, 141.0),
             end=(-50.5, 50.5, 0.0, 22.0), keys=(-33.5, 33.5, -6.7, 6.7), grip=(0.0, 124.0, -18.6, 18.6), disc_l=(-5.7, 5.7, -5.7, 5.7),
             disc_r=(-5.7, 5.7, -5.7, 5.7))                 # each region's millimetres: x0, x1, y0, y1
REGIONS = dict(deck=(16, 16, 2016, 552), strip=(16, 592, 1816, 170), wood=(16, 786, 1700, 116), flank=(16, 922, 1700, 268), cart=(16, 1210, 440, 614),
               under=(480, 1210, 470, 505), lid=(974, 1210, 540, 476), door=(1538, 1210, 490, 135), end=(1538, 1369, 490, 107), keys=(1538, 1500, 490, 98),
               grip=(480, 1739, 1014, 278), disc_l=(1856, 592, 84, 84), disc_r=(1956, 592, 84, 84))
MARGIN = 10                                                 # the pixels each region's edges are carried out round it
SWATCHES = {name: (1752 + 44 * (k % 7), 810 + 44 * (k // 7)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 270                 # 9 s
