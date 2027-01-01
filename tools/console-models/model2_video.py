"""Draws Model 2's video (godot/themes/console/videos/model2.mp4): its two tubes, side by side, through the card's clip, frame for frame, which the
launcher plays on the model's `video` material while the card is focused (A6 Card videos). model2_screens.py draws the frames, model2_layout.py has
the timing and card_video.py encodes them. Run it with the system Python (Pillow; ffmpeg on the PATH), after model2_game.py has rendered the race and
tools/made-up-games has made its library:

    python tools/console-models/model2_video.py artifacts/made-up-games artifacts/model2/play godot/themes/console/videos/model2.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model2_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from model2_screens import Screens  # noqa: E402

if __name__ == "__main__":
    made_up, play, out = sys.argv[1:4]
    screens = Screens(made_up, play)
    encode(out, (2 * L.TUBE_PX[0], L.TUBE_PX[1]), L.FPS, (screens.both(f) for f in range(L.LENGTH)), "Model 2", crf=26)
