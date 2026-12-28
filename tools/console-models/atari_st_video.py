"""The console theme's Atari ST card's video (godot/themes/console/videos/atarist.mp4): the SC1224's glass through the card's
focused clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6
Card videos).

It follows the clip (atari_st.py) frame for frame, by the timing in atari_st_layout.py: GEM's desktop, its pointer making
the moves the mouse makes; the double-click on drive A, the bee while the disk is read, the window growing from the icon;
the double-click on ODYSSEY.PRG, the screen cleared, then black while the game loads; its title fading in; a click, and
the game: the ship at the mouse's height, a laser for each press of the left button, each meeting an enemy; Esc, and the
desktop again with the window still open; a click on its close box, and it shrinks away, which leaves the first frame.

Run it from the repo root with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/atari_st_video.py godot/themes/console/videos/atarist.mp4
"""

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari_st_layout as L  # noqa: E402
import atari_st_screens as S  # noqa: E402
from card_video import encode  # noqa: E402
from retro_pc_layout import phase  # noqa: E402


def gem(f):
    """The desktop at frame f, before the game and after it."""
    at = L.pointer(f)
    if f >= L.DESKTOP:
        shrinking = 1 - phase(f, *L.SHRINK) if L.SHRINK[0] <= f < L.SHRINK[1] else None
        return S.desktop(at, opened=f < L.SHRINK[0], chosen="" if f >= L.CLOSE else "prg", grown=shrinking)
    if f >= L.GROW[1]:
        return S.desktop(at, opened=True, chosen="prg" if f >= L.RUN[0] else "", busy=f >= L.RUN[1] + 2)
    growing = phase(f, *L.GROW) if f >= L.GROW[0] else None
    return S.desktop(at, chosen="a" if f >= L.OPEN[0] else "", busy=L.OPEN[1] + 2 <= f < L.GROW[0], grown=growing)


def screen(f, game):
    """The glass at frame f."""
    if f < L.CLEAR or f >= L.DESKTOP:
        return S.glass_image(gem(f))
    if f < L.BLACK:
        return S.glass_image(S.cleared())
    black = Image.new("RGB", (S.W, S.H))
    if L.TITLE_IN[0] <= f < L.TITLE_OUT[1]:
        black = S.faded(S.title(f - L.TITLE_IN[0]), phase(f, *L.TITLE_IN) * (1 - phase(f, *L.TITLE_OUT)))
    elif L.GAME_IN[0] <= f < L.QUIT + 3:
        black = S.faded(game.frame(f), phase(f, *L.GAME_IN))
    return S.glass_image(black, border=(0, 0, 0))


def frames():
    game = S.Game()
    for f in range(L.LENGTH):
        yield screen(f, game)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO_PX, L.FPS, frames(), "Atari ST")
