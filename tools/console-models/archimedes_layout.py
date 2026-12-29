"""The Acorn Archimedes card's measurements, shared by archimedes_print.py (which draws its printing and the glass's still),
archimedes_screens.py and archimedes_video.py (which draw its video), and archimedes_computer.py and archimedes_monitor.py
(which build the machines for archimedes.py). Plain Python: Blender's Python imports it too.

The set: a BBC A3000 (1989, the Archimedes in one box, UK keys), its three-button mouse beside it, in front of Acorn's RGB
Colour Monitor. Everything is measured from photographs whose cameras were solved with the machines' own points:

- The computer: eight photographs solved together (medians 0.6 to 2.9 pixels), scaled by its keys' 19.05 mm pitch and its
  drive's one-inch front: three from Wikimedia Commons (from above, from the front, three-quarter: CC BY-SA and CC BY), four from
  classicacorn's and Chris's Acorns' pages at the Centre for Computing History (from above, both ends), one of the Centre's own.
  It comes out at 479 x 322 x 61 mm on its feet. Its back is from Commons' photograph of it.
- The monitor: "AcornArchimedes-Wiki.jpg" (Commons, CC0) and Personal Computer World's cover of July 1989, whose camera the
  A3000 in it gives, scaled to the 350 mm its data sheet gives (as the first card had it; not found again); it comes out
  322 mm high on its foot, where the sheet has 320.
- The mouse: 64 x 97 mm, from a photograph of it beside the computer, its shape from two others.

Millimetres. The computer: x from its middle (left to right), y back from its front edge, z up from its underside, which its feet
hold LIFT over the table. Its deck is a plane at SLOPE: a place on it is (x, s, h), s up the slope from y = 0 and h off it
(deck_point). A key's top leans its own way in each row (TOPS). The monitor: x from its middle, y back from its front, z up from
its front's foot; the card has it at SCALE of its size, its case cut shorter still behind (CUT), at AT. The mouse: from its
middle, its cable's end towards +y; it lies at MOUSE["at"].

Everything printed is one texture (ATLAS square, REGIONS, SWATCHES). The glass's still, at VIDEO_PX, is a second one. The clip's
timing is at the end.
"""

import math
from collections import namedtuple

# ---- The computer ----------------------------------------------------------------------------------------------------

WIDTH, DEPTH, HEIGHT, LIFT = 479.2, 322.0, 61.5, 3.5
DECK, SLOPE = 15.5, math.atan(0.2087)           # the deck's height at y = 0, and its slope
PANEL = (220.3, 7.8)                            # the panel round the keys, a step into it: its half width and its front, y

# Side outlines, (y, z), each across its part's whole width. The tray, its joint (SEAM) printed; the wedge under it; the raised back over it
# and between its cheeks; the back's lower part, which narrows to its foot.
TRAY = dict(half=239.6, outline=[(4.6, 0.6), (3.4, 0.6), (0.6, 5.0), (0.0, 9.0), (0.0, 13.2), (0.6, 14.8), (2.0, 15.9), (184.6, 54.0), (187.4, 53.6),
                                 (189.0, 51.8), (189.3, 46.4), (189.1, 40.6), (187.6, 37.6), (183.2, 35.3), (29.0, 3.2)])
SEAM = ((0.4, 6.8), (189.3, 46.4))
WEDGE = dict(half=237.2, outline=[(4.6, 0.6), (12.0, 0.0), (168.0, 0.0), (176.2, 2.0), (183.0, 6.2), (188.4, 12.4), (192.0, 19.4), (193.4, 25.0), (193.4, 41.0),
                                  (150.0, 30.0)])
BLOCK = dict(half=230.6, outline=[(190.0, 20.0), (190.0, 40.0), (143.0, 34.0), (144.6, 44.6), (152.0, 54.2), (153.6, 55.5), (155.6, 56.2), (185.0, 61.0),
                                  (190.0, 61.5), (315.4, 61.5), (318.6, 60.8), (320.6, 58.8), (321.4, 56.0), (322.0, 34.6), (320.8, 20.0)])
FOOT = dict(half=(227.6, 219.0), y=(190.0, 320.4, 318.6), top=20.0)             # its half width at its top and its foot

RISER = 144.6                                   # the foot of the step up to the shoulder, y

# The vents' slots: the first's middle, their pitch, and which are where (the sixth to the nineteenth are the long ones, in a panel of
# their own whose front corners are round); their ends, y; how wide they are.
SLOTS = dict(x=-219.4, pitch=7.33, left=41, right=(94.6, 18, 7.35), long=(4, 17), panel=(3, 18), front=239.2, deep=209.6, foot=206.8, back=309.0,
             wide=2.3)

ACORN = (-227.6, -188.4, 159.4, 180.0)          # the Acorn badge on the shoulder (x0, x1, y0, y1)
BADGE = (141.7, 217.0, 120.7, 138.4)            # the BBC's and the A3000's, on the deck
POWER, DISC = (204.4, 209.6, 133.2, 135.0), (204.4, 209.6, 126.0, 127.8)        # its two lights
SPEAKERS = dict(y=(163.2, 170.9, 178.6), z=(9.2, 32.4), wide=2.9)               # the slots over each speaker, in the wedge's ends

# The drive in the right end: its front (y0, y1, z0, z1), its slot, the door that closes the slot's middle, the hollow for a finger under
# it, the eject button and the light; the reset switch below it.
DRIVE, SLOT, DOOR = (192.8, 294.6, 25.4, 50.7), (197.9, 289.5, 41.3, 46.2), (225.0, 261.4)
HOLLOW = (225.0, 261.4, 32.8, 41.3)
EJECT_BUTTON, DRIVE_LIGHT = (266.9, 279.7, 29.4, 36.2), (209.6, 215.6, 30.2, 33.0)
RESET, POWER_SWITCH = (238.4, 246.6, 6.4, 19.9), (279.6, 299.9, 9.4, 21.2)
# The back's sockets, from its left end seen from behind (mm, z, kind), and its plates' edges.
BACK_PORTS = [(97.0, 13.4, "podule"), (161.6, 14.6, "d9"), (189.6, 16.2, "phono"), (208.6, 11.6, "jack"), (247.8, 14.6, "d25"), (297.6, 14.6, "d9m"),
              (327.2, 18.2, "din"), (390.4, 26.0, "mains")]


def deck_point(s, h):
    """(y, z) of the point s up the deck and h off it."""
    c, k = math.cos(SLOPE), math.sin(SLOPE)
    return s * c - h * k, DECK + s * k + h * c


# The keyboard: rows from the front (5, the space bar's) to the back (1, the digits'; 0, the function keys'). FEET: the front of each
# row's keys, up the slope; TOPS: their tops, from their front edge to their back, (s from the foot, h).
U = 19.05                                       # a key's pitch
FEET = {row: 14.3 + U * (5 - row) for row in range(1, 6)}
FEET[0] = 122.0
TOPS = {5: ((5.0, 7.6), (17.4, 5.0)), 4: ((5.0, 5.8), (17.6, 4.2)), 3: ((4.8, 5.4), (17.8, 4.4)), 2: ((4.6, 5.8), (17.9, 5.6)),
        1: ((4.4, 7.0), (18.0, 7.6)), 0: ((4.4, 7.0), (18.0, 7.6))}
SIDE = 2.7                                      # how far in from its cell a key's top is, each side
WELL, SKIRT = 5.6, 3.4                          # the wells' depth, and how far into them the keys' skirts go
PRESS = 2.0                                     # how far a key goes down
MAIN, CURSOR, PAD = -215.9, 75.6, 139.0         # each block's left edge
FKEYS = (("esc", -215.9), ("f1", -182.4), ("f5", -94.4), ("f9", -6.9), ("print", 75.6))      # each group of the function row's

Key = namedtuple("Key", "name x row w legend tint rows", defaults=("key", 1))


def _line(row, x, entries):
    """A row's keys from x: each (name, its width in units, its legend, its tint); a nameless one is a gap."""
    keys = []
    for name, w, legend, tint in entries:
        if name:
            keys.append(Key(name, x, row, w, legend, tint))
        x += w * U
    return keys


def _ones(names, legends, tint="key"):
    return [(name, 1, legend, tint) for name, legend in zip(names, legends)]


def keyboard():
    """Every key. A legend's line break splits its upper and lower characters, or its words."""
    at = dict(FKEYS)
    digits = ["~\n`"] + [f"{a}\n{b}" for a, b in zip("!@#$%^&*()", "1234567890")] + ["_\n-", "+\n=", "¤\n£"]
    keys = _line(0, at["esc"], [("esc", 1, "Esc", "grey")])
    for group in (1, 5, 9):
        keys += _line(0, at[f"f{group}"], _ones([f"f{k}" for k in range(group, group + 4)], [f"F{k}" for k in range(group, group + 4)], "red"))
    keys += _line(0, at["print"], _ones(["print", "scroll", "break"], ["Print", "Scroll\nLock", "Break"], "grey"))
    keys += _line(1, MAIN, _ones(["grave"] + [f"d{k}" for k in "1234567890"] + ["minus", "equals", "pound"], digits)
                  + _ones(["backspace"], ["back"], "grey"))
    keys += _line(2, MAIN, [("tab", 1.5, "Tab", "grey")] + _ones("qwertyuiop", "QWERTYUIOP") + _ones(["lbracket", "rbracket"], ["{\n[", "}\n]"])
                  + [("backslash", 1.5, "|\n\\", "key")])
    keys += _line(3, MAIN, [("lctrl", 1.75, "Ctrl", "grey")] + _ones("asdfghjkl", "ASDFGHJKL") + _ones(["semicolon", "quote"], [":\n;", "\"\n'"])
                  + [("return", 2.25, "Return", "grey")])
    keys += _line(4, MAIN, [("lshift", 2.25, "Shift", "grey")] + _ones("zxcvbnm", "ZXCVBNM") + _ones(["comma", "period", "slash"], ["<\n,", ">\n.", "?\n/"])
                  + [("rshift", 2.75, "Shift", "grey")])
    keys += _line(5, MAIN, [("caps", 1.5, "CapsLock", "grey"), ("", 1, "", ""), ("lalt", 1.5, "Alt", "grey"), ("space", 7, "", "key"),
                            ("ralt", 1.5, "Alt", "grey"), ("", 1, "", ""), ("rctrl", 1.5, "Ctrl", "grey")])
    keys += _line(1, CURSOR, _ones(["insert", "home", "pageup"], ["Insert", "Home", "Page\nUp"], "grey"))
    keys += _line(2, CURSOR, _ones(["delete", "copy", "pagedown"], ["Delete", "Copy", "Page\nDown"], "grey"))
    keys += _line(4, CURSOR + U, _ones(["up"], ["up"], "grey")) + _line(5, CURSOR, _ones(["left", "down", "right"], ["left", "down", "right"], "grey"))
    keys += _line(1, PAD, _ones(["numlock", "np_slash", "np_star", "np_hash"], ["Num\nLock", "/", "*", "#"], "grey"))
    for row, figures in ((2, "789"), (3, "456"), (4, "123")):
        keys += _line(row, PAD, _ones([f"np{k}" for k in figures], figures))
    keys += _line(2, PAD + 3 * U, _ones(["np_minus"], "-", "grey")) + _line(3, PAD + 3 * U, _ones(["np_plus"], "+", "grey"))
    keys += _line(5, PAD, [("np0", 2, "0", "key"), ("np_dot", 1, ".", "key")])
    return keys + [Key("np_enter", PAD + 3 * U, 5, 1, "Enter", "grey", 2)]


def wells():
    """The wells the keys stand in, each an (x, s) outline; the main one goes round the two blank plates beside Alt and Ctrl."""
    m, end = 0.5, U + 0.4

    def block(x0, x1, front, back):
        a, b = FEET[front] - m, FEET[back] + end
        return [(x0 - m, a), (x1 + m, a), (x1 + m, b), (x0 - m, b)]
    x = lambda u: MAIN + u * U  # noqa: E731
    s5, s4, back = FEET[5] - m, FEET[4] - m, FEET[1] + end
    main = [(x(0) - m, s5), (x(1.5) + m, s5), (x(1.5) + m, s4), (x(2.5) - m, s4), (x(2.5) - m, s5), (x(12.5) + m, s5), (x(12.5) + m, s4),
            (x(13.5) - m, s4), (x(13.5) - m, s5), (x(15) + m, s5), (x(15) + m, back), (x(0) - m, back)]
    a, b, c, d = (CURSOR + k * U for k in range(4))
    arrows = [(a - m, s5), (d + m, s5), (d + m, s4), (c + m, s4), (c + m, FEET[3]), (b - m, FEET[3]), (b - m, s4), (a - m, s4)]
    function = [block(at, at + n * U, 0, 0) for (_, at), n in zip(FKEYS, (1, 4, 4, 4, 3))]
    return [main, arrows, block(CURSOR, CURSOR + 3 * U, 2, 1), block(PAD, PAD + 4 * U, 5, 1)] + function


# ---- The monitor -----------------------------------------------------------------------------------------------------

SCALE, CUT, AT = 0.8, 0.72, (0.0, 331.0, 8.5)   # its size on the card, how short its case is cut, and where its front's foot stands
MONITOR = dict(
    half=175.0, tall=307.6, r=11.0, front=54.0,                      # its front moulding: its corners round, and how far back it goes
    chin=(0.0, 27.4),                                                # the bar under its screen
    frame=(165.5, 29.1, 290.8),                                      # the line round its screen's frame: its half width, foot and top
    opening=dict(half=142.0, z=(47.6, 268.6), r=6.0),                # the opening at its face, sloping in to the tube's
    tube=dict(size=(250.0, 212.0), z=160.6, r=8.0, swell=5.0, deep=16.0),
    glass=dict(size=(264.0, 226.0), z=160.6, bulge=9.0),
    case=((54.0, 174.4, 0.6, 306.8), (153.0, 174.2, 9.0, 306.8), (156.4, 174.0, 9.4, 288.0), (330.0, 170.0, 25.0, 243.0)),   # (y, half width, foot, top)
    vents=dict(y=(206.0, 322.0), z=(88.0, 170.0)),
    foot=dict(half=150.0, y=(30.0, 250.0), tall=15.0),
    badge=(-163.0, -128.0, 6.0, 20.0), words=(48.0, 108.0, 7.0, 15.0), light=(125.6, 130.6, 18.2, 21.4), gaps=(-83.0, 113.6, 138.6))

# ---- The mouse, the floppy and the set -------------------------------------------------------------------------------

MOUSE = dict(at=(290.0, 62.0), size=(64.0, 97.0), heights=(26.0, 30.5, 17.0), slope=57.0,       # its heights: its heel, its crest, its cable's
             seam=7.0, buttons=dict(w=17.4, y=(19.0, 39.0), pitch=20.4, up=1.0))                # end; how far from that end the crest is
CORD = [(0.0, 46.0, 9.0), (0.0, 58.0, 8.0), (-2.0, 76.0, 3.8), (-14.0, 92.0, 1.75), (-32.0, 92.0, 1.75), (-48.0, 78.0, 1.75), (-64.0, 66.0, 1.75),
        (-90.0, 60.0, 1.75)]                     # from its middle: out, round, and in under the case, whose feet leave room for it
SHUFFLE = 0.07                                  # how far it moves for each of the pointer's pixels
DISK = dict(length=94.0, width=90.0, thickness=3.3)   # its shutter's edge first: length along x, width along y
SEAT = (230.6 - DISK["length"] / 2 - 6.0, (SLOT[0] + SLOT[1]) / 2, 43.2)        # its middle, in the drive

# ---- The printing ----------------------------------------------------------------------------------------------------

COLOURS = dict(case="#BDBAAC", key="#A19B86", key_side="#8B8674", grey="#7C7567", grey_side="#676156", red="#C23A1C", red_side="#9A2A13", well="#2E2C2A",
               ink="#2B2A2A", foil="#B09A66", foil_ink="#23252B", blue="#1F7FAE", yellow="#E0AC2A", tip="#D8453A", white="#EDEBE4", leaf="#4FA447",
               drive="#ACA99D", slot="#1B1B1C", monitor="#A19E91", frame="#A5A29B", mouse="#B1AE9F", button="#9E9C9C", black="#141415",
               steel="#A2A2A0", gold="#B79E5C", green="#5BE04A", amber="#FFC425", unlit="#3A3833", disk="#1F4FA0", cord="#9B9992")
ATLAS = 2048
REGIONS = dict(top=(4, 4, 1992, 1336), mon=(4, 1346, 700, 616), right=(710, 1346, 1122, 218), back=(710, 1570, 1122, 152), left=(710, 1728, 780, 152),
               disk_top=(1498, 1728, 330, 316), disk_bottom=(1840, 1346, 200, 192), mouse=(1840, 1544, 200, 304),
               mvent=(1136, 1886, 350, 158), front=(4, 1968, 700, 26), heel=(4, 2000, 300, 40))
SWATCHES = {name: (2022, 24 + 40 * k) for k, name in enumerate(COLOURS)}

# The video's frames and the glass's still: RISC OS's 320 x 256 mode pixel for pixel, in the border the photographs of its desktop show.
VIDEO_PX = (366, 312)
RASTER_AT = (23, 29)

# -- The focused clip, in frames at FPS ------------------------------------------------------------------------------

FPS = 30
LENGTH = 420                     # 14 s
DISK_IN = (8, 16, 24, 32, 42)    # the floppy appears beside the drive; shows its label; levels at the slot; slides in
OPEN = 62                        # a click on the drive's icon
FILER = 86                       # its window opens, once the disc's catalogue is read
RUN = (114, 120)                 # the double-click on !Odyssey
BLACK = 134                      # the game has the screen: black while it loads
READS = ((66, 86), (122, 150))   # the drive light, while the disc is read
TITLE_IN = (150, 162)            # the title fades in
START = 200                      # the space bar starts the game
TITLE_OUT = (202, 209)
GAME_IN = (212, 220)
TURNS = dict(up=((224, 244), (300, 312)), left=((236, 254), (308, 322)), right=((264, 290),), down=((278, 292),))     # the cursor keys held
QUIT = 330                       # Escape: back to the desktop (DESKTOP), the window still open
DESKTOP = 338
CLOSE = 358                      # a click on the window's close icon
EJECT = 368                      # the eject button: the floppy pops out (DISK_OUT)
DISK_OUT = (370, 376, 384, 391, 399)    # pops out; drawn out level, clear of the drive; lifted; gone
CLICKS = (OPEN,) + RUN + (CLOSE,)

# The pointer's way, (frame, x, y), in the raster's pixels, eased between: the mouse makes the same moves on the table.
WAY = [(0, 178, 206), (44, 178, 206), (58, 24, 236), (92, 24, 236), (108, 58, 130), (336, 58, 130), (354, 36, 92), (374, 36, 92), (396, 178, 206),
       (420, 178, 206)]


def pointer(f):
    """Where the pointer is at frame f."""
    for (f0, x0, y0), (f1, x1, y1) in zip(WAY, WAY[1:]):
        if f0 <= f <= f1:
            t = (f - f0) / (f1 - f0)
            t = t * t * (3 - 2 * t)
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    return WAY[-1][1:]
