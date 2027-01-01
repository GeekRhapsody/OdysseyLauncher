"""Draws the FM Towns card's video (godot/themes/console/videos/fmtowns.mp4): its screen through the `focused` clip, frame for frame
(fmtowns_layout.py has the clip's timing; fmtowns_screens.py draws the screens). The launcher plays it on the card's `video`
material while the card is focused (docs/ARCHITECTURE.md A6, "Card videos").

It starts and ends on the game, which the glass's still also shows. Make the made-up games' library first
(tools/made-up-games/README.md), then run it from the repo root with the system Python (Pillow, numpy, scipy, and ffmpeg):

    python tools/console-models/fmtowns_video.py artifacts/made-up-games godot/themes/console/videos/fmtowns.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fmtowns_layout as L  # noqa: E402
import fmtowns_screens as S  # noqa: E402
from card_video import encode  # noqa: E402


def main():
    made_up, out = sys.argv[1], sys.argv[2]
    encode(out, L.SCREEN_PX, L.FPS, (S.frame(f, made_up) for f in range(L.LENGTH)), "FM Towns", crf=24)


if __name__ == "__main__":
    main()
