"""A 2D arcade game on a cabinet's screen, for Pillow (cps1_screens.py and cps2_screens.py): sprites cut from a painted sheet of poses and brought down
to the board's own pixels and a handful of colours, its lettering, and what a fight throws about (sparks, rain, shadows). Everything is drawn on the
board's 384 x 224 picture and only then stretched to the tube's 4:3, as the real boards' was.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arcade_kit_print import font  # noqa: E402


def sprites(path, scale, colours=15, across=3, down=3):
    """The poses of a sheet painted on green, left to right and down, each (picture, its body's middle, its feet's height): scale is the share of the
    painting's size they are drawn at, and the sheet shares colours colours, as a sprite's palette did."""
    rgb = np.asarray(Image.open(path).convert("RGB"), float)
    h, w = rgb.shape[:2]
    green = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    figure = green < 70
    rgb[..., 1] = np.minimum(rgb[..., 1], np.maximum(rgb[..., 0], rgb[..., 2]) + 6)           # no green left along the edges
    pieces, count = ndimage.label(figure, np.ones((3, 3)))
    sizes = ndimage.sum(figure, pieces, range(1, count + 1))
    cells = [np.zeros((h, w), bool) for _ in range(across * down)]
    for k, ((y, x), size) in enumerate(zip(ndimage.center_of_mass(figure, pieces, range(1, count + 1)), sizes), 1):
        if size > 60:                                                         # a pose may reach into the next square: it goes with its middle
            cells[int(y * down / h) * across + int(x * across / w)] |= pieces == k
    small = []
    for cover in cells:
        ys, xs = np.where(cover)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        size = (max(1, round((box[2] - box[0]) * scale)), max(1, round((box[3] - box[1]) * scale)))
        alpha = Image.fromarray((cover * 255).astype("uint8")).crop(box).resize(size, Image.BOX)
        flat = [Image.fromarray((rgb[..., c] * cover).astype("uint8")).crop(box).resize(size, Image.BOX) for c in range(3)]
        a = np.asarray(alpha, float) / 255
        pixels = np.stack([np.asarray(c, float) / np.maximum(a, 0.02) for c in flat], -1).clip(0, 255)
        small.append((pixels, a > 0.5, np.median(xs - box[0]) * scale))
    every = np.concatenate([p[solid] for p, solid, _ in small]).astype("uint8")
    palette = Image.fromarray(every[None]).quantize(colours, Image.MEDIANCUT, kmeans=2)
    out = []
    for pixels, solid, middle in small:
        img = Image.fromarray(pixels.astype("uint8")).quantize(palette=palette, dither=Image.Dither.NONE).convert("RGBA")
        img.putalpha(Image.fromarray((solid * 255).astype("uint8")))
        out.append((img, middle, img.height))
    return out


def scenery(path, scale, box, colours=96):
    """A painted background at the board's pixels: scale the share of its size, box the part kept (left, top, right, bottom), already scaled."""
    img = Image.open(path).convert("RGB")
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS).crop(box)
    return img.quantize(colours, Image.MEDIANCUT, kmeans=2, dither=Image.Dither.NONE).convert("RGB")


def put(screen, sprite, x, foot, tint=None, share=0.6):
    """A sprite on the screen, its body's middle at x and its feet at foot; tint, if given, washes it with a colour, as a blow does."""
    img, middle, high = sprite
    if tint:
        wash = Image.blend(img.convert("RGB"), Image.new("RGB", img.size, tint), share).convert("RGBA")
        wash.putalpha(img.getchannel("A"))
        img = wash
    screen.paste(img, (round(x - middle), round(foot - high)), img)


def shadow(screen, x, foot, half):
    """A flat shadow on the ground."""
    box = [round(x - half), round(foot - half * 0.16), round(x + half), round(foot + half * 0.16)]
    cover = Image.new("L", screen.size, 0)
    ImageDraw.Draw(cover).ellipse(box, fill=150)
    screen.paste((6, 6, 20), (0, 0), cover)


def words(screen, text, x, y, size, fill, edge=(12, 8, 20), anchor="mm", face="ariblk.ttf", top=None, thick=1):
    """Lettering in the board's own pixels, with a hard edge; top, if given, is the colour its upper half starts from."""
    cover, rim = Image.new("1", screen.size, 0), Image.new("1", screen.size, 0)
    f = font(face, size)
    for layer, stroke in ((cover, 0), (rim, thick)):
        d = ImageDraw.Draw(layer)
        d.fontmode = "1"
        d.text((x, y), text, font=f, fill=1, anchor=anchor, stroke_width=stroke)
    screen.paste(edge, (0, 0), rim)
    if top:
        box = cover.getbbox() or (0, 0, 1, 1)
        ramp = np.zeros((screen.height, screen.width, 3))
        t = np.clip((np.arange(screen.height) - box[1]) / max(1, box[3] - box[1]), 0, 1)
        t = np.round(t * 5)[:, None, None] / 5
        ramp[:] = np.array(top, float) * (1 - t) + np.array(fill, float) * t
        screen.paste(Image.fromarray(ramp.astype("uint8")), (0, 0), cover)
    else:
        screen.paste(fill, (0, 0), cover)


def spark(screen, x, y, age, size, colours, seed, points=9):
    """A blow's burst, age frames old: it opens, then breaks up."""
    rng = np.random.default_rng(seed)
    turn = rng.random() * 6.28
    d = ImageDraw.Draw(screen)
    grow = min(1.0, 0.45 + age * 0.22)
    for k, colour in enumerate(colours):
        r = size * grow * (1 - 0.30 * k)
        inner = r * (0.34 if age < 5 else 0.62)
        if age >= 5 and k == len(colours) - 1:
            continue
        ring = []
        for i in range(points * 2):
            a = turn + math.pi * i / points
            out = r * (0.78 + 0.44 * ((i * 7919 + seed) % 10) / 10) if i % 2 == 0 else inner
            ring.append((x + out * math.cos(a), y + out * 0.9 * math.sin(a)))
        d.polygon(ring, fill=colour)
    for i in range(points):
        a = rng.random() * 6.28
        r = size * (0.5 + age * 0.22) * (0.7 + 0.6 * rng.random())
        px, py = x + r * math.cos(a), y + r * math.sin(a) * 0.9 + age * age * 0.18
        d.rectangle([px - 1, py - 1, px + 1, py], fill=colours[min(1, len(colours) - 1)])


def rain(screen, f, seed, drops=46, colour=(150, 170, 226), share=0.5, speed=17.0, slant=-0.28):
    """Rain over the whole screen, falling the same way all the time."""
    rng = np.random.default_rng(seed)
    w, h = screen.size
    layer = screen.copy()
    d = ImageDraw.Draw(layer)
    for x, y, long in zip(rng.random(drops) * (w + 80), rng.random(drops) * 300, rng.random(drops)):
        fall = (y + f * speed * (0.8 + 0.4 * long)) % 300 - 40
        px = x + slant * fall - 10
        high = 9 + 9 * long
        d.line([px, fall, px + slant * high, fall + high], fill=colour)
    return Image.blend(screen, layer, share)


def bolt(screen, x0, y0, x1, y1, seed, colours=((90, 130, 255), (236, 244, 255)), step=9.0, wild=7.0, widths=(3, 1)):
    """A fork of lightning from one place to another."""
    rng = np.random.default_rng(seed)
    n = max(2, round(math.hypot(x1 - x0, y1 - y0) / step))
    line = [(x0 + (x1 - x0) * k / n + (rng.random() - 0.5) * wild * (0 < k < n), y0 + (y1 - y0) * k / n + (rng.random() - 0.5) * wild * (0 < k < n)) for k in range(n + 1)]
    d = ImageDraw.Draw(screen)
    for colour, wide in zip(colours, widths):
        d.line(line, fill=colour, width=wide)


def shown(screen, size):
    """The board's picture on its 4:3 tube, size pixels: its own pixels, softened as a tube's beam does, which also keeps them steadier when the launcher
    shrinks the video, as it doesn't smooth one."""
    return screen.resize((screen.width * 4, screen.height * 6), Image.NEAREST).resize(size, Image.BOX).filter(ImageFilter.GaussianBlur(0.9))
