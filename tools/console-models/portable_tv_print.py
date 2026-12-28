"""The front of the portable television seven of the console theme's cards share (portable_tv.py), drawn where
portable_tv_layout.py puts it in a card's `print` texture. Run by the cards' own print scripts, with the system Python
(Pillow).
"""

import portable_tv_layout as L
from retro_pc_print import rgb
from windows_pc_print import Region


def tv_front():
    """The television's front, seen from in front: the black bezel, the badge under the screen, the speaker's slots
    and the controls' legends."""
    tv = L.TV
    w, h = tv["width"], tv["height"]
    reg = Region(L.PRINT_REGIONS["tv"], w, h, rgb(L.COLOURS["bezel"]))

    def at(x, z):
        return x + w / 2, h - z
    s = tv["screen"]
    reg.text("ODYSSEY", "arialbd.ttf", 9.0, *at(s["x"], s["z"] - s["opening"][1] / 2 - 14.0), (200, 204, 210))
    reg.text("COLOUR TELEVISION", "arial.ttf", 3.6, *at(s["x"], s["z"] - s["opening"][1] / 2 - 24.0), (150, 154, 160))
    x0, x1 = tv["controls"]["x"]
    for k in range(9):                                            # the speaker's slots, top right
        z = h - 32.0 - k * 4.6
        reg.rect_(*at(x0 + 4.0, z), *at(x1 - 4.0, z - 2.2), (6, 6, 8), r=1.0)
    for k, (bx, bz) in enumerate(tv["buttons"]):
        reg.text(str(k + 1), "arialbd.ttf", 3.6, *at(bx - tv["button"][0] / 2 - 2.6, bz), (200, 204, 210), anchor="rm")
    reg.text("CHANNEL", "arialbd.ttf", 3.0, *at((x0 + x1) / 2, tv["buttons"][0][1] + 14.0), (150, 154, 160))
    reg.text("VOLUME", "arialbd.ttf", 3.0, *at((x0 + x1) / 2, tv["knob"]["z"] + tv["knob"]["r"] + 5.0), (150, 154, 160))
    reg.text("POWER", "arialbd.ttf", 3.0, *at(tv["power"]["x"] - 6.0, tv["power"]["z"] + 9.0), (150, 154, 160))
    reg.circle(*at(tv["power"]["x"] + 12.0, tv["power"]["z"] + 9.0), 1.6, (255, 40, 30))
    return reg
