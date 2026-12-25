"""The Windows 9x card's set, which retro_pc.py builds (retro_pc_layout.py has the parts it shares with the DOS and
Windows 3.x cards' sets), and the timing its clip and its video (windows9x_screens.py, retro_pc_video.py) share. Plain
Python: Blender's Python imports it too.

A PC of about 1998: a clone's beige midi tower, a 15-inch monitor on its foot on the desk at its right, a 104-key
keyboard (the Windows and menu keys of the late 1990s) and a wheel mouse on its pad. The tower's front: a 24-speed CD-ROM drive with its tray over two blank bays, the 3.5-inch drive and the badge, in a pocket with curved
sides; under them a panel standing out of it with the slanting power and reset buttons, the two lights, the vents'
claws and the speed's sticker. The tower stands on the monitor's left: the focused card sways that way, bringing it
forward.

Millimetres: x from the tower's middle (left to right), y back from its front, z up from the desk. The screen's places
are in its 640 x 480 pixels.

The clip (frames at FPS; windows9x_screens.py draws the screen to it, frame for frame), the mouse moving as the pointer
does (pointer_path.py): the desktop (the still). The CD-ROM's eject button is pressed and its tray slides out; a CD (a
made-up game, Apex Circuit) appears over it tipped to show its label and drops into its well; the button again, and the
tray takes it in; the drive's light flickers, and the game's AutoPlay window comes up. The pointer clicks Play: the
screen goes black and the game loads, then the race: the road drawn in perspective, the coast behind it, the player's
car from behind, steered on the arrows (each going down as the car turns), up held all the way, rivals passed. ESC, and
the AutoPlay window again; the pointer clicks Exit. The eject button, the tray out, the CD lifted out and gone, the
button, the tray in; the pointer back to rest.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pointer_path as P  # noqa: E402
import retro_pc_layout as K  # noqa: E402

NAME = "Windows 9x"
YAW, PITCH = -13.0, 27.0

COLOURS = dict(case="#BDBAAF", bezel="#C2BFB3", bezel_dark="#8F8C82", door="#C2BFB3", monitor="#C1BCAE",
               stand="#B7B2A5",
               key="#D2CFC4", mod="#ABA79B", kbcase="#C0BCAF", kbwell="#2B2A27", drive="#C9C6BA", drive_dark="#B9B5A8",
               vent="#1B1B1A", gap="#4A4841", wheel="#6E6E6C", chrome="#A9ABAE", rubber="#1C1C1D", led_off="#2C2A22",
               lit_green="#5BE86A", lit_amber="#FFB43A", blue="#27337C", mouse="#CBC7BB", mouse_dark="#4C4A44",
               mouse_cord="#A8A498", pad="#2B2B33", cable="#A8A498", tray="#C9C6BA", tray_in="#2C2C30", disc="#C8CACF",
               dark="#1A1A1C")
SWATCHES = K.swatches(sorted(COLOURS))
PRINT_REGIONS = dict(kb_top=(0, 0, 1024, 376), mouse_top=(0, 390, 124, 93), pad=(136, 390, 464, 384),
                     cd=(616, 390, 400, 400))
FRONT_REGIONS = dict(front=(0, 0, 500, 976), badge=(520, 0, 256, 256), tray_top=(520, 270, 300, 412),
                     back=(840, 0, 176, 343))
MONITOR_REGIONS = dict(monitor=(0, 0, 1024, 964), label=(320, 280, 384, 244))
CD_LABEL = dict(art="apex-circuit", system="snes", stem="Apex Circuit (Europe)",
                line="WINDOWS 95/98 CD-ROM  ·  © 1998 ARCWAVE")

# ---- The tower -------------------------------------------------------------------------------------------------------
# A clone's midi tower, measured from a photograph of one by its drives: its front 193 x 376, bowed in plan; its bays in
# a pocket whose sides curve in to its foot, where it runs out; the panel under them standing out of the pocket; its
# buttons slanting ovals, blue; three claws of vents in each lower corner. (Places: a across, b down,
# from its top left.)
CASE = dict(w=193.0, h=376.0, d=425.0, feet=9.0, bezel=46.0, edge=3.0, bow=9.0)
POCKET = dict(left=[(23.2, 13.2), (17.5, 40.0), (14.0, 80.0), (12.2, 128.0), (13.2, 190.0), (18.6, 260.0),
                    (26.0, 310.0), (33.0, 350.0)],
              right=[(178.5, 13.2), (183.0, 60.0), (185.6, 110.0), (185.0, 165.0), (181.0, 220.0), (174.0, 280.0),
                     (164.0, 320.0), (152.0, 350.0)], deep=13.0)
LIP = [(22.0, 205.0), (40.0, 213.6), (58.0, 217.7), (82.0, 221.0), (104.0, 223.4), (128.0, 222.0), (152.0, 218.6),
       (166.0, 212.0), (174.0, 204.3)]           # the panel's top edge
FACE_Y = 6.0                                     # the pocket's floor, behind the front's corners
DOOR = 6.0                                       # how far the panel stands out of the pocket at its top edge


def lip(a):
    """How far down the panel's top edge is at a across."""
    points = [(-10.0, LIP[0][1])] + LIP + [(203.0, LIP[-1][1])]
    for (a0, b0), (a1, b1) in zip(points, points[1:]):
        if a <= a1:
            return b0 + (b1 - b0) * (a - a0) / (a1 - a0)
    return LIP[-1][1]


def surface(a, b):
    """The panel's y at a across, b down: out of the pocket at its top edge, one with the bowed front at its foot."""
    bow = -CASE["bow"] * math.sin(math.pi * a / CASE["w"])
    foot = POCKET["left"][-1][1]
    t = K.smooth((b - lip(a)) / (foot - lip(a))) if b < foot else 1.0
    return (FACE_Y - DOOR + bow * 0.4) * (1 - t) + bow * t


DRIVES = [("cdrom", 24.1, 13.8), ("blank525", 24.1, 56.4), ("blank525", 24.1, 99.0), ("floppy35", 22.6, 148.8),
          ("blank35", 22.6, 174.6)]
BADGE = (132.4, 160.0, 26.0, 26.0)
OVALS = [(148.0, 230.4, 31.0, 11.5, 2.2, "blue"), (145.0, 248.4, 21.0, 8.0, 1.6, "blue")]    # middle, size, out, colour
SLANT = 22.0                                     # how the ovals lean, degrees
LEDS = dict(power=(141.4, 261.0), hdd=(141.6, 270.6))
LED_LIT = dict(power="lit_green")
CLAWS = [((38.7, 320.7), (45.3, 356.0)), ((50.5, 334.4), (54.2, 360.0)), ((61.4, 349.4), (63.0, 363.0)),
         ((152.0, 316.6), (140.2, 356.5)), ((139.5, 332.6), (131.1, 360.0)), ((128.2, 347.8), (122.0, 362.0))]
STICKER = (152.0, 350.0, 22.0, 20.0)
# The CD-ROM drive's parts in the front's millimetres: its tray's front (a0, a1, b0, b1) and how it's made, its eject
# button (a0, a1, b0, b1) and its light.
TRAY = dict(front=(31.6, 164.6, 17.4, 34.0), depth=176.0, thickness=7.0, travel=150.0, well=72.0)
EJECT = (148.6, 160.6, 42.6, 47.6)
CD_LIGHT = (24.1 + 54.5, 13.8 + 31.7)
HDD_LIGHT = LEDS["hdd"]
LIGHT_PARTS = dict(cd_light=(CD_LIGHT[0], CD_LIGHT[1], 0.4 - FACE_Y, (5.0, 2.2), "lit_amber", False),
                   hdd_light=(HDD_LIGHT[0], HDD_LIGHT[1], 0.7 - surface(*HDD_LIGHT), (6.4, 2.8), "lit_amber", True))

# ---- The monitor, on the desk at the tower's right -------------------------------------------------------------------
# A clone's 15-inch one (sold as a Kelyx), from a photograph of its front and side, sized by its tube (a 15-inch one's
# window is 278 across).
MONITOR = dict(
    at=(296.0, 26.0, 0.0), stand=58.0, front=dict(w=361.0, h=300.0, r=5.0, drop=12.0, deep=66.0, edge=3.0),
    opening=dict(outer=(292.0, 214.0, 3.0), inner=(278.0, 208.0, 6.0), swell=2.0, z=154.0, recess=18.0, bulge=11.0),
    controls=[("round", x, 1.5, 9.0, 9.0, 0.0, 1.8) for x in (-22.0, -6.0, 10.5)]
    + [("rocker", 122.0, 12.0, 17.0, 11.0, 0.0, 2.4)],
    leds=[(102.0, 8.0, 1.8, "lit_green", 0.0)]
    + [(x, 4.0, 1.3, "led_off", 0.0) for x in (-88.0, -72.0, -55.0, -39.0)],
    icons=[(x, 10.0) for x in (-88.0, -72.0, -55.0, -39.0)] + [(x, 9.5) for x in (-22.0, -6.0, 10.5)],
    brand=(-140.0, 29.0, 43.0, 11.0, "ODYSSEY"),
    rear=[(64.0, 354.0, -2.0, 293.0, 16.0), (84.0, 336.0, 4.0, 284.0, 22.0), (86.0, 316.0, 6.0, 264.0, 14.0),
          (376.0, 270.0, 30.0, 222.0, 20.0)],
    ribs={"way": "across", "from": (108.0, 260.6), "to": (300.0, 233.0), "w": 210.0, "count": 18, "tall": 1.4,
          "slots": [(-98.0, -10.0), (10.0, 98.0)]},
    foot=dict(w=236.0, back=170.0, y=(16.0, 236.0), lip=8.0, crown=15.0, neck=48.0, bowl=70.0, top=-3.0, set=10.0))

# ---- The keyboard, the mouse and its pad -----------------------------------------------------------------------------
KEYBOARD = dict(kind="104", at=(142.0, -200.0), turn=0.0)
CABLES = [dict(name="cord", r=2.4, points=[(118.0, -33.0, 14.0), (112.0, -12.0, 3.0), (105.0, 40.0, 2.6),
                                            (106.0, 380.0, 2.6), (104.0, 432.0, 12.0), (102.0, 432.0, 120.0),
                                            (88.0, 433.0, 196.0), (62.0, 439.0, 211.0), (60.5, 420.0, 209.0)]),
          dict(name="video", r=3.4, points=[(296.0, 398.0, 116.0), (290.0, 428.0, 90.0), (200.0, 450.0, 40.0),
                                             (90.0, 450.0, 80.0), (40.0, 446.0, 126.0), (36.5, 420.0, 128.0)])]
MOUSE = dict(kind="wheel", at=(484.0, -114.0), turn=-5.0, pad=(484.0, -113.0), pad_turn=0.0,
             cord=[(6.0, 78.0, 4.0), (12.0, 130.0, 0.0), (18.0, 260.0, -1.0), (14.0, 420.0, -1.0), (-60.0, 530.0, -1.0),
                   (-250.0, 574.0, 10.0), (-380.0, 574.0, 110.0), (-423.5, 562.0, 188.0), (-423.5, 500.0, 188.0)])

# ---- The screen, in its pixels ---------------------------------------------------------------------------------------
TASKBAR = 452                         # the taskbar's top
ICONS = [("My Computer", "computer", (34, 34)), ("Recycle Bin", "bin", (34, 104)), ("Inbox", "inbox", (34, 174)),
         ("The Internet", "globe", (34, 244))]
LAUNCHER = (96, 70, 544, 398)         # Apex Circuit's AutoPlay window
BUTTONS = [("Play", (412, 168)), ("Install", (412, 214)), ("Explore CD", (412, 260)), ("Exit", (412, 334))]
BUTTON_SIZE = (120, 34)

# ---- The clip, in frames at FPS --------------------------------------------------------------------------------------
FPS = 30
CLICK = 4
EJECTS = (14, 64, 316, 368)           # the eject button pressed: the tray out, in, out, in
TRAY_MOVE = 14                        # frames the tray takes
CD_IN = (30, 38, 48, 58)              # the CD appears over the tray tipped; holds; levels; drops into the well
CD_OUT = (334, 340, 352)              # lifted out of the well; held up; gone
READ = (82, 106)                      # the drive's light flickering; AutoPlay comes up at its end
CLICK_PLAY = 126
LOADING = (130, 156)                  # the screen black, then the game's loading screen
RACE = (156, 278)                     # the race
QUIT = 278                            # ESC: AutoPlay again
CLICK_EXIT = 304
LENGTH = 392

REST = (500.0, 320.0)
GAIN = 9.0


def _path():
    play, exit_ = BUTTONS[0][1], BUTTONS[3][1]
    return P.Path([(0, REST, True), (108, REST, True), (CLICK_PLAY - 2, play, True), (CLICK_PLAY + 6, play, True),
                   (QUIT + 4, play, True), (CLICK_EXIT - 2, exit_, True), (CLICK_EXIT + 6, exit_, True),
                   (CLICK_EXIT + 34, REST, True), (LENGTH, REST, True)])


POINTER = _path()
CLICKS = [(CLICK_PLAY, CLICK_PLAY + CLICK), (CLICK_EXIT, CLICK_EXIT + CLICK)]


def mouse_offset(f):
    return P.mouse_offset(POINTER.at(f), REST, GAIN, MOUSE["turn"])


# The race: the road's curves by its distance (segments ahead), and the steering: the left or right arrow held as the
# car turns into each curve; up held all the way, ESC at the end.
CURVES = [(40, 70, 2.2), (120, 150, -2.6), (190, 220, 1.8)]     # (first segment, last, curvature)
SPEED = 2.2                                                      # segments a frame
STEER = [(176, 196, "right"), (210, 232, "left"), (246, 262, "right")]
PRESSES = dict(up=[(RACE[0] + 2, RACE[1] - 4)], esc=[(QUIT, QUIT + 2)],
               right=[(a, b) for a, b, k in STEER if k == "right"], left=[(a, b) for a, b, k in STEER if k == "left"])

LIGHTS = dict(cd_light=[(READ[0], READ[1], "flicker"), (LOADING[0], LOADING[1], "flicker")],
              hdd_light=[(LOADING[0] + 4, LOADING[1] - 2, "flicker")])


def lit(name, f):
    for f0, f1, mode in LIGHTS[name]:
        if f0 <= f < f1:
            return mode == "on" or (f // 2) % 5 not in (1, 3)
    return False


def tray(f):
    """How far the tray is out at frame f (mm): it slides out after the first and third ejects, in after the others."""
    out = 0.0
    for k, at in enumerate(EJECTS):
        if f < at + 2:
            break
        t = K.smooth(K.phase(f, at + 2, at + 2 + TRAY_MOVE))
        out = t if k % 2 == 0 else 1 - t
    return TRAY["travel"] * out


def eject(f):
    """The eject button's travel at frame f (mm towards the viewer): pressed in at each eject."""
    return -1.0 * K.pressed(f, [(at, at + 3) for at in EJECTS])


HOVER = (78.0, 38.0)                 # where the CD is shown over the tray: in front of its well, above it
CLEAR = 5.0                          # how much higher it goes on the way, its edge clear of the tray as it tips


def cd(f):
    """The CD's pose at frame f, from its seat in the tray's well (it rides the tray): dict(y, z, pitch, scale)."""
    a, b, c, d = CD_IN
    o0, o1, o2 = CD_OUT
    if f < a or f >= o2:
        return dict(scale=0.0)
    if f < b:
        return dict(z=HOVER[1], y=-HOVER[0], pitch=40.0, scale=K.back_out(K.phase(f, a, b), 1.4))
    if f < c:
        return dict(z=HOVER[1] + 2.0 * K.smooth(K.phase(f, b, c)), y=-HOVER[0], pitch=40.0)
    if f < d:
        t = K.smooth(K.phase(f, c, d))
        return dict(z=(HOVER[1] + 2.0) * (1 - t) + CLEAR * math.sin(math.pi * t), y=-HOVER[0] * (1 - t),
                    pitch=40.0 * (1 - t) ** 1.5)
    if f < o0:
        return dict(z=0.8 * K.smooth(K.phase(f, d, d + 2)) * (1 - K.smooth(K.phase(f, d + 2, d + 5))))
    if f < o1:
        t = K.smooth(K.phase(f, o0, o1))
        return dict(z=HOVER[1] * t + CLEAR * math.sin(math.pi * t), y=-HOVER[0] * t, pitch=36.0 * t ** 1.5)
    t = K.phase(f, o1, o2)
    return dict(z=HOVER[1] + 12.0 * K.ease_out(t), y=-HOVER[0], pitch=36.0, scale=1 - K.ease_in(t))
