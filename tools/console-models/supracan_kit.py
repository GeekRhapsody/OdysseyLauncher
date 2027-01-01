"""What the Super A'Can's console (supracan.py) and its controller (supracan_pad.py) are both built with: their atlas, printed and plain faces, flat
sheets and raised controls. Blender's Python.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import supracan_layout as L  # noqa: E402
from amiga import paint  # noqa: E402
from card import Atlas, coloured  # noqa: E402
from fds_kit import inset  # noqa: E402
from nes_kit import CutSheet, quads  # noqa: E402
from relief import inside, strip  # noqa: E402

ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def flat(faces, mat, tone):
    return tint(quads("flat", faces, mat), mat, tone)


def printed(obj, mat, name, place=lambda co: (co.x, co.y), faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def walled(obj, mat):
    """Walls that take the print's line where the case's two halves meet, by their height."""
    return printed(obj, mat, "wall", lambda co: (2.0, co.z))


def sheet(outline, holes, mat, height, lines=(), step=0.0, clear=0.5):
    """A sheet over an outline with holes in it, height(x, y) high. lines: more edges, where it bends or its baked shade should stay; step: how
    far apart to put points between them."""
    piece = CutSheet()
    keep = lambda u, v: inside(outline, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    piece.cut([(outline, True)] + [(h, True) for h in holes] + [(line, False) for line in lines], height)
    if step:
        piece.fill(keep, height, step, clear=clear)
    return piece.build("sheet", keep, mat)


def raised(outline, foot, height, soft, mat, step=0.0, lines=()):
    """A control standing on z = foot, its top height(x, y) high and its edge rounded by soft: its sides and its top."""
    inner, mid = inset(outline, soft), inset(outline, soft * 0.3)
    rows = [[(x, y, foot) for x, y in outline], [(x, y, height(x, y) - soft) for x, y in outline], [(x, y, height(x, y) - soft * 0.3) for x, y in mid],
            [(x, y, height(x, y)) for x, y in inner]]
    return [strip("sides", rows, mat, closed=True), sheet(inner, [], mat, height, lines=lines, step=step)]


def hole(outline, top, floor, mat):
    """A hole's walls, from top(x, y) down to z = floor."""
    return strip("hole", [[(x, y, floor) for x, y in reversed(outline)], [(x, y, top(x, y)) for x, y in reversed(outline)]], mat, closed=True)
