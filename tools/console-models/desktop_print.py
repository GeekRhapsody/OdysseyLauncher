"""The Desktop Apps card's printing (desktop.py builds it; desktop_layout.py has the measurements and the atlas).

Two images, written to a folder: `desktop_print.png`, the keyboard's well and the whole deck, each from straight above
(the metal's slow gradient, the keys and their legends, the touchpad's line, the speakers' holes, the power key's ring),
and the swatches; and `desktop_screen.png`, the glass's still, the video's first frame (desktop_screens.py).

The keys, the well and the touchpad are drawn from above into one picture each and every face of them takes it from
there, its sides too, so that at grid size the texture's mipmaps blend them: a swatch on a side a third of a pixel wide
would break into dots. Run with the system Python (Pillow, numpy) from the repo root:

    python tools/console-models/desktop_print.py artifacts/desktop
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop_layout as L  # noqa: E402
import desktop_screens as S  # noqa: E402
from windows_pc_print import FONTS, mix  # noqa: E402

SS = 4                                             # drawn this many times larger, then resampled
CAP, CAP_EDGE, LEGEND = (50, 51, 54), (36, 37, 40), (214, 216, 220)
METAL = (184, 185, 181), (132, 134, 133)            # at its lightest and its darkest: the lights add the blue
LINE, HOLE = (92, 92, 90), (82, 82, 80)

LEGENDS = dict(esc="Esc", tab="Tab", caps="Caps", lshift="Shift", rshift="Shift", lctrl="Ctrl", rctrl="Ctrl", fn="Fn",
               super="Win", lalt="Alt", altgr="Alt Gr", space="", enter="Enter", backspace="Backspace", assist="",
               up="▲", down="▼", left="◀", right="▶")
LEGENDS["del"] = "Del"
SHIFTED = {"grave": "¬`", "1": "!1", "2": "\"2", "3": "£3", "4": "$4", "5": "%5", "6": "^6", "7": "&7", "8": "*8",
           "9": "(9", "0": ")0", "-": "_-", "=": "+=", "[": "{[", "]": "}]", ";": ":;", "'": "@'", "#": "~#",
           "\\": "|\\", ",": "<,", ".": ">.", "/": "?/"}


def metal(xs, ys):
    """The aluminium's colour at x, y (arrays): lighter at the left and the front, as in the photograph."""
    t = np.clip(0.5 + 0.42 * xs / (L.WIDTH / 2) + 0.3 * (ys / L.DEPTH - 0.45), 0.0, 1.0)[..., None]
    return np.array(METAL[0], float) * (1 - t) + np.array(METAL[1], float) * t


class Plan:
    """A picture of part of the deck from above, in the deck's millimetres."""

    def __init__(self, region, mm):
        self.rect, (self.x0, self.x1, self.y0, self.y1) = L.REGIONS[region], mm
        w, h = self.rect[2] * SS, self.rect[3] * SS
        self.k = w / (self.x1 - self.x0)
        self.ky = h / (self.y1 - self.y0)
        xs, ys = np.meshgrid(self.x0 + (np.arange(w) + 0.5) / self.k, self.y1 - (np.arange(h) + 0.5) / self.ky)
        self.img = Image.fromarray(np.uint8(np.round(metal(xs, ys))))
        self.draw = ImageDraw.Draw(self.img)

    def at(self, x, y):
        return (x - self.x0) * self.k, (self.y1 - y) * self.ky

    def rounded(self, x0, y0, x1, y1, r, **style):
        self.draw.rounded_rectangle([*self.at(x0, y1), *self.at(x1, y0)], radius=r * self.k, **style)

    def disc(self, x, y, r, **style):
        self.draw.ellipse([*self.at(x - r, y + r), *self.at(x + r, y - r)], **style)

    def text(self, words, x, y, size, name="segoeui.ttf"):
        self.draw.text(self.at(x, y), words, font=ImageFont.truetype(FONTS + name, round(size * self.k)), fill=LEGEND,
                       anchor="mm")

    def paste(self, atlas):
        x, y, w, h = self.rect
        atlas.paste(self.img.resize((w, h), Image.LANCZOS), (x, y))


def legend(plan, name, outline):
    """A key's legend: a letter, a word, a shifted pair, or an arrow."""
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    if name in SHIFTED:
        upper, lower = SHIFTED[name]
        plan.text(upper, x, y + 4.0, 5.0)
        plan.text(lower, x, y - 3.6, 5.0)
    elif name in ("up", "down", "left", "right"):
        plan.text(LEGENDS[name], x, y, 3.0, "seguisym.ttf")
    elif name == "enter":
        plan.text(LEGENDS[name], (L.ENTER_STEP + max(xs)) / 2, max(ys) - 8.6, 3.5)
    elif name in LEGENDS:
        plan.text(LEGENDS[name], x, y, 3.6)
    elif len(name) > 1:                                                    # the function keys
        plan.text(name.upper(), x, y, 3.6)
    else:
        plan.text(name.upper(), x, y, 6.2)


def keys(atlas):
    plan = Plan("keys", L.KEYS_MM)
    for name, outline in L.key_outlines().items():
        plan.draw.polygon([plan.at(x, y) for x, y in outline], fill=CAP_EDGE)
        cx, cy = (sum(p[a] for p in outline) / len(outline) for a in (0, 1))
        inner = [(x + (0.6 if x < cx else -0.6), y + (0.6 if y < cy else -0.6)) for x, y in outline]
        plan.draw.polygon([plan.at(x, y) for x, y in inner], fill=CAP)
        legend(plan, name, outline)
    plan.paste(atlas)


def deck(atlas):
    plan = Plan("deck", L.DECK_MM)
    y0, y1 = L.PAD["y"]
    plan.rounded(-L.PAD["half"], y0, L.PAD["half"], y1, L.PAD["corner"], outline=LINE, width=round(0.7 * plan.k))
    g = L.GRILLE
    (gx0, gx1), (gy0, gy1) = g["x"], g["y"]
    for i in range(int((gx1 - gx0) / g["pitch"]) + 1):
        for j in range(int((gy1 - gy0) / g["pitch"]) + 1):
            for side in (-1, 1):
                plan.disc(side * (gx0 + i * g["pitch"]), gy0 + j * g["pitch"], g["hole"], fill=HOLE)
    plan.disc(*L.POWER["at"], L.POWER["r"], outline=LINE, width=round(0.7 * plan.k))
    plan.paste(atlas)


def main(out):
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), mix(*METAL, 0.5))
    keys(atlas)
    deck(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCH_AT.items():
        d.rectangle([x - 18, y - 18, x + 17, y + 17], fill=L.SWATCHES[name])
    atlas.save(os.path.join(out, "desktop_print.png"), optimize=True)
    S.still().save(os.path.join(out, "desktop_screen.png"), optimize=True)
    print(out)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
