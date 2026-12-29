"""Draws the TI-99/4A card's video (godot/themes/console/videos/ti99.mp4): the monitor's glass through the `focused` clip,
frame for frame (ti99_layout.py has the clip's timing; ti99_screens.py draws the screens). The launcher plays it on the
card's `video` material while the card is focused (docs/ARCHITECTURE.md A6, "Card videos").

It starts and ends on the title screen, which the glass's still also shows: the computer goes off, comes back on with the
module in, a key brings up the list, 2 starts the game, and it goes off and on again without it.

Run from the repo root with the system Python (Pillow, and ffmpeg):

    python tools/console-models/ti99_video.py godot/themes/console/videos/ti99.mp4
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ti99_layout as L  # noqa: E402
import ti99_screens as S  # noqa: E402
from card_video import encode  # noqa: E402

FADE = 3                                     # the picture's frames going as the computer goes off


def going(f, off, last):
    """The last picture fading for FADE frames, then the empty glass."""
    return S.glass(last, max(0.0, 0.5 - 0.2 * (f - off))) if f < off + FADE else S.glass(None)


def frame(f):
    if f < L.POWER_OFF or f >= L.BANNER:
        return S.glass(S.title())
    if f < L.POWER_ON:
        return going(f, L.POWER_OFF, S.title())
    if f < L.TITLE:                          # on again: a black picture before the title
        return S.glass((S.picture(S.BLACK), S.BLACK))
    if f < L.MENU:
        return S.glass(S.title())
    if f < L.GAME:
        return S.glass(S.menu())
    if f < L.POWER_OFF_2:
        return S.glass(S.game(f))
    if f < L.POWER_ON_2:
        return going(f, L.POWER_OFF_2, S.game(L.POWER_OFF_2))
    return S.glass((S.picture(S.BLACK), S.BLACK))


def main():
    encode(sys.argv[1], L.SCREEN_PX, L.FPS, (frame(f) for f in range(L.LENGTH)), "TI-99/4A")


if __name__ == "__main__":
    main()
