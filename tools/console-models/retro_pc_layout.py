"""The retro PC cards' shared parts (DOS, Windows 3.x and Windows 9x), read by retro_pc_print.py (which draws a card's
printing and its screen's still), retro_pc_video.py (which draws its video) and retro_pc.py (which builds it), each
card's set described by its own layout (dos_layout.py, windows3x_layout.py, windows9x_layout.py). Plain Python:
Blender's Python imports it too.

Millimetres. Each part is described in its own frame (x across from its middle, left to right as its front is seen; y
back from its front; z up from the desk); the set's layout places it on the desk.

The keyboards (KEYBOARDS): the keys' layout is a PC's, 101 keys, or 104 with the Windows and menu keys (keys()); 19.05
mm a key (U). key_tops() gives each key's top as seen from above, where its legend is drawn. The mice (MICE) and their
pad. The media: a 3.5-inch floppy and a CD.

A set's MONITOR, its front's bottom middle at the origin (retro_pc_monitor.py builds it): `at` its place and `stand` how
high its front's foot is over that; `front` its shell (w, h, its corners' r, how far its bottom edge drops in the
middle, how deep it is, its edges' bevel); `opening` the screen's (its outer and inner outlines (w, h, r), how the inner
one's sides swell, its middle's z, its depth, the glass's bulge); `chin` the controls' strip under it; `controls`
(kind, x, z, w, h, y, how far they stand out); `leds` (x, z, r, colour, y); `icons` the controls' signs' places; `brand`
the badge's (x, z, w, h, name); `rear` the housing's sections (y, w, z0, z1, r); `ribs` its top's; `foot`.

A set's CASE: w, h and d, its feet, its bezel's depth; the places on its front are its own names.

The CRT's glass: each card's video is the whole glass (GLASS_PX), the raster (RASTER_PX, the screen's own pixels) in its
middle with the tube's unlit margin round it.
"""

import math

U = 19.05

# ---- The keyboards ---------------------------------------------------------------------------------------------------
# Each in its own frame: x from its middle, y back from its front's foot, z up. Its top slopes up from `front` high to
# `back` high; the plate the keys come through is sunk in it (PLATE: its front's and back's y and how deep it is there),
# cut open round each group of keys (WELLS). A place on the plate is (s, h): s up it from its front edge, h off it.
#
# "m": the IBM Model M (1391401 and its like), read off a photograph from straight above, whose key pitch is 19.05 mm:
# the case then comes out 492 x 209, the published 492 x 210; its section is off one of its end.
# "104": a slim 104-key board of the late 1990s, after Cherry's G83, its plate the case's own top (its size and section
# aren't measured).
KEYBOARDS = {
    "m": dict(width=492.0, depth=209.0, front=15.0, back=41.0, plate=((17.8, 1.0), (167.0, 4.0)), plate_w=457.6,
              row0=5.9, fkeys=118.7, badge=(-205.0, 178.5, 26.0, 18.6), lights=(142.7, 141.6, 78.0, 22.2),
              radius=2.4, windows=False),
    "104": dict(width=458.0, depth=168.0, front=13.0, back=33.0, plate=((14.0, 0.2), (156.0, 0.2)), plate_w=446.0,
                row0=5.0, fkeys=106.0, badge=(154.0, 142.0, 44.0, 8.0), lights=(146.0, 122.0, 70.0, 12.0),
                radius=2.0, windows=True),
}
KEYS_X0 = -23 * U / 2                 # the keys' left edge (the main block's)
KEY_GAP = 0.8                         # between two keys' feet
KEY_INSET = (2.9, 3.6, 1.7)           # a key's top inside its foot: at its sides, its front, its back
ROW_TOP = {1: 9.4, 2: 8.8, 3: 8.6, 4: 9.2, 5: 10.4, 6: 10.4}    # each row's tops off the plate (sculpted)
ROW_TILT = {1: -5.0, 2: -3.0, 3: 0.0, 4: 3.0, 5: 6.0, 6: 6.0}   # and how they lean, their backs up (degrees)
WELL_DEEP = 9.0                       # the wells' floors, under the plate
WELL_MARGIN = 1.7                     # the wells' edges round the keys
PRESS = 3.6                           # how far a key goes down


def slope_z(kb, y):
    """The height of a keyboard's top, before its plate is sunk in it, y back from its front."""
    return kb["front"] + (kb["back"] - kb["front"]) * y / kb["depth"]


def plate(kb):
    """The plate's front edge (y, z) and its slope in radians."""
    (y0, d0), (y1, d1) = kb["plate"]
    z0, z1 = slope_z(kb, y0) - d0, slope_z(kb, y1) - d1
    return (y0, z0), math.atan2(z1 - z0, y1 - y0)


def deck(kb, s, h):
    """The keyboard's (y, z) of the point s up the plate from its front edge and h off it."""
    (y0, z0), slope = plate(kb)
    c, k = math.cos(slope), math.sin(slope)
    return y0 + s * c - h * k, z0 + s * k + h * c


def row_s(kb, row):
    """A row's front edge up the plate: the five rows from the front, then the function keys behind their gap."""
    return kb["row0"] + (kb["fkeys"] if row == 6 else (row - 1) * U)


def _row(row, x, keys):
    out = []
    for key in keys:
        name, w = key[0], key[1]
        if name is not None:
            out.append(dict(name=name, row=row, x=x, w=w, legend=key[2], colour=key[3] if len(key) > 3 else "key",
                            tall=key[4] if len(key) > 4 else 1))
        x += w
    return out


def keys(windows=False):
    """Every key: dict(name, row, x (its left edge, in keys from KEYS_X0), w (in keys), legend (its lines, top first,
    split by line breaks), colour ("key" or "mod"), tall (rows it spans towards the front)). windows: the 104-key
    layout's bottom row, with the Windows and menu keys."""
    digits = [("d1", "!\n1"), ("d2", "@\n2"), ("d3", "#\n3"), ("d4", "$\n4"), ("d5", "%\n5"), ("d6", "^\n6"),
              ("d7", "&\n7"), ("d8", "*\n8"), ("d9", "(\n9"), ("d0", ")\n0")]
    out = _row(6, 0.0, [("esc", 1, "Esc", "mod"), (None, 1)] + [(f"f{k}", 1, f"F{k}", "mod") for k in range(1, 5)]
               + [(None, 0.5)] + [(f"f{k}", 1, f"F{k}", "mod") for k in range(5, 9)] + [(None, 0.5)]
               + [(f"f{k}", 1, f"F{k}", "mod") for k in range(9, 13)])
    out += _row(5, 0.0, [("grave", 1, "~\n`")] + [(n, 1, l) for n, l in digits]
                + [("minus", 1, "_\n-"), ("equals", 1, "+\n="), ("backspace", 2, "←", "mod")])
    out += _row(4, 0.0, [("tab", 1.5, "Tab", "mod")] + [(c.lower(), 1, c) for c in "QWERTYUIOP"]
                + [("lbracket", 1, "{\n["), ("rbracket", 1, "}\n]"), ("backslash", 1.5, "|\n\\")])
    out += _row(3, 0.0, [("caps", 1.75, "Caps\nLock", "mod")] + [(c.lower(), 1, c) for c in "ASDFGHJKL"]
                + [("semicolon", 1, ":\n;"), ("quote", 1, "\"\n'"), ("enter", 2.25, "Enter", "mod")])
    out += _row(2, 0.0, [("lshift", 2.25, "Shift", "mod")] + [(c.lower(), 1, c) for c in "ZXCVBNM"]
                + [("comma", 1, "<\n,"), ("period", 1, ">\n."), ("slash", 1, "?\n/"), ("rshift", 2.75, "Shift", "mod")])
    if windows:
        bottom = [("lctrl", 1.25, "Ctrl", "mod"), ("lwin", 1.25, "WIN", "mod"), ("lalt", 1.25, "Alt", "mod"),
                  ("space", 6.25, ""), ("ralt", 1.25, "Alt", "mod"), ("rwin", 1.25, "WIN", "mod"),
                  ("menu", 1.25, "MENU", "mod"), ("rctrl", 1.25, "Ctrl", "mod")]
    else:
        bottom = [("lctrl", 1.5, "Ctrl", "mod"), (None, 1), ("lalt", 1.5, "Alt", "mod"), ("space", 7, ""),
                  ("ralt", 1.5, "Alt", "mod"), (None, 1), ("rctrl", 1.5, "Ctrl", "mod")]
    out += _row(1, 0.0, bottom)
    edit = 15.5                                                          # the editing keys and arrows
    out += _row(6, edit, [("prtsc", 1, "Print\nScrn", "mod"), ("scrlk", 1, "Scroll\nLock", "mod"),
                          ("pause", 1, "Pause", "mod")])
    out += _row(5, edit, [("insert", 1, "Insert", "mod"), ("home", 1, "Home", "mod"), ("pgup", 1, "Page\nUp", "mod")])
    out += _row(4, edit, [("delete", 1, "Delete", "mod"), ("end", 1, "End", "mod"), ("pgdn", 1, "Page\nDown", "mod")])
    out += _row(2, edit, [(None, 1), ("up", 1, "↑", "mod")])
    out += _row(1, edit, [("left", 1, "←", "mod"), ("down", 1, "↓", "mod"), ("right", 1, "→", "mod")])
    pad = 19.0                                                           # the keypad
    out += _row(5, pad, [("numlock", 1, "Num\nLock", "mod"), ("kp_div", 1, "/", "mod"), ("kp_mul", 1, "*", "mod"),
                         ("kp_minus", 1, "-", "mod")])
    out += _row(4, pad, [("kp7", 1, "7\nHome"), ("kp8", 1, "8\n↑"), ("kp9", 1, "9\nPgUp"),
                         ("kp_plus", 1, "+", "mod", 2)])
    out += _row(3, pad, [("kp4", 1, "4\n←"), ("kp5", 1, "5"), ("kp6", 1, "6\n→")])
    out += _row(2, pad, [("kp1", 1, "1\nEnd"), ("kp2", 1, "2\n↓"), ("kp3", 1, "3\nPgDn"),
                         ("kp_enter", 1, "Enter", "mod", 2)])
    out += _row(1, pad, [("kp0", 2, "0\nIns"), ("kp_dot", 1, ".\nDel")])
    return out


def key_base(kb, key):
    """A key's foot on the plate: (x0, s0, x1, s1), its gap taken off; a tall key reaches the rows in front."""
    x0 = KEYS_X0 + key["x"] * U + KEY_GAP / 2
    x1 = KEYS_X0 + (key["x"] + key["w"]) * U - KEY_GAP / 2
    s0 = row_s(kb, key["row"] - key["tall"] + 1) + KEY_GAP / 2
    return x0, s0, x1, row_s(kb, key["row"]) + U - KEY_GAP / 2


def key_top(kb, key):
    """A key's top over the plate: (x0, s0, x1, s1, h)."""
    x0, s0, x1, s1 = key_base(kb, key)
    side, front, back = KEY_INSET
    return x0 + side, s0 + front, x1 - side, s1 - back, ROW_TOP[key["row"]]


def key_tops(kb):
    """Each key's top as seen from above, where its legend is printed: {name: (x0, y0, x1, y1)} in the keyboard's
    frame."""
    out = {}
    for key in keys(kb["windows"]):
        x0, s0, x1, s1, h = key_top(kb, key)
        out[key["name"]] = (x0, deck(kb, s0, h)[0], x1, deck(kb, s1, h)[0])
    return out


# The groups of keys with an opening each, by the keys at their corners: its left one, its right one.
_GROUPS = [("esc", "esc"), ("f1", "f4"), ("f5", "f8"), ("f9", "f12"), ("prtsc", "pause"), ("grave", "rshift"),
           ("insert", "pgdn"), ("up", "up"), ("left", "right"), ("numlock", "kp_enter")]


def wells(kb):
    """The plate's openings, (x0, s0, x1, s1) each: a group of keys and a margin round it. The bottom row's gaps, either
    side of the space bar on a keyboard with no Windows keys, stay plate."""
    base = {key["name"]: key_base(kb, key) for key in keys(kb["windows"])}
    m = WELL_MARGIN
    out = []
    for a, b in _GROUPS:
        p, q = base[a], base[b]
        out.append((min(p[0], q[0]) - m, min(p[1], q[1]) - m, max(p[2], q[2]) + m, max(p[3], q[3]) + m))
    row = [base[n] for n in ("lctrl", "rctrl")]
    spans = [(row[0], row[1])] if kb["windows"] else [(row[0], row[0]), (base["lalt"], base["ralt"]), (row[1], row[1])]
    out += [(p[0] - m, p[1] - m, q[2] + m, p[3] + 2 * m) for p, q in spans]
    return out


LIGHTS = [("num", "Num\nLock"), ("caps", "Caps\nLock"), ("scroll", "Scroll\nLock")]

# ---- The mice and their pad ------------------------------------------------------------------------------------------
# outline: (y back from the front, left, right), traced from photographs from above; split: the seam behind the buttons,
# back from the front, `bow` further back in its middle; between: the seam between them, across; mark: the badge
# (y0, y1, x0, x1 from the mouse's middle); wheel: (radius, width, back from the front, how far it stands out).
#
# "serial": Microsoft's Serial Mouse 2.0A of the early 1990s, its left side hollowed for the thumb. "wheel": Logitech's
# S96 of about 2000.
MICE = {
    "serial": dict(length=112.0, height=34.0, split=23.6, bow=0.0, between=8.7, mark=(24.0, 32.0, -20.0, 2.0),
                   outline=[(1.0, 5.9, 20.8), (3.0, -19.5, 27.4), (6.7, -22.2, 30.4), (12.9, -23.0, 31.6),
                          (22.7, -23.5, 32.9), (30.2, -23.7, 33.4), (37.6, -24.2, 33.6), (45.0, -25.7, 33.6),
                          (52.4, -27.9, 33.4), (59.8, -30.4, 33.1), (67.2, -32.6, 32.6), (74.7, -33.6, 31.9),
                          (82.1, -33.4, 30.7), (89.5, -31.6, 28.2), (96.9, -27.7, 24.0), (103.1, -22.5, 18.8),
                          (108.0, -15.1, 12.1), (111.2, -6.4, 5.2)]),
    "wheel": dict(length=119.0, height=38.0, split=31.0, bow=3.0, between=0.0, mark=(-2.0, 16.0, -12.0, 12.0),
                  wheel=(10.0, 7.0, 18.0, 2.6),
                  outline=[(1.2, -10.0, 10.0), (3.6, -17.0, 17.0), (7.1, -21.5, 21.5), (11.9, -25.5, 25.5),
                          (17.8, -28.4, 28.4), (23.8, -30.5, 30.5), (35.7, -32.6, 32.6), (47.6, -33.8, 33.8),
                          (59.5, -34.0, 34.0), (71.4, -33.5, 33.5), (83.3, -31.3, 31.3), (92.8, -28.2, 28.2),
                          (101.1, -24.2, 24.2), (107.1, -20.2, 20.2), (111.9, -16.0, 16.0), (115.4, -11.2, 11.2),
                          (117.8, -6.5, 6.5)]),
}
PAD = dict(size=(200.0, 172.0), thickness=3.0, radius=9.0)


def mouse_outline(spec):
    """A mouse from above, its middle at the origin, its front (the buttons, the cord) towards +y: anticlockwise."""
    half = spec["length"] / 2
    left = [(a, half - y) for y, a, _b in spec["outline"]]
    right = [(b, half - y) for y, _a, b in spec["outline"]]
    foot = [(0.0, -half)]
    return left + foot + right[::-1]


# ---- The media -------------------------------------------------------------------------------------------------------
FLOPPY = dict(size=(90.0, 94.0), thickness=3.3)         # a 3.5-inch floppy: across, along (its shutter's end first)
CD = dict(radius=60.0, hole=7.5, thickness=1.2)

# ---- The CRT's glass and its video -----------------------------------------------------------------------------------
GLASS_PX = (720, 540)                 # the video's frames and the still: the whole glass, even sides for H.264
RASTER_PX = (640, 480)                # the lit raster, a 4:3 VGA screen's own pixels
RASTER_AT = (40, 30)                  # its top left in the glass

LABEL = (96.0, 61.0)                  # the label on a monitor's back
MONITOR_FOOT = 40.0                   # what a monitor's printed region holds under its front: its controls' strip

# ---- The atlases' swatches -------------------------------------------------------------------------------------------
ATLAS = 1024                          # each texture is drawn at most 1024 pixels (docs/THEMING.md section 7)
SWATCH_Y = ATLAS - 40                 # the swatches' row at the atlases' foot


def swatches(names):
    """Each colour's swatch in an atlas: its 24-pixel block's middle, (x, y)."""
    return {name: (16 + 32 * k, SWATCH_Y + 16) for k, name in enumerate(names)}


# ---- The clips' easing, in plain Python (the layouts' poses and the videos use it) -----------------------------------

def phase(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ease_in(t):
    return t * t


def ease_out(t):
    return 1 - (1 - t) ** 2


def back_out(t, s=2.2):
    """Overshoots, then settles at 1."""
    t -= 1
    return 1 + t * t * ((s + 1) * t + s)


def pressed(f, presses):
    """How far down a key or button is at frame f (0 to 1), for its presses [(down, up)]: down in two frames, held, up
    in three."""
    return max((smooth(phase(f, a, a + 2)) * (1 - smooth(phase(f, b, b + 3))) for a, b in presses), default=0.0)
