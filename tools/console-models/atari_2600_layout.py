"""The Atari 2600's measurements, shared by atari_2600_print.py (which draws its printing) and atari_2600.py (which builds it).
Plain Python: Blender's Python imports it too. Its CX40 joystick's are cx40_layout.py's.

The four-switch "woody" (CX2600-A, 1980). Millimetres: x from the console's middle, the player's left to right, y back from the
front of its tray, z up from the table. One adjustment solved the cameras of five photographs together with 35 of the
console's points: Evan-Amos's four of it on Wikimedia Commons (Atari-2600-Woody-FL, -FR, -BL and -BR.jpg), to 3 pixels in 5850
(the last to 5 in 3840), and iFixit's teardown 3541 from above, to 5 in 3675: a quarter to half a millimetre. Left and right were left
to differ, and agree to 0.2 mm. Its size is the published 343 mm across; its depth and height then come out at 228 and 89.5,
the published 229 and 89, and the controller ports' pins 2.79 mm apart, a D-sub's 2.77.

What it is: a tray whose sides flare out (TRAY), standing on a raised foot (FOOT); in it, level with its rim, the wood across the
front (WOOD), folded over its top edge, and the deck's twelve ribs (RIB); behind them the housing (HOUSING), a hipped roof of a
box, its front sloping at 30 degrees. On that slope stands the switch panel, a shallow metal tray of its own, the orange line
its rim's edge (PANEL). What is on the slope is given as (x, s, h): s up the slope from the housing's front edge, h out of it.
The lettering's s is atari_2600_lettering.svg's y plus LETTERS.
"""

import math

WIDTH, DEPTH, HEIGHT = 343.4, 228.1, 89.0

TRAY = dict(section=[(171.7, 60.2), (164.7, 31.8), (163.4, 28.5), (160.6, 25.4), (157.0, 23.6), (153.0, 22.9)],   # half its outside, (x, z)
            rim=3.6, back=(228.1, 225.7), wall=2.5,        # its rim's width at the sides; its back's y at the rim and the foot
            stub=(164.4, 3.2), lip=31.2, floor=50.0)       # its front ends beside the wood, and what is under the wood; the gap's depth
FOOT = dict(top=((131.0, 19.0, 206.0), 22.9), low=((126.4, 24.8, 199.7), 2.4), pad=16.3)      # (half its width, front, back), z
WOOD = dict(foot=(1.4, 31.6), top=(4.1, 61.4), back=15.6, round=1.0, half=(164.1, 154.9))     # (y, z); half its width: up, down
RIB = dict(first=19.3, pitch=9.4, count=12, half=163.4, flare=0.35, sink=0.08,                # its ends lean out as they go down
           section=[(0.0, 57.2), (0.1, 58.9), (1.6, 59.6), (5.7, 59.6), (6.7, 58.9), (7.2, 57.2)])     # (y from its front, z)
HOUSING = dict(front=(133.5, 61.1), top=(181.2, 89.0), back=(206.9, 89.0), foot=(227.4, 61.0), half=152.7, hip=0.395, round=0.9)
SLOPE = math.atan2(HOUSING["top"][1] - HOUSING["front"][1], HOUSING["top"][0] - HOUSING["front"][0])

LETTERS = 2.75
PANEL = dict(low=(157.1, 5.95), high=(149.0, 49.3), r=2.2, out=4.3, rim=0.95, floor=0.1)       # its corners, (x, s); how far it stands out
SLOT = dict(at=(-0.35, 22.2 + LETTERS), size=(90.0, 26.8), r=7.0, lip=1.9, up=0.6, deep=36.0)  # the cartridge slot: its outside, its lip
BLOCK = dict(x=35.6, s=(15.0 + LETTERS, 27.6 + LETTERS), top=-3.4, slit=(17.5, 20.6 + LETTERS, 1.5))     # the connector down in it
SWITCHES = dict(power=-97.2, tv_type=-65.2, game_select=64.6, game_reset=96.5)
SWITCH = dict(s=22.3 + LETTERS, size=(12.2, 24.4), lip=1.3, up=0.6, dish=(3.4, 9.0, 5.0), pivot=(13.8 + LETTERS, -16.0),
              lever=(2.65, 30.4), down=13.0, up_=22.0)     # the dish's floor: half its width, half its height, its depth; the lever's leans

# The back, as it is looked at along the slope from the tray's rim: x, and up it from the rim.
BACK = dict(channel=((104.0, 121.0), (23.0, 30.2)), right=((66.6, 87.0), (20.6, 31.6)), left=((-86.0, -65.4), (20.6, 31.6)),
            difficulty=(((23.0, 36.0), (22.8, 30.1)), ((-34.2, -21.4), (22.8, 30.1))), jack=((-3.0, 5.4), (22.6, 31.8)), port=(-75.7, 26.2))
NOTCH = ((125.5, 131.0), 6.6)                              # the television lead's way out, in the tray's foot

# The cartridge: 82 x 98 x 20, published. Its picture label faces the back and hangs upside down, its end label reads towards the
# player, as two photographs of Atari's own in the slot show; it stands 67 out of the panel and leans 3 degrees back.
CART = dict(size=(82.0, 98.0, 20.2), r=3.0, out=67.0, lean=3.0, label=(70.0, 80.0, 5.5), end=(70.0, 13.4), wall=2.2, hollow=34.0)

JOYSTICK = dict(at=(-86.0, -69.0), turn=-4.0)

YAW, PITCH = 0.0, 45.0                                     # how the card is turned: square on, its top up
# Where each lamp is (the viewer's directions), how bright and how sharp: mega_drive_layout.sheen()'s. The ribs have one more, which
# catches their front shoulders, as their coarser grain does the light on the real one.
LAMPS = (((-0.20, 0.90, 0.36), 0.036, 3.0), ((0.0, 0.70, 0.71), 0.060, 26.0), ((0.0, 0.24, 0.97), 0.022, 30.0),
         ((-0.62, 0.40, 0.68), 0.035, 8.0), ((0.66, 0.46, 0.60), 0.045, 8.0), ((0.0, -0.45, 0.89), 0.034, 24.0))
RIB_LAMPS = LAMPS[:1] + (((0.0, 0.70, 0.71), 0.034, 40.0), ((0.0, 0.34, 0.94), 0.150, 60.0)) + LAMPS[3:]

# Two textures. A region is (x, y, width, height) in pixels; VIEWS gives what each shows of its face: x, then up it, in millimetres.
ATLAS = 1024
REGIONS = dict(vcs=(0, 0, 1000, 72), left=(0, 80, 472, 252), right=(480, 80, 440, 252), legends=(0, 340, 1024, 52),
               stick=(0, 400, 556, 606), atari=(566, 400, 300, 286))
VIEWS = dict(vcs=(-45.0, 46.0, 36.8, 43.4), left=(-114.5, -55.5, 10.4, 41.9), right=(55.5, 110.5, 12.6, 44.1),
             legends=(-90.0, 120.0, 9.0, 19.6), atari=(119.4, 144.0, 3.8, 27.2))
SWATCHES = {name: (890 + 34 * (k % 4), 420 + 34 * (k // 4)) for k, name in enumerate(
    ("body", "gloss", "dark", "floor", "orange", "alu", "steel", "brass", "red", "bezel", "wood_end", "cart", "port", "deep"))}
WOOD_REGIONS = dict(wood=(0, 0, 1024, 520), label=(0, 528, 420, 480), end=(430, 528, 420, 84))
WOOD_VIEW = 165.0                                          # half what `wood` is wide; it is as high as the wood is long, unfolded

COLOURS = dict(body="#8A8B8F", gloss="#8F9094", dark="#070708", floor="#1C1C1E", orange="#EFA03A", alu="#9A9CA0", steel="#A6A8AC",
               brass="#B9A468", red="#EE4A20", bezel="#141416", wood_end="#0E0D0C", cart="#232326", port="#3A3B3E", deep="#030303",
               salmon="#E2685A", amber="#F0AE4C", white="#E9E8E4")

FPS = 30
LENGTH = 240                                               # 8 s


def wood_path():
    """The wood's face unfolded: (how far along it, y, z), from its foot up its front, round and back over its top."""
    (y0, z0), (y1, z1), r = WOOD["foot"], WOOD["top"], WOOD["round"]
    points = [(y0, z0), (y1 - 0.09 * r, z1 - r)]
    points += [(y1 + r * (1 - math.cos(math.radians(a))), z1 - r * (1 - math.sin(math.radians(a)))) for a in (30, 60, 90)] + [(WOOD["back"], z1)]
    out, t = [], 0.0
    for k, p in enumerate(points):
        t += math.dist(points[k - 1], p) if k else 0.0
        out.append((t, *p))
    return out


def wood_half(z):
    """Half the wood's width at a height."""
    (up, down), low, high = WOOD["half"], WOOD["foot"][1], WOOD["top"][1]
    return down + (up - down) * min(1.0, max(0.0, (z - low) / (high - low)))


def seat():
    """The cartridge's middle on the slope when it's in, (x, s, h)."""
    lean = math.radians(CART["lean"])
    along = CART["out"] - CART["size"][1] / 2
    return SLOT["at"][0], SLOT["at"][1] + along * math.sin(lean), along * math.cos(lean)
