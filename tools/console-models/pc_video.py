"""Draws the IBM PC card's video (godot/themes/console/videos/pc.mp4): its screen through the `focused` clip, frame for frame
(pc_layout.py has the clip's timing; pc_screens.py draws the screens). The launcher plays it on the card's `video` material while the
card is focused (docs/ARCHITECTURE.md A6, "Card videos").

It starts and ends on DOS's prompt under a disk's directory, which the glass's still also shows. Run it from the repo root with the
system Python (Pillow, numpy, and ffmpeg):

    python tools/console-models/pc_video.py godot/themes/console/videos/pc.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pc_layout as L  # noqa: E402
import pc_screens as S  # noqa: E402
from card_video import encode  # noqa: E402


def main():
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (S.frame(f) for f in range(L.LENGTH)), "IBM PC")


if __name__ == "__main__":
    main()
