"""The Windows card's printing, for the console theme's Windows model (windows_pc.py): its tower's and its desk's, and its
screen's still. windows_pc_layout.py has the measurements and where each face is in its atlas; windows_pc_print.py draws
the screen.

Writes three images into a folder:
- windows_case.png: the tower's. The lid's dust filter, buttons and ports; the back; the motherboard as seen through the
  glass; the cooler's pump with its lit ring; a memory stick's light; the graphics card's long side with its lit strip
  and its backplate; a fan's frame with the light on it, and its rotor, whose blades are lit from the hub outwards;
  swatches; and the two glass panes, the only parts with alpha (how much of what's behind them they hide): a light
  smoke, its sheen and the dark band round each.
- windows_desk.png: the keyboard from above (the keys' tops with their legends lit in a band of colour across it, the
  light between the keys), the mouse from above and its left side, the monitor's housing's back; swatches.
- windows_screen.png: the glass, VIDEO_PX: the desktop, the `video` material's texture: the video's first frame.

The lights' colours run round one wheel (RING: cyan, blue, violet, pink), round each fan and across the keyboard. The
lights a real PC of the kind has, and no others: the fans, the memory, the pump's ring, the graphics card's strip and
the keyboard. Run it with the system Python (Pillow, numpy, scipy) from the repo root:

    python tools/console-models/windows_pc_atlas.py <out folder>
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import windows_pc_layout as L  # noqa: E402
from windows_pc_print import SS, Region, gradient, mix, still  # noqa: E402

RING = [(0, (40, 205, 255)), (90, (70, 100, 255)), (180, (190, 60, 255)), (270, (255, 80, 175)), (360, (40, 205, 255))]
WHITE = (255, 255, 255)


def ring_colour(degrees):
    """The lights' colour at an angle round their wheel."""
    degrees %= 360
    for (a0, c0), (a1, c1) in zip(RING, RING[1:]):
        if a0 <= degrees <= a1:
            return mix(c0, c1, (degrees - a0) / (a1 - a0))


def hexrgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def swatches(image, places, colours):
    d = ImageDraw.Draw(image)
    for name, (x, y) in places.items():
        d.rectangle([x - 12, y - 12, x + 11, y + 11], fill=hexrgb(colours[name]))


def glow(reg, draw, blur, times=1):
    """Something drawn on a layer of its own (draw(layer's ImageDraw)), blurred into a glow, then laid over."""
    layer = reg.layer()
    draw(ImageDraw.Draw(layer))
    halo = layer.filter(ImageFilter.GaussianBlur(blur * reg.sx))
    for _ in range(times):
        reg.over(halo)
    reg.over(layer)


def wheel(reg, cx, cy, r, turn=0.0):
    """The colour wheel as a disc, on a layer of its own."""
    layer = reg.layer()
    d = ImageDraw.Draw(layer)
    for a in range(0, 360, 2):
        d.pieslice(reg.box(cx - r, cy - r, cx + r, cy + r), a, a + 3, fill=ring_colour(a + turn) + (255,))
    return layer


def case_region(name, w, h, colour):
    return Region(L.CASE_REGIONS[name], w, h, colour)


# ---- windows_case.png ------------------------------------------------------------------------------------------------

T = L.TOWER
S = L.CASE_SWATCHES


def top(atlas):
    """The lid, its front edge at the bottom: the dust filter's fine mesh in its frame, then the power button, a USB-A
    port, a USB-C one, the headphones' and the reset button in a row at its front."""
    w, h = T["width"], T["depth"]
    reg = case_region("top", w, h, S["steel"])
    reg.rect_(18, 28, w - 18, h - 92, "#3A3F42", r=9, outline="#2D3134", width=1.6)
    for k in range(int((h - 124) / 3.2)):
        reg.rect_(21, 32 + k * 3.2, w - 21, 33.2 + k * 3.2, "#43484B")
    b = h - 58
    reg.rect_(72, b - 7, 86, b + 7, "#26292B", r=1.5, outline="#1B1D1F", width=0.8)
    reg.circle(79, b, 3.2, outline="#8C9296", width=0.8)
    reg.rect_(96, b - 7, 102, b + 7, "#0C0D0E")
    reg.rect_(97.5, b - 6, 99.5, b + 6, "#6F7478")
    reg.rect_(112, b - 4.6, 115.2, b + 4.6, "#0C0D0E", r=1.6)
    reg.circle(127, b, 3.2, "#0A0B0B", outline="#5C6165", width=0.8)
    reg.rect_(139, b - 3, 145, b + 3, "#26292B", r=1.0, outline="#1B1D1F", width=0.8)
    reg.paste(atlas)


def back(atlas):
    """The back, from behind: the fan's grille, the motherboard's ports beside it, the slots' covers and the graphics
    card's sockets, and the power supply at the foot."""
    w, h = T["width"], L.ROOF - L.FLOOR
    reg = case_region("back", w, h, S["steel"])
    z = lambda v: L.ROOF - v                                                # noqa: E731
    x, r = w - L.REAR_FAN["x"], 57.0
    reg.circle(x, z(L.REAR_FAN["z"]), r, "#151718")
    for k in range(1, 5):
        reg.circle(x, z(L.REAR_FAN["z"]), r * k / 5, outline="#4A4F52", width=1.6)
    for k in range(6):
        a = math.pi * k / 6
        reg.line([(x - r * math.cos(a), z(L.REAR_FAN["z"]) - r * math.sin(a)),
                  (x + r * math.cos(a), z(L.REAR_FAN["z"]) + r * math.sin(a))], "#4A4F52", 1.6)
    reg.rect_(16, z(434), 58, z(280), "#202325")
    for k, (bh, colour) in enumerate(((12, "#5E6367"), (14, "#0B0C0D"), (14, "#2B5FA8"), (14, "#0B0C0D"),
                                      (16, "#8E9498"), (24, "#0B0C0D"))):
        reg.rect_(24, z(426 - k * 24), 50, z(426 - k * 24 - bh), colour, r=1)
    for k in range(7):
        y = z(262 - k * 18)
        reg.rect_(18, y, 128, y + 13, "#2B2F31" if k in (0, 1) else "#4A4F52", r=1)
        if k == 0:
            for j in range(4):
                reg.rect_(26 + j * 24, y + 3, 43 + j * 24, y + 10, "#0A0B0C", r=1)
    reg.rect_(20, z(122), w - 20, z(38), "#26292B", outline="#1A1C1D", width=1.2)
    reg.rect_(34, z(98), 66, z(64), "#0B0C0D", r=2)
    for k in range(9):
        reg.rect_(84, z(114) + k * 8, w - 30, z(114) + k * 8 + 3.4, "#121415")
    reg.paste(atlas)


def board(atlas):
    """The motherboard's face, seen through the glass: its back edge at the left. The board's metal covers, the memory
    and the graphics card stand over it, so this is what shows between them."""
    b = L.BOARD
    w, h = b["y"][1] - b["y"][0], b["z"][1] - b["z"][0]
    reg = case_region("board", w, h, S["pcb"])
    rng = random.Random(11)
    at = lambda y, z: (b["y"][1] - y, b["z"][1] - z)                        # noqa: E731
    for _ in range(70):                                                     # traces
        x, y, n = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(14, 60)
        reg.line([(x, y), (x + n * 0.5, y), (x + n, y + n * 0.5)], "#384246", 0.8)
    px, pz = at(L.PUMP["y"], L.PUMP["z"])
    reg.rect_(px - 40, pz - 40, px + 40, pz + 40, "#3B4447", r=3)           # round the processor
    for k in range(9):                                                      # the coils over it
        reg.rect_(px - 44 + k * 10, 34, px - 36 + k * 10, 41, "#4A5053", r=1)
    mx, mz = at(L.RAM["y"][1], L.RAM["z"][1])
    reg.rect_(mx - 3, mz - 6, mx + 40, mz + 139, "#1C2123", r=1)            # the memory's slots
    for z in (232.0, 214.0, 180.0, 160.0):                                  # the cards' slots, under the graphics card
        _x, y = at(0, z)
        reg.rect_(22, y, 132, y + 6.5, "#0C0E0F", outline="#3E4447", width=0.7)
    reg.rect_(52, at(0, 200)[1], 150, at(0, 200)[1] + 12, "#4B5154", r=2)   # the drive's cover
    for k in range(4):                                                      # the drive under the processor, its cover
        reg.line([(64 + k * 34, 176), (84 + k * 34, 158)], "#5A6266", 1.6)
    for x, y, n in ((150, 62, 4), (150, 84, 3), (222, 150, 4), (200, 196, 5)):   # small parts
        for k in range(n):
            reg.rect_(x + k * 7, y, x + 4.6 + k * 7, y + 5, "#59636A", r=0.8)
    reg.rect_(232, 84, 241, 138, "#0B0D0E", outline="#3A4043", width=0.7)   # the 24-pin socket
    reg.paste(atlas)


def pump(atlas):
    """The cooler's pump's face: dark, a square lit ring near its edge."""
    s = L.PUMP["size"]
    reg = case_region("pump", s, s, "#17191A")
    colours = wheel(reg, s / 2, s / 2, s, 40.0)
    mask = Image.new("L", colours.size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle(reg.box(6, 6, s - 6, s - 6), radius=9 * reg.sx, fill=255)
    d.rounded_rectangle(reg.box(12, 12, s - 12, s - 12), radius=6 * reg.sx, fill=0)
    colours.putalpha(mask)
    halo = colours.filter(ImageFilter.GaussianBlur(3.5 * reg.sx))
    reg.over(halo)
    reg.over(halo)
    reg.over(colours)
    reg.paste(atlas)


def ram(atlas):
    """A memory stick's edge to the glass: its light, violet at the top to cyan at the foot."""
    x, y, w, h = L.CASE_REGIONS["ram"]
    stops = [(k / 8, mix(ring_colour(300 - 290 * k / 8), WHITE, 0.18)) for k in range(9)]
    atlas.paste(gradient((w, h), stops).convert("RGB"), (x, y))


def gpu(atlas):
    """The graphics card's long side, its bracket at the left: its shroud's two plates, the dark gap between them where
    its fins show, and the lit strip along it."""
    g = L.GPU
    w, h = g["y"][1] - g["y"][0], g["z"][1] - g["z"][0]
    reg = case_region("gpu", w, h, "#3A3F42")
    reg.rect_(0, 0, w, 5, "#565C60")
    reg.rect_(8, 17, w - 26, 39, "#191C1D", r=3)
    for k in range(int((w - 40) / 3.4)):
        reg.rect_(11 + k * 3.4, 19, 12.6 + k * 3.4, 37, "#4B5255")
    reg.poly([(64, 12), (196, 12), (182, 44), (78, 44)], "#454B4F")

    def strip(d):
        for k in range(60):
            t = k / 60
            d.rectangle(reg.box(78 + 104 * t, 25, 78 + 104 * (t + 1 / 60) + 0.3, 31),
                        fill=mix(ring_colour(20 + 250 * t), WHITE, 0.12) + (255,))
    glow(reg, strip, 3.0, 2)
    reg.paste(atlas)


def gpu_top(atlas):
    """Its backplate, from above: the glass's side at the bottom. A lighter edge, two pressed lines and the vent at its
    far end."""
    g = L.GPU
    w, h = g["y"][1] - g["y"][0], g["x"][1] - g["x"][0]
    reg = case_region("gpu_top", w, h, "#53595D")
    reg.rect_(0, h - 6, w, h, "#6B7276")
    reg.line([(30, h), (62, 22), (w - 92, 22)], "#3E4447", 2.4)
    reg.line([(96, h), (118, 52), (w - 92, 52)], "#3E4447", 2.4)
    reg.rect_(w - 78, 16, w - 12, h - 16, "#34393C", r=4)
    for k in range(9):
        reg.rect_(w - 73 + k * 7, 20, w - 69.6 + k * 7, h - 20, "#1D2022", r=1)
    reg.paste(atlas)


def frame(atlas):
    """A fan's frame from its front: dark, its screws' holes, the blades' light on it round the hole."""
    s, hole = L.FAN["size"], L.FAN["hole"]
    reg = case_region("frame", s, s, "#1D2022")
    light = wheel(reg, s / 2, s / 2, hole + 1.5)
    light = light.filter(ImageFilter.GaussianBlur(3.0 * reg.sx))
    light.putalpha(light.getchannel("A").point(lambda a: a * 6 // 10))
    reg.over(light)
    for x, y in ((7, 7), (s - 7, 7), (7, s - 7), (s - 7, s - 7)):
        reg.circle(x, y, 2.6, "#0B0C0D")
    reg.paste(atlas)


def rotor(atlas):
    """A fan's rotor from its front: translucent blades lit from the hub outwards in the wheel's colours, the gaps
    between them a little darker, a pale ring where the light starts and the dark hub."""
    r, hub, count = L.FAN["rotor"], L.FAN["hub"], L.FAN["blades"]
    reg = case_region("rotor", 2 * r, 2 * r, "#101213")
    colours = wheel(reg, r, r, r + 2.0)
    light = Image.new("L", colours.size, 128)                               # how bright: the gaps, then the blades
    d = ImageDraw.Draw(light)
    for k in range(count):
        a0, span = 2 * math.pi * k / count, 2 * math.pi / count * 0.78
        edge = lambda i, off: a0 + off + 0.75 * (i / 10) ** 1.3             # noqa: E731, B023  the blades' sweep
        rad = lambda i: hub + (r - hub) * i / 10                            # noqa: E731
        pts = [(r + rad(i) * math.cos(edge(i, 0)), r + rad(i) * math.sin(edge(i, 0))) for i in range(11)]
        pts += [(r + rad(i) * math.cos(edge(i, span)), r + rad(i) * math.sin(edge(i, span))) for i in range(10, -1, -1)]
        d.polygon([reg.p(x, y) for x, y in pts], fill=236)
    light = light.filter(ImageFilter.GaussianBlur(1.0 * reg.sx))
    fade = Image.new("L", light.size, 0)
    fd = ImageDraw.Draw(fade)
    for k in range(40):                                                     # dimmer towards the rim
        q = r * (1 - k / 40)
        fd.ellipse(reg.box(r - q, r - q, r + q, r + q), fill=round(188 + 67 * min(1.0, 1.35 * k / 40)))
    dark = Image.new("RGBA", colours.size, (16, 18, 20, 255))
    reg.over(Image.composite(colours, dark, Image.composite(light, Image.new("L", light.size, 0), fade)))
    glow(reg, lambda g: g.ellipse(reg.box(r - hub - 3, r - hub - 3, r + hub + 3, r + hub + 3),
                                  fill=(214, 226, 255, 170)), 3.5, 1)
    reg.circle(r, r, hub, "#1C1F20")
    reg.circle(r, r, hub * 0.6, "#26292B")
    reg.paste(atlas)


def glass_pane(atlas, name, pane, smoke, streaks):
    """A pane of tempered glass as seen from outside, its alpha how much of what's behind it it hides: a light smoke
    (smoke: its alpha at the top and at the bottom), a little more of it and paler towards the top, where it catches the
    room; the dark band printed on its inside round its edge, and a fine pale line along the edge itself; then soft
    streaks of sheen across the whole of it, on its outer face. Pasted with its alpha, so the opaque regions round it
    keep theirs."""
    across = pane["y"] if name == "glass_side" else pane["x"]
    w, h = across[1] - across[0], pane["z"][1] - pane["z"][0]
    left, right, head, foot = pane["band"]
    rect = L.CASE_REGIONS[name]
    size = (rect[2] * SS, rect[3] * SS)
    sx, sy = size[0] / w, size[1] / h
    img = gradient(size, [(0, (52, 58, 62)), (1, (20, 23, 25))])
    img.putalpha(gradient(size, [(0, (smoke[0],) * 3), (1, (smoke[1],) * 3)]).getchannel("R"))
    mask = Image.new("L", size, 255)
    ImageDraw.Draw(mask).rounded_rectangle([left * sx, head * sy, (w - right) * sx, (h - foot) * sy], radius=2.0 * sx,
                                           fill=0)
    img.paste(Image.new("RGBA", size, (30, 34, 36, 244)), (0, 0), mask)
    ImageDraw.Draw(img).rectangle([0, 0, size[0] - 1, size[1] - 1], outline=(44, 49, 52, 255),
                                  width=max(1, round(1.6 * sx)))
    sheen = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sheen)
    for a0, a1, alpha in streaks:                                    # bottom-left to top-right, across the width
        d.polygon([(a0 * w * sx, size[1]), (a1 * w * sx, size[1]), ((a1 + 0.5) * w * sx, 0), ((a0 + 0.5) * w * sx, 0)],
                  fill=(205, 214, 222, alpha))
    img.alpha_composite(sheen.filter(ImageFilter.GaussianBlur(0.03 * w * sx)))
    # A box filter: Lanczos rings at the band's hard edge, leaving a clearer line inside it.
    atlas.paste(img.resize(rect[2:], Image.BOX), rect[:2])


def case_atlas(out):
    atlas = Image.new("RGBA", (L.CASE_ATLAS, L.CASE_ATLAS), S["steel"])
    for draw in (top, back, board, pump, ram, gpu, gpu_top, frame, rotor):
        draw(atlas)
    swatches(atlas, L.CASE_SWATCH_AT, S)
    glass_pane(atlas, "glass_side", L.SIDE_PANE, (54, 30), ((0.02, 0.22, 26), (0.30, 0.35, 34)))
    glass_pane(atlas, "glass_front", L.FRONT_PANE, (30, 20), ((0.30, 0.60, 22),))
    atlas.save(out, optimize=True)


# ---- windows_desk.png ------------------------------------------------------------------------------------------------

KB = L.KEYBOARD


def key_colour(a):
    """The lights' colour across the keyboard, a mm from its left edge."""
    return ring_colour(300 * a / KB["width"] + 10)


def keys_region(atlas):
    """The keyboard from above, its back edge at the top: the board, the light between the keys, then the keys (each as
    keycap() builds it), dark, a little of the light on their sides, their legends lit."""
    w, h = KB["width"], KB["depth"]
    reg = Region(L.DESK_REGIONS["keys"], w, h, L.DESK_SWATCHES["board"])
    cap = KB["cap"]
    rects = [(L.key_rect(x, row, kw, tall), legend) for _name, x, row, kw, legend, tall in L.KEYS]

    def halos(d):
        for (x0, y0, x1, y1), _legend in rects:
            d.rounded_rectangle(reg.box(x0 - 0.7, h - y1 - 0.7, x1 + 0.7, h - y0 + 0.7), radius=2.0 * reg.sx,
                                fill=mix((20, 22, 24), key_colour((x0 + x1) / 2), 0.9) + (255,))
    glow(reg, halos, 1.4, 1)
    for (x0, y0, x1, y1), legend in rects:
        tw, td = cap["top"]
        iw, idp = x1 - x0 - (cap["base"] - tw), y1 - y0 - (cap["base"] - td)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 0.8
        a0, b0 = cx - iw / 2 - 0.5, h - (cy + idp / 2) - 0.5
        side = mix(hexrgb(L.DESK_SWATCHES["keycap"]), key_colour(cx), 0.3)
        reg.rect_(x0 + 0.4, h - y1 + 0.4, x1 - 0.4, h - y0 - 0.4, side, r=1.2)
        reg.rect_(a0, b0, a0 + iw + 1.0, b0 + idp + 1.0, L.DESK_SWATCHES["keycap"], r=1.4)
        if legend:
            ink = mix(key_colour(cx), WHITE, 0.3)
            lines = legend.split("\n")
            if len(lines) == 2:
                reg.text(lines[0], "segoeuib.ttf", 3.2, cx, h - cy - 3.0, ink)
                reg.text(lines[1], "segoeuib.ttf", 3.6, cx, h - cy + 2.6, ink)
            else:
                size = 5.0 if len(legend) == 1 else (2.6 if len(legend) > 4 else 3.4)
                reg.text(legend, "segoeuib.ttf", size, cx, h - cy, ink)
    reg.paste(atlas)


def mouse_region(atlas):
    """The mouse from above, its buttons forward (at the top): the split between them, the line behind them and the
    wheel's slot."""
    w, length, _h = L.MOUSE["size"]
    reg = Region(L.DESK_REGIONS["mouse"], w, length, "#454A4D")
    split, y, r = L.MOUSE["split"], L.WHEEL["y"], L.WHEEL["r"]
    line = "#1B1E1F"
    reg.line([(w / 2, 0), (w / 2, split)], line, 0.9)
    reg.line([(6.5, 10), (5.0, 26), (6.4, split - 3), (9.0, split), (w - 9.0, split), (w - 6.4, split - 3),
              (w - 5.0, 26), (w - 6.5, 10)], line, 0.9)
    reg.rect_(w / 2 - 5.4, y - r, w / 2 + 5.4, y + r, "#101112", r=5.0)
    reg.paste(atlas)


def mouse_side(atlas):
    """The mouse's left side, its front at the left: its two buttons, one behind the other, rising to the back."""
    _w, length, h = L.MOUSE["size"]
    reg = Region(L.DESK_REGIONS["mouse_side"], length, h, "#454A4D")
    for x0, x1 in ((36.0, 54.0), (55.6, 74.0)):
        def lozenge(grow, fill, x0=x0, x1=x1):
            low = lambda x: h - 17.0 - 0.10 * (x - 36.0) + grow             # noqa: E731, B023
            reg.poly([(x0 - grow, low(x0) - 1.6), (x0 + 1.6, low(x0)), (x1 - 1.6, low(x1)), (x1 + grow, low(x1) - 1.6),
                      (x1 + grow, low(x1) - 5.0 - 2 * grow), (x1 - 1.6, low(x1) - 6.6 - 2 * grow),
                      (x0 + 1.6, low(x0) - 6.6 - 2 * grow), (x0 - grow, low(x0) - 5.0 - 2 * grow)], fill)
        lozenge(0.8, "#1B1E1F")
        lozenge(0.0, "#3B4043")
    reg.paste(atlas)


def back_region(atlas):
    """The monitor's housing from behind: its vents over its middle and its ports under it."""
    hw, hh, _hd = L.MONITOR["housing"]
    reg = Region(L.DESK_REGIONS["back"], hw, hh, L.DESK_SWATCHES["black"])
    for k in range(18):
        reg.rect_(60 + k * 17.5, 20, 69 + k * 17.5, 52, "#1A1C1D", r=3)
    for x, pw in ((118, 16), (142, 16), (170, 20), (262, 12), (282, 12), (330, 26)):
        reg.rect_(x, hh - 22, x + pw, hh - 13, "#0D0E0F", r=1)
    reg.paste(atlas)


def desk_atlas(out):
    atlas = Image.new("RGB", (L.DESK_ATLAS, L.DESK_ATLAS), L.DESK_SWATCHES["black"])
    for draw in (keys_region, mouse_region, mouse_side, back_region):
        draw(atlas)
    swatches(atlas, L.DESK_SWATCH_AT, L.DESK_SWATCHES)
    atlas.save(out, optimize=True)


def main(out):
    os.makedirs(out, exist_ok=True)
    case_atlas(os.path.join(out, "windows_case.png"))
    desk_atlas(os.path.join(out, "windows_desk.png"))
    path = os.path.join(out, "windows_screen.png")
    still().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
