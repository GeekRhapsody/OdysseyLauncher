"""The IBM PC card's measurements, shared by its model (pc.py), its print (pc_print.py), its screens (pc_screens.py) and its
video (pc_video.py). Millimetres: x to the right from the unit's left side, y back from its bezel's foot, z up from the table.

The IBM Personal Computer (5150, 1981), its Monochrome Display (5151) and its 83-key Model F keyboard, with the US legends.

The unit and the display come from seven photographs whose cameras were solved together, the lens held to one length (medians 0.7 to 2.8 pixels), six of one
set on a turntable and one of another unit alone; scaled by the unit's 500 mm width. Everything else then came out by itself: the
unit 411 deep (IBM: 410), the drives' fronts 149 x 86 (a full-height 5.25-inch drive's), the display 383 x 267 x 356 without its
feet (IBM: 380 x 280 x 350, whose width is used). The unit's case is 123 high, and the
photographs put its foot about 12 off the table; IBM's own 142 must be over more than that. The keyboard was solved in the
same cameras, a place of its own in each photograph, on its keys' 19.05 mm pitch: its body is 465 wide, 500 over its knobs, which
is IBM's figure for it.
"""

import os
import re

# ---- The unit --------------------------------------------------------------------------------------------------------
UNIT = dict(wide=500.0, deep=411.0, foot=12.0, high=135.3, seam=40.2, lean=0.2, corner=8.0)
BADGE = (28.4, 53.4, 78.7, 104.1)
VENTS = dict(x=(22.2, 141.4), count=17, z=(34.8, 68.5), wide=2.3)
BAY = (160.1, 472.7, 28.2, 121.3, 38.0)                          # its sides, foot, top, and how far back the drives stand
DRIVES = (163.2, 320.4)                                          # the drives' left sides
DRIVE = dict(wide=149.3, z=(30.3, 116.9), scoop=(55.0, 94.6), scoop_z=(49.9, 111.9), band=(73.5, 87.9), slot=(6.0, 142.5, 78.5, 83.5),
             light=(33.6, 56.7), logo=(8.0, 27.0, 101.0, 110.0))
FLAP = dict(x=(55.2, 94.4), top=111.5, lip=(73.9, 87.5), out=4.6, pivot=(11.5, 94.0))      # its pivot: behind the front, and its height
SWITCH = (358.0, 411.0, 35.5, 83.5)                              # on the right side: from, to, its foot and top

# ---- The display, its own millimetres: from its left side, back from its front's foot, up from its case's foot ----------------
DISPLAY = dict(at=(50.7, 58.2, 149.9), wide=380.0, high=266.6, deep=354.8, lean=0.17, seam=46.0, drop=18.0, taper=20.0,
               top_r=29.0, foot_r=24.0, side_r=12.0)
OPENING = (31.8, 349.5, 32.6, 237.6, 10.0)
PANEL = dict(x=299.4, back=12.4)                                 # the controls' panel: from here to the opening's side, so far in
TUBE = dict(mouth=(166.2, 132.2, 243.0, 185.5), glass=(168.2, 128.0, 233.0, 163.0), back=28.0, bulge=8.0, swell=4.0, r=13.0)
KNOBS = dict(x=328.8, z=(106.5, 78.0), r=7.9, out=2.0)
DISPLAY_BADGE = (319.6, 339.4, 189.9, 209.0)

# ---- The keyboard, from its body's front left corner on the table ----------------------------------------------------------
U = 19.05
KEYBOARD = dict(wide=465.0, deep=200.0, at=(17.5, -212.0), knob=(176.0, 38.5, 11.3), knob_out=17.5, ridge=(21.0, 446.0, 141.5, 147.0, 6.6))
DECK = (8.0, 19.5, 0.2)                                          # it starts at y, at z, and rises so much a millimetre
WELLS = ((28.4, 68.2), (74.2, 437.8), 40.0, 136.6)               # the function keys', the others', and both wells' front and back
WELL_DEEP = 6.0
F_LEFT, MAIN = 29.2, 75.0                                        # the function keys' left edge, and the others'
ROW_Y = (126.4, 107.35, 88.3, 69.25, 50.2)                       # the rows' middles, back to front
ROW_TOP = ((6.8, 10.4), (6.4, 8.6), (6.4, 7.4), (6.8, 6.6), (7.6, 6.6))      # each row's top off the deck, at its front and back edges
KEYBOARD_BADGE = (19.5, 45.5, 157.0, 182.5)
CORD_AT = (62.0, 34.0)                                           # where the cord leaves the keyboard's back

# ---- The disk --------------------------------------------------------------------------------------------------------------
DISK = dict(size=133.35, thick=1.7, z=80.9, inside=4.0, wait=60.0)

# ---- Colours: the launcher's lights redden what faces the viewer, so those are greener ---------------------------------------
COLOURS = dict(case="#D2D3B1", case_side="#CFCDB6", case_top="#CCC8B0", cover="#B9B6A8", cover_top="#AAA48D", bay="#C6C6AC",
               display="#D0D4B3", display_side="#BAB8AA", display_top="#C7C3AA", strip="#B6BA9A", surround="#A9AD90", tube="#0A0F0B",
               keyboard="#CCC7AF", keyboard_side="#CFCFB2", white="#DFDDC7", white_side="#C8C6B0", grey="#AEA896", grey_side="#98947F",
               well="#4C4B46", knob="#A2A180", drive="#212A28", drive_dark="#0C0C0E", drive_edge="#42423C", flap="#2F3430",
               black="#141417", cap="#1B1B1E", cord="#17171A", red="#D22A22", lit="#FF3B30", dull="#451011", steel="#9C9C98", ink="#26261F",
               disk="#1A1A1D", label="#E4D9C8", hub="#060608", brow="#CBC9AE", white_front="#C4C7A8", grey_front="#929277", back="#1D1E21")

# ---- The atlas: a region shows a box in millimetres -------------------------------------------------------------------------
ATLAS = 2048
FRONT_BOX = (0.0, 500.0, 11.5, 135.5)
DRIVE_BOX = (0.0, 149.3, 30.3, 116.9)
BACK_BOX = (0.0, 500.0, 11.5, 135.5)
SWITCH_BOX = SWITCH
KEYS_BOX = (0.0, 465.0, 0.0, 200.0)
DISPLAY_BOX = (0.0, 380.0, 0.0, 266.6)
DISPLAY_TOP_BOX = (0.0, 380.0, 45.0, 355.0)
DISPLAY_SIDE_BOX = (0.0, 400.0, 0.0, 266.6)
DISK_BOX = (0.0, 133.35, 0.0, 133.35)
KNOB_BOX = (-8.0, 8.0, -8.0, 8.0)
REGIONS = dict(front=(4, 4, 1400, 347), drive=(1412, 4, 500, 290), contrast=(1920, 4, 60, 60), brightness=(1984, 4, 60, 60),
               switch=(1920, 72, 120, 109), keys=(4, 360, 1628, 700), disk=(1640, 360, 400, 400), display_back=(1640, 768, 400, 284),
               display=(4, 1068, 900, 638), back=(912, 1068, 1000, 248), display_top=(912, 1324, 424, 350),
               display_side=(1344, 1324, 540, 360))
SWATCHES = {name: (30 + 48 * (k % 40), 1746 + 48 * (k // 40)) for k, name in enumerate(COLOURS)}

# ---- The screen: the 5151 shows 80 x 25 characters, green, in two brightnesses ------------------------------------------------
GAME = ("Blackwater Manor (Europe)", "n64")                      # a made-up game (tools/made-up-games)
CELL, TEXT = (8, 12), (80, 25)
SCREEN_PX = (704, 500)

# ---- The clip: frames at FPS (the video follows them) -------------------------------------------------------------------------
FPS = 30
LENGTH = 330                   # 11 s
OPEN, SHUT = (4, 14), (36, 46)                                   # drive A's flap goes up and down
DISK_IN = (6, 13, 17, 34)      # the disk appears; waits; slides in until
TYPED = (("m", 52), ("a", 57), ("n", 61), ("o", 66), ("r", 70), ("enter", 76))
READS = ((78, 98), (270, 280))                                   # drive A's light flickers
TITLE, START, OVER = 90, 118, 248                                # the game's title; its play until
SPACE, QUIT = 116, 246                                           # the keys that start it and leave it
WALK = (("right", 126, 142), ("up", 148, 157), ("right", 163, 178), ("down", 184, 193), ("right", 199, 217), ("up", 223, 232),
        ("left", 237, 243))
AGAIN = (("d", 254), ("i", 258), ("r", 262), ("enter", 267))
LISTED = 272                   # the directory's lines start to come
OPEN_AGAIN, SHUT_AGAIN = (284, 294), (316, 326)
DISK_OUT = (295, 309, 315)     # it slides out until; it's gone


def presses():
    """When the clip presses each key: {name: [(down, up)]}."""
    out = {}
    for name, f in TYPED + AGAIN + (("space", SPACE), ("esc", QUIT)):
        out.setdefault(name, []).append((f, f + 3))
    for name, a, b in WALK:
        out.setdefault(name, []).append((a, b))
    return out


def deck(y, h=0.0):
    """The keyboard's deck y from its front: its height, h over it."""
    y0, z, rise = DECK
    return z + (y - y0) * rise + h


def keys():
    """Every key: (name, legends, x0, x1, first row, last row, colour, the raised cap's middle or None for a whole key, what its
    front says)."""
    out = []

    def add(name, legends, x, wide, row, colour="white", last=None, cap=None, front="", left=MAIN):
        out.append((name, legends, left + x * U, left + (x + wide) * U, row, row if last is None else last, colour,
                    None if cap is None else left + cap * U, front))
    for k in range(10):
        add(f"f{k + 1}", (f"F{k + 1}",), k % 2, 1, k // 2, "grey", left=F_LEFT)

    def line(row, x, legends):
        for legend in legends:
            add(legend[-1].lower(), tuple(legend), x, 1, row)
            x += 1
    add("esc", ("Esc",), 0, 1, 0, "grey")
    line(0, 1, ("!1", "@2", "#3", "$4", "%5", "^6", "&7", "*8", "(9", ")0", "_-", "+="))
    add("back", ("←",), 13, 2, 0, "grey", cap=14.0)
    add("numlock", ("Num", "Lock"), 15, 2, 0, "grey", cap=16.0)
    add("scroll", ("Scroll", "Lock"), 17, 2, 0, "grey", cap=18.0, front="Break")
    add("tab", ("⇤", "⇥"), 0, 1.5, 1, "grey", cap=0.75)
    line(1, 1.5, "QWERTYUIOP")
    add("[", ("{", "["), 11.5, 1, 1)
    add("]", ("}", "]"), 12.5, 1.5, 1, cap=13.0)
    add("enter", ("↵",), 14, 1, 1, "grey", last=2, cap=14.5)
    add("ctrl", ("Ctrl",), 0, 1.75, 2, "grey", cap=0.88)
    line(2, 1.75, "ASDFGHJKL")
    line(2, 10.75, (":;", "\"'", "~`"))
    add("shift", ("⇧",), 0, 1.25, 3, "grey", cap=0.6)
    line(3, 1.25, ("|\\",))
    line(3, 2.25, "ZXCVBNM")
    line(3, 9.25, ("<,", ">.", "?/"))
    add("rshift", ("⇧",), 12.25, 1.75, 3, "grey", cap=12.95)
    add("prtsc", ("PrtSc", "*"), 14, 1, 3, "grey")
    add("alt", ("Alt",), 0, 2.15, 4, "grey", cap=0.95)
    add("space", (), 2.2, 9.5, 4)
    add("caps", ("Caps", "Lock"), 11.8, 2.2, 4, "grey", cap=12.85)
    for row, x, name, legends in ((1, 15, "home", ("7", "Home")), (1, 16, "up", ("8", "↑")), (1, 17, "pgup", ("9", "PgUp")),
                                  (2, 15, "left", ("4", "←")), (2, 16, "five", ("5",)), (2, 17, "right", ("6", "→")),
                                  (3, 15, "end", ("1", "End")), (3, 16, "down", ("2", "↓")), (3, 17, "pgdn", ("3", "PgDn"))):
        add(name, legends, x, 1, row)
    add("minus", ("-",), 18, 1, 1, "grey")
    add("plus", ("+",), 18, 1, 2, "grey", last=4, cap=18.5)
    add("ins", ("0", "Ins"), 14, 2, 4, cap=15.0)
    add("del", (".", "Del"), 16, 2, 4, cap=17.0)
    return out


def cap(key):
    """The box a key's raised top fills on the keyboard, seen from above."""
    name, _, x0, x1, row, last, _, middle, _ = key
    y = (ROW_Y[row] + ROW_Y[last]) / 2
    if name == "space":
        return x0 + 2.6, x1 - 2.6, y - 6.2, y + 7.6
    if middle is None:
        middle = (x0 + x1) / 2
    return middle - 6.6, middle + 6.6, y - 5.8, y + 7.4


HERE = os.path.dirname(os.path.abspath(__file__))


def lettering(name):
    """A path of pc_lettering.svg as loops, [(across, down)] in its own units."""
    with open(os.path.join(HERE, "pc_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'<path id="{name}" d="([^"]*)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()] for loop in d.split("z") if loop.strip()]
