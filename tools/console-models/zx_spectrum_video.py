"""The ZX Spectrum's television picture through its card's `focused` clip, for the console theme's ZX Spectrum model
(tools/console-models/zx_spectrum.py): godot/themes/console/videos/zxspectrum.mp4, which the launcher plays on the
glass while the card is focused.

A frame of the video for each of the clip's (zx_spectrum_layout.py's timing), drawn by zx_spectrum_screens.py: the
copyright message, LOAD "" typed, the tape's stripes, the loading screen coming in, a moment of the made-up game, and the
start-up screen again. Run it with the system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/zx_spectrum_video.py artifacts/made-up-games <out.mp4>
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zx_spectrum_layout as L  # noqa: E402
import zx_spectrum_screens as screens  # noqa: E402
from card_video import encode  # noqa: E402


def main(made_up_dir, out):
    show = screens.Screens(made_up_dir)
    encode(out, L.SCREEN, L.FPS, (show.frame(f) for f in range(L.LENGTH)), "ZX Spectrum")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
