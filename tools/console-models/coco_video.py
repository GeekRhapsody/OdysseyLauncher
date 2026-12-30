"""The TRS-80 Color Computer card's video (godot/themes/console/videos/coco.mp4): the television's glass through the card's `focused`
clip, which the launcher plays on the model's `video` material while its card is focused (A6 Card videos). It follows the clip frame for
frame (coco_layout.py's timing): BASIC's message; dark, as the computer is switched off before the Program Pak goes in; the game's title
and its play; dark again while the Pak comes out; and the message. coco_screens.py draws it. Run it with the system Python (Pillow,
numpy; ffmpeg on the PATH):

    python tools/console-models/coco_video.py godot/themes/console/videos/coco.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coco_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from coco_screens import screen  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (screen(f) for f in range(L.LENGTH)), "Color Computer")
