"""The X68000 card's measurements, shared by its model (x68000.py), its print (x68000_print.py), its screens
(x68000_screens.py) and its video (x68000_video.py). Millimetres: x to the right from the left tower's side, y back from the
towers' fronts, z up from the table.

Sharp's X68000, the first model (CZ-600C, 1987), in office grey (CZ-600CE), its display (CZ-600DE), its keyboard and its mouse
that turns into a trackball.

The towers come from six photographs whose cameras were solved together (medians 0.4 to 0.9 of a pixel), three of a CZ-600C and
three of an ACE-HD, whose case is the same but for its badge and its first lamp's name; scaled by Sharp's 155 x 270 x 364 mm
(the grilles' own depth then agrees with the 270). The display comes from its front, its two sides and the catalogue's
photograph of the whole set, which gives its size beside the towers: its glass comes out 354 mm across the corners, a 15-inch
tube's. The keyboard comes from two photographs, scaled by the keys' 19.05 mm: it comes out 465 x 196 mm, where 463 x 196 is
recorded. The mouse is its recorded 105 x 73 x 32 mm, its shape from close photographs.

The display is drawn at DISPLAY["k"] of its size and set back: the computer is the star of its card.
"""

import os
import re

# ---- The towers ------------------------------------------------------------------------------------------------------
WIDE, DEEP, HIGH = 155.0, 270.0, 364.0
LEFT, RIGHT = (0.0, 67.0), (88.0, 155.0)                         # the towers' sides
CORNER = 10.5                                                    # their upright corners
FOOT = 34.6                                                      # their feet, over the plinth's neck
SEAM = 31.5                                                      # the front moulding's joint
SCOOPS = dict(left=(124.4, 143.5), right=(292.7, 313.2), deep=7.1)
SLOT_X = (19.3, 47.4)
SLOT_Z, SLOT_WIDE = (65.7, 202.3), 3.4
DOTS_Z, NUMBERS_Z, EJECT_Z = 217.6, 210.4, 49.6                  # the drives' lamps, their numbers, their buttons
LAMPS_X, LAMPS_Z = (102.1, 120.2, 138.3), 303.4                  # HIGH RESO., TIMER, POWER
BADGE = (18.2, 51.2, 301.3, 306.9)                               # X68000: its sides, its foot and top
MAKER = (109.1, 133.7, 48.0, 51.6)                               # SHARP

GRILLES = dict(left=(10.5, 57.4), right=(98.0, 144.0), y=(27.0, 261.0))
RIBS = 7.2                                                       # the ribs' pitch along a grille
BUTTONS = ((106.2, 36.5), (106.2, 62.4), 4.6)                    # RESET, INTERRUPT, and their size

HANDLE = dict(x=78.0, y=(64.8, 206.5), top=397.3, foot=38.0, r=5.6, turn=22.0)      # popped up
POSTS = ((40.5, 301.0), (40.5, 102.0), (229.5, 301.0))           # what joins the towers: (y, z)
POST_R = 9.6

PLINTH = dict(high=30.0, r=10.0, front=0.9, neck=3.0)
RECESS = [(64.0, 0.9), (68.0, 2.0), (72.0, 5.0), (75.0, 7.2), (81.0, 7.5), (85.0, 6.0), (87.5, 3.0), (88.6, 0.9)]
SWITCH = (75.9, 79.2, 1.8, 4.7, 27.4)                            # the red bar: its sides, its front, its foot and top
JACKS = dict(phones=(19.9, 17.4), joystick=(47.0, 17.4), volume=(99.3, 17.4), keyboard=(118.3, 17.4), mouse=(135.9, 17.4))

# ---- The keyboard, from its front left corner on the table --------------------------------------------------------------
U = 19.05
KEYBOARD = dict(wide=465.0, deep=196.0, at=(-302.0, -260.0), left=10.8,
                side=[(0.0, 2.0), (0.0, 7.0), (4.0, 11.0), (12.0, 13.6), (190.0, 31.0), (196.0, 27.0), (196.0, 2.0)])
DECK = (12.0, 13.6, (31.0 - 13.6) / (190.0 - 12.0))              # it starts at y, at z, and rises so much a millimetre
ROW_Y = (156.8, 130.1, 111.05, 92.0, 72.95, 53.9)                # the rows' middles, from the front
F_ROW = 153.0
ED, KP = 15.93, 19.3                                             # the cursor block's left edge and the keypad's, in keys
KEY = dict(high=(9.0, 8.6, 7.6, 7.2, 7.4, 8.0), top=(12.4, 14.2))      # each row's height off the deck
LED_KEYS = ("かな", "ローマ字", "コード入力", "CAPS", "INS", "ひらがな", "全角")
MOVING = {"⇦": "left", "⇨": "right", "Z": "punch", "X": "kick"}

# ---- The display, its own millimetres from the middle of its foot's front edge ------------------------------------------
DISPLAY = dict(k=0.82, at=(-170.0, 46.0), half=195.0, high=341.0, seam=114.0,
               rings=[(2.0, 186.0, 26.0, 333.0, 18.0), (9.0, 194.0, 21.0, 340.0, 22.0), (114.0, 195.0, 20.0, 341.0, 22.0),
                      (131.0, 193.0, 20.0, 339.0, 22.0), (146.0, 189.0, 20.0, 321.0, 20.0), (348.0, 170.0, 30.0, 295.0, 18.0),
                      (354.0, 164.0, 36.0, 289.0, 14.0)],
               frame=(156.5, 79.2, 325.8, 12.0), glass=(143.2, 101.4, 310.9, 9.0), sunk=9.0, bulge=7.0,
               foot=(150.0, 34.0, 300.0))
DOOR = (-135.3, 95.6, 22.0, 63.0)
LED_PANEL = (95.6, 134.0)
PILL = (154.8, 45.4, 40.0, 17.0)
SENSOR = (-151.0, 43.6, 17.0, 11.5)

# ---- The mouse and the disk --------------------------------------------------------------------------------------------
MOUSE = dict(at=(222.0, -108.0), turn=-8.0, long=105.0, wide=73.0, nose=55.0, body=19.0, dome=32.0, split=22.0)
DISK = dict(size=133.3, thick=1.7, out=46.0, wait=60.0)

# ---- Colours ---------------------------------------------------------------------------------------------------------
COLOURS = dict(case="#AAB4AF", front="#A1B49E", top="#BCC2AB", inner="#6B7370", neck="#666C69", post="#8E9793",
               handle="#98A19C", plinth="#818883", plinth_front="#75836F", plinth_top="#878D83", red="#D8452F", cream="#B9AF8C",
               knob="#8F8B76", dark="#1D1F1F", deck="#A5A58C", deck_front="#A3A88C", well="#96957D", key="#BBB492",
               key_side="#ADAD88", ink="#33352F", display="#A9B2AB", display_front="#A3B095", display_foot="#8A928B",
               recess="#9BA78F", mouse="#A8A88F", mouse_dome="#AEAE95", cord="#8D9087", plug="#6F736C", disk="#1B1B1E",
               label="#E8E4D8", hub="#07070A", green="#5CF24A", lamp="#62C858", turned="#A6B4A6", leftward="#A9B392",
               mouse_front="#A3AA8A", ruby="#FF3B45", glass="#0A0C10")

# ---- The atlas: a region shows a box in millimetres --------------------------------------------------------------------
ATLAS = 2048
FRONT_BOX = (0.0, WIDE, 31.0, HIGH)
PLINTH_BOX = (0.0, WIDE, 0.0, 31.0)
TOP_BOX = (0.0, WIDE, 0.0, DEEP)
BACK_BOX = (0.0, WIDE, 0.0, HIGH)
SIDE_BOX = (0.0, 120.0, 31.0, HIGH)
KEYS_BOX = (0.0, KEYBOARD["wide"], 0.0, KEYBOARD["deep"])
DISPLAY_BOX = (-195.0, 195.0, 0.0, 345.0)
VENTS_BOX = (110.0, 354.0, 20.0, 345.0)
MOUSE_BOX = (-36.5, 36.5, -52.5, 52.5)
DISK_BOX = (0.0, 133.3, 0.0, 133.3)
REGIONS = dict(front=(4, 4, 527, 1132), top=(535, 4, 527, 918), plinth=(1066, 4, 930, 186), back=(1066, 194, 372, 874),
               vents=(1442, 194, 270, 360), side=(1716, 194, 328, 700), display_back=(1442, 898, 270, 239),
               keys=(4, 1144, 1350, 568), display=(1362, 1144, 663, 586), mouse=(4, 1720, 219, 315), disk=(230, 1720, 293, 293))
SWATCHES = {name: (556 + 44 * (k % 18), 1764 + 44 * (k // 18)) for k, name in enumerate(COLOURS)}

# ---- The screen ------------------------------------------------------------------------------------------------------
GAME = ("Stormfist (Europe)", "megadrive")                       # a made-up game (tools/made-up-games)
GAME_PX, SCREEN_PX = (320, 224), (640, 468)                      # the game's picture, twice its size on the glass

# ---- The clip: frames at FPS (the video follows them) ------------------------------------------------------------------
# It starts on the game's title, its disk in the drive: what the machine shows with no disk isn't in any source found.
FPS = 30
LENGTH = 300                   # 10 s
START = 16                     # the game's title until here
OVER = 148                     # the game until here; the disk's ejected
EJECT = (150, 160, 170, 184)   # the drive pushes the disk out until; it waits; it's taken away until
LOAD = (190, 198, 204, 222)    # a disk appears; waits; slides in until, the drive drawing in its last part
BOOT, TITLE = 230, 276         # Human68k's lines; the title again
READS = (224, 274)             # the drive's lamp flickers
PRESSES = dict(left=((56, 66),), right=((22, 34), (78, 90), (112, 122)), punch=((36, 41), (92, 97), (124, 129)), kick=((68, 73), (102, 107)))


def deck(s, h=0.0):
    """The keyboard's deck s from its front: its height, h over it."""
    y, z, rise = DECK
    return z + (s - y) * rise + h


def keys():
    """Every key: (legend, x0, x1, y0, y1, row): its cell on the keyboard."""
    out = []

    def row(r, x, legends):
        for legend, wide in legends:
            if legend is not None:
                out.append((legend, KEYBOARD["left"] + x * U, KEYBOARD["left"] + (x + wide) * U, ROW_Y[r] - U / 2, ROW_Y[r] + U / 2, r))
            x += wide
    ones = lambda letters: [(c, 1) for c in letters]  # noqa: E731
    row(0, 0.0, [("BREAK", 1), (None, 0.22), ("COPY", 1)])
    for k in range(10):
        x = KEYBOARD["left"] + (2.58 + 1.235 * k + (0.32 if k > 4 else 0.0)) * U
        out.append((f"F{k + 1}", x, x + 1.2 * U, F_ROW - 6.6, F_ROW + 6.6, 0))
    row(0, ED, ones(LED_KEYS[:3]))
    row(0, KP, [("CAPS", 1), ("記号入力", 1), ("登録", 1), ("HELP", 1)])
    row(1, 0.0, [("ESC", 1)] + ones("1234567890-^¥") + [("BS", 1.35)])
    row(2, 0.0, [("TAB", 1.5)] + ones("QWERTYUIOP@["))
    row(3, 0.0, [("CTRL", 1.75)] + ones("ASDFGHJKL;:]"))
    row(4, 0.0, [("SHIFT", 2.25)] + ones("ZXCVBNM,./_") + [("SHIFT ", 2.1)])
    row(5, 1.65, [("ひらがな", 1), ("XF1", 1.25), ("XF2", 1.25), (" ", 3.5), ("XF3", 1.5), ("XF4", 1.25), ("XF5", 1.25), ("全角", 1)])
    row(1, ED, [("HOME", 1), ("INS", 1), ("DEL", 1)])
    row(2, ED, [("ROLL\nUP", 1), ("ROLL\nDOWN", 1), ("UNDO", 1)])
    row(3, ED, [(None, 1), ("⇧", 1)])
    row(4, ED, [(None, 1), ("⇩", 1)])
    row(5, ED, [("OPT.1", 1.5), ("OPT.2", 1.5)])
    for r, line in enumerate(("7 8 9 +", "4 5 6 =", "1 2 3", "0 , .")):
        row(2 + r, KP, ones(line.split()))
    row(1, KP, [("CLR", 1), ("/", 1), ("*", 1), ("-", 1)])
    tall = lambda legend, x, wide, r: out.append((legend, KEYBOARD["left"] + x * U, KEYBOARD["left"] + (x + wide) * U,  # noqa: E731
                                                  ROW_Y[r + 1] - U / 2, ROW_Y[r] + U / 2, r))
    tall("RETURN", 13.75, 1.6, 2)
    tall("⇦", ED, 1, 3)
    tall("⇨", ED + 2, 1, 3)
    tall("ENTER", KP + 3, 1, 4)
    return out


def key_top(key):
    """The box a key's top fills on the keyboard, seen from above."""
    legend, x0, x1, y0, y1, row = key
    w, h = KEY["top"]
    ex, ey = (U - w) / 2, (U - h) / 2
    if y1 - y0 < U - 1.0:                              # a function key
        return x0 + 1.5, x1 - 1.5, y0 + 2.2, y1 - 1.6
    grow = 2.5 if x1 - x0 > U + 1.0 and legend not in ("SHIFT", "SHIFT ", " ", "RETURN") else 0.0
    return x0 + ex + grow, x1 - ex - grow, y0 + ey - 0.4, y1 - ey + 0.8


HERE = os.path.dirname(os.path.abspath(__file__))


def maker():
    """SHARP's loops, [(x, down)] over its height, from x68000_lettering.svg."""
    with open(os.path.join(HERE, "x68000_lettering.svg"), encoding="utf-8") as f:
        d = re.search(r'<path id="sharp" d="([^"]*)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()] for loop in d.split("z") if loop.strip()]
