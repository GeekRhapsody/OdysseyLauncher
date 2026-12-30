"""The console theme's MSX turbo R card's video (godot/themes/console/videos/msxturbor.mp4): the display's glass through the card's focused
clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (msxturbor.py) frame for frame, by the timing in msxturbor_layout.py: the game's title; the space bar, and the game:
the ship where the cursor keys take it, a shot for each press of the space bar, then one after another while it's held with the autofire
up; the title again as the disk comes out; dark after RESET, the title's picture drawn down the screen as it's read from the disk, and
the title, which leaves the first frame.

Run it from the repo root with the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/msxturbor_video.py godot/themes/console/videos/msxturbor.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msxturbor_layout as L  # noqa: E402
import msxturbor_screens as S  # noqa: E402
from card_video import encode  # noqa: E402


def frame(f, game):
    if f < L.PLAY:
        return S.glass_image(S.title(f))
    if f < L.GAME_OFF:
        return S.glass_image(game.frame(f))
    if f < L.DARK:
        return S.glass_image(S.title(f - L.GAME_OFF))
    if f < L.PICTURE:
        return S.dark(max(0.0, 1 - (f - L.DARK) / 4))
    if f < L.TITLE:
        return S.glass_image(S.loading((f - L.PICTURE) / (L.TITLE - L.PICTURE)))
    return S.glass_image(S.title(f - L.LENGTH))


def frames():
    game = S.Game()
    for f in range(L.LENGTH):
        yield frame(f, game)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO_PX, L.FPS, frames(), "MSX turbo R")
