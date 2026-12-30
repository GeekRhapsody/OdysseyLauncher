"""The SAM Coupé card's measurements, shared by samcoupe_print.py (which draws its printing), samcoupe_screens.py (the monitor's screens),
samcoupe_video.py (which draws the card's video), samcoupe_devices.py (the monitor and the disk) and samcoupe.py (which builds it). Plain
Python: Blender's Python imports it too.

The set: Miles Gordon Technology's SAM Coupé of 1989 with one SAM Drive in its left bay and the plain cover in its right one, as SAM
Computers sold it, and a cream colour monitor behind it, as in SAM Computers' own price list. The computer is measured from six photographs
whose cameras were solved together (Wikimedia Commons' from above, from its right side and from behind, the Centre for Computing
History's from above, and the Home Computer Museum's corner and side; medians 1.1 to 2.1 pixels), scaled by the keys' 19.05 mm. That
gives a case 418 x 250 mm; with the feet's 10 mm at each side and the expansion connector's 10 behind, and its height on its feet, it is
World of SAM's 438 x 260 x 81. The logos are drawn over the maker's own, printed in its leaflet, and the photographs of the badges.

The monitor's shape and its place are the price list picture's; its make can't be read there, so it has no name here, and its size is a
14-inch tube's, at which it's drawn, on monitor_stand.py's plain stand, which lifts its whole screen over the computer.
Nothing says what colour the SAM Drive's light is when lit, so it stays dark.

Millimetres: x from the computer's middle (left to right), y back from its front, z up from the table.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
from collections import namedtuple

import monitor_stand

# ---- The case --------------------------------------------------------------------------------------------------------
HALF, DEPTH = 209.0, 249.0
FOOT, TOP = 10.0, 40.8                          # the slab's walls, from their foot to its top
LEAN = 1.0                                      # how far its walls lean in
LIP = 16.9                                      # the front strip, up to the wedge's edge
WEDGE = dict(half=188.4, back=208.6, high=78.1, foot_half=191.0, foot_back=216.0)          # its top's edges, and its walls' feet
TILT = math.degrees(math.atan2(WEDGE["high"] - TOP, WEDGE["back"] - LIP))                    # the deck's slope, 11 degrees
SEAMS = (-189.0, -72.0, 71.1, 189.0)            # the lines between the bays' covers, across the lip and down the front
WELL = dict(x=171.2, b=(69.6, 175.2), bevel=2.6, deep=9.0)  # the keyboard's opening; b runs up the deck from the wedge's edge
VENTS = dict(first=-191.8, step=13.23, count=30, y=(217.6, DEPTH), open=(218.6, 237.6))
RUBBER = dict(x=207.4, y=(38.5, 202.0), r=12.1, high=30.4)  # the blue feet, half of each let into the walls
DECK = ((0.0, 0.95), (90.0, 1.0), (249.0, 1.04))   # how light its top is drawn, (y, tone): it has nothing else to shade it
RECESS = dict(x=201.0, y=243.5, z=(5.0, 35.2))  # the back's black panel, set in

# The drive's front in the left bay: the slot's mouth, its deeper middle, the light and the button.
SLOT = dict(x=(-175.2, -84.6), z=(18.3, 29.0), foot=21.4, deep=5.5)
NOTCH = dict(x=(-150.2, -113.6), z=(14.4, 30.3), foot=16.8, deep=6.6)
LIGHT = (-165.6, -159.6, 13.7, 17.1)
BUTTON = (-109.2, -95.7, 10.9, 17.3)

# The back's fittings, x as seen from the front.
CONNECTOR = dict(x=(-23.9, 71.1), y=(243.0, 259.0), z=(16.6, 26.0))
DINS = ((172.0, "MIDI OUT"), (152.0, "MIDI IN"), (99.0, "MOUSE"), (-55.0, "LIGHTPEN"), (-176.0, "POWER"))
RESET, BREAK, JOYSTICK, CASSETTE, SWITCH, SCART = 86.6, 187.0, 125.5, -37.0, -84.0, (-149.0, -107.0)

# ---- The keys --------------------------------------------------------------------------------------------------------
U = 19.05
KEYS_X, ROWS_B = -169.5, (158.9, 139.8, 120.8, 101.7, 82.6)      # their left edge; each row's middle up the deck, the back one first
HEIGHTS = (10.2, 8.8, 8.6, 9.4, 9.4)            # each row's tops off the deck
LEANS = (13.0, 7.0, 2.0, -1.0, -4.0)            # and how much steeper than the deck they stand
KEY = dict(gap=0.45, foot=-3.0, side=2.7, front=3.5, back=1.9)
Key = namedtuple("Key", "name row x0 x1 colour")


def keyboard():
    """Every key, the rows from the back to the front. RETURN, which spans two, is with the third."""
    rows = [[("ESC", 1.0)] + [(c, 1.0) for c in "1234567890-+"] + [("DELETE", 1.75), ("F7", 1.0), ("F8", 1.0), ("F9", 1.0)],
            [("TAB", 1.5)] + [(c, 1.0) for c in 'QWERTYUIOP="'] + [(None, 1.25), ("F4", 1.0), ("F5", 1.0), ("F6", 1.0)],
            [("CAPS", 1.75)] + [(c, 1.0) for c in "ASDFGHJKL;:"] + [("RETURN", 2.0), ("F1", 1.0), ("F2", 1.0), ("F3", 1.0)],
            [("SHIFT", 2.25)] + [(c, 1.0) for c in "ZXCVBNM,."] + [("INV", 1.0), ("SHIFT", 2.5), ("F0", 1.0), ("up", 1.0), ("dot", 1.0)],
            [("SYMBOL", 1.75), ("CNTRL", 1.5), ("space", 8.0), ("EDIT", 1.5), ("SYMBOL", 2.0), ("left", 1.0), ("down", 1.0),
             ("right", 1.0)]]
    dark = {"ESC", "TAB", "CAPS", "SHIFT", "SYMBOL", "CNTRL", "EDIT", "DELETE", "RETURN"}
    out = []
    for r, row in enumerate(rows):
        x = KEYS_X
        for name, units in row:
            if name:
                out.append(Key(name, r, x, x + units * U, "grey" if name in dark else "key"))
            x += units * U
    return out


def place(x, b, h=0.0):
    """A point over the deck: b up its slope from the wedge's front edge, h off it."""
    a = math.radians(TILT)
    return x, LIP + b * math.cos(a) - h * math.sin(a), TOP + b * math.sin(a) + h * math.cos(a)


def key_top(key):
    """A key's top in its row's own plane: its edges x0, x1, b0, b1, and a height for each b."""
    b, k = ROWS_B[key.row], KEY
    x0, x1 = key.x0 + k["gap"] + k["side"], key.x1 - k["gap"] - k["side"]
    b0, b1 = b - U / 2 + k["gap"] + k["front"], b + U / 2 - k["gap"] - k["back"]
    slope = math.tan(math.radians(LEANS[key.row]))
    return x0, x1, b0, b1, lambda v: HEIGHTS[key.row] + (v - b) * slope


# ---- The monitor -----------------------------------------------------------------------------------------------------
# In its own millimetres: x from its middle, y back from its front, z up from the table.
TV = dict(half=171.0, foot=17.0, high=296.0, r=9.0, frame=62.0, surround=(-147.0, 147.0, 57.0, 271.0), glass=(-134.0, 134.0, 66.0, 262.0),
          corner=15.0, swell=5.0, recess=17.0, bulge=8.0, tail=(128.0, 40.0, 262.0, 236.0), stand=(118.0, 30.0, 190.0),
          plate=(8.0, 62.0, 29.0, 43.0), knob=(69.0, 79.0, 32.0, 40.0))
TV_AT, STAND_HIGH = (0.0, 278.0), 47.0          # the middle of its front in the set, and the height of the stand it's on

# ---- The disk --------------------------------------------------------------------------------------------------------
DISK = dict(size=(90.0, 94.0, 3.3), seat=(-129.9, 12.0, 23.6))                # its width, length and thickness; its front edge when it's in

COLOURS = dict(case="#C6C4B1", front="#CADCBE", side="#C6C8BF", back="#C2C3BC", crease="#A3A498", key="#BEBBA3", keyside="#A9AC93",
               grey="#838270", greyside="#6F7260", ink="#26262A", well="#3A3A36", blue="#25409A", red="#D8353A", rubber="#2A3E88",
               drive="#1F62B4", drivedark="#123A70", ramp="#CDD3C2", lens="#8D9296", black="#17181A", panel="#1D1E20", white="#ECECE6",
               reset="#D8322E", socket="#2C2D30", metal="#8C8E8B", pins="#C9C9C0", tv="#B9BF9C", tvside="#BDB8A0", slope="#A9A58D",
               plate="#2C2A2C", stand="#5C594E", disk="#25324E", shutter="#A6A9AA", label="#E6E4DA", slot="#0F1012",
               shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1932, 1151), front=(0, 1160, 1932, 144), back=(0, 1312, 1254, 210), tv=(0, 1530, 580, 502), disk=(590, 1530, 460, 480))
SWATCHES = {name: (1290 + 56 * (k % 13), 1345 + 56 * (k // 13)) for k, name in enumerate(COLOURS)}

# ---- The logos -------------------------------------------------------------------------------------------------------
# Drawn over the leaflet's, in its picture's pixels (y down). SAM: its ends in x and y there, and where they stand on the deck (x, b).
SAM = dict(px=(22.0, 1228.0, 64.0, 320.0), at=(-172.4, -99.4, 12.0, 28.4))
SAM_BLUE = [
    [(192, 137), (193, 116), (184, 88), (164, 70), (136, 62), (100, 61), (66, 67), (42, 82), (28, 105), (24, 130), (31, 158), (50, 179),
     (80, 195), (108, 207), (124, 220), (128, 239), (119, 256), (105, 261), (92, 254), (87, 234), (22, 234), (22, 256), (32, 285), (55, 306),
     (88, 318), (120, 320), (152, 312), (178, 293), (193, 263), (196, 235), (188, 208), (170, 188), (141, 170), (112, 157), (95, 146), (90, 131), (97, 120),
     (110, 117), (120, 123), (124, 137)],
    [(203, 66), (275, 66), (376, 216), (376, 70), (440, 70), (529, 205), (529, 70), (592, 70), (766, 315), (696, 315), (598, 173), (598, 315),
     (543, 317), (443, 187), (443, 320), (358, 320), (333, 283), (270, 283), (270, 320), (203, 320)],
    [(606, 68), (945, 66), (781, 312)]]
SAM_HOLE = [(270, 163), (312, 228), (270, 228)]
SCRIPT = [[(872, 203), (862, 190), (842, 198), (824, 226), (820, 252), (834, 264), (858, 254), (886, 234)],
          [(918, 186), (900, 200), (892, 226), (902, 248), (922, 244), (938, 220), (938, 196), (922, 184), (946, 204), (966, 194)],
          [(974, 176), (962, 204), (964, 228), (982, 226), (1002, 204), (1018, 176)],
          [(1016, 180), (1008, 208), (1018, 222), (1038, 208), (1060, 182)],
          [(1094, 108), (1084, 150), (1075, 210), (1074, 270)],
          [(1082, 170), (1104, 148), (1128, 146), (1136, 164), (1124, 190), (1100, 204), (1086, 198)],
          [(1130, 184), (1152, 184)],
          [(1156, 178), (1186, 164), (1204, 142), (1198, 126), (1180, 130), (1162, 154), (1160, 184), (1174, 198), (1198, 188), (1222, 162)]]
ACCENT, SCRIPT_THICK = [(1186, 98), (1222, 56)], 21.0

MGT = dict(px=(25.0, 1300.0, 773.0, 1097.0), at=(133.4, 171.0, 182.4, 192.2), words=(1140.0, 1197.0))
MGT_BLUE = [[(25, 773), (425, 773), (222, 1097)], [(440, 773), (470, 773), (272, 1097), (243, 1097)], [(478, 905), (478, 1097), (358, 1097)],
            [(545, 773), (658, 773), (545, 950)], [(668, 903), (668, 1097), (548, 1097)], [(735, 773), (1030, 773), (1030, 1097), (735, 1097)],
            [(1030, 845), (1300, 845), (1300, 1097), (1030, 1097)]]
MGT_RING = dict(at=(908.0, 942.0), outer=(165.0, 186.0), inner=(108.0, 109.0))
MGT_OPEN, MGT_BAR = (960.0, 1130.0, 884.0, 930.0), (888.0, 1075.0, 930.0, 985.0)
MGT_STEM = (1130.0, 1197.0, 845.0, 1097.0)
MGT_RED = ((683.0, 728.0), (900.0, 946.0), (1145.0, 1191.0))

# ---- The screens -----------------------------------------------------------------------------------------------------
PICTURE_PX, FRAME_PX, PICTURE_AT = (256, 192), (304, 232), (24, 20)         # the machine's picture, and what the glass shows of its border
DOT = 2
SCREEN_PX = (FRAME_PX[0] * DOT, FRAME_PX[1] * DOT)                          # the video's frames and the glass's still

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 300                    # 10 s
DISK_IN = (6, 16, 28, 46)       # appears; shows its label; goes in; home
BOOT = 56                       # F9, which loads what's in the drive
LOADED = 84                     # the title
START = 108                     # the space bar
GAME = 112
OVER = 246                      # the eject button, which lets the disk out
DISK_OUT = (248, 254, 262, 274, 284)         # let out; waits; drawn out; held; gone
RESTART = 288                   # and the start-up screen again
# How the hero is played: a key held from a frame to a frame.
PLAYED = ((114, 132, "right"), (128, 134, "space"), (146, 164, "right"), (152, 158, "space"), (170, 186, "up"), (188, 206, "left"),
          (194, 200, "space"), (214, 238, "left"), (222, 228, "space"))
PRESSES = {"F9": ((BOOT, BOOT + 4),), "space": ((START, START + 4),) + tuple(p[:2] for p in PLAYED if p[2] == "space"),
           **{name: tuple(p[:2] for p in PLAYED if p[2] == name) for name in ("left", "right", "up")}}
