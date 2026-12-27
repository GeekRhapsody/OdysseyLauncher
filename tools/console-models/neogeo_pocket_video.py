"""The console theme's Neo Geo Pocket Color and Neo Geo Pocket cards' videos (godot/themes/console/videos/ngpc.mp4 and
ngp.mp4): their screens through the cards' focused clip, which the launcher plays on the models' `video` material, starting
again each time the clip loops (A6 Card videos).

It follows the clip (neogeo_pocket.py) frame for frame, by the timing in neogeo_pocket_layout.py: the screen is off until POWER
is pressed; NEOGEO POCKET fades in on white; then the title of Bubble Barrage (a made-up game, tools/made-up-games: its logo),
until A starts it; then a round, the cannon turning as the stick leans and firing as A is pressed: three shots, each bursting
its colour, the last one the most, as the console hops; when POWER is pressed again the picture goes, so the loop is seamless.

Every picture is drawn at the real screen's 160 x 152 pixels, the Color's in its palette's steps (16 a channel), the Pocket's in
its eight greys, each colour of bubble with a grey and a mark of its own, then doubled. Run from the repo root (Pillow, numpy;
ffmpeg on the PATH):

    python tools/console-models/neogeo_pocket_video.py artifacts/made-up-games ngpc godot/themes/console/videos/ngpc.mp4

and again with ngp.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import neogeo_pocket_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from gba_print import pixel_text, rgb, text_width  # noqa: E402
from neogeo_pocket_print import BUBBLES, GAME, backdrop, place, pocket_logo, sprite  # noqa: E402

W, H = L.SCREEN_PX
WHITE = (255, 255, 255)
FADE = 5                          # frames the screen takes to light, and to go
TRAVEL = 8                        # frames a shot flies
POP = 9                           # frames a burst lasts

BOARD = ["BPPPGGRR", "YPPGRBB", "YRRGGPBO"]
SHOTS = [("R", (3, 1)), ("B", (3, 5)), ("P", (2, 2))]     # each shot's colour and the place it lands: row, column
MUZZLE = (80, 132)


# ---- Pictures ---------------------------------------------------------------------------------------------------------------

def robot(d, x, y, colour, hop):
    """One of the game's two round robots, standing at (x, y)."""
    y -= hop
    d.line([(x, y - 17), (x, y - 21)], fill=(40, 40, 60), width=1)
    d.ellipse([x - 2, y - 24, x + 2, y - 20], fill=(255, 240, 120))
    d.ellipse([x - 9, y - 17, x + 9, y], fill=colour, outline=(40, 30, 50))
    d.rounded_rectangle([x - 6, y - 13, x + 6, y - 6], radius=2, fill=(24, 28, 50))
    for side in (-3, 3):
        d.rectangle([x + side - 1, y - 11, x + side, y - 8], fill=(120, 255, 250))
    for side in (-5, 3):
        d.rectangle([x + side, y, x + side + 2, y + 2], fill=(60, 50, 70))


# ---- The round ----------------------------------------------------------------------------------------------------------------

def spot(row, column):
    return 24 + 16 * column + (8 if row % 2 else 0), 20 + 14 * row


def bursting():
    """Each shot's burst, worked out from the board: (the shot's frame of landing, [bubbles that pop], [bubbles that fall])."""
    board = {(r, c): kind for r, line in enumerate(BOARD) for c, kind in enumerate(line)}

    def near(a, b):
        (x0, y0), (x1, y1) = spot(*a), spot(*b)
        return a != b and math.hypot(x1 - x0, y1 - y0) < 17.5

    def reached(starts, allowed):
        seen, todo = set(starts), list(starts)
        while todo:
            at = todo.pop()
            new = [q for q in allowed if q not in seen and near(at, q)]
            seen.update(new)
            todo += new
        return seen
    out = []
    for f0, (kind, cell) in zip(L.FIRE, SHOTS):
        board[cell] = kind
        popped = reached([cell], [q for q in board if board[q] == kind])
        left = {q: k for q, k in board.items() if q not in popped}
        held = reached([q for q in left if q[0] == 0], left)
        out.append((f0 + TRAVEL, {q: board[q] for q in popped}, {q: k for q, k in left.items() if q not in held}))
        board = {q: k for q, k in left.items() if q in held}
    return out


def aim(f):
    """The cannon's angle at frame f, degrees to the right: it turns to each shot's place while the stick is held."""
    angle = 0.0
    for (f0, f1, _), (_, cell) in zip(L.STICK, SHOTS):
        x, y = spot(*cell)
        goal = math.degrees(math.atan2(x - MUZZLE[0], MUZZLE[1] - y))
        angle += (goal - angle) * L.smooth((f - f0) / (f1 - f0))
    return angle


def play(f, pocket):
    img = backdrop((W, H), f)
    d = ImageDraw.Draw(img)
    # The well: dark blue on the Color; light on the Pocket, whose greys show dark things best on it.
    wall, field, rule, ink = ((90,) * 3, (232,) * 3, (212,) * 3, (40,) * 3) if pocket else ((28, 32, 84), (44, 52, 124), (50, 60, 136), WHITE)
    d.rectangle([14, 11, 145, H], fill=wall)
    d.rectangle([16, 11, 143, H], fill=field)
    for k in range(9):
        d.line([(16, 25 + 14 * k), (143, 25 + 14 * k)], fill=rule)
    d.rectangle([0, 0, W, 10], fill=(20, 20, 44, 255))
    cells = {(r, c): kind for r, line in enumerate(BOARD) for c, kind in enumerate(line)}
    big = {kind: sprite(kind, 8, pocket) for kind in BUBBLES}
    score, effects = 12300, []
    for landed, popped, fallen in bursting():
        if f < landed:
            break
        for q in list(popped) + list(fallen):
            cells.pop(q, None)
        score += 100 * len(popped) + 200 * len(fallen)
        effects.append((f - landed, popped, fallen))
    for (r, c), kind in cells.items():
        place(img, big[kind], *spot(r, c))
    for t, popped, fallen in effects:
        for q in popped:
            x, y = spot(*q)
            if t < POP:
                for k in range(8):
                    a, r = math.pi * k / 4 + 0.3, 4 + t * 1.6
                    size = max(0, 2 - t // 4)
                    px, py = x + r * math.cos(a), y + r * math.sin(a)
                    d.rectangle([px - size / 2, py - size / 2, px + size / 2, py + size / 2], fill=ink if pocket else (255, 255, 255 if k % 2 else 140))
        for q, kind in fallen.items():
            x, y = spot(*q)
            y += 0.55 * t * t
            if y < H + 8:
                place(img, big[kind], x, y)
    # The cannon: its dotted line, its barrel, the bubble waiting in it, the shot on its way.
    angle, (mx, my) = math.radians(aim(f)), MUZZLE
    ux, uy = math.sin(angle), -math.cos(angle)
    for k in range(3, 11):
        q = 8 * k + f % 8
        d.rectangle([mx + ux * q - 0.5, my + uy * q - 0.5, mx + ux * q + 0.5, my + uy * q + 0.5], fill=ink)
    barrel = [(mx + ux * a - uy * b, my + uy * a + ux * b) for a, b in ((-6, -5), (17, -4), (17, -7), (25, 0), (17, 7), (17, 4), (-6, 5))]
    d.polygon(barrel, fill=(236, 238, 246, 255), outline=(60, 60, 90, 255))
    d.ellipse([mx - 13, my + 2, mx + 13, my + 28], fill=(110, 116, 150, 255), outline=(40, 40, 70, 255))
    fired = [k for k, f0 in enumerate(L.FIRE) if f >= f0]
    waiting = (SHOTS + [("Y", None)])[len(fired)][0]
    place(img, big[waiting], mx, my)
    for k in fired:
        t = (f - L.FIRE[k]) / TRAVEL
        if t < 1:
            x, y = spot(*SHOTS[k][1])
            place(img, big[SHOTS[k][0]], mx + (x - mx) * t, my + (y - my) * t)
    cheer = 5 * abs(math.sin((f - L.BURST) * math.pi / 8)) if L.BURST <= f < L.BURST + 24 else abs(math.sin(f * math.pi / 12))
    robot(d, 36, 148, (255, 140, 50, 255), cheer)
    robot(d, 124, 148, (50, 200, 190, 255), cheer)
    img = img.convert("RGB")
    img = pixel_text(img, 2, 2, f"{score:06d}", "#FFFFFF")
    img = pixel_text(img, W - 2 - text_width("ROUND 14"), 2, "ROUND 14", "#FFD040")
    if f >= L.BURST + 5 and (f - L.BURST) % 8 < 6:
        img = pixel_text(img, (W - text_width("GREAT!")) // 2, 84, "GREAT!", "#FFF080")
    return img


_LOGO = {}


def title(made_up, t):
    """The title: the game's logo over its world, PRESS A blinking, faster once A is pressed."""
    img = backdrop((W, H), t + 60)
    if "logo" not in _LOGO:
        logo = Image.open(os.path.join(made_up, "library", "media", "arcade", "logos", GAME + ".png")).convert("RGBA")
        _LOGO["logo"] = logo.resize((140, round(logo.height * 140 / logo.width)), Image.LANCZOS)
    logo = _LOGO["logo"]
    img.alpha_composite(logo, (10, 16 + round(2 * math.sin(t / 5))))
    d = ImageDraw.Draw(img)
    robot(d, 58, 132, (255, 140, 50, 255), 3 * abs(math.sin(t * math.pi / 10)))
    robot(d, 102, 132, (50, 200, 190, 255), 3 * abs(math.sin((t + 5) * math.pi / 10)))
    pressed = t - (L.START - L.TITLE)
    img = img.convert("RGB")
    if (t % 14 < 10) if pressed < 0 else pressed % 2 == 0:
        img = pixel_text(img, (W - text_width("PRESS A")) // 2, 98, "PRESS A", "#FFFFFF")
    return pixel_text(img, (W - text_width("1999 VELVET COMET")) // 2, 141, "1999 VELVET COMET", "#FFFFFF")


def boot(t):
    """The handheld's name on white, fading in."""
    if "boot" not in _LOGO:
        _LOGO["boot"] = pocket_logo(136, (40, 40, 60), (226, 84, 60))
    img = Image.new("RGBA", (W, H), WHITE + (255,))
    logo = _LOGO["boot"]
    img.alpha_composite(logo, ((W - logo.width) // 2, 58))
    return Image.blend(Image.new("RGB", (W, H), WHITE), img.convert("RGB"), min(1.0, max(0.0, (t - 4) / 10)))


# ---- The screen as it looks -------------------------------------------------------------------------------------------------------

LCD = dict(ngpc=((26, 28, 30), (212, 214, 204), 16), ngp=((44, 47, 46), (176, 179, 168), 8))      # its darkest, its lightest, its steps


def shown(kind, img, level):
    """A picture as the reflective LCD shows it, doubled: level 0 is the screen switched off, 1 on."""
    dark, light, steps = (np.array(v, np.float32) for v in LCD[kind])
    a = np.asarray(img if kind == "ngpc" else img.convert("L").convert("RGB"), np.float32) / 255.0
    a = np.round(a * (steps - 1)) / (steps - 1)
    off = np.array(rgb(L.MODELS[kind]["colours"]["lcd_off"]), np.float32)
    out = off + (dark + (light - dark) * a - off) * level
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize(L.VIDEO_PX, Image.NEAREST)


def screen(kind, made_up, f):
    if f < L.BOOT or f >= L.OFF + FADE:
        return Image.new("RGB", L.VIDEO_PX, rgb(L.MODELS[kind]["colours"]["lcd_off"]))
    level = min(1.0, (f - L.BOOT + 1) / FADE) if f < L.OFF else 1.0 - (f - L.OFF + 1) / FADE
    white = Image.new("RGB", (W, H), WHITE)
    if f < L.TITLE:
        img = boot(f - L.BOOT)
    elif f < L.GAME:
        img = Image.blend(white, title(made_up, f - L.TITLE), min(1.0, (f - L.TITLE + 1) / 5))
    else:
        img = Image.blend(white, play(f, kind == "ngp"), min(1.0, (f - L.GAME + 1) / 4))
    return shown(kind, img, level)


def main():
    made_up, kind, out = os.path.abspath(sys.argv[1]), sys.argv[2], os.path.abspath(sys.argv[3])
    encode(out, L.VIDEO_PX, L.FPS, (screen(kind, made_up, f) for f in range(L.LENGTH)), L.MODELS[kind]["name"])


if __name__ == "__main__":
    main()
