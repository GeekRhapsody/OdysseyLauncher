"""The PAL Dreamcast jewel case's band, for memory-card's dreamcast_jewel_case template (godot/src/Tools/JewelCaseBuilder.cs,
which puts it in the case's texture beside its colours).

Draws the tray's hinge band as the front shows it, as dreamcast_jewel_case_layout.py places it: the tray's blue, the
panel moulded into it with its light rim, and Dreamcast in the panel, read from the bottom up, set in Segoe UI, which is
close to the case's lettering. Run it with the system Python (Pillow) when the band changes, then generate the models:

    python tools/console-models/dreamcast_jewel_case_print.py tools/console-models

It writes dreamcast_jewel_case_band.png there, which is committed: the models' generator reads it.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dreamcast_jewel_case_layout as L  # noqa: E402
from retro_pc_print import rgb, shade  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402

SS = 4                  # drawn this many times larger, then resampled: the lettering is small
TRADEMARK = 0.5         # the trademark sign's size, as a fraction of the lettering's; it stands at the capitals' top


def lettering(size, ink):
    """Dreamcast and a small trademark sign after it, on one transparent line, at a font size in pixels."""
    font = ImageFont.truetype(FONTS + L.FONT, size)
    small = ImageFont.truetype(FONTS + L.FONT, round(size * TRADEMARK))
    word = font.getbbox("Dreamcast")
    mark = small.getbbox("™")
    cap_top = font.getbbox("D")[1]
    gap = round(size * 0.04)
    line = Image.new("RGBA", (word[2] - word[0] + gap + mark[2] - mark[0], word[3] - cap_top), (0, 0, 0, 0))
    d = ImageDraw.Draw(line)
    d.text((-word[0], -cap_top), "Dreamcast", font=font, fill=ink)
    d.text((word[2] - word[0] + gap - mark[0], -mark[1]), "™", font=small, fill=ink)
    return line


def band():
    """The band's pocket floor, as the front shows it, at its size in the atlas."""
    w_mm, h_mm = L.BAND_RIGHT - L.BAND_LEFT, L.BAND_TOP - L.BAND_BOTTOM
    w, h = L.BAND_PIXELS * SS, L.BAND_HEIGHT * SS
    sx, sy = w / w_mm, h / h_mm
    blue = rgb(L.COLOURS["band"])
    image = Image.new("RGBA", (w, h), blue + (255,))
    d = ImageDraw.Draw(image)

    # The panel: a little darker than the band, with a light rim where its moulded edge catches the light.
    x0, x1 = (L.PANEL_X - L.PANEL_W / 2) * sx, (L.PANEL_X + L.PANEL_W / 2) * sx
    y0, y1 = (L.PANEL_Y - L.PANEL_L / 2) * sy, (L.PANEL_Y + L.PANEL_L / 2) * sy
    d.rounded_rectangle([x0, y0, x1, y1], radius=L.PANEL_R * sx, fill=rgb(L.COLOURS["panel"]) + (255,),
                        outline=shade(blue, 0.18) + (255,), width=round(0.3 * sx))

    # The lettering, set along the band at its length and turned to read from the bottom up, in the middle of the panel.
    ink = rgb(L.COLOURS["ink"]) + (255,)
    trial = 100
    size = round(trial * L.LETTERING * sy / lettering(trial, ink).width)
    line = lettering(size, ink).rotate(90, expand=True)
    image.alpha_composite(line, (round((x0 + x1 - line.width) / 2), round((y0 + y1 - line.height) / 2)))
    return image.convert("RGB").resize((L.BAND_PIXELS, L.BAND_HEIGHT), Image.LANCZOS)


def main(out):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "dreamcast_jewel_case_band.png")
    band().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
