"""The building kit of the two candy cabinets made as one bowed body, for Blender (atomiswave.py and stv.py): the body from its plans with the hole for the
tube in it, the control panel on its lean with its plate and controls, the castors, and the finish they share. It works on
a card's own layout, L, whose names atomiswave_layout.py explains, and on big_blue.py and arcade_kit_build.py, which have the rest.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix

from amiga import paint, solid
from arcade_kit import pressed
from arcade_kit_build import alight, bevelled, diced, dropped, smoothed, trimmed
from big_blue import Cabinet
from card import finish
from clip import Pose
from mega_drive_cartridge import boolean, box, join, material, prism_x
from model3_layout import lean, up
from relief import shade

ROUGHNESS = dict(case=0.5, metal=0.45, gloss=0.35, lit=0.9, video=0.6)     # the lit parts catch no reflection of the launcher's sky
FACING = Matrix.Rotation(math.radians(90.0), 4, "X")         # a part that stood up, turned to face the player


class Candy(Cabinet):
    """The parts of a candy cabinet, in the sizes and colours of the card's layout. m is the card's materials by name."""

    def body(self, m, step=70.0):
        """The body, white, its sides a shade darker, as the launcher's light falls full on them; and the hole whose sides run in to the tube."""
        L = self.L
        plans = [(z, L.half_plan(z)) for z in L.STATIONS]
        shell = solid("body", [[(x, y, z) for x, y in half + [(-x, y) for x, y in reversed(half[1:])]] for z, half in plans], m["case"])
        hole, tube = L.OPENING, L.SCREEN["tube"]
        rings = []
        for out in (70.0, -50.0):
            t = -out / hole["deep"]
            x = hole["x"] + (tube[0] / 2 + 1.0 - hole["x"]) * t
            low, high = (edge + (L.SCREEN["s"] + side * (tube[1] / 2 + 1.0) - edge) * t for edge, side in zip(hole["s"], (-1, 1)))
            rings.append([(a, *up(L.MONITOR, s, out)) for a, s in ((-x, low), (x, low), (x, high), (-x, high))])
        boolean(shell, solid("opening", rings, material("cut", "#FFFFFF", 0.9)))
        diced(shell, step, "x")
        self.plain(shell, m["case"], "white", lambda c, n, kind: kind == "case")
        self.plain(shell, m["case"], "flank", lambda c, n, kind: kind == "case" and abs(n.x) > 0.55)
        self.plain(shell, m["case"], "side", lambda c, n, kind: kind == "case" and abs(n.x) > 0.95)
        return trimmed(self.plain(shell, m["lit"], "well", lambda c, n, kind: kind == "cut"))      # rough, so that no light glances off it

    def tube_at(self, m):
        s = self.L.SCREEN
        return self.tube(m, Matrix.Translation((0.0, *up(self.L.MONITOR, s["s"], -s["depth"]))) @ Matrix.Rotation(math.radians(-lean(self.L.MONITOR)), 4, "X"))

    def wheel(self, m, x, y, r=24.5, wide=22.0):
        """A castor's wheel on the floor."""
        rim = [(y + r * math.cos(math.radians(a)), r + 0.5 + r * math.sin(math.radians(a))) for a in range(0, 360, 24)]
        return smoothed(self.plain(prism_x("castor", rim, x - wide / 2, x + wide / 2, m["case"]), m["case"], "rubber"))

    # ---- The control panel -------------------------------------------------------------------------------------------------

    def panel(self, m, plate="slot", slot="black"):
        """The control panel on its lean, its overlay printed on its top, and the coin plate with its slot."""
        L = self.L
        shell = solid("panel", [[(x, v, z) for x, v in L.panel_outline(inset)] for z, inset in L.PANEL_RINGS], m["case"])
        self.plain(diced(shell, 60.0, "xy"), m["case"], "white")
        above = self.view("panel", lambda co: (co.x, co.y))
        paint(shell, m["case"], above, lambda c, n, kind: n.z > 0.95)
        x0, x1, v0, v1 = L.COIN["plate"]
        cover = self.plain(bevelled(box("plate", x0, x1, v0, v1, -2.0, L.COIN["high"], m["metal"]), 1.6), m["metal"], plate)
        (x, v), (wide, far) = L.COIN["at"], L.COIN["slot"]
        gap = self.plain(box("gap", x - wide / 2, x + wide / 2, v - far / 2, v + far / 2, 0.0, L.COIN["high"] + 0.4, m["metal"]), m["metal"], slot)
        return [self.laid(part) for part in (smoothed(shell, 40.0), cover, gap)]

    def laid(self, part, *at):
        """A part built on the panel's own frame, set down on the panel."""
        part.data.transform(self.leant(*at))
        return part

    def controls(self, m, colours, start, moving, players=("p1", "p2")):
        """The controls the clip doesn't move: every rim and washer, the other player's stick, and the caps that stand still. colours: each player's stick
        and his buttons' colour; moving: how many of the first player's buttons the clip moves."""
        L, b, flat = self.L, self.L.BUTTONS, []
        for who in players:
            flat.append(self.rod("washer", (*L.STICKS[who], 0.0), L.STICKS["washer"], 3.0, m["gloss"], "rubber", n=24))
            flat += [self.rim(m, x, v, b["rim"], colours[who] + "rim") for x, v in b[who]]
            flat += [self.cap(m, x, v, b["cap"], colours[who]) for x, v in b[who][moving if who == players[0] else 0:]]
        flat += [self.rim(m, x, v, b["start_rim"], start + "rim") for x, v in b["start"]]
        flat += [self.cap(m, x, v, b["start_cap"], start) for x, v in b["start"][1:]]
        parts = [self.laid(part) for part in flat]
        for who in players[1:]:
            parts.append(self.laid(self.stick(m, colours[who]), *L.STICKS[who], -L.STICKS["pivot"]))
            parts[-1].name = "lever"                                           # the clip's own is the stick
        return parts

    def players(self, m, colour, start, names):
        """The parts the clip moves, each with the place it moves from: the 1P stick, his first buttons, called names, 1P START and the coin."""
        L = self.L
        turn = Matrix.Rotation(L.SLOPE, 4, "X")
        lever = self.stick(m, colour)
        lever.data.transform(turn)
        parts = {"stick": (lever, self.leant(*L.STICKS["p1"], -L.STICKS["pivot"]).translation)}
        for name, spot in [*zip(names, L.BUTTONS["p1"]), ("start", L.BUTTONS["start"][0])]:
            first = name == "start"
            button = self.cap(m, 0.0, 0.0, L.BUTTONS["start_cap" if first else "cap"], start if first else colour)
            button.data.transform(turn)
            parts[name] = (button, self.leant(*spot).translation)
        parts["coin"] = (self.coin(m), self.leant(*L.COIN["at"], -L.COIN["money"] / 2 - 3.0).translation)
        for name, (part, _) in parts.items():
            part.name = name
        return parts

    def poses(self, f, taps):
        """The clip at frame f: the coin, the stick, and each button {name: the frames it goes down}."""
        across, towards = self.L.stick(f)
        buttons = {name: Pose(**self.press(4.0 * pressed(f, [(k, k + 3) for k in at]))) for name, at in taps.items()}
        return dict(buttons, stick=Pose(roll=14.0 * across, pitch=11.0 * towards), coin=dropped(f, self.L.COIN_SHOWN, self.L.COIN_IN, 0.0, 74.0))

    # ---- The card ----------------------------------------------------------------------------------------------------------

    def card(self, name, label, turn, build, timeline):
        """Builds the card from Blender's own arguments: build(m) gives its solids, its lit parts and what makes the parts that move."""
        args = sys.argv[sys.argv.index("--") + 1:]
        images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
        yaw, pitch = (float(a) for a in args[2:4]) if len(args) > 3 else turn
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps = self.L.FPS
        printed, still = (bpy.data.images.load(os.path.join(images, f"{name}_{kind}.png")) for kind in ("print", "still"))
        m = {part: material(part, "#FFFFFF", r, still if part == "video" else printed) for part, r in ROUGHNESS.items()}
        m["rail"] = m["metal"]                                     # what the kit calls bare metal
        solids, lights, moving = build(m)
        shade(solids, solids + lights, reach=260.0, strength=0.55, rays=56, ground=0.0)
        for part in solids:                                        # what's lit from behind takes no shade
            shades = part.data.color_attributes.active_color
            for k in (k for poly in part.data.polygons if part.data.materials[poly.material_index] == m["lit"] for k in poly.loop_indices):
                shades.data[k].color = (1.0, 1.0, 1.0, 1.0)
        parts = moving(m)
        shade(lights + [part for part, _ in parts.values()], [], strength=0.0)
        whole = join(solids + lights, name)
        alight(whole, "lit", lean(self.L.MONITOR) + 12.0)
        finish(name, whole, parts, timeline, self.L.LENGTH, yaw, pitch, out, label, shaded=True)
