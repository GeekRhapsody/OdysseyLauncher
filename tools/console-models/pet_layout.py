"""The Commodore PET card's measurements, shared by pet_print.py (which draws its printing and screens) and pet.py
(which builds it). Plain Python: Blender's Python imports it too.

The Commodore PET 2001 (1977), the first model: 438 mm wide, 483 deep and 394 high (17.25 x 19 x 15.5 inches, The Henry
Ford's figures for one), its parts placed from two photographs of it on Wikimedia Commons (Commodore 2001 Series-IMG
0448b.jpg, from the front at three-quarters; Commodore-pet-tastatur.jpg, its keyboard from above) and its monitor's
9-inch tube.

Millimetres: x from its middle (left to right), y back from its front edge, z up from the table. The case is its side
outline (PROFILE) across its width, on a black plinth set in under it: the low front, the deck sloping up to the black
band (the band's face leaning back), the flat top behind it. On the deck (its own frame, DECK: x, s up the slope from
its front, h off it): the cassette deck at its left (its housing, the five piano keys at its front, the door behind
them, hinged along its front edge, which tilts open to take a cassette), the keyboard's 11 x 5 keys in the middle and
the numeric pad's 4 x 5 at its right, each set in a dark plate. The monitor's hood (HOOD) on the top: a frustum, its
front leaning back, narrowing and dropping to the back, its front sunk round the tube (its own frame: u across, v up it,
w out of it).

Two textures: the print (ATLAS square, REGIONS: `band` the black band's printing, `keys` the keys' tops from above along
the slope, `housing` the cassette deck's top round the door, `door` the door's smoked window, `cassette` a made-up
game's cassette from above, and swatches) and the screens (MEDIA_REGIONS: 40 x 25 characters of 8 x 8 pixels, 320 x
200). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH, HEIGHT = 438.0, 483.0, 394.0
HALF = WIDTH / 2
PLINTH = dict(inset=14.0, z=24.0)
DECK_FOOT, DECK_TOP = (6.0, 70.0), (212.0, 124.0)   # the deck's front and back edges (y, z)
BAND = ((212.0, 124.0), (222.0, 186.0))             # the black band's foot and top (y, z)
TOP = 190.0
PROFILE = [(0.0, PLINTH["z"]), (0.0, 64.0), DECK_FOOT, DECK_TOP, BAND[1], (226.0, TOP), (DEPTH, TOP),
           (DEPTH, PLINTH["z"])]
NECK = dict(rect=(-160.0, 160.0, 240.0, 460.0), z=(TOP - 2.0, TOP + 8.0))

HOOD = dict(front=(236.0, 262.0), back=470.0, z0=TOP + 8.0, width=(360.0, 300.0), top=(HEIGHT, 318.0))
RECESS = dict(border=13.0, depth=18.0)
TUBE = dict(size=(188.0, 141.0), v=102.0, w=-11.0, bulge=6.0)   # the glass: w, h; its middle up the face; its place

CASSETTE_DECK = dict(x=(-205.0, -99.0), s=(18.0, 162.0), h=18.0)   # the housing, from the deck up
PIANO = dict(names=("rec", "play", "rew", "ffwd", "stop"), s=(20.0, 48.0), h=6.0, gap=1.5)
DOOR = dict(x=(-198.0, -106.0), s=(56.0, 152.0), t=14.0)        # its front edge its hinge
CASSETTE = dict(size=(88.0, 62.0, 10.0), s=16.0, h=2.0)          # w, along the door, t; where it sits in the door

U = 17.0                                                         # the keys' pitch
KEYS = dict(x=-81.0, s=40.0, plate=3.0, height=6.0, cap=(15.0, 13.0))   # the main keys' left edge and front row's front
PAD_X = 130.0                                                    # the numeric pad's left edge
MAIN = [
    ["!", "\"", "#", "$", "%", "'", "&", "\\", "(", ")", "←"],
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "↑"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L", ":", "RETURN"],
    ["Z", "X", "C", "V", "B", "N", "M", ",", ";", "?", None],     # None: RETURN, two rows tall, takes it
    ["SHIFT", "RVS", "@", "[", "]", "SPACE", None, "<", ">", "STOP", "SHIFT"],   # SPACE two wide
]
PAD = [
    ["CLR", "CRSR↕", "CRSR↔", "DEL"],
    ["7", "8", "9", "/"],
    ["4", "5", "6", "*"],
    ["1", "2", "3", "+"],
    ["0", ".", "-", "="],
]
KEY_COLOURS = {"RETURN": "red", "SPACE": "red", "SHIFT": "red", "CLR": "red", "DEL": "red", "RVS": "blue",
               "STOP": "blue", "CRSR↕": "blue", "CRSR↔": "blue"}
TYPED = ("L", "O", "A", "D", "R", "U", "N", "RETURN")             # the keys the clip presses, each its own node

SCREEN = dict(chars=(40, 25), pixels=(320, 200), ink="#DDF2F0", paper="#1C2325")
MADE_UP = ("hivehstl", "arcade")
NAME = "HIVE HUSTLE"

COLOURS = dict(case="#E6E3D8", plinth="#1A1A1C", band="#151517", silver="#C8CACC", plate="#2A2A2C", key="#E6E4DC",
               face="#BCC6CC", red="#C8302A", blue="#2C8CC8", dark="#121214", piano="#202022", smoke="#2A2C30",
               tube="#2E3436", neck="#B9B7AF", cassette="#F2F0EA", tape="#3A2A22")

REGIONS = dict(band=(0, 0, 876, 126), keys=(0, 134, 726, 232), housing=(734, 134, 180, 244),
               door=(0, 386, 184, 192), cassette=(192, 386, 220, 155))
SWATCHES = {name: (24 + 32 * (k % 12), 880 + 32 * (k // 12)) for k, name in enumerate(COLOURS)}
SCREENS = ("boot", "l", "lo", "loa", "load", "play", "search", "found", "ready", "run", "game1", "game2")
MEDIA_REGIONS = {name: (340 * (k % 3), 204 * (k // 3), 320, 200) for k, name in enumerate(SCREENS)}

FPS = 30
LENGTH = 300                 # 10 s


def slope():
    (y0, z0), (y1, z1) = DECK_FOOT, DECK_TOP
    return math.atan2(z1 - z0, y1 - y0)


def deck_length():
    (y0, z0), (y1, z1) = DECK_FOOT, DECK_TOP
    return math.hypot(y1 - y0, z1 - z0)


def deck_point(x, s, h):
    """The model's point x across the deck, s up its slope from its front edge and h off it."""
    a = slope()
    y0, z0 = DECK_FOOT
    return x, y0 + s * math.cos(a) - h * math.sin(a), z0 + s * math.sin(a) + h * math.cos(a)


def hood_lean():
    y0, y1 = HOOD["front"]
    return math.atan2(y1 - y0, HOOD["top"][0] - HOOD["z0"])


def face_point(u, v, w):
    """The model's point u across the hood's front from its middle, v up it from its foot and w out of it."""
    a = hood_lean()
    return u, HOOD["front"][0] + v * math.sin(a) - w * math.cos(a), HOOD["z0"] + v * math.cos(a) + w * math.sin(a)


def face_height():
    y0, y1 = HOOD["front"]
    return math.hypot(y1 - y0, HOOD["top"][0] - HOOD["z0"])


def key_rects():
    """Every key: (legend, x0, x1, s0, s1), the rows from the back (the top row) to the front; its pitch's square."""
    out = []
    rows = len(MAIN)
    for r, row in enumerate(MAIN):
        s1 = KEYS["s"] + (rows - r) * U
        for c, legend in enumerate(row):
            if legend is None:
                continue
            x0 = KEYS["x"] + c * U
            wide = 2 if legend == "SPACE" else 1
            tall = 2 if legend == "RETURN" else 1
            out.append((legend, x0, x0 + wide * U, s1 - tall * U, s1))
    for r, row in enumerate(PAD):
        s1 = KEYS["s"] + (rows - r) * U
        for c, legend in enumerate(row):
            out.append((legend, PAD_X + c * U, PAD_X + (c + 1) * U, s1 - U, s1))
    return out


def keys_span():
    """The keys' region on the deck: (x0, x1, s0, s1)."""
    return KEYS["x"] - 3.0, PAD_X + 4 * U + 3.0, KEYS["s"] - 3.0, KEYS["s"] + len(MAIN) * U + 3.0


def piano_rects():
    """The cassette deck's five piano keys: (name, x0, x1)."""
    x0, x1 = CASSETTE_DECK["x"]
    inner = (x1 - x0 - 12.0) / len(PIANO["names"])
    return [(name, x0 + 6.0 + k * inner + PIANO["gap"] / 2, x0 + 6.0 + (k + 1) * inner - PIANO["gap"] / 2)
            for k, name in enumerate(PIANO["names"])]
