"""How a console with two screens shares one video between them (clamshell.py lays it over the two panes; the console's screens
script draws it): the launcher plays one video on a card's `video` material (docs/ARCHITECTURE.md A6, "Card videos"), whatever
faces wear it, so both screens go in one picture, the upper above the lower. Plain Python: Blender's Python imports it too.
"""


def stacked(upper, lower, scale=2, gap=16):
    """The video's size and each screen's place in it, (x, y, width, height), for two screens of (width, height) pixels, each
    pixel scale of the video's; gap: the rows between them, so neither shows at the other's edge."""
    (uw, uh), (lw, lh) = ((w * scale, h * scale) for w, h in (upper, lower))
    wide = max(uw, lw)
    return (wide, uh + gap + lh), ((wide - uw) // 2, 0, uw, uh), ((wide - lw) // 2, uh + gap, lw, lh)
