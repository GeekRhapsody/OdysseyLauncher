"""The Neo Geo Pocket cards' measurements, shared by neogeo_pocket_print.py (which draws their printing and their screens),
neogeo_pocket_video.py (which draws the screens through the clip) and neogeo_pocket.py (which builds them). Plain Python:
Blender's Python imports it too.

Two handhelds: `ngpc`, SNK's Neo Geo Pocket Color (1999) in Platinum Blue, 130 x 80.5 x 30 mm, and `ngp`, the monochrome
Neo Geo Pocket (1998) in carbon black, 122 x 73.7 x 24 mm (the widths and depths are Wikipedia's figures; the heights follow
from the photographs). The rest is measured from Evan-Amos's photographs on Wikimedia Commons (public domain): each one's
face and back from straight ahead, scaled by its width, the Pocket's four edges, which give its depths, and a three-quarter
view of each, whose camera is solved from its face. Millimetres in handheld.py's frame: x from the middle (left to right), z
up from the bottom edge's lowest point, y back from the face.

The face is flat down to CREASE, where it rolls away to the seam (_CHIN); the Color's ends step down outside a line down each
side (RAIL). Behind the seam a second band runs back to `step`, and behind that the back half stands a little further in. A
cartridge's recess is let into the top of the back and a scoop for the fingers into its foot; the Color's two ends stand up
as towers, its AA batteries in one, over the lower part between them that carries the label.

Two textures each: the print (ATLAS square, REGIONS: `face` from the front, `back` from behind, `edge` along the walls, the
stick's and the buttons' tops, the cartridge's label, and swatches) and the screen's still, switched off. A region is (x, y,
width, height) in pixels, drawn with a margin of its own edge's pixels round it.
"""

import math

from gba_layout import along, catmull_rom, smooth

CREASE = 15.0            # the face is flat above this height, and rolls down to the seam below it
_CHIN = [(0.0, 0.0), (0.2, 0.55), (0.41, 1.5), (0.6, 2.6), (0.77, 3.8), (0.9, 5.2), (1.0, 6.4)]     # how deep, by how far down
RAIL = dict(x=(61.35, 61.85), deep=0.9, z=(10.0, 13.5))      # the Color's step down each side, and where it fades out at its foot

MODELS = {
    "ngpc": dict(
        name="Neo Geo Pocket Color", size=(130.0, 80.5, 30.0), seam=7.4, step=16.6, round=1.7, rail=True,
        # The face's outline, right half, from the bottom edge's middle anticlockwise to the top edge's (mirrored).
        right=[(0.0, 0.2), (15.0, 0.5), (30.0, 1.4), (45.0, 2.5), (52.0, 3.2), (56.0, 4.0), (59.0, 5.3), (61.6, 7.5), (63.6, 10.5),
               (64.7, 14.2), (65.0, 18.0), (65.0, 32.0), (65.0, 46.0), (65.0, 60.0), (64.95, 72.0), (64.75, 76.0), (64.0, 78.0),
               (62.6, 79.1), (60.0, 79.6), (52.0, 80.0), (40.0, 80.4), (20.0, 80.5), (0.0, 80.5)],
        inset=dict(sides=2.0, top=0.3), corner=2.6,
        towers=dict(left=24.6, right=[(8.0, 24.6), (20.0, 23.9), (28.0, 22.6), (35.0, 23.8), (43.0, 28.5), (52.0, 32.1), (90.0, 32.1)],
                    slope=0.8, foot=5.9),
        middle=21.6, recess=dict(z=68.7, deep=13.3), scoop=dict(top=26.0, floor=16.6, half=(21.4, 23.6), flat=16.6, deep=17.2),
        lens=dict(box=(-32.25, 32.1, 13.4, 77.4), r=3.0, bow=0.9, window=(-28.6, 28.6, 16.2, 71.3)),
        lcd=(0.1, 43.6, 48.2, 45.8), logo=(0.1, 16.45, 16.0),
        power=dict(at=(-54.0, 66.5), size=(8.2, 3.2), well=(9.9, 5.0)), light=dict(at=(-41.75, 66.1), r=1.15, well=1.35),
        stick=dict(at=(-46.85, 47.3), rim=11.3, hole=9.6),
        speaker=dict(x=(-51.3, -42.35), z=(18.8, 25.5), r=0.62),
        option=dict(at=(52.3, 71.8), r=2.05, well=3.2),
        a=(40.1, 47.1), b=(52.6, 56.0), button=dict(r=4.35, well=5.0, height=2.5),
        dots=dict(x=(38.4, 46.5, 54.5), z=(13.6, 21.7, 29.7), rise=0.75), scoop_mark=True,
        words=dict(power=(-58.6, 71.3, 9.2), option=(38.2, 71.1, 9.4), a=(34.95, 56.7), b=(45.3, 63.5)), snk=(0.0, 7.0, 15.8),
        back=dict(door=(26.0, 61.0, 16.4, 78.4), panel=(37.0, 52.1, 29.7, 64.3), label=(-27.5, 20.2, 30.2, 63.7), cut=(8.5, 14.4),
                  serial=(-58.7, -37.4, 56.3, 60.9), coin=(-47.2, 25.7, 13.9),
                  screws=((-37.5, 68.5), (-57.5, 42.2), (-33.8, 13.2), (31.9, 12.7))),
        contrast=False,
        colours=dict(case="#8A99BB", key="#141417", glass="#1B1A17", window="#0D0D0E", lcd_off="#898B87", print="#DADBE0",
                     grey="#8B8C94", orange="#C9602F")),
    "ngp": dict(
        name="Neo Geo Pocket", size=(122.3, 73.7, 24.0), seam=7.2, step=15.9, round=1.6, rail=False,
        right=[(0.0, 0.3), (15.0, 0.7), (30.0, 1.6), (45.0, 2.8), (52.0, 3.5), (55.2, 4.4), (57.7, 6.1), (59.7, 8.9), (60.8, 12.4),
               (61.15, 17.0), (61.15, 30.0), (61.15, 43.0), (61.1, 56.0), (61.05, 67.5), (60.8, 70.4), (59.9, 71.9), (58.0, 72.6),
               (50.0, 73.1), (40.0, 73.5), (20.0, 73.7), (0.0, 73.7)],
        inset=dict(sides=2.0, top=0.3), corner=2.6,
        towers=dict(left=28.3, right=[(0.0, 28.3), (90.0, 28.3)], slope=0.12, foot=50.0),
        middle=24.0, recess=dict(z=58.8, deep=15.3), scoop=dict(top=22.0, floor=14.5, half=(23.6, 25.0), flat=19.0, deep=16.4),
        lens=dict(box=(-29.8, 29.4, 15.0, 71.5), r=1.2, bow=0.7, window=None),
        lcd=(-0.3, 43.2, 49.4, 46.1), logo=(-0.4, 17.25, 15.8),
        power=dict(at=(-50.0, 65.5), size=(8.2, 3.2), well=(10.0, 5.0)), light=dict(at=(-37.9, 65.4), r=1.15, well=1.35),
        stick=dict(at=(-43.0, 46.6), rim=11.4, hole=9.7),
        speaker=dict(x=(-47.5, -38.65), z=(18.6, 25.2), r=0.62),
        option=dict(at=(52.2, 65.5), r=2.05, well=3.2),
        a=(39.0, 42.3), b=(51.3, 51.0), button=dict(r=4.45, well=4.8, height=2.2),
        dots=dict(x=(36.6, 44.65, 52.7), z=(11.0, 20.0, 29.0), rise=0.75), scoop_mark=False,
        words=dict(power=(-54.3, 69.1, 9.2), option=(37.6, 64.6, 9.4), a=(37.75, 48.8), b=(50.1, 57.5)), snk=(-0.3, 7.5, 15.8),
        back=dict(door=(30.0, 56.2, 13.3, 68.4), panel=(36.9, 51.3, 27.7, 53.0), label=(-25.4, 25.3, 28.4, 52.6), cut=None,
                  serial=(-53.1, -31.0, 47.9, 52.8), coin=(-42.9, 22.2, 13.6),
                  screws=((-33.3, 65.4), (-53.4, 38.3), (-29.7, 10.0), (31.6, 9.5))),
        contrast=True,
        colours=dict(case="#3B404A", key="#1A1B1F", glass="#101014", window="#101014", lcd_off="#70716D", print="#DADBE0",
                     grey="#8B8C94", orange="#C9602F")),
}

# The Pocket's carbon pattern: dark dots in rows, every other row half a step along (their spacing from the photograph's
# spectrum), how large they are, and how dark against the plastic between them.
CARBON = dict(pitch=(2.17, 2.04), r=0.54, dark=0.62)


# ---- The case ------------------------------------------------------------------------------------------------------------

def outline(m):
    """The face's outline (x, z), anticlockwise from the bottom edge's middle, with a point wherever the back's recess and
    its scoop meet an edge."""
    right = m["right"]
    line = catmull_rom(right + [(-x, z) for x, z in reversed(right[1:-1])], 2)
    t, s = m["towers"], m["scoop"]
    top = [t["left"], t["left"] + t["slope"], -t["right"][-1][1], -t["right"][-1][1] - t["slope"]]
    foot = [side * x for side in (1, -1) for x in (*s["half"], s["flat"])]
    middle = m["size"][1] / 2
    for xs, upper in ((top, True), (foot, False)):
        for x in xs:
            for i, ((x0, z0), (x1, z1)) in enumerate(zip(line, line[1:] + line[:1])):
                if (z0 > middle) == upper and abs(x1 - x0) > 1e-6 and min(x0, x1) + 1e-6 < x < max(x0, x1) - 1e-6:
                    line.insert(i + 1, (x, z0 + (z1 - z0) * (x - x0) / (x1 - x0)))
                    break
    return line


def nearest(line, x, z):
    """How far a point is from an outline."""
    best = 1e9
    for (x0, z0), (x1, z1) in zip(line, line[1:] + line[:1]):
        dx, dz = x1 - x0, z1 - z0
        t = min(1.0, max(0.0, ((x - x0) * dx + (z - z0) * dz) / (dx * dx + dz * dz)))
        best = min(best, (x0 + dx * t - x) ** 2 + (z0 + dz * t - z) ** 2)
    return math.sqrt(best)


def face_depth(m, line, x, z, into=None):
    """How far back the face is at a point of its plan: its rounded edge, the roll of its foot and the Color's rails. into: how
    far in from the outline the point is, if it's known."""
    r = m["round"]
    d = min(r, nearest(line, x, z) if into is None else into)
    edge = r - math.sqrt(max(0.0, r * r - (r - d) ** 2))
    chin = along(_CHIN, max(0.0, min(1.0, (CREASE - z) / (CREASE - 0.3))))
    rail = 0.0
    if m["rail"]:
        (x0, x1), (z0, z1) = RAIL["x"], RAIL["z"]
        rail = RAIL["deep"] * smooth((abs(x) - x0) / (x1 - x0)) * smooth((z - z0) / (z1 - z0))
    return (edge ** 3 + chin ** 3 + rail ** 3) ** (1 / 3)


def tower(m, x, z):
    """0 on the back's lower middle, 1 on the parts either side of it."""
    t = m["towers"]
    start = t["left"] if x > 0 else along(t["right"], z)
    return max(0.0, min(1.0, (abs(x) - start) / t["slope"]))


def back_depth(m, x, z):
    """How far back the back is at a point of its plan, its rounded edge apart."""
    full, s = m["size"][2], m["scoop"]
    low = m["recess"]["deep"] if z > m["recess"]["z"] + 0.04 else m["middle"]
    deep = low + (full - low) * tower(m, x, z)
    side = s["half"][1] + (s["half"][0] - s["half"][1]) * min(1.0, z / s["top"])
    t = min((s["top"] - z) / (s["top"] - s["floor"]), (side - abs(x)) / (side - s["flat"]))
    return deep + (s["deep"] - deep) * smooth(t)


def lens_outline(m, n=5):
    """The lens's outline (x, z), anticlockwise, its bottom edge bowed."""
    x0, x1, z0, z1 = m["lens"]["box"]
    r, bow = m["lens"]["r"], m["lens"]["bow"]
    points = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + bow + r, 180)):
        points += [(cx + r * math.cos(math.radians(a0 + 90 * k / n)), cz + r * math.sin(math.radians(a0 + 90 * k / n)))
                   for k in range(n + 1)]
    points += [(x0 + r + (x1 - x0 - 2 * r) * k / 8, z0 + bow * (2 * k / 8 - 1) ** 2) for k in range(1, 8)]
    return points + [(x1 - r + r * math.cos(math.radians(-90 + 90 * k / n)), z0 + bow + r + r * math.sin(math.radians(-90 + 90 * k / n)))
                     for k in range(n)]


LENS_OUT = 0.35                   # how far the lens stands off the face
WELL = dict(stick=5.0, button=2.4, power=1.5, option=1.5, light=0.45)      # how deep each control's hole is
RIM = 1.7                         # how deep the stick's sloping rim goes

# ---- The cartridge ---------------------------------------------------------------------------------------------------------

CART = dict(width=55.4, height=42.0, thickness=7.4)
LABEL = (-23.5, 23.5, 6.0, 37.0)       # the label on its back, x and z from its foot's middle


def seat(m):
    """The cartridge's foot's middle, seated flush with the top edge."""
    t = m["towers"]
    return ((t["left"] - t["right"][-1][1]) / 2, m["recess"]["deep"] + 0.3 + CART["thickness"] / 2, m["size"][1] - 1.6 - CART["height"])


def hover(m):
    """How far over its seat it waits: clear of the top edge."""
    return m["size"][1] + 4.0 - seat(m)[2]


# ---- How it stands, and the light baked into its plastic ----------------------------------------------------------------------

YAW = 24.0           # degrees about the vertical: its left end, with the stick, comes towards the viewer
PITCH = 12.0         # degrees about the horizontal: seen a little from above
LAMPS = (((0.16, -0.82, 0.55), 0.52, 1.6), ((0.0, -0.10, 0.99), 0.34, 1.4), ((-0.92, -0.38, 0.10), 0.12, 1.0),
         ((0.15, -0.72, -0.68), 0.20, 1.5),                 # from below, on the roll of its foot, as in the photographs
         ((0.0, 0.95, 0.31), 0.30, 1.0))                     # the last for its back, when it's turned round
AMBIENT, LEVEL = 0.34, 1.16


def plastic(n):
    """How much of its colour the case shows where it faces n, one of the card's own directions."""
    return min(1.0, LEVEL * (AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp for lamp, power, sharp in LAMPS)))


# ---- The atlas and the screen --------------------------------------------------------------------------------------------------

ATLAS = 1024
FACE_BOX = (-66.0, 66.0, -1.0, 82.0)          # x0, x1, z0, z1 of the face and back regions
EDGE_BOX = (-66.0, 66.0, 0.0, 31.0)           # along an edge, and how far back
STICK_BOX, BUTTON_BOX = 8.8, 4.6              # half the widths of the tops' regions
REGIONS = dict(face=(4, 4, 1016, 639), back=(4, 652, 508, 319), edge=(520, 900, 500, 117), label=(520, 652, 316, 240),
               stick=(846, 652, 120, 120), button=(846, 782, 72, 72), option=(928, 782, 40, 40), power=(928, 832, 72, 28))
SWATCH_NAMES = ("case", "deep", "gap", "key", "glass", "lit", "led_off", "cart", "slot", "metal")
SWATCHES = {name: (18 + 32 * k, 998) for k, name in enumerate(SWATCH_NAMES)}

SCREEN_PX = (160, 152)
VIDEO_PX = (320, 304)

# ---- The focused clip's timing (frames at FPS), which the video follows frame for frame -----------------------------------------

FPS = 30
LENGTH = 240                      # 8 s
CART_IN = (6, 14, 30, 42, 52)     # the cartridge appears, waits, turns round, drops, is seated
POWER_ON, POWER_OFF = 56, 196     # POWER pressed; the light and the screen follow
BOOT, TITLE, GAME, OFF = 60, 92, 118, 200
START = 112                       # A pressed on the title
CART_OUT = (210, 216, 226)        # it rises, starts to shrink, is gone
BURST = 166                       # the round's last bubbles burst, and the console hops

# The game's inputs, in step with the screen: the stick held to a side (from, to, side), and A pressed to fire.
STICK = [(121, 127, -1), (137, 142, 1), (151, 156, -1)]
FIRE = [129, 144, 158]
