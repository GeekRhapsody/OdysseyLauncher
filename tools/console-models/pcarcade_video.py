"""Draws the PC Arcade Systems card's video (godot/themes/console/videos/pcarcade.mp4): its screen through the card's clip, frame for frame, which the launcher
plays on the model's `video` material while the card is focused (A6 Card videos). pcarcade_screens.py draws the frames, pcarcade_layout.py has the timing and
card_video.py encodes them. Run it with the system Python (Pillow, NumPy, SciPy; ffmpeg on the PATH), after tools/made-up-games has made its library and
paintings.py the pcarcade_groove_* paintings:

    python tools/console-models/pcarcade_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/pcarcade.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcarcade_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from pcarcade_screens import Screens  # noqa: E402

if __name__ == "__main__":
    made_up, paintings, out = sys.argv[1:4]
    screens = Screens(made_up, paintings)
    encode(out, L.SCREEN_PX, L.FPS, (screens.frame(f) for f in range(L.LENGTH)), "PC Arcade Systems", crf=26)
