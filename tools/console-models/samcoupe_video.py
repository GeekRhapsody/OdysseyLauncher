"""The SAM Coupé card's video (godot/themes/console/videos/samcoupe.mp4): the monitor's glass through the card's `focused` clip, which the
launcher plays on the model's `video` material while its card is focused (A6 Card videos). It follows the clip frame for frame
(samcoupe_layout.py's timing): the start-up stripes until F9 is pressed, the disk loading, the game's title and its play, and the stripes
again. samcoupe_screens.py draws it. Run it with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/samcoupe_video.py godot/themes/console/videos/samcoupe.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import samcoupe_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from samcoupe_screens import screen  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "SAM Coupé")
