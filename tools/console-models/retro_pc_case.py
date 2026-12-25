"""The retro PC cards' cases, from their layouts' CASE and FRONT (retro_pc_layout.py says what they hold): the cover,
the moulded front with its bays, and in the bays the drives, each a face of its own. Blender's Python.

A front's places are millimetres across from its left edge (a) and down from its top (b), as they were measured from
photographs of real cases, by the drives in them (a 5.25-inch drive's face is 146 to 148 x 41.3 to 42.3 mm, a 3.5-inch
one's 101.6 x 25.4).
"""

import math

from mathutils import Matrix, Vector

from amiga import paint, rounded, solid
from mega_drive_cartridge import bevel, boolean, box
from retro_pc_kit import cylinder, grid, print_front, slab

GAP = 0.9                                       # the dark line round a drive in its bay


class Case:
    """A case being built, its front's bottom middle at the origin, on the desk. tint(obj, colour) colours a part, mat
    its material, swatch(colour) a colour's UVs and uv its front's region (drawn from its
    top left), back_uv its back's (from behind)."""

    def __init__(self, spec, tint, swatch, mat, uv, back_uv):
        self.s, self.c, self.tint, self.swatch, self.mat = spec, spec.CASE, tint, swatch, mat
        self.uv, self.back_uv = uv, back_uv
        self.x0, self.top = -self.c["w"] / 2, self.c["feet"] + self.c["h"]

    def at(self, a, b):
        return self.x0 + a, self.top - b

    def tint_front(self, obj):
        """Takes a drive's printing off again: turned on its end, it no longer lies where the front's region has it."""
        paint(obj, self.mat, self.swatch("drive"), lambda c, n, name: n.y < -0.9)

    def printed(self, obj, nearest):
        return print_front(obj, self.mat, self.uv, self.x0, self.top, nearest=nearest)

    def block(self, name, a, b, w, h, y0, y1, colour, edge=0.6, printed=True):
        """A box in the front's frame, its face at y0, its edges softened."""
        x, z = self.at(a, b)
        part = box(name, x, x + w, y0, y1, z - h, z, self.mat)
        if edge:
            bevel(part, edge, segments=2 if edge > 0.7 else 1)
        self.tint(part, colour)
        return self.printed(part, y0 + 0.3) if printed else part

    def cut(self, part, cutter, colour="vent"):
        boolean(part, self.tint(cutter, colour))

    def hole(self, part, a, b, w, h, deep, y=0.0, colour="vent"):
        """A square hole in a part, deep from its face at y."""
        x, z = self.at(a, b)
        self.cut(part, box("hole", x, x + w, y - 20.0, y + deep, z - h, z, self.mat), colour)

    def scoop(self, part, a, b, w, h, deep, y, colour):
        """A finger's hollow: deep at its top, running out to the face at its foot, its ends sloping."""
        x, z = self.at(a, b)
        end = min(4.0, w / 6)
        x0, x1, foot = x - end * 0.2, x + w + end * 0.2, z - h - 0.2
        self.cut(part, solid("scoop", [[(x0, y - 6.0, z), (x1, y - 6.0, z), (x1, y - 6.0, foot), (x0, y - 6.0, foot)],
                                       [(x + end, y + deep, z), (x + w - end, y + deep, z),
                                        (x + w - end, y + 0.02, z - h), (x + end, y + 0.02, z - h)]], self.mat), colour)

    # ---- The drives: each its parts, its face at y, its top left at (a, b) -------------------------------------------

    def floppy35(self, a, b, y, eject=True, upright=False):
        """A 3.5-inch drive's face: its slot, the thumb's hollow under its middle, the light and the button."""
        face = self.block("floppy35", a, b, 101.6, 25.4, y, y + 9.0, "drive")
        self.hole(face, a + 4.8, b + 5.2, 92.0, 4.6, 8.5, y)
        self.scoop(face, a + 36.0, b + 9.7, 33.0, 11.0, 4.6, y, "drive")
        self.hole(face, a + 24.5, b + 17.6, 6.0, 2.4, 1.2, y, "led_off")
        parts = [grid(self.printed(face, y + 0.3), 12.0)]
        if eject:
            parts.append(self.block("button", a + 78.5, b + 14.4, 13.0, 6.0, y - 2.4, y + 1.0, "drive", 0.8))
        if upright:                                           # turned clockwise, its left end up, as slim cases have it
            x, z = self.at(a, b)
            turn = Matrix(((0.0, 0.0, 1.0, x + 25.4 - z), (0.0, 1.0, 0.0, 0.0), (-1.0, 0.0, 0.0, z + x),
                           (0.0, 0.0, 0.0, 1.0)))
            for part in parts:
                self.tint_front(part)
                part.data.transform(turn)
        return parts

    def floppy525(self, a, b, y):
        """A 5.25-inch drive's face with no disk in: its slot, a hollow over and under its middle for the fingers, and
        the lever lying level, at the end of the hollow (it turns down over the slot to lock)."""
        face = self.block("floppy525", a, b, 146.0, 41.3, y, y + 9.0, "drive_dark")
        self.hole(face, a + 59.0, b + 3.0, 39.0, 11.0, 5.0, y, "drive_dark")
        self.scoop(face, a + 60.0, b + 16.0, 40.0, 17.4, 5.0, y, "drive_dark")
        self.hole(face, a + 100.0, b + 16.0, 35.5, 17.4, 1.2, y, "drive_dark")
        self.hole(face, a + 7.0, b + 13.0, 134.0, 3.4, 8.5, y)
        self.hole(face, a + 12.4, b + 4.8, 9.5, 3.6, 1.0, y, "led_off")
        x, z = self.at(a + 104.0, b + 8.4)
        hub = cylinder("hub", x, z, 6.6, y - 6.0, y + 1.0, self.mat, 24)
        bevel(hub, 1.2, segments=2, angle=50)
        arm = slab("lever", [(x, z - 5.0), (x + 14.0, z - 6.6), (x + 33.0, z - 6.6), (x + 36.0, z - 3.6),
                             (x + 36.0, z - 0.6), (x + 33.0, z + 1.4), (x + 13.0, z + 1.4), (x + 5.0, z + 5.6),
                             (x, z + 5.6)], y - 9.0, y - 3.4, self.mat)
        bevel(arm, 1.4, segments=2)
        return [grid(self.printed(face, y + 0.3), 14.0), self.tint(hub, "lever"), self.tint(arm, "lever")]

    def adapter35(self, a, b, y, eject=True):
        """A 3.5-inch drive in a 5.25-inch bay, in its frame."""
        frame = self.block("adapter", a, b, 146.0, 41.3, y, y + 9.0, "drive_dark")
        self.hole(frame, a + 21.0, b + 9.1, 102.6, 26.4, 8.0, y)
        return [grid(self.printed(frame, y + 0.3), 14.0)] + self.floppy35(a + 21.5, b + 9.6, y + 0.8, eject)

    def cd_face(self, a, b, y, tray, buttons):
        """A CD-ROM drive's face: the jack, the volume's wheel, the light and its buttons, under the tray's front (or
        the opening for it) or a caddy's flap. tray: its front's (a, b, w, h) on the face."""
        face = self.block("cdrom", a, b, 148.0, 42.0, y, y + 9.0, "drive")
        ta, tb, tw, th = tray
        self.hole(face, a + ta - 0.5, b + tb - 0.5, tw + 1.0, th + 1.0, 8.5, y)
        self.hole(face, a + 27.0, b + 29.4, 14.0, 5.6, 2.2, y, "vent")
        self.hole(face, a + 52.0, b + 30.6, 5.0, 2.2, 1.0, y, "led_off")
        x, z = self.at(a + 16.0, b + 32.0)
        self.cut(face, cylinder("jack", x, z, 2.2, y - 4.0, y + 6.0, self.mat, 16))
        wheel = self.block("wheel", a + 28.4, b + 30.0, 11.2, 4.4, y - 0.7, y + 2.0, "wheel", 0.4, printed=False)
        parts = [grid(self.printed(face, y + 0.3), 14.0), wheel]
        for ba, bb, bw, bh in buttons:
            parts.append(self.block("button", a + ba, b + bb, bw, bh, y - 1.4, y + 1.0, "drive", 0.8))
        return parts

    def blank(self, a, b, w, h, y, colour="bezel"):
        return [grid(self.block("blank", a, b, w, h, y, y + 6.0, colour, 0.8), 16.0)]

    # ---- The rest ----------------------------------------------------------------------------------------------------

    def keylock(self, a, b, y):
        """A tubular lock: its chrome ring, the key's ring round a pin."""
        x, z = self.at(a, b)
        ring = cylinder("lock", x, z, 7.4, y - 1.6, y + 1.0, self.mat, 28)
        bevel(ring, 0.8, segments=2, angle=50)
        self.tint(ring, "chrome")
        self.cut(ring, cylinder("throat", x, z, 4.6, y - 5.0, y + 0.6, self.mat, 20))
        return [ring, self.tint(cylinder("pin", x, z, 3.1, y - 1.2, y + 1.0, self.mat, 16), "chrome")]

    def button(self, kind, a, b, w, h, y, out, colour):
        """A button, its middle at (a, b): round, or an oblong one (`square`)."""
        x, z = self.at(a, b)
        if kind == "round":
            part = cylinder(kind, x, z, w / 2, y - out, y + 1.0, self.mat, 28)
            rim = cylinder("rim", x, z, w / 2 + 0.6, y - 0.1, y + 0.8, self.mat, 28)
        else:
            part = slab(kind, rounded(x, z, w, h, min(1.4, h / 3), 2), y - out, y + 1.0, self.mat)
            rim = slab("rim", rounded(x, z, w + 1.2, h + 1.2, min(1.8, h / 3), 2), y - 0.1, y + 0.8, self.mat)
        bevel(part, min(1.0, out * 0.4), segments=2, angle=50)
        self.tint(part, colour)
        return [self.printed(part, y - out + 0.2), self.tint(rim, "gap")]

    def cover(self):
        """The sheet metal cover behind the front, a step in from it, and the feet."""
        c = self.c
        w, back, front, z0 = c["w"], c["d"], c["bezel"], c["feet"]
        inset = c.get("inset", 1.6)
        body = box("cover", -w / 2 + inset, w / 2 - inset, front + 2.2, back, z0, self.top - inset, self.mat)
        bevel(body, 2.2, segments=2)
        self.tint(body, "case")
        paint(body, self.mat, lambda co: self.back_uv(w / 2 - co.x, self.top - co.z), lambda n_, n, name: n.y > 0.9)
        parts = [grid(body, 34.0)]
        seam = box("seam", -w / 2 + inset + 0.6, w / 2 - inset - 0.6, front - 1.0, front + 2.8, z0 + 0.6,
                   self.top - inset + 0.15, self.mat)
        parts.append(self.tint(seam, "bezel_dark"))
        for x in (-w / 2 + 26.0, w / 2 - 26.0):
            for y in (front + 16.0, back - 34.0):
                parts.append(self.tint(cylinder_up("foot", x, y, 11.0, 0.0, z0 + 1.0, self.mat), "rubber"))
        return parts

    def bezel(self):
        """The front's moulding before its bays: flat, or bowed in plan (CASE's `bow`)."""
        c = self.c
        w, z0, deep, bow = c["w"], c["feet"], c["bezel"], c.get("bow", 0.0)
        across = 12 if bow else 1
        plan = [(-w / 2 + w * k / across, -bow * math.sin(math.pi * k / across) if bow else 0.0)
                for k in range(across + 1)] + [(w / 2, deep), (-w / 2, deep)]
        body = solid("bezel", [[(x, y, z) for x, y in plan] for z in (z0, self.top)], self.mat)
        bevel(body, c.get("edge", 3.0), segments=3, angle=50)
        return self.tint(body, "bezel")

    def bay(self, body, a, b, w, h, y=0.0, deep=9.0):
        self.hole(body, a - GAP, b - GAP, w + 2 * GAP, h + 2 * GAP, deep, y, "gap")

    def grooves(self, body, lines, colour="bezel_dark"):
        """Lines cut in the front, each (a0, b0, a1, b1, width, depth), in one cut where they don't meet."""
        for a0, b0, a1, b1, wide, deep in lines:
            p, q = Vector(self.at(a0, b0)), Vector(self.at(a1, b1))
            side = Vector((q.y - p.y, p.x - q.x)).normalized() * wide / 2
            ring = [p + side, q + side, q - side, p - side]
            self.cut(body, solid("groove", [[(v.x, -4.0, v.y) for v in ring], [(v.x, deep, v.y) for v in ring]],
                                 self.mat), colour)


def cylinder_up(name, x, y, r, z0, z1, mat, n=16):
    return solid(name, [[(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), z)
                         for k in range(n)] for z in (z0, z1)], mat)
