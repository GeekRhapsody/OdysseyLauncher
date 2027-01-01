"""The two "Big Blue" cards' building kit, for Blender (cps1.py and cps2.py; big_blue_shape.py has what their layouts share): sides cut from board with
their T-moulding, the faces let in between them, the leaning control panel with its bat-topped sticks, and the coin door. It works on a card's own
layout, L, whose names cps1_layout.py explains, and on arcade_kit_build.py, which has what every arcade cabinet's card uses.
"""

import math

from mathutils import Matrix

from amiga import paint, solid
from arcade_kit_build import Parts, bevelled, diced, smoothed, trimmed
from big_blue_shape import BOARD, INNER, OUTER, mirrored, rounded
from mega_drive_cartridge import boolean, join, material, prism_x
from model3_layout import lean, up
from relief import lathe


def up_slope(slope):
    """Where a corner is on a slope: across, and up it from its foot."""
    (y0, z0), _ = slope
    a = math.radians(lean(slope))
    return lambda co: (co.x, (co.y - y0) * math.sin(a) + (co.z - z0) * math.cos(a))


class Cabinet(Parts):
    """The parts of a Big Blue, in the sizes and colours of the card's layout. m is the card's materials by name."""

    def board(self, m, name, corners, moulded, x=(INNER, OUTER), region=None):
        """An upright board and its mirror image, x across, cut to an outline of corners (y, z, radius). Its edge carries the T-moulding from the first
        corner to the one numbered moulded; its outer face is printed with a region, if one is given."""
        outline = rounded(corners)
        last = corners[moulded - 1][:2]
        stop = min(range(len(outline)), key=lambda k: math.dist(outline[k], last))
        edges = [((y0 + y1) / 2, (z0 + z1) / 2) for (y0, z0), (y1, z1) in zip(outline[:stop], outline[1:stop + 1])]
        lines = list(zip(outline[:stop], outline[1:stop + 1]))

        def beside(c):
            """Whether a face lies along the moulded edge."""
            return any(away((c.y, c.z), a, b) < 2.5 for a, b in lines)
        parts = []
        for side in (-1, 1):
            part = prism_x(name, outline, *sorted((side * x[0], side * x[1])), m["case"])
            part = diced(bevelled(part, 3.5), 75.0, "yz")
            self.plain(part, m["case"], "body")
            if region:
                paint(part, m["case"], self.view(region, lambda co: (co.y, co.z)), lambda c, n, kind: n.x * side > 0.9)
            if edges:
                self.plain(part, m["case"], "mould", lambda c, n, kind: abs(n.x) < 0.9 and beside(c))
            parts.append(smoothed(part, 30.0))
        return parts

    def sheet(self, m, name, slope, half, mat="case", region=None, colour=None, thick=8.0, step=60.0):
        """A flat face let in between the sides, in a slope, printed with a region or in one colour."""
        high = math.dist(*slope)
        rings = [[(x, *up(slope, s, out)) for x, s in ((-half, 0.0), (half, 0.0), (half, high), (-half, high))] for out in (-thick, 0.0)]
        part = solid(name, rings, m[mat])
        a = math.radians(lean(slope))
        diced(part, step, "xz")
        self.plain(part, m[mat], colour or "dark")
        if region:
            paint(part, m[mat], self.view(region, up_slope(slope)), lambda c, n, kind: -n.y * math.cos(a) + n.z * math.sin(a) > 0.9)
        return part

    def surround(self, m, region=None):
        """The screen's surround, with the hole in it whose sides run in to the tube."""
        L = self.L
        part = self.sheet(m, "surround", L.SURROUND, INNER, "gloss", region, thick=L.OPENING["deep"] + 8.0)
        hole, tube = L.OPENING, L.SCREEN["tube"]
        rings = []
        for out in (20.0, -60.0):
            t = -out / hole["deep"]
            x = hole["x"] + (tube[0] / 2 + 1.0 - hole["x"]) * t
            low, high = (edge + (L.SCREEN["s"] + side * (tube[1] / 2 + 1.0) - edge) * t for edge, side in zip(hole["s"], (-1, 1)))
            rings.append([(a, *up(L.SURROUND, s, out)) for a, s in ((-x, low), (x, low), (x, high), (-x, high))])
        boolean(part, solid("opening", rings, material("cut", "#FFFFFF", 0.9)))
        return trimmed(self.plain(part, m["case"], "inside", lambda c, n, kind: kind == "cut"))

    def tube_at(self, m):
        L = self.L
        return self.tube(m, Matrix.Translation((0.0, *up(L.SURROUND, L.SCREEN["s"], -L.SCREEN["depth"]))) @ Matrix.Rotation(math.radians(-lean(L.SURROUND)), 4, "X"))

    # ---- The control panel -------------------------------------------------------------------------------------------------

    def leant(self, x=0.0, v=0.0, out=0.0):
        """The panel's own frame: its turn, and the place of (x, v) on its top, out of it."""
        a = self.L.SLOPE
        return Matrix.Translation((x, v * math.cos(a) - out * math.sin(a), self.L.PANEL_Z + v * math.sin(a) + out * math.cos(a))) @ Matrix.Rotation(a, 4, "X")

    def panel(self, m):
        """The panel's board, its overlay printed on its top and the T-moulding round its edge, on the apron under it."""
        L = self.L
        run = 1 / math.cos(L.SLOPE)
        plan = mirrored([(x, y * run) for x, y in L.PLAN])
        rings = [[(x, y, z) for x, y in plan] for z in (-BOARD, 0.0)]
        top = bevelled(solid("panel", rings, m["case"]), 2.5)
        diced(top, 70.0, "xy")
        self.plain(top, m["case"], "mould")
        paint(top, m["case"], self.view("panel", lambda co: (co.x, co.y)), lambda c, n, kind: n.z > 0.9)
        top.data.transform(self.leant())
        rise = math.tan(L.SLOPE)
        plan = mirrored(L.APRON["plan"])
        rings = [[(x, y, L.APRON["foot"]) for x, y in plan], [(x, y, L.PANEL_Z - BOARD * 1.02 + y * rise) for x, y in plan]]
        apron = diced(solid("apron", rings, m["case"]), 70.0, "x")
        self.plain(apron, m["case"], "apron")
        self.plain(apron, m["case"], "inside", lambda c, n, kind: n.z < -0.9)
        return [smoothed(top, 30.0), smoothed(apron, 30.0)]

    def bat(self, m, colour):
        """An American joystick, its top a bat's, its pivot at its origin, leant with the panel."""
        s = self.L.STICKS
        foot, high, r = s["pivot"], s["pivot"] + s["high"], s["bat"]
        rows = [(s["shaft"], foot - 6.0), (s["shaft"], foot + 22.0), (r * 0.58, foot + 25.0), (r * 0.66, high - 36.0), (r * 0.94, high - 21.0), (r, high - 13.0), (r * 0.86, high - 5.0),
                (r * 0.5, high - 0.8), (0.0, high)]
        part = smoothed(self.plain(lathe("bat", rows, m["gloss"], 20), m["gloss"], colour), 50.0)
        part.data.transform(Matrix.Rotation(self.L.SLOPE, 4, "X"))
        return part

    def controls(self, m, moving, sticks="black", washer="black", start="ivory"):
        """The fixed controls: every rim and washer, and the caps and sticks the clip doesn't move. moving: the 1P buttons' numbers it does."""
        L = self.L
        flat = []
        for who in ("p1", "p2"):
            flat.append(self.rod("washer", (*L.STICKS[who], 0.0), L.STICKS["washer"], 3.5, m["gloss"], washer, n=24))
            for k, ((x, v), colour) in enumerate(zip(L.BUTTONS[who], L.COLOURED[who])):
                flat.append(self.rim(m, x, v, L.BUTTONS["rim"], colour + "rim"))
                if who == "p2" or k not in moving:
                    flat.append(self.cap(m, x, v, L.BUTTONS["cap"], colour))
        for k, (x, v) in enumerate(L.BUTTONS["start"]):
            flat.append(self.rim(m, x, v, L.BUTTONS["rim"], start + "rim"))
            if k:
                flat.append(self.cap(m, x, v, L.BUTTONS["cap"], start))
        whole = join(flat, "controls")
        whole.data.transform(self.leant())
        lever = self.bat(m, sticks)
        lever.data.transform(Matrix.Translation(self.leant(*L.STICKS["p2"], -L.STICKS["pivot"]).translation))
        return [whole, lever]

    def players(self, m, moving, sticks="black", start="ivory"):
        """The parts the clip moves, each with the place it moves from: the 1P stick, its buttons {name: number}, 1P START and the coin."""
        L = self.L
        parts = {"stick": (self.bat(m, sticks), self.leant(*L.STICKS["p1"], -L.STICKS["pivot"]).translation)}
        spots = {name: (L.BUTTONS["p1"][k], L.COLOURED["p1"][k]) for name, k in moving.items()}
        for name, (spot, colour) in dict(spots, start=(L.BUTTONS["start"][0], start)).items():
            button = self.cap(m, 0.0, 0.0, L.BUTTONS["cap"], colour)
            button.data.transform(Matrix.Rotation(L.SLOPE, 4, "X"))
            parts[name] = (button, self.leant(*spot).translation)
        x, z = L.SLOTS[0]
        parts["coin"] = (self.coin(m), (x, L.BOX["front"] - L.DOOR["out"] + L.COIN["money"] / 2 + 3.0, z))
        for name, (part, _) in parts.items():
            part.name = name
        return parts

    def press(self, deep):
        """How far a button goes along the panel's own depth, as the (y, z) of a pose."""
        return dict(y=deep * math.sin(self.L.SLOPE), z=-deep * math.cos(self.L.SLOPE))

    # ---- The coin door -----------------------------------------------------------------------------------------------------

    def door(self, m, region):
        """The coin door, standing a little out of the front, its slots, returns and locks on it."""
        L = self.L
        (x0, x1), (z0, z1), front = L.DOOR["x"], L.DOOR["z"], L.BOX["front"]
        outline = rounded([(x0, z0, L.DOOR["r"]), (x1, z0, L.DOOR["r"]), (x1, z1, L.DOOR["r"]), (x0, z1, L.DOOR["r"])])
        rings = [[(x, y, z) for x, z in outline] for y in (front + 4.0, front - L.DOOR["out"])]
        part = bevelled(solid("door", rings, m["gloss"]), 3.0)
        self.plain(part, m["gloss"], "dark")
        paint(part, m["gloss"], self.view(region, lambda co: (co.x, co.z)), lambda c, n, kind: n.y < -0.9)
        parts = [smoothed(part, 30.0)]
        face = Matrix.Rotation(math.radians(90.0), 4, "X")
        return parts + [self.rod("lock", (x, front - L.DOOR["out"], z), 9.0, 7.0, m["metal"], "steel", face) for x, z in L.LOCKS]


def away(p, a, b):
    """How far the point p is from the line between a and b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(1e-9, dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
