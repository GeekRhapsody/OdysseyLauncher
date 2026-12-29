"""The MSX2 card's measurements, shared by msx2_print.py and msx2_screens.py (which draw it), msx2_computer.py and msx2.py (which
build it) and msx2_video.py. Plain Python: Blender's Python imports it too.

The machine is a Philips NMS 8250 (1986): a desktop unit with its 3.5-inch drive in its front, and its keyboard on a lead. Its
measurements come from five photographs whose cameras were solved together (msx.org's wiki: the set from above, the unit from in
front, the keyboard from above, twice, and an NMS 8255, the same case with a second drive, under its keyboard; Home Computer
Museum's of the unit from in front), scaled by the keys' 19.05 mm pitch; the disk standing out of the drive then measures 90.5 mm
in the flattened front, and a real one is 90. The two cartridge slots in the unit's right side are read off a photograph of that
side, the sockets off one of its back (both msx.org's).

The monitor is the VS 0080, Philips's own for its MSX computers, as msx_layout.py has it; generation-msx.nl's photograph
shows one standing on an NMS 8250, and Philips's own box has the set drawn that way.

Millimetres: x from the middle, y back from the unit's front, z up from the table. The keyboard has a frame of its own: x across, s
up its slope from a line in front of it, h off the plane through its silver edges; on_table() gives a point's place on the table.
"""

import math

# ---- The unit --------------------------------------------------------------------------------------------------------

HALF, TALL, DEEP = 188.0, 75.0, 337.0           # its case: half its width, its height, its depth
FEET = 6.0                                      # what it stands on
JOINT = 27.0                                    # where its front moulding meets its cover
PANEL = dict(x=(-73.5, 134.5), z=(30.5, 66.0), deep=1.6)            # the black panel: a blank cover, and the drive from SPLIT on
SPLIT = 30.5
STRIP = dict(x=(-173.5, 172.5), z=(14.6, 27.4), deep=2.2)           # the black strip under it, its ends round
SEAM = (20.0, 22.2)                             # the groove from the strip's ends to the case's edges
SLOT = dict(x=(37.0, 131.0), z=(53.6, 57.8))    # the drive's slot, and the finger's hollows over and under it
HOLLOW = dict(x=(57.0, 107.0), z=(47.0, 63.6), deep=5.0)
EJECT = dict(x=(62.4, 102.0), z=(41.2, 45.2), out=1.4, rim=1.0)
DRIVE_LIGHT = dict(x=(121.4, 126.0), z=(42.0, 44.2))
POWER = dict(x=(-170.0, -150.6), z=(18.4, 23.8), out=1.6)           # the power switch, a push button
RESET = dict(x=(148.6, 168.4), z=(18.8, 23.6), out=0.8)
POWER_LIGHT = dict(x=(-144.6, -140.4), z=(20.2, 21.9))
CARTRIDGES = dict(y=(99.0, 227.0), z=((31.4, 61.4), (2.6, 30.4)))   # the two slots' doors in the right side
VENTS = dict(x=(-170.0, -134.5, -100.0, -47.0, -12.4, 21.6, 75.4, 110.4, 145.6), y=(99.5, 124.4, 149.4, 174.6), slots=6, pitch=4.7,
             wide=1.9, long=17.0)

# ---- The keyboard ----------------------------------------------------------------------------------------------------

SLOPE = 0.139                                   # its slope, in radians
LINE = 20.0                                     # the height of the plane's front line (s = 0)
KB_HALF, DECK_HALF = 205.0, 202.6               # half its width at its silver parts, and at the black deck
FRONT = dict(s=10.0, flat=134.0, side=17.0, corner=10.0, lip=(-3.3, -14.2))     # its front edge: straight in the middle, slanting back
#                                                 towards its ends; its lip's top and foot, off the plane
REST, PLATE = 43.0, (169.0, 187.0)              # the palm rest's back edge, and the name's strip along the back, level
SUNK = 3.2                                      # how far the black deck lies under the plane
KEY_TOP = 5.0                                   # the keys' tops, off the plane

U = 19.05
MAIN, ROW = -189.9, 49.0                        # the main block's left edge and its lowest row's front edge
PAD = 112.3                                     # the number pad's left edge
INSET = dict(foot=0.45, side=3.0, front=4.6, back=2.4)              # a key's foot in its place; its top in its foot
SPACE_FRONT = 2.6                               # the space bar's front is steeper


class Key:
    """A key: where it stands, in units from the block's left edge and up from its lowest row, and what its top says."""

    def __init__(self, name, x, row, w=1.0, tall=1, tone="dark", legend="", pad=False):
        self.name, self.tone, self.legend = name, tone, legend
        left = (PAD if pad else MAIN) + x * U
        self.box = (left, left + w * U, ROW + row * U, ROW + (row + tall) * U)

    def foot(self):
        i = INSET["foot"]
        x0, x1, s0, s1 = self.box
        return x0 + i, x1 - i, s0 + i, s1 - i

    def top(self):
        x0, x1, s0, s1 = self.box
        front = SPACE_FRONT if self.name == "space" else INSET["front"]
        return x0 + INSET["side"], x1 - INSET["side"], s0 + front, s1 - INSET["back"]


def _row(legends, x, row, **more):
    return [Key(legend, x + k, row, tone="light", legend=legend, **more) for k, legend in enumerate(legends)]


KEYS = (
    [Key(f"f{k + 1}", 1.5 * k, 5, 1.5, legend=f"F{k + 1}-{k + 6}") for k in range(5)]
    + [Key(name, 10.0 + k, 5, legend=name) for k, name in enumerate(("SELECT", "STOP", "CLR\nHOME", "INS", "DEL"))]
    + [Key("esc", 0.0, 4, legend="ESC"), Key("bs", 14.0, 4, legend="BS")]
    + _row(["!\n1", "@\n2", "#\n3", "$\n4", "%\n5", "^\n6", "&\n7", "*\n8", "(\n9", ")\n0", "_\n-", "+\n=", "|\n\\"], 1.0, 4)
    + [Key("tab", 0.0, 3, 1.5, legend="TAB")] + _row(list("QWERTYUIOP") + ["{\n[", "}\n]"], 1.5, 3)
    + [Key("ctrl", 0.0, 2, 1.75, legend="CTRL")] + _row(list("ASDFGHJKL") + [":\n;", "\"\n'", "~\n`"], 1.75, 2)
    + [Key("return", 13.75, 2, 1.25, 2, legend="RETURN")]
    + [Key("lshift", 0.0, 1, 2.25, legend="shift"), Key("rshift", 13.25, 1, 1.75, legend="shift")]
    + _row(list("ZXCVBNM") + ["<\n,", ">\n.", "?\n/", "accents"], 2.25, 1)
    + [Key("caps", 2.25, 0, legend="caps"), Key("graph", 3.25, 0, legend="GRAPH"), Key("space", 4.25, 0, 8.0, tone="light"),
       Key("code", 12.25, 0, legend="CODE")]
    + [key for row, legends in enumerate(("0,.+", "123*", "456/", "789-")) for key in _row(list(legends), 0.0, 2 + row, pad=True)]
    + [Key("left", 0.5, 0, 1.0, 2, legend="left", pad=True), Key("up", 1.5, 1, legend="up", pad=True),
       Key("down", 1.5, 0, legend="down", pad=True), Key("right", 2.5, 0, 1.0, 2, legend="right", pad=True)]
)
STEP = (13.5, 13.75)                            # the low step beside RETURN's upper half, in units


def inset(outline, d):
    """A closed outline moved in by d, whichever way round it runs: each edge moved in along its normal, the corners
    where they meet."""
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, list(outline[1:]) + [outline[0]])) < 0:
        d = -d                                           # clockwise: its left, where the normals point, is outside
    n = len(outline)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = outline[i], outline[(i + 1) % n]
        length = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        lines.append(((x0 + nx * d, y0 + ny * d), (x1 - x0, y1 - y0)))
    points = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0])
        points.append((p[0] + r[0] * t, p[1] + r[1] * t))
    return points


def on_table(s, h):
    """A point of the keyboard's slope as (y, z): y back from the line s = 0, z up from the table."""
    return s * math.cos(SLOPE) - h * math.sin(SLOPE), LINE + s * math.sin(SLOPE) + h * math.cos(SLOPE)


KB_DEEP = on_table(PLATE[1], 0.0)[0]            # its back, in its own y

# ---- The set ---------------------------------------------------------------------------------------------------------

GAP = 36.0                                      # between the keyboard and the unit
KB_AT = (0.0, -GAP - KB_DEEP)                   # the keyboard's (x, y)
MONITOR_AT = (0.0, 22.0)                        # the monitor's front, on the unit

# The keyboard's lead: out from behind it and round the unit's left side, as the photograph of the set has it, to its socket in the back.
LEAD = dict(r=2.6, path=((-150.0, -GAP - 2.0, 9.0), (-172.0, -GAP + 9.0, 4.0), (-196.0, -14.0, 2.7), (-199.0, 40.0, 2.7), (-198.0, 180.0, 2.7),
                         (-196.0, 310.0, 2.7), (-172.0, 352.0, 2.7), (-110.0, 360.0, 4.0), (-66.0, 354.0, 20.0), (-52.0, 337.0, 26.0)))

DISK = dict(size=(90.0, 94.0), thickness=3.3)
SEAT = ((SLOT["x"][0] + SLOT["x"][1]) / 2, DISK["size"][1] / 2 + 1.0, FEET + sum(SLOT["z"]) / 2)      # its middle, in the drive

# ---- The printing ----------------------------------------------------------------------------------------------------

# What faces the viewer is a little greener than the machine: the launcher's lights turn it pink.
COLOURS = dict(case="#585C5B", cover="#505453", front="#5B615C", edge="#666B67", deck="#17181A", rest="#656863",
               lip="#363B36", light="#B2B0A5", light_side="#97958A", dark="#3B3D3F", dark_side="#2E3032", black="#121314", panel="#1E2021",
               hollow="#0C0D0E", button="#26282A", white="#DDDDD6", orange="#E0603F", metal="#B9BBBC", door="#2A2C2D", lit_green="#52F070", lit_red="#FF3B22", off_green="#5F6A60", off_red="#6B2A20",
               disk="#23407E", rim="#1B2E58", shutter="#A9ACAE",
               frame="#535655", surround="#434745", groove="#343736", chin="#3A3E3C")                    # the monitor's, near msx_layout.py's
ATLAS = 2048
REGIONS = dict(kb=(4, 4, 1800, 790), front=(4, 802, 1800, 360), back=(4, 1170, 1100, 220), right=(1112, 1170, 900, 200),
               top=(4, 1398, 460, 412), disk_top=(472, 1398, 330, 344), disk_bottom=(810, 1398, 330, 344), chin=(1148, 1398, 832, 106),
               rear=(1148, 1512, 280, 256))
SWATCHES = {name: (1460 + 44 * (k % 12), 1540 + 44 * (k // 12)) for k, name in enumerate(COLOURS)}
VIDEO_PX = (276, 264)                           # the glass, as msx_layout.py has it, with the MSX2's 256 x 212 in the middle of it
PICTURE_AT = (10, 26)

# ---- The focused clip, in frames at FPS ------------------------------------------------------------------------------

FPS = 30
LENGTH = 480                                    # 16 s
START = 14                                      # the space bar starts the game, on the glass from PLAY to GAME_OFF
PLAY, GAME_OFF = 22, 238
FIRE = (44, 70, 92, 116, 140, 164, 188, 212)    # the space bar, in the game
STEER = dict(up=((30, 44), (98, 120), (196, 210)), down=((58, 84), (150, 176)), right=((48, 62), (124, 146)), left=((178, 194),))
EJECT_AT = 246                                  # the eject button; the disk comes out, is pulled clear and goes
DISK_OUT = (249, 255, 264, 278, 288)
SWITCH_OFF, SWITCH_ON = 296, 346                # the power switch, pressed twice
DISK_IN = (306, 316, 322, 338)                  # the disk again: it appears; hangs; slides in; is in
READING = ((354, 368), (374, 420))              # the drive's light
PICTURE, TITLE = 376, 420                       # the title's picture, drawn down the screen as it's read; then the whole title
