"""The NES card's measurements, shared by nes_print.py (which draws its printing) and nes.py and nes_pad.py (which build
it). Plain Python: Blender's Python imports it too.

The Nintendo Entertainment System (1985), the front-loading NES-001 as North America had it, 256 mm wide, 201 deep and 87
high on its feet, its controller (123.4 x 53.2 x 17.5: iFixit's figures) in front of it, a cartridge (120 x 134 x 17) with
a made-up game, Odyssey, going in through its door. Millimetres: x from its middle (left to right), y back from its
front's widest edge, z up from the case's bottom (the table is FEET below it).

One adjustment solved the cameras of Evan-Amos's four corner photographs on Wikimedia Commons with 29 landmarks and the
case's outlines, to 2 to 3 pixels of 3840 (about 0.2 mm), scaled by the 256 mm width: the depth then comes out at 201 mm
(the museums give 200 to 203), and the shell's top at 85.5; the square-on front photograph gives 84.4, so it is 84.9 here. The four were flattened onto each face and read off in millimetres. The front, the back and the right end were also
read off Oldcomputr's square-on photographs, and the plan, the left end and the feet off the console's own patent drawings
(US D299,726, figures 5, 6 and 8): no photograph from straight above was found. The door was solved from two of the Science
Museum Group's photographs (object 2021-1610): both put its pin at the same place, and it stands at 93.5 degrees fully
open. The controller is off Evan-Amos's photograph of it flat on, the cartridge off his of one.

The console: the light upper shell (UPPER), its walls leaning in, its edges rounded, over the grey base (BASE), whose ends
fold in at a crease; a groove all round between them (SEAM). A black band (BAND) stands proud down the front, over the top
and down the back, grooves across it, 20 louvres (RIBS) let into the top between its ends; under it, in the base's front,
the two ports (PORTS). The door (DOOR) is an L-shaped flap, its face and a plate of the top, on a pin along the plate's
back edge; behind it the sill, and the tray (TRAY) a cartridge slides onto, which goes down with it. POWER and RESET stand
out of the base's front (BUTTONS) in their panel, by the light. The base's back has the recess with the mains, the channel
switch and the aerial's socket (BACK); its right end the recess with the sound and picture sockets (AV); its lower edge
the strap's channels, vents and screw holes (CHANNELS, VENTS, SCREWS).

One texture (ATLAS square, REGIONS): the controller's face, its cross, the door's lettering, POWER and RESET, 1 and 2, the back's and
the end's plates, the cartridge's label, and swatches. A region is (x, y, width, height) in pixels.
"""

import math

ATLAS = 1024

WIDTH, DEPTH = 256.0, 201.0
FEET = 2.4
UPPER = dict(bottom=44.4, top=84.9, lean=1.65, corner=1.6, end=1.6)     # how far the walls lean in; the edges' rounding
SEAM = dict(deep=1.6)
# The base: its top, the crease in its ends; half its width and how far its front and its back stand in, by z.
BASE = dict(top=43.3, crease=34.4, corner=1.8, edge=1.0, half=[(0.0, 113.0), (34.4, 127.7), (43.3, 128.0)],
            front=[(0.0, 1.7), (34.4, 0.3), (43.3, 0.0)], back=[(0.0, 2.2), (34.4, 0.4), (43.3, 0.0)])
FOOT = dict(r=9.0, x=99.0, y=(31.0, 175.5))

# The black band: its ends (x), the slot it stands in, how far it stands out; its grooves, in height down the front and
# the back and in y across the top; where its caps end and the louvres begin.
BAND = dict(x=(54.4, 94.2), slot=(53.7, 94.9), proud=0.6, deep=3.2, grooves=(54.4, 75.75), across=19.5, cap=38.4)
RIBS = dict(first=41.45, pitch=6.0, gap=2.75, count=20, top=84.8, slot=(57.0, 93.3))

# The door: its opening (x; the height of its lower edge; how far back it runs), the gap round it, its thickness, its pin
# (y, z) and the radius its plate's back edge is rounded to about it, how far it turns, the notch for the pin's end (from
# y, how far out), the lip to lift it by (x, z, how far out).
DOOR = dict(x=(-93.4, 53.0), z=53.8, back=39.0, gap=0.45, thick=2.0, pin=(36.4, 82.9), roll=2.0, open=-93.5,
            knob=(33.0, 1.3),
            lip=((-35.4, -5.4), (54.4, 56.6), 1.2))
SILL = [(1.2, 53.5), (15.5, 53.2), (18.5, 54.5), (23.7, 54.5), (23.7, 44.0)]
CHAMBER = dict(x=(-80.6, 42.0), wall=36.0, under=80.8, back=162.0, floor=44.0, ceiling=82.3)
# The tray: its lip, and the plate behind the lip's step; the pin at its back it goes down about, and how far (degrees).
TRAY = dict(x=(-85.0, 46.5), lip=(25.0, 34.5, 57.0), plate=(36.0, 158.0, 62.0), pin=(160.0, 62.0), down=3.6)
# The cartridge: w, length, t; its outer end's middle seated; how far it slides. Its grip, its label, its shoulders.
CART = dict(size=(120.0, 134.0, 17.0), seat=(-19.3, 27.0, 70.7), out=172.0, grip=(18.8, 44.7), label=(47.9, 104.6, 91.4),
            shoulder=(108.8, 6.9))

PANEL = dict(x=(-102.0, -30.1), z=11.3, taper=1.0)
BUTTONS = dict(power=(-75.2, 20.5), reset=(-47.6, 20.5), size=(22.4, 10.6), hole=(24.8, 13.0), out=4.9, travel=2.4)
LIGHT = dict(at=(-93.3, 20.5), size=3.6)

# The ports' piece: the strip with 1 and 2, the plate with the ports, the piece under it. A port: its frame, its hole (the
# top right corner cut off), its pins (from its first pin).
PORTS = dict(x=(64.45, 82.95), strip=39.4, sill=10.7, frame=(16.2, 24.6), frame_z=24.9, hole=(-6.35, 6.45, 14.6, 35.6),
             cut=(0.2, 28.4), pins=(-2.1, 19.2, 4.05, 3.95), pin_r=1.6)
MARKS = {"1": 61.0 + 5.4, "2": 82.6}

# The back's recess: its sides, its top, its floor (y); its sockets' holes (x, z of each side) and its plate.
BACK = dict(x=(48.0, 109.5), top=31.9, floor=193.6, foot=2.1, mains=(95.7, 105.3, 19.1),
            switch=(74.5, 84.8, 22.7),
            aerial=(65.5, 25.4), plate=(52.0, 105.0, 10.9, 16.5))
# The right end's recess: its sides (y), its bottom and top, its floor (x); the sockets' middles (y, z) and its plate.
AV = dict(y=(120.4, 173.6), z=(11.5, 31.5), floor=117.9, jacks=(139.0, 154.8), jack_z=24.2, plate=(127.2, 165.8, 11.9, 16.2))
CHANNELS = dict(ends=(64.5, 81.0, 11.9), back=(-28.3, -12.1, 12.3))         # (from, to, top), in y and in x
VENTS = dict(right=[90.4 + 4.66 * k for k in range(5)] + [138.4 + 4.6 * k for k in range(4)],
             left=[90.4 + 4.66 * k for k in range(5)], half=1.1, top=4.4)
SCREWS = dict(front=(15.0, 4.1, 10.2), back=(187.4, 4.0, (6.0, 25.0)), left=(187.4, 4.1, 10.2))

# The controller, from above, x and y from its middle: its size, its corners, its seam; the black face; the grey stripes
# (y from, to); SELECT's and START's housing and pills; the cross (its middle, its frame's, its well's and its own reach and
# half an arm's width); B's and A's squares and buttons; where its cable leaves; where it lies, and its turn.
PAD = dict(size=(123.4, 53.2, 17.5), corner=1.8, edge=1.1, seam=5.4, face=(-58.0, 58.0, -22.7, 17.9),
           stripes=[(12.1, 17.9), (4.5, 10.2), (-3.2, 2.5), (-22.7, -19.7)], stripe=(-22.0, 12.6),
           housing=(-21.5, 12.8, -17.1, -4.7), pills=[(-12.4, -11.0), (3.5, -11.0)], pill=(9.4, 3.7),
           cross=((-39.9, -4.9), (12.35, 5.35), (11.2, 4.35), (10.2, 3.2)), square=(13.7, 1.2), r=5.4,
           ba=dict(b=(25.05, -10.9), a=(41.1, -10.9)), cable=-26.2, at=(-35.0, -44.0, 0.0),
           lead=[(-55.0, -9.0, 2.0), (-28.0, -7.5, 1.0), (10.0, -8.0, 1.0), (30.0, -17.0, 1.0), (41.0, -44.0, 1.0),
                 (49.0, -64.0, 2.0), (60.0, -66.0, 10.0)])

COLOURS = dict(print="#FFFFFF")
REGIONS = dict(pad=(0, 0, 1024, 368), door=(0, 376, 800, 125), power=(0, 509, 224, 106), reset=(232, 509, 224, 106),
               marks=(0, 623, 398, 42), av=(406, 623, 347, 39), back=(0, 673, 477, 51), label=(808, 376, 216, 348),
               cross=(0, 836, 176, 176))
SWATCHES = {name: (16 + 32 * (k % 16), 748 + 32 * (k // 16)) for k, name in enumerate((
    "case", "base", "seam", "black", "ink", "dark", "inside", "rib", "slot", "button", "off", "lit", "metal", "red",
    "yellow", "white", "pad", "rubber", "cable", "cart", "cart_rib", "groove", "well", "tray", "crease"))}
PAD_VIEW = (-59.0, 59.0, -23.5, 18.9)                         # what `pad` shows: left, right, bottom, top
DOOR_VIEW = (-90.5, -10.5, 61.0, 73.5)                        # and `door`

FPS = 30
LENGTH = 240                 # 8 s


def along(points, t):
    """The value at t on straight lines through (t, value) points."""
    t = min(max(t, points[0][0]), points[-1][0])
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def port_outline(x, grow=0.0, steps=4):
    """A port's hole in the front (x, z), anticlockwise, grow larger all round: its top right corner is cut off."""
    x0, x1, z0, z1 = PORTS["hole"]
    x0, x1, z0, z1, r = x0 - grow, x1 + grow, z0 - grow, z1 + grow, max(0.6, 3.6 + grow)
    cx, cz = PORTS["cut"]
    out = []
    for ox, oz, a0 in ((x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        out += [(ox + r * math.cos(math.radians(a0 + 90 * k / steps)), oz + r * math.sin(math.radians(a0 + 90 * k / steps)))
                for k in range(steps + 1)]
    out += [(x1, cz + grow * 0.4), (x1 - 0.5, cz + 1.0 + grow * 0.4), (cx + 0.9 + grow * 0.4, z1 - 0.7), (cx + grow * 0.4, z1)]
    out += [(x0 + r + r * math.cos(math.radians(90 + 90 * k / steps)), z1 - r + r * math.sin(math.radians(90 + 90 * k / steps)))
            for k in range(steps + 1)]
    return [(x + a, b) for a, b in out]
