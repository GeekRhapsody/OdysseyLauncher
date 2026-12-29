"""The console theme's Acorn Archimedes card's video (godot/themes/console/videos/archimedes.mp4): the monitor's glass through the card's
focused clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (archimedes.py) frame for frame, by the timing in archimedes_layout.py: RISC OS's desktop, its pointer making the
moves the mouse makes; a click on the drive's icon, the hourglass while the disc is read, and its filer window; the double-click on
!Odyssey, black while the game loads, its title, the space bar, and the game, the ship turning as the cursor keys go down; Escape, and
the desktop again with the window still open; a click on its close icon, which leaves the first frame.

Run it from the repo root with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/archimedes_video.py godot/themes/console/videos/archimedes.mp4
"""

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archimedes_layout as L  # noqa: E402
import archimedes_screens as S  # noqa: E402
from card_video import encode  # noqa: E402
from retro_pc_layout import phase  # noqa: E402


def desktop(f):
    """The desktop at frame f, before the game and after it."""
    at = L.pointer(f)
    if f >= L.DESKTOP:
        return S.desktop(at, opened=f < L.CLOSE + 3, chosen="app")
    if f >= L.FILER:
        return S.desktop(at, opened=True, chosen="app" if f >= L.RUN[0] else "", busy=f >= L.RUN[1] + 2)
    return S.desktop(at, chosen="drive" if L.OPEN <= f < L.OPEN + 6 else "", busy=L.OPEN + 6 <= f < L.FILER)


def screen(f, game):
    """The glass at frame f."""
    if f < L.BLACK or f >= L.DESKTOP:
        return S.glass_image(desktop(f))
    picture = Image.new("RGB", (S.W, S.H))
    if L.TITLE_IN[0] <= f < L.TITLE_OUT[1]:
        picture = S.faded(S.title(f - L.TITLE_IN[0]), phase(f, *L.TITLE_IN) * (1 - phase(f, *L.TITLE_OUT)))
    elif L.GAME_IN[0] <= f < L.QUIT + 3:
        picture = S.faded(game.frame(f), phase(f, *L.GAME_IN))
    return S.glass_image(picture, border=(0, 0, 0))


def frames():
    game = S.Game()
    for f in range(L.LENGTH):
        yield screen(f, game)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO_PX, L.FPS, frames(), "Acorn Archimedes")
