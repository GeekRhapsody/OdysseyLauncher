"""The Desktop Apps card's measurements, shared by desktop_print.py (its printing), desktop_screens.py (its screen),
desktop_video.py (the video) and desktop.py (which builds it). Plain Python: Blender's Python imports it too.

Desktop Apps is the shortcuts on the user's desktop, so it has no hardware of its own: the card is an unbranded aluminium
laptop, open, a made-up desktop of shortcuts on its screen. A laptop rather than a tower, so it isn't Windows' card.

The laptop's sizes are a real one's, Huawei's MateBook 16s: 351 x 254.9 x 17.8 mm closed and a 16-inch 3:2 screen
(338.1 x 225.4 mm) from its published figures, the rest solved from two photographs' cameras (Notebookcheck's
three-quarter view, 1.9 pixels of 2,000 out at the median, and GSMArena's from above, 0.9 of 1,200), the ports along the
sides from GSMArena's two close-ups, scaled by the sockets' standard sizes. Its name, stickers and badges are left out.

Millimetres: x from the middle (left to right), y back from the deck's front edge, z up from the base's underside. The
lid has its own frame: its hinge's axis at the origin, upright, its screen facing -y.

One atlas (ATLAS square, REGIONS, a region (x, y, width, height) in pixels): `keys`, the keyboard's well from above, and
`deck`, the whole deck from above; and swatches. The glass's still (`desktop_screen.png`) is the video's first frame.
"""

from pointer_path import Path

# ---- The card --------------------------------------------------------------------------------------------------------
TILT_YAW = 14.0      # degrees about the vertical: the left side, with the most ports, comes towards the viewer
TILT_PITCH = 25.0    # degrees about the horizontal: the top tips up, so the lid stands square to the viewer
OPEN = 111.0         # the lid's angle from the deck (108.6 in the photograph)

# ---- The base --------------------------------------------------------------------------------------------------------
WIDTH, DEPTH, TOP = 351.0, 251.7, 12.6
CORNER = 7.0
BAND = (5.2, 8.6)                  # the upright side's height under the deck, at the front and at the back
TUCK = 12.0                        # how far the underside is in from the sides, the case sloping in to it
NOTCH = dict(half=43.0, slope=2.5, depth=2.3)                 # the finger's notch in the front edge, under the lid
FEET = dict(x=(-150.0, 150.0), y=(26.0, 222.0), size=(34.0, 7.0), height=1.4)
WELL = dict(x=(-140.2, 140.2), y=(116.0, 225.8), corner=4.0, depth=2.2)
PAD = dict(half=69.9, y=(14.5, 104.3), corner=3.0, gap=0.05, depth=1.6, press=0.6)
GRILLE = dict(x=(147.4, 167.9), y=(119.1, 223.1), pitch=1.6, hole=0.45)
POWER = dict(at=(157.3, 234.8), r=8.0)
# The sockets, by their middles back from the front edge: (kind, y).
PORTS = dict(left=[("usb_c", 227.5), ("usb_c", 209.5), ("hdmi", 189.0), ("jack", 172.5)],
             right=[("usb_a", 206.0), ("usb_a", 185.5)])
PORT_DROP = 4.7                    # their middles under the deck

# ---- The keyboard: the photographed one's, a UK layout -----------------------------------------------------------------
KEY = dict(corner=1.7, inset=0.45, thick=1.0, lift=1.3, press=1.2)  # lift: the gap under a key at rest
ROWS = [(213.3, 222.7), (194.4, 211.5), (175.4, 192.7), (156.5, 173.7), (137.5, 154.6), (118.5, 135.6)]
EDGE = 137.6                       # the rows' ends, either side of the middle
PITCH, CAP = 19.02, 17.2


def _run(names, x, pitch=PITCH, width=CAP):
    return [(name, x + k * pitch, x + k * pitch + width) for k, name in enumerate(names)]


def _keys():
    """Every key: (name, x0, x1, row)."""
    rows = [
        _run(["esc", "f1", "f2", "f3", "f4", "f5", "f6", "assist", "f7", "f8", "f9", "f10", "f11", "f12", "del"], -EDGE,
             18.49, 16.35),
        [("grave", -EDGE, -124.6)] + _run("1234567890-=", -122.9) + [("backspace", 105.2, EDGE)],
        [("tab", -EDGE, -114.8)] + _run("qwertyuiop[]", -113.3) + [("enter", 114.8, EDGE)],
        [("caps", -EDGE, -109.4)] + _run("asdfghjkl;'#", -107.5),
        [("lshift", -EDGE, -119.2)] + _run("\\zxcvbnm,./", -117.3) + [("rshift", 91.7, EDGE)],
        [("lctrl", -EDGE, -119.2), ("fn", -117.3, -100.2), ("super", -98.3, -81.3), ("lalt", -79.4, -62.1),
         ("space", -60.2, 40.8), ("altgr", 42.5, 59.6), ("rctrl", 61.5, 80.2), ("left", 82.1, 99.4),
         ("up", 101.3, 118.5), ("right", 120.4, EDGE)],
    ]
    return [(name, x0, x1, row) for row, keys in enumerate(rows) for name, x0, x1 in keys]


KEYS = _keys()
ENTER_STEP = 120.4                 # Enter's lower part starts here, and reaches down over the row below
HALF = 0.25                        # half the gap between the up and down keys, which share one place
PRESSED = ("space", "up", "down", "right")                    # the keys the clip presses


def key_outlines():
    """Every key's outline from above, anticlockwise: {name: [(x, y), ...]}."""
    out = {}
    for name, x0, x1, row in KEYS:
        y0, y1 = ROWS[row]
        if name == "enter":
            low, step = ROWS[row + 1][0], ROWS[row][0]
            out[name] = [(ENTER_STEP, low), (x1, low), (x1, y1), (x0, y1), (x0, step), (ENTER_STEP, step)]
            continue
        if name == "up":
            middle = (y0 + y1) / 2
            out["down"] = [(x0, y0), (x1, y0), (x1, middle - HALF), (x0, middle - HALF)]
            y0 = middle + HALF
        out[name] = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return out


# ---- The lid, in its own frame ---------------------------------------------------------------------------------------
HINGE = dict(at=(250.5, TOP - 3.2), r=7.8, half=141.5, gap=0.7)   # its axis (y, z) on the base; the bar round it
LID = dict(width=349.8, z=(-2.5, 247.7), y=(3.84, 8.44), corner=6.0)
SCREEN_MM = (338.1, 225.4)
SCREEN_Z = 13.5                    # the lit area's lower edge
CAMERA = dict(z=243.3, r=1.7)      # the webcam in the bezel over it

# ---- The prints ------------------------------------------------------------------------------------------------------
ATLAS = 1024
KEYS_MM = (-141.0, 141.0, 115.0, 226.8)                       # what the `keys` region covers: x0, x1, y0, y1
DECK_MM = (-WIDTH / 2, WIDTH / 2, 0.0, DEPTH)
REGIONS = dict(keys=(0, 0, 1024, 406), deck=(0, 414, 720, 516))
SWATCHES = dict(side="#7D7E7D", edge="#929392", under="#4A4B4B", hinge="#6C6D6C", lid="#898A89", rim="#3F4042",
                bezel="#050506", lens="#1C2127", socket="#0C0D0F", tongue="#3A3C40", rubber="#1B1C1E")
SWATCH_AT = {name: (744 + 40 * (k % 7), 434 + 40 * (k // 7)) for k, name in enumerate(SWATCHES)}

# ---- The screen, in its own units (y down) ---------------------------------------------------------------------------
SCREEN = (1200, 800)
VIDEO_PX = (816, 544)              # the video's frames and the still: 3:2, even sides for H.264
ICON = 168.0                       # a shortcut's picture's side: larger than life, to read in the grid
SHORTCUTS = [("game", "Odyssey", (124.0, 112.0)), ("notes", "Notes", (124.0, 352.0)), ("music", "Music", (124.0, 592.0)),
             ("photos", "Photos", (338.0, 112.0)), ("folder", "Projects", (338.0, 352.0)),
             ("browser", "Browser", (338.0, 592.0))]
WINDOW = (262.0, 34.0, 1176.0, 690.0)                         # the game's window: x0, y0, x1, y1
BAR = 46.0                                                    # its title bar's height
CLOSE = (1146.0, 57.0)                                        # its close button's middle

# ---- The focused clip, in frames at FPS ------------------------------------------------------------------------------
FPS = 30
LENGTH = 330                       # 11 s
CLICK = 3                          # frames the touchpad is held down
POINT_GAME = (14, 40)              # the pointer glides to the game's shortcut
DOUBLE = (44, 50)                  # and double-clicks it
OPENS = (55, 67)                   # the window grows out of the shortcut
TITLE = (62, 108)                  # the title screen, until the space bar starts the game
START = 102                        # the space bar pressed
PLAY = (108, 262)                  # the game is played
SHOTS = (124, 136, 156, 168, 188, 200, 226, 238)              # the space bar's shots
STEER = dict(up=[(112, 130), (176, 194)], down=[(142, 166), (206, 230)], right=[(116, 128), (214, 224)])
POINT_CLOSE = (240, 262)           # the pointer to the window's close button
SHUT = 266                         # clicked
CLOSES = (269, 280)                # the window shrinks back into the shortcut
CLICKS = DOUBLE + (SHUT,)
KEY_PRESSES = dict(STEER, space=[(START, START + 4)] + [(f, f + 4) for f in SHOTS])
REST = (742.0, 520.0)              # the pointer's tip at rest, on the wallpaper
POINTER = Path([(0, REST, True), (POINT_GAME[0], REST, True), (POINT_GAME[1], (132.0, 118.0), True),
                (POINT_CLOSE[0], (132.0, 118.0), True), (POINT_CLOSE[1], CLOSE, True), (CLOSES[1], CLOSE, True),
                (LENGTH - 14, REST, True), (LENGTH, REST, True)])
