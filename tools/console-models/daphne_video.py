"""Draws the Daphne card's video (godot/themes/console/videos/daphne.mp4): its tube through the card's clip, frame for frame, which the launcher plays on the model's `video`
material while the card is focused (A6 Card videos). daphne_screens.py draws the frames, daphne_layout.py has the timing and card_video.py encodes them. Run it with the system
Python (Pillow, NumPy, SciPy; ffmpeg on the PATH), after paintings.py has had the daphne_attract and daphne_spire_* paintings made:

    python tools/console-models/daphne_video.py artifacts/console-paintings godot/themes/console/videos/daphne.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daphne_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from daphne_screens import GLASS, Screens  # noqa: E402

if __name__ == "__main__":
    paintings, out = sys.argv[1:3]
    screens = Screens(paintings)
    encode(out, L.SCREEN_PX, L.FPS, (GLASS.framed(screens.frame(f)) for f in range(L.LENGTH)), "Daphne", crf=26)
