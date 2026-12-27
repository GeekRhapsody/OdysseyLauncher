"""The console theme's Nintendo DS card's video (godot/themes/console/videos/nds.mp4): both screens through the card's focused clip, the
upper's picture above the lower's, which the launcher plays on the model's `video` material, starting it again each time the clip loops
(A6 Card videos).

ds_lite_screens.py draws its frames, by ds_lite_layout.py's timing, which ds_lite.py's clip keeps too; card_video.py encodes them. Make the
made-up games' library and the paintings first (tools/made-up-games/README.md; paintings.py), then run it from the repo root with the
system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/ds_lite_video.py artifacts/made-up-games godot/themes/console/videos/nds.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ds_lite_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from ds_lite_screens import Screens  # noqa: E402

if __name__ == "__main__":
    screens = Screens(sys.argv[1])
    encode(sys.argv[2], L.VIDEO[0], L.FPS, (screens.frame(f) for f in range(L.LENGTH)), "Nintendo DS")
