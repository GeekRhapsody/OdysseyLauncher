"""The Windows 3.x card's set, which retro_pc.py builds (retro_pc_layout.py has the parts it shares with the DOS and
Windows 9x cards' sets), and the timing its clip and its video (windows3x_screens.py, retro_pc_video.py) share. Plain
Python: Blender's Python imports it too.

A PC of about 1993: a 486DX2 slim desktop of the time's clones, a 14-inch SVGA monitor on its foot on top, the 101-key
keyboard, and a two-button mouse on its pad at the keyboard's right. The case's front: the badge, the keylock, RESET and
TURBO between the three lights, a line cut in the front down from each at 45 degrees and widening into a vent; a
3.5-inch drive on its end; and a double-speed CD-ROM drive over a 5.25-inch drive.

Millimetres: x from the case's middle (left to right), y back from its front, z up from the desk. The screen's places
are in its 640 x 480 pixels (Windows 3.1 at VGA's resolution, in 256 colours).

The clip (frames at FPS; windows3x_screens.py draws the screen to it, frame for frame), the mouse moving as the pointer
does (pointer_path.py) and dipping as it clicks: Program Manager, its Main group open and the others minimised (the
still). The pointer goes to the Games group's icon and double-clicks it: the group opens out of it. It double-clicks
Spellbrick (made up, tools/made-up-games): the hourglass while the hard disk's light flickers, and the game's window
opens out of the icon on its title. A click starts it: the pointer hidden, the wizard's stone follows the mouse across
the bottom, catching the orb, which breaks a brick each time it goes up (the orb's flights are ORB's, the pointer's
path meeting it at each catch); a potion falls from one. The pointer goes up to Game and down to Exit, and the window
closes; then to the Games group's minimise button: the group shrinks back to its icon, and the pointer back to rest.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pointer_path as P  # noqa: E402
import retro_pc_layout as K  # noqa: E402

NAME = "Windows 3.x"
YAW, PITCH = -14.0, 28.0

COLOURS = dict(case="#B9AE94", bezel="#C0B393", bezel_dark="#8F8467", monitor="#BDB6A4", stand="#B3AC9A", key="#CFCAB9",
               mod="#A09886", kbcase="#BBB4A0", kbwell="#2B2925", drive="#C4BFAF", drive_dark="#B4AD9A",
               lever="#C9C3B2", vent="#1B1A18", gap="#4A4335",
               wheel="#77736A", chrome="#A9ABAE", rubber="#1C1C1D", led_off="#3A1512", lit_red="#FF4A2E",
               lit_green="#5BE86A", lit_amber="#F0B23A", mouse="#C6C0AF", mouse_dark="#4A463C", mouse_cord="#A29B88",
               pad="#223A66", cable="#A29B88", disc="#C8CACF", dark="#1A1A1C")
SWATCHES = K.swatches(sorted(COLOURS))
PRINT_REGIONS = dict(kb_top=(0, 0, 1024, 435), mouse_top=(0, 448, 124, 45), pad=(136, 448, 464, 384))
FRONT_REGIONS = dict(front=(0, 0, 1024, 408), badge=(0, 420, 256, 256), back=(268, 420, 740, 295))
MONITOR_REGIONS = dict(monitor=(0, 0, 1024, 937), label=(320, 280, 384, 244))

# ---- The case --------------------------------------------------------------------------------------------------------
# DTK's desktop of the time, measured from a photograph of one by its drives (docs in HISTORY.md): its front 346 x 138,
# its bays 148 x 42 one over the other, the 3.5-inch drive on its end beside them, the controls in a row with a line cut
# in the front from each at 45 degrees, 16 mm apart, widening into a vent on its way.
CASE = dict(w=346.0, h=138.0, d=392.0, feet=7.0, bezel=36.0, edge=3.5)
BADGE = (7.7, 15.6, 25.0, 25.2)
DRIVES = [("cdrom", 182.0, 8.0), ("floppy525", 183.0, 50.8), ("floppy35up", 144.4, 8.3)]
KEYLOCK = (50.7, 55.4)
LEDS = dict(power=(67.8, 56.2), hdd=(100.9, 56.2), turbo=(134.1, 56.2))
LED_LIT = dict(power="lit_green", turbo="lit_amber")
BUTTONS = [("round", 84.3, 55.6, 16.4, 16.4, 2.2, "bezel"), ("round", 117.2, 55.6, 16.4, 16.4, 2.2, "bezel"),
           ("round", 293.0, 122.8, 12.6, 12.6, 3.0, "bezel")]
VEE = [5.6, 21.2, 36.8, 52.4, 68.0, 84.1]        # the lines' feet
VEE_FOOT, VEE_VENT = 109.8, (98.0, 74.0)         # where they start, and where they widen into vents
VEE_TOP = [64.0, 60.0, 65.0, 60.0, 65.0, 60.0]   # and where they end, under the controls
HDD_LIGHT = LEDS["hdd"]
LIGHT_PARTS = dict(hdd_light=(HDD_LIGHT[0], HDD_LIGHT[1], 0.0, (4.0, 4.0), "lit_red", True))

# ---- The monitor -----------------------------------------------------------------------------------------------------
# Samtron's SC-428, a 14-inch SVGA one, from photographs of its front, its back and its controls, sized by its tube (a
# 14-inch one's window is 264 across).
MONITOR = dict(
    at=(0.0, 14.0, 145.0), stand=78.0, front=dict(w=330.0, h=262.0, r=8.0, drop=12.0, deep=46.0, edge=4.0),
    opening=dict(outer=(286.0, 210.0, 3.0), inner=(264.0, 199.0, 6.0), swell=2.5, z=130.0, recess=22.0, bulge=10.0),
    chin=dict(w=278.0, h=37.0, set=9.0, deep=150.0, r=3.0, panel=(1.5, 254.0, 23.0, 5.0),
              wheels=[(x, -24.6, 9.0, 5.6) for x in (-95.0, -73.0, -51.0, -30.0, -8.0, 31.0, 56.0)]),
    controls=[("round", 96.0, -13.0, 17.0, 17.0, 4.0, 5.0)],
    leds=[(77.0, -12.5, 1.6, "lit_green", 4.0)],
    icons=[(x, -17.0) for x in (-95.0, -73.0, -51.0, -30.0, -8.0, 31.0, 56.0)],
    brand=(-108.0, 14.0, 40.0, 9.0, "ODYSSEY"),
    rear=[(45.0, 304.0, -36.0, 238.0, 10.0), (190.0, 297.0, -36.0, 217.0, 14.0), (336.0, 286.0, -28.0, 196.0, 16.0)],
    ribs={"way": "along", "from": (58.0, 236.4), "to": (326.0, 197.6), "w": 250.0, "count": 22, "tall": 1.4,
          "slots": [(-118.0, -14.0), (14.0, 118.0)]},
    foot=dict(w=204.0, back=150.0, y=(26.0, 208.0), lip=6.0, crown=14.0, neck=45.0, bowl=62.0, top=-37.5, set=14.0))

# ---- The keyboard, the mouse and its pad -----------------------------------------------------------------------------
KEYBOARD = dict(kind="m", at=(-78.0, -238.0), turn=0.0)
CABLES = [dict(name="cord", r=2.6, points=[(-196.0, -33.0, 14.0), (-204.0, -14.0, 4.0), (-210.0, 30.0, 3.0),
                                            (-204.0, 350.0, 3.0), (-176.0, 404.0, 4.0), (-50.0, 412.0, 26.0),
                                            (7.0, 410.0, 41.0), (7.0, 388.0, 41.0)]),
          dict(name="video", r=3.4, points=[(40.0, 346.0, 216.0), (46.0, 376.0, 210.0), (90.0, 410.0, 150.0),
                                             (128.0, 414.0, 110.0), (138.0, 406.0, 102.0), (138.0, 388.0, 102.0)])]
MOUSE = dict(kind="serial", at=(274.0, -152.0), turn=-6.0, pad=(274.0, -151.0), pad_turn=0.0,
             cord=[(8.0, 74.0, 4.0), (8.0, 120.0, 0.0), (-16.0, 210.0, -1.0), (-46.0, 330.0, -1.0),
                   (-46.0, 500.0, -1.0), (-72.0, 556.0, 4.0), (-150.0, 572.0, 44.0), (-196.0, 566.0, 72.0), (-196.0, 505.0, 72.0)])

# ---- The screen, in its pixels ---------------------------------------------------------------------------------------
PROGMAN = (24, 18, 616, 462)            # Program Manager's window
MAIN_GROUP = (36, 70, 436, 316)         # its Main group, open
GROUP_ICONS = dict(Accessories=(78, 398), Games=(178, 398), StartUp=(278, 398))   # the minimised groups' icons' middles
GAMES_GROUP = (196, 132, 588, 350)      # the Games group, open
GAME_ICONS = [("Spellbrick", (240, 194)), ("Kaleidrop", (330, 194)), ("Hive Hustle", (420, 194)),
              ("Flipside Pinball", (510, 194))]
GAMES_MINIMISE = (588 - 5 - 28, 132 + 5 + 9)      # the Games group's minimise button's middle
SPELL = (150, 36, 530, 458)             # Spellbrick's window
FIELD = (155, 81, 525, 438)             # its playfield
GAME_MENU = (174, 70)                   # its menu bar's Game
EXIT_ITEM = (196, 134)                  # Game's Exit
BAT_Y = 412                             # the wizard's stone's top

# ---- The clip, in frames at FPS --------------------------------------------------------------------------------------
FPS = 30
CLICK = 4                    # frames a button is held down
OPEN_GROUP = (42, 52)        # the Games group opening out of its icon
LOAD = (84, 98)              # the hourglass, the hard disk's light flickering
OPEN_GAME = (98, 104)        # the game's window opening out of its icon
START = 118                  # the click that starts the game: the orb leaves the stone

# The orb: its middle where it leaves the stone and at each bounce, in straight flights at ORB_SPEED pixels a frame;
# up to a brick in the wall's bottom row (which breaks), down to the stone, whose catch is the brick's bounce mirrored.
# The pointer's path (and the stone, which follows it) meets it at each catch.
ORB_R, ORB_SPEED = 7, 10.0
BRICK = dict(x0=160, w=30, y0=136, h=14, rows=7)          # the wall: its left edge and top, a brick's size, its rows
_BOUNCES = [(340, BAT_Y - ORB_R), (380, 241), (420, BAT_Y - ORB_R), (318, 241), (216, BAT_Y - ORB_R), (272, 241),
            (328, BAT_Y - ORB_R), (415, 241)]


def _orb():
    out, f = [], 122.0
    for k, p in enumerate(_BOUNCES):
        if k:
            q = _BOUNCES[k - 1]
            f += ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5 / ORB_SPEED
        out.append((round(f), p))
    return out


ORB = _orb()
BRICKS = [(f, (x - BRICK["x0"]) // BRICK["w"], BRICK["rows"] - 1) for f, (x, y) in ORB if y < 300]
POTION = (ORB[3][0], ORB[3][1], 3.0)    # the green potion falling from the second brick: when, where, how fast
PAUSE = ORB[-1][0] + 2                  # the Game menu clicked, just after the last brick: the game waits
EXIT_CLICK = PAUSE + 16                 # Exit clicked
CLOSE = EXIT_CLICK + CLICK              # let go: the window goes
MINIMISE_CLICK = CLOSE + 22             # the Games group's minimise button
MINIMISE = (MINIMISE_CLICK + 2, MINIMISE_CLICK + 10)   # the group shrinking back to its icon
LENGTH = MINIMISE_CLICK + 40

REST = (470.0, 300.0)
GAIN = 9.0                               # the pointer's pixels for a millimetre of the mouse


def _path():
    games, spell = GROUP_ICONS["Games"], GAME_ICONS[0][1]
    catches = [(f, (x, BAT_Y)) for f, (x, y) in ORB if y > 300]
    return P.Path([(0, REST, True), (10, REST, True), (34, (games[0], games[1] - 2), True),
                   (44, (games[0], games[1] - 2), True), (76, (spell[0], spell[1] - 2), True),
                   (96, (spell[0], spell[1] - 2), True), (116, catches[0][1], True),
                   (catches[0][0], catches[0][1], True)]
                  + [(f, p, False) for f, p in catches[1:]]
                  + [(PAUSE - 2, GAME_MENU, True), (PAUSE + 4, GAME_MENU, True), (EXIT_CLICK - 2, EXIT_ITEM, True),
                     (EXIT_CLICK + 4, EXIT_ITEM, True), (MINIMISE_CLICK - 2, GAMES_MINIMISE, True),
                     (MINIMISE_CLICK + 6, GAMES_MINIMISE, True), (MINIMISE_CLICK + 30, REST, True),
                     (LENGTH, REST, True)])


POINTER = _path()
CLICKS = [(f, f + CLICK) for f in (36, 40, 78, 82, START, PAUSE, EXIT_CLICK, MINIMISE_CLICK)]


def mouse_offset(f):
    return P.mouse_offset(POINTER.at(f), REST, GAIN, MOUSE["turn"])


LIGHTS = dict(hdd_light=[(LOAD[0] + 2, LOAD[1], "flicker")])


def lit(name, f):
    for f0, f1, mode in LIGHTS[name]:
        if f0 <= f < f1:
            return mode == "on" or (f // 2) % 5 not in (1, 3)
    return False
