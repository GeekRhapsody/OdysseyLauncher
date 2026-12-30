"""The X1 card's video (godot/themes/console/videos/x1.mp4): the display's glass through the card's `focused` clip, which the launcher plays on
the model's `video` material while its card is focused (A6 Card videos). It follows the clip frame for frame (x1_layout.py's timing): the
game, nothing while the computer is off, the start-up program loading it from the cassette, its title and the game again. x1_screens.py draws
it. Run it with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/x1_video.py godot/themes/console/videos/x1.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x1_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from x1_screens import screen  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "X1")
