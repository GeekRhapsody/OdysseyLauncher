"""The PC-98 card's measurements, shared by its model (pc98.py, pc98_devices.py), its print (pc98_print.py), its screens
(pc98_screens.py) and its video (pc98_video.py). Millimetres: x from the middle of the unit's front (left to right), y back from its
drives' fronts, z up from its case's foot, which stands FEET over the table.

An NEC PC-9801VM (1985) with its keyboard, marked PC-9801V, and NEC's PC-KD852 colour display.

The unit and the keyboard come from seven photographs whose cameras were solved together (medians 0.5 to 1.7 pixels): the VM on
Wikimedia Commons, a VM21's front and its set (Akiba PC Hotline!), the Centre for Computing History's set and its keyboard from
above, and two sellers' machines. The keys' 19.05 mm in the photographs that show both gives the unit its size: 421 wide, 143 high, 351
deep; its drives' fronts then come out at 151 x 43.6 (a half-height 5.25-inch drive's: 149 x 43). The display comes from seven more
(medians 0.9 to 2.7 pixels), scaled by its foot on the unit in the museum's photograph: 373 wide, 342 high, 409 deep. It stands on
the card at SHOWN of its size, which leaves the computer the larger.
"""

import os
import re

# ---- The unit --------------------------------------------------------------------------------------------------------
FEET = 4.0
UNIT = dict(x=(-211.5, 210.0), foot=-2.0, high=141.5, seam=23.0, back=351.0, corner=5.0)
BEZEL = dict(foot=24.5, face=3.0, inset=4.5)                     # the front's upper part: its foot, how far back its face stands
PLATE = (-198.5, 194.5, 30.5, 131.5, 5.0)                        # the raised plate the panel and the drives are in: its sides and corners
SKIRT = 9.0                                                      # the part under the bezel stands this far back
PANEL = (-188.3, 33.0, 127.6)                                    # the name's panel: its sides and its top
BAND = [(-187.7, 98.3), (-121.3, 98.3), (-104.9, 83.5), (184.8, 83.5), (184.8, 78.2), (-187.7, 78.2)]
LOUVRES = dict(x=(-187.5, 32.4), top=75.6, pitch=4.42, count=9, open=(-32.5, 21.0))      # the fan's openings are behind their middle
LAMP = (-163.5, 88.6, 5.6, 3.2)                                  # the power lamp: its middle and its size
DRIVE_X = (34.0, 184.2)
DRIVE_FEET = (83.4, 34.6)                                        # drive 1's foot, drive 2's
DRIVE = dict(high=43.2, slot=(20.4, 23.6), scoop=(4.5, 64.0), pocket=(64.0, 137.5), lower=(6.0, 20.4), upper=(23.6, 37.6), upper_to=100.0,
             right=(137.5, 146.5), light=(29.2, 36.0, 5.6, 4.2))  # each in the drive's frame: from its left side, up from its foot
LEVER = dict(at=(109.5, 34.0), r=7.2, long=31.5, back=2.0, out=9.0)      # its hub's middle in the same frame, its length and thickness
SKIRT_PARTS = dict(reset=(-187.0, -162.0), clock=(-160.0, -140.0), door=(10.0, 150.0))
POWER = (161.5, 181.5, 3.5, 22.5)

# ---- The display, its own millimetres: from its front's middle, back from its front's face, up from the face's foot ------------------
SHOWN = 0.8
DISPLAY = dict(at=(0.0, 30.0), foot=-31.3, half=186.3, high=310.4, seam=(42.5, 190.9, 317.4), hood=(172.0, 172.5, 308.0), step=(183.0, 171.0, 272.3),
               rear=(314.4, 153.6, 245.8), back=(320.8, 151.0), under=32.0, base=165.0)
HUMP = dict(half=(82.0, 76.6), top=(243.0, 226.0), foot=(74.0, 99.4), back=408.5)
FILTER = (179.5, 26.4, 299.7)                                    # the dark pane's half width, its foot and its top
TUBE = dict(x=-2.6, z=159.0, wide=283.0, high=208.0, r=11.0, swell=4.5, back=34.0, bulge=6.5)
CLIPS = ((-1, 74.0), (-1, 245.0), (1, 66.0), (1, 243.0))         # the pane's four black clips: a side, and a height
DISPLAY_POWER = (105.0, 130.0, 1.5, 24.5)
DISPLAY_LAMP = (86.0, 38.0)

# ---- The keyboard, from its front's middle on the table: x across, y back, z up -------------------------------------------------------
U = 19.05
KEYBOARD = dict(wide=472.0, deep=192.0, at=(-9.0, -198.0), front=14.0, rise=0.141, foot=3.0)
WELL_DEEP = 5.0
KEY_TOP = (6.4, 7.8)                                             # a key's top over the deck, at its front and its back
ROW = dict(f=140.0, d=111.0, q=92.0, a=73.0, z=53.9, s=34.9)     # the rows' middles, back from the keyboard's front
WELLS = [(-216.6, -196.3, 129.6, 150.2), (-192.3, -172.0, 129.6, 150.2), (-163.9, -42.3, 129.6, 150.2), (-39.2, 82.8, 129.6, 150.2),
         (91.1, 130.6, 129.6, 150.2), (91.1, 130.6, 100.9, 121.0), (-216.6, 82.8, 44.2, 121.0), (-178.6, 43.4, 25.0, 45.2),
         (90.6, 130.2, 25.0, 83.0), (138.3, 215.0, 25.0, 121.0)]
MAIN = -216.6
CORD_AT = -150.0                                                 # where the cord leaves the keyboard's back

# ---- The disk ----------------------------------------------------------------------------------------------------------------------
DISK = dict(size=133.35, thick=1.7, inside=5.0, wait=50.0, x=107.5)

# ---- Colours: the plastic as it was new, ivory beside a neutral steel lid, after NEC's own advertisements of the time and an unaged keyboard
# (the yellow in most photographs is age). The launcher's lights redden what faces the viewer, so those are greener -------------------------
COLOURS = dict(case="#DDE4B8", case_side="#D1CEB4", case_top="#CCC4A4", lid="#C0C2B7", lid_top="#BAB6A4", back="#C2C2B0", skirt="#CCD2AA",
               band="#4B4640", groove="#92977A", hole="#14130F", gap="#38352B", drive="#DEE3B4", drive_dark="#100F0C", lever="#E6ECC4", power="#6E6654",
               lens="#3E0F0C", red="#FF3A2C", dim="#26352A", green="#7CFF3A", display="#DCE2B6", display_edge="#B5B896", display_side="#C9C6A9", display_top="#C6C09F",
               brown="#4A3833", clip="#0E0D0D", tube="#0B0B0D", keyboard="#D4CEAE", keyboard_side="#D3D1AF", foot="#3A3833", lip="#EFE6C2", well="#2E2B26",
               light="#C8B68A", light_side="#A49876", light_front="#A39E79", dark="#66645A", dark_side="#47463F", dark_front="#474A3F",
               ink="#3C3A36", pale="#E6E2D0", cord="#8E8A78", disk="#1B1B1E", label="#E9E2CC", hub="#060608")

# ---- The atlas: a region shows a box in millimetres ------------------------------------------------------------------------------------
ATLAS = 2048
FRONT_BOX = (-211.5, 210.0, -2.0, 141.5)
KEYS_BOX = (-236.0, 236.0, 0.0, 192.0)
DISK_BOX = (0.0, 133.35, 0.0, 133.35)
SIDE_BOX = (23.0, 351.0, -2.0, 141.5)
BACK_BOX = (-210.0, 211.5, -2.0, 141.5)
FACE_BOX = (-190.0, 190.0, -31.3, 317.4)
DISPLAY_TOP_BOX = (-190.0, 190.0, 40.0, 410.0)
DISPLAY_SIDE_BOX = (0.0, 410.0, -31.3, 317.4)
REGIONS = dict(front=(4, 4, 1400, 478), disk=(1412, 4, 400, 400), keys=(4, 490, 1628, 662), back=(1640, 490, 400, 137), side=(1640, 635, 400, 176),
               face=(4, 1160, 780, 716), display_top=(792, 1160, 480, 468), display_side=(1280, 1160, 480, 408), display_back=(1640, 819, 360, 331))
SWATCHES = {name: (30 + 48 * (k % 40), 1910 + 48 * (k // 40)) for k, name in enumerate(COLOURS)}

# ---- The screen: 640 x 400 in 16 of the PC-9801VM's 4,096 colours, stretched over the tube -----------------------------------------------
GAME = ("Banners of Valour (Europe)", "megadrive")               # a made-up game (tools/made-up-games)
GAME_PX = (640, 400)
PICTURE_PX = (656, 492)
SCREEN_PX = (720, 536)

# ---- The clip: frames at FPS (the video follows them). It starts and ends on the game being played ------------------------------------------
FPS = 30
LENGTH = 336                   # 11.2 s
OPENS = (68, 78)               # drive 1's lever turns up ...
DISK_OUT = (80, 92, 98)        # ... the disk comes out until; it's gone
OFF = 106                      # POWER
DISK_IN = (114, 121, 125, 144)                                   # the disk appears; waits; slides in until
SHUTS = (148, 158)
ON = 166
READS = ((180, 206), (212, 226), (250, 262))                     # drive 1's light flickers
TITLE, SPACE, PLAY = 208, 246, 264
MOVES = (("down", 276), ("right", 286), ("return", 298), ("right", 8), ("right", 18), ("return", 30))    # the keys the game is played with


def presses():
    """When the clip presses each key: {name: [(down, up)]}."""
    out = {"space": [(SPACE, SPACE + 4)]}
    for name, f in MOVES:
        out.setdefault(name, []).append((f, f + 4))
    return out


def deck(y, h=0.0):
    """The keyboard's deck y back from its front: its height over the table, h over it."""
    return KEYBOARD["front"] + (y - 2.0) * KEYBOARD["rise"] + h


KANA = dict(zip("1234567890-^¥QWERTYUIOP@[ASDFGHJKL;:]ZXCVBNM,./_", "ヌフアウエオヤユヨワホヘータテイスカンナニラセ゛゜チトシハキクマノリレケムツサソヒコミモネルメロ"))
SHIFTED = dict(zip("1234567890-^¥@[;:],./", "!\"#$%&'()0=`|~{+*}<>?"))


def keys():
    """Every key: (name, legends, x0, x1, its first row, its last, whether it's a dark one, its raised cap's middle or None for a whole
    key)."""
    out = []

    def line(row, x, wide, names, dark, last=None):
        for name, legend in names:
            out.append((name, legend, x, x + wide, row, last or row, dark, None))
            x += wide
        return x

    def one(name, legend, x0, x1, row, cap=None, dark=True, last=None):
        out.append((name, legend, x0, x1, row, last or row, dark, cap))

    def letters(row, x, text):
        return line(row, x, U, [({"/": "slash"}.get(c, c.lower()), (c,)) for c in text], False)
    one("stop", ("STOP",), -216.6, -196.3, "f")
    one("copy", ("COPY",), -192.3, -172.0, "f")
    line("f", -163.9, 24.32, [(f"f{k}", (f"f·{k}",)) for k in range(1, 6)], True)
    line("f", -39.2, 24.4, [(f"f{k}", (f"f·{k}",)) for k in range(6, 11)], True)
    line("f", 91.8, U, [("rollup", ("ROLL", "UP")), ("rolldown", ("ROLL", "DOWN"))], True)
    one("esc", ("ESC",), MAIN, -191.9, "d")
    x = letters("d", -191.9, "1234567890-^¥")
    one("bs", ("BS",), x, 82.8, "d")
    line("d", 91.8, U, [("ins", ("INS",)), ("del", ("DEL",))], True)
    one("tab", ("TAB",), MAIN, -182.2, "q", cap=-201.0)
    x = letters("q", -182.2, "QWERTYUIOP@[")
    one("return", ("↵",), x + 4.4, 82.8, "q", cap=68.1, last="a")
    line("a", MAIN, 19.4, [("ctrl", ("CTRL",)), ("caps", ("CAPS",))], True)
    letters("a", -177.8, "ASDFGHJKL;:]")
    one("shift", ("SHIFT",), MAIN, -167.8, "z", cap=-194.3)
    x = letters("z", -167.8, "ZXCVBNM,./_")
    one("rshift", ("SHIFT",), x, 82.8, "z", cap=62.5)
    line("s", -178.2, 19.5, [("kana", ("カナ",)), ("grph", ("GRPH",))], True)
    one("nfer", ("NFER",), -139.2, -110.3, "s", cap=-126.7)
    one("space", (), -110.3, 13.8, "s", dark=False)
    one("xfer", ("XFER",), 13.8, 43.4, "s", cap=28.8)
    one("up", ("↑",), 91.2, 129.6, "a", cap=110.5)
    line("z", 91.4, U, [("left", ("←",)), ("right", ("→",))], True)
    one("down", ("↓",), 91.2, 129.6, "s", cap=110.5)
    for row, names in (("d", ("HOME", "HELP", "−", "/")), ("q", "789*"), ("a", "456+"), ("z", "123="), ("s", "0,.↵")):
        for k, legend in enumerate(names):
            words = ("HOME", "CLR") if legend == "HOME" else (legend,)
            one("n" + legend, words, 138.6 + U * k, 138.6 + U * (k + 1), row, dark=k == 3 or row == "d")
    return out


def cap(key):
    """The box a key's raised top fills on the keyboard, seen from above."""
    name, _, x0, x1, row, last, _, middle = key
    y0, y1 = ROW[last] - 5.4, ROW[row] + 7.2
    if name == "space":
        return x0 + 3.0, x1 - 3.0, y0, y1
    if middle is not None:
        return middle - 9.0, middle + 9.0, y0, y1
    return x0 + 2.7, x1 - 2.7, y0, y1


HERE = os.path.dirname(os.path.abspath(__file__))


def lettering(name):
    """A path of pc98_lettering.svg as loops, [(across, down)], over its own height."""
    with open(os.path.join(HERE, "pc98_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'<path id="{name}" d="([^"]*)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.strip("M ").split()] for loop in d.split("z") if loop.strip()]
