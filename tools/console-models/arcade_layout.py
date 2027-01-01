"""The arcade cards' measurements: the cabinets, and what each card shows. Shared by arcade_print.py (which draws each
card's printing and screens) and arcade.py (which builds it). Plain Python: Blender's Python imports it too.

An arcade system is a board, played in cabinets, so its card is a cabinet typical of it (CARDS): its marquee (or its
POP sign, or its control panel's front) names the board, and its screen plays one of tools/made-up-games's arcade games
(made up: no real game's art) from start-up to a credit's play. Millimetres: x from the cabinet's middle (left to
right), y back from the control panel's front edge, z up from the floor.

A cabinet (CABINETS) is one of two kinds:
- `upright`: an American upright: two side panels (`outline`, their side outline (y, z), anticlockwise seen from the
  right; `side` thick, edged with T-moulding) and the body between them (`body`, its own outline, its front faces set
  back between the panels);
- `candy`: a Japanese candy cabinet, one rounded body across its whole width (`body`), its sides printed.
Either way the control panel is a box of its own (`panel`) standing out in front, its plan's front corners cut
(`corner`) or rounded (`round`). The body's front faces are named by their spans ((y, z) to (y, z)): the marquee and
the speaker panel (top, foot), the bezel's slope (foot, top: the monitor's recess cut into it, a CRT's curved glass
set in), the lower front (foot, top); `spans` paints others a swatch. `tops` are boxes standing on the cabinet (a
marquee's lightbox, a POP sign), their fronts printed. Each cabinet names its monitor's glass as a 4:3 game
shows it; a vertical game turns it (glass()).

Three textures a card: `<card>_print.png` (PRINT_ATLAS square, PRINT_REGIONS: the marquee, the speakers, the control
panel's overlay, the lower front, the bezel's art, a POP sign, the control panel's front strip; swatches),
`<card>_side.jpg` (SIDE_PX: the side art, the side outline's bounds fitted to it, seen from the right) and
`<card>_media.jpg` (the screens, media_regions()). A region is (x, y, width, height) in pixels.
"""

import math

FPS = 30
LENGTH = 240                 # 8 s

PRINT_ATLAS = 1024
PRINT_REGIONS = dict(marquee=(0, 0, 1024, 232), speakers=(0, 240, 1024, 112), panel=(0, 360, 1024, 300),
                     front=(0, 668, 392, 300), bezel=(400, 668, 400, 300), pop=(808, 668, 216, 300),
                     strip=(0, 976, 400, 48))
SWATCH_NAMES = ("case", "side", "moulding", "black", "metal", "dark", "coin", "white", "red", "red_lit", "b1", "b2",
                "b3", "b4", "start", "start_lit", "ball1", "ball2", "panel_edge", "kick", "lower", "top", "trim",
                "grille", "stick", "seat", "seat2", "base", "rubber", "chrome", "dash", "pedal", "lit", "lit2")
SWATCHES = {name: (420 + 24 * (k % 25), 988 + 24 * (k // 25)) for k, name in enumerate(SWATCH_NAMES)}

SIDE_PX = (512, 1024)        # the side art's image
SCREEN_SIZES = {"4:3": (640, 480), "3:4": (480, 640), "16:9": (768, 432)}   # each screen's picture, before the atlas
SCREENS = ("boot", "title", "game1", "game2")
MENUS = ("menu", "menu2")    # a twin-monitor cabinet's top screen: the game menu, a game chosen


def screen_names(card):
    return SCREENS + (MENUS if card.get("twin") else ())


def media_size(card):
    """The media atlas: 1024 wide, a row of two screens each 512 down."""
    return 1024, 512 * ((len(screen_names(card)) + 1) // 2)


def media_regions(card):
    """The screens' regions in the media atlas, two to a row: the board starting up, the title, two frames of play;
    a twin-monitor cabinet's menus."""
    out = {}
    for i, name in enumerate(screen_names(card)):
        w, h = SCREEN_SIZES["4:3" if name in MENUS else card["screen"]]
        k = min(504 / w, 504 / h)
        out[name] = ((i % 2) * 512, (i // 2) * 512, round(w * k), round(h * k))
    return out


def glass(cab, card):
    """The monitor's glass (width, height) as the card's game shows it: the cabinet's tube, turned for a vertical
    game."""
    w, h = cab["screen"]["glass"]
    return {"4:3": (w, h), "3:4": (h, w), "16:9": (w, w * 9 / 16)}[card["screen"]]


def recess(cab, card):
    """The monitor's recess in the bezel's slope: (x0, x1), (s0, s1), s up the slope from its foot."""
    gw, gh = glass(cab, card)
    s = cab["screen"]
    m = s.get("margin", 16.0)
    return (-gw / 2 - m, gw / 2 + m), (s["middle"] - gh / 2 - m, s["middle"] + gh / 2 + m)


# Each player's buttons beside their stick, (dx, dv) from it, by how many the game has: two rows of three for a
# fighter, or a row of three. The first two are the ones the clip presses.
BUTTON_SPOTS = {
    6: [(60.0, -20.0), (100.0, -24.0), (140.0, -20.0), (60.0, 22.0), (100.0, 18.0), (140.0, 22.0)],
    3: [(62.0, -4.0), (102.0, -10.0), (142.0, -6.0)],
}


def buttons(cab, card):
    """Each player's buttons, {player: [(x, v), ...]}, on the control panel."""
    if "sticks" not in cab:                               # a driving cabinet: a wheel, no sticks
        return {}
    spots = BUTTON_SPOTS[card.get("n_buttons", 6)]
    return {player: [(cab["sticks"][player][0] + dx, cab["sticks"][player][1] + dv) for dx, dv in spots]
            for player in ("p1", "p2") if player in cab["sticks"]}


# ---- Cabinets --------------------------------------------------------------------------------------------------------

CABINETS = {
    # A twin-monitor cabinet of a console arcade system: the game menu and the time left on a small monitor over the
    # main one, both in their own bezels; tall, black and plain, two players' sticks.
    "twin": dict(
        kind="upright", width=650.0, side=19.0, height=1880.0, depth=800.0,
        outline=[(70.0, 0.0), (800.0, 0.0), (800.0, 1880.0), (240.0, 1880.0), (240.0, 1720.0), (285.0, 1440.0),
                 (185.0, 1000.0), (30.0, 975.0), (0.0, 950.0), (0.0, 800.0), (60.0, 780.0)],
        body=[(85.0, 0.0), (795.0, 0.0), (795.0, 1865.0), (255.0, 1865.0), (255.0, 1725.0), (345.0, 1700.0),
              (298.0, 1450.0), (335.0, 1405.0), (195.0, 1005.0), (160.0, 965.0), (160.0, 785.0), (85.0, 770.0)],
        marquee=((255.0, 1865.0), (255.0, 1725.0)),
        bezel=((195.0, 1005.0), (335.0, 1405.0)),
        screen=dict(glass=(390.0, 292.0), middle=212.0, margin=16.0, depth=50.0, bulge=10.0),
        screen2=dict(span=((298.0, 1450.0), (345.0, 1700.0)), glass=(300.0, 225.0), middle=127.0, margin=12.0,
                     depth=35.0, bulge=8.0),
        spans=[(((298.0, 1450.0), (345.0, 1700.0)), "black")],
        lower=((85.0, 0.0), (85.0, 770.0)),
        panel=dict(top=((0.0, 950.0), (185.0, 985.0)), front=800.0, width=612.0, corner=6.0, back=180.0),
        coin=dict(kind="door", x=(-100.0, 100.0), z=(260.0, 600.0)),
        kick=(0.0, 60.0),
        sticks=dict(p1=(-225.0, 95.0), p2=(75.0, 95.0), shaft=(5.0, 50.0), ball=17.0),
        start=[(-30.0, 150.0), (30.0, 150.0)], button=dict(r=12.0, height=8.0),
    ),
    # A sit-down kart racer of the 2000s: a tall housing with speaker rings beside the screen, the marquee standing on
    # its top, a bucket seat with high bolsters on a checkered base.
    "kart": dict(
        kind="driver", width=780.0, height=1960.0, depth=1600.0, round=18.0, yaw=-34.0, pitch=16.0,
        body=[(0.0, 0.0), (600.0, 0.0), (600.0, 1530.0), (170.0, 1530.0), (170.0, 1460.0), (60.0, 860.0),
              (0.0, 820.0)],
        bezel=((60.0, 860.0), (170.0, 1460.0)),
        screen=dict(glass=(560.0, 420.0), middle=305.0, margin=14.0, depth=60.0, bulge=13.0),
        lower=((0.0, 0.0), (0.0, 820.0)),
        panel=dict(top=((-250.0, 780.0), (0.0, 810.0)), front=690.0, width=680.0, round=90.0, back=250.0),
        coin=dict(kind="door", x=(270.0, 370.0), z=(240.0, 520.0)),
        kick=(0.0, 60.0),
        tops=[dict(x=(-390.0, 390.0), y=(180.0, 300.0), z=(1530.0, 1960.0), face="marquee", colour="red", r=14.0)],
        wheel=dict(hub=(0.0, -300.0, 840.0), tilt=30.0, r=150.0, tube=18.0, spokes=(30.0, 150.0, 270.0),
                   hub_r=48.0),
        start=[(240.0, 140.0)], views=[(-240.0, 140.0)],
        button=dict(r=15.0, height=9.0),
        base=dict(y=(-1000.0, 0.0), z=(0.0, 140.0), width=760.0),
        seat=dict(base=(-900.0, -470.0, 140.0, 400.0), cushion=(-830.0, -460.0, 400.0, 500.0),
                  back=(-860.0, 430.0, 1180.0, 130.0, 14.0), width=560.0, bolsters=True),
        pedals=[(-90.0, -420.0), (90.0, -420.0)],
    ),
}

# ---- Cards -----------------------------------------------------------------------------------------------------------

CARDS = {
    "consolearcade": dict(cabinet="twin", screen="4:3", twin=True, marquee="CONSOLE ARCADE", maker="",
                          console=dict(system="megadrive", stem="Springheel Sam (Europe)",
                                       menu=("Springheel Sam", "Stormfist", "Crimson Kunai", "Puck Rush",
                                             "Ghoulish Gus", "Deep Fathom", "Gravel Kings", "Kaleidrop")),
                          colours=dict(case="#101012", side="#101012", lower="#101012", moulding="#E8E8E4",
                                       panel_edge="#101012", bezel="#0A0A0C", metal="#1A1A1E", kick="#141416",
                                       marquee="#141418", marquee_glow="#FF3A3A", marquee_text="#F2F2EE",
                                       marquee_edge="#C81E1E"),
                          buttons=("#F6D23A", "#F6D23A", "#F6D23A"), balls=("#141416", "#141416"), n_buttons=3,
                          boot=dict(big="CONSOLE ARCADE", small="SELECT A GAME"),
                          panel_art=dict(ground="#B81E1E", lines="#141416",
                                         strip=("#7A64C8", "#9A9AA0", "#3A9AE0"), rings=False),
                          bezel_art=dict(lines=(), logo=False),
                          side=[("fill", "#101012"),
                                ("rrect", (150.0, 420.0, 760.0, 1780.0), 40.0, "#A8A8AC"),
                                ("stripes", (170.0, 460.0, 740.0, 1740.0), 13, "#C81E1E", 4),
                                ("text", "Console Arcade", "BRUSHSCI.TTF", 120.0, (455.0, 1060.0), 64.0,
                                 "#F2F2EE", ("#101012", 5.0))]),
    "triforce": dict(cabinet="kart", game="redlnriv", screen="4:3", marquee="TRIFORCE", maker="",
                     colours=dict(case="#1A3A9A", side="#1A3A9A", lower="#141416", panel_edge="#141416",
                                  bezel="#2A5AD0", metal="#2A2A2E", kick="#141416", marquee="#0E2A80",
                                  marquee_glow="#FFD040", marquee_text="#FFFFFF", marquee_edge="#D8201E",
                                  seat="#D8201E", seat2="#1A3A9A", base="#1A3A9A", dash="#141416", top="#D8201E"),
                     buttons=("#D8201E", "#D8201E", "#D8201E"), balls=("#141416", "#141416"),
                     boot=dict(big="TRIFORCE", small="NAMCO  SEGA  NINTENDO"),
                     seat_art=dict(ground="#D8201E", logo=True),
                     panel_art=dict(ground="#141416", legends=("ITEM", "START")),
                     bezel_art=dict(surround="#2A5AD0", rings="#D8201E"),
                     front_art=dict(doors="#2A2A2E"),
                     side=[("fill", "#1A3A9A"),
                           ("swoosh", [(40.0, 700.0), (300.0, 1050.0), (580.0, 1450.0)], 180.0,
                            ("#D8201E", "#F04030", "#D8201E")),
                           ("checks", (0.0, 0.0, 600.0, 180.0), 45.0, "#F2F2EE", "#1A3A9A")]),
}


# ---- Shared measurements ---------------------------------------------------------------------------------------------

def span_length(span):
    (y0, z0), (y1, z1) = span
    return ((y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5


def inner_width(cab):
    """The body's width: between the side panels of an upright, the whole width of a candy cabinet."""
    return cab["width"] - 2 * cab.get("side", 0.0)


def top_with(cab, face):
    return next((t for t in cab.get("tops", ()) if t.get("face") == face), None)


def region_size(cab, name):
    """The size (width, height) in millimetres a print region is drawn at: the face it is printed on."""
    if name in ("marquee", "speakers") and name in cab:
        return inner_width(cab), span_length(cab[name])
    if name == "pop" and "seat" in cab:                # a driving cabinet's seat back
        y, z0, z1, _, tilt = cab["seat"]["back"]
        return cab["seat"]["width"], (z1 - z0) / math.cos(math.radians(tilt))
    if name in ("marquee", "pop") and top_with(cab, name):
        t = top_with(cab, name)
        return t["x"][1] - t["x"][0], t["z"][1] - t["z"][0]
    if name == "bezel":
        return inner_width(cab), span_length(cab["bezel"])
    if name == "panel":
        return cab["panel"]["width"], cab["panel"]["back"]
    if name == "front":
        return inner_width(cab), cab["lower"][1][1]
    if name == "strip":
        p = cab["panel"]
        return p["width"], p["top"][0][1] - p["front"]
    return None


def side_outline(cab):
    return cab["outline"] if cab["kind"] == "upright" else cab["body"]


def side_bounds(cab):
    """The side art's bounds: (lo_y, hi_y, hi_z) of the side outline."""
    ys = [p[0] for p in side_outline(cab)]
    return min(ys), max(ys), max(p[1] for p in side_outline(cab))
