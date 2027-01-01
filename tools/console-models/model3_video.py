"""Draws Model 3's video (godot/themes/console/videos/model3.mp4): its tube through the card's clip, frame for frame, which the launcher plays on
the model's `video` material while the card is focused (A6 Card videos). model3_screens.py draws the frames, model3_layout.py has the timing and
card_video.py encodes them. Run it with the system Python (Pillow; ffmpeg on the PATH), after model3_game.py has rendered the play and
tools/made-up-games has made its library:

    python tools/console-models/model3_video.py artifacts/made-up-games artifacts/model3/play godot/themes/console/videos/model3.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model3_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from model3_screens import GLASS, Screens  # noqa: E402

if __name__ == "__main__":
    made_up, play, out = sys.argv[1:4]
    screens = Screens(made_up, play)
    encode(out, L.SCREEN_PX, L.FPS, (GLASS.framed(screens.frame(f)) for f in range(L.LENGTH)), "Model 3", crf=26)
