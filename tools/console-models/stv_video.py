"""Draws the ST-V's video (godot/themes/console/videos/stv.mp4): its tube through the card's clip, frame for frame, which the launcher plays on the model's
`video` material while the card is focused (A6 Card videos). stv_screens.py draws the frames, stv_layout.py has the timing and card_video.py encodes them.
Run it with the system Python (Pillow, NumPy, SciPy; ffmpeg on the PATH), after tools/made-up-games has made its library:

    python tools/console-models/stv_video.py artifacts/made-up-games godot/themes/console/videos/stv.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stv_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from stv_screens import GLASS, Screens  # noqa: E402

if __name__ == "__main__":
    made_up, out = sys.argv[1:3]
    screens = Screens(made_up)
    encode(out, L.SCREEN_PX, L.FPS, (GLASS.framed(screens.frame(f)) for f in range(L.LENGTH)), "ST-V", crf=26)
