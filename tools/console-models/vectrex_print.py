"""The Vectrex's printing (vectrex_print.png) and its picture's still (vectrex_screen.png), for the console theme's model (vectrex.py), and the
pictures its video (vectrex_video.py) is made of, drawn with Face and beam().

vectrex_print.png is laid out as vectrex_layout.REGIONS says, each region in its own millimetres (VIEWS): the back (its vents, the brightness
knob's dish, the two labels, the moulded warning), the lid's strip, the bay's back wall, the cartridge slot's inside, the controller's plate, the
cartridge's label and its grip, and swatches. VECTREX, MB and the buttons' numbers are the real ones, traced (vectrex_lettering.svg); the serial
number is left blank. The picture is the whole sheet inside the hood's recess at VIDEO_PX, as seen from the front: the frame's rim, the mask's
slopes and the tube in their opening; the still shows the power-on screen, VECTREX drawn in lines over a sunrise of rays, the first and last frame of the video.
The video lays the game's overlay over the sheet: a real one stands in the frame, so its border lies on the rim. Run it with the system Python
(Pillow, numpy):

    python tools/console-models/vectrex_print.py <out folder>
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vectrex_layout as L  # noqa: E402
from atari7800_print import margin  # noqa: E402
from pc_engine_print import swatches  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(colour) for name, colour in L.COLOURS.items()}
YELLOW = (255, 214, 64)


class View:
    """A region of the model's faces, drawn in its own millimetres: (x, up)."""

    def __init__(self, name, ground):
        self.x0, self.x1, self.y0, self.y1 = L.VIEWS[name]
        self.reg = Region(L.REGIONS[name], self.x1 - self.x0, self.y1 - self.y0, ground)

    def p(self, x, y):
        return self.reg.p(x - self.x0, self.y1 - y)

    def box(self, x0, x1, y0, y1, colour, r=0.0, outline=None, width=0.0):
        extra = dict(outline=outline, width=self.reg.width(width)) if outline else {}
        self.reg.draw.rounded_rectangle([*self.p(x0, y1), *self.p(x1, y0)], radius=r * self.reg.sx, fill=colour, **extra)

    def slot(self, x, y0, y1, w, colour):
        """An upright slot with round ends."""
        self.box(x - w / 2, x + w / 2, y0, y1, colour, w / 2)

    def disc(self, x, y, r, colour):
        self.reg.circle(x - self.x0, self.y1 - y, r, colour)

    def text(self, words, x, y, size, colour, anchor="mm", font="arialbd.ttf"):
        self.reg.text(words, font, size, x - self.x0, self.y1 - y, colour, anchor=anchor)

    def word(self, name, colour, x, y, size=1.0):
        """One of the traced words, its middle at (x, y): a letter's counter takes away from it."""
        mask = Image.new("L", self.reg.img.size, 0)
        for loop in L.outlines(name):
            one = Image.new("L", self.reg.img.size, 0)
            ImageDraw.Draw(one).polygon([self.p(x + u * size, y - v * size) for u, v in loop], fill=255)
            mask = ImageChops.difference(mask, one)
        self.reg.img.paste(colour, (0, 0), mask)

    def dots(self, x0, x1, y, r, pitch):
        n = round((x1 - x0) / pitch)
        for k in range(n + 1):
            self.disc(x0 + (x1 - x0) * k / n, y, r, C["red"])


# ---- The picture ---------------------------------------------------------------------------------------------------------------------
# Light added to the tube switched off: vector lines drawn as the beam draws them, a bright line in a soft glow (beam()), in the tube's own cold
# white, or in the overlay's colours while it's in place (Face). The game's own millimetres (TUBE) lie inside the sheet's.

TUBE = dict(size=(149.0, 187.0), at=(4.9, 7.2))
GLOW = (190, 220, 255)       # the tube's own light
SHADES = (0.13, 0.3)         # how bright the overlay's tinted bands are over the tube switched off, and lit behind them
TOP_BAND, BOTTOM_BAND = 31.0, 36.0                          # the overlay's bands, in the sheet's millimetres
TINTS = dict(top=(236, 70, 170), middle=(90, 150, 255), bottom=(255, 150, 40))


def beam(groups, size, width=1.8, blur=2.4):
    """Vector lines as the tube's light: groups of (lines, brightness 0 to 1), a line a list of (x, y) points in
    millimetres on the tube (one point a dot). Drawn at twice the size and scaled down, so a moving line doesn't crawl,
    with a soft glow round it. An array (h x w), 1 a line's full light, up to 1.6 where its glow adds to it."""
    ss = 2
    sx = size[0] / L.SHEET[0]
    ox, oy = TUBE["at"]
    layer = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    d = ImageDraw.Draw(layer)
    stroke, dot, k = max(1, round(width * sx)) * ss, 1.7 * ss, sx * ss
    for lines, brightness in groups:
        fill = round(255 * brightness)
        for points in lines:
            points = [((x + ox) * k, (y + oy) * k) for x, y in points]
            if len(points) == 1:
                (x, y), = points
                d.ellipse([x - dot, y - dot, x + dot, y + dot], fill=fill)
            else:
                d.line(points, fill=fill, width=stroke, joint="curve")
    line = layer.resize(size, Image.BOX)
    halo = line.filter(ImageFilter.GaussianBlur(blur * sx))
    return (np.asarray(line, np.float32) + 0.6 * np.asarray(halo, np.float32)) / 255


def through(size, d=0.0):
    """The mask's opening, d mm in from its edge: how much of each pixel is the tube (h x w, 0 to 1)."""
    ss, k = 4, 4 * size[0] / L.SHEET[0]
    img = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    middle = (L.SCREEN["half"], L.SHEET[1] - L.CENTRE)
    points = []
    for u, v in L.opening():
        x, y = u, L.CENTRE - v
        s = 1 - d / math.hypot(x, y)
        points.append(((middle[0] + x * s) * k, (middle[1] + y * s) * k))
    ImageDraw.Draw(img).polygon(points, fill=255)
    return np.asarray(img.resize(size, Image.BOX), np.float32)[..., None] / 255


def switched_off(size):
    """The sheet with nothing on it: the frame's rim; the mask's four slopes, the foot's catching the light; the dark round the tube; the tube, a dark grey-green."""
    w, h = size
    k = w / L.SHEET[0]
    ss = 4                                                  # drawn larger and scaled down, for the slopes' slanting edges
    mask = Image.new("RGB", (w * ss, h * ss), C["rim"])
    a, b, x1, y1 = L.SCREEN["rim"] * k * ss, 20.0 * k * ss, w * ss, h * ss
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([a, a, x1 - a, y1 - a], radius=L.SCREEN["r"] * k * ss, fill=C["mask"])
    for corners, tone in ((((a, a), (x1 - a, a), (x1 - b, b), (b, b)), -0.4), (((a, y1 - a), (x1 - a, y1 - a), (x1 - b, y1 - b), (b, y1 - b)), 0.12),
                          (((x1 - a, a), (x1 - b, b), (x1 - b, y1 - b), (x1 - a, y1 - a)), -0.2)):
        d.polygon(corners, fill=shade(C["mask"], tone))
    mask = mask.resize(size, Image.BOX)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((x - w / 2) / w, (y - h / 2) / h)
    glass = np.stack([33 - 20 * np.minimum(1, r * 1.5), 37 - 21 * np.minimum(1, r * 1.5), 29 - 16 * np.minimum(1, r * 1.5)], -1)
    dark = np.full_like(glass, 7.0)
    image = np.asarray(mask, np.float32)
    for part, d in ((dark, 0.0), (glass, 1.7)):
        cover = through(size, d)
        image = image * (1 - cover) + part * cover
    return image


class Face:
    """The sheet at a size: switched off, and the overlay's layers (where it is; the light its tinted bands give the tube; the colours they give the
    beam's light; its printed ink)."""

    def __init__(self, size):
        self.dark, self.tube = switched_off(size), through(size, 1.7)
        tint, colours, self.ink, where = overlay_layers(size)
        self.where = np.asarray(where, np.float32)[..., None] / 255
        self.tint, self.colours = np.asarray(tint, np.float32), np.asarray(colours, np.float32)

    def picture(self, light=None, overlay=0.0, lit=1.0):
        """The sheet showing light (beam()'s, or none) in the tube's own white, with the overlay slid `overlay` of the
        way down into place over it (0, out, to 1): where it covers the tube, the light takes its colours and its bands
        glow as lit as the tube behind them is (lit, 0 to 1)."""
        above = round(self.dark.shape[0] * (1 - overlay))   # the overlay's rows still above the frame
        cover = self.dark.shape[0] - above                  # the sheet's rows it covers, from the top
        image = self.dark.copy()
        colour = np.empty_like(image)
        colour[:] = GLOW
        if cover:
            here, tube = self.where[above:], self.tube[:cover]
            image[:cover] += here * self.tint[above:] * (SHADES[0] * (0.4 + 0.6 * tube) + (SHADES[1] - SHADES[0]) * lit * tube)
            colour[:cover] += here * (self.colours[above:] - colour[:cover])
        if light is not None:
            image += light[..., None] * colour * self.tube
        out = Image.fromarray(np.clip(image + 0.5, 0, 255).astype(np.uint8))
        if cover:
            out.paste(self.ink, (0, -above), self.ink)
        return out


def letter_strokes(text, x0, y0, h, spacing=1.25):
    """Text in a vector font of straight strokes (the letters and digits the game needs), h high from (x0, y0)."""
    w = h * 0.62
    shapes = {
        "0": [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]], "1": [[(0.5, 0), (0.5, 1)]],
        "2": [[(0, 0), (1, 0), (1, 0.5), (0, 0.5), (0, 1), (1, 1)]],
        "3": [[(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 0.5), (1, 0.5)]],
        "5": [[(1, 0), (0, 0), (0, 0.5), (1, 0.5), (1, 1), (0, 1)]],
        "6": [[(1, 0), (0, 0), (0, 1), (1, 1), (1, 0.5), (0, 0.5)]],
        "O": [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]],
        "D": [[(0, 0), (0.7, 0), (1, 0.3), (1, 0.7), (0.7, 1), (0, 1), (0, 0)]],
        "Y": [[(0, 0), (0.5, 0.5), (1, 0)], [(0.5, 0.5), (0.5, 1)]],
        "S": [[(1, 0), (0, 0), (0, 0.5), (1, 0.5), (1, 1), (0, 1)]],
        "E": [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, 0.5), (0.7, 0.5)]], "V": [[(0, 0), (0.5, 1), (1, 0)]],
        "C": [[(1, 0), (0, 0), (0, 1), (1, 1)]], "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
        "R": [[(0, 1), (0, 0), (1, 0), (1, 0.5), (0, 0.5), (1, 1)]], "X": [[(0, 0), (1, 1)], [(1, 0), (0, 1)]],
    }
    lines = []
    x = x0
    for c in text:
        for stroke in shapes.get(c, []):
            lines.append([(x + px * w, y0 + py * h) for px, py in stroke])
        x += w * spacing
    return lines


def text_width(text, h, spacing=1.25):
    return h * 0.62 * (spacing * (len(text) - 1) + 1)


def logo(rise=1.0):
    """The power-on screen's lines: VECTREX over a sunrise of rays, `rise` of the way out (0 to 1)."""
    w, h = TUBE["size"]
    lines = letter_strokes("VECTREX", (w - text_width("VECTREX", 18.0)) / 2, 44.0, 18.0)
    for k in range(9):
        a = math.radians(20 + 140 * k / 8)
        lines.append([(w / 2 + r * math.cos(a), 132 - r * math.sin(a)) for r in (16.0, 16.0 + 28.0 * rise)])
    lines.append([(w / 2 - 52, 132), (w / 2 + 52, 132)])
    return lines


def overlay_layers(size):
    """The overlay: the light its tinted bands add to the tube lit behind them; the colour each part gives the beam's light through it (its bands,
    and the printed planet's); its printed ink (the border, the labels, the title box) over everything; and where it is: everywhere but the
    thumb's notch in its top edge."""
    w, h = L.SHEET
    sx = size[0] / w
    tint, colours = Image.new("RGB", size), Image.new("RGB", size)
    d, dc = ImageDraw.Draw(tint), ImageDraw.Draw(colours)
    for name, (y0, y1), lighter in (("top", (0, TOP_BAND), 70), ("middle", (TOP_BAND, h - BOTTOM_BAND), 80),
                                    ("bottom", (h - BOTTOM_BAND, h), 80)):
        d.rectangle([0, y0 * sx, size[0], y1 * sx], fill=TINTS[name])
        dc.rectangle([0, y0 * sx, size[0], y1 * sx], fill=tuple(min(255, c + lighter) for c in TINTS[name]))
    cx, cy, r = 116.9 * sx, 119.2 * sx, 20 * sx         # a ringed planet printed in the play area
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=TINTS["bottom"])
    dc.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(min(255, c + 80) for c in TINTS["bottom"]))
    d.ellipse([cx - r * 1.75, cy - r * 0.34, cx + r * 1.75, cy + r * 0.34], outline=(255, 255, 255), width=max(1, round(0.9 * sx)))
    ink = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ink)
    line, yellow = max(1, round(0.9 * sx)), YELLOW + (255,)
    d.rounded_rectangle([0.5 * sx, 0.5 * sx, size[0] - 0.5 * sx, size[1] - 0.5 * sx], radius=6 * sx, outline=yellow, width=max(1, round(3.4 * sx)))
    for y in (TOP_BAND, h - BOTTOM_BAND):
        d.line([(3 * sx, y * sx), (size[0] - 3 * sx, y * sx)], fill=yellow, width=line)
    f = ImageFont.truetype(FONTS + "arialbd.ttf", max(1, round(5.2 * sx)))
    d.text((17 * sx, 17.5 * sx), "PLAYER ONE", font=f, fill=yellow, anchor="lm")
    d.text((size[0] - 17 * sx, 17.5 * sx), "PLAYER TWO", font=f, fill=yellow, anchor="rm")
    bx0, by0, bx1, by1 = 25 * sx, (h - 30) * sx, (w - 25) * sx, (h - 13) * sx
    d.rectangle([bx0, by0, bx1, by1], fill=(18, 12, 30, 255), outline=yellow, width=line)
    f = ImageFont.truetype(FONTS + "ariblk.ttf", max(1, round(10.5 * sx)))
    d.text(((bx0 + bx1) / 2, (by0 + by1) / 2), "ODYSSEY", font=f, fill=yellow, anchor="mm",
           stroke_width=max(1, round(0.5 * sx)), stroke_fill=(120, 40, 20, 255))
    notch = [(w / 2 - 6.5) * sx, -5.5 * sx, (w / 2 + 6.5) * sx, 6.5 * sx]
    d.ellipse([notch[0] - 2 * sx, notch[1], notch[2] + 2 * sx, notch[3] + 2 * sx], fill=yellow)
    d.ellipse(notch, fill=(0, 0, 0, 0))
    where = Image.new("L", size, 255)
    ImageDraw.Draw(where).ellipse(notch, fill=0)
    return tint, colours, ink, where


# ---- The case ------------------------------------------------------------------------------------------------------------------------

def back():
    """The back, from behind: x to the right there (the console's own left), up from the table."""
    v = View("back", C["case"])
    hole, moulded = C["dark"], C["moulded"]
    columns = [-65.4 + 5.95 * k for k in range(23)]
    for k, x in enumerate(columns):
        v.slot(x, 260.4, 296.0, 2.6, hole)
        v.slot(x, 65.0 if 14 <= k <= 17 else 40.4, 89.0, 2.6, hole)
        if k < 4 or k > 18:
            v.slot(x, 160.0, 209.0, 2.6, hole)
            for z in (177.6, 191.0):                        # the ribs behind them
                v.box(x - 1.3, x + 1.3, z - 3.4, z + 3.4, moulded)
    for r, tone in ((18.4, "rail"), (17.0, "strip"), (14.6, "pad")):                    # the brightness knob's dish
        v.disc(-49.7, 235.6, r, C[tone])
    v.disc(-49.7, 234.4, 4.2, hole)
    v.disc(-49.2, 234.4, 2.7, C["rail"])
    v.text("BRIGHTNESS", -49.7, 242.4, 3.3, C["rail"])
    v.box(-46.0, 46.4, 96.0, 154.4, C["panel"])
    lines = ("CAUTION \u2014 TO AVOID ELECTRICAL SHOCK,", "DO NOT REMOVE BACK COVER.", "NO USER SERVICEABLE PARTS INSIDE.", "REFER SERVICING TO QUALIFIED SERVICE",
             "PERSONNEL.", "DO NOT EXPOSE THIS APPLIANCE TO RAIN", "OR MOISTURE.")
    for k, line in enumerate(lines):
        v.text(line, -42.0, 148.6 - 7.95 * k, 3.9, C["words"], "lm", "arial.ttf")
    white, black = C["white"], C["black"]
    v.box(-11.0, 65.0, 214.4, 260.6, black)
    v.text("ATTENTION", 27.6, 257.0, 5.0, white)
    for z, line in ((253.4, "Ne pas ouvrir le couvercle arri\u00e8re de la console car il y"), (250.4, "a danger de choc \u00e9lectrique."),
                    (246.4, "Toujours d\u00e9brancher la console lorsqu'elle n'est pas"), (243.4, "en service."),
                    (239.4, "Aucune pi\u00e8ce interne ne peut \u00eatre r\u00e9par\u00e9e par"), (236.4, "l'utilisateur."),
                    (232.4, "Pour tous probl\u00e8mes consulter un personnel qualifi\u00e9."), (228.2, "Ne pas exposer cet appareil \u00e0 la pluie ou \u00e0 l'humidit\u00e9."),
                    (224.0, "Vectrex n'est pas un jouet. En cas d'utilisation par un"), (221.0, "enfant nous recommandons la surveillance d'un"), (218.0, "adulte.")):
        v.text(line, -5.0, z, 2.55, white, "lm", "arial.ttf")
    v.box(-37.6, 36.4, 160.0, 209.0, black)                 # the name plate, its serial number left out
    v.word("vectrex", white, 0.0, 201.0, 1.18)
    for z, size, line in ((194.0, 2.8, "MODEL No. 3000-GI \u2013 EURO"), (189.2, 3.6, "220V ~ 50 Hz"), (184.2, 2.9, "THIS PRODUCT COMPLIES WITH I.E.C.65"),
                          (179.9, 3.0, "MADE IN HONG KONG"), (163.6, 2.8, "MILTON BRADLEY")):
        v.text(line, -0.6, z, size, white)
    for z in (176.8, 166.8):
        v.box(-37.6, 36.4, z - 0.25, z + 0.25, white)
    v.box(-0.8, -0.3, 166.8, 176.8, white)
    v.text("Serial No.", 18.0, 174.4, 2.8, white)
    v.box(5.4, 30.0, 167.6, 172.4, C["paper"])
    v.disc(26.4, 50.4, 10.3, C["words"])                    # the screw's boss
    v.disc(26.4, 50.4, 9.7, C["case"])
    v.disc(26.4, 50.4, 2.4, hole)
    for x in [-53.4 + 5.95 * k for k in range(7)] + [41.4, 47.4, 53.4]:                 # the vents that run under the edge
        v.slot(x, 4.0, 24.6, 2.4, hole)
    for x0, x1, rows, screw in ((-106.4, -100.6, ((143.0, 158.4), (121.0, 137.0), (47.0, 63.4), (25.4, 41.4)), (-104.0, 78.6)),
                                (102.4, 108.4, ((143.6, 159.4), (122.0, 138.0), (78.0, 93.4), (60.8, 76.4), (43.0, 58.8)), (103.4, 34.6))):
        for z0, z1 in rows:
            for x in (x0, x1):
                v.slot(x, z0, z1, 2.4, hole)
        v.disc(*screw, 4.6, hole)
    return v.reg


def strip():
    """The strip across the lid's front: MB, the red dots, VECTREX in the middle, the dots again."""
    v, s = View("strip", C["case"]), L.STRIP_AT
    x0, x1, z0, z1 = L.STRIP
    v.box(x0, x1, z0, z1, C["strip"], 1.0)
    x, size = s["mb"]
    v.word("m", C["red"], x, s["z"], size)
    v.word("b", C["blue"], x, s["z"], size)
    for a, b in s["dots"]:
        v.dots(a, b, s["z"], s["r"], s["pitch"])
    x, wide = s["vectrex"]
    v.word("vectrex", C["blue"], x, s["z"], wide / 51.5)
    return v.reg


def bay():
    """The bay's back wall, from in front."""
    v, s = View("bay", C["bay"]), L.SLOTS
    for k in range(s["n"]):
        x = s["x"] + s["pitch"] * k
        v.box(x - s["w"] / 2, x + s["w"] / 2, 50.4, 79.4 if k < 9 else 59.0, C["dark"])
        v.box(x - s["w"] / 2, x + s["w"] / 2, 25.2 if k == 0 else 17.4, 45.8, C["dark"])
    words = C["frame"]
    z = L.PORTS["z"]
    for x, name in zip(L.PORTS["x"], ("1st PLAYER", "2nd PLAYER")):
        v.reg.draw.polygon([v.p(x + a, z + b) for a, b in ((-11, 7.2), (11, 7.2), (11, -2.5), (6.4, -7.4), (-6.4, -7.4), (-11, -2.5))], fill=C["rail"])
        v.reg.draw.polygon([v.p(x + a, z + b) for a, b in ((-9.4, 5.8), (9.4, 5.8), (7.6, -4.2), (-7.6, -4.2))], fill=C["dark"])
        for row, n in ((2.6, 5), (-0.6, 4)):
            for k in range(n):
                v.disc(x + 2.75 * (k - (n - 1) / 2), z + row, 0.5, C["metal"])
        v.text(name, x - 0.6, 61.0, 3.0, words)
    for (x, z), name in ((L.RESET["at"], "RESET"), (L.VOLUME["at"], "OFF/ON")):
        v.disc(x, z, 9.4, C["rail"])
        v.disc(x, z, 8.6, C["dark"])
        v.text(name, x, 37.6, 3.3, words)
    v.text("VOLUME", 64.0, 26.6, 3.3, words)
    return v.reg


def slot():
    """The cartridge slot's inside, from the right side (its front at the left): the connector's housing and its contacts."""
    v = View("slot", C["bay"])
    v.box(103.0, 167.5, 43.6, 60.6, C["dark"], 1.0)
    v.box(105.4, 165.4, 45.4, 59.0, C["rail"], 1.0)
    v.box(111.4, 160.0, 51.6, 55.6, C["board"], 0.6)
    v.box(113.0, 158.4, 52.6, 54.6, C["dark"])
    return v.reg


def plate():
    """The controller's plate from above: the white rings and the bar that joins them, the red numbers, MB, the dots and VECTREX."""
    v, r, b = View("plate", C["plate"]), L.RINGS, L.BUTTONS
    white, y = C["white"], b["y"]
    sx, sy = L.STICK["at"]
    v.box(sx, b["x"][-1], y - r["bar"], y + r["bar"], white)
    for x, z, (out, into) in [(sx, sy, r["stick"])] + [(x, y, r["button"]) for x in b["x"]]:
        v.disc(x, z, out, white)
        v.disc(x, z, into, C["plate"])
    v.disc(sx, sy, 6.6, C["dark"])                          # the bottom of the joystick's dish
    for name, x in zip(("one", "two", "three", "four"), b["x"]):
        v.word(name, C["red"], x + 0.4, -15.4)
    v.word("m", C["red"], -76.9, 20.9, 1.15)
    v.word("b", C["blue"], -76.9, 20.9, 1.15)
    v.dots(-68.3, -63.9, 20.8, 0.65, 4.4)
    v.dots(-33.2, -6.8, 20.8, 0.65, 4.4)
    v.dots(21.2, 25.7, 20.8, 0.65, 4.4)
    v.word("vectrex", C["blue"], 53.5, 20.8, 0.99)
    v.text("Made in Hong Kong", -86.0, -17.4, 2.2, C["blue"], "lm", "arialbi.ttf")
    return v.reg


# ---- The cartridge -------------------------------------------------------------------------------------------------------------------

def label():
    """The cartridge's label, made up in the style of the real ones: the grey grid, VECTREX, the title in its box, MB."""
    v = View("label", C["label"])
    for k in range(1, 21):
        v.box(-31.0 + 3.0 * k - 0.16, -31.0 + 3.0 * k + 0.16, 0.0, 38.0, C["lines"])
    for k in range(1, 13):
        v.box(-31.0, 31.0, 3.0 * k - 0.16, 3.0 * k + 0.16, C["lines"])
    v.word("vectrex", C["ink"], 0.0, 31.0, 0.72)
    v.box(-26.0, 26.0, 12.4, 25.0, C["orange"], 2.6)
    v.box(-24.8, 24.8, 13.6, 23.8, C["red"], 2.0)
    v.box(-23.8, 23.8, 14.6, 22.8, C["black"], 1.4)
    v.text("ODYSSEY", 0.0, 18.6, 7.6, C["white"], font="ariblk.ttf")
    v.word("m", C["ink"], 0.0, 7.0, 1.0)
    v.word("b", C["ink"], 0.0, 7.0, 1.0)
    return v.reg


def grip():
    """The ribbed patch at each end of the cartridge's sides."""
    v = View("grip", C["cart"])
    for k in range(12):
        v.box(k + 0.55, k + 0.95, 0.0, 21.5, C["strip"])
    return v.reg


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["case"])
    for draw in (back, plate, strip, bay, slot, label, grip):
        draw().paste(image)
        margin(image, L.REGIONS[draw.__name__], L.MARGIN)
    swatches(image, L.SWATCHES, C)
    still = Face(L.VIDEO_PX).picture(beam([(logo(), 1.0)], L.VIDEO_PX))
    for name, picture in (("vectrex_print.png", image), ("vectrex_screen.png", still)):
        path = os.path.join(out, name)
        picture.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
