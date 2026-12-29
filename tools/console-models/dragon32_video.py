"""The Dragon 32 and Tano Dragon cards' videos (godot/themes/console/videos/dragon32.mp4 and tanodragon.mp4): the television's
glass through the cards' `focused` clip, which the launcher plays on each model's `video` material while its card is focused (A6
Card videos). They follow the clip frame for frame (dragon32_layout.py's timing): BASIC's prompt, its cursor flashing; dark, as
the computer is switched off before the cartridge goes in; the game's title and its play; dark again while the cartridge comes
out; and the prompt. dragon32_screens.py draws them. Make the made-up games' library first (tools/made-up-games/README.md), then
run it with the system Python (Pillow, numpy, scipy; ffmpeg on the PATH):

    python tools/console-models/dragon32_video.py dragon32 artifacts/made-up-games godot/themes/console/videos/dragon32.mp4

and the same with tanodragon.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dragon32_layout as L  # noqa: E402
from card_video import encode  # noqa: E402
from dragon32_screens import Screens  # noqa: E402


def main(kind, made_up_dir, out):
    screens = Screens(kind, made_up_dir)
    encode(out, L.SCREEN_PX, L.FPS, (screens.frame(f) for f in range(L.LENGTH)), L.KINDS[kind]["label"])


if __name__ == "__main__":
    main(*sys.argv[1:4])
