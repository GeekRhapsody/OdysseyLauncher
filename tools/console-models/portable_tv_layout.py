"""The portable television seven of the console theme's cards share: the measurements portable_tv_print.py (which draws
its front) and portable_tv.py (which builds it) read. Plain Python: Blender's Python imports it too.

Millimetres: x from its middle (left to right), y back, z up from the table. A made-up 1980s portable (the Odyssey
brand, as the retro PCs'), silver with a black front: the screen on the left, a strip of controls on the right, a
carrying handle on top. Its front's middle stands at TV["at"], in a card's own (x, y), until the card moves it; its
depth is shortened, as the Amiga's monitor's is (the launcher fits a card's largest side).

In a card's `print` texture (ATLAS square), PRINT_REGIONS["tv"] is its front (the bezel, its badge and the controls'
legends), and PRINT_SWATCHES the colours its small parts take.
"""

ATLAS = 1024

TV = dict(
    at=(0.0, 158.0),             # its front's middle, in the computer's (x, y)
    width=300.0, height=262.0, depth=210.0,
    bezel=dict(x=(-142.0, 142.0), z=(14.0, 247.0), depth=3.0),    # the black front, sunk into the silver case
    screen=dict(x=-34.0, z=135.0, opening=(209.0, 160.0, 14.0), inner=(198.0, 151.0, 9.0), depth=14.0),
    glass=dict(size=(203.0, 156.0), bulge=7.0),
    paper=(256.0 / 320.0, 192.0 / 256.0),                        # the paper's share of the screen, across and down
    controls=dict(x=(86.0, 135.0)),                              # the control strip, right of the screen
    knob=dict(x=111.0, z=56.0, r=10.0, out=8.0),
    buttons=[(99.0 + 23.5 * (k % 2), 151.0 - 17.0 * (k // 2)) for k in range(6)],  # the channel buttons' middles
    button=(16.0, 11.0, 3.0),
    power=dict(x=111.0, z=31.0, size=(22.0, 9.0, 3.2)),
    handle=dict(x=106.0, y=(63.0, 135.0), height=20.0, thickness=7.0),
)

COLOURS = dict(tv="#AEB2B8", bezel="#1A1A1D", handle="#C7CBD0")

PRINT_REGIONS = dict(tv=(0, 640, 512, 384))
PRINT_SWATCHES = dict(black=(536, 664), silver=(568, 664), red=(600, 664))
