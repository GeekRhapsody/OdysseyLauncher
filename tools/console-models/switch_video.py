"""Draws the Nintendo Switch card's video (godot/themes/console/videos/switch.mp4): its screen through the card's clip, frame for frame,
which the launcher plays on the display's `video` material while the card is focused (A6 Card videos). switch_screens.py draws the frames,
switch_layout.py has the timing, card_video.py encodes them. Run with the system Python (Pillow, NumPy; ffmpeg on the PATH), after
paintings.py has made the switch_canopy_* paintings and tools/made-up-games its library:

    python tools/console-models/switch_video.py artifacts/made-up-games godot/themes/console/videos/switch.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import switch_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from switch_screens import Screens  # noqa: E402

if __name__ == "__main__":
    screens = Screens(sys.argv[1])
    encode(sys.argv[2], L.VIDEO_PX, L.FPS, (screens.frame(f) for f in range(L.LENGTH)), "Switch", crf=24)
