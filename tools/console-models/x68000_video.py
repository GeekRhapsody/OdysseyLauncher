"""Draws the X68000 card's video (godot/themes/console/videos/x68000.mp4): its screen through the `focused` clip, frame for frame
(x68000_layout.py has the clip's timing; x68000_screens.py draws the screens). The launcher plays it on the card's `video` material
while the card is focused (docs/ARCHITECTURE.md A6, "Card videos").

It starts and ends on the game's title, which the glass's still also shows. Make the made-up games' library first
(tools/made-up-games/README.md), then run it from the repo root with the system Python (Pillow, numpy, scipy, and ffmpeg):

    python tools/console-models/x68000_video.py artifacts/made-up-games godot/themes/console/videos/x68000.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x68000_layout as L  # noqa: E402
import x68000_screens as S  # noqa: E402
from card_video import encode  # noqa: E402


def main():
    made_up, out = sys.argv[1], sys.argv[2]
    encode(out, L.SCREEN_PX, L.FPS, (S.frame(f, made_up) for f in range(L.LENGTH)), "X68000", crf=24)


if __name__ == "__main__":
    main()
