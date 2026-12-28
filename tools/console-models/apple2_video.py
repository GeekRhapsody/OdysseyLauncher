"""The console theme's Apple II card's video (godot/themes/console/videos/apple2.mp4): the Monitor II's glass through the
card's focused clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops
(A6 Card videos).

It follows the clip (apple2.py) frame for frame, by the timing in apple2_layout.py: the banner; Control, Open Apple and
Reset, the screen cleared and the banner again while the drive starts; hi-res, Odyssey's title arriving a sector at a time
in memory's order; the space bar, and the game; Control, Open Apple and Reset, and the banner, which is the first frame. The
phosphor takes a moment to fade.

Run it from the repo root with the system Python (numpy, scipy, Pillow; ffmpeg on the PATH):

    python tools/console-models/apple2_video.py godot/themes/console/videos/apple2.mp4
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apple2_layout as L  # noqa: E402
import apple2_screens as S  # noqa: E402
from card_video import encode  # noqa: E402
from retro_pc_layout import phase  # noqa: E402

FADE = 0.42                                     # how much of a pixel's light is left a frame after it goes out


def picture(f, title, game):
    """What the computer shows at frame f."""
    if f < L.CLEAR or f >= L.QUIT + 6 or L.BANNER <= f < L.LOADING[0]:
        return S.banner()
    if f < L.BANNER or f >= L.QUIT:
        return S.blank()
    if f < L.PLAY:
        return S.arrived(title, phase(f, *L.LOADING)) if f < L.START + 3 else S.blank()
    return game.picture(f)


def frames():
    title, game, light = S.title(), S.Game(), S.banner().astype(float)
    for f in range(L.LENGTH):
        light = np.maximum(picture(f, title, game), light * FADE)
        light[light < 0.02] = 0.0
        yield S.glass_image(light)


if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO_PX, L.FPS, frames(), "Apple II")
