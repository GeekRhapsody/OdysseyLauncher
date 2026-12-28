"""The console theme's BBC Micro card's video (godot/themes/console/videos/bbcmicro.mp4): the Cub's glass through the card's
focused clip, which the launcher plays on the model's `video` material, starting it again each time the clip loops (A6 Card
videos).

It follows the clip (bbcmicro.py) frame for frame, by the timing in bbcmicro_layout.py: the banner; Break with Shift held, the
banner again and the disc's CHAIN"ODYSSEY" at the prompt; the title arriving a row at a time in Mode 7; the space bar, and the
game in Mode 2; Break with Control held, and the banner, which is the first frame.

Run it from the repo root with the system Python (numpy, Pillow; ffmpeg on the PATH):

    python tools/console-models/bbcmicro_video.py godot/themes/console/videos/bbcmicro.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bbcmicro_layout as L  # noqa: E402
import bbcmicro_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.VIDEO_PX, L.FPS, (S.glass_image(S.picture(f)) for f in range(L.LENGTH)), "BBC Micro")
