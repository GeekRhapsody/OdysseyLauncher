"""The retro PC cards' CRT monitors, from their layouts' MONITOR (retro_pc_layout.py says what one holds): the front
shell, its opening sloping in to the tube's bowed window, the controls' strip under it, the tube's housing behind, and
the tilt-and-swivel foot. Blender's Python.

Each is measured from photographs of one real monitor (its layout names it). They differ where the real ones do: one's
trough runs the front's whole width, its controls thumb wheels under a lip; one's are wheels under a bowed panel; one's
are buttons in its front.
"""

from mathutils import Matrix, Vector

from amiga import curved, paint, rounded, solid
from mega_drive_cartridge import bevel, boolean, box, join
from retro_pc_layout import LABEL
from retro_pc_kit import barrel, bowed, cylinder, grid, loft, print_front, slab, turned


class Monitor:
    """A monitor being built, its front's bottom middle at the origin and its foot below it; build() stands it at its
    place. tint(obj, colour) colours a part, mat is its material, uv its front's region and label_uv
    its back's label's."""

    def __init__(self, spec, tint, mat, uv, label_uv, video):
        self.s, self.tint, self.mat, self.uv, self.label_uv, self.video = spec, tint, mat, uv, label_uv, video

    def printed(self, obj, nearest=None):
        """A part in the monitor's colour, its front printed."""
        front = self.s["front"]
        self.tint(obj, "monitor")
        return print_front(obj, self.mat, self.uv, -front["w"] / 2, front["h"], nearest=nearest)

    def shell(self):
        """The front shell, its opening cut; and the tube's glass."""
        f, o = self.s["front"], self.s["opening"]
        body = slab("bezel", bowed(0.0, 0.0, f["w"], f["h"], f["r"], f["drop"]), 0.0, f["deep"], self.mat)
        bevel(body, f["edge"], segments=3, angle=50)
        (ow, oh, orad), (iw, ih, irad) = o["outer"], o["inner"]
        outer = barrel(0.0, o["z"], ow, oh, orad, 0.0)
        inner = barrel(0.0, o["z"], iw, ih, irad, o["swell"])
        boolean(body, loft("opening", [(-8.0, outer), (0.01, outer), (o["recess"], inner),
                                       (o["recess"] + 14.0, inner)], self.mat))
        grid(self.printed(body, nearest=1.0), 24.0, "xz")
        h = ih + 2 * o["swell"] + 6.0
        glass = curved("glass", h * 4 / 3, h, o["bulge"], lambda a, b: (a, 1 - b), self.video, 20, 15)
        glass.data.transform(Matrix.Translation((0.0, o["recess"] + o["bulge"] * 0.35, o["z"])))
        return [body, glass]

    def rear(self):
        """The housing behind the front: its sections front to back, and the ribs across or along its top, the vents'
        dark between them."""
        sections = [(y, rounded(0.0, (z0 + z1) / 2, w, z1 - z0, r, 4)) for y, w, z0, z1, r in self.s["rear"]]
        housing = loft("housing", sections, self.mat)
        bevel(housing, 2.5, segments=2, angle=50)
        parts = [grid(self.tint(housing, "monitor"), 42.0)]
        y, _w, z0, z1, _r = self.s["rear"][-1]
        (w, h), mid = LABEL, (z0 + z1) / 2 + 10.0
        label = self.tint(box("label", -w / 2, w / 2, y - 1.0, y + 0.5, mid - h / 2, mid + h / 2, self.mat), "chrome")
        paint(label, self.mat, lambda co: self.label_uv(w / 2 - co.x, mid + h / 2 - co.z), lambda c, n, name: n.y > 0.9)
        parts.append(label)
        ribs = self.s["ribs"]
        (y0, z0), (y1, z1) = ribs["from"], ribs["to"]         # up the top's middle, from its front to its back
        along = Vector((0.0, y1 - y0, z1 - z0))
        up = Vector((0.0, z0 - z1, y1 - y0)).normalized()
        frame = Matrix((Vector((1.0, 0.0, 0.0)), along.normalized(), up)).transposed().to_4x4()
        frame = Matrix.Translation((0.0, y0, z0)) @ frame
        bars, count, w, tall = [], ribs["count"], ribs["w"], ribs["tall"]
        for k in range(count):
            if ribs["way"] == "across":
                at = along.length * (k + 0.5) / count
                bars.append(box("rib", -w / 2, w / 2, at - along.length / count * 0.3, at + along.length / count * 0.3,
                                -1.0, tall, self.mat))
            else:
                at = -w / 2 + w * (k + 0.5) / count
                bars.append(box("rib", at - w / count * 0.3, at + w / count * 0.3, 0.0, along.length, -1.0, tall,
                                self.mat))
        bars = grid(self.tint(join(bars, "ribs"), "monitor"), 90.0)
        slots = [self.tint(box("vents", a, b, along.length * 0.06, along.length * 0.94, -1.0, 0.25, self.mat), "vent")
                 for a, b in ribs["slots"]]
        for part in [bars] + slots:
            part.data.transform(frame)
        return parts + [bars] + slots

    def foot(self):
        """The foot: a base plate, its top sloping up to a round neck, and the bowl the monitor turns and tilts in."""
        f = self.s["foot"]
        below = -self.s["stand"]
        y0, y1 = f["y"]
        front, back, lip, crown = f["w"], f["back"], f["lip"], f["crown"]
        inset = 34.0

        def plate(k, z, dy=0.0):
            a, b = front / 2 - k, back / 2 - k
            return [(-a, y0 + k + dy, z), (a, y0 + k + dy, z), (b, y1 - k, z), (-b, y1 - k, z)]
        base = solid("foot", [plate(0.0, below), plate(0.0, below + lip), plate(inset, below + crown)], self.mat)
        bevel(base, 3.0, segments=2, angle=20)
        middle = (y0 + y1) / 2 + f.get("set", 0.0)
        neck, bowl = f["neck"], f["bowl"]
        stem = turned("neck", 0.0, middle, [(neck, below + crown - 2.0), (neck, below + crown + 14.0)], self.mat)
        dish = turned("bowl", 0.0, middle, [(neck * 0.9, below + crown + 12.0), (neck * 1.02, below + crown + 15.0),
                                           ((neck + bowl) / 2 + 3.0, below + crown + 26.0), (bowl, f["top"]),
                                           (bowl, f["top"] + 4.0)], self.mat)
        return [grid(self.tint(base, "stand"), 26.0, "xy"), self.tint(stem, "stand"), self.tint(dish, "stand")]

    # ---- The controls ------------------------------------------------------------------------------------------------

    def chin(self):
        """The strip under the front, set back from it: its controls on it."""
        c = self.s["chin"]
        w, h, back = c["w"], c["h"], c["set"]
        strip = slab("chin", rounded(0.0, 6.0 - h / 2, w, h + 12.0, c["r"], 4), back, back + c["deep"], self.mat)
        bevel(strip, 1.6, segments=2, angle=50)
        parts = [strip]
        if "notch" in c:                                      # its lower edge cut away over the wheels
            x0, x1, tall = c["notch"]
            boolean(strip, solid("notch", [[(x0 - d, y, -h - 1.0), (x1 + d, y, -h - 1.0), (x1, y, tall - h),
                                            (x0, y, tall - h)] for y, d in ((back - 1.0, 5.0), (back + 9.0, 0.0))],
                                 self.mat))
        grid(self.printed(strip, nearest=back + 1.0), 26.0, "xz")
        if "panel" in c:                                      # a second face on it, bowed along its top
            px, pw, ph, out = c["panel"]
            panel = slab("panel", rounded(px, -ph / 2, pw, ph, 2.0, 2), back - out, back + 1.0, self.mat)
            bevel(panel, 1.2, segments=2, angle=50)
            parts.append(grid(self.printed(panel, nearest=back - out + 1.0), 26.0, "x"))
        for x, z, r, y in c.get("wheels", ()):                # thumb wheels lying flat, their rims under a lip
            wheel = turned("wheel", x, y + r, [(r, z - 1.6), (r, z + 1.6)], self.mat, 20)
            dark = box("hollow", x - r * 0.95, x + r * 0.95, y + 2.2, y + 4.0, z - 2.6, z + 2.8, self.mat)
            parts += [self.tint(wheel, "wheel"), self.tint(dark, "vent")]
        return parts

    def controls(self):
        """The buttons, the rocker and the badge standing out of the front or the strip: (kind, x, z, w, h, y, out)."""
        parts = []
        for kind, x, z, w, h, y, out in self.s["controls"]:
            if kind == "round":
                part = cylinder(kind, x, z, w / 2, y - out, y + 1.0, self.mat, 24)
                bevel(part, min(1.2, out * 0.4), segments=2, angle=50)
            elif kind == "rocker":                            # leaning: its one end pressed in
                part = solid(kind, [[(x - w / 2, y + 1.0, z - h / 2), (x + w / 2, y + 1.0, z - h / 2),
                                     (x + w / 2, y + 1.0, z + h / 2), (x - w / 2, y + 1.0, z + h / 2)],
                                    [(x - w / 2, y - out, z - h / 2), (x + w / 2, y - out * 0.3, z - h / 2),
                                     (x + w / 2, y - out * 0.3, z + h / 2), (x - w / 2, y - out, z + h / 2)]], self.mat)
                bevel(part, 0.6, segments=1, angle=50)
                frame = box("frame", x - w / 2 - 0.9, x + w / 2 + 0.9, y - 0.12, y + 1.0, z - h / 2 - 0.9,
                            z + h / 2 + 0.9, self.mat)
                parts.append(self.tint(frame, "gap"))
            else:
                part = box(kind, x - w / 2, x + w / 2, y - out, y + 1.0, z - h / 2, z + h / 2, self.mat)
                bevel(part, min(0.8, out * 0.4), segments=2, angle=50)
            parts.append(self.printed(part, nearest=y - out * 0.2))
        for x, z, r, colour, y in self.s["leds"]:
            parts.append(self.tint(cylinder("led", x, z, r, y - 0.6, y + 1.0, self.mat, 12, tip=r * 0.6), colour))
        return parts

    def build(self):
        parts = self.shell() + self.rear() + self.foot() + self.controls()
        if "chin" in self.s:
            parts += self.chin()
        x, y, z = self.s["at"]
        turn = Matrix.Rotation(self.s.get("turn", 0.0), 4, "Z")
        for part in parts:
            part.data.transform(Matrix.Translation((x, y, z + self.s["stand"])) @ turn)
        return parts
