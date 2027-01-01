"""Draws a NAOMI card's video (godot/themes/console/videos/naomi.mp4, naomi2.mp4, naomigd.mp4): its tube through the card's clip, frame for
frame, which the launcher plays on the model's `video` material while the card is focused (A6 Card videos). naomi_screens.py draws the frames,
naomi_layout.py has the timing and card_video.py encodes them. The three differ in the board's start-up only. Run it with the system Python
(Pillow; ffmpeg on the PATH), after naomi_game.py has rendered the play and tools/made-up-games has made its library:

    python tools/console-models/naomi_video.py naomi artifacts/made-up-games artifacts/naomi/play godot/themes/console/videos/naomi.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naomi_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from naomi_screens import GLASS, Screens  # noqa: E402

if __name__ == "__main__":
    kind, made_up, play, out = sys.argv[1:5]
    screens = Screens(kind, made_up, play)
    encode(out, L.SCREEN_PX, L.FPS, (GLASS.framed(screens.frame(f)) for f in range(L.LENGTH)), L.KINDS[kind], crf=26)
