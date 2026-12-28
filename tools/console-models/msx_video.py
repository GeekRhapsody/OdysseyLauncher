"""The console theme's MSX card's video (godot/themes/console/videos/msx1.mp4): the monitor's glass through the card's focused
clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6 Card videos).

It follows the clip (msx.py) frame for frame, by the timing in msx_layout.py: MSX BASIC, waiting; dark while the computer is off
and the cartridge goes in; on again, the MSX's own screen, then the cartridge's title; the space bar, and the game: the ship
where the cursor keys take it, a shot for each press of the space bar, each meeting a saucer; dark again while the cartridge
comes out; then the MSX's own screen and BASIC, which leaves the first frame.

Run it from the repo root with the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/msx_video.py godot/themes/console/videos/msx1.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import msx_layout as L  # noqa: E402
import msx_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

WARM = 8                                        # frames from the switch to a picture


def frames():
    game, ready, first = S.Game(), S.glass_image(S.basic()), S.glass_image(S.start_up())
    for f in range(L.LENGTH):
        if f < L.OFF + 3 or f >= L.READY:
            yield ready
        elif f < L.ON + WARM or L.GAME_OFF + 3 <= f < L.AGAIN + WARM:
            yield S.off(max(0.0, 1 - (f - (L.OFF if f < L.ON + WARM else L.GAME_OFF) - 3) / 4))
        elif f < L.TITLE or f >= L.AGAIN:
            yield first
        elif f < L.PLAY:
            yield S.glass_image(S.title(f - L.TITLE), S.BLACK)
        else:
            yield S.glass_image(game.frame(min(f, L.GAME_OFF)), S.BLACK)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO_PX, L.FPS, frames(), "MSX")
