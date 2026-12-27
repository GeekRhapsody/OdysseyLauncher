"""The Nintendo Switch's printing, for switch.py: switch_print.png, the case's whole texture (switch_layout.REGIONS and SWATCHES), and
switch_still.png, the display switched off, which the card shows until its video plays.

The mark on its back is the public domain logo on Wikimedia Commons (switch_logo.svg, its trade mark sign taken off) and the Joy-Con's
Nintendo mark the kits' nintendo_logo.svg; the small print is bars. Run it with the system Python (Pillow, and ImageMagick for the logos):

    python tools/console-models/switch_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import switch_layout as L  # noqa: E402
from dreamcast_print import mask, stamp  # noqa: E402
from ds_lite_print import View  # noqa: E402
from n64_print import coverage  # noqa: E402

BODY, BLACK, KEY, GLASS = L.BODY, L.BLACK, (31, 32, 35), (17, 18, 21)
LINE, PIT, GREY = (26, 27, 30), (9, 10, 11), (150, 151, 158)
DEEP = {"blue": (7, 122, 160), "red": (186, 40, 30)}          # the printing on a Joy-Con: its own colour, darker
TONES = dict(body=BODY, blue=L.BLUE, red=L.RED, key=KEY, blue_well=(4, 62, 82), red_well=(98, 18, 14), pit=PIT, rubber=(50, 51, 54), neck=(15, 16, 18),
             ring=(142, 136, 140), gloss=(22, 23, 26), rail=(36, 37, 41), glass=(10, 10, 14))


def face():
    """The tablet's front: the rim, the line round the glass, the glass, its two notches for the speakers and its brightness sensor."""
    view, g = View(L.REGIONS["face"], L.FACE_VIEW, BODY), L.GLASS
    view.box(-g["half"] - 0.28, g["half"] + 0.28, g["y"][0] - 0.28, g["y"][1] + 0.28, (12, 12, 14), r=g["r"] + 0.28)
    view.box(-g["half"], g["half"], *g["y"], GLASS, r=g["r"])
    for x0, x1 in L.SPEAKERS["x"]:
        view.box(x0, x1, *L.SPEAKERS["y"], (3, 3, 4), r=0.6)
    x, y = L.SENSOR
    view.dot(x, y, 1.7, (30, 24, 24))
    return view.reg


def back():
    """Seen from behind: the logo, the kickstand, the vents, the dock's notch, the small print and the four screws."""
    view = View(L.REGIONS["back"], L.FACE_VIEW, BODY)
    k, (x0, x1), (y0, y1) = L.KICKSTAND, L.KICKSTAND["x"], L.KICKSTAND["y"]
    view.box(-x1, -x0, y0 - 5.0, y1, (45, 46, 50), r=k["r"], line=LINE, width=0.4)
    for a, b in L.BACK_VENTS["x"]:
        view.box(-b, -a, *L.BACK_VENTS["y"], PIT, r=1.5)
        for n in range(int((b - a) / 1.5)):
            for m in range(2):
                view.dot(-b + 1.1 + n * 1.5, L.BACK_VENTS["y"][0] + 1.0 + m * 1.2, 0.36, (40, 41, 44))
    a, b, tall = L.DOCK
    view.box(-b, -a, -1.0, tall, LINE, r=0.5)
    stamp(view.reg, mask("switch_logo.svg", 900), *view.at(0.0, L.LOGO["y"]), L.LOGO["tall"], GREY)
    for wide, y in ((58.0, 17.8), (54.0, 16.3), (40.0, 14.8)):
        view.box(-26.0, -26.0 + wide, y - 0.4, y + 0.4, (92, 93, 99))
    stamp(view.reg, coverage("nintendo_logo.svg", "G", 300), *view.at(-38.0, 16.4), 3.6, GREY)
    for x in (34.0, 41.0):
        view.box(x, x + 5.6, 14.6, 18.4, (110, 111, 117), r=0.4)
    for x, y in ((-79.6, 96.6), (79.6, 96.6), (-79.6, 2.6), (79.6, 2.6)):
        view.dot(x, y, 1.35, PIT)
    return view.reg


def joycon_back(name, colour):
    """A Joy-Con's back, seen from behind: its mark and small print along the rail's side, and its four screws."""
    view, ink = View(L.REGIONS[name], (0.0, 33.3, 0.0, 99.8), getattr(L, colour.upper())), DEEP[colour]
    inner = (lambda d: d) if colour == "blue" else (lambda d: 33.3 - d)                         # d from the rail's side
    logo = coverage("nintendo_logo.svg", "G", 300).rotate(90 if colour == "blue" else -90, expand=True)
    stamp(view.reg, logo, *view.at(inner(8.2), 71.0), 17.0, ink)
    for y0, y1, d0, d1 in ((14.0, 59.0, 3.0, 3.7), (14.0, 40.0, 4.6, 5.3)):
        view.box(*sorted((inner(d0), inner(d1))), y0, y1, ink)
    for y0, tall in ((14.0, 3.4), (20.4, 5.6), (29.0, 5.2), (37.2, 4.2), (44.0, 6.4), (53.4, 5.6)):
        view.box(*sorted((inner(6.6), inner(10.6))), y0, y0 + tall, ink, r=0.5)
    for d, y in ((4.6, 5.0), (27.6, 8.6), (28.0, 78.0), (3.4, 96.0)):
        view.dot(inner(d), y, 1.5, PIT)
    return view.reg


def top():
    """Seen from above, its front at the foot: the gaps round POWER and the volume rocker, the vents, the jack and the card's door."""
    view, p, v = View(L.REGIONS["top"], L.EDGE_VIEW, BODY), L.POWER, L.VOLUME
    view.dot(p["x"], p["z"], p["r"] + 0.35, PIT)
    view.box(v["x"][0] - 0.35, v["x"][1] + 0.35, v["z"][0] - 0.35, v["z"][1] + 0.35, PIT, r=2.6)
    (x0, x1), (z0, z1), n = L.VENTS["x"], L.VENTS["z"], L.VENTS["count"]
    view.box(x0 - 3.0, x1 + 3.0, z0 - 0.4, z1 + 1.6, None, r=2.0, line=LINE, width=0.3)
    step = (x1 - x0) / n
    for k in range(n):
        a = x0 + k * step + 0.4
        view.box(a, a + step - 0.8, z0, z1, PIT, r=2.0 if k in (0, n - 1) else 0.5)
        for q in range(1, 6):
            view.box(a + q * step / 6.4 - 0.12, a + q * step / 6.4 + 0.12, z0 + 0.4, z1 - 0.4, (46, 47, 51))
    x, z, r = L.JACK
    for radius, tone in ((r + 1.0, LINE), (r + 0.5, (70, 71, 75)), (r, PIT)):
        view.dot(x, z, radius, tone)
    c = L.CARD
    view.box(c["x"][0] - 0.3, c["x"][1] + 0.3, c["z"][0] - 0.3, c["z"][1] + 0.3, PIT, r=1.8)
    view.box(58.6, 68.4, c["z"][0] - 1.5, c["z"][0], PIT, r=0.5)
    return view.reg


def foot():
    """Seen from below, its front at the top: the USB-C socket between the dock's two holes, and the white label."""
    view = View(L.REGIONS["foot"], L.EDGE_VIEW, BODY)
    view.box(-4.7, 4.7, 5.0, 8.3, (196, 184, 150), r=1.6)
    view.box(-4.1, 4.1, 5.6, 7.7, PIT, r=1.0)
    view.box(-2.9, 2.9, 6.4, 6.9, (120, 112, 92))
    for x, r in ((-20.0, 1.9), (20.0, 1.9), (-13.4, 1.2), (13.4, 1.2)):
        view.dot(x, 6.7, r, PIT if r > 1.5 else (70, 71, 75))
    view.box(-81.0, -45.6, 4.9, 8.5, (214, 214, 212), r=0.3)
    return view.reg


def rail(name):
    """The rail along its foot-to-head side, its front at the top: the sync button, the four player lights, unlit, the grips."""
    view = View(L.REGIONS[name], L.SIDE_VIEW, TONES["rail"])
    z = sum(L.RAIL["z"]) / 2
    for r, tone in ((2.0, PIT), (1.6, (58, 59, 64)), (1.1, (30, 31, 34))):
        view.dot(L.SYNC, z, r, tone)
    for y in L.LEDS:
        view.box(y - 0.5, y + 0.5, z - 0.5, z + 0.5, (12, 14, 12))
    for y in L.SIDE_KEYS:
        view.box(y - 4.5, y + 4.5, z - 2.1, z + 2.1, PIT, r=1.4)
    view.box(10.6, 25.6, 3.9, 10.0, None, r=0.3, line=(18, 19, 21), width=0.4)
    return view.reg


def channel():
    """A side of the tablet, down in its channel: the metal rail's screws and the latch's window."""
    view = View(L.REGIONS["channel"], L.SIDE_VIEW, (26, 27, 31))
    for y in L.SCREWS:
        for r, tone in ((1.9, PIT), (1.4, (98, 98, 104)), (0.55, (30, 30, 33))):
            view.dot(y, 6.95, r, tone)
    view.box(18.0, 24.0, 5.0, 8.9, PIT, r=0.3)
    return view.reg


def key(name):
    """A key's top about its middle: a letter in white, or what is pressed into it, a shade off the key."""
    r = L.KEY["r"]
    view = View(L.REGIONS["key_" + name], (-r, r, -r, r), KEY)
    reg = view.reg
    if name in ("a", "b", "x", "y"):
        reg.text(name.upper(), "segoeui.ttf", 4.3, *view.at(0.0, 0.12), (232, 233, 236), "mm")
    elif name in ("up", "down", "left", "right"):
        turn = dict(up=90, left=180, down=270, right=0)[name]
        reg.poly([view.at(1.05 * math.cos(math.radians(turn + a)), 1.05 * math.sin(math.radians(turn + a))) for a in (0, 120, 240)], (11, 12, 13))
    elif name == "home":
        reg.poly([view.at(*p) for p in ((0.0, 1.9), (2.0, 0.1), (1.35, 0.1), (1.35, -1.6), (-1.35, -1.6), (-1.35, 0.1), (-2.0, 0.1))], (10, 11, 12))
        view.box(-0.55, 0.55, -0.9, 0.3, (52, 53, 57))
    elif name == "capture":
        view.dot(0.0, 0.0, 1.85, (18, 19, 21))
        view.dot(0.0, 0.0, 1.6, (27, 28, 31))
    return reg


def cap():
    """A stick's top: its ring, cut at four places, round its hollow."""
    r = L.STICK["cap"]
    view, tone, cut = View(L.REGIONS["cap"], (-r, r, -r, r), TONES["rubber"]), TONES["rubber"], (24, 25, 27)
    view.dot(0.0, 0.0, r - 1.72, cut)
    view.dot(0.0, 0.0, r - 1.95, tuple(round(v * 0.9) for v in tone))
    for a in (0, 90, 180, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        view.line([(c * (r - 1.9), s * (r - 1.9)), (c * (r - 0.2), s * (r - 0.2))], cut, 0.24)
    return view.reg


def still():
    """The display switched off: dark glass, a little paler towards its head."""
    wide, tall = L.VIDEO_PX
    strip = Image.new("RGB", (1, tall))
    for y in range(tall):
        t = y / (tall - 1)
        strip.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip((52, 55, 62), (30, 32, 38))))
    return strip.resize((wide, tall))


def main(folder):
    os.makedirs(folder, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), BODY)
    regions = [face(), back(), joycon_back("back_l", "blue"), joycon_back("back_r", "red"), top(), foot(), rail("rail_l"), rail("rail_r"), channel(), cap()] + [key(n) for n in L.KEYS]
    for region in regions:
        region.paste(image)
    draw = ImageDraw.Draw(image)
    for name, (x, y) in L.SWATCHES.items():
        draw.rectangle([x - 16, y - 16, x + 15, y + 15], fill=TONES[name])
    image.save(os.path.join(folder, "switch_print.png"))
    still().save(os.path.join(folder, "switch_still.png"))
    print("Switch printing:", folder)


if __name__ == "__main__":
    main(sys.argv[1])
