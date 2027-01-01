"""Draws the CPS-3's video (godot/themes/console/videos/cps3.mp4): its tube through the card's clip, frame for frame, which the launcher plays on the
model's `video` material while the card is focused (A6 Card videos). cps3_screens.py draws the frames, cps3_layout.py has the timing and card_video.py
encodes them. Run it with the system Python (Pillow, NumPy, SciPy; ffmpeg on the PATH), after tools/made-up-games has made its library and
paintings.py the cps3_petal_* paintings:

    python tools/console-models/cps3_video.py artifacts/made-up-games artifacts/console-paintings godot/themes/console/videos/cps3.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cps3_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from cps3_screens import GLASS, Screens  # noqa: E402

if __name__ == "__main__":
    made_up, paintings, out = sys.argv[1:4]
    screens = Screens(made_up, paintings)
    encode(out, L.SCREEN_PX, L.FPS, (GLASS.framed(screens.frame(f)) for f in range(L.LENGTH)), "CPS-3", crf=26)
