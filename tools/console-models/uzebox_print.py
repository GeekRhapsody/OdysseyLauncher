"""The Uzebox card's printing, for the console theme's Uzebox model (uzebox.py, uzebox_parts.py). Two images:

- uzebox_print.png: the board from above (its red mask with the dark lines round its tracks, the pads and holes, the white
  silk screen with the UZEBOX name, drawn from its measured corners, and the soft shadow of what stands on it), and the faces
  of its parts: the chips' tops, the SD socket's shell, the SD card's label, the jacks' faces, the ports' pins, the resistors'
  bands, the capacitors' sleeves and ends, a strip of bright metal for what is round, and swatches.
- uzebox_pad.png: the kit's controller, laid out as snes_layout's PARTS for snes_pad.py: a Super Nintendo one in the American
  colours, unbranded, an empty frame moulded where the name would be.

Nothing is traced from a photograph but by its measurements (uzebox_layout.py). Run it with the system Python (Pillow):

    python tools/console-models/uzebox_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snes_layout as S  # noqa: E402
import uzebox_layout as L  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from snes_print import cross, fitted, ink, pad_point, stadium, swatches, traced  # noqa: E402
from windows_pc_print import FONTS, Region  # noqa: E402

C = {name: rgb(tone) for name, tone in L.COLOURS.items()}
SILK, HOLE = C["silk"], C["hole"]
GAP = shade(C["board"], -0.62)               # the line round a track, where the copper is cut away
POUR = (104, 38, 38)                         # the bare board between the tracks
SILK_FONT = "bahnschrift.ttf"
LETTERS = (170, 172, 176)                    # the controller's letters on its disc

# Warmer than they look in the photographs: the launcher's light from above is violet.
PAD = (188, 187, 177)
PAD_TONES = dict(pad=PAD, well=(112, 111, 106), dark=(24, 24, 24), rubber=(33, 33, 33), seam=(158, 142, 126), shoulder=(182, 181, 172),
                 cable=(36, 36, 36), plug=(78, 75, 69), x=(135, 132, 160), y=(135, 132, 160), a=(68, 69, 120), b=(68, 69, 120))
DISC = (86, 89, 97)


# ---- The board -------------------------------------------------------------------------------------------------------

def at(x, y):
    return x + L.WIDTH / 2, L.DEPTH - y


def turned_text(reg, text, size, x, y, fill, angle, font=SILK_FONT):
    """Text turned angle degrees anticlockwise, its middle at (x, y) of the region."""
    f = ImageFont.truetype(FONTS + font, max(1, round(size * reg.sx)))
    left, top, right, low = f.getbbox(text)
    tile = Image.new("RGBA", (right - left + 8, low - top + 8), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((4 - left, 4 - top), text, font=f, fill=fill)
    tile = tile.rotate(angle, expand=True, resample=Image.BICUBIC)
    px, py = reg.p(x, y)
    reg.img.alpha_composite(tile, (round(px - tile.width / 2), round(py - tile.height / 2)))


# The bare patches between the tracks, and the tracks: (points, how wide, ending in a hole or not).
POURS = (((-35.0, 39.5), (-31.5, 39.5), (-31.5, 20.5), (-24.0, 20.5), (-24.0, 17.0), (-35.0, 17.0)),
         ((-24.5, 21.5), (-20.5, 21.5), (-20.5, 12.0), (-24.5, 12.0)), ((-37.0, 7.6), (-25.0, 7.6), (-25.0, 0.6), (-35.0, 0.6)),
         ((14.6, 8.0), (30.0, 8.0), (27.5, 3.5), (14.6, 1.0)), ((-25.5, 20.9), (22.0, 20.9), (22.0, 39.5), (-25.5, 39.5)),
         ((-15.0, 41.5), (-10.0, 47.5), (-1.5, 50.5), (-1.5, 41.0)), ((15.5, 70.0), (19.5, 66.0), (19.5, 51.0), (17.5, 51.0), (15.5, 54.0)),
         ((-27.0, 53.0), (-22.0, 53.0), (-14.0, 45.0), (-14.0, 41.0), (-27.0, 41.0)))
TRACKS = (((-20.5, 18.8), (-7.0, 3.5)), ((7.8, 15.2), (14.2, 9.2), (14.2, 4.5)), ((14.2, 16.6), (17.0, 19.2)), ((4.4, 15.2), (7.0, 17.5)),
          ((-43.6, 10.5), (-43.6, 6.0), (-40.6, 3.2)), ((-38.3, 36.6), (-35.8, 33.6), (-35.8, 22.0), (-39.5, 15.5)),
          ((-41.0, 31.0), (-39.8, 32.2)), ((-38.0, 15.0), (-36.2, 19.4)), ((-26.0, 15.9), (-23.5, 13.0)), ((-39.0, 64.6), (-36.0, 62.0)),
          ((33.5, 36.0), (33.5, 27.0), (31.5, 24.0)), ((22.0, 19.9), (41.5, 19.9), (41.5, 21.2)), ((8.6, 71.5), (6.0, 68.0), (6.0, 59.0)),
          ((13.5, 71.5), (18.5, 66.5), (18.5, 53.0), (21.5, 50.0)), ((27.0, 51.0), (29.0, 48.5)), ((38.0, 51.0), (39.8, 48.4)),
          ((24.6, 9.2), (14.5, 9.2)), ((27.0, 8.0), (23.0, 5.6), (18.3, 5.6), (18.3, 4.6)), ((30.0, 8.0), (26.5, 4.6)),
          ((-46.8, 79.0), (-48.6, 74.0)), ((6.3, 58.5), (8.5, 56.5), (8.5, 53.5)), ((-20.8, 54.8), (-20.8, 47.0)), ((-10.6, 46.0), (-10.6, 41.0)))


def tracks(reg):
    for points in POURS:
        reg.poly([at(*p) for p in points], POUR)
    for points in TRACKS:
        line = [at(*p) for p in points]
        reg.line(line, GAP, 1.05)
        reg.line(line, C["board"], 0.5)
        for p in (line[0], line[-1]):
            reg.circle(*p, 0.75, GAP)
            reg.circle(*p, 0.48, C["board"])
            reg.circle(*p, 0.18, HOLE)


def shadows(reg):
    """What stands on the board darkens it: the launcher draws no shadows."""
    layer = Image.new("L", reg.img.size, 0)
    d = ImageDraw.Draw(layer)

    def spot(x0, x1, y0, y1, dark):
        d.rectangle([*reg.p(*at(x0, y1)), *reg.p(*at(x1, y0))], fill=dark)
    x0, x1, y0, y1, _ = L.MCU["socket"]
    spot(x0 - 0.6, x1 + 0.6, y0 - 0.6, y1 + 0.6, 190)
    for side in L.PORTS["at"]:
        spot(side - 17.0, side + 17.5, -1.0, 0.5, 150)
    for part in (L.DC["x"] + (66.5, 81.0), L.SVIDEO["x"] + (67.0, 81.0), L.ISP["x"] + (71.6, 80.5), L.SD["x"] + (51.0, 80.0),
                 L.REGULATOR["x"] + (47.5, 62.5), L.ENCODER["x"] + (52.0, 62.0)):
        spot(*part, 170)
    for x in L.RCA["at"].values():
        spot(x - 5.0, x + 5.0, 67.5, 80.0, 180)
    for (x, y), _, r, _ in L.CAPS + ((L.COIL["at"], None, 4.6, 0), (L.TRANSISTOR["at"], None, 2.3, 0)):
        spot(x - r, x + r, y - r, y + r, 190)
    for x, y, along, apart, _ in L.RESISTORS:
        a, b = (0.9, 3.2) if along else (3.2, 0.9)
        spot(x - a, x + a, y - b, y + b, 150)
    for x, y, w, deep, _ in L.CERAMICS:
        spot(x - w / 2, x + w / 2, y - deep / 2, y + deep / 2, 130)
    for name in ("reset", "power"):
        x, y = L.BUTTONS[name]
        spot(x - 3.1, x + 3.1, y - 3.1, y + 3.1, 170)
    layer = layer.filter(ImageFilter.GaussianBlur(0.9 * reg.sx)).point(lambda v: round(v * 0.72))
    dark = Image.new("RGBA", reg.img.size, (40, 8, 10, 255))
    dark.putalpha(layer)
    reg.over(dark)


def pad_hole(reg, x, y, r=0.95, hole=0.5, tone=SILK):
    reg.circle(*at(x, y), r + 0.16, GAP)
    reg.circle(*at(x, y), r, tone)
    reg.circle(*at(x, y), hole, HOLE)


def joints(reg):
    """The mounting holes and the places something is soldered to."""
    for x, y in L.MOUNTS:
        reg.circle(*at(x, y), 2.05, shade(C["board"], -0.45))
        reg.circle(*at(x, y), 1.6, HOLE)
    wide, y0, y1 = L.PAD_PLATES
    for side in L.PORTS["at"]:
        for pin in L.PINS:
            x = side + pin
            reg.rect_(*at(x - wide / 2 - 0.2, y1 + 0.2), *at(x + wide / 2 + 0.2, y0), GAP)
            reg.rect_(*at(x - wide / 2, y1), *at(x + wide / 2, y0), C["solder"])
    for x, y, along, apart, _ in L.RESISTORS + ((*L.DIODE[:2], 0, L.DIODE[2], 0),):
        for way in (-0.5, 0.5):
            pad_hole(reg, x + (0 if along else way * apart), y + (way * apart if along else 0), 0.95, 0.45, C["solder"])
    for name in ("reset", "power"):
        x, y = L.BUTTONS[name]
        for dx in (-3.25, 3.25):
            for dy in (-2.25, 2.25):
                pad_hole(reg, x + dx, y + dy, 1.0, 0.2, C["solder"])
    for x in L.REGULATOR["legs"]:
        reg.rect_(*at(x - 0.85, 45.6), *at(x + 0.85, 42.4), SILK, r=0.84)
    for x, y in ((-42.9, 65.6), (-47.6, 69.6), (-38.0, 74.8), (-22.0, 74.8)):
        reg.circle(*at(x, y), 1.75, C["solder"])


def holes(reg):
    """The holes of what the kit leaves out: the sockets' second places, the A/V header, MIDI IN's parts."""
    for k in range(5):                                       # the rows behind the ports
        pad_hole(reg, -35.0 + 2.54 * k, 8.65)
        pad_hole(reg, 22.3 + 2.54 * k, 8.6)
    for k in range(4):                                       # the A/V header
        for y in (42.0, 44.5):
            pad_hole(reg, -23.7 + 2.54 * k, y)
    for x, y in ((47.1, 42.9), (47.1, 40.4), (47.1, 35.3), (47.1, 32.8), (36.9, 45.5), (34.5, 42.9), (34.5, 32.8), (37.0, 30.5)):
        pad_hole(reg, x, y, 1.05, 0.55)
    for x, y, half in ((37.1, 37.9, 1.2), (33.6, 19.9, 0.7), (41.2, 19.9, 0.7)):
        reg.rect_(*at(x - half - 0.8, y + 0.85), *at(x + half + 0.8, y - 0.85), SILK, r=0.84)
        reg.circle(*at(x, y), 0.5, HOLE)
    for k in range(3):                                       # IC3, which the kit leaves out
        for y, hole in ((30.9, 30.1), (21.7, 22.5)):
            x = 24.8 + 2.54 * k
            reg.rect_(*at(x - 0.8, y + 1.5), *at(x + 0.8, y - 1.5), SILK, r=0.79)
            reg.circle(*at(x, hole), 0.45, HOLE)
    for y in (24.9, 22.4):
        for x in (32.4, 42.5):
            pad_hole(reg, x, y, 0.75, 0.4)


def outline(reg, x0, x1, y0, y1, width=0.2):
    reg.rect_(*at(x0, y1), *at(x1, y0), None, outline=SILK, width=width)


def silk_shapes(reg):
    """The silk screen's frames round the parts, and the empty places of those the kit leaves out."""
    outline(reg, -32.5, 21.4, 23.6, 38.2)
    for x, y, along, _, _ in L.RESISTORS[:1] + L.RESISTORS[7:10]:
        outline(reg, x - 3.7, x + 3.7, y - 1.4, y + 1.4)
    outline(reg, 24.0, 31.1, 32.5, 47.8)
    outline(reg, -2.0, 18.6, 42.0, 48.3)
    outline(reg, 8.1, 16.0, 54.6, 61.0)
    for x, y, w, deep, _ in L.CERAMICS[:4] + L.CERAMICS[8:]:
        outline(reg, x - w / 2 - 0.5, x + w / 2 + 0.8, y - deep / 2 - 0.4, y + deep / 2 + 0.3)
    outline(reg, -0.4, 4.4, 51.8, 61.6)
    outline(reg, L.REGULATOR["x"][0] - 0.4, L.REGULATOR["x"][1] + 0.5, 46.9, 62.9)
    outline(reg, L.DC["x"][0] - 0.3, L.DC["x"][1] + 0.5, 65.6, 80.0)
    outline(reg, L.SVIDEO["x"][0] - 0.3, L.SVIDEO["x"][1] + 1.0, 66.4, 80.0)
    for (x, y), _, r, _ in L.CAPS + ((L.COIL["at"], None, 4.7, 0), (L.DROP[:2], None, 2.5, 0)):
        reg.circle(*at(x, y), r + 0.45, outline=SILK, width=0.2)
    reg.line([at(-40.0, 11.0 + 2.0 * k) for k in range(10)], SILK, 0.25)
    x0, x1, y0, y1 = 23.7, 31.3, 23.4, 29.2                  # IC3
    outline(reg, x0, x1, y0, y1, 0.25)
    reg.circle(*at(x0 + 0.1, 26.3), 0.95, C["board"], outline=SILK, width=0.22)
    for y in (24.9, 22.4):
        outline(reg, 34.3, 40.7, y - 1.05, y + 1.05, 0.25)
        reg.line([at(33.3, y), at(34.3, y)], SILK, 0.3)
        reg.line([at(40.7, y), at(41.7, y)], SILK, 0.3)
    outline(reg, 35.2, 39.6, 18.9, 20.9, 0.3)
    reg.rect_(*at(38.8, 20.9), *at(39.3, 18.9), SILK)
    reg.poly([at(36.6, 20.6), at(36.6, 19.2), at(37.9, 19.9)], SILK)
    for line in (((35.8, 47.0), (39.6, 47.9), (44.2, 47.9), (44.2, 45.7), (47.6, 45.7)), ((47.6, 50.0), (47.6, 30.5)),
                 ((39.7, 47.9), (39.7, 28.4)), ((35.8, 29.3), (39.6, 28.3), (44.2, 28.3), (44.2, 30.4), (47.6, 30.4)),
                 ((33.6, 40.0), (39.6, 40.0)), ((33.6, 36.2), (39.6, 36.2)), ((33.6, 40.0), (33.6, 36.2))):
        reg.line([at(*p) for p in line], SILK, 0.25)


def gear(reg, x, y, r):
    """The open hardware mark beside POWER: a gear with a keyhole."""
    for k in range(8):
        a = math.radians(45 * k)
        if k != 6:
            ends = [(x + d * math.cos(a), y + d * math.sin(a)) for d in (r * 0.55, r)]
            reg.line([at(*p) for p in ends], SILK, r * 0.42)
    reg.circle(*at(x, y), r * 0.74, SILK)
    reg.circle(*at(x, y), r * 0.27, C["board"])
    reg.poly([at(x, y), at(x - r * 0.34, y - r * 0.86), at(x + r * 0.34, y - r * 0.86)], C["board"])


def silk_words(reg):
    for name in ("reset", "power"):
        x, y = L.BUTTONS[name]
        reg.text(name.upper(), SILK_FONT, 2.0, *at(x + 0.3, 18.1), SILK)
    reg.text("SNES  P1", SILK_FONT, 1.9, *at(-29.0, 6.0), SILK)
    reg.text("SNES  P2", SILK_FONT, 1.9, *at(28.3, 6.0), SILK)
    reg.text("LED1", SILK_FONT, 1.9, *at(0.8, 5.8), SILK)
    reg.text("+", SILK_FONT, 1.7, *at(3.2, 0.9), SILK)
    for text, x, y, size in (("C11", -45.2, 34.5, 1.9), ("C12", -40.1, 34.5, 1.9), ("C1", -7.7, 18.8, 1.9), ("C2", 15.4, 18.8, 1.9),
                             ("C5", 6.1, 60.6, 1.7), ("C4", 6.1, 57.9, 1.7), ("C3", 6.1, 55.4, 1.7), ("C6", 6.1, 53.1, 1.7), ("C7", -12.2, 46.8, 1.7),
                             ("C8", -3.9, 44.3, 1.7), ("C9", -16.7, 46.8, 1.7), ("C14", -25.2, 46.6, 1.7), ("C18", -21.4, 56.5, 1.7),
                             ("IC3", 27.6, 26.3, 1.8), ("R4", 37.5, 24.9, 1.6), ("R12", 37.5, 22.4, 1.6), ("D2", 37.2, 17.9, 1.7),
                             ("EXT", -41.5, 31.4, 1.7), ("1", -45.5, 31.0, 1.7)):
        reg.text(text, SILK_FONT, size, *at(x, y), SILK)
    for k, (left, right) in enumerate(zip(("GND", "PA4", "PA5", "PA6", "PA7", "PD3", "PD5", "VCC"),
                                          ("MISO", "MOSI", "SCK", "RESET", "RX", "TX", "PB1", "PB2"))):
        y = L.EXT["y"][1] - 2.54 * k
        reg.text(left, SILK_FONT, 1.55, *at(-45.6, y), SILK, anchor="rm")
        reg.text(right, SILK_FONT, 1.55, *at(-39.4, y), SILK, anchor="lm")
    for text, x, y, size in (("MCU", -33.6, 30.2, 2.2), ("7-12VDC", -48.6, 63.5, 1.7), ("VIDEO", -9.7, 74.5, 1.6), ("AUDIO", 2.8, 74.5, 1.6),
                             ("SVIDEO", -21.7, 69.0, 1.5), ("MIDI IN", 43.6, 38.5, 1.9), ("Uzebox  V1.2", 45.0, 14.6, 2.3),
                             ("http://uzebox.org", 47.6, 16.0, 1.9), ("C16", -36.0, 61.5, 1.6), ("C15", -36.3, 49.6, 1.6), ("A/V", -25.9, 43.2, 1.6),
                             ("C13", -11.9, 43.0, 1.6)):
        turned_text(reg, text, size, *at(x, y), SILK, 90)
    reg.text("Y70129", SILK_FONT, 1.5, *at(39.2, 8.0), SILK)
    turned_text(reg, "ISP", 1.7, *at(10.9, 70.4), SILK, 180)
    reg.text("TM", "arialbd.ttf", 1.1, *at(17.6, 13.3), SILK)
    for loop in L.NAME:
        line = [at(*p) for p in loop]
        reg.line(line + line[:2], SILK, 0.4)
        for p in line:
            reg.circle(*p, 0.2, SILK)
    gear(reg, 40.9, 13.5, 2.15)


def board():
    reg = Region(L.REGIONS["board"], L.WIDTH, L.DEPTH, C["board"])
    tracks(reg)
    silk_shapes(reg)
    joints(reg)
    holes(reg)
    silk_words(reg)
    shadows(reg)
    return reg


# ---- Its parts' faces ------------------------------------------------------------------------------------------------------

def graded(name, w, h, top, low):
    """A region shaded from its top edge to its bottom one."""
    reg = Region(L.REGIONS[name], w, h, top)
    for k in range(reg.img.height):
        t = k / reg.img.height
        reg.draw.line([0, k, reg.img.width, k], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, low)))
    return reg


def chip():
    x0, x1 = L.MCU["x"]
    y0, y1 = L.MCU["y"]
    w, h = x1 - x0, y1 - y0
    reg = graded("chip", w, h, (54, 54, 55), (42, 42, 43))
    for x in (10.4, 42.4):
        reg.circle(x, h / 2, 1.45, (50, 50, 55), outline=(88, 88, 94), width=0.16)
    reg.circle(0.0, h / 2, 1.5, (26, 26, 29), outline=(80, 80, 86), width=0.16)
    reg.circle(1.7, h - 2.2, 0.55, (40, 40, 44), outline=(80, 80, 86), width=0.12)
    for k, text in enumerate(("ATMEGA644", "20PU", "1224")):
        turned_text(reg, text, 1.5, 24.2 + 1.9 * k, h / 2 + (1.0, -0.6, -0.6)[k], (104, 104, 110), 90)
    return reg


def encoder():
    w, h = (L.ENCODER[k][1] - L.ENCODER[k][0] for k in "xy")
    reg = graded("encoder", w, h, (58, 58, 63), (44, 44, 48))
    reg.circle(w / 2, h, 0.9, (30, 30, 33), outline=(78, 78, 83), width=0.14)
    reg.rect_(1.5, h - 4.0, 4.0, h - 2.1, (72, 67, 56))        # its maker's mark and name can't be read in the photographs
    return reg


def shell():
    """The SD socket's shell from above: bare steel, its two springs cut out of it."""
    (x0, x1), (y0, y1) = L.SD["x"], L.SD["y"]
    w, h = x1 - x0, y1 - y0
    reg = graded("shell", w, h, (196, 190, 176), (168, 162, 150))
    edge = (120, 116, 112)
    reg.rect_(0.0, 0.0, w, h, None, outline=(158, 153, 148), width=0.35)
    for box in ((0.6, 6.2, 2.5, 10.9), (w - 1.8, 15.4, w - 0.1, 18.8)):
        reg.rect_(*box, HOLE, outline=edge, width=0.2)
    reg.rect_(0.9, 7.9, 1.7, 10.9, (180, 174, 162))
    return reg


def label():
    """The SD card's label, its top edge at the card's outer end, read from behind the board."""
    w, h, _ = L.SD["card"]
    reg = Region(L.REGIONS["card"], w, h, C["card"])
    face, black = (226, 226, 230), (28, 28, 34)
    reg.rect_(1.6, 2.6, w - 1.6, 24.0, face, r=1.3)
    turned_text(reg, "3.3V", 1.5, 7.6, 5.2, black, 180)
    turned_text(reg, "Memory Card", 3.1, 12.0, 8.0, black, 180, "GILB____.TTF" if os.path.exists(FONTS + "GILB____.TTF") else "arialbd.ttf")
    reg.line([(1.6, 10.2), (w - 1.6, 10.2)], black, 0.2)
    turned_text(reg, "256MB", 4.6, 13.4, 13.4, black, 180, "arialbd.ttf")
    reg.draw.ellipse(reg.box(2.6, 11.2, 5.9, 13.8), fill=(40, 74, 170))
    return reg


def svideo():
    """S-Video's shield from above."""
    (x0, x1), (y0, y1) = L.SVIDEO["x"], L.SVIDEO["y"]
    w, h = x1 - x0, y1 - y0
    reg = graded("svideo", w, h, (204, 201, 188), (182, 179, 168))
    reg.circle(w / 2, h / 2 - 0.2, 2.5, outline=(158, 155, 145), width=0.22)
    for k in range(3):
        reg.line([(w / 2 - 1.1, h / 2 - 1.4 + 1.2 * k), (w / 2 + 1.1, h / 2 - 1.4 + 1.2 * k)], (160, 157, 147), 0.25)
    return reg


def svface():
    """S-Video's socket, seen from behind the board."""
    x0, x1, _, high = L.SVIDEO["face"]
    w = x1 - x0
    reg = Region(L.REGIONS["svface"], w, high, (34, 34, 38))
    r, z = L.SVIDEO["ring"]
    y = high - z
    reg.circle(w / 2, y, r + 0.25, C["silver"])
    reg.circle(w / 2, y, r - 0.25, (20, 20, 22))
    reg.circle(w / 2, y, 3.9, (40, 40, 44))
    for dx, dy, a, b in ((-2.3, -1.3, 0.8, 0.5), (2.3, -1.3, 0.8, 0.5), (-2.3, 1.0, 0.8, 0.5), (2.3, 1.0, 0.8, 0.5), (0.0, 2.9, 1.1, 0.6)):
        reg.rect_(w / 2 + dx - a, y + dy - b, w / 2 + dx + a, y + dy + b, HOLE)
    return reg


def dcface():
    w, high = L.DC["x"][1] - L.DC["x"][0], L.DC["front"][2]
    reg = graded("dcface", w, high, (52, 52, 57), (34, 34, 38))
    r, z = L.DC["hole"]
    reg.circle(w / 2, high - z, r + 0.2, (66, 66, 72))
    reg.circle(w / 2, high - z, r, HOLE)
    reg.circle(w / 2, high - z, 0.95, (190, 188, 182))
    return reg


def rcaface():
    """An RCA jack's end, its plastic ring left white: each jack tints it its own colour."""
    lip = L.RCA["lip"]
    reg = Region(L.REGIONS["rcaface"], 2 * lip, 2 * lip, (188, 186, 182))
    reg.circle(lip, lip, L.RCA["ring"] + 0.25, (96, 94, 92))
    return reg


def port():
    """The front of a port's two blocks, from the left one's left end: their holes, a pin in each."""
    left, right = L.PORTS["blocks"][0][0], L.PORTS["blocks"][1][1]
    half = L.PORTS["block_half"]
    reg = Region(L.REGIONS["port"], right - left, 2 * half, (58, 58, 64))
    for x in L.HOLES:
        reg.circle(x - left, half, 1.75, (84, 84, 91))
        reg.circle(x - left, half, 1.55, HOLE)
        reg.circle(x - left, half - 0.3, 0.5, (176, 174, 170))
    return reg


def regulator():
    (x0, x1), (y0, y1, _) = L.REGULATOR["x"], L.REGULATOR["body"]
    w, h = x1 - x0, y1 - y0
    reg = graded("regulator", w, h, (56, 56, 61), (44, 44, 48))
    reg.circle(w / 2, h / 2, 0.75, (34, 34, 38), outline=(70, 70, 75), width=0.14)
    return reg


def switch():
    s = L.BUTTONS["size"]
    reg = Region(L.REGIONS["switch"], s, s, (186, 189, 192))
    for x in (0.95, s - 0.95):
        for y in (0.95, s - 0.95):
            reg.circle(x, y, 0.68, (30, 30, 33))
    reg.circle(s / 2, s / 2, 2.05, (120, 122, 125))
    return reg


def capend():
    """A capacitor's end: bare aluminium scored with a cross, the black sleeve's rim."""
    reg = Region(L.REGIONS["capend"], 2.0, 2.0, (36, 36, 40))
    reg.circle(1.0, 1.0, 0.8, (190, 188, 180))
    for a in (20, 110):
        x, y = 0.74 * math.cos(math.radians(a)), 0.74 * math.sin(math.radians(a))
        reg.line([(1 - x, 1 - y), (1 + x, 1 + y)], (164, 162, 160), 0.07)
    return reg


def coil():
    reg = Region(L.REGIONS["coil"], 2.0, 2.0, (70, 72, 78))
    reg.circle(1.0, 1.0, 0.96, (104, 108, 116))
    return reg


def crystal():
    w, h = L.CRYSTAL["size"]
    reg = graded("crystal", w, h, (186, 179, 164), (160, 153, 140))
    reg.text("28.6EW30", SILK_FONT, 1.3, w / 2, h / 2 + 0.7, (134, 129, 124))
    return reg


def ext():
    """The EXT header's black strip from above, notched between its pins."""
    w, h = 5.08, 8 * 2.54
    reg = Region(L.REGIONS["ext"], w, h, (42, 42, 46))
    for k in range(9):
        for x in (0.0, w):
            y = 2.54 * k
            reg.poly([(x - 0.6, y), (x, y - 0.6), (x + 0.6, y), (x, y + 0.6)], POUR)
    return reg


def sleeve():
    """A capacitor's sleeve unrolled: glossy black, its stripe and its print, the light down it."""
    reg = Region(L.REGIONS["sleeve"], 360.0, L.CAP_HIGH, (34, 34, 38))
    for a, wide, tone in ((96.0, 26.0, (66, 67, 73)), (276.0, 30.0, (60, 61, 67))):
        reg.rect_(a - wide / 2, 0.0, a + wide / 2, L.CAP_HIGH, tone)
    reg.rect_(150.0, 0.0, 210.0, L.CAP_HIGH, (104, 112, 122))
    for z in (2.6, 6.0, 9.4):
        reg.rect_(172.0, z - 0.9, 188.0, z + 0.9, (74, 79, 86))
    for a in (20.0, 320.0):
        for k in range(7):
            reg.rect_(a - 9.0, 1.9 + 1.2 * k, a + 9.0, 2.5 + 1.2 * k, (118, 119, 122))
    for z0, z1, tone in ((0.0, 0.9, (26, 26, 29)), (L.CAP_HIGH - 0.8, L.CAP_HIGH, (24, 24, 27))):
        reg.rect_(0.0, z0, 360.0, z1, tone)
    return reg


def chrome():
    """Bright metal round a barrel lying down, once round it from its left side over its top: the sky above, the dark below."""
    reg = Region(L.REGIONS["chrome"], 360.0, 1.0, C["silver"])
    stops = ((0, 112), (35, 150), (70, 226), (110, 232), (150, 158), (180, 110), (230, 66), (270, 84), (315, 64), (360, 112))
    for k in range(reg.img.width):
        a = 360.0 * k / reg.img.width
        v = next(v0 + (v1 - v0) * (a - a0) / (a1 - a0) for (a0, v0), (a1, v1) in zip(stops, stops[1:]) if a0 <= a <= a1)
        reg.draw.line([k, 0, k, reg.img.height], fill=(round(v), round(v * 0.985), round(v * 0.96)))
    return reg


BANDS = (((222, 128, 52), (222, 128, 52), (40, 30, 28), (40, 30, 28), (110, 60, 36)), ((110, 60, 36), (40, 130, 80), (40, 30, 28), (110, 60, 36), (110, 60, 36)),
         ((40, 30, 28), (196, 62, 44), (40, 30, 28), (40, 30, 28), (110, 60, 36)), ((150, 150, 156), (110, 60, 36), (222, 128, 52), (40, 30, 28), (110, 60, 36)))


def bands():
    """Four resistors' blue bodies, one under another, each with its five bands along it; lit along its middle."""
    reg = Region(L.REGIONS["bands"], 100.0, 4.0, C["resistor"])
    for k, tones in enumerate(BANDS):
        for x, tone in zip((16.0, 33.0, 46.0, 59.0, 84.0), tones):
            reg.rect_(x - 3.4, k, x + 3.4, k + 1, tone)
    light = Image.new("RGBA", reg.img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(light)
    for y in range(reg.img.height):
        t = (y / reg.img.height * 4) % 1 * 2 - 1                      # -1 and 1 at its two sides, 0 on top
        d.line([0, y, reg.img.width, y], fill=(255, 255, 255, round(70 * max(0.0, 1 - abs(t) * 3))) if abs(t) < 0.34 else (0, 0, 0, round(150 * (abs(t) - 0.34))))
    reg.over(light)
    return reg


def lamp():
    """The lamp lit: yellow-green at its top, its green glass at its foot."""
    reg = Region(L.REGIONS["lamp"], 1.0, 1.0, (252, 255, 62))
    for k in range(reg.img.height):
        t = min(1.0, max(0.0, (k / reg.img.height - 0.4) / 0.4))
        reg.draw.line([0, k, reg.img.width, k], fill=tuple(round(a + (b - a) * t) for a, b in zip((252, 255, 62), (112, 188, 96))))
    return reg


# ---- The controller --------------------------------------------------------------------------------------------------------

def face():
    """The controller's face from above."""
    left, right, near, far = S.PAD_VIEW
    reg = Region(S.PARTS["face"], right - left, far - near, PAD)
    P = S.PAD
    (cx, cy), ring = P["cross"]["at"], P["cross"]["ring"]
    reg.circle(*pad_point(cx, cy), ring + 0.2, outline=shade(PAD, 0.4), width=0.3)
    reg.circle(*pad_point(cx, cy), ring, outline=shade(PAD, -0.22), width=0.4)
    dx, dy, r = P["disc"]
    reg.circle(*pad_point(dx, dy), r + 0.15, shade(DISC, -0.2))
    reg.circle(*pad_point(dx, dy), r - 0.15, DISC)
    for one, other in (("y", "x"), ("b", "a")):
        for grow, tone in ((0.3, shade(DISC, -0.3)), (0.0, PAD)):
            stadium(reg, P["buttons"][one], P["buttons"][other], P["pod"] + grow, tone)
    q = P["pills"]
    c, s = math.cos(math.radians(q["turn"])) * q["half"], math.sin(math.radians(q["turn"])) * q["half"]
    for x, y in (q["select"], q["start"]):
        stadium(reg, (x - c, y - s), (x + c, y + s), q["hole"] + 0.75, shade(PAD, -0.07))
    for name in "xyab":
        ink(reg, traced(name), pad_point, LETTERS)
    x0, y0 = pad_point(-20.5, 25.0)                          # the empty frame moulded where the name would be
    reg.rect_(x0, y0, x0 + 30.5, y0 + 8.0, None, r=3.9, outline=shade(PAD, -0.12), width=0.35)
    for name, a, b in (("pad-select", -20.5, -10.0), ("pad-start", -3.5, 6.0)):
        ink(reg, fitted(traced(name), a, b, -14.9, -12.2), pad_point, shade(PAD, -0.2))
    return reg


def plug():
    """The plug's top, its end at the port uppermost: the two grips across it, each a dark line with a lighter ledge before it."""
    wide, deep = L.PLUG["x"][1] - L.PLUG["x"][0], L.PLUG["y"][0] - L.PLUG["y"][1]
    tone = PAD_TONES["plug"]
    reg = Region(S.PARTS["plug"], wide, deep, tone)
    for y, half in L.PLUG["bars"]:
        d = L.PLUG["y"][0] - y
        reg.rect_(wide / 2 - half, d, wide / 2 + half, d + 2.6, shade(tone, 0.12), r=0.6)
        reg.rect_(wide / 2 - half, d - 0.9, wide / 2 + half, d + 0.5, shade(tone, -0.4), r=0.6)
    return reg


def controller():
    image = Image.new("RGB", (S.ATLAS, S.ATLAS), PAD)
    for reg in (face(), plug()):
        reg.paste(image)
    arms = cross()
    tone = PAD_TONES["rubber"]
    dark = arms.img.convert("L").point(lambda v: min(255, round(v * 0.62)))   # snes_print's is the Super Famicom's grey
    arms.img = Image.merge("RGBA", [dark.point(lambda v, k=k: min(255, round(v * tone[k] / tone[0]))) for k in range(3)] + [arms.img.getchannel("A")])
    arms.paste(image)
    swatches(image, S.PART_SWATCHES, PAD_TONES)
    return image


def main(out):
    os.makedirs(out, exist_ok=True)
    image = Image.new("RGB", (L.ATLAS, L.ATLAS), C["black"])
    for reg in (board(), chip(), encoder(), shell(), label(), svideo(), svface(), dcface(), rcaface(), port(), regulator(), switch(), capend(),
                coil(), crystal(), ext(), sleeve(), chrome(), bands(), lamp()):
        reg.paste(image)
    swatches(image, L.SWATCHES, C)
    for name, picture in (("print", image), ("pad", controller())):
        path = os.path.join(out, f"uzebox_{name}.png")
        picture.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
