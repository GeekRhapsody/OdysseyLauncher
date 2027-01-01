"""The console theme's Desktop Apps card's video (godot/themes/console/videos/desktop.mp4): the laptop's screen through
the card's focused clip, which the launcher plays on the model's `video` material, the glass, starting it again each time
the clip loops (A6 Card videos).

It follows the clip (desktop.py) frame for frame, by the timing in desktop_layout.py: the pointer glides to the game's
shortcut and double-clicks it as the touchpad dips, the window grows out of the shortcut, Odyssey's title waits for the
space bar, the ship flies and shoots as the keys go down, the pointer clicks the window's close button, the window
shrinks back and the pointer returns to its rest, the first frame, so the loop is seamless.

Each frame is the glass as desktop_screens.py draws it, encoded by card_video.py. Run it from the repo root with the
system Python (Pillow, numpy; ffmpeg on the PATH):

    python tools/console-models/desktop_video.py godot/themes/console/videos/desktop.mp4
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desktop_layout as L  # noqa: E402
import desktop_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

GAME = None


def drawn(f):
    """Frame f, in a worker, which makes the game once."""
    global GAME
    GAME = GAME or S.Odyssey()
    return S.frame(f, GAME)


def main():
    with ProcessPoolExecutor(8) as pool:
        encode(sys.argv[1], L.VIDEO_PX, L.FPS, pool.map(drawn, range(L.LENGTH), chunksize=8), "Desktop Apps", crf=24)


if __name__ == "__main__":
    main()
