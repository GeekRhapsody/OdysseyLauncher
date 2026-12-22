"""The Sega Saturn card's printing (saturn_print.png and saturn_media.png), for the console theme's model (saturn.py),
laid out as saturn_layout.REGIONS and MEDIA say.

`print`: the console from above (the planet and SEGA SATURN on the lid, its three grips, SEGA at the front left, the
panels' lines, the smoked strip with POWER and ACCESS, the buttons' moulded names, CARTRIDGE INPUT) and swatches. `media`:
the ports' recess from in front, the back (the battery's door, the rating plate, the connectors), the sides' ribs, the
well under the lid (the laser's plate and its yellow warning, the moulded rings), the controller from above and the CD's
label (a made-up game, Odyssey).

The planet and SEGA SATURN are the Saturn's own (saturn_logo.svg, and Japan's saturn_logo_jp.svg: Wikimedia Commons'
Sega_Saturn_Black_Logo.svg and Sega_Saturn_(Japan)_(Black_Planet).svg, public domain as text logos), SEGA's mark too
(sega_logo.svg); each is drawn from its shape, in our ink. With saturnjp, the white HST-3220's (saturnjp_print.png and
saturnjp_media.png): its moulded lines, its magenta OPEN and grey POWER and RESET, Japan's logo with its magenta S, and
its white controller. Run it with the system Python (Pillow) and ImageMagick's `magick`:

    python tools/console-models/saturn_print.py <out folder> [saturn|saturnjp]
"""

import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import saturn_layout as L  # noqa: E402
from dreamcast_print import mask, moulded, shade, soft, stamp  # noqa: E402
from psp_print import ship, space  # noqa: E402
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import Region  # noqa: E402

SERIF = "BOOKOSB.TTF"
INK = (206, 207, 210)                                      # the black Saturn's silver letters
SMOKE = (13, 13, 20)
MAGENTA = (198, 56, 122)
YELLOW = (236, 206, 40)


def tones():
    """The swatches' colours, for the kind."""
    case = rgb(L.COLOURS["case"])
    black = L.KIND == "saturn"
    dark = (9, 9, 10) if black else (62, 63, 64)
    return dict(case=case, lower=shade(case, -0.06), line=shade(case, -0.55 if black else -0.35),
                gap=shade(case, -0.62 if black else -0.5), black=(8, 8, 9) if black else (34, 35, 36),
                vent=(5, 5, 6), smoke=SMOKE,
                window=(12, 13, 18) if black else (44, 49, 56), well=shade(case, -0.12), skirt=shade(case, -0.25),
                plate=dark, steel=(120, 118, 112), gold=(212, 176, 96), flap=flap_tone(),
                tab=shade(flap_tone(), 0.5 if black else -0.1), cable=(24, 24, 26) if black else (84, 88, 92),
                plug=(30, 30, 33) if black else (112, 113, 110), nose=(150, 150, 152), lit=(255, 92, 40),
                green=(90, 240, 120), green_off=(60, 66, 62), button=button_tone(),
                accent=button_tone() if black else MAGENTA)


def flap_tone():
    return shade(rgb(L.COLOURS["case"]), 0.05) if L.KIND == "saturn" else (156, 164, 173)


def button_tone():
    return (37, 37, 41) if L.KIND == "saturn" else (156, 163, 172)


def raised(base):
    """What a moulded word is drawn from: on black, lighter than the plastic, or it would be lost."""
    return shade(base, 1.0) if L.KIND == "saturn" else base


def cropped(coverage, a, b):
    """A mask's columns from a part a to b of its width, cropped to its ink."""
    part = coverage.crop((round(coverage.width * a), 0, round(coverage.width * b), coverage.height))
    return part.crop(part.getbbox())


# ---- The console from above ------------------------------------------------------------------------------------------

def at_top(x, y):
    return x + L.WIDTH / 2, L.DEPTH - y


def sweep_marks(reg, base):
    """The light and shade in the lid's hollow: dark under its front edge, lit up its back."""
    xs = [-63.0 + 126.0 * k / 60 for k in range(61)]
    edges = [(x, *L.sweep_edges(x)) for x in xs]
    k = 1.0 if L.KIND == "saturn" else 0.35
    for t, wide, tone, strength in ((0.62, 5.0, 0.16, 120), (0.94, 1.0, 0.42, 190), (0.1, 1.5, -0.5, 230)):
        soft(reg, [at_top(x, a + (b - a) * t) for x, a, b in edges], wide, shade(base, tone * k), 0.5, strength)


def lid_marks(reg, base):
    """The lid's planet and name, and its three grips."""
    sweep_marks(reg, base)
    if L.KIND == "saturn":
        logo = mask("saturn_logo.svg", 900)
        planet, name = cropped(logo, 0.0, 0.21), cropped(logo, 0.21, 1.0)
        stamp(reg, planet, *at_top(*L.PLANET["at"]), L.PLANET["size"][1], INK)
        stamp(reg, name, *at_top(*L.WORDMARK["at"]), L.WORDMARK["size"][0] * name.height / name.width, INK)
        reg.text("TM", "arial.ttf", 1.4, *at_top(25.4, 78.8), INK)
    else:
        japanese_logo(reg)
    for a, b in L.TICKS:
        soft(reg, [at_top(*a), at_top(*b)], 0.8, shade(base, -0.45), 0.18, 235)
        lift = [at_top(p[0] - 0.5, p[1] + 0.5) for p in (a, b)]
        soft(reg, lift, 0.4, shade(base, 0.35), 0.12, 200)


def japanese_logo(reg):
    """Japan's logo in dark ink, the S that SATURN starts with in magenta."""
    logo = mask("saturn_logo_jp.svg", 900)
    (x, y), (wide, _) = L.WORDMARK["at"], L.WORDMARK["size"]
    height = wide * logo.height / logo.width
    s = logo.copy()                                        # the S: what stands above and below the other letters' line
    left, right = round(logo.width * 0.484), round(logo.width * 0.549)
    s.paste(0, (0, 0, left, logo.height))
    s.paste(0, (right, 0, logo.width, logo.height))
    stamp(reg, logo, *at_top(x, y), height, (52, 55, 60))
    stamp(reg, s, *at_top(x, y), height, (186, 40, 70))


def panel_lines(reg, base):
    """The lines round the side panels and the pips on them; on the HST-3220, its own."""
    dark, light = shade(base, -0.55 if L.KIND == "saturn" else -0.22), shade(base, 0.22)

    def line(points):
        reg.line([at_top(x + 0.35, y) for x, y in points], light, 0.35)
        reg.line([at_top(x, y) for x, y in points], dark, 0.75)
    for s in (-1, 1):
        if L.KIND == "saturn":
            line([(s * L.PANELS, L.DEPTH), (s * L.PANELS, 45.0)])
            line([(s * L.PANELS, L.CROSS), (s * 131.0, L.CROSS)])
            for x, y in L.DOTS:
                reg.circle(*at_top(s * x, y), 0.55, shade(base, 0.22))
        else:
            for points in L.MK2_LINES:
                line([(s * x, y) for x, y in points])
    crest = L.SLOT["crest"] + [(-x, y) for x, y in L.SLOT["crest"][-2::-1]]
    soft(reg, [at_top(x, y - 0.4) for x, y in crest], 0.7, shade(base, 0.16), 0.25, 160)


def strip_marks(reg):
    """The smoked strip: its colour, its dark edge, POWER and ACCESS on it."""
    B = L.BAND
    half = B["back"][::-1] + B["side"] + [(-84.0, 3.4), (0.0, 0.0)]
    outline = [at_top(x, y) for x, y in L.mirrored(half)]
    reg.poly(outline, SMOKE)
    reg.line(outline + outline[:1], (2, 2, 3), 1.1)
    for word, (x, y, wide) in L.WORDS.items():
        n = len(word)
        for k, c in enumerate(word):
            reg.text(c, SERIF, 3.5, *at_top(x + (k - (n - 1) / 2) * wide * 0.92 / (n - 1), y), INK)


def turned(reg, word, size, x, y, degrees, base):
    """A word moulded along a button that leans."""
    layer = Region((0, 0, 200, 100), 24.0, 12.0, base + (0,))
    moulded(layer, word, size, 12.0, 6.0, raised(base))
    word_ = layer.img.rotate(degrees, resample=Image.BICUBIC)
    w, h = round(24.0 * reg.sx), round(12.0 * reg.sy)
    px, py = reg.p(x, y)
    reg.img.alpha_composite(word_.resize((w, h), Image.LANCZOS), (round(px - w / 2), round(py - h / 2)))


def button_marks(reg):
    """The buttons' faces and their moulded names."""
    B, tone = L.BUTTONS, button_tone()
    a, b, turn = B["oval"]
    lean = math.radians(turn)
    for name in ("power", "reset"):
        x, y = B[name]
        oval = [(a * math.cos(t), b * math.sin(t)) for t in [2 * math.pi * k / 60 for k in range(60)]]
        reg.poly([at_top(x + (u * math.cos(lean) - v * math.sin(lean)) * 1.05,
                         y + (u * math.sin(lean) + v * math.cos(lean)) * 1.05) for u, v in oval], tone)
        turned(reg, name.upper(), 2.8 if turn else 2.3, *at_top(x, y), turn, tone)
    opener = tone if L.KIND == "saturn" else MAGENTA
    reg.poly([at_top(x * 1.02, y) for x, y in L.open_bar()], opener)
    moulded(reg, "OPEN", 3.4, *at_top(0.0, 15.4), raised(opener))


def slot_marks(reg):
    """The slot's flap and the name in its thumb groove."""
    S, tone = L.SLOT, flap_tone()
    reg.rect_(*at_top(-S["middle"], S["back"]), *at_top(S["middle"], S["front"]), tone)
    half, y0, y1 = S["groove"]
    reg.rect_(*at_top(-half, y1), *at_top(half, y0), shade(tone, -0.22), r=3.2)
    moulded(reg, "CARTRIDGE INPUT", 3.0, *at_top(0.0, (y0 + y1) / 2), raised(shade(tone, -0.1)), "arialbd.ttf")


def top():
    """The console from above: x across, y down from the back to the front."""
    base = rgb(L.COLOURS["case"])
    reg = Region(L.REGIONS["top"], L.WIDTH, L.DEPTH, base)
    panel_lines(reg, base)
    lid_marks(reg, base)
    slot_marks(reg)
    if L.KIND == "saturn":
        strip_marks(reg)
        stamp(reg, sega(), *at_top(*L.MAKER["at"]), L.MAKER["size"][1], INK)
        reg.text("TM", "arial.ttf", 1.4, *at_top(-97.4, 21.4), INK)
    button_marks(reg)
    return reg


def sega():
    """SEGA's mark without its (R)."""
    logo = mask("sega_logo.svg", 600)
    ImageDraw.Draw(logo).rectangle([logo.width * 0.95, 0, logo.width, logo.height * 0.25], fill=0)
    return logo


# ---- The console's other sides ---------------------------------------------------------------------------------------

def view(region, bounds, base):
    """A region of `media` showing bounds (left, right, bottom, top), and where a point goes in it."""
    x0, x1, z0, z1 = bounds
    reg = Region(L.MEDIA[region], x1 - x0, z1 - z0, base)
    return reg, lambda x, z: (x - x0, z1 - z)


def front():
    """The ports' recess: CONTROL 1 and 2 moulded beside them; the dark round them."""
    base = shade(rgb(L.COLOURS["case"]), -0.05)
    reg, at = view("front", L.FRONT_VIEW, base)
    for s, name in ((-1, "1"), (1, "2")):
        moulded(reg, "CONTROL", 2.5, *at(s * 43.6, 17.6), raised(base), "ARIALN.TTF")
        moulded(reg, name, 2.5, *at(s * 43.6, 14.0), raised(base), "ARIALN.TTF")
        reg.line([at(s * 50.2, 0.0), at(s * 50.2, 25.0)], shade(base, -0.4), 0.4)
    z0, z1 = L.PORTS["z"]
    for x in L.PORTS["x"]:
        half = L.PORTS["half"] + 0.4
        reg.rect_(*at(x - half, z1 - 1.0), *at(x + half, z0 - 0.4), shade(base, -0.5))
        reg.line([at(x - half, z0 - 0.7), at(x + half, z0 - 0.7)], shade(base, 0.5), 0.35)
    return reg


def back():
    """The back, seen from behind."""
    base = rgb(L.COLOURS["case"])
    x0, x1, z0, z1 = L.BACK_VIEW
    reg = Region(L.MEDIA["back"], x1 - x0, z1 - z0, shade(base, -0.06))

    def at(x, z):                                          # from behind: x runs right to left
        return x1 - x, z1 - z
    R = L.REAR_PARTS
    a, b, low, high = R["door"]
    reg.rect_(*at(b, high), *at(a, low), None, r=1.0, outline=shade(base, -0.6), width=0.6)
    soft(reg, [at(98.0, 37.6), at(90.0, 31.4), at(82.0, 37.6)], 1.0, shade(base, -0.3), 0.15, 230)
    moulded(reg, "OPEN", 2.6, *at(90.0, 40.4), base)
    plate(reg, at, base)
    a, b, low, high = R["comm"]
    reg.rect_(*at(b, high), *at(a, low), (8, 8, 9))
    reg.rect_(*at(b - 1.6, high - 1.4), *at(a + 1.6, high - 4.6), (92, 84, 60))
    reg.rect_(*at(b, low + 2.0), *at(a, low), shade(base, 0.12))
    moulded(reg, "COMMUNICATION", 1.9, *at(-69.0, 13.8), base)
    moulded(reg, "CONNECTOR", 1.9, *at(-69.0, 10.6), base)
    (x, z, r) = R["av"]
    reg.circle(*at(x, z), r + 0.8, shade(base, -0.3))
    reg.circle(*at(x, z), r, (10, 10, 11))
    reg.circle(*at(x, z), r * 0.72, (58, 60, 64))
    for k in range(10):
        t = 2 * math.pi * k / 10
        reg.circle(*at(x + 3.2 * math.cos(t), z + 3.2 * math.sin(t)), 0.5, (8, 8, 9))
    moulded(reg, "A/V OUT", 1.9, *at(-95.0, 13.8), base)
    a, b, low, high = R["inlet"]
    reg.rect_(*at(b, high), *at(a, low), shade(base, -0.12), r=1.5)
    reg.rect_(*at(b - 1.6, high - 2.0), *at(a + 1.6, low + 1.6), (14, 14, 15), r=4.6)
    for k in (-1, 1):
        reg.circle(*at((a + b) / 2 + k * 4.3, high - 5.0), 1.1, (190, 188, 182))
        reg.circle(*at((a + b) / 2 + k * 13.6, high - 5.0), 2.4, (70, 70, 72))
    moulded(reg, "AC IN", 2.1, *at(-61.6, 40.8), base)
    return reg


def plate(reg, at, base):
    """The rating plate, its words the right way round from behind."""
    a, b, low, high = L.REAR_PARTS["plate"]
    dark = shade(base, -0.5) if L.KIND == "saturn" else (66, 70, 77)
    reg.rect_(*at(b + 0.8, high + 0.8), *at(a - 0.8, low - 2.4), shade(base, -0.25))
    reg.rect_(*at(b, high), *at(a, low), dark)
    left, ink = b - 2.4, shade(INK, -0.15)

    def text(s, size, dx, z, font="arial.ttf"):
        reg.text(s, font, size, *at(left - dx, z), ink, anchor="lm")
    logo = sega()
    stamp(reg, logo, *at(left - 8.0, 34.6), 4.6, ink)
    text("SEGA SATURN", 3.4, 20.0, 34.4)
    model, power, made = (("Model No. : MK-80200-50", "Power Source : 220-240V  ~50/60Hz  20W", "PRODUCED TO EN60065")
                          if L.KIND == "saturn" else ("MODEL NO. HST-3220", "AC 100V  50/60Hz  12W", "MADE IN JAPAN"))
    text(model, 3.0, 0.0, 28.6)
    text(power, 3.0, 0.0, 24.6)
    text(made, 2.4, 0.0, 19.6)
    text("SEGA Enterprises, Ltd.", 2.6, 0.0, 16.0)
    reg.rect_(*at(left - 46.0, 18.0), *at(left - 74.0, 14.6), (204, 204, 200))


def front_sega():
    """SEGA on the HST-3220's front."""
    w, h = L.FRONT_SEGA["size"]
    reg = Region(L.MEDIA["sega"], w, h, rgb(L.COLOURS["case"]))
    stamp(reg, sega(), w / 2, h / 2, h * 0.94, (98, 104, 110))
    return reg


def side():
    """A side between the feet: its upright grooves."""
    base = shade(rgb(L.COLOURS["case"]), -0.04)
    reg, at = view("side", L.SIDE_VIEW, base)
    z0, z1 = L.SIDE_VIEW[2:]
    for y in L.RIBS:
        reg.line([at(y - 0.35, z0), at(y - 0.35, z1)], shade(base, 0.14), 0.4)
        reg.line([at(y, z0), at(y, z1)], shade(base, -0.5), 0.7)
    return reg


def well():
    """The well's floor from above."""
    black = L.KIND == "saturn"
    base = (24, 24, 26) if black else (120, 124, 128)
    reg, at = view("well", L.WELL_VIEW, base)
    W, line = L.WELL, shade(base, 0.5 if black else -0.25)
    cx, cy = W["at"]
    for r in W["arcs"]:
        ring = [math.radians(a) for a in range(200, 341, 4)]
        soft(reg, [at(cx + r * math.cos(a), cy + r * math.sin(a)) for a in ring], 0.7, line, 0.15, 220)
    for x0, x1, y0, y1 in W["hollows"]:
        reg.rect_(*at(x0, y1), *at(x1, y0), shade(base, -0.3), r=2.0, outline=line, width=0.5)
    for k in range(-16, -67, -5):                          # the block of small print between the rings, on the right
        a = math.radians(k)
        for r in (45.5, 48.5, 51.5, 54.5):
            soft(reg, [at(cx + r * math.cos(a), cy + r * math.sin(a)),
                       at(cx + r * math.cos(a - 0.06), cy + r * math.sin(a - 0.06))], 0.8, line, 0.1, 150)
    x0, x1, y0, y1 = W["plate"]
    reg.rect_(*at(x0, y1), *at(x1, y0), (12, 12, 13))
    reg.rect_(*at(-6.0, y1 - 4.0), *at(6.6, 122.0), (4, 4, 5), r=1.0)
    reg.rect_(*at(-3.0, y1 - 8.0), *at(2.0, 150.0), (58, 58, 60))
    reg.circle(*at(0.0, 142.0), 3.6, (150, 148, 140))
    reg.circle(*at(0.0, 142.0), 2.4, (60, 76, 104))
    x, y, w, h = 42.0, 127.6, 12.4, 60.0                   # the laser's warning
    reg.rect_(*at(x - w / 2, y + h / 2), *at(x + w / 2, y - h / 2), YELLOW, r=1.0)
    reg.poly([at(x - 4.6, y + h / 2 - 11.4), at(x + 4.6, y + h / 2 - 11.4), at(x, y + h / 2 - 2.6)], (16, 16, 14))
    reg.poly([at(x - 3.0, y + h / 2 - 10.4), at(x + 3.0, y + h / 2 - 10.4), at(x, y + h / 2 - 4.8)], YELLOW)
    reg.circle(*at(x, y + h / 2 - 8.6), 1.1, (16, 16, 14))
    reg.rect_(*at(x - 4.8, y + h / 2 - 13.4), *at(x + 4.8, y - h / 2 + 1.6), None, outline=(16, 16, 14), width=0.7)
    for k in range(4):
        reg.line([at(x - 3.0 + 2.0 * k, y + h / 2 - 16.0), at(x - 3.0 + 2.0 * k, y - h / 2 + 5.0)], (60, 54, 20), 0.6)
    return reg


def disc():
    """The CD's label side: the silver rim, the label (a made-up game, Odyssey), the clear hub."""
    r = L.DISC["r"]
    reg = Region(L.MEDIA["disc"], 2 * r, 2 * r, (196, 198, 204))
    art = space((480, 480)).convert("RGB")
    ship(ImageDraw.Draw(art), 140, 300, 3.0, "#FFFFFF", "#FFB23C")
    hole = Image.new("L", art.size, 0)
    ImageDraw.Draw(hole).ellipse([10, 10, 470, 470], fill=255)
    ImageDraw.Draw(hole).ellipse([168, 168, 312, 312], fill=0)
    x0, y0, x1, y1 = reg.box(4.0, 4.0, 2 * r - 4.0, 2 * r - 4.0)
    size = (round(x1 - x0), round(y1 - y0))
    reg.img.paste(art.resize(size, Image.LANCZOS), (round(x0), round(y0)), hole.resize(size, Image.LANCZOS))
    reg.text("ODYSSEY", "ariblk.ttf", 12.0, r, r - 30.0, (255, 214, 70))
    logo = cropped(mask("saturn_logo.svg", 900), 0.21, 1.0)
    stamp(reg, logo, r, r + 36.0, 40.0 * logo.height / logo.width, (236, 236, 240))
    reg.circle(r, r, 18.0, (200, 204, 210))
    reg.circle(r, r, L.DISC["hole"], (24, 24, 26))
    return reg


def main(out, kind):
    L.use(kind)
    import saturn_pad_print                                # it reads the kind's measurements
    os.makedirs(out, exist_ok=True)
    images = {"print": (top(),), "media": (front(), back(), side(), well(), disc(), saturn_pad_print.pad())}
    if L.FRONT_SEGA:
        images["media"] += (front_sega(),)
    for name, regions in images.items():
        image = Image.new("RGB", (L.ATLAS, L.ATLAS), rgb(L.COLOURS["case"]))
        for reg in regions:
            reg.paste(image)
        if name == "print":
            d, colours = ImageDraw.Draw(image), tones()
            for swatch, (x, y) in L.SWATCHES.items():
                d.rectangle([x - 16, y - 16, x + 16, y + 16], fill=colours[swatch])
        path = os.path.join(out, f"{kind}_{name}.png")
        image.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "saturn")
