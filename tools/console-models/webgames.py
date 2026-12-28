"""Browser Games' card for the console theme (godot/themes/console/models/systems/webgames.glb): games on web pages have
no hardware, so a browser's window made solid, a game in its page and a pointer in front.

The `focused` clip is what the system does: the pointer clicks the page's play button, and the game leaps out of the
window, over its bars, to be all there is; it hops about a while, as its frog does, then drops back into its page.

A node tree through card.finish(): the window (its frame, the bar with its three buttons, a tab and an address, `</>`
raised on its back), and the game, its play button and the pointer as the moving parts. Simple geometry, no browser's
own design copied; one material, webgames_print.py's atlas (the game's picture, and a swatch for each plain colour). Run
from the repo root:

    python tools/console-models/webgames_print.py artifacts/made-up-games artifacts/webgames
    blender -b --factory-startup --python tools/console-models/webgames.py -- artifacts/webgames godot/themes/console/models/systems/webgames.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amiga import paint, rounded  # noqa: E402
from card import finish, smoothed  # noqa: E402
from clip import HIDDEN, Pose, bump, hop, phase, smooth, wobble  # noqa: E402
from emblems import TILT_PITCH, TILT_YAW, about, disc, lettering, plate  # noqa: E402
from mega_drive_cartridge import join, material  # noqa: E402
from webgames_print import PICTURE, SIZE, swatch  # noqa: E402

FPS = 30
LENGTH = 180

# Millimetres: x across, z up from the window's bottom, -y towards the viewer.
WINDOW = dict(w=320.0, h=226.0, r=14.0, depth=24.0)
BAR = dict(z0=186.0, address_z=198.0)                    # the bar's bottom, and the address's middle
GAME = dict(w=300.0, h=168.75, cz=95.0, front=-19.0, back=-11.0)
PLAY = dict(r=25.0, front=-29.0)
REST = (118.0, -44.0, 52.0)                               # the pointer's tip at rest, over the page's corner

ARROW = [(0.0, 0.0), (0.0, -58.0), (13.0, -46.0), (22.5, -68.0), (33.0, -63.5), (23.5, -42.0), (41.0, -42.0)]


def tinted(obj, m, colour, side=None):
    """All of obj in the swatch `colour`, or its sides (what doesn't face the viewer or away) in `side`."""
    for name, keep in ((colour, lambda n: True), (side, lambda n: abs(n.y) < 0.3)):
        if name:
            x, y = swatch(name)
            paint(obj, m, lambda co, u=x / SIZE[0], v=1 - y / SIZE[1]: (u, v), lambda c, n, kind, keep=keep: keep(n))
    return smoothed(obj, 30.0)


def window(m):
    w, h, d = WINDOW["w"], WINDOW["h"], WINDOW["depth"]
    front, middle = -d / 2, BAR["address_z"] + 5.0
    parts = [tinted(plate("frame", rounded(0.0, h / 2, w, h, WINDOW["r"], 8), front, d / 2, m), m, "frame", "edge")]
    top = rounded(0.0, h / 2, w - 6.0, h - 6.0, WINDOW["r"] - 3.0, 8)
    bar = [p for p in top if p[1] > BAR["z0"]] + [(-(w / 2 - 3.0), BAR["z0"]), (w / 2 - 3.0, BAR["z0"])]
    parts.append(tinted(plate("bar", bar, front - 3.0, front, m), m, "bar"))
    for k, colour in enumerate(("red", "amber", "green")):
        parts.append(tinted(disc(colour, 5.6, front - 7.0, front - 3.0, m, 24, -w / 2 + 20.0 + 17.0 * k, middle), m, colour))
    parts.append(tinted(plate("address", rounded(26.0, middle, 214.0, 19.0, 9.4, 6), front - 6.0, front - 3.0, m), m, "light"))
    for x, width in ((-58.0, 15.0), (-2.0, 78.0), (58.0, 28.0)):          # what's typed in it, as bars
        parts.append(tinted(plate("words", rounded(x, middle, width, 5.4, 2.6, 4), front - 6.8, front - 6.0, m), m, "ink"))
    code, code_w, code_x = lettering("code", "</>", "consolab.ttf", 96.0, 3.0, m)
    code.data.transform(Matrix.Translation((0.0, d / 2 + 1.0, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z")
                        @ Matrix.Translation((-code_x - code_w / 2, 0.0, 78.0)))
    return join(parts + [tinted(code, m, "glyph")], "window")


def game(m):
    w, h, cz = GAME["w"], GAME["h"], GAME["cz"]
    panel = tinted(plate("game", rounded(0.0, cz, w, h, 5.0, 4), GAME["front"], GAME["back"], m), m, "edge")
    share = PICTURE[1] / SIZE[1]
    paint(panel, m, lambda co: ((co.x + w / 2) / w, 1 - share * (0.5 - (co.z - cz) / h)), lambda c, n, kind: n.y < -0.9)
    return panel


def play(m):
    r, y, cz = PLAY["r"], PLAY["front"], GAME["cz"]
    arrow = [(-r * 0.32, cz - r * 0.5), (r * 0.58, cz), (-r * 0.32, cz + r * 0.5)]
    return join([tinted(disc("play", r, y, GAME["front"], m, 48, 0.0, cz), m, "light"),
                 tinted(plate("arrow", arrow, y - 3.0, y, m), m, "play")], "play")


def pointer(m):
    middle = (13.0, -32.0)
    grown = [(middle[0] + (x - middle[0]) * 1.24, middle[1] + (z - middle[1]) * 1.16) for x, z in ARROW]
    return join([tinted(plate("face", ARROW, -5.0, 0.0, m), m, "pointer"),
                 tinted(plate("outline", grown, 0.0, 6.0, m), m, "outline")], "pointer")


def timeline(f):
    there = smooth(phase(f, 4, 32)) * (1 - smooth(phase(f, 150, 176)))
    click = bump(f, 36, 46) if 36 <= f < 46 else 0.0
    gone = smooth(phase(f, 46, 54)) * (1 - smooth(phase(f, 142, 152)))
    out = smooth(phase(f, 50, 68)) * (1 - smooth(phase(f, 128, 146)))
    leap = 0.16 * out + wobble(f, 66, 0.05, 12.0, 7.0) - wobble(f, 146, 0.03, 10.0, 5.0)
    hops = hop(f, 74, 92, 26.0) + hop(f, 92, 110, 26.0) + hop(f, 110, 126, 18.0)
    leaning = 5.0 * (bump(f, 74, 92) - bump(f, 92, 110) + 0.6 * bump(f, 110, 126))
    tip = (0.0 - REST[0], PLAY["front"] - 8.0 - REST[1], GAME["cz"] - REST[2])
    return {
        "game": Pose(y=-62.0 * out, z=10.0 * out + hops, scale=1.0 + leap, roll=leaning,
                     squash=wobble(f, 92, 0.08, 8.0, 3.0) + wobble(f, 110, 0.08, 8.0, 3.0)),
        "play": Pose(y=6.0 * click, scale=HIDDEN + (1 - HIDDEN) * (1 - gone)),
        "pointer": Pose(x=tip[0] * there, y=tip[1] * there + 7.0 * click, z=tip[2] * there,
                        scale=HIDDEN + (1 - HIDDEN) * (1 - gone)),
    }


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    m = material("atlas", "#FFFFFF", 0.45, bpy.data.images.load(os.path.join(images, "webgames_atlas.jpg")))
    centre = (0.0, GAME["front"], GAME["cz"])
    parts = {
        "game": (about(game(m), centre), centre),
        "play": (about(play(m), centre), (0.0, 0.0, 0.0), "game"),
        "pointer": (pointer(m), REST),
    }
    finish("webgames", window(m), parts, timeline, LENGTH, TILT_YAW, TILT_PITCH, out, "Browser Games")


if __name__ == "__main__":
    main()
