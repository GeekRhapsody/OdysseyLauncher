"""The V.Smile card's measurements, shared by vsmile_print.py (which draws its printing) and vsmile.py (which builds it).
Plain Python: Blender's Python imports it too.

VTech's first V.Smile TV Learning System (2004, model 6122) and its joystick. Seven photographs' cameras were solved together with the console's
points: Vtech_Vsmile_French_version.JPG and the see-through "Special Edition" one on Wikimedia Commons, VTech's own picture of the set and an owner's
photograph on Flickr, and three stills of owners' videos (points' medians 1 to 2 pixels). Its scale is the Smartridge's edge connector, 2.54 mm a
contact, and the 3.2 mm pins of the plugs lying on it in one photograph: they agree to about 4%. The joystick was solved from four photographs of
one, and its size from the console's solved camera in a still where it lies beside it.

Millimetres: x from the console's middle (left to right), y back from just before its front, z up from the table. The joystick has its own frame:
ENTER's middle the origin, its cable's end up (y), z up from the table; the joystick's base swings round it to either hand.

The console is a puffy body whose four sides are waves (outline()), its foot and its top rounded over (inset()); the blue panel lies on its front
and folds back under the pocket; a smoked lid covers the back half of its top and folds down behind; it stands on four egg-shaped feet.

One texture (ATLAS square, REGIONS, each a VIEWS rectangle in millimetres): `front` (the panel from the front), `lid` (from above), `top` (the word
over RESTART), `pad` (the joystick's plate from above, with ENTER, whose lit buttons are swatches), `cart` (the Smartridge's face), and SWATCHES.
"""

import math
import os
import re

HALF, WAVE, SIDE_PITCH, SIDE_MIDDLE = 113.4, 3.2, 66.6, 122.6     # the sides: half the width at their mean, the wave's depth, its pitch, the middle bulge's y
FRONT, FRONT_WAVE, FRONT_PITCH = 15.6, 4.4, 78.0
BACK, BACK_WAVE, BACK_PITCH = 219.8, 4.0, 79.0
TOP, ROUND, SHOULDER = 95.6, 17.0, 78.6                            # its top, the radius it rounds over with, where that starts
BOTTOM, TUCK, WAIST = 16.0, 15.0, 46.0                             # its foot, how far its sides tuck in under it, where that starts
SEAM = 48.0

FEET = dict(at=((-84.0, 42.0), (84.0, 42.0), (-84.0, 192.0), (84.0, 192.0)), long=26.0, wide=22.5, height=17.0)

PANEL = dict(x=103.0, low=19.5, high=79.0, r=(9.0, 6.0), out=0.8)
POCKET = dict(x=45.0, back=42.0, floor=60.3, fold=44.5, edge=54.3, lip=29.8)   # the fold: where the panel turns back, and the height it ends at
FLAP = dict(x=42.6, y=(30.2, 41.7), front=62.3, thick=1.3, well=44.0)
SCOOP = dict(at=(0.0, 14.6, 111.2), r=37.5)                         # the finger's dish behind the Smartridge: a ball's
LID = dict(x=89.3, front=98.9, r=14.0, out=1.5, notch=(14.0, 5.0), fall=78.0)   # its notch: half its width, how far it cuts in; how far it folds down behind, degrees
DISH = dict(at=(0.0, 101.9, 116.0), r=24.0)                         # the finger's dish under the notch: a ball's
RESTART = dict(at=(-76.0, 53.8), r=11.0, height=2.4, word=15.0)
SUN = dict(at=(83.9, 57.3), r=9.6, bezel=12.4)
MOON = dict(at=(66.8, 41.0), r=7.2, bezel=9.9)
PORTS = dict(x=(-85.2, -64.8), z=41.2, recess=(-75.0, 40.7, 11.5, 9.2), depth=8.0, socket=5.6)   # their recess: its middle, its two rounds out from it, their radius
LOGO = dict(v=(-37.4, 47.8), sub=34.9, mascot=(27.6, 44.6), vtech=(-93.3, 75.6), players=54.4)

# The Smartridge: width, thickness, its body's height to its crests, its tongue's (width, thickness, height); its waves' depth; its label.
CART = dict(size=(84.0, 12.0, 75.6), tongue=(72.5, 8.4, 12.3), dip=2.9, r=13.0, label=(-38.6, 38.2, 19.4, 64.0), at=(0.0, 35.2, 60.7))

# The joystick, in its own frame.
PAD = dict(r=65.0, toe=18.9, toes=((-45.7, 49.5, "red"), (-16.5, 64.4, "yellow"), (16.5, 64.4, "blue"), (45.7, 49.5, "green")), plate=(47.0, 15.9),
           top=41.0, side=19.0, seam=12.0, button=11.2, enter=36.6, ring=(37.4, 46.2),
           small=((-45.9, -31.1, 5.9), (-32.7, -43.9, 5.9)), zone=(-0.6, -52.4, 14.8, 8.0))
STICK = dict(away=117.0, r=54.3, seam=12.0, side=17.0, hole=12.6, top=41.0, neck=21.0, ripple=0.9, ball=(25.0, 19.8), middle=81.0, shaft=6.2)
SET = dict(at=(-44.0, -94.0), turn=20.0, swing=-7.0)                # where it lies before the console, its turn, and the base's swing about it
# The way the cord runs from the pad to the plug, its slack looped beside it.
CORD = ((-76.0, -6.0, 15.0), (-81.0, 6.0, 3.5), (-98.0, 9.0, 2.4), (-114.0, -2.0, 3.5), (-113.0, -18.0, 17.0), (-101.0, -26.0, 31.0))

YAW, PITCH = -21.0, 42.0


def outline(inset=0.0, corner=9):
    """The body's plan, (x, y) anticlockwise from its front's middle, brought in by inset square to itself."""
    wave = lambda at, pitch: math.cos(2 * math.pi * at / pitch)
    front, back = FRONT_PITCH, BACK_PITCH
    near, far = SIDE_MIDDLE - SIDE_PITCH, SIDE_MIDDLE + SIDE_PITCH
    out = HALF + WAVE
    half = [(x, FRONT - FRONT_WAVE * wave(x, front)) for x in _run(0.0, front, 15)]
    low, y0 = half[-1][1], near
    half += [(front + (out - front) * math.sin(a), y0 - (y0 - low) * math.cos(a)) for a in _run(0.0, math.pi / 2, corner)[1:]]
    half += [(HALF + WAVE * wave(y - SIDE_MIDDLE, SIDE_PITCH), y) for y in _run(near, far, 22)[1:]]
    high = BACK + BACK_WAVE
    half += [(back + (out - back) * math.cos(a), far + (high - far) * math.sin(a)) for a in _run(0.0, math.pi / 2, corner)[1:]]
    half += [(x, BACK + BACK_WAVE * wave(x, back)) for x in _run(back, 0.0, 14)[1:]]
    loop = half + [(-x, y) for x, y in reversed(half[1:-1])]
    return [(x - nx * inset, y - ny * inset) for (x, y), (nx, ny) in zip(loop, normals(loop))]


def _run(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def normals(loop):
    """Each point's outward normal on an anticlockwise loop."""
    out = []
    for k in range(len(loop)):
        (x0, y0), (x1, y1) = loop[k - 1], loop[(k + 1) % len(loop)]
        size = math.hypot(x1 - x0, y1 - y0)
        out.append(((y1 - y0) / size, (x0 - x1) / size))
    return out


def inset(z):
    """How far the side stands in from the widest outline at a height."""
    if z > SHOULDER:
        return ROUND - math.sqrt(max(0.0, ROUND ** 2 - (z - SHOULDER) ** 2))
    if z < WAIST:
        return TUCK * (1 - math.sqrt(max(0.0, 1 - ((WAIST - z) / (WAIST - BOTTOM + 0.4)) ** 2)))
    return 0.0


def front_y(x):
    """The front wall at x, at its widest, within the waves."""
    return FRONT - FRONT_WAVE * math.cos(2 * math.pi * x / FRONT_PITCH)


def lid_front():
    """The lid's front edge from its right side to its left, round its corners and in at its notch: (x, y)."""
    x, y, r = LID["x"], LID["front"], LID["r"]
    half, deep = LID["notch"]
    corner = [(x - r * (1 - math.cos(a)), y + r * (1 - math.sin(a))) for a in [math.pi / 2 * k / 6 for k in range(7)]]
    notch = [(half * (1 - k / 8), y + deep * math.sin(math.pi * k / 16) ** 0.8) for k in range(17)]
    return corner + notch + [(-u, v) for u, v in reversed(corner)]


def fold_y(x):
    """Where the panel ends under the pocket."""
    return min(POCKET["lip"] - 0.8, 25.4 - 5.1 * math.cos(2 * math.pi * x / FRONT_PITCH))


def merged(parts, k):
    """A smooth union's signed distance: parts are (distance function); k how far their corners fill."""
    def distance(x, y):
        d = parts[0](x, y)
        for part in parts[1:]:
            e = part(x, y)
            h = max(k - abs(d - e), 0.0) / k
            d = min(d, e) - h * h * k / 4
        return d
    return distance


def round_at(cx, cy, r):
    return lambda x, y: math.hypot(x - cx, y - cy) - r


def polar(shape, n):
    return [reach(shape, 2 * math.pi * k / n) for k in range(n)]


def bar(x1, half):
    """A bar along x from 0 to x1."""
    return lambda x, y: math.hypot(x - min(max(x, 0.0), x1), max(abs(y) - half, 0.0)) + min(0.0, abs(y) - half)


def reach(distance, angle, far=140.0):
    """How far from the origin a shape's furthest edge is, along an angle."""
    c, s = math.cos(angle), math.sin(angle)
    r = far
    for _ in range(300):
        d = distance(r * c, r * s)
        if d < 0.01:
            return r
        r -= max(0.02, d * 0.8)
        if r <= 0:
            return 0.0
    return r


def eased(line, wide):
    """A shape's reach at even angles, evened out over wide degrees to each side."""
    n = len(line)
    reach_ = range(-math.ceil(2 * wide * n / 360), math.ceil(2 * wide * n / 360) + 1)
    weights = [math.exp(-0.5 * (k * 360 / n / wide) ** 2) for k in reach_]
    return [sum(w * line[(j + k) % n] for k, w in zip(reach_, weights)) / sum(weights) for j in range(n)]


def pad_shape():
    return merged([round_at(0.0, -0.6, PAD["r"])] + [round_at(x, y, PAD["toe"]) for x, y, _ in PAD["toes"]], 7.0)


def plate_shape():
    ring, toe = PAD["plate"]
    return merged([round_at(0.0, 0.0, ring)] + [round_at(x, y, toe) for x, y, _ in PAD["toes"]], 9.0)


def pad_lines(n):
    """The pad's outline and its plate's, how far each is from ENTER's middle at n even angles."""
    return eased(polar(pad_shape(), n), 1.6), eased(polar(plate_shape(), n), 2.6)


def ports_shape():
    """The two sockets' recess, from its middle: two rounds run together."""
    _, _, out, r = PORTS["recess"]
    return merged([round_at(-out, 0.0, r), round_at(out, 0.0, r)], 14.0)


def outlines(name):
    """A word's outlines from vsmile_lettering.svg: closed lines of (x, y down) points, in millimetres."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vsmile_lettering.svg"), encoding="utf-8") as f:
        d = re.search(rf'id="{name}" d="([^"]+)"', f.read()).group(1)
    return [[tuple(float(v) for v in p.split(",")) for p in loop.replace("M", "").split()] for loop in d.split("z") if loop]


COLOURS = dict(orange="#EE741A", floor="#E26C16", line="#D66311", well="#5A2A10", blue="#4A59C0", port="#353F92", dark="#15151F", lid="#491D4A", ripple="#612A62", rim="#331535", restart="#F2562A",
               silver="#BDC1C6", metal="#8E939B", glass="#1C2348", glow="#B9E636", sun="#F9DA3A", yellow="#F8CE2C", word="#FBB41E", sky="#62B0E4", white="#F4F4F6", ball="#7772C4", cord="#7A76C8", cart="#8E8ADA",
               red="#9E1B2A", yellowOff="#B9A41C", blueOff="#1C3C98", green="#137A3C", redOn="#FF4A5C", yellowOn="#FFE94A", blueOn="#5AA8FF", greenOn="#5CF27E", violet="#8C7CC8", tag="#1B2C6E")

ATLAS = 2048
VIEWS = dict(front=(-106.0, 106.0, 14.0, 84.0), lid=(-92.0, 92.0, 92.0, 230.0), top=(-96.0, -56.0, 56.0, 74.0), pad=(-66.0, 66.0, -66.0, 86.0), cart=(-42.5, 42.5, -13.0, 77.0), lit=(0.0, 120.0, 0.0, 24.0))
REGIONS = dict(front=(12, 12, 1484, 490), lid=(12, 526, 1104, 828), top=(1520, 12, 400, 180), pad=(1140, 526, 792, 912), cart=(12, 1378, 612, 648), lit=(664, 1640, 450, 90))
SWATCHES = {name: (680 + 48 * (k % 9), 1400 + 48 * (k // 9)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 270                 # 9 s
