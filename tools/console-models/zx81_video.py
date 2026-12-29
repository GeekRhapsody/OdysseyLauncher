"""The ZX81's television picture through its card's `focused` clip, for the console theme's ZX81 model
(tools/console-models/zx81.py): godot/themes/console/videos/zx81.mp4, which the launcher plays on the glass while the card is
focused.

A frame of the video for each of the clip's (zx81_layout.py's timing), drawn by zx81_screens.py: the K cursor, LOAD ""
typed, the tape's bands, a moment of the made-up game, and the K cursor again. Run it with the system Python (Pillow, numpy;
ffmpeg on the PATH):

    python tools/console-models/zx81_video.py <out.mp4>
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zx81_layout as L  # noqa: E402
import zx81_screens as screens  # noqa: E402
from card_video import encode  # noqa: E402


def main(out):
    encode(out, L.SCREEN, L.FPS, (screens.frame(f) for f in range(L.LENGTH)), "ZX81")


if __name__ == "__main__":
    main(sys.argv[1])
