"""The Uzebox card's measurements, shared by uzebox_print.py (which draws its printing), uzebox_parts.py (the board and what
stands on it) and uzebox.py (the card). Plain Python: Blender's Python imports it too.

The Uzebox (Belogic, 2008) is open hardware with no case of its own: the one most people built is the Uzebox V1.2 kit's red
board, whose pad is an unbranded Super Nintendo one in the American colours. Measured from Adafruit's nine photographs of
that kit (product 1291). The plan is the underside's: the chip's 40 joints are 2.54 mm apart, which lays the photograph flat
to 0.03 mm and makes the board 100 x 80 mm. The heights come from the other five views of the board, their cameras solved
together from its holes (medians 0.9 to 1.6 pixels of 1,200). The plug is off the photograph of the kit set up and playing.

Millimetres, in the board's own frame: x from its middle (left to right, seen with the SNES ports towards you), y back from
its front edge, z up from its top face. The card stands on the table at TABLE, which the ports' flanges touch.

The ports (PORTS) straddle the front edge: a body behind a wider flange, square at the left and round at the right. Behind
them: the lamp (LED1), RESET and POWER, the crystal, the microcontroller in its socket (MCU), the EXT header, the regulator,
the AD725 video encoder (ENCODER), the capacitors (CAPS, CERAMICS), the coil and the resistors; along the back edge, the DC
jack, S-Video, the yellow and red RCA jacks, the ISP header and the SD card's socket.

Two textures. uzebox_print.png (ATLAS square, REGIONS, SWATCHES): `board` (the board from above), and the faces of its parts.
uzebox_pad.png is laid out as snes_layout's PARTS, for snes_pad.py. A region is (x, y, width, height) in pixels.
"""

WIDTH, DEPTH, THICK, CORNER = 100.0, 80.0, 1.6, 3.6
TABLE = -7.9
MOUNTS = ((-47.1, 2.8), (47.0, 2.8), (5.0, 70.5))          # the mounting holes that show
FEET = dict(at=((-40.5, 5.1), (40.1, 5.1), (-38.3, 60.6), (40.9, 73.5)), r=4.6, height=3.8)

# The ports: their middles, and about a middle the body's ends (left, right), its half height and its y range; the flange's;
# the socket's opening and its two blocks; the ribs along the top and the block the pins come out of. PINS: where they are
# soldered, and in the face.
PORTS = dict(at=(-27.7, 27.7), z=0.5,
             body=dict(x=(-18.8, 19.4), half=7.2, corner=2.8, y=(-15.3, -4.2)),
             flange=dict(x=(-21.3, 21.3), half=8.3, corner=4.4, y=(-17.0, -15.3)),
             mouth=dict(x=(-18.3, 18.0), half=4.5, corner=0.7, deep=6.0),
             blocks=((-15.9, 0.9, True), (2.7, 15.9, False)), block_half=2.65,
             ribs=(-10.7, 10.8), rib=(1.9, 0.9), back=(-15.0, 15.5, 2.6))
PINS = (-12.9, -9.0, -5.0, -1.0, 5.6, 9.65, 13.6)
HOLES = (-13.3, -9.35, -5.4, -1.4, 5.4, 9.4, 13.35)
PAD_PLATES = (2.9, 0.2, 4.9)                               # the solder pads: width, and their y range

LED = dict(at=(0.7, 2.4), r=1.5, rim=1.95, height=5.3)
BUTTONS = dict(reset=(-29.1, 13.7), power=(27.5, 13.7), size=6.1, height=3.5, cap=1.8, top=4.4)
CRYSTAL = dict(at=(3.5, 18.5), size=(10.4, 4.3), foot=(11.2, 5.0), height=3.7)
MCU = dict(x=(-31.7, 20.7), y=(23.2, 37.0), z=(5.0, 7.0, 9.1), socket=(-31.0, 19.9, 21.3, 38.9, 4.3),
           first=-29.73, rows=(22.48, 37.76), leg=(1.45, 7.1))
ENCODER = dict(x=(-11.7, -4.2), y=(52.0, 62.2), height=2.6, legs=8, pitch=1.27, reach=1.5)
EXT = dict(x=(-43.75, -41.2), y=(11.07, 28.85), base=2.5, pin=8.0)
REGULATOR = dict(x=(-47.4, -38.0), body=(47.8, 56.4, 4.5), tab=(56.4, 62.7, 1.3), hole=(-42.4, 59.7, 1.8), legs=(-45.2, -42.7, -40.1))
TRANSISTOR = dict(at=(-33.0, 56.0), r=2.3, z=(1.5, 6.6))
COIL = dict(at=(-18.4, 61.9), profile=((3.9, 0.0), (4.5, 0.9), (4.5, 3.2), (3.8, 4.8), (3.8, 7.2), (4.5, 9.0), (4.5, 11.4), (4.0, 12.3),
                                       (3.1, 12.35), (2.9, 11.9), (0.0, 11.9)))
# The electrolytic capacitors: where each one's foot is, where its top is (they lean), its radius, and which way its stripe is.
CAPS = (((-32.0, 61.6), (-30.5, 62.8), 2.6, 200), ((-32.3, 50.0), (-31.7, 50.0), 3.15, 150), ((-24.9, 50.9), (-24.4, 51.1), 3.15, 60),
        ((-32.2, 43.4), (-31.9, 43.4), 2.6, 265), ((-16.9, 50.3), (-16.7, 50.2), 2.6, 275), ((-10.4, 65.5), (-9.9, 65.8), 3.15, 20),
        ((-5.3, 48.1), (-5.1, 48.3), 2.6, 130))
CAP_HIGH = 11.9
# The ceramic ones: middle, width along x, depth, height. DROP is the tantalum one.
CERAMICS = ((-45.3, 36.8, 4.7, 2.1, 5.3), (-40.3, 36.8, 3.8, 2.0, 5.3), (-4.4, 19.2, 3.1, 1.7, 5.0), (11.3, 19.2, 3.5, 1.8, 5.0),
            (1.9, 60.4, 3.9, 2.0, 5.2), (1.9, 57.9, 3.9, 2.0, 5.2), (1.9, 55.4, 3.9, 2.0, 5.2), (1.9, 53.0, 3.9, 2.0, 5.2),
            (-10.9, 49.0, 3.7, 1.9, 5.0), (-17.2, 55.3, 3.8, 1.8, 4.6))
DROP = (-8.0, 44.3, 2.1, 6.0)
# The resistors: middle, the way each lies (0 along x, 1 along y), how far apart its two holes are, which row of bands it has.
RESISTORS = (((-14.9, 19.2, 0, 10.2, 0),)
             + tuple((27.4, y, 0, 10.2, k % 4) for k, y in enumerate((46.5, 44.0, 41.4, 38.9, 36.4, 33.9)))
             + ((-0.6, 66.8, 0, 10.2, 1), (-0.6, 64.3, 0, 10.2, 1), (12.1, 65.3, 0, 10.2, 2))
             + tuple((-0.6 + 2.54 * k, 45.1, 1, 10.0, (k * 3 + 1) % 4) for k in range(8))
             + ((9.5, 57.9, 1, 10.1, 3), (12.1, 57.9, 1, 10.1, 1), (14.6, 57.9, 1, 10.1, 1), (-27.7, 60.0, 1, 9.0, 2), (-25.2, 60.0, 1, 9.0, 2)))
RESISTOR = dict(ends=3.2, r=1.15, waist=0.93, z=1.35)
DIODE = (-42.5, 40.2, 10.3, 2.6, 1.3)                      # middle, its holes' distance, its body's half length and radius

# Along the back edge.
DC = dict(x=(-47.4, -38.4), front=(77.7, 81.2, 11.0), base=(68.3, 77.7, 6.4), barrel=(4.0, 6.7, 66.9), hole=(3.1, 6.6), lug=(1.1, 7.6))
SVIDEO = dict(x=(-36.6, -22.7), y=(67.2, 79.2), height=13.0, face=(-37.0, -22.3, 80.6, 12.8), ring=(5.1, 7.0))
RCA = dict(at=dict(yellow=-15.8, red=-3.05), y=(67.6, 79.6), half=4.95, notch=1.85, top=11.05, step=(73.8, 9.0), low=4.4,
           barrel=(3.85, 7.65, 88.0), lip=4.1, ring=3.1, hole=1.65)
ISP = dict(x=(3.6, 18.2), y=(71.8, 80.1), height=9.5, wall=1.1, floor=2.4, notch=(8.7, 13.2, 3.0), pins=((8.45, 11.0, 13.55), (74.95, 77.5)), pin=8.0)
SD = dict(x=(19.6, 47.7), y=(51.3, 80.3), z=(0.2, 2.75), arc=(33.7, 10.4, 9.3), card=(24.0, 32.0, 2.1), at=(33.7, 86.2), low=0.25)

# The plug, about port 1's middle: its ends, its section (height, corner), its y range and its boot's radius; the two grips across its top (their y, their half width).
PLUG = dict(x=(-18.6, 21.4), high=15.6, corner=3.4, y=(-18.6, -48.6), boot=6.2, bars=((-29.0, 11.0), (-41.2, 9.2)))
# The controller on the table, set back at the board's left corner: the launcher's perspective enlarges what is in front, and in
# front of the board the controller, which is the larger of the two, took over the picture. Its middle and its turn, and its
# cable's way (heights over the table) from its top, round its left end and down the board's left side to the plug.
PAD_AT = dict(at=(-64.0, 116.0), turn=25.0)
LEAD = ((-81.0, 151.0, 3.6), (-95.0, 149.5, 2.8), (-117.0, 136.0, 2.8), (-131.5, 119.0, 2.8), (-136.0, 96.0, 2.8), (-126.0, 71.0, 2.8),
        (-100.0, 50.0, 2.8), (-74.0, 28.0, 2.8), (-60.0, -2.0, 2.8), (-58.5, -36.0, 2.8), (-52.0, -60.0, 3.2), (-39.0, -70.0, 5.0))

# The silk screen's name, its outlines (the U, the bolt and the E are one line), measured corner by corner.
NAME = (((-17.3, 13.7), (-15.75, 13.7), (-16.6, 10.05), (-14.75, 10.05), (-13.9, 13.7), (-12.3, 13.65), (-12.7, 12.3), (-3.55, 16.3),
         (-8.9, 9.6), (-5.6, 11.0), (-5.0, 13.7), (-0.1, 13.7), (-0.45, 12.5), (-3.9, 12.5), (-4.1, 11.9), (-1.7, 11.9), (-1.9, 10.7),
         (-4.2, 10.7), (-4.35, 10.1), (-0.9, 10.0), (-1.2, 8.85), (-5.95, 8.85), (-5.85, 9.8), (-14.75, 5.7), (-9.7, 12.6), (-13.0, 11.2),
         (-13.35, 8.85), (-18.25, 8.85)),
        ((0.45, 13.7), (4.67, 13.7), (5.33, 13.0), (5.1, 12.05), (4.0, 11.35), (4.9, 10.5), (4.67, 9.5), (3.95, 8.85), (-0.45, 8.85)),
        ((1.65, 12.55), (3.73, 12.55), (3.5, 11.9), (1.45, 11.9)), ((1.2, 10.8), (3.35, 10.8), (3.15, 10.0), (1.0, 10.0)),
        ((6.1, 13.7), (11.0, 13.7), (10.1, 8.8), (5.1, 8.8)), ((7.15, 12.55), (9.25, 12.55), (8.75, 10.05), (6.6, 10.05)),
        ((11.55, 13.7), (13.0, 13.7), (13.75, 12.4), (15.0, 13.7), (16.35, 13.7), (16.55, 12.8), (14.35, 11.25), (15.7, 9.4), (15.55, 8.8),
         (14.25, 8.8), (13.15, 10.1), (12.15, 8.65), (10.7, 8.65), (10.5, 9.4), (12.5, 11.25), (11.35, 13.0)))

COLOURS = dict(board="#DE3526", silk="#EDE6E4", black="#242428", plastic="#2E2E33", hole="#0C0C0E", edge="#A8704E", silver="#B0ADA3",
               solder="#BEBBB0", gold="#B98638", yellow="#E2B23A", red="#BC2438", blue="#1470C4", blue_dark="#0C4F92", button="#DAD8CE",
               ceramic="#DE9A26", drop="#B9741F", led="#57A970", card="#25429A", rubber="#1B1B1D", resistor="#2C86BE", tab="#ACA699")

ATLAS = 2048
REGIONS = dict(board=(0, 0, 1600, 1280), chip=(0, 1290, 628, 166), shell=(640, 1290, 394, 406), card=(1044, 1290, 300, 400),
               svideo=(1352, 1290, 196, 168), svface=(1352, 1466, 206, 180), dcface=(1566, 1290, 126, 154), encoder=(1566, 1452, 105, 143),
               port=(0, 1464, 446, 76), regulator=(454, 1464, 170, 212), switch=(1700, 1290, 98, 98), capend=(1700, 1396, 98, 98),
               coil=(1700, 1502, 98, 98), crystal=(0, 1548, 220, 92), ext=(228, 1548, 72, 200), sleeve=(308, 1700, 320, 200),
               chrome=(640, 1704, 256, 64), bands=(908, 1704, 256, 160), rcaface=(1176, 1704, 132, 132), lamp=(1320, 1704, 32, 64))
SWATCHES = {name: (1640 + 40 * (k % 10), 40 + 40 * (k // 10)) for k, name in enumerate(COLOURS)}

FPS = 30
LENGTH = 240                 # 8 s
