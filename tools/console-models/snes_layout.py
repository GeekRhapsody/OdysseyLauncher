"""The Super Famicom's measurements, shared by snes_print.py (which draws its printing) and snes.py (which builds it),
and by sgb.py and sufami.py, whose adapters stand in its slot. Plain Python: Blender's Python imports it too.

`snes`: the PAL Super Nintendo, the Super Famicom's case with its own name on it. `sfc`: the Super Famicom itself.
`satellaview`: a Super Famicom standing on the Satellaview, the satellite receiver that fits under it (RECEIVER), the BS-X
cartridge in its slot with the memory pack plugged into its top (MEMORY_PACK).

The case is measured from a 3D scan of a Super Famicom (Wesk's, on the BitBuilt forum, 2023: its shells, covers and
buttons as separate meshes), its sections and outlines read to 0.1 mm. The cameras of Evan-Amos's four corner photographs
of one on Wikimedia Commons, solved together from 16 of the scan's own points, agree with it to 1 to 1.4 pixels of 2560 (a
tenth of a millimetre); flattened onto its top and its front they give what is on it: the slot, the buttons, the ports,
the marks and the lettering. The PAL console's printing is off a photograph of one (iFixit's), its camera solved the same
way. Millimetres: x from its middle (left to right, seen from the front), y back from its front, z up from the table (its
rubber feet left out). It's 200.6 x 243.0 x 69.5 mm (72 to the top of POWER's knob, on its feet).

The case is two shells meeting at a seam halfway up, and its outline at the seam (OUTLINE) is its widest: the sides
narrow a little towards the front, the front corners rounded wider than the back ones. Every ring of the case is that
outline brought in along its normal by some depth d, at a height z: a section, ring by ring from the bottom's edge up to
the top's. The lower shell is a base set in under a step (chamfered away under the front, as the front's vents are in
its slope), then bulges out to the seam; the base's rings have corners of their own (BASE_CORNERS), as the chamfer
sets their front edge far back. The upper shell bulges up from the seam to a narrow ledge, from which the top's rim
rises, rounded over: along the sides that rim is the rails either side of the darker deck, at the back the strip behind
it, and at the front the front cover's sloped edge over a lip. The top is flat at the back and curves down to the front
(TOP_Y); the ledge follows it (LEDGE). On the sides the ledge's edge, the rim's foot and the top's edge keep their own x
(RIM_X) as the outline narrows. The corners' sections blend the front's or the back's into the sides'.

Flush in the top: the deck (the top cover, with the cartridge slot and its dust cover, POWER in its frame, EJECT and
RESET in its frame) and the front cover (the name, the power light), each set in the top shell with a groove round it
(printed). The slot is straight along its back and bowed along its front (slot_outline), as the cartridges are: its dust
cover, the cartridge and the adapters all take its outline. On the front, the controller ports' plate (PORTS) stands on
the face over the seam, its sockets mirrored: port 1's round end is on its left, port 2's on its right. In the back, the
vents are slots through the upper shell's bulge and ledge (VENTS), and the connectors are in a bay cut into the lower
shell (BAY).

The controller (PAD), for snes_pad.py, is the same for both but for its printing. Its plan is off a photograph of a US one
flat on (SNES-Controller-Flat.jpg), its camera solved, to a tenth of a millimetre, scaled by the 143 mm the Computer
History Museum gives; a Super Famicom's at an angle and a PAL one agree with it. Its section is the patent's (US 5,207,426,
figure 5): a wedge, thick along the shoulder buttons, its face a little bowed; its back is off iFixit's photographs.

Two textures (ATLAS square). REGIONS: `top` (the top seen from above, planar-mapped onto the top, the dust cover and the
buttons' tops: the deck, the grooves, the legends, the coloured mark, the name), `ports` (the ports' plate seen from in
front, its connectors' holes), `slider` (POWER's slider's top, apart from the top's, as it slides over the well), `bay` (the
connectors' panel in the back, seen from behind), `label` (the cartridge's label: a made-up game, Odyssey), `receiver` (the
Satellaview's front panel) and `pack` (the memory pack's face), and swatches for small parts. PARTS, the controller's:
`face` (its face from above), `cross` (the cross's top), `under` (the panel moulded in its back), `plug` (the plug's top),
and swatches. A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH = 200.6, 243.3         # the top's printing spans x -WIDTH/2..WIDTH/2 and y 0..DEPTH

# The outline at the seam: its front edge's y and its front corners (each centred at (+-x, y), its radius); its sides'
# half width along y (straight between these); its back corners and its back edge's y.
OUTLINE = dict(front=0.15, front_corner=(78.0, 20.05, 19.9),
               sides=((20.05, 97.9), (45.0, 98.9), (60.0, 99.5), (80.0, 99.95), (100.0, 100.25), (160.0, 100.3),
                      (200.0, 99.9), (225.1, 99.7)),
               back_corner=(81.7, 225.1, 18.0), back=243.1)

# The sections, ring by ring: the lower shell's (bottom's edge, base, step, bulge, seam lip and groove), then the
# upper shell's (its edge at the seam, bulge, ledge, the rim rising and rounding over to the top's edge). Each ring
# (d, z). The side's upper rings come from LEDGE, TOP_Y and RIM_X; the bulge's shape between is BULGE.
LOWER_RINGS = ("bottom", "round", "base", "base_top", "step_in", "step_out", "bulge", "bulge22", "bulge26", "bay_top",
               "bulge29", "bulge31", "lip", "lip_in", "groove")
UPPER_RINGS = ("edge", "vent_out", "vent_in", "bulge1", "bulge2", "bulge3", "bulge4", "ledge", "rim", "rim_wall",
               "round1", "round2", "top")
FRONT_LOWER = ((39.75, 0.0), (38.05, 0.8), (35.05, 2.9), (12.5, 17.3), (10.55, 18.4), (3.55, 18.5), (2.2, 19.6),
               (1.44, 22.0), (0.7, 26.0), (0.36, 29.0), (0.36, 29.0), (0.08, 31.5), (0.0, 34.2), (0.6, 34.2),
               (0.6, 35.2))
SIDE_LOWER = ((14.9, 0.0), (12.84, 1.5), (11.94, 3.3), (11.1, 16.6), (10.2, 18.2), (4.04, 18.1), (2.44, 19.3),
              (1.92, 22.0), (1.13, 26.0), (0.7, 29.0), (0.7, 29.0), (0.44, 31.5), (0.3, 34.2), (0.9, 34.2), (0.9, 35.2))
BACK_LOWER = ((15.4, 0.0), (14.2, 1.0), (12.8, 3.5), (11.6, 17.3), (11.2, 18.1), (4.5, 18.0), (3.5, 18.8),
              (2.39, 22.0), (1.54, 26.0), (1.14, 29.0), (1.14, 29.0), (0.88, 31.5), (0.7, 34.2), (1.3, 34.2),
              (1.3, 35.2))
FRONT_UPPER = ((0.0, 35.2), (0.36, 39.5), (0.36, 39.5), (0.8, 43.0), (1.4, 46.2), (2.2, 49.5), (3.1, 51.1),
               (3.9, 51.6), (7.05, 51.8), (7.85, 52.6), (8.45, 54.2), (9.75, 55.3), (12.35, 55.9))
BACK_UPPER = ((0.1, 35.2), (0.59, 39.5), (0.59, 39.5), (1.5, 45.0), (3.0, 51.0), (4.4, 56.0), (6.0, 60.0),
              (7.2, 61.3), (11.4, 61.3), (12.15, 66.0), (12.6, 67.2), (13.6, 68.5), (15.4, 69.3))
SIDE_EDGE = (0.1, 35.2)               # the side's upper shell: its edge at the seam, its bulge at the vents' height
SIDE_VENT = (0.4, 39.5)
BULGE = ((0.35, 0.169), (0.65, 0.416), (0.88, 0.669), (0.975, 0.833))   # the bulge's rings: how far up, how far in
RIM_X = dict(ledge=93.4, rim=89.4, rim_wall=88.75, round1=88.2, round2=87.0, top=85.5)   # their |x| on the sides
ROUND = dict(rim_wall=2.9, round1=1.8, round2=0.6)                    # how far below the top the rim's rings are
LEDGE = ((20.05, 54.0), (30.0, 55.5), (45.0, 57.5), (60.0, 59.0), (80.0, 60.6), (100.0, 61.5), (120.0, 61.8),
         (225.1, 61.8))
TOP_Y = ((12.5, 55.9), (15.0, 56.4), (20.05, 57.7), (25.0, 58.8), (30.0, 59.9), (35.0, 61.0), (40.0, 62.0),
         (45.0, 63.0), (50.0, 63.9), (55.0, 64.7), (60.0, 65.4), (65.0, 66.0), (70.0, 66.6), (75.0, 67.1), (80.0, 67.6),
         (85.0, 68.0), (90.0, 68.4), (95.0, 68.7), (100.0, 69.0), (105.0, 69.2), (110.0, 69.35), (115.0, 69.45),
         (120.0, 69.5), (225.1, 69.5))
SIDE_Y = (26.0, 32.0, 38.0, 44.0, 50.0, 56.0, 62.0, 68.0, 74.0, 80.0, 87.0, 94.0, 101.0, 108.0, 114.0, 120.0, 148.0,
          162.0, 177.0, 192.0, 205.0, 215.0)   # the sides' rings' points between the corners: the top's curve, the slot
LOWER_SIDE_Y = (55.0, 80.0, 100.0, 160.0, 200.0)     # the lower shell's: where its sides narrow, behind the base's corners
BASE_CORNERS = (10.0, 11.5, 13.0, 13.0, 13.5)        # the base's rings' corners (its first five): its own, as the front's
                                                     # chamfer sets its front edge back; the rings above are the outline's
CORNER_STEPS = 8

# Flush in the top (printed): the deck and the front cover, each a rounded rectangle (half width, front, back, corner); the
# back strip's ends are at STRIP.
DECK = dict(x=79.45, y=(43.85, 206.05), r=7.0)
FRONT_COVER = dict(x=69.7, y=(-5.0, 45.0), r=1.0)
STRIP = 68.1
MARK = dict(at=(57.8, 183.9), r=11.9, box=(47.3, 68.3, 176.2, 191.5))   # the coloured mark's disc on the deck; its petals
LED = (50.0, 18.7, 8.8, 2.4)        # the power light's slot in the front cover: x, y, length, width

# The cartridge slot: a hole in the deck (half its length, its front's middle and its back, how far its front's ends are
# behind the middle, its floor's depth), its dust cover over it in one piece, hinged under its back edge and swinging down
# into it (its top below the deck, its thickness, its hinge's y and height below the deck). The pocket behind and below the
# deck's edge is where the open cover goes, clear of the cartridge.
SLOT = dict(x=65.5, y=(123.0, 143.6), bow=3.2, depth=47.0, pocket=3.4, flap=(0.6, 1.3), hinge=(145.0, 1.9), ribs=53.4)
SLOT_TOP = 69.5                     # the deck's height round the slot


def slot_outline():
    """The slot from above, anticlockwise from its front's left end: its front bowed, its front corners wide, its back
    straight."""
    half, (front, back), bow = SLOT["x"], SLOT["y"], SLOT["bow"]
    flat, side, r = half - 8.5, front + 13.5, 4.5
    points = [(flat * k / 6, front + bow * (k / 6) ** 2) for k in range(-6, 7)]
    turn = [math.radians(15 * k) for k in range(1, 7)]
    right = [(flat + (half - flat) * math.sin(a), side - (side - front - bow) * math.cos(a)) for a in turn]
    right += [(half - r + r * math.cos(a), back - r + r * math.sin(a)) for a in (math.radians(22.5 * k) for k in range(5))]
    return points + right + [(-x, y) for x, y in reversed(right)]


# The buttons, each a rounded rectangle (x range, y range, corner): POWER's frame round its slider (a plate with a
# ridge across it, sliding back to switch on), EJECT (its top an arch, ARCH: heights over the deck along y; its ends
# sloping in by `ends`), RESET in its frame.
POWER = dict(frame=((-64.4, -36.0), (56.2, 88.4), 5.5), rim=2.5, height=1.2,
             slider=((-61.6, -38.8), (58.9, 77.6), 2.0), ridge=(66.6, 72.6, 76.6, 4.6), travel=(8.0, 1.0))
EJECT = dict(x=(-27.7, 27.7), y=(56.8, 86.0), r=3.0, ends=3.4,
             arch=((56.8, 1.6), (58.0, 2.6), (60.0, 3.1), (64.0, 3.3), (68.0, 3.4), (74.0, 3.3), (78.0, 2.8), (82.0, 1.9),
                   (86.0, 0.6)))
RESET = dict(frame=((36.0, 64.4), (56.2, 88.4), 5.5), rim=2.5, height=1.2, button=0.5)

# On the front: the controller ports' plate (a stadium: half its length, its bottom and top), standing PROUD in front of
# the seam's face and DEEP into it; the shells are open behind it (OPENING: half its length). Its sockets, each centred at x,
# its round end away from the middle: half its length and height, its corners' radius, its edge's slope (in, back), how deep;
# in each the connector's two blocks, three pins at the round end and four (their ends, from the socket's middle towards
# the other port), half their height, how far back they stand; the pins' places and radius. The 1 and 2 in rings.
PORTS = dict(x=70.0, z=(25.3, 46.3), front=-0.4, back=3.5, bevel=0.5, opening=61.0,
             sockets=(-31.4, 31.4), socket=dict(half=19.0, high=5.9, z=34.9, r=1.6, slope=(1.2, 1.2), deep=10.0),
             blocks=dict(ends=((-16.4, -3.3), (-2.0, 15.9)), high=3.1, back=2.6, pins=(-13.5, -9.35, -5.2, 0.8, 4.95, 9.1, 13.25), r=1.35),
             numbers=60.4, ring=4.2)

# In the back: the vents, slots across the upper shell's bulge and ledge (VENTS: their middles' spacing and count, each
# slot's width, how deep: the rim's wall), and the bay of connectors in the lower shell (its x range, its height, how deep).
VENTS = dict(pitch=6.0, count=23, width=3.0, depth=11.4)
BAY = dict(x=(-73.0, 8.0), z=29.0, depth=16.0)   # 16: where the legends fall together in both back photographs

# The cartridge: the slot's outline, `fit` inside it, its label (width, height, from its top) on its bowed front, the grooves
# down its sides near its top (their heights' first, pitch and count).
CART = dict(height=87.0, fit=0.8, inserted=42.0, label=(104.0, 38.0, 6.0), grooves=(62.0, 4.2, 5))

KINDS = {
    "snes": dict(name="PAL", case="#C6C6C9", deck="#98989C"),
    "sfc": dict(name="SFC", case="#C6C6C9", deck="#98989C"),
    "satellaview": dict(name="SFC", case="#C6C6C9", deck="#98989C"),
}

# The Satellaview's receiver: the console's outline, its height tall, its sides bulging a little like the console's lower
# shell, rounded under at the bottom; the console's base stands in its top, the console's step on its rim. Its sections,
# ring by ring as the console's (d, z): its front flat between the fifth ring and the sixth, where its panel (a rounded
# rectangle sunk into its face: x range, z range, corner, depth) has Nintendo Satellaview and its emblem, and the ACCESS
# and POWER lights in round dimples (x, z of their middles); its sides' and back's the same.
RECEIVER = dict(height=46.0, side_y=(60.0, 120.0, 180.0),
                front=((14.0, 0.0), (9.0, 0.8), (5.0, 3.0), (1.6, 6.0), (0.5, 7.0), (0.5, 39.0), (1.2, 43.6),
                       (2.5, 45.5), (3.6, 46.0)),
                side=((12.0, 0.0), (8.0, 0.6), (5.5, 2.4), (3.9, 6.0), (2.0, 14.0), (0.3, 32.0), (1.0, 42.0),
                      (2.4, 45.3), (3.6, 46.0)),
                panel=((-75.0, 75.0), (8.0, 37.0), 4.0, 1.6), lights=dict(access=(30.0, 21.0), power=(58.0, 21.0)))
MEMORY_PACK = dict(width=56.0, height=24.0, thickness=13.0)   # on the BS-X cartridge's top, standing in its slot

COLOURS = dict(cart="#8A8A8E", dark="#232326", flap="#737376", button="#5C5C60", grip="#77777C", groove="#4A4A4E", eject="#94979D", socket="#A6A6A9")

REGIONS = dict(top=(0, 0, 703, 852), ports=(712, 0, 312, 47), label=(712, 64, 312, 114), receiver=(712, 186, 312, 62),
               pack=(712, 256, 156, 67), slider=(876, 256, 102, 84), bay=(712, 344, 312, 112))
SWATCHES = dict(led=(728, 470), dark=(760, 470), flap=(792, 470), access=(824, 470), eject=(856, 470),
                button=(888, 470), socket=(920, 470), frame=(952, 470), grip=(984, 470), groove=(1010, 470))   # each a 24 x 24 block's middle

# The controller lying flat: x across from its middle, y towards its cable, heights from its face's highest line (its
# buttons stand over that). Two circles (their middles' x, their radius) joined by a straight back edge and, nearer the player,
# by a straight one `waist` from the middle, rounded into the circles by `fillet`. FACE and BACK: the heights of its face and
# its back along y; its two halves meet at `seam`.
PAD = dict(circle=(41.3, 30.2), waist=-23.4, fillet=10.1, seam=-12.4, face_edge=2.0, back_edge=3.6,
           face=((-30.2, -2.5), (-22.0, -1.3), (-13.5, -0.55), (-5.0, -0.1), (3.6, 0.0), (16.3, -0.3), (24.0, -0.75), (30.2, -1.2)),
           back=((-30.2, -18.0), (-20.0, -18.2), (-6.0, -18.8), (5.0, -19.9), (16.3, -21.5), (26.0, -22.9), (30.2, -23.4)),
           cross=dict(at=(-41.3, 0.0), hole=(12.6, 4.65), own=(12.0, 4.15), ring=17.1, up=2.2),
           pills=dict(select=(-13.3, -4.4), start=(2.3, -4.4), turn=38.0, half=4.6, hole=1.72, own=1.42, up=0.7),
           buttons=dict(y=(27.55, 0.0), x=(41.3, 10.6), a=(55.0, 0.0), b=(41.3, -10.55)), hole=5.45, button=5.15, up=2.2,
           disc=(41.2, 0.1, 26.9), pod=6.95,
           shoulders=dict(x=(25.0, 56.0), z=(-19.6, -9.8), out=1.6),
           screws=((31.0, 20.4), (-31.0, 20.4), (63.2, -5.6), (-63.2, -5.6), (0.0, -15.6)), screw=2.35,
           under=(-20.2, 20.2, 7.3, 24.5), cable=(0.0, -9.5), wire=2.1)
PAD_VIEW = (-73.0, 73.0, -32.0, 32.0)                # what `face` covers: left, right, near and far

PARTS = dict(face=(0, 0, 1022, 448), cross=(0, 456, 200, 200), under=(208, 456, 324, 138), plug=(540, 456, 352, 192))
PART_SWATCHES = {name: (16 + 32 * k, 1000) for k, name in enumerate(
    ("pad", "well", "dark", "rubber", "seam", "shoulder", "cable", "plug", "x", "y", "a", "b"))}

# Where the controller lies in front of the console (its middle, its turn) and the way its cable goes on the table, from the
# controller to the plug in port 1.
PAD_AT = dict(at=(54.0, -46.0), turn=-4.0)
LEAD = ((34.0, -6.0, 5.0), (12.0, -3.5, 2.4), (-20.0, -5.5, 2.3), (-50.0, -13.0, 2.3), (-63.0, -31.0, 2.3), (-54.0, -49.0, 3.5),
        (-37.0, -52.0, 14.0))

FPS = 30
LENGTH = 270                 # 9 s
