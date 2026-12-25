"""The DOS card's set, which retro_pc.py builds (retro_pc_layout.py has the parts it shares with the Windows 3.x and 9x
cards' sets), and the timing its clip and its video (dos_screens.py, retro_pc_video.py) share. Plain Python: Blender's
Python imports it too.

A PC of about 1991: a 386 desktop in the AT case of the time's clones, a 14-inch VGA monitor on its tilt-and-swivel foot
on top, and a 101-key keyboard in front. The case's front: under its lid's lip, on the left a framed panel with the
badge, the keylock, RESET, TURBO and the three lights over seven louvres, and beside them a door with the turbo display
reading 33 (MHz) in red segments; on the right drive B, a 5.25-inch one with its lever, over drive A, a 3.5-inch one in
a 5.25-inch bay's frame, and a blank.

Millimetres: x from the case's middle (left to right), y back from its front, z up from the desk. A front's
places are (a, b): a across from its left edge, b down from its top.

The clip (frames at FPS; dos_screens.py draws the screen to it, frame for frame): the screen is a file commander at
C:\\GAMES (the still). A 3.5-inch floppy (a made-up game, Rotorstorm) appears in front of drive A tipped to show its
label, levels at the slot and slides in, and the eject button pops out; `a:` is typed on the commander's command line,
each key going down as its character appears (SHIFT with ; for the colon), and ENTER: the drive's light comes on and the
panel lists A:\\; `rotor` and ENTER: the screen clears, the light flickers while the game loads, and its title comes up
in VGA's 256 colours; ENTER, and the game is played on the arrows and the space bar; ESC: its goodbye screen, then the
commander again (the hard disk's light flickers as it reloads); the eject button is pressed and the floppy comes out
and goes; `c:` and ENTER, and the panel is back at C:\\GAMES, the first frame.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retro_pc_layout as K  # noqa: E402

NAME = "DOS"
YAW, PITCH = -14.0, 26.0

COLOURS = dict(case="#C2B79C", bezel="#C9BEA2", bezel_dark="#958A6E", monitor="#C2B9A3", stand="#B8AF99",
               key="#CFCAB9", mod="#A09886", kbcase="#BDB5A0", kbwell="#2B2925", drive="#A59E8B",
               drive_dark="#9F9884", lever="#C3BCA8",
               vent="#1B1A18", gap="#4A4435", wheel="#77736A", chrome="#A9ABAE", rubber="#1C1C1D", led_off="#23301F",
               lit_green="#5BE86A", lit_amber="#F0B23A", lit_red="#FF4A2E", disk="#2A2D33", shutter="#A6A9AE",
               cable="#A29B88", dark="#1A1A1C")
SWATCHES = K.swatches(sorted(COLOURS))

# Three atlases (retro_pc_print.py): `print` (the keyboard from above, the floppy's two sides), `front` (the case's
# front, its badge) and `monitor` (the monitor's front). A region is (x, y, width, height) in pixels.
PRINT_REGIONS = dict(kb_top=(0, 0, 1024, 435), floppy=(0, 448, 240, 251), floppy_under=(256, 448, 240, 251))
FRONT_REGIONS = dict(front=(0, 0, 1024, 346), badge=(0, 358, 256, 256), back=(268, 358, 740, 250))
MONITOR_REGIONS = dict(monitor=(0, 0, 1024, 974), label=(320, 280, 384, 244))

# The floppy's label: the made-up game's logo from the library, its publisher on the band, its lines under the logo.
FLOPPY_LABEL = dict(system="megadrive", stem="Rotorstorm (Europe)", publisher="ARCWAVE", band="#4E5B2E",
                    lines=["ROTORSTORM", "PC VGA  ·  Disk 1 of 1  ·  © 1992"])

# ---- The case --------------------------------------------------------------------------------------------------------
# An AT desktop of about 1991 (sold by Bond as the A333CD), measured from a photograph of one by its drives: its lid's
# lip over a framed panel on the left (the badge, the controls, seven louvres, a door) and three 5.25-inch bays on the
# right beside a post. The turbo display on the door is other clones' of the time. Places: a across, b down, from the
# front's top left.
CASE = dict(w=438.0, h=148.0, d=420.0, feet=7.0, bezel=30.0, edge=2.5)
LID = dict(h=7.0, out=5.0)                      # the lid's lip, along the front's top, standing out
PANEL = dict(at=(0.0, 10.0, 263.0, 129.0), out=5.0, inner=(12.0, 23.0, 237.0, 105.0), deep=4.0)
RIB = (187.0, 23.0, 8.0, 105.0)                 # a post between the louvres and the door
DOOR = (195.6, 23.6, 53.0, 103.8)
POST = (413.0, 10.0, 25.0, 128.0)
CONTROLS = (76.0, 32.5, 99.0, 26.0)             # the controls' panel
BADGE = (26.0, 32.5, 27.0, 27.0)
KEYLOCK = (91.0, 47.0)
BUTTONS = [("round", 114.6, 47.6, 13.4, 13.4, 1.8, "bezel"), ("round", 138.4, 47.6, 13.4, 13.4, 1.8, "bezel")]
LEDS = dict(power=(154.0, 36.8), turbo=(154.0, 45.4), hdd=(154.0, 54.0))
LED_LIT = dict(power="lit_green", turbo="lit_amber")
DISPLAY = (201.0, 32.5, 42.0, 24.0, "33")
LOUVRES = dict(a=(24.0, 174.0), b=(70.0, 118.0), count=7)
DRIVES = [("floppy525", 266.0, 9.4), ("adapter35", 266.0, 51.0), ("blank525", 266.0, 92.6)]
DRIVE_A = (266.0 + 21.5, 51.0 + 9.6)            # the 3.5-inch drive's face (101.6 x 25.4): its top left
DRIVE_Y = 0.8                                   # and how far back it is
SLOT = (DRIVE_A[0] + 4.8, DRIVE_A[0] + 96.8, DRIVE_A[1] + 5.2, DRIVE_A[1] + 9.8)     # its slot: a0, a1, b0, b1
EJECT = 2.5                                     # how far its eject button stands out with a disk in
HDD_LIGHT = LEDS["hdd"]

# ---- The monitor -----------------------------------------------------------------------------------------------------
# KFC's CK-1428G, a 14-inch VGA one, from photographs of its front, its back and its controls, sized by its tube (a
# 14-inch one's window is 264 across): a trough across its whole front, its thumb wheels in a notch under a lip.
MONITOR = dict(
    at=(-22.0, 24.0, 155.0), stand=74.0, front=dict(w=330.0, h=274.0, r=14.0, drop=0.0, deep=40.0, edge=5.0),
    opening=dict(outer=(323.0, 214.0, 2.0), inner=(264.0, 199.0, 10.0), swell=3.0, z=140.0, recess=32.0, bulge=11.0),
    chin=dict(w=280.0, h=24.0, set=12.0, deep=150.0, r=8.0, notch=(-91.0, 78.0, 6.0),
              wheels=[(x, -16.6, 10.0, 15.0) for x in (-70.0, -42.0, -15.0, 12.0, 39.0, 65.0)]),
    controls=[("rocker", 101.0, -12.0, 17.0, 10.0, 12.0, 2.6)],
    leds=[(83.0, -12.0, 1.7, "lit_green", 12.0)],
    icons=[(x, -11.5) for x in (-70.0, -42.0, -15.0, 12.0, 39.0, 65.0)],
    brand=(-133.0, 15.0, 41.0, 13.0, "ODYSSEY"),
    rear=[(39.0, 318.0, -20.0, 262.0, 14.0), (345.0, 300.0, -8.0, 176.0, 16.0)],
    ribs={"way": "across", "from": (62.0, 255.5), "to": (316.0, 184.1), "w": 236.0, "count": 26, "tall": 1.6,
          "slots": [(-96.0, -14.0), (14.0, 96.0)]},
    foot=dict(w=199.0, back=140.0, y=(24.0, 204.0), lip=11.0, crown=17.0, neck=50.0, bowl=64.0, top=-23.5, set=14.0))

# ---- The keyboard: its front's middle on the desk, turned ------------------------------------------------------------
KEYBOARD = dict(kind="m", at=(-14.0, -238.0), turn=1.5)
CABLES = [dict(name="cord", r=2.6, points=[(-160.0, -32.0, 14.0), (-172.0, -16.0, 4.0), (-206.0, -9.0, 3.0),
                                            (-238.0, 30.0, 3.0), (-240.0, 380.0, 3.0), (-206.0, 430.0, 4.0),
                                            (-90.0, 440.0, 24.0), (-39.0, 438.0, 41.0), (-39.0, 416.0, 41.0)]),
          dict(name="video", r=3.4, points=[(50.0, 366.0, 250.0), (56.0, 398.0, 244.0), (110.0, 436.0, 180.0),
                                             (172.0, 442.0, 122.0), (184.0, 434.0, 112.0), (184.0, 416.0, 112.0)])]

# ---- The clip, in frames at FPS --------------------------------------------------------------------------------------
FPS = 30
PER_KEY = 4                       # frames between typed characters
DISK_IN = (12, 20, 30, 44, 52)    # appears tipped; holds; levels at the slot; slides in; seated
TYPE_A = 58                       # "a:" typed, then ENTER
READ_A = (72, 88)                 # drive A's light: the commander reads its directory
TYPE_GAME = 94                    # "rotor" typed, then ENTER
LOADING = (118, 150)              # the screen black, the loader's line, drive A's light flickering
TITLE = 150                       # the game's title (VGA), fading in
START = 178                       # ENTER: the game starts
PLAY = (184, 286)                 # flown on the arrows, fired on the space bar
QUIT = 286                        # ESC: the goodbye screen
BACK = 314                        # the commander again, the hard disk's light flickering
EJECT_AT = 322                    # the eject button: the floppy pops out, and goes
TYPE_C = 346                      # "c:" typed, then ENTER: C:\GAMES again
BLINK = 8                         # the cursor's frames on, then off; it starts on at each keystroke


def typed(text, at):
    """[(frame, character)]: text typed from frame at, PER_KEY frames apart, then ENTER ("\\n")."""
    return [(at + k * PER_KEY, ch) for k, ch in enumerate(text)] + [(at + len(text) * PER_KEY + 2, "\n")]


TYPING = typed("a:", TYPE_A) + typed("rotor", TYPE_GAME) + typed("c:", TYPE_C)
LENGTH = TYPING[-1][0] + 2 * BLINK   # the cursor's blink comes round to on as the clip loops, as it starts

# The game: the gunship's height on the screen (VGA's 320 x 200 pixels) at its frames, eased between them; the up and
# down arrows held while it climbs and dives; the space bar's shots; the right arrow held all the way.
HELI = [(184, 96.0), (198, 96.0), (210, 70.0), (228, 70.0), (242, 112.0), (258, 112.0), (270, 86.0), (286, 86.0)]
FIRE = (194, 216, 248, 272)       # a rocket each, at a gunship coming in at the gunship's height
FLIGHT = 10                       # frames a rocket flies to its target

# The keys the clip presses: {key name: [(down, up)]} (retro_pc_layout.keys()'s names).
_CHARS = {"a": "a", ":": "semicolon", "r": "r", "o": "o", "t": "t", "c": "c", "\n": "enter"}


def presses():
    out = {}
    for f, ch in TYPING:
        out.setdefault(_CHARS[ch], []).append((f, f + 2))
        if ch == ":":
            out.setdefault("lshift", []).append((f - 3, f + 4))
    out["enter"].append((START, START + 2))
    out["esc"] = [(QUIT, QUIT + 2)]
    out["space"] = [(f, f + 2) for f in FIRE]
    out["right"] = [(PLAY[0] + 2, PLAY[1] - 4)]
    for (f0, a), (f1, b) in zip(HELI, HELI[1:]):
        if b != a:
            out.setdefault("up" if b < a else "down", []).append((f0, f1))
    return out


PRESSES = presses()

# The lights the clip turns on: drive A's (green) and the hard disk's (red), {name: [(f0, f1, "on" or "flicker")]}.
LIGHTS = dict(a_light=[(READ_A[0], READ_A[1], "on"), (LOADING[0], LOADING[1] - 4, "flicker")],
              hdd_light=[(LOADING[0] - 2, LOADING[0] + 4, "flicker"), (BACK, BACK + 12, "flicker")])


# The lights' beads: {name: (a, b, out, (w, h), colour, round)}: their middles on the case's front, how far in front of
# it their face is, their size.
LIGHT_PARTS = dict(a_light=(DRIVE_A[0] + 27.5, DRIVE_A[1] + 18.8, 0.0, (5.6, 2.0), "lit_green", False),
                   hdd_light=(HDD_LIGHT[0], HDD_LIGHT[1], 1.2, (4.0, 4.0), "lit_red", True))


def lit(name, f):
    for f0, f1, mode in LIGHTS[name]:
        if f0 <= f < f1:
            return mode == "on" or (f // 2) % 5 not in (1, 3)
    return False


# The floppy's and the eject button's moves, from their seats in drive A, in the set's millimetres and degrees.
OUT_Y, LIFT, TIP = 130.0, 46.0, 38.0   # where the floppy appears: in front of its seat, above it, tipped to the viewer
MOUTH = K.FLOPPY["size"][1] + 1.0      # its trailing edge at the slot's lips when it's this far out
POP = 28.0                             # how far the spring pushes it out when it's ejected


def disk(f):
    """The floppy's pose at frame f: dict(y, z, pitch, scale) from its seat (hidden there at rest)."""
    a, b, c, d, e = DISK_IN
    o = EJECT_AT
    if f < a or f >= o + 26:
        return dict(scale=0.0)
    if f < b:
        return dict(y=-OUT_Y, z=LIFT, pitch=TIP, scale=K.back_out(K.phase(f, a, b), 1.4))
    if f < c:
        return dict(y=-OUT_Y, z=LIFT + 2.0 * K.smooth(K.phase(f, b, c)), pitch=TIP)
    if f < d:
        t = K.smooth(K.phase(f, c, d))
        return dict(y=-OUT_Y + (OUT_Y - MOUTH) * t, z=(LIFT + 2.0) * (1 - t), pitch=TIP * (1 - t))
    if f < e:
        return dict(y=-MOUTH * (1 - K.smooth(K.phase(f, d, e))))
    if f < o + 2:
        return dict(y=1.0 * K.smooth(K.phase(f, e, e + 3)) * (1 - K.smooth(K.phase(f, e + 3, e + 6))))
    if f < o + 8:
        return dict(y=-POP * K.back_out(K.phase(f, o + 2, o + 8), 1.6))
    if f < o + 20:
        t = K.smooth(K.phase(f, o + 8, o + 20))
        return dict(y=-POP - (OUT_Y - POP) * t, z=LIFT * t, pitch=TIP * t)
    t = K.phase(f, o + 20, o + 26)
    return dict(y=-OUT_Y, z=LIFT + 10.0 * K.ease_out(t), pitch=TIP, scale=1 - K.ease_in(t))


def eject(f):
    """The eject button's travel out of its rest at frame f (mm, towards the viewer): out while a floppy is in,
    pressed home to eject it."""
    seated = K.smooth(K.phase(f, DISK_IN[4] - 1, DISK_IN[4] + 2)) * (1 - K.smooth(K.phase(f, EJECT_AT, EJECT_AT + 2)))
    return EJECT * seated - 0.8 * K.pressed(f, [(EJECT_AT, EJECT_AT + 3)])
