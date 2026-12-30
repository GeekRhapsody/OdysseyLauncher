"""The TO8 card's video (godot/themes/console/videos/to8.mp4): the monitor's glass through the card's `focused` clip, which the launcher plays
on the model's `video` material while its card is focused (A6 Card videos). It follows the clip frame for frame (to8_layout.py's timing): the
TO8D's start screen, B pressed, the game's title as the disk is read, its flight, and the start screen again after INIT. to8_screens.py draws
it. Run it with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/to8_video.py godot/themes/console/videos/to8.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to8_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from to8_screens import screen  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "TO8")
