"""The PAL Dreamcast jewel case's band, its measurements for dreamcast_jewel_case_print.py (which draws it for
memory-card's dreamcast_jewel_case template). The case's own measurements and colours are in
godot/src/Tools/JewelCaseBuilder.cs (Cases).

PAL Dreamcast games came in a jewel case of a CD case's face, 142 x 125 mm, but nearly twice as deep, with an opaque
blue tray whose hinge band runs down the front's left, "Dreamcast" moulded into a rounded panel on it (read from the
bottom up), the booklet under the clear lid to its right. Its references: photographs of PAL cases on The Dreamcast
Junkyard (one empty, showing the tray and the band; two closed, straight on), for the band, its panel and lettering; and
the owner's reference pictures (a photograph of a closed case straight on, a studio render of one at three-quarters),
for the colours. All in millimetres.
"""

# The tray's hinge band, between the clear wall at the case's left edge and the lid's edge, and between the lid's hinge
# knuckles at its ends: from the case's left edge, and from its bottom (the case is 125 high).
BAND_LEFT, BAND_RIGHT = 1.2, 13.5
BAND_BOTTOM, BAND_TOP = 1.5, 125.0 - 1.5

# The panel moulded into the band and its lettering, in the band's own millimetres from its top-left corner: the
# panel's middle (across, and down from the band's top), its width, its length and its corners' radius; the lettering's
# length (Dreamcast and its trademark sign) and font.
PANEL_X, PANEL_Y = 6.15, 58.6
PANEL_W, PANEL_L, PANEL_R = 9.0, 38.0, 2.0
LETTERING = 28.5
FONT = "segoeui.ttf"

# The colours (sRGB): the tray's strong blue, the moulded panel and the lettering. JewelCaseBuilder's spec has the same
# blue for the tray.
COLOURS = {
    "band": "#1B417A",
    "panel": "#193D73",
    "ink": "#0D1726",
}

# The picture's size: 1024 pixels down the band, and across it as many as its proportions give (103).
BAND_HEIGHT = 1024
BAND_PIXELS = round((BAND_RIGHT - BAND_LEFT) / (BAND_TOP - BAND_BOTTOM) * BAND_HEIGHT)
