"""The ZX Spectrum Next card's video (godot/themes/console/videos/zxnext.mp4): the panel's picture through the card's `focused` clip,
which the launcher plays on the model's `video` material while its card is focused (A6 Card videos). It follows the clip frame for frame
(zxnext_layout.py's timing): the menu, the Browser, the game's title and its play, then the menu again after RESET.
zxnext_screens.py draws it. Run it with the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/zxnext_video.py artifacts/made-up-games godot/themes/console/videos/zxnext.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zxnext_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from zxnext_screens import Game, screen  # noqa: E402

if __name__ == "__main__":
    GAME = Game(sys.argv[1])
    encode(sys.argv[2], L.SCREEN_PX, L.FPS, (screen(GAME, f) for f in range(L.LENGTH)), "ZX Spectrum Next", crf=24)
