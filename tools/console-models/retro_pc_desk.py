"""What stands in front of the retro PC cards' computers: the keyboard, the mouse, its cord and its pad; and the media
that go into their drives. The measurements are retro_pc_layout.py's. Blender's Python.
"""

import math

from mathutils import Matrix, Vector

import retro_pc_layout as K
from amiga import paint, rounded, solid
from card import curve
from mega_drive_cartridge import bevel, boolean, box, prism_x
from relief import strip
from retro_pc_kit import grid, tube


class Desk:
    """The parts on the desk, printed from the `print` atlas. tint(obj, colour) colours a part with its material mat."""

    def __init__(self, spec, tint, mat, atlas):
        self.s, self.tint, self.mat, self.atlas = spec, tint, mat, atlas

    def printed(self, obj, uv, up=0.9):
        paint(obj, self.mat, uv, lambda c, n, name: n.z > up)
        return obj

    # ---- The keyboard ------------------------------------------------------------------------------------------------

    def keyboard(self):
        """The keyboard where the set puts it: its case, its plate sunk in the top and cut open round each group of
        keys, and the keys. Returns (static parts, {the clip's keys' names: parts}, how a key moves, pressed)."""
        at = self.s.KEYBOARD
        kb = K.KEYBOARDS[at["kind"]]
        place = Matrix.Translation((at["at"][0], at["at"][1], 0.0)) @ Matrix.Rotation(math.radians(at["turn"]), 4, "Z")
        (py, pz), slope = K.plate(kb)
        on_plate = Matrix.Translation((0.0, py, pz)) @ Matrix.Rotation(slope, 4, "X")
        w, d = kb["width"], kb["depth"]
        top = self.atlas.uv("kb_top", w, d)

        def from_above(co):
            return top(co.x + w / 2, d - co.y)
        length = (kb["plate"][1][0] - kb["plate"][0][0]) / math.cos(slope)
        body = prism_x("keyboard", [(3.0, 1.0), (d - 9.0, 1.0), (d - 2.5, 4.0), (d, 11.0), (d - 1.2, kb["back"] - 0.4),
                                    (d - 4.0, kb["back"]), (0.0, kb["front"]), (0.0, 4.0)], -w / 2, w / 2, self.mat)
        bevel(body, kb["radius"], segments=2, angle=25)
        self.tint(body, "kbcase")
        half = kb["plate_w"] / 2
        tray = box("tray", -half, half, 0.0, length, 0.0, 14.0, self.mat)
        tray.data.transform(on_plate)
        boolean(body, self.tint(tray, "kbcase"))
        for x0, s0, x1, s1 in K.wells(kb):
            well = box("well", x0, x1, s0, s1, -K.WELL_DEEP, 9.0, self.mat)
            well.data.transform(on_plate)
            boolean(body, self.tint(well, "kbwell"))

        def on_top(c, n, name):                                # not the wells' floors, under the plate
            return n.z > 0.9 and c.z > pz + math.tan(slope) * (c.y - py) - 4.0
        paint(body, self.mat, from_above, on_top)
        static, moving = [grid(body, 21.0, "xy")], {}
        pressed = set(getattr(self.s, "PRESSES", {}))
        for key in K.keys(kb["windows"]):
            cap = self.key(kb, key)
            cap.data.transform(on_plate)
            self.tint(cap, key["colour"])
            self.printed(cap, from_above, 0.86)
            cap.data.transform(place)
            if key["name"] in pressed:
                moving[key["name"]] = cap
            else:
                static.append(cap)
        body.data.transform(place)
        travel = (place.to_3x3() @ on_plate.to_3x3()) @ Vector((0.0, 0.0, -K.PRESS))
        return static, moving, travel

    def key(self, kb, key):
        """A key, on the plate at its place: its skirt from the well, tapering to its top, which leans as its row's
        do."""
        x0, s0, x1, s1 = K.key_base(kb, key)
        tx0, ts0, tx1, ts1, h = K.key_top(kb, key)
        lean = math.tan(math.radians(K.ROW_TILT[key["row"]] if key["tall"] == 1 else 0.0))

        def ring(a0, b0, a1, b1, r, z, tilt=0.0):
            mid = (b0 + b1) / 2
            return [(x, y, z + tilt * (y - mid)) for x, y in rounded((a0 + a1) / 2, mid, a1 - a0, b1 - b0, r, 1)]
        e = 0.7
        return solid("key_" + key["name"], [ring(x0, s0, x1, s1, 0.9, -5.0), ring(x0, s0, x1, s1, 0.9, 0.0),
                                            ring(tx0 - e, ts0 - e, tx1 + e, ts1 + e, 2.0, h - e, lean),
                                            ring(tx0, ts0, tx1, ts1, 1.6, h, lean)], self.mat)

    def cables(self):
        return [self.tint(tube(c["name"], [Vector(p) for p in curve(c["points"], 8)], c["r"], self.mat),
                          c.get("colour", "cable")) for c in getattr(self.s, "CABLES", ())]

    # ---- The mouse and its pad ---------------------------------------------------------------------------------------

    def mouse(self):
        """The mouse, its middle at its origin on the pad's top, its buttons towards +y: a shell over a base, a groove
        round the buttons and one between them, a wheel if it has one."""
        spec = K.MICE[self.s.MOUSE["kind"]]
        h = spec["height"]
        outline = K.mouse_outline(spec)
        rings = []
        for z, k, back in ((0.0, 0.95, 0.0), (1.2, 0.985, 0.0), (h * 0.2, 1.0, 0.0), (h * 0.42, 0.985, 0.0),
                           (h * 0.62, 0.93, -1.5), (h * 0.78, 0.83, -4.0), (h * 0.9, 0.68, -6.5),
                           (h * 0.97, 0.45, -9.0), (h, 0.18, -10.0)):
            rings.append([(x * k, y * k + back, z) for x, y in outline])
        body = self.tint(solid("mouse", rings, self.mat), "mouse")
        length, split = spec["length"], spec["split"]
        front = length / 2
        cuts = [box("seam", spec["between"] - 0.5, spec["between"] + 0.5, front - split - spec["bow"], front + 2.0,
                    h * 0.30, h + 2.0, self.mat)]
        across = []
        for k in range(13):                                    # the buttons' back edge, bowed
            x = -40.0 + 80.0 * k / 12
            across.append((x, front - split - spec["bow"] * max(0.0, math.cos(math.pi * x / 40.0))))
        ring = across + [(x, y - 0.9) for x, y in reversed(across)]
        cuts.append(solid("seam", [[(x, y, z) for x, y in ring] for z in (h * 0.30, h + 2.0)], self.mat))
        for cut in cuts:                                       # each groove only as deep as the shell
            boolean(cut, self.inside(rings, 1.1))
            boolean(body, self.tint(cut, "mouse_dark"))
        parts = [body]
        if spec.get("wheel"):
            r, w, back, out = spec["wheel"]
            y = front - back
            z = self.height(rings, y) + out - r
            slot = box("slot", -w / 2 - 1.2, w / 2 + 1.2, y - r * 0.95, y + r * 0.95, h * 0.5, h + 3.0, self.mat)
            boolean(body, self.tint(slot, "mouse_dark"))
            wheel = solid("wheel", [[(x, y + r * math.cos(2 * math.pi * k / 24), z + r * math.sin(2 * math.pi * k / 24))
                                     for k in range(24)] for x in (-w / 2, w / 2)], self.mat)
            bevel(wheel, 0.8, segments=2, angle=50)
            parts.append(self.tint(wheel, "wheel"))
        y0, y1, x0, x1 = spec["mark"]                          # its badge: only the faces wholly on it are printed
        top = self.atlas.uv("mouse_top", x1 - x0, y1 - y0)
        self.decal(parts, body, (x0, x1, y0, y1), lambda co: top(co.x - x0, y1 - co.y))
        return parts

    def decal(self, parts, body, place, uv):
        """A patch lying on the mouse's shell, (x0, x1, y0, y1), printed: dropped onto it from above."""
        x0, x1, y0, y1 = place
        rows = []
        for j in range(5):
            row = []
            for i in range(9):
                x, y = x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * j / 4
                hit, at, _normal, _face = body.ray_cast(Vector((x, y, 90.0)), Vector((0.0, 0.0, -1.0)))
                assert hit, "the badge hangs over the mouse's edge"
                row.append((x, y, at.z + 0.12))
            rows.append(row)
        patch = strip("mark", rows, self.mat)
        paint(patch, self.mat, uv, lambda c, n, name: True)
        parts.append(patch)

    @staticmethod
    def height(rings, y):
        """How high the mouse's shell is over its middle line at y."""
        best = 0.0
        for a, b in zip(rings, rings[1:]):
            ya, yb = max(p[1] for p in a), max(p[1] for p in b)
            if yb <= y <= ya:
                best = max(best, a[0][2] + (b[0][2] - a[0][2]) * (ya - y) / max(1e-6, ya - yb))
        return best or rings[-1][0][2]

    def inside(self, rings, by):
        """The mouse's shell taken in by `by`: what a groove leaves standing."""
        def pull(p, z):
            r = math.hypot(p[0], p[1])
            k = max(0.0, 1 - by / r) if r else 1.0
            return (p[0] * k, p[1] * k, z)
        return solid("inside", [[pull(p, max(-0.5, p[2] - by * 0.7)) for p in ring] for ring in rings], self.mat)

    def mouse_cord(self):
        """The mouse's cord, from its front away behind the computer (its layout gives it as the desk has it), in the
        mouse's own frame, as it moves with it."""
        spec = K.MICE[self.s.MOUSE["kind"]]
        back = Matrix.Rotation(-math.radians(self.s.MOUSE["turn"]), 3, "Z")
        points = [(0.0, spec["length"] / 2 - 3.0, 9.0)] + [back @ Vector(p) for p in self.s.MOUSE["cord"]]
        return self.tint(tube("mouse_cord", [Vector(p) for p in curve(points, 7)], 1.9, self.mat), "mouse_cord")

    def pad(self):
        """The mouse pad, its top printed."""
        (w, d), t, r = K.PAD["size"], K.PAD["thickness"], K.PAD["radius"]
        mp = self.s.MOUSE
        part = solid("pad", [[(x, y, z) for x, y in rounded(0.0, 0.0, w, d, r, 4)] for z in (0.0, t)], self.mat)
        self.tint(part, "pad")
        top = self.atlas.uv("pad", w, d)
        self.printed(part, lambda co: top(co.x + w / 2, d / 2 - co.y))
        grid(part, 24.0, "xy")
        part.data.transform(Matrix.Translation((mp["pad"][0], mp["pad"][1], 0.0))
                            @ Matrix.Rotation(math.radians(mp["pad_turn"]), 4, "Z"))
        return part

    # ---- The media ---------------------------------------------------------------------------------------------------

    def floppy(self):
        """The 3.5-inch floppy, its middle at its origin, lying flat, its shutter's end towards +y (into the drive), its
        label up: a corner cut off, the shutter standing on it."""
        (w, length), t = K.FLOPPY["size"], K.FLOPPY["thickness"]
        a, b, c = w / 2, length / 2, 3.6
        outline = [(-a, -b), (a, -b), (a, b - c), (a - c, b), (-a, b)]
        part = solid("disk", [[(x, y, z) for x, y in outline] for z in (-t / 2, t / 2)], self.mat)
        bevel(part, 0.5, segments=1)
        self.tint(part, "disk")
        shutter = self.tint(box("shutter", -30.0, 21.0, b - 31.0, b + 0.3, -t / 2 - 0.25, t / 2 + 0.25, self.mat),
                            "shutter")
        top, under = self.atlas.uv("floppy", w, length), self.atlas.uv("floppy_under", w, length)
        for obj in (part, shutter):
            paint(obj, self.mat, lambda co: top(co.x + a, b - co.y), lambda n_, n, name: n.z > 0.9)
            paint(obj, self.mat, lambda co: under(a - co.x, b - co.y), lambda n_, n, name: n.z < -0.9)
        return [part, shutter]

    def cd(self):
        """The CD, its middle at its origin, its label up, its data side silver, its hole through it."""
        r, t, hole = K.CD["radius"], K.CD["thickness"], K.CD["hole"]
        n = 56
        rows = [[(q * math.cos(2 * math.pi * k / n), q * math.sin(2 * math.pi * k / n), z) for k in range(n)]
                for q, z in ((hole, -t / 2), (r, -t / 2), (r, t / 2), (hole, t / 2), (hole, -t / 2))]
        disc = self.tint(strip("cd", rows, self.mat, closed=True), "disc")
        label = self.atlas.uv("cd", 2 * r, 2 * r)
        return self.printed(disc, lambda co: label(co.x + r, r - co.y))
