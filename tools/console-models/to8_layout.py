"""The Thomson TO8 card's measurements, shared by to8_print.py (which draws its printing), to8_screens.py (the monitor's screens),
to8_video.py (which draws the card's video), to8_devices.py (the monitor and the floppy) and to8.py (which builds it). Plain Python:
Blender's Python imports it too.

The set: Thomson's TO8D, the TO8 with a 3.5-inch drive in its right end, in front of Thomson's colour monitor of those years, the MC 9J-936
(their advertisement for the TO8 shows one of the same shape). The computer is measured from seven photographs whose cameras were solved
together (two on Wikimedia Commons, two at fplanque.com, the others at system-cfg.com and dcmoto and a video's still; medians 0.8 to 1.6
pixels), scaled by its keys' 19.05 mm: 438 x 279 mm (440 x 280 published) and 75 high, where 85 is published. The monitor is measured from two
photographs (gamopat-forum.com) and the drawing on its manual's cover (medians 1.5 to 2.7 pixels), scaled by its 36 cm tube, whose picture is
270 mm wide.

Millimetres. The computer: x from its middle (left to right), y back from its front, z up from the table; its deck is a plane at TILT, where a
place is (x, b, h), b up the slope from the front edge and h off it (place). The drive: u back along it and v up it from its window's lower
front corner, at LEAN. The monitor: x from its middle, y back from its shell's front, z up from the table. It stands in the set at AT, at its
real size, on monitor_stand.py's plain stand, STAND_HIGH high, which lifts its whole screen over the computer.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
from collections import namedtuple

import monitor_stand

# ---- The case --------------------------------------------------------------------------------------------------------
HALF, DEPTH = 219.0, 277.0
TILT, DECK = 7.8, (4.3, 31.5)                   # the deck's slope, and where its front edge is (y, z)
SEAM = (23.6, 0.126)                            # the line between the shells: its height in front, and its rise
LIP = (13.5, 0.1215)                            # the lower shell's rim: its lower edge, the same way
BOX = dict(half=210.0, side=[(20.0, 8.5), (22.0, 2.5), (26.0, 0.0), (275.0, 0.0), (276.0, 1.0), (276.0, 50.0), (20.0, 18.0)])      # (y, z)
STRIP = dict(x=(-50.4, 219.0), y=(118.7, 147.0), z=(49.0, 53.6))             # the raised part behind the keys, with the lights
GROOVE, SIGNS, LIGHTS = 133.0, 126.8, 140.2     # y of its groove, of its two signs and of its two lights
LIGHT_X, LIGHT = (144.5, 163.6), (5.7, 2.2)
LEDGE = dict(x=(-191.6, -50.0), y=(143.4, 147.0), z=53.0)                    # what's behind the function keys
# The raised cover with the vents, (y, z), and its ends.
COVER = [(145.4, 44.0), (146.2, 53.5), (147.2, 60.4), (148.8, 61.8), (257.4, 74.8), (259.4, 74.0), (261.4, 66.6), (263.0, 60.0)]
COVER_X = (-190.6, 219.0)
VENT = dict(first=-184.2, pitch=8.95, count=43, cut=27, short=16, wide=1.8, back=(213.8, 258.0), front=(166.8, 207.0), dash=6.05, bridge=1.4)
BAND = dict(x=(-42.4, 48.3, 193.0), y=(195.9, 207.7))                        # the blue strip over the cartridge lid, then the black one
LID = dict(x=(-42.4, 48.4), y=(167.2, 195.6), notch=(-23.1, 29.0, 158.8), gap=1.2)
NAME, WORDMARK = (61.0, 114.3, 196.9, 206.3), (144.1, 201.3, 0.0334)         # TO8D's ends, foot and top; THOMSON's left, foot and scale
SURROUND = [(149.0, 46.0), (149.2, 31.4), (156.0, 22.4), (267.0, 36.4), (267.0, 62.0)]          # the rim comes down round the drive, (y, z)

# The drive's window in the right end, its four corners (y, z), and what's in it: slot, recess, eject button (u0, u1, v0, v1), and its dark light.
WINDOW = [(157.6, 27.4), (260.4, 39.2), (254.8, 70.9), (152.0, 59.1)]
LEAN = 6.55
DRIVE = dict(face=217.0, slot=(5.0, 69.0, 19.4, 23.8), recess=(69.0, 98.0, 17.6, 29.0), eject=(69.6, 97.4, 8.6, 17.0), light=(57.0, 63.0, 11.2, 13.8))
INIT = dict(at=(93.0, 16.2), r=5.0, out=5.0)    # the reset button under the right end, (y, z)
PORTS = ((128.5, 17.0, 20.4, 11.6), (167.0, 16.6, 20.0, 11.6))               # y, z, width, height
SOCKETS = ((193.4, 16.8, 6.4), (213.6, 19.8, 8.2), (238.8, 19.6, 8.2))       # y, z, radius: sound, light pen, cassette

# ---- The keys --------------------------------------------------------------------------------------------------------
U = 19.05
ENTER_X = 77.45                                 # the left of ENT and ACC: the grid of the whole keyboard hangs on it
LEFT_X, RIGHT_X = -191.8, 191.75
ROWS_B = (29.0, 48.4, 67.4, 86.5, 105.6)        # each row's middle up the slope, the space bar's first
TOPS_H = (7.6, 8.4, 7.6, 7.6, 8.6)
KEY = dict(gap=0.45, foot=-4.0, top=12.8, deep=13.4, up=0.9, step=2.6)       # up: how far its top stands towards the back
WELL = [(-193.2, 38.0), (-126.8, 38.0), (-126.8, 19.2), (26.2, 19.2), (26.2, 38.0), (193.2, 38.0), (193.2, 115.8), (-50.4, 115.8), (-50.4, 129.5),
        (-193.2, 129.5)]
LABELS = dict(x=(-192.6, -50.8), b=(116.2, 129.0), h=-2.0)                   # the strip for the function keys' labels, its clear cover's top
FKEYS = dict(x=(-192.2, -50.6), y=(133.0, 142.6), z=(51.0, 52.4), count=5)
CAPS_LIGHT = (-187.4, -182.6)                   # on its key's front, dark

Key = namedtuple("Key", "name row x0 x1 cap colour")        # cap: the left of its raised part, if it's a low step with a cap on it


def keyboard():
    """Every key but ENT, which is two rows deep; its row counted from the space bar's."""
    out = []
    left = lambda units: ENTER_X - units * U  # noqa: E731

    def row(n, x, names, colour="key"):
        for name in names:
            out.append(Key(name, n, x, x + U, None, colour))
            x += U
    pad = RIGHT_X - 3 * U
    out.append(Key("@", 4, LEFT_X, left(13), None, "key"))
    row(4, left(13), list("1234567890") + [")", "-", "=", "ACC"])
    out.append(Key("up", 4, ENTER_X + U, pad, 111.6, "key"))
    out.append(Key("STOP", 3, LEFT_X, left(1.39 + 11), -184.0, "key"))
    row(3, left(1.39 + 11), list("AZERTYUIOP") + ["^"])
    out.append(Key("$", 3, left(1.39), ENTER_X, 57.8, "key"))
    row(3, ENTER_X + U, ["left", "right"])
    out.append(Key("CNT", 2, LEFT_X, LEFT_X + U - 0.3, None, "key"))
    out.append(Key("[", 2, LEFT_X + U - 0.3, left(1.14 + 11), None, "key"))
    row(2, left(1.14 + 11), list("QSDFGHJKLM") + ["ù"])
    out.append(Key("]", 2, left(1.14), ENTER_X, 60.4, "key"))
    out.append(Key("down", 2, ENTER_X + U, pad, 111.0, "key"))
    out.append(Key("CAPS", 1, LEFT_X, LEFT_X + U, None, "key"))
    out.append(Key("shift", 1, LEFT_X + U, 46.1 - 10 * U, -167.4, "key"))
    row(1, 46.1 - 10 * U, list("WXCVBN") + [",", ";", ":", ">"])
    out.append(Key("shift", 1, 46.1, 73.6, 53.0, "key"))
    out.append(Key("RAZ", 1, 73.6, ENTER_X + U, 80.0, "key"))
    row(1, ENTER_X + U, ["INS", "EFF"])
    for n, names in ((4, "789"), (3, "456"), (2, "123")):
        row(n, pad, list(names), "pad")
    row(1, pad, ["0", ".", "ENT"], "pad")
    out.append(Key("space", 0, -125.6, 25.0, None, "key"))
    return out


def plane(y):
    """The deck's height."""
    return DECK[1] + (y - DECK[0]) * math.tan(math.radians(TILT))


def seam(y):
    return SEAM[0] + SEAM[1] * y


def lip(y):
    return LIP[0] + LIP[1] * y


def place(x, b, h=0.0):
    """A point over the deck: b up its slope, h off it."""
    a = math.radians(TILT)
    return x, DECK[0] + b * math.cos(a) - h * math.sin(a), DECK[1] + b * math.sin(a) + h * math.cos(a)


def drive_point(u, v):
    """A place on the drive's front: (y, z)."""
    a = math.radians(LEAN)
    return WINDOW[0][0] + u * math.cos(a) - v * math.sin(a), WINDOW[0][1] + u * math.sin(a) + v * math.cos(a)


# ---- The monitor -----------------------------------------------------------------------------------------------------
# Its shell is a deep hood in front; behind it two low shoulders, with the knobs on the left one, and between them a taller middle with ribbed
# sides. Its front stands a little proud of the shell, with a groove round it.
MONITOR = dict(half=173.0, high=276.0, r=20.0, swell=3.0, hood=(85.0, 166.0, 12.0, 279.0), slope=(134.0, 167.0, 58.0, 217.0),
               tail=(306.0, 153.0, 85.0, 219.0), end=(318.0, 10.0), middle=dict(y=(34.0, 44.0, 306.0, 326.0), half=(112.0, 117.0, 119.0), top=(276.0, 292.0, 247.0),
                                                                              foot=24.0),
               ribs=(188.0, 306.0, 222.0), frame=dict(inset=7.0, out=11.0, r=15.0), glass=(-135.0, 135.0, 41.0, 244.0), corner=14.0, bow=5.0, bulge=9.0,
               recess=-7.0, plate=(-34.0, 34.0, 16.0, 26.5), knobs=(147.0, 165.0, 185.0, 216.0), knob_x=-142.0, knob_r=5.0)
AT, STAND_HIGH = (0.0, 307.0, 3.0), 69.0        # where it stands on its stand, whose height is the other: its foot bows down by its swell

# ---- The floppy ------------------------------------------------------------------------------------------------------
DISK = dict(length=94.0, width=90.0, thickness=3.3)                          # its shutter's edge first: length along x, width along y
SEAT = (DRIVE["face"] - 49.0,) + drive_point(51.5, 21.6)

COLOURS = dict(case="#C3C4B7", front="#BFC7B3", side="#BFC0B3", seam="#98998C", rim="#BDBEB1", rimfront="#B8C1AD", under="#8B8B85", riser="#B8C1AD", groove="#9D9E92",
               slot="#55544E", closed="#919084", well="#262625", key="#CDCEC2", keyside="#BFC0B5", keyfront="#B9C2AE", step="#C5C6BA", pad="#8E8F91",
               padside="#7E7F81", padfront="#76807A", yellow="#F2C83C", yellowside="#D8AC26", yellowfront="#CFA91F", ink="#23252A", legend="#239B72",
               blue="#8097E4", band="#1E2126", white="#EDEEE8", bezel="#2B2D30", bezelfront="#222428", hollow="#0D0E10", eject="#36393D", lens="#6E5A58", caps="#6C6A66", green="#86F03C",
               red="#FF3A26", black="#1C1D1F", metal="#A6A8A8", label="#B2B3A9", shell="#C1BFAD", shellside="#B9B7A7", shellfront="#BCC3AA", ribdark="#6F6E66",
               groovedark="#5E5D55", funnel="#8C9184", knob="#202123", disk="#2A3F6E", shutter="#B9BCC0", paper="#ECEAE0", shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1960, 1240), monitor=(0, 1248, 692, 552), right=(700, 1248, 1108, 316), back=(700, 1572, 880, 152), front=(700, 1732, 880, 72),
               ribs=(1588, 1572, 240, 148), disk=(0, 1808, 246, 236), drive=(254, 1808, 420, 140), caps=(1588, 1728, 76, 40))
SWATCHES = {name: (740 + 40 * (k % 20), 1850 + 40 * (k // 20)) for k, name in enumerate(COLOURS)}

# ---- The screens -----------------------------------------------------------------------------------------------------
SCREEN_PX = (720, 544)                                                       # the video's frames and the glass's still
PICTURE_BOX = (34, 30, 686, 514)                                             # where the picture is on the glass

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 366                                    # 12.2 s
DISK_IN = (6, 14, 22, 32, 44)                   # the floppy appears beside the drive; shows its label; levels at the slot; slides in
PRESS_B = 58                                    # BASIC 512, which starts the floppy's program
READS = ((44, 52), (62, 104))                   # the drive light, while it's read
LOADING, TITLE = 62, 98
START, GAME = 132, 136                          # the space bar
UP = ((146, 164), (214, 236), (284, 300))       # the arrow keys, held from and to
DOWN = ((180, 206), (252, 276))
RIGHT = ((164, 184), (234, 254))
EJECT = 304                                     # its button: the floppy pops out (DISK_OUT)
DISK_OUT = (306, 312, 322, 330, 338)            # pops out; drawn out, clear of the drive; lifted; gone
RESET, MENU = 346, 350                          # the INIT button; the start screen again
