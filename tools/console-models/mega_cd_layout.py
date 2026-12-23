"""The Mega-CD II's measurements (the Sega CD 2 and Japan's Mega-CD 2 are the same mould), shared by mega_cd_print.py (which draws
the printing) and mega_cd.py (which builds the cards), and where each part is in the print. Plain Python: Blender's Python imports it
too. The Mega Drive II beside it is mega_drive2_layout.py's.

Millimetres, in the Mega Drive II's own frame as it sits on the unit: x from the console's middle, y from its middle towards the
back, z up from its underside; the table is at TABLE. How they were measured is in mega_drive2_layout.py; the lid's hinge is from
two photographs of open ones, one European and one Japanese, their cameras solved from the same points: both put it 44 to 46
degrees open, turning about a point 16 mm behind it.

- BASE: the tray both units stand on: its outline at the seam, the facet under that, the rim's round. rim_z: how high the rim's top
  is, low in front and along the Mega Drive, sweeping up along the right side to the tower's back.
- TOWER: the drive's own case on the tray, as columns round its wall: the wall's place, the place where its top edge is reached, and
  how much of a facet (1) or a round (0) is between them: the wide facet across its front with ACCESS and OPEN, and the rounds.
- LID, OPENING: the lid's outline and the hole's; HINGE, OPEN: the point it turns about and how far. case_z: the top they share.
- SCOOP and BOWL: the glossy lens-shaped finger rest on the lid and the hollow in it; BAND: the line across the lid's back.
- WELL, SPINDLE: what is under the lid.
"""

import math

import mega_drive2_layout as MD
import mega_drive_layout as MD1

TABLE = -36.5
along, straight = MD.along, MD.straight

BASE = [(-88.8, -109.2), (60.0, -109.2), (130.0, -109.2), (165.0, -109.3), (200.0, -109.4), (213.8, -108.5), (225.3, -106.5),
        (236.4, -103.0), (246.8, -97.8), (254.5, -92.6), (261.1, -86.9), (269.5, -76.7), (276.6, -63.8), (281.6, -48.0),
        (283.9, -31.0), (284.6, -14.0), (284.7, 4.0), (284.7, 30.0), (284.7, 60.0), (284.7, 94.6)] + [
    (267.7 + 17.0 * math.cos(math.radians(a)), 94.6 + 17.0 * math.sin(math.radians(a))) for a in (18, 36, 54, 72, 90)] + [
    (240.0, 111.6), (190.0, 111.6), (150.0, 111.6), (128.0, 111.6), (120.0, 111.6), (112.0, 111.6), (104.0, 111.6), (60.0, 111.6),
    (0.0, 111.6), (-94.0, 111.6)] + [
    (-94.0 - 16.0 * math.sin(math.radians(a)), 95.6 + 16.0 * math.cos(math.radians(a))) for a in (22, 45, 67, 90)] + [
    (-110.0, 60.0), (-110.0, 0.0), (-110.0, -60.0), (-110.0, -92.4)]
BASE_SEAM = (-12.3, -11.7)
BASE_FOOT = (13.0, -34.5)                    # how far in the bottom's edge is, and its height
FLOOR = -1.8


def rim_z(x, y):
    """The rim's top at a place on the outline."""
    ramp = lambda t: min(1.0, max(0.0, t)) ** 2 * (3 - 2 * min(1.0, max(0.0, t)))  # noqa: E731
    if x > 240.0 and y < 95.0:
        return 2.7 + 11.5 * ramp((y + 62.0) / 58.0)
    if y > 100.0:
        return 2.7 + 11.5 * ramp((x - 105.0) / 14.0)
    return 2.7 if y < -92.0 else FLOOR + 0.2 if x < 0 else 14.2


# (wall x, y), (top edge x, y), facet: anticlockwise from the front's left corner, all the way round.
TOWER = [((111.4, -62.0), (119.4, -61.0), 0.0), ((111.7, -73.0), (119.8, -70.0), 0.0), ((113.2, -82.5), (121.2, -76.5), 0.2),
         ((116.8, -90.5), (124.6, -80.6), 0.6), ((122.8, -97.0), (130.2, -82.6), 0.95), ((131.0, -101.6), (137.0, -82.7), 1.0),
         ((141.6, -104.4), (146.0, -82.4), 1.0), ((157.0, -105.4), (160.0, -82.4), 1.0), ((176.0, -105.6), (177.0, -82.4), 1.0),
         ((197.0, -105.5), (195.0, -82.4), 1.0), ((213.0, -104.3), (208.0, -81.8), 1.0), ((226.0, -101.4), (219.0, -79.6), 1.0),
         ((237.0, -97.2), (228.5, -75.9), 1.0), ((247.0, -91.6), (237.6, -71.0), 1.0), ((256.0, -84.2), (246.6, -63.6), 1.0),
         ((263.8, -75.6), (254.0, -55.0), 0.97), ((270.6, -64.8), (260.8, -46.0), 0.88), ((275.8, -51.8), (266.0, -35.0), 0.66),
         ((279.0, -37.8), (269.5, -23.5), 0.38), ((280.7, -22.0), (270.0, -11.0), 0.15), ((281.4, -5.0), (270.2, 0.0), 0.03),
         ((281.6, 14.0), (270.3, 16.0), 0.0), ((281.7, 40.0), (270.3, 40.0), 0.0), ((281.7, 70.0), (270.3, 70.0), 0.0)]
TOWER_BACK, TOWER_CORNERS = 107.8, (13.0, 11.0)      # its back wall, and its back corners' radii: right, left
TOWER_ROLL = dict(back=17.0, side=12.0, left=8.0)     # how big its top edge's round is
FACET_FOOT = 15.2                            # the facet's lower edge, in front

def rounder(points, first, last):
    """A closed outline with a point more between each two from first to last, on a smooth curve through them."""
    out, n = [], len(points)
    for i, p in enumerate(points):
        out.append(p)
        if first <= i < last:
            a, b, c, d = points[i - 1], p, points[(i + 1) % n], points[(i + 2) % n]
            out.append(tuple((9 * (u + v) - s - t) / 16 for s, u, v, t in zip(a, b, c, d)))
    return out


LID = [(124.4, 20.0), (124.4, -6.0), (124.9, -28.0), (126.6, -44.0), (131.0, -54.4), (138.0, -61.8), (147.0, -66.0), (158.0, -67.9),
       (172.0, -68.9), (188.0, -69.4), (202.0, -69.1), (214.0, -67.3), (225.0, -63.6), (235.0, -58.4), (244.5, -51.2), (252.4, -42.4),
       (258.8, -31.6), (263.2, -19.6), (266.0, -6.0), (267.2, 8.0), (267.5, 24.0), (267.5, 40.0), (267.4, 56.0), (267.0, 66.0),
       (264.9, 71.8), (259.6, 74.8), (245.0, 76.0), (220.0, 77.0), (196.0, 77.3), (172.0, 77.0), (147.0, 76.0), (132.2, 74.8),
       (126.8, 71.8), (124.7, 66.0), (124.4, 56.0), (124.4, 40.0)]
LID = rounder(LID, 1, len(LID) - 3)
GAP = 2.3                                    # between the lid and its hole
SKIRT = 6.5                                  # how deep the lid's edge is
HINGE, OPEN = (92.8, 37.0), 44.5             # y and z of what it turns about; degrees
BAND = [(124.4, 49.2), (150.0, 49.9), (196.0, 50.4), (242.0, 49.9), (267.5, 49.2)]
SCOOP = [(178.7, -52.0), (180.6, -56.6), (184.6, -59.2), (194.0, -60.1), (206.0, -58.9), (219.0, -55.4), (231.0, -49.4), (241.0, -41.0),
         (248.6, -30.6), (254.0, -18.6), (257.0, -7.0), (257.6, 0.6), (255.8, 5.4), (251.0, 7.4), (244.6, 6.0), (232.0, 0.8),
         (217.0, -7.4), (203.0, -18.6), (191.6, -31.4), (183.0, -43.4)]
SCOOP = rounder(SCOOP, 0, len(SCOOP))
BOWL = dict(at=(221.6, -30.4), long=30.0, wide=14.2, turn=38.5, deep=4.6)
DOTS = [(217.7, -38.3), (221.6, -35.3), (225.5, -32.2), (229.4, -29.1)]
VENT = dict(x=(132.6, 258.8), y=89.4, foot=57.0, ribs=31, width=2.7)     # foot: how far round the back's edge it goes, degrees
WELL = dict(at=(198.0, 11.0), r=65.5, ledge=25.0, floor=14.5)
SPINDLE = dict(r=15.6, plate=12.4, hub=7.2, z=20.6)
SLED = dict(half=17.5, back=71.0, z=16.0, slot=(5.0, 20.0, 66.0), lens=(0.0, 27.5))
DISC = dict(r=60.0, hole=7.5, thick=1.2)
ACCESS = dict(at=(145.6, -95.2), size=(5.6, 2.6))
OPENER = dict(well=[(254.0, -62.8), (255.6, -65.0), (260.2, -65.6), (266.0, -64.4), (268.6, -62.9), (270.4, -60.6), (273.0, -55.5), (275.0, -50.6),
                    (275.1, -48.2), (273.4, -46.6), (270.2, -46.2), (267.1, -46.8), (264.7, -48.0), (262.4, -50.4), (259.6, -54.4), (256.0, -58.8)],
              at=(265.6, -56.2), turn=62.0, size=(14.5, 9.5), slide=2.6)
SOCKETS = dict(x=(4.0, 82.0), z=(-22.4, -4.6), places=(69.0, 48.8, 31.0, 17.0), at=-7.6)

LOGOS = dict(segacd=(160.4, 234.4, 54.4, 66.8), marks=(182.6, 255.6, 23.0, 31.8), compact=(145.8, 168.4, -44.4, -32.8),
             band=(131.6, 261.6, 56.8, 71.2), jp2=(127.0, 171.0, -14.2, 12.6), jpsega=(239.6, 262.2, 36.0, 44.4), jpcompact=(188.8, 211.4, -4.0, 7.6))
LABEL = (170.5, 229.5, -27.2, -15.0)         # the notice in the well


def case_z(x, y):
    """The lid's top and the tower's round it: crowned from side to side, falling to the front."""
    edge = along([(-84.0, 33.3), (-69.0, 35.4), (-50.0, 37.0), (-30.0, 38.2), (0.0, 39.2), (50.0, 40.0), (76.0, 40.2), (91.0, 38.8)], y)
    crown = along([(-84.0, 0.4), (-69.0, 0.9), (-50.0, 3.0), (-30.0, 4.4), (0.0, 5.1), (50.0, 5.0), (76.0, 4.5), (91.0, 2.8)], y)
    return edge + crown * max(-0.4, 1.0 - ((x - 196.0) / 71.5) ** 2)


def bowl_z(x, y):
    """The lid's top with the finger rest's hollow in it."""
    b = BOWL
    a = math.radians(b["turn"])
    dx, dy = x - b["at"][0], y - b["at"][1]
    u, v = (dx * math.cos(a) + dy * math.sin(a)) / b["long"], (dy * math.cos(a) - dx * math.sin(a)) / b["wide"]
    r2 = u * u + v * v
    # steeper at its far side, where a finger pulls
    return case_z(x, y) - 0.25 - (b["deep"] * (1.0 - r2) * (1.0 + 0.4 * v) if r2 < 1.0 else 0.0)


# ---- The print ---------------------------------------------------------------------------------------------------------
ATLAS = 1024
REGIONS = dict(words=(0, 0, 1016, 154), words_eu=(0, 0, 1016, 57), band=(0, 158, 980, 109), genesis=(0, 158, 760, 112), segacd=(0, 274, 740, 124),
               marks=(0, 274, 730, 88), jpsega=(0, 274, 339, 126), compact=(764, 274, 248, 128), sega=(0, 404, 400, 122), input=(404, 404, 280, 99),
               rear=(688, 404, 290, 119), ports=(404, 530, 484, 146), sockets=(0, 530, 390, 89), label=(0, 624, 390, 80), jp2=(0, 708, 512, 312))
SWATCHES = {name: (560 + 36 * (k % 8), 780 + 36 * (k // 8)) for k, name in enumerate(
    ("body", "gloss", "dark", "red", "blue", "maroon", "pale", "lit", "unlit", "steel", "lens", "felt"))}
# A black part's swatch is its brightest: the light baked into the vertex colours takes it down to black.
COLOURS = dict(body="#7C7F86", gloss="#9EA3AC", dark="#070708", red="#D42A22", blue="#5570C8", maroon="#8E2437", pale="#C9CACB", lit="#FF4A2C",
               unlit="#55575C", steel="#B4BCC0", lens="#7A5A3C", felt="#2A2B2E")
MEDIA = 512                                  # the disc's label is its own image

YAW, PITCH = -5.0, 50.0
# What the glossy parts reflect: the first of the Mega Drive's two softboxes, and a strip in front, along the bar and the ring's front edge.
LAMPS = MD1.LAMPS + (((0.0, -0.04, 1.0), 0.13, 70.0),)     # and what lights the satin ones: one more, in front, for the facet
BOXES = MD1.BOXES[:1] + (((0.0, 0.69, 0.72), 0.972, 0.62),)
FPS = 30
LENGTH = 300                                 # 10 s
