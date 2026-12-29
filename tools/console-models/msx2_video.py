"""The console theme's MSX2 card's video (godot/themes/console/videos/msx2.mp4): the monitor's glass through the card's focused clip,
which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (msx2.py) frame for frame, by the timing in msx2_layout.py: the game's title; the space bar, and the game: the
ship where the cursor keys take it, a shot for each press of the space bar, each meeting a saucer; the title again as the disk
comes out; dark while the computer is off; its blue as it starts, the title's picture drawn down the screen as it's read from the
disk, and the title, which leaves the first frame.

Run it from the repo root with the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/msx2_video.py godot/themes/console/videos/msx2.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msx2_layout as L  # noqa: E402
import msx2_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

WARM = 8                                        # frames from the switch to a picture


def frame(f, game):
    if f < L.PLAY:
        return S.glass_image(S.title(f))
    if f < L.GAME_OFF:
        return S.glass_image(game.frame(f))
    if f < L.SWITCH_OFF + 3:
        return S.glass_image(S.title(f - L.GAME_OFF))
    if f < L.SWITCH_ON + WARM:
        return S.off(max(0.0, 1 - (f - L.SWITCH_OFF - 3) / 4))
    if f < L.PICTURE:
        return S.ground()
    if f < L.TITLE:
        return S.glass_image(S.loading((f - L.PICTURE) / (L.TITLE - L.PICTURE)))
    return S.glass_image(S.title(f - L.LENGTH))


def frames():
    game = S.Game()
    for f in range(L.LENGTH):
        yield frame(f, game)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO_PX, L.FPS, frames(), "MSX2")
