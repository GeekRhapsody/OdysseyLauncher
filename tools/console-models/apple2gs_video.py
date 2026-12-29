"""Draws the Apple IIGS card's video (godot/themes/console/videos/apple2gs.mp4): its monitor through the `focused` clip, frame for
frame (apple2gs_layout.py has the clip's timing; apple2gs_screens.py draws the screens). The launcher plays it on the card's
`video` material while the card is focused (docs/ARCHITECTURE.md A6, "Card videos").

It starts and ends on Check startup device!, which the glass's still also shows, its apple sliding on from the last frame to the
first.

Run from the repo root with the system Python (Pillow, and ffmpeg):

    python tools/console-models/apple2gs_video.py godot/themes/console/videos/apple2gs.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apple2gs_layout as L  # noqa: E402
import apple2gs_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

if __name__ == "__main__":
    encode(sys.argv[1], L.GLASS_PX, L.FPS, (S.frame(f) for f in range(L.LENGTH)), "Apple IIGS")
