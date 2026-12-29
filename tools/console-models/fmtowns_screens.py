"""The FM Towns card's screens through its `focused` clip, frame for frame (fmtowns_layout.py has the clip's timing): the made-up
game Canopy Runners (tools/made-up-games) being played, a dark screen while its CD is out, the machine's own start-up panel as
videos of running machines show it (FM TOWNS on a small white panel, without the drawings round it), and the game again.
fmtowns_print.py takes the first for the glass's still, fmtowns_video.py all of them. System Python (Pillow, numpy, scipy).
"""

import math
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmtowns_layout as L  # noqa: E402
import screens_print  # noqa: E402

W, H = L.GAME_PX
HANDS = (147.0, 47.0)                                    # where the runner's vine hangs from
RUNNER = [(84, 92), (146, 46), (152, 50), (128, 116), (132, 142), (104, 146), (84, 122)]     # she and her vine, cut out
PARROT = (168, 54, 214, 90)                              # its box
COPTER = (244, 58, 316, 116)
SKY = 34                                                 # the leaves' band at the top, with the score, which nothing moves


def phase(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


def smooth(t):
    return t * t * (3 - 2 * t)


@lru_cache
def pictures(made_up):
    """The game's screen without what moves in it, each moving thing cut out, and its title."""
    game = screens_print.made_up(*L.GAME, made_up)
    shot = np.asarray(game.shot.convert("RGB"))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(RUNNER, fill=255)
    cut = {"runner": np.asarray(mask) > 0, "parrot": boxed(shot, PARROT, warm), "copter": boxed(shot, COPTER, warm)}
    hidden = ndimage.binary_dilation(cut["runner"] | cut["parrot"] | cut["copter"], iterations=2)
    return shot, filled(shot, hidden), cut, screens_print.title(game, (W, H), prompt="")


def warm(rgb):
    """What isn't the jungle's green or its blue-green haze: a thing's own colours."""
    r, g, b = (rgb[..., k].astype(int) for k in range(3))
    return (r > g + 6) | (r + g + b < 90) | (r + g + b > 560) | (b > g + 24)


def boxed(shot, box, keep):
    x0, y0, x1, y1 = box
    out = np.zeros((H, W), bool)
    part = ndimage.binary_closing(keep(shot[y0:y1, x0:x1]), iterations=2)
    labels, count = ndimage.label(part)
    if count:
        part = labels == 1 + int(np.argmax(ndimage.sum(part, labels, range(1, count + 1))))
    out[y0:y1, x0:x1] = ndimage.binary_fill_holes(part)
    return out


def filled(shot, hidden):
    """The picture behind what moves: each hidden pixel its row's nearest seen ones, mixed by how far each is."""
    out = shot.astype(np.float32)
    seen = ~hidden
    across = np.arange(W)
    for y in np.nonzero(hidden.any(1))[0]:
        for c in range(3):
            out[y, hidden[y], c] = np.interp(across[hidden[y]], across[seen[y]], out[y, seen[y], c])
    return np.uint8(out)


def held(f, name):
    """How far a button is down at a frame, eased."""
    return max((smooth(phase(f, a, a + 5)) * (1 - smooth(phase(f, b, b + 9))) for a, b in L.PRESSES[name]), default=0.0)


def moved(img, shot, mask, dx, dy, degrees=0.0, about=(0.0, 0.0)):
    """Lays a cut-out over img, turned about a point and moved, its pixels whole."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = x - dx - about[0], y - dy - about[1]
    sx = np.rint(c * u + s * v + about[0]).astype(int)
    sy = np.rint(-s * u + c * v + about[1]).astype(int)
    inside = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    on = np.zeros((H, W), bool)
    on[inside] = mask[sy[inside], sx[inside]]
    img[on] = shot[sy[on], sx[on]]


def play(f, made_up):
    """The game at a frame: she swings on her vine as the pad says, the parrot flies its loop, the helicopter comes and goes."""
    shot, scene, cut, _ = pictures(made_up)
    img = scene.copy()
    t = f / 30.0
    moved(img, shot, cut["parrot"], 26 * math.sin(2 * math.pi * t / 4.6), 7 * math.sin(2 * math.pi * t / 1.15))
    moved(img, shot, cut["copter"], 5 * math.sin(2 * math.pi * t / 2.3) - 12 * held(f, "b"), 5 * math.sin(2 * math.pi * t / 1.53))
    swing = 24.0 * (held(f, "left") - held(f, "right")) - 9.0 * held(f, "a") + 3.0 * math.sin(2 * math.pi * t / 2.3)
    moved(img, shot, cut["runner"], 0.0, 0.0, swing, HANDS)
    img[:SKY] = shot[:SKY]
    out = Image.fromarray(img)
    clock(out, 48 - int(t))
    return out


def clock(img, seconds):
    """The seconds of the game's clock, over its own."""
    d = ImageDraw.Draw(img)
    img.paste(img.crop((290, 14, 311, 24)), (292, 3))
    for k, c in enumerate(f"{seconds:02d}"):
        for (dx, dy), ink in (((1, 1), (16, 24, 20)), ((0, 0), (248, 248, 240))):
            d.bitmap((293 + 9 * k + dx, 5 + dy), digit(c), fill=ink)


DIGITS = {"0": "3E6373676B633E", "1": "0C1C0C0C0C0C3F", "2": "3E63030E38607F", "3": "3E63031E03633E", "4": "0E1E36667F0606", "5": "7F607E0303633E",
          "6": "3E607E6363633E", "7": "7F63060C181818", "8": "3E63633E63633E", "9": "3E63633F03063C"}


@lru_cache
def digit(c):
    img = Image.new("1", (7, 7))
    for y, bits in enumerate(bytes.fromhex(DIGITS[c])):
        for x in range(7):
            img.putpixel((x, y), bits >> (6 - x) & 1)
    return img


@lru_cache
def panel():
    """The machine's start-up: FM TOWNS on a small white panel in the middle of a dark screen."""
    import fmtowns_print as P
    img = Image.new("RGB", (W, H), (0, 0, 0))
    view = P.View("side", (0.0, 100.0, 0.0, 50.0), "white")
    view.name(12.0, 88.0, 21.0, 32.5, (20, 24, 32))
    img.paste(view.img.convert("RGB").resize((100, 50), Image.LANCZOS), ((W - 100) // 2, (H - 50) // 2 - 6))
    return img


def fade(img, k):
    return Image.eval(img, lambda v: round(v * min(1.0, max(0.0, k))))


def picture(f, made_up):
    if f < L.OVER:
        return play(f, made_up)
    if f < L.OPENS[0] + 8:
        return fade(play(L.OVER - 1, made_up), 1 - phase(f, L.OPENS[0], L.OPENS[0] + 7))
    if f < L.LOGO:
        return Image.new("RGB", (W, H))
    if f < L.TITLE:
        return fade(panel(), phase(f, L.LOGO, L.LOGO + 3) * (1 - phase(f, L.TITLE - 4, L.TITLE)))
    if f < L.LENGTH - 10:
        return fade(pictures(made_up)[3], phase(f, L.TITLE, L.TITLE + 6) * (1 - phase(f, L.LENGTH - 15, L.LENGTH - 10)))
    return fade(play(f - L.LENGTH, made_up), phase(f, L.LENGTH - 10, L.LENGTH - 1))


def frame(f, made_up):
    """The glass at a frame: the picture twice its size, a tube's black round it."""
    w, h = L.SCREEN_PX
    img = Image.new("RGB", (w, h), (4, 4, 6))
    img.paste(picture(f, made_up).resize((2 * W, 2 * H), Image.NEAREST), ((w - 2 * W) // 2, (h - 2 * H) // 2))
    return img
