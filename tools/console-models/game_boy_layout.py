"""The Game Boy's and Game Boy Color's measurements, shared by game_boy_print.py (which draws their printing and their
screens), game_boy_video.py (which draws their cards' videos), game_boy_shell.py (their cases) and game_boy.py (which
builds them). Plain Python: Blender's Python imports it too.

Two handhelds, standing up and facing the viewer in handheld.py's frame: millimetres, x from the middle (left to
right), z up from the bottom edge, y back from the face (0) to the back (DEPTH).

- `gb`: the original Game Boy, DMG-01 (1989), 90 x 148 x 32 mm (Nintendo's size). The plan is a straight photograph's
  (Commons, "Nintendo Game Boy DMG-01-0246": only measured) and Evan-Amos's "Game-Boy-FL", "-FR" and "Game-Boy-Original"
  (public domain): patches of the straight one were found in the others and in three more of its set, and one adjustment
  solved every camera with the face's plane, to about 0.3 mm. Each photograph was then redrawn square on, on the face and
  on each side: the seam 15 mm back all round, the groove across the face and round the sides under the top strip, the
  strip's two cuts, the 13 ribs of the back half, the wheels' and sockets' places. Where the two views from the left and
  the right disagree gives a part's height: B, A and the D-pad stand 1.6 mm off the face, SELECT and START level with it.
- `gbc`: a Game Boy Color, CGB-001 (1998), in Dandelion, 78 x 133.5 x 27.4 mm (Nintendo's). The plan is off straight
  photographs of a yellow one and of a purple one ("Game-Boy-Color-Yellow" and "-Purple", public domain), which agree to
  about 1 mm; the sides, the top and
  the back are read off Evan-Amos's four of a purple one (public domain): the power switch in the right side, the volume
  wheel and the link port in the left, four ridges on each, the infrared window at the left of the top. Its face is flat
  between two lines 26.5 mm either side of the middle and above a bowed one near the foot, and falls away outside them.

Each card has two textures besides its screen's: the print (ATLAS, REGIONS: the face, the back, the ends, the top and
the bottom, each seen square on; the D-pad's top and the Color's buttons' letters; and swatches, each a block's middle)
and the cartridge's (CART_ATLAS, CART_REGIONS: its label side and its other side). A region is (x, y, width, height) in
pixels.

The lens is the card's screen: a `video` material across the whole of it (the lens's box), its window sunk to the LCD
behind it; its texture the lens switched off, and its video (game_boy_video.py) the lens through the focused clip, frame
for frame: the light, the LCD at two video pixels a dot (LCD_PX: where its 320 x 288 block is in the video's VIDEO
pixels), the lens's printing round it.

The focused clip's timing (TIMING, frames at FPS) is shared by game_boy.py and game_boy_video.py.
"""

import math
import os
import re

FPS = 30
LENGTH = 300                      # 10 s

PRINT_ATLAS = 1024
CART_ATLAS = (1024, 512)


def _arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


def rounded_rect(x0, x1, z0, z1, radii, bow=0.0, n=8):
    """A rectangle's outline (x, z), anticlockwise from its bottom edge, its corners rounded (radii: bottom left, bottom
    right, top right, top left; a corner's points scale with its radius), its bottom edge bowed down by bow in the
    middle."""
    bl, br, tr, tl = radii

    def steps(r):
        return max(2, int(round(n * max(1.0, r / 4.0) ** 0.5)))
    pts = _arc(x1 - br, z0 + br, br, -90.0, 0.0, steps(br))
    pts += _arc(x1 - tr, z1 - tr, tr, 0.0, 90.0, steps(tr))
    pts += _arc(x0 + tl, z1 - tl, tl, 90.0, 180.0, steps(tl))
    pts += _arc(x0 + bl, z0 + bl, bl, 180.0, 270.0, steps(bl))
    if bow:
        # The bottom edge, from the bottom left corner's end to the bottom right's start, sagging bow at its middle.
        a, b = x0 + bl, x1 - br
        sag = [(a + (b - a) * k / 12, z0 - bow * math.sin(math.pi * k / 12)) for k in range(1, 12)]
        pts = pts + sag
    return pts


# Where each view of a console is in its print atlas.
VIEWS = dict(back=(600, 4, 276, 454), right=(884, 4, 134, 592), left=(600, 466, 98, 454), top=(706, 604, 306, 109),
             bottom=(706, 722, 306, 109), dpad=(706, 840, 124, 124), btn_a=(838, 840, 80, 80), btn_b=(926, 840, 80, 80))

MODELS = {
    "gb": dict(
        name="Game Boy",
        width=90.0, height=148.0, depth=30.0,     # to the back's flat: the label panel stands off it
        corners=(4.5, 21.3, 5.0, 5.0),            # bottom left, bottom right, top right, top left
        # The edges: how far in the face's rounding starts and how far back it goes; wider round the big corner; the back's.
        edge=dict(front=3.0, deep=3.0, corner=7.5, back=9.0),
        seam=15.0,
        groove=dict(z=140.4, half=0.65, deep=0.8, cuts=38.2),               # under the top strip, and the strip's two cuts
        ribs=dict(z=(25.2, 76.4), count=13, deep=0.9),
        # The lens: its box and corners, its front's height off the face, the recess round it, the LCD behind it.
        lens=dict(rect=(-38.06, 38.07, 78.4, 135.9), radii=(2.5, 11.0, 2.5, 2.5), bow=0.0, up=0.0, recess=1.9, gap=0.3,
                  lcd=1.7),
        window=(-24.3, 23.9, 85.1, 128.7),
        led=dict(at=(-32.4, 113.8), r=1.2),
        dpad=dict(at=(-26.1, 47.5), arm=21.2, width=7.7, out=1.6, hole=(11.25, 4.2), dimple=2.7),
        buttons=dict(b=(18.6, 46.0), a=(33.0, 52.7), r=5.3, hole=5.85, out=1.7),
        pills=dict(select=(-12.0, 25.8), start=(3.2, 25.8), size=(11.0, 3.5), slant=24.0, out=0.1, dish=(1.3, 0.8)),
        speaker=dict(first=(14.95, 9.65), step=(4.43, 2.45), count=6, length=14.0, width=1.75, slant=-66.3, deep=1.5),
        switch=dict(x=-34.0, y=(17.5, 21.5), size=(5.0, 2.0), travel=6.0),   # its OFF place; y its front and back
        wheels=[dict(side=1, z=98.5, r=7.0, out=0.7, y=(15.4, 19.6)), dict(side=-1, z=102.2, r=7.0, out=0.3, y=(8.0, 11.0))],
        bay=dict(x=(-30.0, 30.0), z0=121.0, deep=9.2),                       # the cartridge's open bay, from the back
        panel=dict(rect=(-34.7, 34.7, 77.4, 120.9), out=0.8),                # the label panel standing off the back
        cover=dict(rect=(-31.6, 31.6, 4.2, 65.3), tab=(-8.6, 8.6, 65.3, 77.0)),
        racetracks=dict(power=(-25.7, 144.0, 17.2, 3.7), phones=(-4.3, 4.8, 14.1, 3.8)),
        cart=dict(kind="dmg", size=(57.0, 65.0, 8.0), protrudes=1.0, back=0.5),
        colours=dict(case="#DDDAC9", lens="#7F7D88", wall="#8C8B90", lcd_off="#8E9660", led_off="#43282A",
                     led_lit="#FF3424", navy="#30308E", magenta="#A0205E", stripe_navy="#2D2F8C", ab="#A41C5C",
                     dpad="#1F2022", rubber="#97949B", slot="#1A1A1B", cart="#A3A1A6", wheel="#2C2B2F", port="#2A2A2E",
                     gap="#9A98A0", sticker="#C9CAD6"),
        # The video: the lens's box at two video pixels a dot; the LCD's 320 x 288 block in it.
        video=(518, 392), lcd_px=(98, 54, 320, 288),
        print_regions=dict(VIEWS, face=(4, 4, 584, 960)),
        made_up=("Kaleidrop (Europe)", "megadrive"),
        code="DMG-KDP-EUR",
    ),
    "gbc": dict(
        name="Game Boy Color",
        width=78.0, height=133.5, depth=21.4,
        corners=(10.0, 10.0, 4.0, 4.0), bow=2.6,
        edge=dict(front=2.6, deep=2.8, corner=2.6, back=8.4),
        seam=12.0,
        # The face: flat between the two lines (across either side of the middle) and above the bowed one (from side to
        # middle), falling this far outside them by its edge.
        face=dict(across=26.5, foot=(15.4, 13.0), r=4.0, fall=1.5),
        ridges=dict(z=(108.3, 112.4, 116.5, 120.6), out=0.7, half=1.0),
        lens=dict(rect=(-34.1, 34.1, 66.9, 127.6), radii=(3.8, 3.8, 1.8, 1.8), bow=2.0, up=0.35, recess=2.2, gap=0.25,
                  lcd=1.4),
        window=(-22.6, 22.4, 80.6, 120.3),
        led=dict(at=(-31.2, 108.3), r=0.95),
        dpad=dict(at=(-22.8, 45.7), arm=18.6, width=6.5, out=1.5, hole=(9.85, 3.75), dimple=1.9),
        buttons=dict(b=(13.3, 43.0), a=(27.5, 47.7), r=4.4, hole=4.85, out=1.7),
        pills=dict(select=(-6.0, 23.2), start=(5.5, 23.2), size=(6.9, 2.7), slant=0.0, out=0.5, dish=(1.0, 0.5)),
        speaker=dict(at=(25.6, 15.5), r=8.6, pitch=2.3, hole=0.55),
        # In the right side: its z when OFF, how far it slides up; the slot it slides in.
        switch=dict(z=93.5, y=(8.4, 11.4), size=(6.0, 1.1), travel=5.0, slot=(88.8, 103.8)),
        wheels=[dict(side=-1, z=86.0, r=6.0, out=0.9, y=(7.4, 10.6))],
        port=dict(z=(95.0, 105.6), y=(7.0, 14.0), out=1.3),
        window_ir=dict(x=(-30.0, -17.0), y=(2.9, 8.6)),
        bay=dict(x=(-30.0, 30.0), z0=113.0, deep=8.6),
        bulge=dict(rect=(-31.0, 31.0, 9.0, 70.0), out=6.0, r=6.0),             # the batteries' bulge on the back
        rails=dict(x=(30.5, 35.5), z=(70.0, 113.0), out=1.2),                  # the shoulders either side of the bay's foot
        cart=dict(kind="dmg", size=(57.0, 65.0, 8.0), protrudes=4.0, back=0.4),
        colours=dict(case="#F9CA30", lens="#14161B", wall="#6A6C70", frame="#2A2C33", lcd_off="#9EA096", led_off="#4A2326",
                     led_lit="#FF3A30", logo="#8E9CA8", dark="#1E1F23", slot="#33280C", cart="#26272B", wheel="#2E2F34",
                     port="#24252A", gap="#8A6E1C"),
        video=(488, 452), lcd_px=(84, 58, 320, 288),
        print_regions=dict(VIEWS, face=(4, 4, 562, 960)),
        made_up=("Ghoulish Gus (Europe)", "megadrive"),
        code="DMG-GHG-EUR",
    ),
}

# Plain colours: blocks of the print atlas, each SWATCH pixels square, named by their middles.
SWATCH = 32
SWATCH_NAMES = ("case", "lens", "wall", "gap", "dark", "ab", "rubber", "slot", "wheel", "port", "deep", "cart", "cart_edge",
                "metal")
SWATCHES = {name: (24 + 40 * k, 996) for k, name in enumerate(SWATCH_NAMES)}

# The cartridge: the Game Boy's (57 x 65 x 8 mm, its corner cut), its label side seen looking at it (the console's
# back), and its other side.
CART_REGIONS = dict(label=(0, 0, 440, 502), front=(452, 0, 300, 342))
CART_SWATCHES = {"cart": (800, 40), "edge": (850, 40), "pins": (900, 40)}

# ---- How it stands, and the light baked into its plastic -------------------------------------------------------------
YAW = -24.0          # degrees about the vertical: its right end comes towards the viewer, as in Evan-Amos's portrait of it
PITCH = 8.0          # degrees about the horizontal: seen a little from above
LAMPS = (((-0.42, -0.74, 0.52), 0.50, 1.3), ((0.10, -0.10, 0.99), 0.30, 1.4), ((0.90, -0.42, 0.10), 0.10, 1.0),
         ((0.0, 0.95, 0.31), 0.24, 1.0))                                             # the last for its back, when it's turned round
AMBIENT, LEVEL = 0.46, 1.14


def plastic(n):
    """How much of its colour the case shows where it faces n, one of the card's own directions."""
    return min(1.0, LEVEL * (AMBIENT + sum(power * max(0.0, sum(p * q for p, q in zip(n, lamp))) ** sharp
                                           for lamp, power, sharp in LAMPS)))


def lens_outline(kind, grow=0.0):
    lens = MODELS[kind]["lens"]
    x0, x1, z0, z1 = lens["rect"]
    return rounded_rect(x0 - grow, x1 + grow, z0 - grow + lens["bow"], z1 + grow, [r + grow for r in lens["radii"]],
                        bow=lens["bow"])


def cart_outline(size, inset=0.0):
    """The Game Boy cartridge seen from the console's front (x right, z up, from its bottom edge), its top left corner
    cut, moved in by inset."""
    w, h, _ = size
    x0, x1, z0, z1, cut = -w / 2 + inset, w / 2 - inset, inset, h - inset, 4.5
    return ([(x0 + 1.0, z0), (x1 - 1.0, z0)] + _arc(x1 - 1.0, z0 + 1.0, 1.0, -90.0, 0.0, 3)[1:]
            + [(x1, z1 - 1.0)] + _arc(x1 - 1.0, z1 - 1.0, 1.0, 0.0, 90.0, 3)[1:]
            + [(x0 + cut, z1), (x0, z1 - cut)] + _arc(x0 + 1.0, z0 + 1.0, 1.0, 180.0, 270.0, 3)[:-1])


def lettering(name):
    """A word of the consoles' own, from game_boy_lettering.svg: its outlines, (x, z) in millimetres on the face."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game_boy_lettering.svg")
    with open(path, encoding="utf-8") as f:
        drawn = re.search(rf'<path id="{name}"[^>]* d="([^"]+)"', f.read()).group(1)
    return [[(float(x), -float(y)) for x, y in (p.split(",") for p in part.split())] for part in drawn.replace("z", "").split("M")[1:]]


# ---- The focused clip's timing (frames) ------------------------------------------------------------------------------
# The cartridge appears above the slot, its label towards the viewer; hovers; turns round; drops in and settles. The
# switch slides ON and the light comes on with the LCD; the boot; the game's title, START; play; the switch slides OFF
# and the picture fades; the cartridge rises out and goes.
TIMING = {
    "gb": dict(appear=(6, 14), turn=(36, 50), drop=(50, 62), switch_on=(70, 75), power=75, boot=(82, 128),
               handover=150, title=156, start=184, play=196, switch_off=(264, 269), lcd_off=(269, 277),
               out=(278, 290), gone=(290, 298)),
    "gbc": dict(appear=(6, 14), turn=(36, 50), drop=(50, 62), switch_on=(70, 75), power=75, boot=(80, 128),
                handover=146, title=152, start=182, play=194, switch_off=(264, 269), lcd_off=(269, 277),
                out=(278, 290), gone=(290, 298)),
}

# The game's moves, frames after `play`: the buttons pressed and the D-pad's directions held, as (frame, length).
MOVES = {
    "gb": dict(left=[(10, 4), (18, 4)], down=[(30, 5)], a=[24], b=[60]),
    "gbc": dict(right=[(4, 62)], a=[16, 46], b=[30]),
}
