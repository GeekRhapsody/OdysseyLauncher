"""Draws the Arcade card's video (godot/themes/console/videos/arcade.mp4): its tube through the card's clip, frame for frame, which the launcher plays on the
model's `video` material while the card is focused (A6 Card videos). arcade_midway_screens.py draws the frames, arcade_midway_layout.py has the timing and
card_video.py encodes them. Run it with the system Python (Pillow, NumPy, SciPy; ffmpeg on the PATH):

    python tools/console-models/arcade_midway_video.py godot/themes/console/videos/arcade.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcade_midway_layout as L  # noqa: E402
from arcade_midway_screens import GLASS, Screens  # noqa: E402
from card_video import encode  # noqa: E402

if __name__ == "__main__":
    screens = Screens()
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (GLASS.framed(screens.frame(f)) for f in range(L.LENGTH)), "Arcade")
