"""What the consoles that open on a hinge are built with (ds_lite.py, n3ds.py, gameandwatch.py): the hinge's barrel and caps, what lies round the barrel (its
lights, the microphone), the upper half's place, the two screens' panes wearing one video, and the light baked into the case. Blender's Python.

A hinge is a dict: its axis (y, z) across the console, its radius r, the seam between the upper half's barrel and the lower half's
caps (at x either side), the caps' end and how much of it is domed. The upper half is built flat, in its own frame: x, v out from
the hinge's axis, w off its face; opened() stands it up. Angles round the barrel run from v (0 degrees) towards w (90).
"""

import math

import bmesh
from mathutils import Matrix, Vector

from mega_drive_cartridge import new_object
from relief import strip


def opened(hinge, degrees):
    """The upper half's own frame, (x, v, w), to the console's, opened to degrees up from flat."""
    return Matrix.Translation((0.0, hinge["y"], hinge["z"])) @ Matrix.Rotation(math.radians(degrees), 4, "X")


def round_barrel(name, radius, x0, x1, a0, a1, mat, steps=24):
    """A strip round the hinge's axis from x0 to x1 and a0 to a1 degrees, in the upper half's frame, facing out."""
    rows = [[(x, radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a))) for a in [a0 + (a1 - a0) * k / steps for k in range(steps + 1)]]
            for x in (x0, x1)]
    return strip(name, rows, mat)


def cap(name, hinge, side, foot, mat, steps=9, turn=14):
    """One of the lower half's caps, side 1 the right one or -1 the left: the barrel carried on past the seam to its domed end, its front
    and back straight down to foot, in the console's frame."""
    r, axis, high = hinge["r"], hinge["y"], hinge["z"]
    inner = hinge["end"] - hinge["dome"]
    spans = [hinge["seam"], inner] + [inner + hinge["dome"] * math.sin(math.pi / 2 * k / steps) for k in range(1, steps + 1)]
    rows = []
    for x in spans:
        s = max(0.002, math.sqrt(max(0.0, 1.0 - (max(0.0, x - inner) / hinge["dome"]) ** 2)))
        arch = [(axis - r * s * math.cos(math.pi * k / turn), high + r * s * math.sin(math.pi * k / turn)) for k in range(turn + 1)]
        rows.append([(side * x, y, z) for y, z in [(axis - r * s, foot)] + arch + [(axis + r * s, foot)]])
    part = strip(name, rows if side < 0 else rows[::-1], mat)
    bm = bmesh.new()
    bm.from_mesh(part.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.03)                  # its end's two sides meet, so it shades as one
    bm.to_mesh(part.data)
    bm.free()
    return part


def pane(name, screen, low, w, rect, picture, mat, n=5):
    """A screen's pane: its corners rounded, facing up at height w, half its width either side of the middle and from low[0] to low[1] up it,
    wearing rect ((x, y, width, height), in pixels) of a picture of that size."""
    (y0, y1), half, r = low, screen["half"], screen["r"]
    (px, py, pw, ph), (wide, tall) = rect, picture
    corners = [(sx * (half - r) + r * math.cos(a), cy + r * math.sin(a)) for sx, cy, a0 in ((1, y1 - r, 0), (-1, y1 - r, 90), (-1, y0 + r, 180), (1, y0 + r, 270))
               for a in [math.radians(a0 + 90 * k / n) for k in range(n + 1)]]
    bm = bmesh.new()
    layer = bm.loops.layers.uv.new("UVMap")
    face = bm.faces.new([bm.verts.new((x, y, w)) for x, y in corners])
    for loop, (x, y) in zip(face.loops, corners):
        a, b = (x + half) / (2 * half), (y1 - y) / (y1 - y0)
        loop[layer].uv = ((px + a * pw) / wide, 1 - (py + b * ph) / tall)
    return new_object(name, bm, mat)


def stood(parts, place):
    """Parts built in the upper half's frame, in the console's."""
    for part in parts:
        part.data.transform(place)
    return parts


def lit(objects, plastic, turn, level=1.0):
    """Bakes the way each part faces on the card over its shade: plastic(n) is the light on a face turned to n, turn takes the parts'
    own frame to the card's. The panes stay as they are."""
    for obj in objects:
        mesh = obj.data
        layer = mesh.color_attributes["Shade"]
        bright = {k for k, mat in enumerate(mesh.materials) if mat.name == "video"}
        for p in mesh.polygons:
            for i in p.loop_indices:
                v = 1.0 if p.material_index in bright else layer.data[i].color[0] * min(1.0, level * plastic(turn @ Vector(mesh.corner_normals[i].vector)))
                layer.data[i].color = (v, v, v, 1.0)
