"""The Thomson TO8 card's printing, for the console theme's model (to8.py). to8_layout.py has the measurements and where each part is in the
atlas.

Writes two images into a folder:
- to8_print.png: the computer from above (the vents, the blue and black strip with its lettering, the cartridge lid, the disk light, dark, and the two lights'
  signs, every key's legend, black and green), its right end with its sockets, its back and front, the drive's front; the monitor's front and
  ribs; the floppy's label (a made-up game's); swatches. to8_lettering.py draws THOMSON and TO8D from their own shapes; the keys' legends are
  in Windows' Bahnschrift, which is close to theirs.
- to8_screen.png: the glass with the start screen, the `video` material's texture: the video's first frame.

Run it with the system Python (Pillow):

    python tools/console-models/to8_print.py <out folder>
"""

import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import to8_layout as L  # noqa: E402
import to8_lettering as lettering  # noqa: E402
import to8_screens as screens  # noqa: E402
import commodore_64_print as c64_print  # noqa: E402
from commodore_64_print import tone  # noqa: E402
from retro_pc_print import rgb  # noqa: E402

C = {name: rgb(value) for name, value in L.COLOURS.items()}
FACE = "bahnschrift.ttf"
# What's over and under on a key with two signs: the green one SHIFT gives, then the black one.
PAIRS = {"@": "@#", "1": "1*", "2": "2é", "3": "3\"", "4": "4'", "5": "5(", "6": "6_", "7": "7è", "8": "8!", "9": "9ç", "0": "Øà", ")": "°)", "-": "\\-",
         "=": "+=", "^": "¨^", "$": "&$", "[": "{[", "ù": "%ù", "]": "}]", ",": "?,", ";": ".;", ":": "/:", ">": "<>"}


class View(c64_print.View):
    """The Commodore 64's View, into this card's regions; on() stands a point of the deck (x, b up its slope, h off it) in the plan."""

    def __init__(self, region, x0, x1, y0, y1, ground):
        super().__init__(L.REGIONS[region], x0, x1, y0, y1, ground)

    @staticmethod
    def on(x, b, h=0.0):
        return L.place(x, b, h)[:2]

    def stroke(self, points, colour, width):
        self.line([self.at(*p) for p in points], colour, width)

    def frame(self, x0, x1, y0, y1, colour, width, r=0.0):
        (ax, ay), (bx, by) = self.at(x0, y1), self.at(x1, y0)
        self.rect_(ax, ay, bx, by, None, r=r, outline=colour, width=width)

    def stamp(self, x0, x1, y0, y1, colour, mask):
        """One of to8_lettering.py's masks, mask(size in pixels), in a box."""
        ax, ay = self.p(*self.at(x0, y1))
        bx, by = self.p(*self.at(x1, y0))
        size = (max(1, round(bx - ax)), max(1, round(by - ay)))
        self.img.paste(colour + (255,), (round(ax), round(ay)), mask(size))


# ---- The computer from above -----------------------------------------------------------------------------------------

def arrow(view, x, y, turn, colour):
    """A thin arrow, turned from pointing right."""
    a = math.radians(turn)
    at = lambda p, q: (x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a))  # noqa: E731
    view.stroke([at(-2.3, 0), at(1.4, 0)], colour, 0.5)
    view.poly([at(0.4, 1.25), at(2.4, 0), at(0.4, -1.25)], colour)


def legend(view, key, x, y):
    """A key's legend, its top's middle at (x, y)."""
    ink, green, name = C["ink"], C["legend"], key.name

    def words(text, size, dx, dy, colour):
        view.words(text, size, x + dx, y + dy, colour, font=FACE)
    if name in ("up", "down", "left", "right"):
        dx, dy = dict(up=(0.0, 2.2), down=(0.0, -3.0), left=(-1.4, 0.0), right=(2.6, 0.0))[name]
        arrow(view, x + dx, y + dy, dict(up=90, down=270, left=180, right=0)[name], ink)
    elif name == "shift":
        view.poly([(x - 1.9, y + 1.0), (x + 1.9, y + 1.0), (x, y + 4.6)], green)
    elif name == "CAPS":
        words("CAPS", 4.0, -0.3, 3.4, ink)
        words("LOCK", 4.0, -0.3, -0.9, ink)
    elif name == "RAZ":
        words("RAZ", 4.0, 0.0, 3.0, green)
        view.stroke([(x - 0.2, y + 0.2), (x + 2.4, y + 0.2), (x + 2.4, y - 3.6), (x - 2.4, y - 3.6)], ink, 0.5)
        view.poly([(x - 1.4, y - 2.0), (x - 1.4, y - 5.2), (x - 3.4, y - 3.6)], ink)
    elif name == "EFF":
        words("DEL", 4.0, 0.0, 3.0, green)
        words("EFF", 4.0, 0.0, -2.2, ink)
    elif name in PAIRS and key.colour == "key":
        words(PAIRS[name][0], 4.3, 0.0, 3.0, green)
        words(PAIRS[name][1], 4.6, 0.0, -2.6, ink)
    elif len(name) > 1:
        words(name, 4.0, 0.6 if name == "ACC" else 0.0, -2.2 if name == "INS" else 3.0, ink)
    elif name == ".":
        view.disc(x, y - 0.8, 0.9, ink)
    else:
        words({"0": "Ø"}.get(name, name), 6.0, 0.0, 1.6, ink)


def key_box(key):
    """Where a key's top is: its left, right, front (b) and back."""
    k, b = L.KEY, L.ROWS_B[key.row]
    if key.name == "space":
        return key.x0 + 1.6, key.x1 - 1.6, b - 6.2, b + 6.8
    side = (L.U - k["top"]) / 2
    x0, x1 = (key.x0 + side, key.x1 - side) if key.cap is None else (key.cap, key.cap + k["top"])
    return x0, x1, b - k["deep"] / 2 + k["up"], b + k["deep"] / 2 + k["up"]


def key_tops(view):
    """Each key: its step or its sides, its top a little lighter, and its legend."""
    for key in L.keyboard():
        b, high = L.ROWS_B[key.row], L.TOPS_H[key.row]
        fill = C[key.colour]
        view.fill(key.x0, key.x1, view.on(0, b - L.U / 2)[1], view.on(0, b + L.U / 2)[1], C["step"] if key.cap else tone(0.96, fill))
        x0, x1, b0, b1 = key_box(key)
        if key.cap:                                             # a thin shadow round the cap, printed on its step
            view.fill(x0 - 3.4, x1 + 3.4, view.on(0, b0 - 3.6, high)[1], view.on(0, b1 + 3.0, high)[1], tone(0.9, C["step"]), r=1.0)
        y0, y1 = view.on(0, b0, high)[1], view.on(0, b1, high)[1]
        view.fill(x0, x1, y0, y1, fill, r=1.6)
        if key.name != "space":
            legend(view, key, (x0 + x1) / 2, (y0 + y1) / 2)
    b0, b1 = L.ROWS_B[2] - L.U / 2, L.ROWS_B[3] + L.U / 2
    x0, x1 = L.ENTER_X, L.ENTER_X + L.U
    view.fill(x0, x1, view.on(0, b0)[1], view.on(0, b1)[1], C["yellowside"])
    side = (L.U - L.KEY["top"]) / 2
    y0, y1 = view.on(0, b0 + 4.0, 7.8)[1], view.on(0, b1 - 2.0, 7.8)[1]
    view.fill(x0 + side, x1 - side, y0, y1, C["yellow"], r=1.6)
    view.words("ENT", 4.0, (x0 + x1) / 2, y1 - 4.4, C["ink"], font=FACE)


def function_keys(view):
    """The five function keys, F1 to F5 in black and F6 to F10 in green, and the strip for their labels under its clear cover."""
    f, (x0, x1) = L.FKEYS, L.FKEYS["x"]
    y0, y1 = f["y"]
    pitch = (x1 - x0) / f["count"]
    view.fill(x0 - 1.4, x1 + 1.0, y0 - 1.0, y1 + 1.4, C["well"])
    a, b = L.LABELS["x"]
    c, d = (view.on(0, v)[1] for v in L.LABELS["b"])
    view.fill(a, b, c, d, C["label"])
    view.fill(a, b, d - 1.4, d, tone(1.1, C["label"]))
    view.fill(a, b, c, c + 0.9, tone(0.82, C["label"]))
    for k in range(f["count"]):
        x = x0 + pitch * k
        view.fill(x + 0.4, x + pitch - 0.4, y0, y1, C["key"], r=0.6)
        middle = (y0 + y1) / 2 - 0.2
        view.words(f"F{k + 6}", 4.2, x + 2.2, middle, C["legend"], font=FACE, anchor="lm")
        view.words(f"F{k + 1}", 4.2, x + pitch - 2.2, middle, C["ink"], font=FACE, anchor="rm")


def strip(view):
    """The raised part behind the keys: its groove, the two lights and their signs, on and disk."""
    x0, x1 = L.STRIP["x"]
    y = L.GROOVE
    view.fill(x0, x1, y - 0.6, y + 0.5, C["groove"])
    view.fill(x0, x1, y - 1.1, y - 0.6, tone(1.05, C["case"]))
    a, b = L.LIGHT_X
    w, h = L.LIGHT
    view.fill(a - w / 2 - 0.4, a + w / 2 + 0.4, L.LIGHTS - h / 2 - 0.4, L.LIGHTS + h / 2 + 0.4, tone(0.6, C["case"]))
    view.fill(b - w / 2, b + w / 2, L.LIGHTS - h / 2, L.LIGHTS + h / 2, C["lens"])
    ink, y = C["ink"], L.SIGNS
    view.disc(a, y, 2.6, ink)
    view.disc(a, y, 2.15, C["case"])
    view.stroke([(a, y - 1.6), (a, y + 1.6)], ink, 0.5)
    view.frame(b - 5.6, b + 5.6, y - 1.9, y + 1.9, ink, 0.45)
    view.stroke([(b - 4.4, y + 0.5), (b + 1.0, y + 0.5), (b + 1.8, y + 1.0), (b + 4.6, y + 1.0), (b + 4.6, y - 0.8), (b + 1.0, y - 0.8)], ink, 0.45)


def vents(view):
    """The slots in the cover: those at the left are cut through, a bridge every few millimetres; the others are only grooves."""
    v = L.VENT
    for k in range(v["count"]):
        x = v["first"] + v["pitch"] * k
        for n, (y0, y1) in enumerate((v["back"], v["front"])):
            if n and k >= v["short"]:
                continue
            view.fill(x - v["wide"] / 2, x + v["wide"] / 2, y0, y1, C["closed"])
            if k >= v["cut"]:
                view.fill(x - v["wide"] / 2, x - v["wide"] / 2 + 0.5, y0, y1, tone(0.86, C["closed"]))
                continue
            y = y0
            while y < y1 - 0.5:
                view.fill(x - v["wide"] / 2, x + v["wide"] / 2, y, min(y + v["dash"] - v["bridge"], y1 if n else y1 - 4.0), C["slot"])
                y += v["dash"]


def cover(view):
    """The raised cover: its vents, the two strips with their lettering, and the cartridge lid's gap."""
    view.fill(L.COVER_X[0], L.COVER_X[1], 146.0, L.DEPTH, C["case"])
    vents(view)
    (x0, x1, x2), (y0, y1) = L.BAND["x"], L.BAND["y"]
    lid, gap = L.LID, L.LID["gap"]
    a, b, low = lid["notch"]
    c, d = lid["x"]
    e, f = lid["y"]
    outline = lambda i: [(c + i, f - i * 0.7), (d - i, f - i * 0.7), (d - i, e + i), (b - i, e + i), (b - i, low + i), (a + i, low + i), (a + i, e + i), (c + i, e + i)]  # noqa: E731
    view.poly(outline(0.0), C["slot"])
    view.poly(outline(gap), tone(0.985, C["case"]))
    view.fill(x0, x1, y0, y1, C["blue"])
    view.fill(x1, x2, y0, y1, C["band"])
    white = C["white"]
    x, right, foot, top_ = L.NAME
    view.stamp(x, right, foot, top_, white, lambda size: lettering.name_mask(size, size[0] / lettering.NAME[0] * 0.36, "D"))
    x, y, k = L.WORDMARK
    w, h = lettering.WORD
    view.stamp(x, x + w * k, y, y + h * k * 1.05, white, lettering.word_mask)
    w, h = (v * k * 1.18 for v in lettering.SIGN)
    view.stamp(182.2, 182.2 + w, y - 0.6, y - 0.6 + h, white, lambda size: lettering.sign_mask(size, size[0] / 40))


def top():
    view = View("top", -L.HALF, L.HALF, 0.0, L.DEPTH, C["case"])
    for k in range(30):                                         # a little lighter towards the back, as nothing else shades it
        view.fill(-L.HALF, L.HALF, 125.0 * k / 30, L.DEPTH, tone(0.975 + 0.025 * k / 29, C["case"]))
    y = view.on(0, L.WELL[0][1])[1]
    view.fill(L.RIGHT_X + 1.4, L.HALF, y - 0.5, y + 0.4, C["groove"])
    key_tops(view)
    function_keys(view)
    strip(view)
    cover(view)
    return view


# ---- Its sides -------------------------------------------------------------------------------------------------------

def front():
    """The front: the upper shell over the lower one's rim, and the line between them."""
    view = View("front", -L.HALF, L.HALF, 0.0, 36.0, C["front"])
    z = L.seam(0.0)
    view.fill(-L.HALF, L.HALF, 0.0, z, C["rimfront"])
    view.fill(-L.HALF, L.HALF, z - 0.9, z + 0.3, tone(0.84, C["rimfront"]))
    return view


def right():
    """The right end, y back: the line between the shells, and under the rim the row of sockets."""
    view = View("right", 0.0, L.DEPTH, 0.0, 79.0, C["side"])
    view.poly([(0.0, L.seam(0.0)), (L.DEPTH, L.seam(L.DEPTH)), (L.DEPTH, 0.0), (0.0, 0.0)], C["rim"])
    view.stroke([(0.0, L.seam(0.0)), (L.DEPTH, L.seam(L.DEPTH))], C["seam"], 0.9)
    black, relief = C["black"], tone(0.86, C["rim"])
    for y, z, w, h in L.PORTS:                                  # the joysticks' nine-pin plugs
        view.fill(y - w / 2, y + w / 2, z - h / 2, z + h / 2, black, r=0.8)
        view.poly([(y - 7.4, z + 3.4), (y + 7.4, z + 3.4), (y + 6.0, z - 3.4), (y - 6.0, z - 3.4)], tone(1.5, black))
        for row, count in ((1.2, 5), (-1.2, 4)):
            for k in range(count):
                view.disc(y + (k - (count - 1) / 2) * 2.6, z + row, 0.5, C["metal"])
    for n, (y, z, r) in enumerate(L.SOCKETS):
        view.disc(y, z, r, black)
        if n == 0:
            view.disc(y, z, 3.6, C["metal"])
            view.disc(y, z, 2.4, C["hollow"])
            continue
        view.disc(y, z, r * 0.72, tone(1.35, black))
        for k in range(5):
            a = math.radians(180 + 45 * k)
            view.disc(y + 3.4 * math.cos(a), z + 3.4 * math.sin(a), 0.7, C["metal"])
    y, z = L.INIT["at"]
    view.words("INIT", 4.0, y, z - 9.4, relief, font=FACE)
    view.stroke([(179.6, 6.6), (179.6, 11.0), (181.4, 10.0)], relief, 0.6)
    view.stroke([(208.0, 6.6), (219.0, 6.6)], relief, 1.0)
    for y in (236.0, 241.6):
        view.disc(y, 6.6, 1.9, relief)
        view.disc(y, 6.6, 1.2, C["rim"])
    return view


def back():
    """The back as seen from behind: ribs and clips, the television's socket, two open bays with their connectors, slits, the mains switch."""
    view = View("back", -L.HALF, L.HALF, 0.0, 76.0, C["side"])
    view.at = lambda x, z, at=view.at: at(-x, z)
    black, bay, line = C["black"], tone(0.8, C["rim"]), tone(0.84, C["rim"])
    view.fill(-L.HALF, L.HALF, 0.0, L.seam(L.DEPTH), C["rim"])
    view.fill(-L.HALF, L.HALF, 58.0, 58.9, C["seam"])
    for k in range(13):
        view.fill(100.0 + 8.6 * k, 101.2 + 8.6 * k, 34.0, 45.0, line)
    view.poly([(211.0, 13.0), (163.0, 13.0), (168.0, 28.0), (211.0, 28.0)], black)
    view.fill(171.0, 206.0, 17.0, 24.0, tone(1.6, black))
    for x0, x1 in ((-6.0, 87.0), (-93.0, -8.0)):
        view.fill(x0, x1, 9.0, 50.0, bay)
        view.fill(x0, x1, 48.6, 50.0, tone(0.7, bay))
        view.fill((x0 + x1) / 2 - 26.0, (x0 + x1) / 2 + 26.0, 17.0, 25.0, black)
        view.fill((x0 + x1) / 2 - 23.0, (x0 + x1) / 2 + 23.0, 20.4, 21.8, C["metal"])
    for k in range(6):
        for y0, y1 in ((32.0, 45.0), (14.0, 28.0)):
            view.fill(-122.0 - 10.5 * k, -120.4 - 10.5 * k, y0, y1, C["slot"])
    view.disc(-199.0, 20.0, 8.0, tone(0.7, C["rim"]))
    view.disc(-199.0, 20.0, 5.6, black)
    return view


def drive():
    """The drive's front, u back along it and v up: its slot, the finger's recess, the eject button's place and its small dark light."""
    d = L.DRIVE
    view = View("drive", 0.0, 105.0, 0.0, 35.0, C["bezelfront"])
    u0, u1, v0, v1 = d["slot"]
    view.fill(u0, u1, v0 - 1.0, v0, tone(2.0, C["bezelfront"]))
    view.fill(u0, u1, v0, v1, C["hollow"])
    u0, u1, v0, v1 = d["recess"]
    view.fill(u0, u1, v0, v1, C["eject"])
    view.fill(u0, u1, v0 + 6.5, v1, C["hollow"])
    u0, u1, v0, v1 = d["light"]
    view.fill(u0, u1, v0, v1, tone(1.7, C["bezelfront"]))
    view.fill(u0 + 0.5, u1 - 0.5, v0 + 0.5, v1 - 0.5, C["hollow"])
    return view


def caps():
    """The front of CAPS LOCK, with its light, dark."""
    view = View("caps", 0.0, L.U, 0.0, 10.0, C["keyfront"])
    a, b = (x - L.LEFT_X for x in L.CAPS_LIGHT)
    view.fill(a, b, 5.0, 7.4, tone(0.8, C["keyfront"]))
    view.fill(a + 0.3, b - 0.3, 5.3, 7.1, C["caps"])
    return view


# ---- The monitor and the floppy --------------------------------------------------------------------------------------

def monitor():
    """The monitor's front: the groove round its frame, the frame, and its name in its plate."""
    m = L.MONITOR
    half, high, f = m["half"], m["high"], m["frame"]
    view = View("monitor", -half, half, 0.0, high, C["shellfront"])
    i = f["inset"]
    view.frame(-half + i - 2.6, half - i + 2.6, i - 2.6, high - i + 2.6, C["groovedark"], 3.0, r=f["r"] + 2.0)
    a, b, c, d = m["plate"]
    view.frame(a, b, c, d, tone(0.72, C["shellfront"]), 1.0, r=1.6)
    ink = tone(0.36, C["shellfront"])
    view.stamp(a + 4.0, a + 53.0, c + 2.6, d - 2.4, ink, lettering.word_mask)
    view.stamp(b - 11.0, b - 4.0, c + 2.2, d - 2.0, ink, lambda size: lettering.sign_mask(size, 1.0))
    return view


def ribs():
    """The monitor's ribbed sides, y back and z up: a dark gap between each two ribs."""
    y0, y1, z0 = L.MONITOR["ribs"]
    view = View("ribs", y0, y1, z0, z0 + 74.0, C["shellside"])
    for k in range(17):
        y = y0 + 3.0 + 6.8 * k
        view.fill(y, y + 3.0, z0, z0 + 74.0, C["ribdark"])
    return view


def disk():
    """The floppy's label side, its shutter's edge to the left: the shell, the shutter and the label, a balloon over a valley."""
    length, width = L.DISK["length"], L.DISK["width"]
    view = View("disk", 0.0, length, 0.0, width, C["disk"])
    view.fill(0.0, 33.0, 17.0, 73.0, tone(0.8, C["disk"]))
    view.fill(0.0, 30.0, 20.0, 70.0, C["shutter"])
    view.fill(7.0, 25.0, 34.0, 48.0, C["black"], r=1.0)
    view.disc(88.0, 6.5, 2.2, C["black"])
    art = screens.title(L.TITLE).crop((0, 0, 160, 176)).resize((640, 440), Image.NEAREST)
    label = Image.new("RGB", (640, 460), C["paper"])
    label.paste(art, (0, 0))
    # The label reads from the drive's side: its top is the edge away from the shutter.
    turned = label.rotate(90, expand=True)
    (ax, ay), (bx, by) = view.p(*view.at(38.0, 84.0)), view.p(*view.at(91.0, 9.0))
    view.img.paste(turned.resize((round(bx - ax), round(by - ay)), Image.LANCZOS), (round(ax), round(ay)))
    return view


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    atlas = Image.new("RGB", (L.ATLAS, L.ATLAS), C["side"])
    for view in (top(), right(), back(), front(), drive(), caps(), monitor(), ribs(), disk()):
        view.place(atlas)
    d = ImageDraw.Draw(atlas)
    for name, (x, y) in L.SWATCHES.items():
        d.rectangle([x - 18, y - 18, x + 18, y + 18], fill=C[name])
    atlas.save(os.path.join(out, "to8_print.png"))
    screens.screen(0).save(os.path.join(out, "to8_screen.png"))
    print("to8_print.png", atlas.size, "to8_screen.png", L.SCREEN_PX)


if __name__ == "__main__":
    main()
