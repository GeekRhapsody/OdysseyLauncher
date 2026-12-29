"""The Commodore Plus/4 card's video (godot/themes/console/videos/plus4.mp4): the monitor's glass through the card's `focused`
clip, which the launcher plays on the model's `video` material while the card is focused (A6 Card videos). It follows the clip
frame for frame (plus4_layout.py's timing): BASIC's prompt, LOAD typed, the tape found and loaded, the made-up game played on the
cursor keys, and BASIC again after the reset button. plus4_screens.py draws it. Run it with the system Python (Pillow, numpy;
ffmpeg on the PATH):

    python tools/console-models/plus4_video.py godot/themes/console/videos/plus4.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plus4_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from plus4_screens import screen  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "Commodore Plus/4")
