"""The Nintendo GameCube's printing (gamecube_print.png and gamecube_media.png), for the console theme's GameCube model
(gamecube.py, gamecube_pad.py), laid out as gamecube_layout.REGIONS and MEDIA say.

`print`: the console from above (what is moulded in it: Nintendo's name, POWER, RESET and OPEN), its back (the door's
seam, the connectors and their names, the vents), the front panel (the ports' dots, the slots' names), the drive under
the lid, the lid's sticker and swatches. `media`: the controller from above (the bridge's name, the buttons' letters,
the shade in its dishes), the lid's black window with NINTENDO GAMECUBE, and the disc's two sides (a made-up game,
Odyssey).

NINTENDO GAMECUBE and Nintendo's name in its rounded frame are the real ones (gamecube_logo.svg and nintendo_logo.svg:
Wikimedia Commons' Nintendo_GameCube_Official_Logo.svg and Nintendo.svg, public domain), each drawn from its shape in
our ink. Run it with the system Python (Pillow) and ImageMagick's `magick`:

    python tools/console-models/gamecube_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gamecube_layout as L  # noqa: E402
from dreamcast_print import shade, soft  # noqa: E402
from n64_print import LETTERS, arrow, coverage, moulded, name  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

CASE, PANEL, GREY = (rgb(L.COLOURS[k]) for k in ("case", "panel", "grey"))
BLACK = (13, 13, 14)
INK = dict(a=(30, 158, 132), b=(200, 22, 38), c=(250, 180, 16), grey=(196, 198, 200))
MARK = 0.243                      # how much of the logo's width its cube takes, left of the words


def words():
    """The logo's two lines, each cropped to its ink: NINTENDO and GAMECUBE."""
    logo = coverage("gamecube_logo.svg", None, 1200)
    right = logo.crop((round(logo.width * MARK), 0, logo.width, logo.height))
    split = round(logo.height * 0.44)
    lines = [right.crop((0, 0, right.width, split)), right.crop((0, split, right.width, right.height))]
    return [line.crop(line.getbbox()) for line in lines]


def into(reg, ink, corner, far, colour):
    """Draws a mask in colour, filling the box from corner to far."""
    (x0, y0), (x1, y1) = reg.p(*corner), reg.p(*far)
    sized = ink.resize((round(x1 - x0), round(y1 - y0)), Image.LANCZOS)
    reg.img.paste(Image.new("RGBA", sized.size, colour + (255,)), (round(x0), round(y0)), sized)


def logo_on(reg, at, box, colours):
    """NINTENDO GAMECUBE in the box (left, right, front, back), its lines the proportions they have on the lid."""
    left, right, front, back = box
    high = back - front
    nintendo, gamecube = words()
    into(reg, nintendo, at(left + 0.8, back), at(right - 0.8, back - 0.385 * high), colours[0])
    into(reg, gamecube, at(left, front + 0.52 * high), at(right, front), colours[1])


def bent(reg, at, word, middle, r, degrees, size, base):
    """A word moulded round a button: its letters on an arc of radius r, reading clockwise, its middle at degrees."""
    font = ImageFont.truetype(LETTERS, round(size * reg.sy))
    step = math.degrees(size * 0.92 / r)
    for k, letter in enumerate(word):
        a = degrees - (k - (len(word) - 1) / 2) * step
        x, y = at(middle[0] + r * math.cos(math.radians(a)), middle[1] + r * math.sin(math.radians(a)))
        side = round(size * reg.sy * 2)
        glyph = Image.new("L", (side, side), 0)
        ImageDraw.Draw(glyph).text((side / 2, side / 2), letter, font=font, fill=255, anchor="mm")
        glyph = glyph.rotate(a - 90, resample=Image.BICUBIC)
        for dy, tone in ((-0.16, 0.3), (0.16, -0.36), (0.0, -0.12)):
            px, py = reg.p(x, y + dy)
            reg.img.paste(Image.new("RGBA", glyph.size, shade(base, tone) + (255,)),
                          (round(px - side / 2), round(py - side / 2)), glyph)


def top():
    """The console from above: x across (-WIDTH/2 at the left), y down from the back to the front."""
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, CASE)

    def at(x, y):
        return x + L.WIDTH / 2, L.DEPTH - y
    name(reg, at(*L.BADGE["at"]), L.BADGE["size"], CASE)
    for word, degrees in (("power", 42.0), ("reset", 42.0), ("open", 138.0)):
        bent(reg, at, word.upper(), L.BUTTONS[word], 14.6, degrees, 3.0, CASE)
    return reg


# ---- The back --------------------------------------------------------------------------------------------------------

def back():
    """The back from behind: the door's seam and the frame's, the connectors, their names and the vents."""
    x0, x1, z0, z1 = L.BACK_VIEW
    reg = Region(L.REGIONS["back"], x1 - x0, z1 - z0, CASE)

    def at(x, z):
        return x1 - x, z1 - z
    line = shade(CASE, -0.78)
    door = [(s * x, z) for s, side in ((1, L.DOOR), (-1, L.DOOR[::-1])) for x, z in side]
    reg.line([at(x, z) for x, z in door], line, 0.6)
    for s in (-1, 1):
        reg.line([at(s * L.DOOR[1][0], L.SEAM), at(s * 72.0, L.SEAM)], line, 0.7)
        reg.rect_(*at(s * 33.0 + 5.4, 71.6), *at(s * 33.0 - 5.4, 68.4), shade(CASE, -0.4), r=0.8)
    for word, x, z, wide in (("DC 12V IN", -31.2, 63.4, 15.0), ("DIGITAL AV OUT", 4.8, 55.4, 24.6),
                             ("ANALOG AV OUT", -26.8, 55.4, 24.8)):
        moulded(reg, word, at(x, z), (wide, 2.9), CASE)
    connectors(reg, at)
    first, last, count, wide, low, high = L.CONNECTORS["slots"]
    for k in range(count):
        x = first - wide / 2 + (last + wide - first) * k / (count - 1)
        reg.rect_(*at(x + wide / 2, high), *at(x - wide / 2, low), BLACK)
    return reg


def connectors(reg, at):
    """The two A/V sockets in the recess and the D-shaped power inlet beside the door's edge."""
    x, z, w, h = L.CONNECTORS["digital"]
    cut = 2.0
    reg.rect_(*at(x + w / 2 + 1.6, z + h / 2 + 1.5), *at(x - w / 2 - 1.6, z - h / 2 - 1.5), None, r=1.4,
              outline=shade(CASE, -0.3), width=0.35)
    for grow, ink in ((0.0, (168, 170, 172)), (-0.6, BLACK)):
        a, b = w / 2 + grow, h / 2 + grow
        reg.poly([at(x + a, z - b), at(x + a, z + b - cut), at(x + a - cut, z + b), at(x - a + cut, z + b),
                  at(x - a, z + b - cut), at(x - a, z - b)], ink)
    reg.rect_(*at(x + 9.4, z + 0.5), *at(x - 9.4, z - 0.4), (70, 71, 74))
    for k in range(10):
        reg.rect_(*at(x + 8.6 - 1.9 * k, z + 2.4), *at(x + 7.8 - 1.9 * k, z + 1.3), (150, 124, 60))
    x, z, w, h = L.CONNECTORS["analog"]
    reg.rect_(*at(x + w / 2, z + h / 2), *at(x - w / 2, z - h / 2), (30, 31, 33))
    reg.rect_(*at(x + 9.8, z + 3.1), *at(x - 9.8, z - 3.5), (8, 8, 9), r=1.6)
    reg.rect_(*at(x + 7.4, z + 0.3), *at(x - 7.4, z - 0.4), (74, 75, 78))
    x, z, w, h = L.CONNECTORS["power"]
    for grow, ink in ((0.7, shade(CASE, -0.4)), (0.0, (26, 27, 29)), (-1.4, (10, 10, 11))):
        reg.circle(*at(x + w / 2 - h / 2, z), h / 2 + grow, ink)
        reg.rect_(*at(x + w / 2 - h / 2, z + h / 2 + grow), *at(x - w / 2 - grow, z - h / 2 - grow), ink)
    for k in (-1, 1):
        reg.circle(*at(x + 0.6 + 2.3 * k, z), 1.9, (52, 53, 56))
        reg.circle(*at(x + 0.6 + 2.3 * k, z), 0.6, (150, 151, 154))


# ---- The front panel, and under the lid ------------------------------------------------------------------------------

def panel():
    """The front panel from in front."""
    x0, x1, z0, z1 = L.PANEL_VIEW
    reg = Region(L.REGIONS["panel"], x1 - x0, z1 - z0, PANEL)

    def at(x, z):
        return x - x0, z1 - z
    for k, x in enumerate(L.PORTS["x"]):
        for j in range(k + 1):
            dot = x + 2.5 * (j - k / 2)
            reg.circle(*at(dot, L.PORTS["dots"] - 0.25), 0.85, shade(PANEL, 0.2))
            reg.circle(*at(dot, L.PORTS["dots"]), 0.72, shade(PANEL, -0.42))
    for word, x in zip(("SLOT-A", "SLOT-B"), L.SLOTS["x"]):
        moulded(reg, word, at(x - 0.4, L.SLOTS["text"]), (10.2, 2.2), PANEL)
        for s in (-1, 1):                                   # the flap's two ribs
            edge = x + s * 13.8
            reg.line([at(edge, L.SLOTS["z"][0] + 0.8), at(edge, L.SLOTS["z"][1] - 0.6)], shade(PANEL, -0.14), 0.25)
    return reg


def deck():
    """The drive's black deck from above: the raised part round the lens's slot, the lens."""
    x0, x1, y0, y1 = L.DECK_VIEW
    base = (31, 31, 33)
    reg = Region(L.REGIONS["deck"], x1 - x0, y1 - y0, base)

    def at(x, y):
        return x - x0, y1 - y
    sx, sy = L.SPINDLE
    edge = [(sx + 29.0, 118.0), (sx + 28.0, 104.0), (sx + 25.0, 86.0), (sx + 19.0, 62.0), (sx + 10.0, 50.0),
            (sx, 46.5), (sx - 9.0, 49.0), (sx - 15.0, 57.0), (sx - 17.0, 68.0)]
    soft(reg, [at(x, y) for x, y in edge], 1.0, shade(base, 0.7), 0.35)
    reg.circle(*at(sx, sy), 15.4, shade(base, -0.6))
    reg.circle(*at(sx, sy), 14.6, shade(base, 0.15))
    reg.rect_(*at(sx - 4.6, 118.4), *at(sx + 3.6, 86.0), (6, 6, 7), r=0.8)
    reg.rect_(*at(sx - 3.4, 97.0), *at(sx + 3.0, 88.0), (58, 59, 62), r=0.6)
    for r, ink in ((2.7, (176, 178, 184)), (1.9, (70, 74, 92)), (0.8, (214, 220, 236))):
        reg.circle(*at(sx - 0.1, 92.4), r, ink)
    reg.rect_(*at(sx - 28.6, 116.8), *at(sx - 25.4, 114.6), (5, 5, 6))
    return reg


def sticker():
    """The sticker on the lid's front skirt."""
    reg = Region(L.REGIONS["sticker"], 40.0, 12.4, (118, 122, 124))
    reg.rect_(0.8, 0.8, 39.2, 11.6, None, r=1.4, outline=(206, 208, 210), width=0.25)
    for k, line in enumerate(("DO NOT TOUCH THE LENS.", "INSERT DISC / MEMORY", "CARD SECURELY.")):
        reg.text(line, "arialbd.ttf", 2.5, 20.0, 3.2 + 3.0 * k, (228, 229, 230))
    return reg


# ---- The controller --------------------------------------------------------------------------------------------------

def dished(reg, at, middle, r, base, depth):
    """The shade in a round dish: dark towards the player's far side, light on the near."""
    for a0, tone in ((20, -depth), (200, depth * 0.6)):
        arc_ = [at(middle[0] + r * math.cos(math.radians(a)), middle[1] + r * math.sin(math.radians(a)))
                for a in range(a0, a0 + 141, 6)]
        soft(reg, arc_, 0.9, shade(base, tone), 0.5)


def cross(reg, at):
    (dx, dy), reach, arm = L.PAD["dpad"]
    dished(reg, at, (dx, dy), 11.2, CASE, 0.3)
    tone = INK["grey"]
    for grow, fill in ((0.75, shade(CASE, -0.85)), (0.1, tone)):
        a, b = reach + grow, arm / 2 + grow
        reg.rect_(*at(dx - a, dy + b), *at(dx + a, dy - b), fill, r=0.8)
        reg.rect_(*at(dx - b, dy + a), *at(dx + b, dy - a), fill, r=0.8)
    reg.circle(*at(dx, dy), 2.1, shade(tone, -0.12))
    for way, (ax, ay) in dict(up=(0, 1), down=(0, -1), left=(-1, 0), right=(1, 0)).items():
        arrow(reg, *at(dx + 6.0 * ax, dy + 6.0 * ay), way, 2.4, tone)


def face_buttons(reg, at):
    """A, B, X, Y and START, each in the dark ring round it, with its letter."""
    p = L.PAD
    dished(reg, at, p["a"][0], 20.4, CASE, 0.16)
    for key in ("a", "b", "start"):
        (x, y), r, _ = p[key]
        tone = INK.get(key, INK["grey"])
        reg.circle(*at(x, y), r + 0.6, shade(CASE, -0.85))
        reg.circle(*at(x, y), r + 0.1, tone)
        if key != "start":
            moulded(reg, key.upper(), at(x, y), (0.36 * r, 0.6 * r), tone)
    for key, turn in p["kidneys"].items():
        reg.poly([at(*q) for q in L.kidney(turn, 0.6)], shade(CASE, -0.85))
        reg.poly([at(*q) for q in L.kidney(turn, 0.1)], INK["grey"])
        (ax, ay), r = p["a"][0], p["kidney"][0]
        spot = at(ax + r * math.cos(math.radians(turn)), ay + r * math.sin(math.radians(turn)))
        moulded(reg, key.upper(), spot, (2.7, 4.3), INK["grey"])


def sticks(reg, at):
    """What the stick's and the C stick's caps show from above."""
    x, y = L.PAD["stick"]["at"]
    reg.circle(*at(x, y), L.PAD["stick"]["cap"] + 1.0, INK["grey"])
    for r in (1.5, 3.0, 4.5, 6.0):
        reg.circle(*at(x, y), r, None, outline=shade(INK["grey"], -0.2), width=0.4)
    x, y = L.PAD["c"]["at"]
    reg.circle(*at(x, y), L.PAD["c"]["cap"] + 0.6, INK["c"])
    moulded(reg, "C", at(x, y), (2.2, 3.7), INK["c"])


def pad():
    """The controller from above."""
    x0, x1, y0, y1 = L.PAD_VIEW
    reg = Region(L.MEDIA["pad"], x1 - x0, y1 - y0, CASE)
    p = L.PAD

    def at(x, y):
        return x - x0, y1 - y
    logo_on(reg, at, p["logo"], ((206, 207, 212),) * 2)
    x, y, wide, high = p["start_text"]
    moulded(reg, "START/PAUSE", at(x, y), (wide, high), CASE)
    face_buttons(reg, at)
    cross(reg, at)
    sticks(reg, at)
    return reg


# ---- The lid's window and the disc -----------------------------------------------------------------------------------

def window():
    r = L.WINDOW["r"]
    (cx, cy), n, g = L.WINDOW["at"], L.LOGO["nintendo"], L.LOGO["gamecube"]
    reg = Region(L.MEDIA["window"], 2 * r, 2 * r, BLACK)

    def at(x, y):
        return x - cx + r, r + cy - y
    nintendo, gamecube = words()
    into(reg, nintendo, at(n[0], n[3]), at(n[1], n[2]), (150, 151, 154))
    into(reg, gamecube, at(g[0], g[3]), at(g[1], g[2]), (222, 223, 225))
    return reg


def disc(label):
    """The disc's label (a made-up game, Odyssey, over the black band every GameCube disc has) or its shiny side."""
    r = L.DISC["r"]
    reg = Region(L.MEDIA["disc" if label else "data"], 2 * r, 2 * r, (188, 190, 196))
    if label:
        art = space((720, 720))
        ship(ImageDraw.Draw(art), 260, 170, 3.6, "#FFFFFF", "#FFB23C")
        reg.img.paste(art.convert("RGB").resize(reg.img.size, Image.LANCZOS), (0, 0))
        reg.rect_(0.0, r + 9.0, 2 * r, 2 * r, (15, 15, 17))
        reg.text("ODYSSEY", "ariblk.ttf", 9.4, r, r - 18.0, (24, 12, 44))
        reg.text("ODYSSEY", "ariblk.ttf", 9.4, r - 0.4, r - 18.5, (255, 214, 70))
        logo_on(reg, lambda x, y: (r + x, r - y), (-12.0, 12.0, -21.6, -15.8), ((206, 207, 210),) * 2)
    else:
        for k in range(60):                                 # silver, a faint rainbow in it
            t = k / 60
            reg.circle(r, r, r * (1 - 0.8 * t), tuple(round(v + 20 * math.sin(6.3 * t + turn))
                                                      for v, turn in ((196, 0.0), (198, 2.1), (204, 4.2))))
    reg.circle(r, r, 11.2, (170, 173, 180))
    reg.circle(r, r, L.DISC["hole"] + 0.2, (22, 22, 24))
    return reg


def tones():
    """The swatches' colours."""
    return dict(case=CASE, lower=shade(CASE, -0.02), line=shade(CASE, -0.82), gap=shade(CASE, -0.72),
                wall=shade(CASE, -0.4), inside=shade(CASE, -0.14), vent=(16, 16, 18), panel=PANEL,
                panel_gap=shade(PANEL, -0.62), black=BLACK, socket=(9, 9, 10), ring=(34, 35, 37),
                handle=rgb(L.COLOURS["handle"]), handle_low=(58, 59, 60), grey=INK["grey"], deck=(31, 31, 33),
                lens=(112, 117, 124), lit=(255, 138, 30), cable=(26, 27, 29), steel=(186, 178, 178), foot=(24, 25, 26),
                bore=shade(PANEL, -0.1), blue=(34, 62, 178), yellow=INK["c"])


def main(out):
    os.makedirs(out, exist_ok=True)
    for kind, regions in (("print", (top(), back(), panel(), deck(), sticker())),
                          ("media", (pad(), window(), disc(True), disc(False)))):
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), CASE)
        for reg in regions:
            reg.paste(image)
        if kind == "print":
            d, inks = ImageDraw.Draw(image), tones()
            for swatch, (x, y) in L.SWATCHES.items():
                d.rectangle([x - 18, y - 18, x + 18, y + 18], fill=inks[swatch])
        path = os.path.join(out, f"gamecube_{kind}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
