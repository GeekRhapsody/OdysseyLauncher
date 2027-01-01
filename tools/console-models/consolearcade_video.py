"""Draws Console Arcade Systems' video (godot/themes/console/videos/consolearcade.mp4): its two tubes, side by side, through the card's clip, frame for frame,
which the launcher plays on the model's `video` material while the card is focused (A6 Card videos). consolearcade_screens.py draws the frames,
consolearcade_layout.py has the timing and card_video.py encodes them. Run it with the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/consolearcade_video.py artifacts/console-paintings godot/themes/console/videos/consolearcade.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import consolearcade_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from consolearcade_screens import Screens  # noqa: E402

if __name__ == "__main__":
    paintings, out = sys.argv[1:3]
    screens = Screens(paintings)
    encode(out, (2 * L.SCREEN_PX[0], L.SCREEN_PX[1]), L.FPS, (screens.both(f) for f in range(L.LENGTH)), "Console Arcade Systems")
