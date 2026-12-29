"""The Acorn Electron card's video (godot/themes/console/videos/electron.mp4): the television's glass through the card's
`focused` clip, which the launcher plays on the model's `video` material while the card is focused (A6 Card videos). It
follows the clip frame for frame (electron_layout.py's timing): BASIC's prompt, its cursor blinking, while the cartridge
goes in; black, then the machine's name alone after Control and Break; the game's title and its play, which goes on when the
cartridge comes out, as the machine loaded it into its memory; Break, and the prompt again. electron_screens.py draws it. Run
with the system Python (Pillow; ffmpeg on the PATH):

    python tools/console-models/electron_video.py godot/themes/console/videos/electron.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import electron_layout as L  # noqa: E402
import electron_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

BLINK = 10                                   # the cursor's frames on, then off


def frame(f):
    if f < L.RESET + 4 or f >= L.PROMPT:     # the cursor on as the clip starts again
        return S.prompt(cursor=(f - (L.PROMPT if f >= L.PROMPT else 0)) // BLINK % 2 == 0)
    if f < L.BANNER or L.RESET_2 + 4 <= f:
        return S.picture()
    if f < L.TITLE:
        return S.prompt(language=False)
    return S.title(f - L.TITLE) if f < L.GAME else S.game(f)


def main():
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (S.glass(frame(f)) for f in range(L.LENGTH)), "Electron")


if __name__ == "__main__":
    main()
