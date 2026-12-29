"""Draws the Macintosh card's video (godot/themes/console/videos/macintosh.mp4): its screen through the `focused` clip, frame for
frame (macintosh_layout.py has the clip's timing; macintosh_screens.py draws the screens). The launcher plays it on the card's
`video` material while the card is focused (docs/ARCHITECTURE.md A6, "Card videos").

It starts and ends on the disk asking with its question mark, which the glass's still also shows: the floppy goes in, the happy
Mac, Welcome to Macintosh. and the game follow, and the question mark is back as the floppy comes out.

Run from the repo root with the system Python (Pillow, and ffmpeg):

    python tools/console-models/macintosh_video.py godot/themes/console/videos/macintosh.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import macintosh_layout as L  # noqa: E402
import macintosh_screens as S  # noqa: E402
from card_video import encode  # noqa: E402


def main():
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (S.frame(f) for f in range(L.LENGTH)), "Macintosh")


if __name__ == "__main__":
    main()
