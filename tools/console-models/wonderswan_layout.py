"""The WonderSwans' measurements, shared by wonderswan_print.py (which draws their printing), wonderswan_video.py (which
draws their screens through the clip) and wonderswan.py (which builds them). Plain Python: Blender's Python imports it
too.

Two handhelds, one per system: `wonderswan` (Bandai's WonderSwan, SW-001, 1999, in Skeleton Green) and `wonderswancolor`
(the WonderSwan Color, WSC-001, 2000, in Crystal Blue with its clear back). Bandai's figures, printed on their boxes:
74.3 x 121 and 74.3 x 128 mm, 24.3 mm deep with the AA battery's cover, 17.5 without its bulge.

The rest is measured from photographs. The plans come from two photographs of each, their cameras solved together from
the window's corners, the screen surround's, the buttons and the screws (to 1 to 2 pixels), then flattened to
millimetres: Evan-Amos's WonderSwan-Black-Left and WonderSwan-Color-Blue-Left on Wikimedia Commons, and a dealer's of a
Skeleton Green and of a Crystal Blue one from straight above. Scaled by the width, each comes out 74 to 75 mm high. The
depths come from a dealer's photograph of the bottom edge square on and one of a silver WonderSwan from low in front,
its camera solved from the same points; the backs from WonderSwan-Color-Back-wBattery and a dealer's of a green one.

Millimetres in handheld.py's frame: x from the middle (left to right, seen from the front), z up from the lowest point,
y back from the face. The outline's S is along the bottom: the right end hangs lower on the WonderSwan, both ends on the
Color. The buttons are two clovers of four (Y above X) at the left end, and A and B at the right, the right and lower
leaves of a third, so the console can be turned on its left end for games played upright.

Three textures: `shell` (SHELL square, with alpha: the clear plastic, its front and back), `case` (ATLAS square: what's
inside, seen through it, the screen's surround, the sticker, the buttons' tops, the cartridge and swatches) and the
screen's still, the `video` material's (VIDEO, the window at two pixels a screen pixel). A region is (x, y, width,
height) in pixels.
"""

import math

# ---- The body, the same on both --------------------------------------------------------------------------------------

HEIGHT = 74.3
SEAM = 7.2                        # the front half's depth
END_BACK = 13.0                   # the back at the two ends
BLOCK_BACK = 17.5                 # the back's two raised blocks, the cartridge between them, and the battery cover
DEPTH = 24.3                      # the battery's bulge
FLOOR = 11.0                      # the cartridge bay's floor
WALL = 1.5                        # from the plastic's outside to what's inside

# How far in the face's flat part starts: its edge falls away to the side along a quarter of an ellipse this wide and
# EDGE_DROP deep; from there the side leans out by LEAN to the seam, where the case is widest. Along the bottom the flat part ends level, at FACE_FOOT, so the edge is wider where the S hangs lower.
EDGE = dict(top=4.6, left=4.6, right=3.4)
FACE_FOOT = 7.3
EDGE_DROP = 4.4
LEAN = 1.1

LEAF = dict(tip=2.7, shoulder=7.3, half=4.25, back=10.0, height=2.1, round=0.7)     # a button, along its axis

# ---- Each handheld ---------------------------------------------------------------------------------------------------

MODELS = {
    "wonderswan": dict(
        name="WonderSwan", width=121.0,
        outline=[(-50.0, 74.2), (-53.6, 72.4), (-56.4, 68.6), (-58.2, 62.5), (-59.6, 53.0), (-60.4, 43.0),
                 (-60.4, 33.0), (-59.6, 24.0), (-57.6, 14.6), (-55.0, 9.0), (-51.4, 5.6), (-47.0, 4.4), (-40.0, 4.2),
                 (-27.0, 4.1), (-18.0, 3.7), (-11.0, 2.7), (-4.0, 1.4), (4.0, 0.5), (12.0, 0.0), (22.0, 0.0),
                 (32.0, 0.5), (41.0, 1.9), (49.0, 4.2), (55.0, 7.4), (58.8, 11.6), (60.4, 17.0), (60.6, 28.0),
                 (60.6, 40.0), (60.6, 52.0), (60.5, 62.5), (59.2, 68.0), (55.8, 72.0), (50.6, 74.2), (30.0, 74.3),
                 (0.0, 74.3), (-28.0, 74.3)],
        surround=[(-22.4, 67.5), (-10.0, 67.4), (0.0, 67.0), (10.0, 66.2), (20.0, 65.2), (30.0, 64.0), (34.8, 63.4),
                  (36.4, 62.7), (37.0, 61.2), (37.8, 53.0), (38.2, 45.0), (38.2, 37.0), (37.9, 28.0), (37.3, 19.0),
                  (36.7, 12.6), (36.2, 11.2), (34.8, 10.6), (30.0, 10.2), (20.0, 9.4), (10.0, 8.6), (5.2, 8.2),
                  (4.3, 8.5), (3.9, 9.8), (3.3, 11.6), (2.1, 12.7), (0.4, 13.0), (-6.0, 13.0), (-13.2, 13.0),
                  (-14.8, 12.5), (-15.8, 11.2), (-16.1, 9.6), (-16.6, 8.8), (-17.8, 8.6), (-22.6, 8.6), (-24.0, 9.2),
                  (-24.7, 10.8), (-25.4, 18.0), (-26.2, 27.0), (-26.6, 36.0), (-26.5, 45.0), (-25.9, 54.0),
                  (-25.0, 62.0), (-24.5, 65.6), (-23.8, 66.9)],
        window=(-21.0, 33.05, 19.0, 57.4), pitch=0.2375, screen_top=2.0,
        clovers=dict(Y=(-40.6, 55.1), X=(-40.8, 20.8), AB=(44.6, 21.6)),
        pills=dict(sound=(-11.5, 10.1), start=(-0.8, 10.1)), pill=(7.0, 3.3, 1.4),
        logo=(5.3, 33.0, 58.5, 60.9),
        speaker=(47.8, 58.4, 9.2),
        posts=[(-48.4, 66.0), (-38.6, 36.8), (41.3, 36.9), (52.0, 8.6), (-48.6, 9.4), (39.4, 68.2)],
        bay=(-33.0, 35.3), door=(-37.0, 39.0), bulge=(-31.6, 36.9), sticker=(-33.4, 36.1, 28.8, 40.4),
        screws=[(40.3, 68.8), (-49.0, 66.6), (42.4, 38.7), (-40.3, 38.8), (54.2, 10.1), (-50.7, 10.1)],
        link=(28.2, 41.8), slider=(41.5, 33.5),
        game=("Nebula Swarm", "nebswarm", "nebula-swarm"),
        colours=dict(shell="#08807A", back="#0A807A", leaf="#DAD6CC", pill="#C4C6C8", surround="#C9CCD2", ink="#6B6D73",
                     board="#0F9A80", board_dark="#07584E", dark="#033A36", glow="#14DCC0", liner="#086660",
                     cart="#26282C", battery="#0F7262", battery_end="#1C8E74")),
    "wonderswancolor": dict(
        name="WonderSwan Color", width=128.0,
        outline=[(-52.5, 74.2), (-56.6, 72.4), (-59.6, 68.2), (-61.7, 61.0), (-63.3, 49.5), (-64.0, 39.5),
                 (-63.6, 31.0), (-62.2, 21.8), (-59.8, 13.2), (-56.8, 7.4), (-53.0, 3.2), (-49.4, 0.9), (-45.0, 0.1),
                 (-37.0, 0.0), (-28.0, 0.3), (-19.0, 1.1), (-10.0, 2.0), (-3.0, 2.2), (4.6, 1.7), (14.0, 0.7),
                 (24.0, 0.1), (34.0, 0.4), (44.0, 1.5), (53.0, 3.7), (58.6, 6.3), (62.2, 10.0), (63.7, 15.0),
                 (63.9, 28.0), (64.0, 45.0), (64.0, 62.0), (63.0, 67.4), (60.4, 71.4), (56.6, 73.7), (52.0, 74.3),
                 (30.0, 74.3), (0.0, 74.3), (-30.0, 74.3)],
        surround=[(-26.0, 69.1), (-13.0, 69.1), (0.0, 68.8), (10.0, 68.2), (20.0, 67.4), (30.0, 66.3), (37.0, 65.5),
                  (39.0, 64.8), (40.2, 63.2), (41.2, 58.8), (42.3, 52.0), (43.0, 45.0), (43.2, 38.0), (42.9, 30.0),
                  (42.0, 22.0), (40.8, 15.8), (40.0, 13.6), (38.5, 12.5), (36.0, 12.0), (28.0, 11.2), (19.0, 10.6),
                  (12.0, 10.1), (10.7, 10.1), (10.0, 10.7), (9.3, 12.0), (8.3, 13.2), (6.9, 13.7), (4.5, 13.7),
                  (2.0, 13.7), (0.7, 13.0), (-0.2, 11.7), (-1.0, 11.1), (-2.0, 11.7), (-3.1, 13.0), (-4.6, 13.7),
                  (-12.0, 13.7), (-19.6, 13.7), (-21.4, 13.0), (-22.3, 11.6), (-22.6, 10.0), (-23.4, 9.3),
                  (-26.0, 9.2), (-27.9, 10.0), (-28.9, 11.8), (-30.2, 17.0), (-31.3, 23.0), (-32.2, 31.0),
                  (-32.6, 38.0), (-32.4, 45.0), (-31.7, 52.0), (-30.5, 58.6), (-29.1, 64.6), (-28.4, 67.2),
                  (-27.5, 68.5)],
        frame=[(-25.0, 60.0), (5.0, 60.1), (36.0, 60.1), (37.2, 59.0), (38.6, 50.0), (39.2, 40.0), (38.7, 30.0),
               (37.0, 20.0), (35.8, 18.9), (5.0, 18.9), (-25.0, 18.9), (-26.2, 19.8), (-27.6, 29.0), (-28.2, 39.0),
               (-27.6, 49.0), (-26.1, 59.0)],
        window=(-24.3, 35.4, 20.4, 58.5), pitch=0.2642, screen_top=0.0,
        clovers=dict(Y=(-44.0, 55.7), X=(-43.9, 21.9), AB=(48.0, 23.9)), disc=11.3,
        pills=dict(sound=(-17.9, 10.2), start=(-7.2, 10.2), power=(4.9, 10.0)), pill=(7.3, 3.2, 1.4),
        logo=(-23.1, 3.4, 65.1, 67.3), logo_color=(-17.5, -1.7, 60.6, 64.5),
        speaker=(51.6, 59.6, 9.3),
        posts=[(-36.0, 67.3), (-38.2, 38.2), (39.0, 67.6), (56.0, 11.2), (-50.4, 9.6), (47.4, 24.2)],
        bay=(-32.0, 35.4), door=(-36.6, 43.0), bulge=(-31.0, 38.4), sticker=(-32.0, 40.4, 28.6, 40.8),
        screws=[(43.4, 68.8), (-40.6, 68.8), (45.6, 38.8), (-38.6, 37.0), (57.6, 9.6), (-53.4, 9.6)],
        link=(28.4, 42.4), slider=(47.0, 34.0),
        game=("Vermilion Squadron", "vermsqdn", "vermilion-squadron"),
        colours=dict(shell="#1268C8", back="#C3CEDA", leaf="#9DB3C4", pill="#E9E2D0", surround="#E4E5E4",
                     ink="#B2B4B4", colour_ink="#0C9CC6", inlay="#D3EDF6", frame="#B9BBB6", power="#F4553C",
                     board="#1D8F9C", board_dark="#0E5F78", dark="#082E7C", glow="#4BA8EA", liner="#1768B8",
                     cart="#26282C", battery="#23262B", battery_end="#B9814A")),
}

# The leaves: name -> its clover and its axis, degrees from +x. A and B are the third clover's right and lower ones.
LEAVES = {f"{c}{k + 1}": (c, 90.0 - 90.0 * k) for c in "YX" for k in range(4)}
LEAVES.update(A=("AB", 0.0), B=("AB", -90.0))


def smooth_loop(points, per=3):
    """A smooth closed curve through points: a Catmull-Rom spline, its tangents scaled by its chords, so that a short
    span beside a long one doesn't overshoot; per points to a span."""
    n, out = len(points), []
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        d0, d1, d2 = (max(1e-6, math.dist(a, b)) ** 0.5 for a, b in ((p0, p1), (p1, p2), (p2, p3)))
        for k in range(per):
            t = k / per
            point = []
            for a, b, c, d in zip(p0, p1, p2, p3):
                m1 = d1 * ((b - a) / d0 - (c - a) / (d0 + d1)) + (c - b)
                m2 = (c - b) + d1 * ((d - c) / d2 - (d - b) / (d1 + d2))
                point.append((2 * t ** 3 - 3 * t * t + 1) * b + (t ** 3 - 2 * t * t + t) * m1
                             + (3 * t * t - 2 * t ** 3) * c + (t ** 3 - t * t) * m2)
            out.append(tuple(point))
    return out


def leaf_outline(grow=0.0, n=4):
    """A leaf's outline about its clover's middle, pointing along +x (its tip nearest the middle): a right angle at the
    tip, its two sides 45 degrees off its axis, rounded corners and a bowed back; grown by grow all round."""
    f = LEAF
    corner = (f["shoulder"], f["half"] - 0.4)
    pts = [(f["tip"], 0.0), (f["tip"] + 0.35, -0.75), (corner[0] - 1.1, -corner[1] + 0.15), (corner[0], -f["half"]),
           (corner[0] + 1.25, -f["half"] + 0.35), (f["back"] - 0.7, -2.2), (f["back"], 0.0)]
    pts += [(x, -y) for x, y in pts[-2:0:-1]]
    out = smooth_loop(pts, n)
    if grow:
        cx = (f["tip"] + f["back"]) / 2 + 0.6
        reach = [math.hypot(x - cx, y) for x, y in out]
        out = [(cx + (x - cx) * (1 + grow / r), y * (1 + grow / r)) for (x, y), r in zip(out, reach)]
    return out


def leaf(m, name, grow=0.0):
    """A leaf's outline where it is on the face."""
    clover, degrees = LEAVES[name]
    (cx, cz), a = m["clovers"][clover], math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - y * s, cz + x * s + y * c) for x, y in leaf_outline(grow)]


def leaf_middle(m, name):
    clover, degrees = LEAVES[name]
    (cx, cz), a, r = m["clovers"][clover], math.radians(degrees), 6.6
    return cx + r * math.cos(a), cz + r * math.sin(a)


# ---- The cartridge, its label to the back ----------------------------------------------------------------------------

CART = dict(width=66.4, height=40.4, thickness=6.0, body=30.6, foot=62.8, label=(-31.3, 31.3, 11.8, 35.3))


def seat(m):
    """The middle of the cartridge's foot, seated: its contacts under the sticker's plate, its top level with the top."""
    return (sum(m["bay"]) / 2, BLOCK_BACK - CART["thickness"] / 2 - 0.2, HEIGHT - 0.4 - CART["height"])


# ---- The screen ------------------------------------------------------------------------------------------------------

SCREEN_PX = (224, 144)
SCALE = 2                         # video pixels a screen pixel


def video_size(m):
    """The window at SCALE pixels a screen pixel, its sides even (H.264's 4:2:0)."""
    x0, x1, z0, z1 = m["window"]
    return tuple(2 * round(d / m["pitch"] * SCALE / 2) for d in (x1 - x0, z1 - z0))


def screen_at(m):
    """The screen's top left pixel in the video. Under the WonderSwan's is the strip its icons light in."""
    w, h = video_size(m)
    top = round(m["screen_top"] / m["pitch"] * SCALE)
    return (w - SCREEN_PX[0] * SCALE) // 2, top if top else max(0, (h - SCREEN_PX[1] * SCALE) // 2)


# ---- The textures ----------------------------------------------------------------------------------------------------

PAD = 4
SHELL = 1024
FACE_BOX = (-65.0, 65.0, -1.0, 75.3)          # x0, x1, z0, z1 of the faces' regions
SHELL_REGIONS = dict(front=(4, 4, 1016, 596), back=(4, 612, 676, 396))
ATLAS = 1024
SURROUND_BOX = (-34.0, 44.5, 7.0, 70.5)
REGIONS = dict(surround=(4, 4, 624, 505), inside=(4, 520, 624, 366), board=(640, 4, 380, 223),
               label=(640, 238, 380, 231), plain=(640, 480, 380, 231), sticker=(4, 898, 560, 92),
               tops=(640, 722, 380, 152))
TOP = 76                                      # a button's top, in `tops`: two rows of five
SWATCH_NAMES = ("leaf", "pill", "power", "surround", "board", "board_dark", "dark", "glow", "liner", "cart", "battery",
                "battery_end", "black", "metal", "gold", "white")
SWATCHES = {n: (656 + 24 * (k % 8), 900 + 24 * (k // 8)) for k, n in enumerate(SWATCH_NAMES)}


def top_region(name):
    k = list(LEAVES).index(name)
    x, y, _, _ = REGIONS["tops"]
    return x + (k % 5) * TOP, y + (k // 5) * TOP, TOP, TOP


# ---- The focused clip's timing (frames at FPS), which the videos follow frame for frame -------------------------------

FPS = 30
LENGTH = 360                      # 12 s
CART_IN = (8, 18, 44, 54)         # it grows above the bay, comes over, drops, is seated
POWER_ON = (64, 68)
BOOT = 70                         # the start-up: the name, landscape
TURN = (112, 134)                 # the console hops round onto its left end
TITLE = 128                       # the game's title, upright
START = 162
GAME = 170
POWER_OFF = (296, 300)
BACK_UP = (306, 326)              # back onto its feet
CART_OUT = (330, 342, 352)

# The presses through the game, in step with the videos: (frame, what it does, frames held). On its left end the
# console's right is up, so the Y clover, now at the left, is the D-pad (Y1 left, Y2 up) and X1 fires.
UPRIGHT = dict(left="Y1", right="Y3", fire="X1")
INPUTS = [(178, "right", 14), (200, "left", 26), (234, "right", 22), (264, "left", 12)]
FIRE = [(182 + 9 * k, "fire", 4) for k in range(12)]


def player_x(f):
    """Where the player's craft is across the upright screen at frame f, in pixels from its middle, by the presses."""
    x = 0.0
    for start, way, held in INPUTS:
        for t in range(start, min(f, start + held)):
            ease = min(1.0, (t - start + 1) / 4)
            x += (2.5 if way == "right" else -2.5) * ease
    return x
