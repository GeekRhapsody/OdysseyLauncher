"""The portable television seven of the console theme's cards stand in front of (dragon32.py, electron.py, oric.py,
plus4.py, vic20.py, zx81.py and zxnext.py). Blender's Python.

A made-up 1980s portable (portable_tv_layout.py has its measurements): a silver case with its tube's housing tapering
behind, the black front sunk into it, the screen's opening sloping in to the curved glass, the channel buttons, the
volume knob and the power button standing out of the control strip, and a carrying handle on top. Its front is printed
from the card's atlas, where portable_tv_print.py's tv_front() draws it. It was the ZX Spectrum's until 2026-12-28.
"""

import math

from mathutils import Matrix

import portable_tv_layout as L
from amiga import curved, paint, rounded, solid
from mega_drive_cartridge import bevel, boolean, box


def atlas_uv(region, w, h):
    """A face drawn w x h into region: (a, b) across it (a to the right, b down from its top) to UVs."""
    rx, ry, rw, rh = region
    return lambda a, b: ((rx + a / w * rw) / L.ATLAS, 1 - (ry + b / h * rh) / L.ATLAS)


def swatch(where):
    x, y = where
    return lambda co: (x / L.ATLAS, 1 - y / L.ATLAS)


def television(m, glass_material, glass_uv):
    """The television, its front's middle at the origin, facing -y: its case and housing, the black front with the
    screen's opening, the glass (glass_uv across it), the controls and the handle."""
    T = L.TV
    w, h, d = T["width"], T["height"], T["depth"]
    b, s = T["bezel"], T["screen"]
    case = box("tv", -w / 2, w / 2, 0.0, d * 0.62, 0.0, h, m["tv"])
    bevel(case, 8.0, segments=3)
    boolean(case, box("bezel", b["x"][0], b["x"][1], -5.0, b["depth"], b["z"][0], b["z"][1], m["tv"]))
    outer, inner = rounded(s["x"], s["z"], *s["opening"]), rounded(s["x"], s["z"], *s["inner"])
    boolean(case, solid("opening", [[(x, y, z) for x, z in outline] for outline, y in
                                    ((outer, -10.0), (outer, b["depth"] - 0.01), (inner, s["depth"]),
                                     (inner, s["depth"] + 1.0))], m["dark"]))
    front = atlas_uv(L.PRINT_REGIONS["tv"], w, h)
    paint(case, m["print"], lambda co: front(co.x + w / 2, h - co.z),
          lambda c, n, name: name == "tv" and n.y < -0.9 and abs(c.y - b["depth"]) < 0.3)
    paint(case, m["dark"], swatch(L.PRINT_SWATCHES["black"]),
          lambda c, n, name: name == "tv" and abs(n.y) < 0.5 and 0.2 < c.y < b["depth"] - 0.1
          and b["x"][0] - 0.5 < c.x < b["x"][1] + 0.5 and b["z"][0] - 0.5 < c.z < b["z"][1] + 0.5)

    # The tube's housing, tapering behind the case.
    housing = solid("housing", [[(x, y, z) for x, z in rounded(0.0, h * 0.5, hw, hh, r, 4)]
                                for y, hw, hh, r in ((d * 0.6, w - 26.0, h - 26.0, 18.0), (d, w * 0.62, h * 0.6, 24.0))],
                    m["tv"])
    bevel(housing, 4.0, segments=2, angle=50)

    parts = [case, housing]
    gw, gh = T["glass"]["size"]
    glass = curved("glass", gw, gh, T["glass"]["bulge"], glass_uv, glass_material)
    glass.data.transform(Matrix.Translation((s["x"], s["depth"], s["z"])))
    parts.append(glass)

    # The controls standing out of the black front: the channel buttons, the volume knob, the power button.
    bw, bh, out = T["button"]
    for bx, bz in T["buttons"]:
        button = box("button", bx - bw / 2, bx + bw / 2, b["depth"] - out, b["depth"] + 0.5, bz - bh / 2, bz + bh / 2,
                     m["tv"])
        bevel(button, 0.8, segments=1)
        parts.append(button)
    k = T["knob"]
    ring = [(k["x"] + k["r"] * math.cos(2 * math.pi * i / 24), k["z"] + k["r"] * math.sin(2 * math.pi * i / 24))
            for i in range(24)]
    knob = solid("knob", [[(x, y, z) for x, z in ring] for y in (b["depth"] + 0.5, b["depth"] - k["out"])], m["dark"])
    bevel(knob, 1.0, segments=2)
    parts.append(knob)
    p = T["power"]
    pw, ph, pout = p["size"]
    power = box("power", p["x"] - pw / 2, p["x"] + pw / 2, b["depth"] - pout, b["depth"] + 0.5, p["z"] - ph / 2,
                p["z"] + ph / 2, m["tv"])
    bevel(power, 1.0, segments=1)
    parts.append(power)

    # The handle: a bar across the top on two posts.
    hd = T["handle"]
    y0, y1 = hd["y"]
    for side in (-1, 1):
        post = box("post", side * hd["x"] - 5.0, side * hd["x"] + 5.0, y0 + 28.0, y0 + 42.0, h - 3.0,
                   h + hd["height"], m["tv"])
        bevel(post, 1.5, segments=1)
        parts.append(post)
    bar = box("bar", -hd["x"] - 6.0, hd["x"] + 6.0, y0 + 26.0, y0 + 44.0, h + hd["height"] - hd["thickness"],
              h + hd["height"], m["tv"])
    bevel(bar, 2.5, segments=2)
    parts.append(bar)

    at = Matrix.Translation((T["at"][0], T["at"][1], 0.0))
    for obj in parts:
        obj.data.transform(at)
    return parts
