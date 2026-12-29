"""Draws the VIC-20 card's video (godot/themes/console/videos/vic20.mp4): the television's glass through the `focused`
clip, frame for frame (vic20_layout.py has the clip's timing; vic20_screens.py draws the screens). The launcher plays it on
the card's `video` material while the card is focused (docs/ARCHITECTURE.md A6, "Card videos").

It starts and ends on the start-up screen, which the glass's still also shows: the computer goes off, comes back on with the
cartridge in and shows the game's title, the game is played, and it goes off and on again without it.

Run from the repo root with the system Python (Pillow, and ffmpeg):

    python tools/console-models/vic20_video.py godot/themes/console/videos/vic20.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vic20_layout as L  # noqa: E402
import vic20_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

BLINK = 10                                   # the cursor's frames on, then off
FADE = 3                                     # the picture's frames going as the computer goes off


def blinking(f):
    return S.glass(S.boot(cursor=f // BLINK % 2 == 0))


def going(f, off, last):
    """The last picture fading for FADE frames, then the empty glass."""
    return S.glass(last, max(0.0, 0.5 - 0.2 * (f - off))) if f < off + FADE else S.glass(None)


def frame(f):
    if f < L.POWER_OFF:
        return blinking(f)
    if f < L.POWER_ON:
        return going(f, L.POWER_OFF, S.boot())
    if f < L.TITLE:                          # on again: a black picture before the title
        return S.glass((S.picture(S.BLACK), S.BLACK))
    if f < L.GAME:
        return S.glass(S.title(f - L.TITLE))
    if f < L.POWER_OFF_2:
        return S.glass(S.game(f))
    if f < L.POWER_ON_2:
        return going(f, L.POWER_OFF_2, S.game(L.POWER_OFF_2))
    if f < L.BANNER:
        return S.glass((S.picture(S.WHITE), S.CYAN))
    return S.glass(S.boot())


def main():
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (frame(f) for f in range(L.LENGTH)), "VIC-20")


if __name__ == "__main__":
    main()
