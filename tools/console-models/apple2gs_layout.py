"""The Apple IIGS card's measurements, shared by apple2gs_print.py and apple2gs_screens.py (which draw its printing and its
screen), apple2gs_video.py (its video) and apple2gs.py and apple2gs_devices.py (which build it). Plain Python: Blender's
Python imports it too.

Millimetres: x from the computer's middle (left to right), y back from its front edge, z up from the table. All of it was
measured from photographs, none of them copied:

- the computer from seven of them (a seller's four sides, computers.popcorn.cx, Carleton University, one on Wikimedia
  Commons), their cameras solved together with it, scaled by its published width, 290 mm: 351 deep (published: 349), its
  case 112 high (117 with its feet);
- the AppleColor RGB monitor from six of one (a seller's), its size from two photographs of a whole set on Commons whose
  cameras the computer beneath it solves: its front 315 x 254, 378 deep;
- the Apple 3.5 Drive from the same set's and one more: 121 x 208 x 50 (published: 121 x 210 x 56, with its feet);
- the mouse from the two of the set;
- the keyboard from straight above and from its two ends (Deskthority), scaled by its keys' pitch, 19.05 mm, in both.

The monitor stands at MONITOR["scale"] of its size, so that it doesn't outshine the computer; everything else is true to
size. Its own measurements here are the real ones, from its own front's foot.

One texture (ATLAS square, REGIONS, and SWATCHES for plain colours); the glass has its own, the video's first frame
(apple2gs_screen.png). REGIONS' names are the views apple2gs_print.py draws. The plastic is as it was new, a neutral light
grey: its hue and its saturation are an unaged set's in a white cabinet, not the yellow of most that survive. It has a tone
for each way it faces (front, case, deck), as the launcher's lights redden what faces the viewer.

The clip's timing is here too: apple2gs_screens.py follows it frame for frame.
"""

import math

FPS = 30
LENGTH = 360                 # 12 s

# -- The computer ----------------------------------------------------------------------------------------------------

FEET = 4.0
WIDTH, DEPTH, HEIGHT = 290.0, 352.0, 112.3
LIP = dict(back=42.0, z=(22.8, 29.8), rise=0.0974)      # the shelf along its front, up to the lid; then the lid's foot rises
GROOVE = dict(z=17.0, rise=0.1008)                      # the joint round the base, below the shelf's edge
LID = dict(half=145.3, y=(40.5, 42.3), back=351.0, r=2.6)
PITCH = 10.25                                           # Snow White's grooves, a hair over 10 mm apart
TOP_GROOVES = dict(count=27, y=(72.0, 346.0), open=(90.0, 325.0), shut=(12, 13, 14), wide=2.2)
SIDE_GROOVES = dict(z=(100.5, 90.3, 80.0, 69.7), y=(72.0, 349.0), wide=1.3)
APPLE = (-123.0, -109.2, 41.5, 57.5)                    # the rainbow apple on its front: x0, x1, z0, z1
NAME = (-102.6, -67.3, 42.4, 53.8)                        # Apple IIGS: x0, x1, z0, z1
LIGHT = dict(foot=(114.8, 20.8), top=(117.2, 32.6), wide=2.3)       # the power light on the shelf, leaning: x, y


def lip_top(y):
    """The height of the shelf, and of the lid's foot behind it."""
    (z0, z1), back = LIP["z"], LIP["back"]
    return z0 + (z1 - z0) * y / back if y < back else z1 + LIP["rise"] * (y - back)


def groove(y):
    return GROOVE["z"] + GROOVE["rise"] * y


# -- The monitor -----------------------------------------------------------------------------------------------------

MONITOR = dict(
    scale=0.76, at=(0.0, 46.0), foot=9.0, half=157.5, height=254.0, r=10.0, seam=104.3, front=113.0,
    waist=(116.8, 129.0), back=dict(half=145.5, height=215.0, r=5.0, edge=315.0, middle=378.0, fall=0.46),
    opening=dict(half=128.5, z=(29.2, 223.0), r=3.0), glass=dict(half=(116.0, 87.0), z=126.5, r=9.0, bow=(0.026, 0.03), deep=9.0,
                                                                    bulge=7.0),
    grooves=dict(first=9.0, count=20, y=(131.0, 313.0), wide=1.9), slots=dict(count=27, wide=2.0),
    switch=(152.0, 178.0, 182.6, 192.4), wheels=((153.0, 177.5, 151.6, 161.0), (153.0, 177.5, 131.0, 140.4)),
    apple=(-120.5, -111.0, 7.5, 18.6), light=((111.6, 8.0), (114.6, 20.4), 2.4))
GLASS_MM = (236.0, 178.0)    # the glass's picture: a little more than it, so that its edges always have some
GLASS_PX = (590, 446)        # the still's and the video's, 2.5 pixels to the millimetre

# -- The 3.5 drive ---------------------------------------------------------------------------------------------------

DRIVE = dict(half=60.4, depth=207.8, height=50.4, feet=3.0, r=2.6, at=(-230.0, 74.0), slot=(-47.7, 46.2, 33.2, 38.4),
             seam=35.8, light=(-60.4, -54.6, 35.0, 36.7), button=(49.6, 60.4, 32.6, 38.2), hole=54.6,
             apple=(-48.0, -39.3, 4.5, 14.8), grooves=dict(first=-46.3, count=10, y=(31.0, 203.0), wide=1.9))
DISK = dict(size=(90.0, 94.0), thick=3.3, seat=-6.0, wait=108.0, popped=34.0)       # 3.5-inch: across, along; its outer
                                                    # edge behind the drive's face when seated, before it, and once ejected

# -- The keyboard ----------------------------------------------------------------------------------------------------

U = 19.05
KEYBOARD = dict(half=190.8, depth=103.2, r=5.0, at=(-40.0, -131.2), rim=4.0, lip=5.4, gap=3.2, sunk=1.4,
                strip=dict(half=141.8, back=125.0, z=(4.4, 27.6), r=4.0), port=(114.0, 20.6, 7.4),
                power=(-91.0, -53.2, 104.0, 120.6, 4.5), triangle=-85.0, apple=(-118.6, -110.0, 109.0, 118.6))
DECK = ((0.0, 20.3), (13.0, 20.7), (22.7, 21.2), (32.5, 22.0), (42.4, 22.9), (52.2, 24.3), (62.1, 26.3), (71.9, 28.4),
        (81.8, 30.9), (91.6, 33.4), (103.2, 36.6))   # its deck's curve from front to back: y, z
KEY_X0 = -186.2                                     # the main block's left edge, from the keyboard's middle
ROW_Y = {5: 3.8, 4: 22.7, 3: 41.6, 2: 60.5, 1: 79.7, 0: 98.9}      # each row's front edge, from the space bar's; 0 the last's back
PAD_U = 15.53                                       # the keypad's left edge, in units
BLANK = (14.52, 15.51)                              # the blank column between the main block and the keypad
KEY = dict(gap=0.55, skirt=1.5, high=5.3, side=2.5, front=2.7, back=2.3)


def deck(y):
    """The height of the keyboard's deck, y back from its front."""
    y = min(DECK[-1][0], max(0.0, y))
    for (y0, z0), (y1, z1) in zip(DECK, DECK[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return DECK[-1][1]


def kx(u):
    return KEY_X0 + u * U


def _row(names, x0, row, legends):
    return [(n, x0 + i, row, 1.0, legend) for i, (n, legend) in enumerate(zip(names, legends))]


# (name, x in units, row (1 the digits' to 5 the space bar's), width in units, legend[, rows]). The US layout.
KEYS = (
    [("esc", 0.0, 1, 1.0, "esc")]
    + _row([f"d{k}" for k in "1234567890"] + ["minus", "equals"], 1.0, 1,
           ["!\n1", "@\n2", "#\n3", "$\n4", "%\n5", "^\n6", "&\n7", "*\n8", "(\n9", ")\n0", "_\n-", "+\n="])
    + [("delete", 13.0, 1, 1.5, "delete")]
    + [("tab", 0.0, 2, 1.5, "tab")]
    + _row(list("qwertyuiop") + ["lbracket", "rbracket"], 1.5, 2, list("QWERTYUIOP") + ["{\n[", "}\n]"])
    + [("control", 0.0, 3, 1.75, "control")]
    + _row(list("asdfghjkl") + ["semicolon", "quote"], 1.75, 3, list("ASDFGHJKL") + [":\n;", '"\n\''])
    + [("return", 12.75, 3, 1.75, "return")]        # its upper half, RETURN_TOP, stands in the row above
    + [("lshift", 0.0, 4, 2.25, "shift")]
    + _row(list("zxcvbnm") + ["comma", "period", "slash"], 2.25, 4, list("ZXCVBNM") + ["<\n,", ">\n.", "?\n/"])
    + [("rshift", 12.25, 4, 2.25, "shift")]
    + [("caps", 0.0, 5, 1.0, "caps\nlock"), ("option", 1.0, 5, 1.0, "option"), ("command", 2.0, 5, 1.75, "\u2318"),
       ("grave", 3.75, 5, 1.0, "~\n`"), ("space", 4.75, 5, 4.75, ""), ("backslash", 9.5, 5, 1.0, "|\n\\"),
       ("left", 10.5, 5, 1.0, "\u2190"), ("right", 11.5, 5, 1.0, "\u2192"), ("down", 12.5, 5, 1.0, "\u2193"),
       ("up", 13.5, 5, 1.0, "\u2191")]
    + _row(["clear", "np_eq", "np_slash", "np_star"], PAD_U, 1, ["clear", "=", "/", "*"])
    + _row(["np7", "np8", "np9", "np_plus"], PAD_U, 2, ["7", "8", "9", "+"])
    + _row(["np4", "np5", "np6", "np_minus"], PAD_U, 3, ["4", "5", "6", "\u2212"])
    + _row(["np1", "np2", "np3"], PAD_U, 4, ["1", "2", "3"])
    + [("enter", PAD_U + 3.0, 4, 1.0, "enter", 2), ("np0", PAD_U, 5, 2.0, "0"), ("np_dot", PAD_U + 2.0, 5, 1.0, ".")]
)
RETURN_TOP = 13.5                                   # where RETURN's upper half starts, in units
RESTART = ("control", "command")                    # held while Reset, the key with the triangle, is pressed
PLAYED = ("down", "up", "space")


def key_box(x, row, wide, rows=1):
    """A key's foot: x0, x1, y0, y1 in the keyboard's frame (a tall one goes on into the rows before it)."""
    g = KEY["gap"]
    return kx(x) + g, kx(x + wide) - g, ROW_Y[row + rows - 1] + g, ROW_Y[row - 1] - g


# -- The mouse -------------------------------------------------------------------------------------------------------

MOUSE = dict(at=(181.5, -124.0), half=27.5, long=99.0, r=6.0, seam=6.2,
             top=((0.0, 14.0), (28.0, 22.9), (34.0, 24.4), (40.0, 24.6), (99.0, 14.0)),      # y from under the palm, z
             button=(17.5, 62.0, 92.0), apple=(-20.5, -13.0, 13.0, 22.0))


def mouse_top(y):
    for (y0, z0), (y1, z1) in zip(MOUSE["top"], MOUSE["top"][1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return MOUSE["top"][-1][1]


# -- The printing ----------------------------------------------------------------------------------------------------

ATLAS = 2048
REGIONS = dict(keys=(0, 0, 1413, 385), mtop=(1417, 0, 555, 475), front=(0, 389, 1164, 340), dtop=(1168, 389, 242, 416),
               lip=(0, 733, 1164, 172), disk=(1417, 479, 324, 326), mouse=(1745, 479, 220, 396), dfront=(1168, 809, 484, 204),
               top=(0, 909, 698, 749), mouse_side=(702, 909, 297, 78), mside=(1659, 879, 357, 410), side=(702, 1017, 953, 305),
               back=(702, 1326, 698, 271), mback=(1404, 1326, 438, 324), strip=(0, 1662, 1058, 85), dside=(1062, 1662, 312, 77),
               mfoot=(0, 1751, 1011, 96), foot=(0, 1851, 873, 72))
_K, _M = KEYBOARD, MONITOR["back"]
BOXES = dict(                                       # what each region shows: across from, to, up from, to
    keys=(-_K["half"], _K["half"], 0.0, _K["depth"]), strip=(-143.0, 143.0, _K["depth"], _K["depth"] + 23.0),
    front=(-145.5, 145.5, 28.0, 113.0), lip=(-145.5, 145.5, 0.0, 43.0), foot=(-145.5, 145.5, 0.0, 24.0),
    top=(-145.5, 145.5, 40.0, 352.0), side=(0.0, 353.0, 0.0, 113.0), back=(-145.5, 145.5, 0.0, 113.0),
    mfoot=(-158.0, 158.0, 0.0, 30.0), mtop=(-146.0, 146.0, 129.0, 379.0), mside=(129.0, 317.0, 0.0, 216.0),
    mback=(-146.0, 146.0, 0.0, 216.0), dfront=(-60.5, 60.5, 0.0, 51.0), dtop=(-60.5, 60.5, 0.0, 208.0),
    dside=(0.0, 208.0, 0.0, 51.0), mouse=(-27.5, 27.5, 0.0, 99.0), mouse_side=(0.0, 99.0, 0.0, 26.0),
    disk=(-45.0, 45.0, 0.0, 94.0))

COLOURS = dict(
    front="#BFCDA9", case="#BDC1B8", deck="#CBCAB2", under="#8C9DA0", joint="#BBBCA8",      # the plastic, by the way it faces
    key="#D6D3BC", key_front="#CFD2B0", key_side="#C7C9C1", well="#87908A", recess="#A9B59F",
    lit="#B5BFB0", shady="#BECA91", key_shade="#E3D791",
    dark="#26282A", black="#141618", foot="#4A4D49", metal="#A9ABA8", cable="#94968A", plug="#A0A294", ink="#3A3D3B",
    green="#59F02E", red="#FF3B22", red_off="#4A2A26", label="#EFEFEA", shell="#3E6FB6", shutter="#C3C7CC", mask="#0E1412")
SWATCHES = {name: (24 + 44 * k, 1960) for k, name in enumerate(COLOURS)}


# -- The clip --------------------------------------------------------------------------------------------------------

DISK_IN = (10, 20, 24, 40)          # the disk appears, waits, and slides in from and to
RESTARTS = (50, 318)                # the frames Reset goes down, Control and Command held round it
ROM = (54, 78)                      # Apple IIgs, the machine's own name and its maker's
WELCOME = (78, 134)                 # Welcome to the IIGS, its thermometer filling
TITLE = (134, 180)
RETURN = 170                        # RETURN goes down
GAME = (180, 322)                   # and play goes on until the machine is restarted
TAPS = dict(up=((194, 206), (250, 262)), down=((218, 236),), space=((200, 202), (212, 214), (226, 228), (240, 242), (256, 258), (272, 274)))   # from, to
EJECT = (284, 290, 300, 314)        # the button goes in, the disk springs out, waits, and is taken away
NAME_AGAIN = (322, 338)             # then Apple IIgs again, and no disk to start from
READS = ((44, 47), (56, 128), (136, 158), (180, 188), (282, 288), (324, 336))       # when the drive's light is lit


def lit(f):
    """Whether the drive's in use light is on at frame f: it flickers as it reads."""
    return any(a <= f < b for a, b in READS) and (f // 3) % 5 != 4


def leaning(foot, top, wide):
    """A leaning light's four corners, from its foot's and its top's middles."""
    (x0, y0), (x1, y1) = foot, top
    return [(x0 - wide / 2, y0), (x0 + wide / 2, y0), (x1 + wide / 2, y1), (x1 - wide / 2, y1)]


def back_half(y):
    """Half the monitor's width y back, where its back curves round."""
    b = MONITOR["back"]
    reach = b["middle"] - b["edge"]
    r = (b["half"] ** 2 + reach ** 2) / (2 * reach)
    return b["half"] if y <= b["edge"] else math.sqrt(max(0.0, r ** 2 - (y - b["middle"] + r) ** 2))
