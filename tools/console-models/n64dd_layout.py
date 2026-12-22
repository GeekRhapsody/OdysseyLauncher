"""The 64DD card's measurements, shared by n64dd_print.py (which draws the drive's printing and the disk's label) and
n64dd.py (which builds it). Plain Python: Blender's Python imports it too.

The Nintendo 64 standing on its 64DD (1999), the magnetic disk drive that plugs into the console's underside, with the
N64's controller in front: the console and the controller are n64.py's own. The drive has the console's plan, its two
front pods and its sides closing in towards the back. No source gives its size: Evan-Amos's photograph of the pair on
Wikimedia Commons (64DD-Attached.jpg), scaled by the console's pods, makes it 57 mm to the groove over the console's feet,
which its own pods come up to, so the console stands 49 up (HEIGHT). In its front is a panel sunk between the pods, with
the disk's slot and EJECT; the disk is a made-up game, Odyssey. Millimetres: x from the middle (left to right), y back
from the console's front, z up from the table.

One texture of its own (ATLAS square, REGIONS): `front` (the drive's front: x across, FRONT mm either side, z down from
its top), `disk` (the disk's top: its label), and swatches. A region is (x, y, width, height) in pixels.
"""

ATLAS = 512
FRONT = 126.0

HEIGHT = 49.0                    # the console stands this high
TOP = HEIGHT + 6.4               # the drive's case, close under the console's
PODS = HEIGHT + 7.2              # its pods, up to the groove over the console's feet
RECESS = dict(x=(-71.0, 71.0), z=(13.0, 43.0), depth=7.0)      # the panel sunk into its front, between the pods
SLOT = dict(x=(-60.0, 46.0), z=(22.0, 33.0))                   # the disk's slot in the panel
EJECT = dict(at=(59.5, 22.0), r=6.4, press=2.0)
LIGHT = dict(at=(0.0, 49.0), size=(12.0, 3.6))

DISK = dict(size=(102.0, 104.0, 9.0), out=118.0, label=(70.0, 52.0))   # w, d, t; how far out it waits

REGIONS = dict(front=(0, 0, 512, 112), disk=(0, 116, 256, 264))
SWATCHES = dict(panel=(300, 140), dark=(332, 140), disk=(364, 140), button=(396, 140))
COLOURS = dict(disk="#7E7F82")

# The controller, beside the disk's way in: x, y, its turn; and its cable's way to the first port.
PAD = dict(at=(-160.0, -78.0, -6.0), lead=[(-140.0, 8.0, 63.0), (-112.0, -22.0, 66.0), (-80.0, -52.0, 72.0)])

FPS = 30
LENGTH = 240                 # 8 s
