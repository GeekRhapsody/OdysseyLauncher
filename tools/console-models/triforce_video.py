"""Draws Triforce's video (godot/themes/console/videos/triforce.mp4): its screen through the card's clip, frame for frame, which the launcher plays on
the model's `video` material while the card is focused (A6 Card videos). triforce_screens.py draws the frames, triforce_layout.py has the timing and
card_video.py encodes them. Run it with the system Python (Pillow, numpy; ffmpeg on the PATH), after triforce_game.py has rendered the race:

    python tools/console-models/triforce_video.py artifacts/console-paintings artifacts/triforce/play godot/themes/console/videos/triforce.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import triforce_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from triforce_screens import Screens  # noqa: E402

if __name__ == "__main__":
    paintings, play, out = sys.argv[1:4]
    screens = Screens(paintings, play)
    encode(out, L.VIDEO_PX, L.FPS, (screens.video(f) for f in range(L.LENGTH)), "Triforce", crf=26)
