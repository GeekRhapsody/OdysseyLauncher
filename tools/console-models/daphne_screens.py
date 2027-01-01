"""What the Daphne card's screen shows, frame by frame, for daphne_video.py (the video) and daphne_print.py (the card's still, frame 0).

A made-up laserdisc game, Cinderspire, played as those games were: a cartoon that runs on by itself, and a flash on the thing that tells the player what to do, in time or never.
Its title with INSERT COIN, then three scenes of a young lamplighter in a burnt tower. In the hall the floor is gone, the far doorway flashes, the stick goes right and he leaps;
in the well a fire-breathing vine bursts through the wall, his sword flashes, the button goes down and he strikes; at the stair's foot everything falls in, the door flashes, the
stick goes left and he dives through it, and the picture closes on his bow. A disc played film, so there are no dots: the scenes are paintings, the camera glides over them, the
figures are cels (paintings.py had them all painted), and the vine's neck, the stones, the sparks and the light are drawn afresh on every frame. daphne_layout.py has the timing.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daphne_layout as L  # noqa: E402
from arcade_kit import keyed, phase, smooth  # noqa: E402
from arcade_kit_print import Glass, font  # noqa: E402
from daphne_cels import cels, name  # noqa: E402

W, H = L.SCREEN_PX
GLASS = Glass(L.SCREEN_PX)
GOLD, EMBER, SAP = (255, 232, 120), (255, 150, 40), (196, 240, 90)
INK, GREEN, LIME, IVORY = (22, 44, 26), (30, 134, 62), (116, 196, 74), (244, 232, 200)
# The lamplighter's cels: the first sheet's sixteen, then the second's nine
RUN, SKID, PEER, CROUCH, LEAP, LAND, FRIGHT, DRAW, READY = 0, 8, 9, 10, 11, 12, 13, 14, 15
WIND, STRIKE, THROUGH, PANT, FLEE, DIVE, DAZED, BROW, BOW = range(16, 25)
SHUT, AJAR, GAPE, STRUCK = range(4)            # the vine's head's

# Everything below is in the paintings' own pixels, 1448 x 1086. The camera: (frame, its middle across and down, its width)
HALL = dict(camera=[(78, 430, 610, 860), (112, 510, 620, 860), (124, 690, 610, 980), (138, 720, 610, 980), (157, 940, 610, 900), (168, 1010, 620, 860)], foot=772, scale=0.96,
            pose=[(78, None), (111, SKID), (122, PEER), (133, CROUCH), (139, LEAP), (156, LAND), (163, None)], x=[(78, 20), (111, 490), (121, 532), (139, 532), (156, 950), (163, 965), (168, 1030)],
            up=[(139, 0), (143, 70), (147, 104), (151, 84), (156, 0)])
WELL = dict(camera=[(168, 640, 640, 880), (184, 760, 600, 1040), (210, 770, 600, 1020), (219, 760, 620, 860), (258, 650, 650, 820)], foot=936, scale=1.28,
            pose=[(168, LAND), (179, FRIGHT), (192, DRAW), (199, READY), (L.SWORD, WIND), (217, STRIKE), (220, THROUGH), (232, PANT)], x=[(168, 430), (179, 440), (186, 410), (214, 420), (219, 520), (232, 520), (258, 500)], up=[(0, 0)])
DOOR = dict(camera=[(258, 650, 600, 1260), (280, 590, 620, 1160), (300, 450, 650, 880), (308, 410, 660, 800)], foot=944, scale=1.24,
            pose=[(258, FRIGHT), (274, SKID), (L.DIVE, None), (300, DIVE)], x=[(258, 900), (274, 830), (284, 800), (300, 330), (309, 90)], up=[(299, 0), (303, 60), (309, 10)])
HEAD_AT = [(174, 1380, 620), (186, 1120, 470), (196, 1110, 530), (206, 1000, 450), (213, 950, 520), (218, 800, 575), (221, 840, 545), (231, 1100, 420), (240, 1250, 560), (252, 1480, 660)]
HEAD = [(174, SHUT), (184, AJAR), (194, GAPE), (202, AJAR), (207, GAPE), (218, STRUCK)]
HIT = 218                                      # his blade meets it
DOORWAY = [(1292, 768), (1292, 560), (1306, 520), (1330, 496), (1360, 490), (1388, 508), (1402, 545), (1402, 768)]
LEDGE = [(842, 764), (1448, 764), (1448, 790), (848, 792)]
ARCH = [(52, 880), (52, 600), (70, 530), (110, 484), (150, 478), (184, 500), (200, 545), (202, 866)]
IRIS = (310, 333)                              # the picture closes on his bow


def at(script, f):
    """What a script says at frame f, and since when."""
    return [(v, start) for start, v in script if start <= f][-1]


def wave(f, *beats):
    """A slow, uneven wave, -1 to 1."""
    return sum(math.sin(f * b + 1.7 * k) for k, b in enumerate(beats)) / len(beats)


class Screens:
    def __init__(self, paintings):
        def path(part):
            return os.path.join(paintings, f"daphne_{part}.png")
        self.castle, self.hall, self.well, self.door = (Image.open(path(n)).convert("RGB") for n in ("attract", "spire_hall", "spire_well", "spire_door"))
        self.wick = cels(path("spire_wick1"), 4, 4) + cels(path("spire_wick2"), 3, 3)
        self.vine = cels(path("spire_vine"), 2, 2, magenta=True)
        self.blade = self.steel(self.wick[READY][0])
        self.name = name(102, (236, 120, 16), (46, 10, 8), (255, 240, 130), 0.07)
        down, across = np.mgrid[0:H, 0:W]
        self.edge = np.clip(1.16 - 0.34 * np.hypot((across - W / 2) / (W / 2), (down - H / 2) / (H / 2)) ** 2.2, 0, 1)[..., None]

    def steel(self, cel):
        """The sword's own pixels in the cel that holds it up: pale, grey and high."""
        a = np.asarray(cel, float)
        grey = (a[..., :3].max(-1) - a[..., :3].min(-1) < 46) & (a[..., :3].min(-1) > 128) & (a[..., 3] > 120)
        grey[round(cel.height * 0.24):] = False
        return Image.fromarray((grey * 255).astype("uint8")).filter(ImageFilter.MaxFilter(7))

    # ---- Cels and effects, on a painting ------------------------------------------------------------------------------------

    def cel(self, world, which, x, foot, scale, left=False, turn=0.0, squash=1.0, sheet=None, flash=0.0):
        """Lays a cel on the painting, its body's middle at x and its feet at foot."""
        img, middle, high = (sheet or self.wick)[which]
        if flash:
            lit = Image.new("RGBA", img.size, (255, 250, 150, 255))
            img = Image.composite(lit, img, self.blade.point(lambda v: round(v * flash)))
        if left:
            img, middle = img.transpose(Image.FLIP_LEFT_RIGHT), img.width - middle
        size = (round(img.width * scale / squash ** 0.5), round(img.height * scale * squash))
        img = img.resize(size, Image.LANCZOS)
        mx, my = middle * scale / squash ** 0.5, high * scale * squash
        if turn:
            w, h = img.size
            img = img.rotate(turn, Image.BICUBIC, expand=True)
            mx, my = mx + (img.width - w) / 2, my + (img.height - h) / 2
        world.paste(img, (round(x - mx), round(foot - my)), img)

    def under(self, world, x, foot, half, strength=120):
        """The soft shadow under a figure."""
        box = (round(x - half * 1.3), round(foot - half * 0.34), round(x + half * 1.3), round(foot + half * 0.34))
        cover = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
        ImageDraw.Draw(cover).ellipse([half * 0.3, half * 0.12, cover.width - half * 0.3, cover.height - half * 0.12], fill=strength)
        world.paste((14, 6, 26), box[:2], cover.filter(ImageFilter.GaussianBlur(7)))

    def embers(self, world, f, box, seed, count=34, colours=((255, 214, 90), (255, 140, 40))):
        """Sparks rising off a fire, each drifting in its own time and fading as it goes."""
        rng = np.random.default_rng(seed)
        d = ImageDraw.Draw(world)
        x0, y0, x1, y1 = box
        for k, (x, y, fast, turn) in enumerate(rng.random((count, 4))):
            t = (y + f * (0.006 + 0.010 * fast)) % 1.0
            px = x0 + x * (x1 - x0) + 26 * math.sin(f * 0.07 * (0.5 + fast) + turn * 6.28)
            py, r = y1 - t * (y1 - y0), (2.0 + 3.0 * fast) * (1 - t * 0.7)
            d.ellipse([px - r, py - r, px + r, py + r], fill=colours[k % 2])

    def stones(self, world, f, start, box, seed, count, size, fall=1.5):
        """Stones falling from a line, each turning as it goes."""
        rng = np.random.default_rng(seed)
        d = ImageDraw.Draw(world)
        x0, y0, x1, y1 = box
        for x, y, late, big, spin in rng.random((count, 5)):
            t = f - start - late * 16
            if t < 0:
                continue
            px, py, r = x0 + x * (x1 - x0) + (x - 0.5) * t * 3, y0 + y * (y1 - y0) + t * 3 + fall * 0.5 * t * t, size * (0.45 + 0.75 * big)
            if py - r > world.height:
                continue
            turn = spin * 6.28 + t * (spin - 0.5) * 0.3
            ring = [(px + r * (0.52 + 0.48 * ((k * 37 + round(big * 100)) % 10) / 10) * math.cos(turn + k * 1.047), py + r * (0.52 + 0.48 * ((k * 53 + round(spin * 100)) % 10) / 10) * math.sin(turn + k * 1.047)) for k in range(6)]
            d.polygon(ring, fill=(112, 100, 126), outline=(38, 26, 44), width=4)
            d.polygon([ring[3], ring[4], ring[5], (px + r * 0.18, py - r * 0.1)], fill=(150, 134, 158))

    def flash(self, world, f, span, shape):
        """The flash that tells the player where to go: the thing itself turned to light, on and off."""
        a, b = span
        if not a <= f < b or (f - a) % 8 >= 5:
            return
        cover = Image.new("L", world.size, 0)
        for ring in shape:
            ImageDraw.Draw(cover).polygon(ring, fill=225)
        glow = cover.filter(ImageFilter.BoxBlur(16)).point(lambda v: round(v * 0.55))
        world.paste((255, 226, 90), (0, 0), ImageChops.lighter(glow, cover.filter(ImageFilter.GaussianBlur(3))))

    def neck(self, world, f):
        """The vine's neck, from the hole in the wall to the back of its head: a thick stem that lashes, with thorns and leaves along it."""
        hx, hy = (keyed([(a, v[k]) for a, *v in HEAD_AT], f) for k in (0, 1))
        sway = 34 * wave(f, 0.17, 0.27)
        ctrl = np.array([(1400, 760), (1330, 640 + sway * 0.4), (1290 + sway, 330), ((hx + 190 + 1290) / 2 + sway * 0.6, min(hy, 380) - 60 - sway * 0.3), (hx + 190, hy + 4), (hx + 150, hy + 8)], float)
        path = []
        pts = np.vstack([2 * ctrl[0] - ctrl[1], ctrl, 2 * ctrl[-1] - ctrl[-2]])
        for i in range(1, len(pts) - 2):
            a, b, c, e = pts[i - 1:i + 3]
            for t in np.linspace(0, 1, 9, endpoint=False):
                path.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
        path = np.array(path)
        way = np.gradient(path, axis=0)
        way /= np.maximum(1e-6, np.hypot(*way.T))[:, None]
        side = np.stack([-way[:, 1], way[:, 0]], 1)
        wide = np.linspace(46, 23, len(path))[:, None]
        d = ImageDraw.Draw(world)
        for k in range(4, len(path) - 4, 4):
            s = 1 if (k // 4) % 2 else -1
            p = path[k] + side[k] * s * (wide[k] + 30) + way[k] * 10
            if (k // 4) % 3 == 1:                                              # a leaf
                tip, mid = path[k] + side[k] * s * (wide[k] + 92) + way[k] * 30 * wave(f + k, 0.2), path[k] + side[k] * s * (wide[k] + 44)
                leaf = [path[k] + side[k] * s * wide[k] * 0.7, mid + way[k] * 27, tip, mid - way[k] * 27]
                d.polygon([tuple(q) for q in leaf], fill=LIME, outline=INK, width=5)
                d.line([tuple(leaf[0]), tuple(tip)], fill=(60, 130, 50), width=4)
            else:
                d.polygon([tuple(path[k] + side[k] * s * wide[k] * 0.8 - way[k] * 11), tuple(p), tuple(path[k] + side[k] * s * wide[k] * 0.8 + way[k] * 11)], fill=IVORY, outline=INK, width=4)
        for grow, shift, colour in ((1.0, 0.0, INK), (0.86, 0.0, (20, 96, 48)), (0.62, -0.20, GREEN), (0.20, -0.52, (92, 186, 92))):
            near, far = path + side * wide * (shift + grow), path + side * wide * (shift - grow)
            d.polygon([tuple(p) for p in near] + [tuple(p) for p in far[::-1]], fill=colour)
        return hx, hy

    def burst(self, world, f, x, y):
        """The blow: a flash of light, sparks, and torn leaves that flutter down."""
        t = f - HIT
        if not 0 <= t < 34:
            return
        rng = np.random.default_rng(9)
        d = ImageDraw.Draw(world)
        if t < 6:
            r = 70 + 34 * t
            for size, colour in ((1.0, EMBER), (0.72, GOLD), (0.42, (255, 255, 240))):
                ring = [(x + (r if k % 2 else r * 0.42) * size * math.cos(k * 0.3927 + 0.2), y + (r if k % 2 else r * 0.42) * size * math.sin(k * 0.3927 + 0.2)) for k in range(16)]
                d.polygon(ring, fill=colour)
        for k, (a, fast, turn, big) in enumerate(rng.random((22, 4))):
            a *= 6.28
            out = (9 + 15 * fast) * t * (1 - t * 0.012)
            px, py = x + out * math.cos(a), y + out * math.sin(a) * 0.8 + 0.55 * t * t * (0.3 if k % 2 else 1.0)
            if k % 2:
                size, spin = 15 + 15 * big, turn * 6.28 + t * 0.22
                c, s = math.cos(spin) * size, math.sin(spin) * size
                d.polygon([(px - c, py - s), (px + s * 0.5, py - c * 0.5), (px + c, py + s), (px - s * 0.5, py + c * 0.5)], fill=LIME, outline=INK, width=3)
            elif t < 20:
                r = (5 + 5 * big) * (1 - t / 22)
                d.ellipse([px - r, py - r, px + r, py + r], fill=(SAP, GOLD)[k % 4 // 2])

    def sweep(self, world, f, x, y):
        """The sword's sweep, a crescent of light that fades as it goes."""
        t = f - (HIT - 2)
        if not 0 <= t < 5:
            return
        a0, a1 = -2.3 + 0.5 * t, -2.0 + min(3.0, 1.15 * (t + 1))
        layer = Image.new("RGBA", world.size, (255, 255, 255, 0))
        d = ImageDraw.Draw(layer)
        for wide, colour in ((74, (255, 226, 120, 200)), (40, (255, 255, 246, 240))):
            spots = [a0 + (a1 - a0) * k / 16 for k in range(17)]
            outer = [(x + 300 * math.cos(a), y + 250 * math.sin(a)) for a in spots]
            inner = [(x + (300 - wide * math.sin(math.pi * k / 16)) * math.cos(a), y + (250 - wide * math.sin(math.pi * k / 16)) * math.sin(a)) for k, a in enumerate(spots)]
            d.polygon(outer + inner[::-1], fill=colour)
        world.paste(layer, (0, 0), layer)

    # ---- The scenes ---------------------------------------------------------------------------------------------------------

    def filmed(self, world, scene, f, shake=0.0):
        """What the camera sees of a painting at frame f, with the film's faint weave."""
        cx, cy, wide = (keyed([(a, v[k]) for a, *v in scene["camera"]], f) for k in range(3))
        cx += shake * wave(f * 9, 0.9, 1.7) + 0.7 * wave(f, 0.9, 0.37)
        cy += shake * wave(f * 9, 1.3, 0.8) + 0.7 * wave(f, 0.7, 0.53)
        high = wide * H / W
        x, y = min(max(cx - wide / 2, 0), world.width - wide), min(max(cy - high / 2, 0), world.height - high)
        return world.resize((W, H), Image.LANCZOS, (x, y, x + wide, y + high))

    def lit(self, img, f, warm):
        """The firelight, which flickers, and the picture's darker corners."""
        level = 1.0 + 0.045 * wave(f, 0.83, 1.31, 0.47)
        a = np.asarray(img, float) * self.edge * (1 + (np.array([1.0, 0.72, 0.4]) * warm * (level - 1) * 3))
        return Image.fromarray((a * (1 + (level - 1) * 0.6)).clip(0, 255).astype("uint8"))

    def hero(self, world, scene, f, left=False, **more):
        """The lamplighter in a scene, his cel, his place and his leap, running where the scene gives him no pose."""
        pose, since = at(scene["pose"], f)
        x, up = keyed(scene["x"], f), keyed(scene["up"], f)
        bob = 0.0
        if pose is None:
            pose, bob = RUN + (f - since) // 2 % 8, 7 * abs(math.sin((f - since) * math.pi / 8))
        breath = 1.0 + 0.012 * math.sin(f * 0.34) if pose in (PEER, FRIGHT, READY, PANT) else 1.0
        fresh = f - since
        squash = breath * (1.0 + (0.10 if pose in (LEAP, DIVE, FRIGHT) else -0.09) * max(0.0, 1 - fresh / 4))      # a cartoon's stretch and squash as he changes
        self.under(world, x, scene["foot"], 74 * scene["scale"] * (1 - min(0.5, up / 300)), 120 if up < 20 else 70)
        self.cel(world, pose, x, scene["foot"] - up - bob, scene["scale"], left=left, squash=squash, **more)

    def in_hall(self, f):
        """The hall: he runs in, the floor ends, the far doorway flashes, and he leaps the fire."""
        world = self.hall.copy()
        self.embers(world, f, (480, 420, 960, 1086), 3, 46)
        self.flash(world, f, L.FLASHES[0], [DOORWAY, LEDGE])
        self.stones(world, f, 112, (500, 768, 572, 796), 4, 7, 15)
        self.stones(world, f, 138, (440, 770, 572, 830), 6, 12, 34)
        self.hero(world, HALL, f, turn=keyed([(139, 9.0), (147, 0.0), (156, -10.0)], f) if 139 <= f < 156 else 0.0)
        return self.lit(self.filmed(world, HALL, f, 9.0 * (138 <= f < 150)), f, 1.0)

    def in_well(self, f):
        """The well: the vine bursts in, his sword flashes, and he strikes its head away."""
        world = self.well.copy()
        self.embers(world, f, (980, 300, 1448, 900), 5, 30)
        fearful = 172 <= f < 196
        on = L.FLASHES[1][0] <= f < L.FLASHES[1][1] and (f - L.FLASHES[1][0]) % 8 < 5 and f < L.SWORD
        if f >= 174:
            hx, hy = self.neck(world, f)
            self.stones(world, f, 173, (980, 420, 1180, 620), 8, 14, 36)
            pose, since = at(HEAD, f)
            jolt = 1.0 + 0.10 * max(0.0, 1 - (f - since) / 4)
            turn = 9 * wave(f, 0.19, 0.31) + (28 * phase(f, HIT, HIT + 10) if f >= HIT else 0.0)
            img, _, _ = self.vine[pose]
            self.cel(world, pose, hx, hy + img.height * 0.94 * 0.5, 0.94 * jolt, turn=-turn, sheet=[(v[0], v[0].width / 2, v[0].height) for v in self.vine])
        self.hero(world, WELL, f, flash=1.0 if on else 0.0)
        self.sweep(world, f, keyed(WELL["x"], f) + 20, WELL["foot"] - 190)
        if f >= HIT:
            self.burst(world, f, 760, 590)
        return self.lit(self.filmed(world, WELL, f, 12.0 * fearful + 16.0 * (HIT <= f < HIT + 8)), f, 0.5)

    def at_door(self, f):
        """The stair's foot: the tower falls in, the door flashes, and he dives for it."""
        world = self.door.copy()
        self.embers(world, f, (760, 200, 1448, 980), 7, 44)
        self.flash(world, f, L.FLASHES[2], [ARCH])
        self.stones(world, f, 250, (820, -260, 1420, 60), 12, 26, 52, 1.1)
        facing_left = f >= 274
        self.hero(world, DOOR, f, left=facing_left and f < 300)
        img = self.lit(self.filmed(world, DOOR, f, 9.0), f, 1.0)
        gone = smooth(phase(f, 303, IRIS[0]))
        return Image.blend(img, Image.new("RGB", img.size, (255, 226, 140)), gone) if gone else img

    def bow(self, f):
        """Safe: he bows to the player in the door's golden light, and the picture closes on him in a circle."""
        down, across = np.mgrid[0:H, 0:W]
        far = np.hypot(across - W / 2, (down - H * 0.46) * 1.1)[..., None]
        glow = np.clip(1 - far / 430, 0, 1)
        world = Image.fromarray((np.array([150, 62, 22]) * (1 - glow) + np.array([255, 224, 128]) * glow).astype("uint8"))
        self.under(world, W / 2, H * 0.84, 92, 90)
        self.cel(world, BROW if f < 318 else BOW, W / 2, H * 0.84, 0.84, squash=1.0 + 0.07 * max(0.0, 1 - (f - (IRIS[0] if f < 318 else 318)) / 4))
        r = keyed([(IRIS[0], 460), (319, 300), (326, 84), (330, 66), (IRIS[1], 0)], f)
        cover = Image.new("L", (W, H), 0)
        x, y = (keyed([(a, v[k]) for a, *v in ((IRIS[0], W / 2, H * 0.55), (318, W / 2 + 10, H * 0.55), (326, W / 2 + 104, H * 0.38))], f) for k in (0, 1))
        ImageDraw.Draw(cover).ellipse([x - r, y - r, x + r, y + r], fill=255)
        return Image.composite(world, Image.new("RGB", (W, H), "black"), cover.filter(ImageFilter.GaussianBlur(1.2)))

    def title(self, f):
        """The title: the camera closing slowly on the burnt tower in the storm, all the while it's up, round the loop, and its lightning."""
        t = L.title_time(f) / (L.PLAY[0] + L.LENGTH - L.TITLE[0])
        wide = 1448 - 330 * t
        high = wide * H / W
        x, y = (1448 - wide) * 0.62, (1086 - high) * 0.20
        img = self.castle.resize((W, H), Image.LANCZOS, (x, y, x + wide, y + high))
        strike = max((1 - abs(f % 360 - k) / 3 for k in (22, 27, 61)), default=0)
        a = np.asarray(img, float) * self.edge
        if strike > 0:
            a = a * (1 + 0.5 * strike) + np.array([30, 24, 60]) * strike
        ramp = np.ones((H, 1, 1))
        ramp[330:, 0, 0] = np.linspace(1.0, 0.45, H - 330)
        img = Image.fromarray((a * ramp).clip(0, 255).astype("uint8"))
        img.paste(self.name, ((W - self.name.width) // 2, 236), self.name)
        credit = L.CREDIT <= f < L.TITLE[0]
        since = f - L.CREDIT if credit else L.title_time(f) - L.LENGTH + L.TITLE[0]                 # lit at frame 0, the card at rest
        d = ImageDraw.Draw(img)
        if L.START <= f < L.TITLE[0] or since % 16 < 11:
            d.text((W / 2, 410), "PRESS START" if credit else "INSERT COIN", font=font("GILB____.TTF", 40), fill=(255, 240, 150), anchor="mm", stroke_width=3, stroke_fill=(50, 10, 20))
        d.text((W / 2, 452), "© ARCWAVE 1983", font=font("GILB____.TTF", 19), fill=(240, 224, 206), anchor="mm", stroke_width=2, stroke_fill=(30, 10, 24))
        return img

    def story(self, f):
        if f >= IRIS[0]:
            return self.bow(f)
        return (self.in_hall if f < L.SCENES[1] else self.in_well if f < L.SCENES[2] else self.at_door)(f)

    def frame(self, f):
        """The tube at frame f of the clip: straight cuts, as the player's head jumped from one scene to the next, and a fade up to the title."""
        (p0, p1), (b0, b1) = L.PLAY, L.TITLE
        if f < L.START + 1:
            return self.title(f)
        if f < p0:
            return Image.blend(self.title(f), Image.new("RGB", (W, H), "black"), smooth(phase(f, L.START, p0 - 1)))
        if f < p1:
            return self.story(f)
        return Image.blend(Image.new("RGB", (W, H), "black"), self.title(f), smooth(phase(f, b0 + 2, b1)))
