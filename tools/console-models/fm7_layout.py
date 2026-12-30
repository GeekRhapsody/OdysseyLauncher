"""The FM-7 card's measurements, shared by fm7_print.py (which draws its printing), fm7_screens.py (the display's screens), fm7_video.py
(which draws the card's video), fm7_devices.py (the display, the recorder and the cassette) and fm7.py (which builds it). Plain Python:
Blender's Python imports it too.

The set: Fujitsu's FM-7 (1982) with the FUJITSU MICRO 7 badge of Fujitsu's own advertisement and press photograph, and what they show with
it: the 12-inch colour display behind it and the data recorder beside that. The computer is measured from seven photographs whose cameras
were solved together (five of an FM-NEW7, whose case is the same, at hachibitto.com; two of an FM-7, at electrelic.com; medians 1.3 to 1.8
pixels), scaled by its keys' 19.05 mm. It comes out 432 x 285 mm, as Fujitsu's specification has it, and 97 high (102 there).

The display is measured in three of Fujitsu's pictures from the solved computer in front of it: 345 mm wide and 350 high, its glass
240 x 174, a 12-inch tube's. The recorder is measured in the press photograph alone, where it's 80 pixels wide: its layout is right, its
small parts are not known.

Millimetres: x from the computer's middle (left to right), y back from its front, z up from the table. The deck and its keys have their own
frame: x, b up the slope, h off it (place()). The display and the recorder have theirs (x from the middle, y back from the front, z up) and
stand in the set at AT, at their real sizes: the display on monitor_stand.py's plain stand, which lifts its whole front over the computer,
the recorder beside the stand.

The focused clip's timing (frames at FPS) is shared with the video, which follows it frame for frame.
"""

import math
from collections import namedtuple

import monitor_stand

# ---- The case --------------------------------------------------------------------------------------------------------
HALF, DEPTH = 216.0, 285.0
TILT, DECK_Z = 8.5, 46.0                        # the deck's slope, and its height carried on to the front's plane
SPLIT = (165.0, 172.0)                          # the groove between the keys' part and the part behind it
LIP = 5.2                                       # the lower shell's rim under the upper one
BELLY = dict(half=203.0, front=20.0, rise=9.0)  # the ribbed part under the keys, which rises to the front
RIBS = dict(y0=33.0, y1=172.0, pitch=6.95, wide=3.3)
BODY = dict(half=(207.5, 213.0), front=(183.0, 176.0), back=(259.0, 262.0), over=28.0)      # the deep part behind: at its foot, at its top
# The cream cover over the expansion slots, (y, z) from its foot in front, and half its width at its foot, its brow and its back.
COVER = [(171.5, 68.0), (175.6, 87.0), (177.4, 92.4), (181.0, 95.4), (186.0, 96.4), (220.6, 96.8), (223.0, 95.6), (223.8, 92.8), (225.0, 92.4),
         (267.0, 96.9), (269.2, 95.8), (273.6, 80.0)]
COVER_HALF = (204.0, 202.0, 200.0)
SLOTS = dict(first=228.2, pitch=5.97, count=7, wide=2.7, end=197.5)          # its printed louvres
SWITCH = dict(block=(121.5, 183.0), window=(129.0, 177.5, 230.0, 266.5), r=5.0, deep=11.5, rocker=(137.5, 163.5, 234.5, 245.0), light=(160.0, 255.4))
BADGE = (-183.2, 192.0)                         # the left of FUJITSU and the foot of the 7's box
FRAME = dict(half=203.0, front=8.6, back=163.0, line=118.2, r=3.0)           # the groove round the keys' deck, and the one across it
LEDS = ((-169.8, 27.4, 1), (83.1, 27.4, -1), (106.3, 149.6, 1))              # CAP, kana, INS; which way each one's plate runs

# The back as seen from behind: x here is as seen from the front.
BACK = dict(inlet=(158.0, 206.0, 31.5, 54.0), din=(132.8, 111.8, 87.6), din_r=6.0, reset=(153.0, 5.0), jack=66.0, volumes=(52.0, 41.0), z=13.0,
            ports=((-75.0, 20.0), (-158.0, -93.0)), port_z=(5.0, 19.5), switches=(-176.0, -164.0, 7.0, 21.0), clips=((106.0, 113.0), (-181.0, -172.0)),
            tabs=((-11.5, 45.0), (-143.5, -90.0)))

# ---- The keys --------------------------------------------------------------------------------------------------------
U = 19.05
MAIN_X, PAD_X = -191.7, 113.65                  # the left of the main block and of the keypad
ROWS_B = (28.6, 47.65, 66.7, 85.75, 104.8, 132.6, 151.65)                    # each row's middle up the slope, the space bar's first
TOPS_H = (8.6, 8.6, 8.7, 8.9, 10.2, 8.2, 8.4)                                # how high its tops stand off the deck
KEY = dict(gap=0.45, foot=-4.0, top=13.6, deep=13.8, shoulder=0.52, raised=14.6)
WELLS = [[(-192.4, 37.9), (-159.0, 37.9), (-159.0, 18.4), (70.8, 18.4), (70.8, 37.9), (104.2, 37.9), (104.2, 115.0), (-192.4, 115.0)],
         [(113.0, 18.4), (190.5, 18.4), (190.5, 115.0), (113.0, 115.0)], [(-192.4, 122.4), (-172.0, 122.4), (-172.0, 142.8), (-192.4, 142.8)],
         [(-153.8, 122.4), (37.9, 122.4), (37.9, 161.8), (-153.8, 161.8)], [(56.0, 122.4), (95.3, 122.4), (95.3, 161.8), (56.0, 161.8)],
         [(113.0, 122.4), (190.5, 122.4), (190.5, 161.8), (113.0, 161.8)]]

# A key: its name, its row, its left and right, whether it's a light one, where its raised part's middle is (None: it has no shoulders).
Key = namedtuple("Key", "name row x0 x1 light raised pad")


def keyboard():
    """Every key, its row counted from the space bar's. Return is two rows deep: its cells are its two parts'."""
    out = []

    def row(n, x, names, light=True, pad=False):
        """Keys side by side: a name, or (name, how many units wide, light, where its raised part is, in units from its left)."""
        for key in names:
            name, wide, bright, raised = key if isinstance(key, tuple) else (key, 1.0, light, None)
            if name:
                out.append(Key(name, n, x, x + wide * U, bright, None if raised is None else x + raised * U, pad))
            x += wide * U
    dark = lambda name, wide=1.0, raised=None: (name, wide, False, raised)  # noqa: E731
    row(4, MAIN_X, [dark("ESC")] + list("1234567890-^") + ["YEN", dark("BS", 1.5, 0.82)])
    row(3, MAIN_X, [dark("TAB", 1.5, 0.62)] + list("QWERTYUIOP@["))
    row(2, MAIN_X, [dark("CTRL", 1.75, 0.70)] + list("ASDFGHJKL;:]"))
    row(1, MAIN_X, [dark("SHIFT", 2.25, 1.08)] + list("ZXCVBNM,./_") + [dark("SHIFT", 2.25, 1.12)])
    row(0, MAIN_X + 1.75 * U, [dark("CAP"), dark("GRAPH", 1.5, 0.68), dark("space", 8.0), dark("KANA", 1.5, 0.82)])
    row(6, MAIN_X + 2 * U, [dark(f"PF{n}", 2.0, 1.0) for n in range(6, 11)])
    row(5, MAIN_X + 2 * U, [dark(f"PF{n}", 2.0, 1.0) for n in range(1, 6)])
    row(5, MAIN_X, [dark("BREAK")])
    row(6, 56.5, [dark("EL"), dark("CLS")])
    row(5, 56.5, [dark("DUP"), dark("HOME")])
    row(6, PAD_X, [dark("INS", 1.5, 0.82), dark("up"), dark("DEL", 1.5, 0.78)])
    row(5, PAD_X, [dark("left", 1.5, 0.82), dark("down"), dark("right", 1.5, 0.78)])
    row(4, PAD_X, [dark(ch) for ch in "*/+-"], pad=True)
    row(3, PAD_X, list("789") + [dark("=")], pad=True)
    row(2, PAD_X, list("456") + [dark(",")], pad=True)
    row(1, PAD_X, list("123"), pad=True)
    row(0, PAD_X, [("0", 2.0, True, 1.0), dark(".")], pad=True)
    return out


def front_cell(key):
    """Which cell of the `fronts` region has what's on a light key's front: its column and its row."""
    names = [k.name for k in keyboard() if k.light and not k.pad]
    return names.index(key.name) % 12, names.index(key.name) // 12


RETURN = dict(x=(MAIN_X + 13.5 * U, MAIN_X + 13.75 * U, MAIN_X + 15.5 * U), raised=(MAIN_X + 14.02 * U, MAIN_X + 15.0 * U))
PAD_RETURN = dict(x=(PAD_X + 3 * U, PAD_X + 4 * U), raised=(20.4, 38.6))     # its raised part is the front one, from b to b


def deck(y):
    """The deck's height."""
    return DECK_Z + y * math.tan(math.radians(TILT))


def seam(y):
    """The height of the line between the shells: a step at the groove, and less steep behind it."""
    return 17.8 + 0.158 * y if y < 168.5 else 43.3 + 0.115 * (y - 172.0)


def place(x, b, h=0.0):
    """A point over the deck: b up its slope, h off it."""
    a = math.radians(TILT)
    return x, b * math.cos(a) - h * math.sin(a), DECK_Z + b * math.sin(a) + h * math.cos(a)


# ---- The display -----------------------------------------------------------------------------------------------------
# From three of Fujitsu's pictures, z from the table it stands on there: its case ends at foot. The computer hides what's under that in
# all of them, so here the case stands on the shelf itself. Nothing shows it behind its top's back edge.
DISPLAY = dict(half=172.5, foot=66.0, high=350.0, r=7.0, hood=115.0, back_half=160.0, tail=(128.0, 168.0, 262.0),
               panel=(-159.0, 158.0, 107.0, 325.0), panel_r=6.0, sunk=2.4, strip=119.5, glass=(-137.0, 103.0, 132.0, 306.0), corner=13.0,
               swell=3.0, recess=15.0, bulge=8.0, knobs=((137.0, 284.0), (137.0, 239.0)), knob_r=7.4, light=(137.0, 305.0))
STAND_HIGH = 86.0                               # the stand it's on

# ---- The recorder ----------------------------------------------------------------------------------------------------
RECORDER = dict(half=71.5, depth=250.0, base=24.0, front=28.0, back=43.0, keys=dict(x0=-59.4, pitch=19.8, w=19.2, y=(3.0, 43.0), down=5.0, count=6),
                strip=(-62.0, 64.0, 52.0, 66.0), lid=(-62.5, 64.0, 71.0, 160.0), thick=3.0, open=62.0, window=(-59.0, 60.0, 112.0, 146.0),
                well=(-53.0, 54.0, 78.0, 148.0), sunk=15.5, hubs=(-20.75, 21.75, 118.0), counter=(-34.0, -14.0, 161.5, 168.5), plate=(-54.0, -26.0, 78.0, 86.0))
CASSETTE = dict(size=(100.4, 63.8, 12.0), above=74.0)

AT = dict(display=(0.0, 304.0, STAND_HIGH - DISPLAY["foot"]), recorder=(-292.0, 290.0, 0.0))

# Fronts are printed greener than tops (front, creamfront, keyfront, darkfront, bezel, strip), as the launcher's light reddens them, and the whites a little yellow,
# as it turns tops blue.
COLOURS = dict(case="#C7C8BD", front="#CADCC3", side="#C4C5C1", crease="#8F908C", split="#A9AAA5", cream="#CBC8AB", creamfront="#C6D3AA", creamside="#C2BFA2",
               slot="#A09B78", low="#C6C3A4", rib="#C0BD9E", belly="#8E8B70", under="#7D7B66", key="#C2C2BA", keyside="#BCBCB4", keyfront="#B4C2AE", dark="#7E7F7A", darkside="#666764", darkfront="#5C665A",
               well="#2B2B2A", ink="#15181E", badge="#4A5058", plate="#3E4045", platemark="#55575C", rocker="#17181A", dot="#D8D8D2", lens="#4A1416", red="#FF2A1E",
               socket="#1A1B1D", silver="#A9ABAD", disp="#C7C8BD", dispside="#C0C1BD", bezel="#40483D", strip="#454D42", bevel="#30332D", knob="#1B1B1A", word="#C9CAC4",
               bar="#B9C6D6", rec="#CBC8BE", recside="#B9B6AD", recbase="#4B474C", reckey="#3F3D42", lid="#707178", window="#24252A", floor="#1B1B1E",
               cassette="#2A2A2E", paper="#E6E2D2", black="#0B0C10", hub="#C9C9C4", shelf=monitor_stand.COLOUR)

# ---- The atlas -------------------------------------------------------------------------------------------------------
ATLAS = 2048
REGIONS = dict(top=(0, 0, 1952, 1288), display=(0, 1296, 656, 540), recorder=(708, 1296, 336, 588), cassette=(1052, 1296, 336, 214), fronts=(1052, 1518, 560, 204),
               side=(1396, 1296, 640, 214), back=(0, 1844, 700, 164), front=(708, 1892, 1330, 148))
SWATCHES = {name: (1640 + 40 * (k % 10), 1540 + 40 * (k // 10)) for k, name in enumerate(COLOURS)}

# ---- The screens -----------------------------------------------------------------------------------------------------
SCREEN_PX = (720, 528)                                                       # the video's frames and the glass's still
PICTURE_BOX = (38, 28, 682, 500)                                             # where the picture is on the glass

# ---- The clip: frames at FPS (the video follows them) ----------------------------------------------------------------
FPS = 30
LENGTH = 360                                    # 12 s
EJECT = (4, 306)                                # its last key pressed, and the lid opens
LID_OPEN = ((8, 18), (310, 320))
LID_SHUT = ((48, 56), (342, 352))
TAPE_IN = (14, 23, 30, 44)                      # appears, level; over the well; home
PLAY = (61, 65)                                 # PLAY goes down, and stays down
LOAD = (("L", 72), ("O", 76), ("A", 80), ("D", 84))
RETURNS = (90, 154)
SEARCH, FOUND, READY = 94, 104, 134
RUN = (("R", 140), ("U", 144), ("N", 148))
TITLE = 158
START = 184                                     # the space bar
GAME = 188
RIGHT = ((194, 218), (274, 292))                # the keypad's 6, 4 and 8, held from and to
LEFT = ((238, 256),)
UP = ((222, 234), (260, 270))
JUMP = 280                                      # the space bar again
STOP = 296                                      # the recorder's STOP lets PLAY up
OFF, ON = 300, 314                              # the computer's switch; it starts afresh
BANNER = 318
TAPE_OUT = (322, 334, 342)                      # lifts out; gone
