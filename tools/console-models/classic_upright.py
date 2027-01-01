"""The building kit of the golden age's upright cabinets, for Blender (arcade_midway.py, the Arcade card, and mame.py): one player's stick and a few buttons on a
panel let in between two sides of 3/4 inch board, whose curved front edge carries the T-moulding. It adds to big_blue.py's Cabinet what those need, and
works on a card's own layout, L, whose names arcade_midway_layout.py explains.
"""

import math

from mathutils import Matrix

from amiga import paint, solid
from arcade_kit_build import bevelled, diced, smoothed, trimmed
from big_blue import Cabinet
from mega_drive_cartridge import boolean, join, material, prism_x
from model3_layout import lean, up


class Upright(Cabinet):
    """The parts of a golden age upright, in the sizes and colours of the card's layout. m is the card's materials by name."""

    def sides(self, m, lower="inside", split=0.0):
        """The two sides, their art the same way round on both, as its words must read. Inside the cabinet they're dark, but for below the height split, where
        their front edges stand out past the front: those are in the colour lower."""
        L = self.L
        parts = self.board(m, "side", L.SIDE, L.MOULDED, (L.INNER, L.OUTER))
        for side, part in zip((-1, 1), parts):
            paint(part, m["case"], self.view("side", lambda co: (co.y if side > 0 else 2 * L.ART_MIDDLE - co.y, co.z)), lambda c, n, kind: n.x * side > 0.9)
            self.plain(part, m["case"], "inside", lambda c, n, kind: n.x * side < -0.9)
            self.plain(part, m["case"], lower, lambda c, n, kind: n.x * side < -0.9 and c.z < split)
        return parts

    def between(self, m, name, outline, colour, step=75.0, mat="case"):
        """A solid let in between the sides, cut to an outline (y, z), in one colour."""
        part = prism_x(name, outline, -self.L.INNER, self.L.INNER, m[mat])
        return self.plain(diced(part, step, "x"), m[mat], colour)

    def glass(self, m, region, opening=None, thick=6.0, mat="gloss"):
        """The glass over the screen with its printed border, and the opening in it: corners (x, s)."""
        L = self.L
        part = self.sheet(m, "glass", L.SURROUND, L.INNER, mat, region, thick=thick)
        if not opening:
            return part
        rings = [[(x, *up(L.SURROUND, s, out)) for x, s in opening] for out in (20.0, -40.0)]
        boolean(part, solid("opening", rings, material("cut", "#FFFFFF", 0.9)))
        return trimmed(self.plain(part, m["case"], "inside", lambda c, n, kind: kind == "cut"))

    def tube_on(self, m, slope):
        """The picture tube, lying on a slope."""
        s = self.L.SCREEN
        return smoothed(self.tube(m, Matrix.Translation((0.0, *up(slope, s["s"], -s["depth"]))) @ Matrix.Rotation(math.radians(-lean(slope)), 4, "X")))

    def level(self, m, outline, colour="dark"):
        """The control panel: a solid let in between the sides whose sloping top has the overlay printed on it."""
        part = bevelled(prism_x("panel", outline, -self.L.INNER, self.L.INNER, m["gloss"]), 5.0, 2)
        self.plain(diced(part, 75.0, "xy"), m["gloss"], colour)
        paint(part, m["gloss"], self.view("panel", lambda co: (co.x, co.y / math.cos(self.L.SLOPE))), lambda c, n, kind: n.z > 0.9)
        return smoothed(part, 30.0)

    def fixed(self, m, colours):
        """The controls that stay put: the stick's washer and every button's rim. colours: {name of BUTTONS' list: colour}."""
        L = self.L
        flat = [self.rod("washer", (*L.STICKS["p1"], 0.0), L.STICKS["washer"], 3.0, m["gloss"], "rubber", n=24)]
        for name, colour in colours.items():
            for x, v in L.BUTTONS[name]:
                flat.append(self.rim(m, x, v, L.BUTTONS["rim"], colour + "rim"))
        whole = join(flat, "controls")
        whole.data.transform(self.leant())
        return whole

    def moving(self, m, ball, colours):
        """The parts that move, each with the place it moves from: the stick, every button (a list's first under its own name) and the coin."""
        L = self.L
        stick = self.stick(m, ball)
        stick.data.transform(Matrix.Rotation(L.SLOPE, 4, "X"))
        parts = {"stick": (stick, self.leant(*L.STICKS["p1"], -L.STICKS["pivot"]).translation)}
        for name, colour in colours.items():
            for k, spot in enumerate(L.BUTTONS[name]):
                button = self.cap(m, 0.0, 0.0, L.BUTTONS["cap"], colour)
                button.data.transform(Matrix.Rotation(L.SLOPE, 4, "X"))
                parts[name + (str(k + 1) if k else "")] = (button, self.leant(*spot).translation)
        x, z = L.SLOTS[0]
        parts["coin"] = (self.coin(m), (x, L.BOX["front"] - L.DOOR["out"] + L.COIN["money"] / 2 + 3.0, z))
        for name, (part, _) in parts.items():
            part.name = name
        return parts
