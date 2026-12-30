"""The FM-7 card's video (godot/themes/console/videos/fm7.mp4): the display's glass through the card's `focused` clip, which the launcher
plays on the model's `video` material while its card is focused (A6 Card videos). It follows the clip frame for frame (fm7_layout.py's
timing): F-BASIC waiting, LOAD and RUN typed, the game's title and its play, nothing while the computer is off, and F-BASIC again.
fm7_screens.py draws it. Run it with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/fm7_video.py godot/themes/console/videos/fm7.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fm7_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from fm7_screens import screen  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "FM-7")
