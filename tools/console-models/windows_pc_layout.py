"""The Windows card's measurements, shared by windows_pc_atlas.py (which draws its printing and its screen's still),
windows_pc_print.py (the screens), windows_pc_video.py (which draws the video) and windows_pc.py (which builds it, with
windows_pc_tower.py). Plain Python: Blender's Python imports it too.

Windows has no hardware of its own: its card is a gaming PC of the 2020s, unbranded, its parts' sizes and shapes read off
photographs of real ones. Millimetres: x from the monitor's middle (left to right), y back from the monitor's panel's
front, z up from the desk.

- The tower (TOWER): Corsair's iCUE 4000X, 453 x 230 x 466 mm, a mid-tower with a glass side and a glass front, from
  the maker's straight-on photographs of its side and its front, ruled in millimetres (its logo, its name and the
  triangles of its vents left out). In its own frame: x across from its left side (the glass one) to its right, y back
  from its front, z up from the desk. Inside, from the same photographs and Tom's Hardware's of a PC built in it: the
  motherboard (ATX, 305 x 244 mm) on the tray, the cooler's pump on its processor and its radiator under the top, four
  sticks of memory, the graphics card (about 260 mm long in the photograph, 270 here), the cables' bar and the fans'
  bracket, the power supply's shroud along the floor and a fan in the back. One thing moved: the front fans stand right behind the glass,
  as in other cases like it (the 4000X's are 40 mm back, and its front hides a third of each from the side).
- The monitor (MONITOR): Dell's S2721DGF, a 27-inch 16:9 one: 611.6 x 363.6 mm, its lit area 596.7 x 335.7, 393.9 to
  523.9 mm tall on its stand, 200.3 deep; its base and its neck from photographs. The glass is the `video` material.
- The keyboard (KEYBOARD): Logitech's G Pro, a tenkeyless one, 361 x 153 x 34 mm, its keys' places from the photograph
  from above; KEYS has every key in units of U from its left edge, in rows from the front (5, the space bar's) to the
  back (0, the function keys').
- The mouse (MOUSE): Logitech's G Pro Wireless, 125 x 63.5 x 40 mm: MOUSE_SHAPE is its outline from above and its profile,
  traced from the photographs.

The prints: `windows_case.png` (CASE_ATLAS square, CASE_REGIONS: the tower's faces and its parts, and the glass panes,
whose alpha is how much of what's behind them they hide; everywhere else it's opaque) and `windows_desk.png` (DESK_ATLAS
square, DESK_REGIONS: the keyboard and the mouse from above, the monitor's back), each with swatches; the glass's still is
`windows_screen.png` (VIDEO_PX): the desktop, the video's first and last frame. A region is (x, y, width, height) in
pixels.

The screen is laid out in its own units, SCREEN across the glass (1280 x 720). The pointer (POINTER, a
pointer_path.Path) is the mouse's: the mouse moves on the desk as the pointer moves on the screen, GAIN units a
millimetre, and dips under the finger as it's clicked. The `focused` clip's timing, in frames at FPS, is here so that
the video (windows_pc_video.py) follows the clip (windows_pc.py) frame for frame.
"""

from pointer_path import Path

# ---- The set on the card ---------------------------------------------------------------------------------------------
TILT_YAW = -18.0     # degrees about the vertical: the screen turns a little to the left, the tower's glass side with it
TILT_PITCH = 19.0    # degrees about the horizontal: the top tips up towards the viewer

# ---- The tower -------------------------------------------------------------------------------------------------------
TOWER = dict(width=230.0, depth=453.0, height=466.0, at=(140.0, 478.0), turn=71.0)
FRONT = 26.0                       # the front part's depth: the rails, the glass and the skirt before the chassis
FLOOR, ROOF = 30.0, 460.0          # the chassis's bottom and top; the lid over it, the feet under it
SIDE_OPENING = dict(y=(46.0, 433.0), z=(49.0, 442.0))        # the chassis's left side, behind the glass
SIDE_PANE = dict(x=(0.0, 4.0), y=(27.0, 448.0), z=(32.0, 459.0), band=(20.0, 15.0, 17.0, 17.0))  # band: rear, front, top, foot
FRONT_PANE = dict(x=(25.0, 205.0), y=(3.0, 7.0), z=(27.0, 459.0), band=(3.0, 3.0, 3.0, 3.0))
RAIL = [(0.0, 0.0), (5.0, 0.0), (21.0, 22.0), (21.0, FRONT), (0.0, FRONT)]   # the left rail from above, (x, y)
SKIRT = [(0.0, 0.0), (22.0, 0.0), (48.0, 16.0), (182.0, 16.0), (208.0, 0.0), (230.0, 0.0), (230.0, 27.0), (0.0, 27.0)]
SKIRT_DEPTH = 41.0
REAR_FOOT = dict(x=36.0, y=(417.0, 453.0))                   # their width, and where they stand
FAN = dict(size=120.0, depth=25.0, hole=58.5, rotor=57.5, hub=16.0, blades=7)   # a 120 mm fan and its rotor's radius
FRONT_FANS = [117.0, 235.0, 353.0]                           # the front fans' middles (z), at the glass's middle
FRONT_FAN_Y = 12.0                                           # their faces, back from the front
REAR_FAN = dict(x=112.0, z=355.0)                            # the fan in the back wall
TRAY = 205.0                                                 # the motherboard's tray (x)
BOARD = dict(x=197.0, y=(167.0, 411.0), z=(138.0, 442.0))    # the motherboard's face
SHROUD = dict(x=(8.0, 226.0), y=(40.0, 449.0), z=(34.0, 127.0))                  # the power supply's shroud
GPU = dict(x=(70.0, 190.0), y=(163.0, 433.0), z=(206.0, 258.0))                  # its long side to the glass
PUMP = dict(x=(142.0, 197.0), y=283.0, z=347.0, size=62.0)   # the cooler's pump on the processor
RADIATOR = dict(x=(70.0, 190.0), y=(100.0, 385.0), z=(405.0, 458.0))             # with its fans under it
RAM = dict(x=(151.0, 197.0), y=(191.0, 228.0), z=(282.0, 415.0), thick=7.0, sticks=4)
SINKS = [dict(x=(160.0, 197.0), y=(368.0, 409.0), z=(300.0, 432.0)),             # the board's metal: over its ports,
         dict(x=(172.0, 197.0), y=(240.0, 352.0), z=(404.0, 432.0)),             # over the processor,
         dict(x=(188.0, 197.0), y=(180.0, 262.0), z=(150.0, 200.0))]             # on the chipset
BARS = [dict(x=(150.0, 205.0), y=(128.0, 160.0), z=(127.0, 432.0)),              # over the cables
        dict(x=(120.0, 205.0), y=(68.0, 108.0), z=(127.0, 425.0))]               # the front fans' bracket
FAN_TURNS = dict(front=9, rear=9)                            # whole turns each fan makes in the clip, so it loops

# ---- The monitor -----------------------------------------------------------------------------------------------------
MONITOR = dict(width=611.6, height=363.6, edge=11.0, bottom=30.3, bezel=7.5, chin=20.4, corner=4.0,
               housing=(430.0, 250.0, 46.0), neck=(73.0, 26.0), neck_y=74.0, base=(258.0, 200.0, 15.0), base_y=62.0,
               base_corner=(52.0, 46.0))
SCREEN_MM = (596.6, 335.7)

# ---- The keyboard ----------------------------------------------------------------------------------------------------
U = 19.05
# at: its middle (x) and its front edge (y)
KEYBOARD = dict(at=(-76.0, -204.0), width=361.0, depth=153.0, front=17.0, back=23.0, margin=6.6,
                cap=dict(base=18.2, top=(13.0, 14.0), height=8.0, lift=2.6), press=2.4)
ROW_Y = {5: 5.8, 4: 5.8 + U, 3: 5.8 + 2 * U, 2: 5.8 + 3 * U, 1: 5.8 + 4 * U, 0: 5.8 + 5 * U + 4.8}   # front edges

def _row(row, x, keys):
    """A row's keys: (name, x, row, width, legend, rows tall), each key's width in units, from x."""
    out = []
    for item in keys:
        if item is None:
            x += 0.25
            continue
        name, legend, w = item[0], item[1], item[2] if len(item) > 2 else 1.0
        tall = item[3] if len(item) > 3 else 1
        out.append((name, x, row, w, legend, tall))
        x += w
    return out


def _keys():
    k = []
    k += _row(0, 0.0, [("esc", "Esc")])
    k += _row(0, 2.0, [(f"f{i}", f"F{i}") for i in range(1, 5)])
    k += _row(0, 6.5, [(f"f{i}", f"F{i}") for i in range(5, 9)])
    k += _row(0, 11.0, [(f"f{i}", f"F{i}") for i in range(9, 13)])
    k += _row(0, 15.25, [("prtsc", "PrtSc"), ("scrlk", "ScrLk"), ("pause", "Pause")])
    k += _row(1, 0.0, [("grave", "~\n`")] + [(f"d{c}", f"{s}\n{c}") for c, s in zip("1234567890", "!@#$%^&*()")]
              + [("minus", "_\n-"), ("equals", "+\n="), ("backspace", "Backspace", 2.0)])
    k += _row(1, 15.25, [("ins", "Ins"), ("home", "Home"), ("pgup", "PgUp")])
    k += _row(2, 0.0, [("tab", "Tab", 1.5)] + [(c.lower(), c) for c in "QWERTYUIOP"]
              + [("lbracket", "{\n["), ("rbracket", "}\n]"), ("backslash", "|\n\\", 1.5)])
    k += _row(2, 15.25, [("del", "Del"), ("end", "End"), ("pgdn", "PgDn")])
    k += _row(3, 0.0, [("caps", "Caps Lock", 1.75)] + [(c.lower(), c) for c in "ASDFGHJKL"]
              + [("semicolon", ":\n;"), ("quote", "\"\n'"), ("enter", "Enter", 2.25)])
    k += _row(4, 0.0, [("lshift", "Shift", 2.25)] + [(c.lower(), c) for c in "ZXCVBNM"]
              + [("comma", "<\n,"), ("period", ">\n."), ("slash", "?\n/"), ("rshift", "Shift", 2.75)])
    k += _row(4, 16.25, [("up", "↑")])
    k += _row(5, 0.0, [("lctrl", "Ctrl", 1.25), ("lwin", "Win", 1.25), ("lalt", "Alt", 1.25), ("space", "", 6.25),
                       ("ralt", "Alt", 1.25), ("fn", "Fn", 1.25), ("menu", "Menu", 1.25), ("rctrl", "Ctrl", 1.25)])
    k += _row(5, 15.25, [("left", "←"), ("down", "↓"), ("right", "→")])
    return k


KEYS = _keys()
PRESSED = ("w", "a", "d", "e", "lshift", "esc")               # the keys the clip presses


def key_rect(x, row, w, tall=1):
    """A key's base on the plate, (x0, y0, x1, y1) in the keyboard's frame (x from its left edge, y back from its
    front): rows tall keys reach forward over the rows in front."""
    m, g = KEYBOARD["margin"], (U - KEYBOARD["cap"]["base"]) / 2
    y0 = ROW_Y[row + tall - 1] if tall > 1 else ROW_Y[row]
    return m + x * U + g, y0 + g, m + (x + w) * U - g, ROW_Y[row] + U - g


# ---- The mouse -------------------------------------------------------------------------------------------------------
MOUSE = dict(at=(236.0, -118.0), turn=-8.0, size=(63.5, 125.0, 40.0), split=56.0)   # w, length, h; its buttons' length
# Its shape: (from its front, half its width from above, its underside's height, its top's), the wheel left out.
MOUSE_SHAPE = [
    (0, 3.3, 13.5, 14.3), (0.8, 7.1, 12.3, 14.9), (2, 11.5, 11.6, 15.7), (4, 16.7, 8.2, 17.1), (6.5, 21.3, 5.4, 18.7),
    (10, 25.4, 1.1, 21.0), (14, 28.2, 0.5, 23.2), (19, 30.1, 0.5, 27.0), (25, 30.6, 0.5, 30.0), (32, 30.7, 0.5, 33.0),
    (40, 30.7, 0.5, 35.8), (48, 30.6, 0.5, 38.0), (56, 30.0, 0.5, 39.2), (64, 29.8, 0.5, 39.7), (72, 30.3, 0.5, 39.4),
    (80, 31.1, 0.5, 38.4), (88, 31.5, 0.5, 36.6), (95, 31.3, 0.5, 34.5), (101, 30.2, 0.5, 32.0), (107, 28.0, 0.5, 28.7),
    (112, 25.1, 0.5, 25.0), (116.5, 21.1, 0.5, 20.6), (120, 16.7, 0.5, 16.4), (122.5, 12.2, 3.9, 12.3), (124.2, 7.0, 5.3, 8.7),
    (125, 3.3, 5.9, 6.6)]
WHEEL = dict(y=23.0, z=23.0, r=11.0, width=8.0)              # back from its front

# ---- The prints ------------------------------------------------------------------------------------------------------
CASE_ATLAS = 1024
CASE_REGIONS = dict(
    glass_side=(0, 0, 240, 244),   # the side's pane from outside (a from the back, b down), with alpha
    glass_front=(248, 0, 124, 296),   # the front's pane from in front (a from the left, b down), with alpha
    top=(380, 0, 236, 464),        # the lid, its front edge at the bottom: the dust filter, the buttons and the ports
    board=(624, 0, 272, 340),      # the motherboard's face, seen through the glass side (a from the back, b down)
    pump=(904, 0, 112, 112),       # the cooler's pump's face
    ram=(904, 120, 24, 220),       # a memory stick's edge to the glass: its light, along it
    back=(0, 304, 232, 440),       # the back: the fan's grille, the ports, the slots, the power supply
    rotor=(380, 472, 240, 240),    # a fan's rotor from its front: its lit blades and its hub
    gpu=(628, 348, 388, 76),       # the graphics card's long side, facing the glass (a from the back)
    gpu_top=(628, 432, 388, 172),  # its backplate from above (a from the back, b from the glass side)
    frame=(628, 612, 160, 160),    # a fan's frame from its front, the light on it
)
CASE_SWATCHES = dict(steel="#53585B", edge="#6C7275", inside="#33383A", dark="#141617", shroud="#42474A",
                     pcb="#2A3235", metal="#6A6F72", bar="#474B4E", tube="#1A2325", lit="#8FD8FF")


def swatch_places(swatches, x0, y0):
    """Each swatch's block's middle, (x, y) pixels, in a row from (x0, y0)."""
    return {name: (x0 + 32 * k, y0) for k, name in enumerate(swatches)}


CASE_SWATCH_AT = swatch_places(CASE_SWATCHES, 16, 1004)
DESK_ATLAS = 1024
DESK_REGIONS = dict(
    keys=(0, 0, 1024, 434),        # the keyboard from above: the keys' tops and the light between them
    mouse=(0, 442, 200, 392),      # the mouse from above, its buttons forward
    mouse_side=(208, 700, 320, 104),   # its left side, its front at the left: the two buttons there
    back=(208, 442, 430, 250),     # the monitor's housing from behind
)
DESK_SWATCHES = dict(black="#43474A", bezel="#2B2F31", edge="#4E5356", stand="#5C6164", foot="#4F5356", keycap="#33373A",
                     board="#33373A", rubber="#17191A", wheel="#55595C")
DESK_SWATCH_AT = swatch_places(DESK_SWATCHES, 584, 790)

# ---- The screen ------------------------------------------------------------------------------------------------------
SCREEN = (1280, 720)               # the screen's units across the glass
VIDEO_PX = (800, 450)              # the video's frames and the still: 16:9, even sides for H.264

# ---- The focused clip, in frames at FPS ------------------------------------------------------------------------------
FPS = 30
LENGTH = 360                       # 12 s
CLICK = 3                          # frames a mouse button is held down
POINT_ICON = (16, 40)              # the pointer glides from its rest to the game's icon on the desktop
DOUBLE = (44, 50)                  # the icon double-clicked
LAUNCH = (54, 64)                  # the busy pointer while the game starts; at its end the screen goes black
SPLASH = (66, 96)                  # the developer's logo fades in and out
TITLE = (96, 148)                  # the title: its art comes up, the menu slides in; Continue clicked; it fades out
POINT_CONTINUE = (108, 124)        # the game's pointer to Continue
CLICK_CONTINUE = 130
LOADING = (148, 160)               # the loading screen
PLAY = (160, 294)                  # the game, run on W, sprinting on Shift, looked round with the mouse
RUN = (162, 290)                   # W held
SPRINT = (176, 226)                # Shift held
STRAFE = dict(a=(196, 208), d=(214, 222))   # A and D held: she steps aside
BEAST = (190, 292)                 # the beast: it prowls in, rears, takes two thrusts and falls
ATTACKS = (242, 258)               # clicks: a spear thrust each
TAKE = 272                         # E: the spoils taken
ESC = 294                          # Esc: the pause menu comes up over the game
POINT_QUIT = (304, 320)            # the pointer to Quit to Desktop
CLICK_QUIT = 324
QUIT = (328, 344)                  # the game fades out, the desktop fades in
CLICKS = (DOUBLE[0], DOUBLE[1], CLICK_CONTINUE) + ATTACKS + (CLICK_QUIT,)
KEY_PRESSES = dict(w=[RUN], lshift=[SPRINT], a=[STRAFE["a"]], d=[STRAFE["d"]], e=[(TAKE, TAKE + 4)],
                   esc=[(ESC, ESC + 4)])

# ---- The pointer and the mouse ---------------------------------------------------------------------------------------
GAIN = 16.0                        # the screen's units the pointer moves for each millimetre the mouse moves
REST = (690.0, 452.0)              # the pointer's tip at rest, on the wallpaper
ICON = (62.0, 180.0)               # on the game's desktop icon
CONTINUE = (178.0, 372.0)          # on the title's Continue
QUIT_AT = (642.0, 474.0)           # on the pause menu's Quit to Desktop
POINTER = Path([
    (0, REST, True), (POINT_ICON[0], REST, True), (POINT_ICON[1], ICON, True), (POINT_CONTINUE[0], ICON, True),
    (POINT_CONTINUE[1], CONTINUE, True), (CLICK_CONTINUE + 6, CONTINUE, True),
    (PLAY[0], (196.0, 368.0), False), (184, (262.0, 360.0), False), (206, (150.0, 374.0), False),
    (230, (232.0, 362.0), False), (252, (204.0, 368.0), False), (276, (238.0, 362.0), True),
    (ESC + 6, (238.0, 362.0), True), (POINT_QUIT[1], QUIT_AT, True), (CLICK_QUIT + 4, QUIT_AT, True),
    (QUIT[1] + 4, REST, True), (LENGTH, REST, True)])
LOOK = 0.9                         # the camera's turn, in the painting's pixels, for each unit the pointer moves


def pressed(name, f):
    """Whether key name is down at frame f."""
    return any(f0 <= f < f1 for f0, f1 in KEY_PRESSES.get(name, ()))
