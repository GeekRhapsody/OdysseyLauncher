"""The made-up games and the paintings the cards' print scripts and screens draw from: a game of tools/made-up-games's library (made up: no real
game's art), one of paintings.py's pictures (artifacts/console-paintings), and a title lettered in a font. Plain Pillow, run with the system Python;
make the library first (tools/made-up-games/README.md).
"""

import sys
import tomllib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PAINTINGS = HERE.parents[1] / "artifacts" / "console-paintings"   # paintings.py's
sys.path.insert(0, str(HERE))
from retro_pc_print import rgb  # noqa: E402
from windows_pc_print import FONTS  # noqa: E402


def font(name, size):
    return ImageFont.truetype(FONTS + name, max(1, round(size)))


def painting(name):
    """One of paintings.py's pictures."""
    return Image.open(PAINTINGS / f"{name}.png")


class Game:
    """A made-up game: its release (from games.toml), logo, key art, screenshot, and its painting for a second frame.
    An arcade game, or a console's for a console arcade system."""

    def __init__(self, stem, made_up, system="arcade"):
        sys.path.insert(0, str(HERE.parent / "made-up-games"))
        import make_games
        import screens
        self.screens = screens
        with open(HERE.parent / "made-up-games" / "games.toml", "rb") as f:
            releases = make_games.releases(tomllib.load(f)["games"])
        self.release = next(r for r in releases if r["system"] == system and Path(r["file"]).stem == stem)
        self.system = system
        media = Path(made_up) / "library" / "media" / system
        self.logo = Image.open(media / "logos" / f"{stem}.png").convert("RGBA")
        self.shot = Image.open(media / "screenshots" / f"{stem}.png").convert("RGB")
        paintings = Path(made_up) / "paintings" / self.release["concept"]
        self.painting = paintings / f"screen-{self.release['look']}.png"
        keyart = paintings / "keyart.png"           # an arcade game has no box, so its painting stands in
        self.keyart = Image.open(keyart if keyart.exists() else self.painting).convert("RGB")
        self.title = self.release["title"]
        self.year = self.release["released"][:4]
        self.publisher = self.release["publisher"]
        self.look = self.release["look"]

    def frame(self, pan):
        """A frame of play: the playfield panned by pan (a fraction of the painting's slack), the HUD the same; a
        fixed-screen 8-bit game's 1UP flashes instead."""
        if self.look.startswith("arcade8"):
            img = self.shot.copy()
            w, h = img.size
            ImageDraw.Draw(img).rectangle([0, 0, w * 0.2, h * 0.035], fill=(0, 0, 0))   # 1UP, off
            return img
        fx, fy = self.release.get("crop", {}).get("screen", (0.5, 0.5))
        vertical = self.look.endswith("_v") or self.look == "arcade_hd"
        crop = [fx, min(1.0, max(0.0, fy + pan))] if vertical else [min(1.0, max(0.0, fx + pan)), fy]
        return self.screens.screenshot(dict(self.release, crop={"screen": crop}), Image.open(self.painting),
                                       self.system, self.look)


def lettered(text, name, size, fill, edge):
    """A title lettered in a font, filled and outlined, on a clear ground, cropped to it."""
    f = font(name, size)
    stroke = max(2, round(size * 0.07))
    box = f.getbbox(text, stroke_width=stroke)
    img = Image.new("RGBA", (box[2] - box[0] + 8, box[3] - box[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((4 - box[0], 4 - box[1]), text, font=f, fill=rgb(fill), stroke_width=stroke,
                             stroke_fill=rgb(edge))
    return img
