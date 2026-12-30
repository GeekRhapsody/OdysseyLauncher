"""The Coleco ADAM card's video (godot/themes/console/videos/adam.mp4): the television's glass through the card's `focused` clip, which the
launcher plays on the model's `video` material while its card is focused (A6 Card videos). It follows the clip frame for frame
(adam_layout.py's timing): the word processor until COMPUTER RESET is pushed, the data pack loading, the game's title and its play, and
the word processor again. adam_screens.py draws it. Run it with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/adam_video.py godot/themes/console/videos/adam.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adam_layout as L  # noqa: E402
from adam_screens import screen  # noqa: E402
from card_video import encode  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "ADAM")
