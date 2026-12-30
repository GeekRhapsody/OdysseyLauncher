"""The plain stand that lifts a card's display over its computer, shared by the cards whose display stands behind the machine at its real size:
a low shelf on two side legs, open in front and behind. It's no maker's: the owner asked for it, so that the whole screen shows.

A card's layout imports it for COLOUR, which its print script draws as a swatch, so this file is plain Python until stand() is called, in
Blender. Its height is the card's own (its layout's STAND_HIGH): the lowest at which the display shows down to its foot over the computer's
back, with a sliver of the shelf's front edge under it, from where the launcher looks.

Millimetres: x left to right, y back, z up from the table.
"""

COLOUR = "#636363"

THICK = 9.0                                     # the shelf and the legs
SIDE, FRONT, BEHIND = 10.0, 14.0, 4.0           # how far it goes past the display at each end, in front and behind
CORNER, EDGE = 5.0, 1.2                         # the radius of its two upper corners, and of its other edges
STEP = 14.0                                     # its faces are cut this fine, for the baked shade


def stand(width, depth, high, at, mat):
    """The stand for a display width x depth (its case or its foot, whichever is wider), its shelf's top at high, as one solid. at: (x, y),
    the middle of the display's front."""
    from amiga import rounded, solid            # here, as a layout runs outside Blender too
    from mega_drive_cartridge import bevel
    from retro_pc_kit import grid
    x, y = at
    half = width / 2 + SIDE
    top = [p for p in rounded(x, high / 2, 2 * half, high, CORNER, 3) if p[1] > high / 2]
    inside = half - THICK
    outline = top + [(x - half, 0.0), (x - inside, 0.0), (x - inside, high - THICK), (x + inside, high - THICK), (x + inside, 0.0), (x + half, 0.0)]
    part = solid("stand", [[(px, py, pz) for px, pz in outline] for py in (y - FRONT, y + depth + BEHIND)], mat)
    bevel(part, EDGE, segments=2)
    return grid(part, STEP)
