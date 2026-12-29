"""The Oric card's video (godot/themes/console/videos/oric.mp4): the television's glass through the card's `focused` clip, which the
launcher plays on the model's `video` material while the card is focused (A6 Card videos). It follows the clip frame for frame
(oric_layout.py's timing): BASIC's prompt, CLOAD"" typed, the tape searched and loaded, the made-up game played on the arrow keys, the
power pulled out and put back, and BASIC again. oric_screens.py draws it. Run it with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/oric_video.py godot/themes/console/videos/oric.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oric_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from oric_screens import screen  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "Oric")
