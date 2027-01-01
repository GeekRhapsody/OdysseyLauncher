"""Draws the MAME card's video (godot/themes/console/videos/mame.mp4): its tube through the card's clip, frame for frame, which the launcher plays on the
model's `video` material while the card is focused (A6 Card videos). mame_screens.py draws the frames, mame_layout.py has the timing and
card_video.py encodes them. Run it with the system Python (Pillow, NumPy, SciPy; ffmpeg on the PATH), after paintings.py has made
mame_museum_guards:

    python tools/console-models/mame_video.py artifacts/console-paintings godot/themes/console/videos/mame.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mame_layout as L  # noqa: E402
from mame_screens import GLASS, Screens  # noqa: E402
from card_video import encode  # noqa: E402

if __name__ == "__main__":
    screens = Screens(sys.argv[1])
    encode(sys.argv[2], L.SCREEN_PX, L.FPS, (GLASS.framed(screens.frame(f)) for f in range(L.LENGTH)), "MAME")
