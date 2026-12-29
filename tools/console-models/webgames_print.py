"""Browser Games' atlas for webgames.py: the game in the browser's window, Bolt & Bramble, a platformer
of tools/made-up-games's (made up: no real game's art), from its painting, and under it a row of swatches, a plain colour
each. The card's script reads the sizes and the swatches' places from here. Run with the system Python (Pillow), from the
repo root:

    python tools/console-models/webgames_print.py artifacts/made-up-games artifacts/webgames
"""

import glob
import os
import sys

SIZE = (1024, 640)
PICTURE = (1024, 576)
SWATCH = 64
COLOURS = dict(frame="#2E3440", bar="#434C5E", edge="#1E222B", light="#ECEFF4", ink="#5E6779", red="#FF5F57",
               amber="#FEBC2E", green="#28C840", play="#FF7A1A", pointer="#FFFFFF", outline="#14161B", glyph="#88C0D0")


def swatch(name):
    """The middle of a colour's swatch, in pixels."""
    return (list(COLOURS).index(name) + 0.5) * SWATCH, PICTURE[1] + SWATCH / 2


def main():
    from PIL import Image, ImageDraw, ImageOps          # Blender's Python, which imports the layout, has no Pillow
    made_up, out = sys.argv[1], sys.argv[2]
    painting = glob.glob(os.path.join(made_up, "paintings", "bolt-and-bramble", "screen-*.png"))[0]
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", SIZE)
    atlas.paste(ImageOps.fit(Image.open(painting).convert("RGB"), PICTURE, Image.LANCZOS, centering=(0.5, 0.5)))
    draw = ImageDraw.Draw(atlas)
    for k, colour in enumerate(COLOURS.values()):
        draw.rectangle([k * SWATCH, PICTURE[1], (k + 1) * SWATCH - 1, SIZE[1]], fill=colour)
    atlas.save(os.path.join(out, "webgames_atlas.jpg"), quality=90, subsampling=0)


if __name__ == "__main__":
    main()
