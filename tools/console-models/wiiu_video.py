"""The console theme's Wii U card's video (godot/themes/console/videos/wiiu.mp4): the GamePad's screen through the card's focused
clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6 Card videos).

wiiu_screens.py draws its frames, by wiiu_layout.py's timing, which wiiu.py's clip keeps too; card_video.py encodes them. Make the
made-up games' library and the paintings first (tools/made-up-games/README.md; paintings.py), then run it from the repo root with
the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/wiiu_video.py artifacts/made-up-games godot/themes/console/videos/wiiu.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wiiu_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from wiiu_screens import Screens  # noqa: E402

if __name__ == "__main__":
    screens = Screens(sys.argv[1])
    encode(sys.argv[2], L.VIDEO_PX, L.FPS, (screens.frame(f) for f in range(L.LENGTH)), "Wii U", crf=24)
