"""The Nintendo 64's measurements, shared by n64_print.py (which draws its printing), n64.py (which builds it),
n64_pad.py (its controller) and the 64DD's scripts. Plain Python: Blender's Python imports it too.

The Nintendo 64 (1996), 260 mm wide, 188 deep and 70 high, and its controller, 160 x 155 mm. Millimetres: x from the
console's middle (left to right), y back from its front, z up from the table.

Measured from photographs, scaled by the width Nintendo gives (260 mm): two from above (Retro Upgrades' and an eBay
seller's of charcoal ones), one from in front (Gametrog's), and Evan-Amos's from the front left and the back left on
Wikimedia Commons. One adjustment solved the five cameras and 24 landmarks' places together, within 0.5 mm;
edges were then read off pairs of photographs. The height comes out at 70 mm, as the Science Museum Group measured its
own (2009-5047), not the 73 Nintendo gives. The underside's and the pods' plan is from Evan-Amos's photograph of the
bottom. The controller's plan is from his photograph of it from above, its heights from four others solved the same way.

The console: the top is one curved sheet (top_z). Its front edge is an S-curve either side, low and level at the corners
(52) and domed in the middle (68), and the dome runs back over the memory expansion's lid to a lip (LIP), where it drops
in a crescent-shaped cliff to the vents. Behind it a panel runs to the back between two creases (LIP goes on along
them): a shallow valley (panel_z), 4 mm deep, with the cartridge slot across it. Outside the creases the sheet is nearly
flat, rising a little to the back. The walls lean in; the front bows out (front_y) and the sides close in towards the
back (side_x). The two front corners stand on round pods that stick out past the walls and run back along the sides to
nothing (POD); there are none at the back. A seam runs all round (SEAM).

Two textures: `print` (REGIONS: the top from above, swatches) and `media` (MEDIA: the window, the controller from above,
the cartridge's label, a made-up game, Odyssey). A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH, HEIGHT = 260.0, 195.0, 70.4                 # DEPTH is what `top` shows: the back's edge is at 192
SEAM = (27.1, 27.9)                                       # the seam's groove
BOTTOM = 8.8                                              # the body's underside; the pods' feet and two domes stand on 0
ROUND = 2.6                                               # the top edge's rounding
WAIST = 47.0                                              # below it the walls are plain; above, they end in the top's edge

# The top's front edge, by |x|, and how much its dome rises on the way back to the lip.
FRONT_EDGE = [(0.0, 67.7), (10.0, 67.5), (20.0, 66.8), (30.0, 65.4), (40.0, 62.9), (50.0, 59.2), (60.0, 55.7),
              (70.0, 53.4), (80.0, 52.3), (90.0, 51.9), (120.0, 51.9)]
RISE = 2.7

# The dome's lip, from the middle to where it dies away (its first 7 points), then the crease on to the back's edge; the
# cliff's foot, where the vents start.
LIP = [(0.0, 82.4), (6.0, 82.5), (17.5, 83.9), (31.7, 87.0), (42.0, 91.6), (48.7, 97.8), (55.0, 107.4), (59.2, 117.5),
       (64.0, 137.9), (68.0, 157.3), (70.4, 175.5)]
CREASE_X = 73.0
FOOT = [(0.0, 85.8), (8.0, 86.1), (15.0, 87.2), (26.2, 90.5), (37.0, 94.8), (45.3, 101.2), (50.2, 110.6)]
VENTS = dict(pitch=5.44, half=1.36, count=19, back=110.6, depth=7.0)

SLOT = dict(back=151.0, inner=146.0, front=126.4, half=61.8, z=50.8, bottom=36.0, seam=136.0, top=51.6, cross=36.6)
LOGO = dict(at=(0.0, 172.0), size=(35.2, 8.5))

LID = dict(x=29.5, y=(22.6, 62.2), r=7.0, latch=(6.9, 56.8, 62.2), dots=[-9.8, -3.2, 3.2, 9.8], dots_y=51.7, text_y=30.0)
POWER = dict(at=(-64.0, 44.9), hole=(16.9, 33.8), dish=(20.2, 25.6, 69.6), knob=(15.8, 29.2), travel=3.9)
RESET = dict(at=(63.8, 42.4), hole=(16.9, 30.7), dish=(20.2, 25.4, 69.5), knob=(15.9, 29.7))
MARKS = dict(on=(-76.9, 49.1), off=(-77.0, 45.2))          # their dots; the words to their left

PORTS = dict(x=(-64.4, -36.2, 36.2, 64.4), z=27.6, r=11.3, proud=1.7)
WINDOW = [(24.2, 55.6), (23.7, 58.8), (21.4, 60.7), (17.0, 61.5), (9.0, 62.6), (0.0, 63.0), (-9.0, 62.6), (-17.0, 61.5),
          (-21.4, 60.7), (-23.7, 58.8), (-24.2, 55.6), (-22.0, 46.0), (-19.8, 38.4), (-18.2, 35.4), (-15.2, 33.7),
          (-8.0, 32.3), (0.0, 31.7), (8.0, 32.3), (15.2, 33.7), (18.2, 35.4), (19.8, 38.4), (22.0, 46.0)]
WINDOW_VIEW = (-26.0, 26.0, 31.0, 64.0)                    # what `window` shows: left, right, bottom, top
WORDMARK = dict(left=-17.1, right=19.6, bottom=53.6)       # NINTENDO 64, in the window
LIGHT = dict(at=(0.0, 17.8), size=(12.6, 4.0))             # the power light

# The pods: the right one's outline from the front wall round to where it dies away on the side (its top edge's), its
# top's height at that edge and at the wall's foot, its foot (middle, radius).
POD = dict(edge=[(82.0, 16.0), (83.7, 13.0), (88.0, 9.4), (94.8, 6.5), (102.8, 5.1), (112.7, 6.9), (120.5, 11.3),
                 (125.8, 16.9), (129.0, 25.7), (130.0, 33.4), (129.2, 42.0), (126.4, 53.7), (122.2, 73.6),
                 (116.5, 93.0)], inner=[(106.0, 91.0), (95.0, 62.0), (82.0, 32.0)], top=35.6, rise=3.8,
           foot=(101.7, 34.0, 25.8), groove=(7.2, 8.0))
DOMES = dict(at=(82.8, 164.0), r=14.6)                     # under the back's corners

SIDE_VENTS = dict(y=[100.7 + 5.22 * k for k in range(14)], z=(9.4, 22.7), half=1.15)

# The back, seen from in front (x still left to right): the power supply's bay and the A/V socket's, each its ends, its
# bottom and top and how deep; the power supply's plug.
BACK = dict(bay=(-86.7, 24.9, 10.6, 44.2, 42.0), out=(46.6, 87.6, 10.6, 33.6, 13.0), plug=(-81.0, -67.0, 15.0, 23.4))

CART = dict(size=(116.0, 18.0, 75.0), arch=9.0, label=(66.0, 50.0), inserted=28.0)   # w, t, h (at its ends); its top's
                                                                                     # rise; the label's size

# The controller, in its own frame: the origin under the stick's middle, y away from the player, z from the prongs' tips.
# `plate`: the face's edge, its right half from the back's middle round to the middle prong's tip; `grip`: the right
# prong's sections, (y, inner x, outer x, bottom, top); `head`: the raised block at the back, its corner on the back's
# edge, where its chamfer's foot meets that edge, where both die away, and its height; `block`: the memory pak's housing
# under it (half its width, front, back, bottom).
PAD = dict(plate=[(0.0, 83.6), (8.0, 83.2), (16.0, 81.9), (24.6, 79.8), (29.2, 77.9), (30.7, 75.6), (33.6, 70.6),
                  (36.0, 69.6), (46.0, 68.8), (55.0, 67.4), (62.0, 64.4), (67.4, 58.8), (71.4, 52.6), (74.4, 45.0),
                  (75.8, 37.0), (75.8, 29.2), (72.6, 21.2), (66.4, 15.0), (57.6, 10.6), (47.3, 8.4), (36.0, 6.9),
                  (30.0, 4.6), (25.6, 0.8), (23.0, -4.0), (21.6, -9.0), (19.6, -21.8), (17.0, -36.2), (13.9, -48.8),
                  (9.6, -60.6), (5.4, -67.0), (0.0, -69.6)],
           grip=[(20.0, 50.0, 77.4, 4.0, 37.6), (13.0, 45.0, 78.8, 0.0, 37.0), (6.0, 45.4, 79.8, -3.0, 34.4),
                 (0.0, 48.4, 79.9, -4.0, 31.2), (-8.0, 50.6, 79.4, -4.0, 26.6), (-16.0, 53.0, 78.2, -3.4, 21.8),
                 (-24.0, 55.6, 76.4, -2.4, 17.0), (-31.0, 58.0, 74.2, -1.0, 12.8), (-36.0, 60.8, 71.4, 0.8, 9.2),
                 (-38.4, 63.6, 68.6, 2.6, 6.6), (-39.2, 65.4, 66.8, 3.8, 5.0)],
           prong=[(5.0, 43.2), (-9.0, 42.4), (-21.0, 40.6), (-36.0, 37.4), (-49.0, 32.2), (-60.0, 24.2), (-69.6, 13.4)],
           face=45.4, edge=41.0, head=((30.4, 76.4), (33.6, 70.6), (26.2, 44.6), 47.6), block=(31.0, 46.0, 80.5, -13.0),
           shoulder=[(33.0, 69.0), (33.0, 72.3), (48.3, 70.6), (55.3, 68.7), (63.6, 64.6), (64.6, 62.6), (62.0, 58.0)],
           shoulder_z=(21.0, 35.6),
           stick=dict(ring=16.8, hole=9.6, cap=7.6, top=54.4), dpad=((-49.6, 36.3), 12.4, 9.0), dpad_dish=16.8,
           start=((0.4, 32.0), 5.7), a=((42.0, 21.6), 6.2), b=((30.6, 32.9), 6.2),
           c=dict(up=(53.8, 51.3), left=(44.4, 42.3), right=(63.3, 42.0), down=(54.0, 32.9)), c_r=4.7,
           logo=((0.0, 65.8), (35.2, 8.1)), tilt=6.4, at=(24.0, -112.0, 13.0),
           lead=[(-14.0, -10.0, 26.0), (-38.0, -16.0, 6.0), (-50.0, -46.0, 3.0), (-63.0, -58.0, 14.0)])
PAD_VIEW = (-81.0, 81.0, -72.0, 85.0)                      # what `pad` shows: left, right, bottom, top

COLOURS = dict(case="#464649", controller="#969698", print="#FFFFFF")

REGIONS = dict(top=(0, 0, 1024, 768))
SWATCHES = {name: (20 + 36 * (k % 12), 800 + 36 * (k // 12)) for k, name in enumerate((
    "case", "lower", "line", "black", "vent", "inside", "flap", "ring", "hole", "lit", "unlit", "cart", "foot", "cable",
    "plug", "nose", "knob"))}
MEDIA = dict(pad=(0, 0, 748, 725), window=(0, 733, 440, 279), label=(448, 733, 384, 291))

FPS = 30
LENGTH = 240                 # 8 s


# ---- The top's surface -----------------------------------------------------------------------------------------------

def curve_at(points, t):
    """A smooth curve through (t, value) points (cubic Hermite, its slopes from its neighbours')."""
    t = min(max(t, points[0][0]), points[-1][0])
    i = next((k for k in range(1, len(points) - 1) if t <= points[k][0]), len(points) - 1)

    def slope(k):
        a, b = points[max(k - 1, 0)], points[min(k + 1, len(points) - 1)]
        return (b[1] - a[1]) / (b[0] - a[0])
    (t0, v0), (t1, v1) = points[i - 1], points[i]
    h = t1 - t0
    s = (t - t0) / h
    return ((2 * s ** 3 - 3 * s ** 2 + 1) * v0 + (s ** 3 - 2 * s ** 2 + s) * h * slope(i - 1)
            + (3 * s ** 2 - 2 * s ** 3) * v1 + (s ** 3 - s ** 2) * h * slope(i))


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def top_z(x, y):
    """The sheet's height outside the creases: the front edge's S-curve carried back, its dome rising to the lip, its
    sides to the back."""
    x = abs(x)
    dome = RISE * (y - 9.0) / 73.0 * (1 - ease((x - 10.0) / 35.0))
    back = max(0.0, (y - 30.0) / 160.0) ** 1.5
    return curve_at(FRONT_EDGE, x) + dome + (4.2 * ease((x - 30.0) / 30.0) - 0.08 * max(0.0, x - 78.0)) * back


def crease_x(y):
    """Half the panel's width at y."""
    line = sorted((b, a) for a, b in LIP[5:]) + [(back_y(CREASE_X), CREASE_X)]
    return curve_at(line, y)


def panel_z(x, y):
    """The panel's height between the creases: a valley, its front curving up under the lip where the vents are."""
    t = min(1.0, max(0.0, (y - VENTS["back"]) / 80.0))
    middle, wide = 54.6 - 1.5 * t, crease_x(max(y, VENTS["back"]))
    side = top_z(wide, max(y, VENTS["back"]))
    up = 7.6 * (max(0.0, VENTS["back"] - y) / 24.8) ** 2
    return middle + (side - middle) * (x / wide) ** 2 + up


# ---- The plan --------------------------------------------------------------------------------------------------------

def front_y(x, up=0.0):
    """The front wall's plan, bowed; up: 0 at the seam to 1 at the top's edge, where it leans back a little."""
    return 9.5 + 3.2 * (x / 84.0) ** 2 + 0.8 * up


def side_x(y, up=0.0):
    """Half the console's width at y."""
    return (117.3 - 0.046 * (y - 90.0)) * (1 - up) + (115.7 - 0.0425 * (y - 40.0)) * up


def back_y(x):
    """The back's plan, bowed a little."""
    x = abs(x)
    return 192.2 - 2.0 * (x / CREASE_X) ** 2 if x <= CREASE_X else 190.2 - 0.07 * (x - CREASE_X)
