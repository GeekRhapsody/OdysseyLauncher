"""Draws the profiles' built-in avatars into godot/avatars/<id>.svg (docs/ARCHITECTURE.md A5 Profiles, P1).

Every avatar is drawn here from primitives (no characters from games, no traced artwork): a full-bleed background
colour of its own and one flat motif, in a 512x512 box. The tiles round their corners themselves. Only fills, strokes,
paths, circles, ellipses and rectangles, with a rotation where one tilts: Godot imports the SVGs with ThorVG, so
nothing it might draw differently from a browser (filters, gradients, clip paths). Deterministic: the same files on
every run. The ids and their order are Core's (src/Launcher.Core/Profiles/Avatars.cs), which AvatarsTests checks.

Standard library only. Run from the repo root:

    python tools/avatars/make_avatars.py [--out=<folder>] [--preview=<folder>]

--out defaults to godot/avatars/ (then run `godot --headless --path godot --import` and commit the .import files).
--preview writes sheet.svg there, every avatar in the chooser's grid, for a look in a browser.
"""
import argparse
import math
import random
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SIZE = 512
DARK = "#22202A"
WHITE = "#FFFFFF"


def rect(x, y, w, h, fill, rx=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{extra}/>'


def circle(cx, cy, r, fill, extra=""):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{extra}/>'


def ellipse(cx, cy, rx, ry, fill, extra=""):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}"{extra}/>'


def path(d, fill, extra=""):
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def stroke(d, colour, width, cap="round"):
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="{cap}" stroke-linejoin="round"/>'


def group(transform, parts):
    return f'<g transform="{transform}">' + "".join(parts) + "</g>"


def mirror(parts):
    """The same parts flipped left to right about the middle."""
    return group(f"translate({SIZE} 0) scale(-1 1)", parts)


def stars(points, colour=WHITE, opacity=0.8):
    return f'<g fill="{colour}" opacity="{opacity}">' + "".join(circle(x, y, r, colour) for x, y, r in points) + "</g>"


def star(cx, cy, outer, inner, fill, points=5):
    corners = []
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        a = math.radians(-90 + i * 180 / points)
        corners.append(f"{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}")
    return path("M" + " L".join(corners) + " Z", fill)


def clip_line(p, q, polygon):
    """The part of the line p-q inside a convex polygon (clockwise or not), or None (Cyrus-Beck)."""
    t0, t1 = 0.0, 1.0
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = len(polygon)
    area = sum(polygon[i][0] * polygon[(i + 1) % n][1] - polygon[(i + 1) % n][0] * polygon[i][1] for i in range(n))
    for i in range(n):
        a, b = polygon[i], polygon[(i + 1) % n]
        # The edge's inward normal.
        nx, ny = (b[1] - a[1], a[0] - b[0]) if area < 0 else (a[1] - b[1], b[0] - a[0])
        num = nx * (p[0] - a[0]) + ny * (p[1] - a[1])
        den = nx * dx + ny * dy
        if den == 0:
            if num < 0:
                return None
            continue
        t = -num / den
        if den > 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
    if t0 >= t1:
        return None
    return (p[0] + t0 * dx, p[1] + t0 * dy), (p[0] + t1 * dx, p[1] + t1 * dy)


# ---- The avatars, in Core's order ------------------------------------------------------------------------------


def fox():
    return "#2B5D7D", [
        path("M128 96 L224 196 L132 236 Z M384 96 L288 196 L380 236 Z", "#F28C28"),
        path("M146 134 L200 192 L150 214 Z M366 134 L312 192 L362 214 Z", "#5A2E1A"),
        path("M112 220 Q256 150 400 220 Q372 330 256 420 Q140 330 112 220 Z", "#F28C28"),
        path("M150 268 Q206 284 256 340 Q306 284 362 268 Q330 350 256 420 Q182 350 150 268 Z", "#FFF3E3"),
        circle(196, 262, 16, "#2A1A12"), circle(316, 262, 16, "#2A1A12"),
        ellipse(256, 402, 18, 12, "#2A1A12"),
    ]


def cat():
    grey, pink = "#3D4250", "#F2A7B8"
    whiskers = [stroke("M164 342 L84 330", "#E8E8E8", 6), stroke("M164 360 L86 374", "#E8E8E8", 6)]
    return "#B794D9", [
        path("M126 220 L146 86 L236 166 Z M386 220 L366 86 L276 166 Z", grey),
        path("M150 190 L160 120 L210 168 Z M362 190 L352 120 L302 168 Z", pink),
        ellipse(256, 290, 152, 132, grey),
        ellipse(198, 276, 26, 32, "#C8E05A"), ellipse(314, 276, 26, 32, "#C8E05A"),
        ellipse(198, 278, 8, 24, "#151515"), ellipse(314, 278, 8, 24, "#151515"),
        path("M240 326 L272 326 L256 344 Z", pink),
        stroke("M256 344 Q256 364 234 366 M256 344 Q256 364 278 366", "#151515", 6),
        *whiskers, mirror(whiskers),
    ]


def owl():
    brown, light = "#8B5E3C", "#D9B48F"
    eye = [circle(196, 250, 60, "#F4D35E"), circle(196, 252, 28, "#1E1E1E"), circle(206, 242, 9, WHITE)]
    return "#2E4A3A", [
        path("M136 150 L176 110 L196 170 Z M376 150 L336 110 L316 170 Z", brown),
        ellipse(256, 300, 150, 170, brown),
        ellipse(256, 370, 92, 98, light),
        *eye, mirror(eye),
        path("M256 292 L278 322 L256 352 L234 322 Z", "#F08A24"),
        stroke("M220 390 q16 12 32 0 M260 390 q16 12 32 0 M240 420 q16 12 32 0", "#A07650", 7),
    ]


def frog():
    green, dark = "#5CB85C", "#1E4D2B"
    eye = [circle(170, 214, 64, green), circle(170, 210, 42, WHITE), circle(178, 214, 20, dark)]
    return "#1F6F8B", [
        ellipse(256, 320, 182, 124, green),
        *eye, mirror(eye),
        stroke("M150 338 Q256 420 362 338", dark, 12),
        circle(156, 358, 18, "#F28FA0"), circle(356, 358, 18, "#F28FA0"),
    ]


def penguin():
    body, orange = "#23263A", "#F4A51C"
    flipper = [path("M120 250 Q84 350 132 410 Q130 330 152 278 Z", body)]
    return "#8FD3F4", [
        *flipper, mirror(flipper),
        ellipse(256, 290, 140, 180, body),
        ellipse(256, 330, 100, 130, WHITE),
        circle(214, 214, 52, WHITE), circle(298, 214, 52, WHITE),
        circle(220, 216, 14, body), circle(292, 216, 14, body),
        path("M234 250 L278 250 L256 282 Z", orange),
        ellipse(206, 466, 42, 16, orange), ellipse(306, 466, 42, 16, orange),
    ]


def whale():
    return "#0B3954", [
        stroke("M220 176 Q212 128 184 104 M244 172 L244 90 M268 176 Q276 128 304 104", "#9AD1FF", 12),
        path("M80 300 Q90 190 240 190 Q380 190 410 280 L470 230 Q484 300 440 322 Q420 400 260 400 Q100 400 80 300 Z", "#4C9BE8"),
        path("M100 322 Q180 380 300 370 Q400 360 424 322 Q330 404 210 398 Q130 392 100 322 Z", "#CDE8FF"),
        circle(160, 284, 13, DARK),
        stroke("M138 320 Q160 334 184 322", DARK, 6),
    ]


def octopus():
    red = "#E4572E"
    tentacles = "M176 250 Q160 360 110 380 M216 262 Q206 380 176 430 M256 262 L256 440 M296 262 Q306 380 336 430 M336 250 Q352 360 402 380"
    return "#FFD6A5", [
        stroke(tentacles, red, 44),
        path("M150 270 Q150 104 256 104 Q362 104 362 270 Z", red),
        circle(214, 200, 30, WHITE), circle(298, 200, 30, WHITE),
        circle(220, 204, 14, DARK), circle(292, 204, 14, DARK),
        circle(184, 240, 14, "#F4978E"), circle(328, 240, 14, "#F4978E"),
    ]


def bear():
    brown, light = "#7B4B2A", "#D9A577"
    return "#A3C9A8", [
        circle(150, 150, 56, brown), circle(362, 150, 56, brown),
        circle(150, 150, 28, "#C68B59"), circle(362, 150, 28, "#C68B59"),
        circle(256, 284, 160, brown),
        ellipse(256, 334, 76, 60, light),
        ellipse(256, 312, 26, 17, DARK),
        circle(198, 250, 15, DARK), circle(314, 250, 15, DARK),
        stroke("M256 328 L256 352 M256 352 Q240 368 224 358 M256 352 Q272 368 288 358", DARK, 8),
    ]


def rabbit():
    pink = "#F4A6C1"
    return "#5B8E7D", [
        ellipse(204, 150, 42, 116, WHITE), ellipse(308, 150, 42, 116, WHITE),
        ellipse(204, 158, 20, 84, pink), ellipse(308, 158, 20, 84, pink),
        circle(256, 320, 134, WHITE),
        circle(208, 300, 15, DARK), circle(304, 300, 15, DARK),
        path("M242 338 L270 338 L256 354 Z", pink),
        rect(242, 368, 28, 30, WHITE, 4, ' stroke="#C9C9C9" stroke-width="4"'),
        stroke("M256 354 L256 368 M256 360 Q240 372 224 364 M256 360 Q272 372 288 364", DARK, 6),
        circle(176, 342, 16, pink), circle(336, 342, 16, pink),
    ]


def rocket():
    return "#3B2F6B", [
        stars([(96, 110, 5), (420, 84, 4), (430, 300, 6), (70, 330, 4), (380, 430, 3)]),
        path("M212 340 Q256 470 300 340 Z", "#FFB703"), path("M232 340 Q256 420 280 340 Z", "#FB5607"),
        path("M192 270 L136 360 L196 340 Z M320 270 L376 360 L316 340 Z", "#E5484D"),
        path("M256 72 Q336 160 320 340 L192 340 Q176 160 256 72 Z", "#ECEFF4"),
        path("M256 72 Q300 118 314 170 L198 170 Q212 118 256 72 Z", "#E5484D"),
        circle(256, 232, 34, "#4CC9F0", ' stroke="#2B3A55" stroke-width="12"'),
    ]


def planet():
    orange, band = "#FCA311", "#E07A00"
    r = 118
    bands = []
    for dy, h in ((-56, 16), (-12, 22), (40, 14)):
        half = math.sqrt(r * r - dy * dy)
        bands.append(ellipse(256, 256 + dy, round(half - 6), h // 2, band))
    ring = "#E5E5E5"
    return "#14213D", [
        stars([(80, 90, 4), (440, 120, 5), (96, 420, 5), (430, 440, 3), (300, 60, 3)]),
        group("rotate(-16 256 256)", [stroke("M52 256 A204 52 0 0 1 460 256", ring, 16)]),
        circle(256, 256, r, orange), *bands,
        group("rotate(-16 256 256)", [stroke("M52 256 A204 52 0 0 0 460 256", ring, 16)]),
    ]


def astronaut():
    suit, orange = "#F1F1F1", "#F28C28"
    return "#3D348B", [
        stars([(70, 80, 4), (450, 100, 5), (60, 300, 3), (460, 330, 4)]),
        path("M118 512 L118 450 Q118 370 256 362 Q394 370 394 450 L394 512 Z", suit),
        rect(216, 410, 80, 44, orange, 8),
        rect(94, 204, 24, 72, orange, 8), rect(394, 204, 24, 72, orange, 8),
        circle(256, 240, 148, suit),
        ellipse(256, 244, 106, 86, "#1B2A49"),
        stroke("M186 210 Q206 178 246 172", WHITE, 12).replace("/>", ' opacity="0.6"/>'),
    ]


def ufo():
    return "#1B1B3A", [
        stars([(70, 70, 4), (440, 90, 5), (110, 200, 3), (420, 220, 3)]),
        path("M210 300 L302 300 L388 480 L124 480 Z", "#9EF0FF", ' opacity="0.3"'),
        path("M176 254 A80 80 0 0 1 336 254 Z", "#9EE6F5"),
        ellipse(256, 272, 172, 52, "#B8C0CC"),
        ellipse(256, 262, 150, 26, "#D7DEE8"),
        *[circle(x, 288, 12, "#FFD23F") for x in (148, 202, 256, 310, 364)],
    ]


def comet():
    return "#0F2027", [
        stars([(80, 80, 4), (200, 60, 3), (450, 380, 5), (420, 470, 3), (90, 250, 3)]),
        path("M318 140 Q190 228 70 420 Q220 288 344 226 Z", "#FF9F1C"),
        path("M336 164 Q240 248 146 384 Q262 276 348 206 Z", "#FFBF69"),
        circle(362, 176, 58, "#FFE066"),
        circle(372, 166, 30, "#FFF8D6"),
    ]


def pad():
    return "#E9A23B", [
        path("M120 200 Q120 170 160 170 L352 170 Q392 170 392 200 L420 330 Q428 380 384 384 Q356 386 332 340 L180 340 "
             "Q156 386 128 384 Q84 380 92 330 Z", "#2D3142"),
        rect(170, 236, 60, 20, "#BFC0C0", 4), rect(190, 216, 20, 60, "#BFC0C0", 4),
        circle(322, 232, 14, "#EF476F"), circle(350, 260, 14, "#06D6A0"),
    ]


def joystick():
    return "#E63946", [
        path("M136 360 L376 360 L404 444 L108 444 Z", "#1D3557"),
        ellipse(256, 360, 120, 30, "#457B9D"),
        rect(244, 178, 24, 186, "#A8DADC", 8),
        circle(256, 166, 52, "#F1FAEE"),
        circle(240, 150, 16, WHITE),
        ellipse(346, 400, 20, 10, "#F4D35E"),
    ]


def cartridge():
    shell = "#5F6B7A"
    grip = [rect(176, 128 + i * 14, 36, 6, "#4A5462", 3) for i in range(3)]
    return "#6A994E", [
        path("M150 104 L330 104 L362 136 L362 424 L150 424 Z", shell),
        *grip, mirror(grip),
        rect(182, 176, 148, 156, "#F2E8CF", 10),
        circle(256, 236, 30, "#F4A259"),
        path("M196 318 L238 268 L268 300 L290 280 L316 318 Z", "#386641"),
        rect(188, 392, 136, 32, "#4A5462"),
        *[rect(198 + i * 20, 400, 10, 24, "#C9A227") for i in range(6)],
    ]


def dice():
    pips = [circle(x, y, 22, "#264653") for x, y in ((196, 196), (316, 196), (256, 256), (196, 316), (316, 316))]
    return "#2A9D8F", [
        group("rotate(-12 256 256)", [rect(144, 152, 240, 240, "#1F7A70", 40)]),
        group("rotate(-12 256 256)", [rect(136, 136, 240, 240, WHITE, 40), *pips]),
    ]


def trophy():
    gold = "#F7B801"
    handle = [stroke("M184 150 Q116 150 120 204 Q126 256 190 262", gold, 20)]
    return "#3A0CA3", [
        *handle, mirror(handle),
        path("M176 116 L336 116 L336 200 Q336 300 256 312 Q176 300 176 200 Z", gold),
        star(256, 200, 42, 18, "#FFF3B0"),
        rect(236, 306, 40, 62, gold),
        rect(186, 366, 140, 30, "#F18701", 6),
        rect(166, 396, 180, 42, "#6B4226", 8),
    ]


def robot():
    metal, dark = "#8D99AE", "#3D405B"
    ear = [rect(124, 212, 24, 64, dark, 6)]
    return "#F4A261", [
        stroke("M256 104 L256 150", dark, 10), circle(256, 98, 16, "#E63946"),
        *ear, mirror(ear),
        rect(146, 150, 220, 182, metal, 28),
        circle(206, 228, 30, "#F1FAEE"), circle(306, 228, 30, "#F1FAEE"),
        circle(206, 228, 13, "#2B2D42"), circle(306, 228, 13, "#2B2D42"),
        rect(196, 280, 120, 24, "#2B2D42", 6),
        *[rect(218 + i * 24, 280, 4, 24, metal) for i in range(4)],
        rect(226, 332, 60, 20, dark),
        rect(166, 352, 180, 112, metal, 20),
        circle(256, 404, 18, "#2A9D8F"),
    ]


def doughnut():
    dough, icing, sky = "#D4A373", "#FF70A6", "#90E0EF"
    wave = []
    for i in range(97):
        a = 2 * math.pi * i / 96
        r = 118 + 9 * math.sin(8 * a)
        wave.append(f"{256 + r * math.cos(a):.1f} {256 + r * math.sin(a):.1f}")
    rng = random.Random(11)
    colours = ["#FFFFFF", "#FFD166", "#06D6A0", "#118AB2", "#EF476F"]
    sprinkles = []
    for i in range(22):
        a = 2 * math.pi * i / 22 + rng.uniform(-0.08, 0.08)
        r = rng.uniform(66, 100)
        cx, cy = 256 + r * math.cos(a), 256 + r * math.sin(a)
        tilt = rng.uniform(0, math.pi)
        dx, dy = 10 * math.cos(tilt), 10 * math.sin(tilt)
        sprinkles.append(stroke(f"M{cx - dx:.1f} {cy - dy:.1f} L{cx + dx:.1f} {cy + dy:.1f}", colours[i % len(colours)], 8))
    return sky, [
        circle(256, 268, 142, "#B07D4F"),
        circle(256, 256, 142, dough),
        path("M" + " L".join(wave) + " Z", icing),
        *sprinkles,
        circle(256, 256, 50, dough),
        circle(256, 256, 40, sky),
    ]


def pizza():
    pepperoni = [circle(x, y, 24, "#C1121F") for x, y in ((206, 192), (302, 204), (252, 262), (276, 330), (330, 168))]
    return "#264653", [
        path("M256 444 L112 154 Q256 96 400 154 Z", "#F4D35E"),
        path("M200 300 Q196 330 210 340 Q222 330 218 300 Z", "#F4D35E"),
        *pepperoni,
        stroke("M112 154 Q256 96 400 154", "#C68B59", 38),
    ]


def ice_cream():
    cone = [(170, 276), (342, 276), (256, 470)]
    waffle = []
    for k in range(-6, 7):
        for direction in (1, -1):
            x0 = 256 + k * 34
            line = clip_line((x0 - direction * 200, 70), (x0 + direction * 200, 470), cone)
            if line:
                (ax, ay), (bx, by) = line
                waffle.append(stroke(f"M{ax:.1f} {ay:.1f} L{bx:.1f} {by:.1f}", "#C89B3C", 6, cap="butt"))
    return "#CDB4DB", [
        path("M170 276 L342 276 L256 470 Z", "#E9C46A"),
        *waffle,
        circle(256, 236, 92, "#8D5524"),
        path("M166 250 Q180 300 200 270 Q214 310 236 274 Q256 316 276 274 Q298 310 312 270 Q332 300 346 250 Z", "#8D5524"),
        circle(256, 150, 72, "#FB6F92"),
        stroke("M256 70 Q262 50 280 40", "#2D6A4F", 6),
        circle(256, 78, 16, "#D00000"),
    ]


def watermelon():
    seeds = [ellipse(x, y, 7, 12, DARK) for x, y in ((180, 240), (230, 270), (282, 270), (332, 240), (206, 310), (306, 310), (256, 330))]
    return "#FFD166", [
        path("M76 210 A180 180 0 0 0 436 210 Z", "#2D6A4F"),
        path("M96 210 A160 160 0 0 0 416 210 Z", "#D8F3DC"),
        path("M110 210 A146 146 0 0 0 402 210 Z", "#EF476F"),
        *seeds,
    ]


AVATARS = {
    "fox": fox, "cat": cat, "owl": owl, "frog": frog, "penguin": penguin, "whale": whale, "octopus": octopus, "bear": bear,
    "rabbit": rabbit, "rocket": rocket, "planet": planet, "astronaut": astronaut, "ufo": ufo, "comet": comet, "pad": pad,
    "joystick": joystick, "cartridge": cartridge, "dice": dice, "trophy": trophy, "robot": robot, "doughnut": doughnut,
    "pizza": pizza, "ice-cream": ice_cream, "watermelon": watermelon,
}


def body(name):
    background, parts = AVATARS[name]()
    return rect(0, 0, SIZE, SIZE, background) + "".join(parts)


def svg(name):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">'
            f"<!-- {name}: drawn by tools/avatars/make_avatars.py -->{body(name)}</svg>\n")


def sheet(columns=8, tile=128, gap=12):
    rows = math.ceil(len(AVATARS) / columns)
    width, height = columns * (tile + gap) + gap, rows * (tile + gap) + gap
    tiles = []
    for i, name in enumerate(AVATARS):
        x, y = gap + (i % columns) * (tile + gap), gap + (i // columns) * (tile + gap)
        tiles.append(f'<svg x="{x}" y="{y}" width="{tile}" height="{tile}" viewBox="0 0 {SIZE} {SIZE}">{body(name)}</svg>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
            f'{rect(0, 0, width, height, "#1A1A1A")}{"".join(tiles)}</svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=REPO / "godot" / "avatars")
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name in AVATARS:
        (args.out / f"{name}.svg").write_text(svg(name), encoding="utf-8", newline="\n")
    print(f"Wrote {len(AVATARS)} avatars to {args.out}")
    if args.preview:
        args.preview.mkdir(parents=True, exist_ok=True)
        (args.preview / "sheet.svg").write_text(sheet(), encoding="utf-8", newline="\n")
        print(f"Wrote {args.preview / 'sheet.svg'}")


if __name__ == "__main__":
    main()
