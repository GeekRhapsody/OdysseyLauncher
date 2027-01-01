"""What the two "Big Blue" cards' layouts share (cps1_layout.py and cps2_layout.py): Capcom USA's blue upright cabinets are both boards 3/4 of an inch
thick, a pair of sides with the rest let in between them, and both take the same 27-inch wide sign, which gave their scale. Plain Python: Blender's
Python imports it too.

Millimetres: x from the cabinet's middle (to the player's right), y back from the control panel's front, z up from the floor.
"""

import math

BOARD = 19.0                                   # 3/4 inch
INNER = 344.0                                  # half the 27 1/8 inches between the sides
OUTER = INNER + BOARD


def rounded(corners, steps=4):
    """An outline [(y, z), ...] from corners (y, z, radius), each rounded by its radius."""
    out = []
    for k, (y, z, r) in enumerate(corners):
        (py, pz, _), (ny, nz, _) = corners[k - 1], corners[(k + 1) % len(corners)]
        if not r:
            out.append((y, z))
            continue
        a, b = math.atan2(pz - z, py - y), math.atan2(nz - z, ny - y)
        half = abs((b - a + math.pi) % (2 * math.pi) - math.pi) / 2
        cut, middle = r / math.tan(half), r / math.sin(half)
        between = math.atan2(math.sin(a) + math.sin(b), math.cos(a) + math.cos(b))
        cy, cz = y + middle * math.cos(between), z + middle * math.sin(between)
        a0 = math.atan2(z + cut * math.sin(a) - cz, y + cut * math.cos(a) - cy)
        a1 = math.atan2(z + cut * math.sin(b) - cz, y + cut * math.cos(b) - cy)
        turn = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(cy + r * math.cos(a0 + turn * i / steps), cz + r * math.sin(a0 + turn * i / steps)) for i in range(steps + 1)]
    return out


def mirrored(half):
    """A plan (x, y), anticlockwise from above, from its right half, which runs from the front's middle round to the back."""
    return half + [(-x, y) for x, y in reversed(half)]
