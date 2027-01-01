"""Renders the round on Model 3's screen: the made-up fighting game Steel Lotus, in 3D, for model3_screens.py to draw the bars over.

Rin, in green, fights Korvac, in his crimson coat and iron mask, on the stone lotus over the lake, as in the game's painting, whose mountains stand
behind them. Rin answers the card's 1P stick and buttons (model3_layout's LEANS, PULLS, PUNCHES, KICKS and GUARD): steps in, punches, kicks, hops
back, guards, ducks under a swing and sweeps, and ends the round with a flying kick. The fighters are smooth-shaded meshes of a few thousand
triangles, jointed, with coat, belt and hair that hang and swing, as the board drew its own in 1996 to 1998. It writes a frame for each of the clip's
frames of play (<frame>.png, 496 x 384) and marks.json (the bars, the hits and the clock) to a folder. Run it from the repo root:

    blender -b --factory-startup --python tools/console-models/model3_game.py -- artifacts/made-up-games artifacts/model3/play [first last]

Metres: x along the line the fighters fight on (Rin faces +x, Korvac -x), y away from the viewer, z up from the ring.
"""

import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model3_layout as L  # noqa: E402
from arcade_kit import phase, smooth  # noqa: E402
from arcade_kit_build import ball, flat, hide, loft, mesh, stage  # noqa: E402

# ---- The fighters' poses ---------------------------------------------------------------------------------------------------
# A pose is where the hips are (along and up, from the fighter's place), how the trunk turns and leans, in degrees (turn: the back shoulder comes
# forward; lean: towards the other fighter), and where the hands (from the chest) and feet (from the fighter's place) are: (along, aside, up). A
# foot's fourth number points its toes down. a is the arm and leg in front (the left), b the ones behind.

STANCE = dict(hips=(0.0, 0.86), turn=0.0, lean=6.0, head=0.0, ha=(0.42, 0.10, 0.10), hb=(0.24, -0.10, 0.02), fa=(0.30, 0.10, 0.0, 0), fb=(-0.34, -0.12, 0.0, 0))


def pose(**changes):
    return dict(STANCE, **changes)


RIN = dict(
    stance=STANCE,
    bob=pose(hips=(0.01, 0.83)),
    dash=pose(hips=(0.10, 0.82), lean=14.0, fa=(0.48, 0.10, 0.10, -10), fb=(-0.30, -0.12, 0.02, 30)),
    jab=pose(hips=(0.12, 0.83), turn=-26.0, lean=10.0, ha=(0.66, 0.0, 0.16), hb=(0.16, -0.12, 0.0), fa=(0.42, 0.10, 0.0, 0)),
    cross=pose(hips=(0.18, 0.82), turn=48.0, lean=12.0, ha=(0.10, 0.16, 0.02), hb=(0.68, 0.0, 0.16), fa=(0.44, 0.10, 0.0, 0), fb=(-0.34, -0.12, 0.02, 30)),
    chamber=pose(hips=(0.08, 0.92), turn=20.0, lean=-4.0, ha=(0.20, 0.20, 0.10), hb=(0.22, -0.06, 0.06), fa=(0.10, 0.06, 0.0, 0), fb=(0.26, -0.02, 0.62, 20)),
    roundhouse=pose(hips=(0.14, 0.95), turn=62.0, lean=-24.0, ha=(0.02, 0.30, 0.12), hb=(0.10, -0.26, -0.20), fa=(0.10, 0.06, 0.0, 0), fb=(0.94, 0.0, 1.30, 60)),
    mid=pose(hips=(0.14, 0.93), turn=50.0, lean=-16.0, ha=(0.10, 0.26, 0.08), hb=(0.10, -0.22, -0.10), fa=(0.12, 0.06, 0.0, 0), fb=(0.96, 0.0, 0.98, 50)),
    hop=pose(hips=(-0.08, 0.90), lean=-6.0, fa=(0.14, 0.10, 0.14, 20), fb=(-0.26, -0.12, 0.10, 20)),
    guard=pose(hips=(-0.06, 0.80), lean=-4.0, turn=10.0, ha=(0.26, 0.08, 0.26), hb=(0.24, -0.08, 0.20), fa=(0.28, 0.10, 0.0, 0), fb=(-0.40, -0.12, 0.0, 0)),
    jolt=pose(hips=(-0.14, 0.78), lean=-10.0, turn=14.0, ha=(0.20, 0.06, 0.28), hb=(0.18, -0.08, 0.22), fa=(0.24, 0.10, 0.0, 0), fb=(-0.44, -0.12, 0.0, 0)),
    duck=pose(hips=(-0.04, 0.44), lean=34.0, ha=(0.34, 0.10, 0.14), hb=(0.24, -0.08, 0.10), fa=(0.22, 0.12, 0.0, 0), fb=(-0.30, -0.12, 0.04, 35)),
    sweep=pose(hips=(0.06, 0.40), lean=4.0, turn=44.0, ha=(0.10, 0.24, -0.02), hb=(-0.30, -0.24, -0.34), fa=(0.02, 0.12, 0.0, 0), fb=(1.02, 0.0, 0.10, 30)),
    crouch=pose(hips=(0.06, 0.60), lean=26.0, ha=(0.10, 0.12, -0.20), hb=(-0.10, -0.14, -0.20)),
    leap=pose(hips=(0.10, 1.16), lean=4.0, turn=14.0, ha=(0.24, 0.20, 0.10), hb=(0.02, -0.24, 0.06), fa=(0.30, 0.08, 0.66, 20), fb=(-0.02, -0.10, 0.60, 50)),
    fly=pose(hips=(0.12, 1.20), lean=-30.0, turn=40.0, ha=(0.06, 0.28, 0.10), hb=(-0.16, -0.24, 0.02), fa=(0.34, 0.08, 0.84, 50), fb=(1.02, 0.0, 1.36, 62)),
    land=pose(hips=(0.06, 0.62), lean=22.0, ha=(0.36, 0.16, -0.06), hb=(0.06, -0.20, -0.06)),
    win=pose(hips=(0.0, 0.93), lean=-3.0, turn=-10.0, head=-4.0, ha=(0.02, 0.20, -0.34), hb=(0.12, -0.12, 0.62), fa=(0.12, 0.10, 0.0, 0), fb=(-0.12, -0.10, 0.0, 0)),
)
KORVAC = dict(
    stance=STANCE,
    bob=pose(hips=(0.0, 0.83), lean=8.0),
    flinch=pose(hips=(-0.10, 0.84), lean=-10.0, turn=-16.0, head=-16.0, ha=(0.30, 0.16, -0.10), hb=(0.10, -0.18, -0.10)),
    fold=pose(hips=(-0.16, 0.80), lean=34.0, head=16.0, ha=(0.24, 0.10, -0.26), hb=(0.20, -0.08, -0.24)),
    wind=pose(hips=(-0.06, 0.84), lean=-4.0, turn=-34.0, ha=(0.34, 0.06, 0.12), hb=(-0.22, -0.28, 0.16)),
    swing=pose(hips=(0.16, 0.80), lean=18.0, turn=52.0, ha=(0.06, 0.20, -0.04), hb=(0.68, 0.06, 0.08), fa=(0.46, 0.10, 0.0, 0), fb=(-0.36, -0.12, 0.02, 30)),
    hook=pose(hips=(0.14, 0.82), lean=20.0, turn=70.0, ha=(0.06, 0.24, -0.06), hb=(0.52, 0.40, 0.14), fa=(0.44, 0.10, 0.0, 0), fb=(-0.36, -0.12, 0.02, 30)),
    trip=pose(hips=(0.10, 0.74), lean=30.0, head=10.0, ha=(0.40, 0.24, -0.14), hb=(0.24, -0.30, -0.06), fa=(-0.20, 0.10, 0.12, 30), fb=(-0.30, -0.12, 0.0, 0)),
    reel=pose(hips=(-0.20, 0.84), lean=-26.0, turn=30.0, head=-26.0, ha=(0.20, 0.34, 0.06), hb=(0.02, -0.40, 0.10), fa=(0.20, 0.10, 0.06, -20), fb=(-0.44, -0.12, 0.0, 0)),
    thrown=pose(hips=(-0.30, 1.00), lean=-62.0, turn=10.0, head=-20.0, ha=(0.34, 0.30, 0.20), hb=(0.24, -0.34, 0.22), fa=(0.52, 0.12, 0.86, -10), fb=(0.36, -0.14, 0.62, 0)),
    down=pose(hips=(-0.30, 0.16), lean=-88.0, turn=0.0, head=-4.0, ha=(0.06, 0.52, 0.06), hb=(0.10, -0.50, -0.02), fa=(0.56, 0.16, 0.05, -60), fb=(0.50, -0.20, 0.04, -60)),
)
# When each strikes which pose: (frame, pose, how far along the ring the fighter is); a punch or a kick lands four frames after its button goes down
RIN_ACTS = [(78, "stance", -0.95), (96, "bob", -0.95), (112, "stance", -0.95), (117, "dash", -0.72), (123, "dash", -0.40), (128, "stance", -0.34), (134, "jab", -0.34), (137, "stance", -0.34),
            (142, "cross", -0.32), (146, "chamber", -0.30), (152, "mid", -0.30), (157, "stance", -0.34), (161, "hop", -0.66), (166, "stance", -0.86), (170, "guard", -0.86), (174, "guard", -0.86),
            (177, "jolt", -0.98), (183, "stance", -0.94), (189, "duck", -0.72), (195, "duck", -0.56), (200, "sweep", -0.52), (204, "duck", -0.52), (207, "dash", -0.40), (214, "stance", -0.16),
            (217, "stance", -0.10), (222, "jab", -0.08), (225, "stance", -0.06), (230, "cross", -0.02), (234, "chamber", 0.02), (240, "roundhouse", 0.02), (247, "stance", 0.0), (252, "crouch", 0.0),
            (257, "leap", 0.22), (262, "leap", 0.40), (266, "fly", 0.58), (271, "fly", 0.84), (277, "land", 0.98), (286, "stance", 0.98), (300, "stance", 0.98), (310, "win", 0.98), (336, "win", 0.98)]
KORVAC_ACTS = [(78, "stance", 0.95), (92, "bob", 0.95), (108, "stance", 0.95), (124, "stance", 0.72), (133, "stance", 0.72), (136, "flinch", 0.80), (140, "stance", 0.80), (143, "flinch", 0.90),
               (149, "stance", 0.90), (153, "fold", 1.04), (160, "fold", 1.10), (167, "wind", 0.92), (172, "wind", 0.52), (176, "swing", 0.28), (180, "swing", 0.30), (184, "wind", 0.42),
               (190, "hook", 0.44), (196, "hook", 0.50), (201, "trip", 0.62), (208, "flinch", 0.84), (218, "stance", 0.92), (221, "stance", 0.94), (223, "flinch", 1.02), (228, "stance", 1.04),
               (231, "fold", 1.06), (237, "fold", 1.05), (241, "reel", 1.12), (250, "reel", 1.42), (258, "stance", 1.52), (268, "stance", 1.56), (271, "reel", 1.72), (275, "thrown", 2.00),
               (284, "down", 2.36), (290, "down", 2.44), (340, "down", 2.44)]
HITS = [(134, 0.07), (142, 0.09), (152, 0.14), (200, 0.10), (222, 0.07), (230, 0.09), (240, 0.18), (270, 0.26)]      # when Rin's blows land, and what each takes
COMBOS = [(134, 142, 152), (222, 230, 240, 270)]
BLOCK = 176                                    # his lands on her guard


def acted(acts, poses, f):
    """The pose at frame f, eased from one act to the next, and where the fighter is along the ring."""
    for (f0, a, x0), (f1, b, x1) in zip(acts, acts[1:]):
        if f < f1:
            t = smooth(phase(f, f0, f1))
            a, b = poses[a], poses[b]
            return {k: (tuple(p + (q - p) * t for p, q in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * t) for k in a}, x0 + (x1 - x0) * t
    return poses[acts[-1][1]], acts[-1][2]


# ---- Their bodies ----------------------------------------------------------------------------------------------------------

def oval(z, wide, deep, n=12, at=(0.0, 0.0)):
    return [(at[0] + deep * math.cos(2 * math.pi * k / n), at[1] + wide * math.sin(2 * math.pi * k / n), z) for k in range(n)]


def smoothly(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def limb(name, rings, mat):
    """A part of a limb along +z from its joint: rings of (how far along, half width) or (.., half width, half depth)."""
    return smoothly(mesh(name, *loft([oval(r[0], r[1], r[-1], 10) for r in rings]), [mat]))


def along(obj, a, b, pole):
    """Lays a part's +z from a to b, its +x towards pole."""
    z = (b - a).normalized()
    y = z.cross(pole)
    y = y.normalized() if y.length > 1e-6 else Vector((0, 1, 0))
    obj.matrix_world = Matrix.Translation(a) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()


def reach(a, b, upper, lower, pole):
    """Two bones from a towards b: where the joint between them is, and where the second ends."""
    d = b - a
    far = min(max(d.length, abs(upper - lower) + 0.02), (upper + lower) * 0.998)
    d = d.normalized()
    side = (pole - d * pole.dot(d)).normalized()
    c = (upper ** 2 + far ** 2 - lower ** 2) / (2 * upper * far)
    return a + d * (upper * c) + side * (upper * math.sqrt(max(0.0, 1 - c * c))), a + d * far


class Cloth:
    """Strips that hang from points on a body and swing: each a chain of weights, drawn towards how it hangs at rest and pushed off the legs and
    the floor."""

    def __init__(self, lengths, stiff, drag):
        self.lengths, self.stiff, self.drag, self.now, self.was = lengths, stiff, drag, None, None

    def step(self, roots, outward, balls):
        rest = [[root + (Vector((0, 0, -0.95)) + out * 0.30) * sum(self.lengths[:k]) for k in range(len(self.lengths) + 1)] for root, out in zip(roots, outward)]
        if self.now is None:
            self.now = [[p.copy() for p in chain] for chain in rest]
            self.was = [[p.copy() for p in chain] for chain in rest]
        for _ in range(4):
            for chain, old, aim in zip(self.now, self.was, rest):
                chain[0] = aim[0].copy()
                for k in range(1, len(chain)):
                    speed = (chain[k] - old[k]) * self.drag
                    old[k] = chain[k].copy()
                    chain[k] += speed + (aim[k] - chain[k]) * self.stiff + Vector((0, 0, -0.0012))
                for k in range(1, len(chain)):
                    for at, size in balls:
                        away = chain[k] - at
                        if away.length < size:
                            chain[k] = at + away.normalized() * size
                    chain[k] = chain[k - 1] + (chain[k] - chain[k - 1]).normalized() * self.lengths[k - 1]
                    chain[k].z = max(0.015, chain[k].z)
        return [[p.copy() for p in chain] for chain in self.now]


class Fighter:
    """One fighter: the parts of the body, laid along the bones at each frame, and what hangs from it."""

    def __init__(self, face, size, broad, build):
        self.face, self.size, self.broad = face, size, broad
        self.parts = {}
        build(self)

    def add(self, name, obj):
        self.parts[name] = obj
        return obj

    def pose(self, p, x):
        """The bones of a pose: the named points, in the ring's metres."""
        s, side = self.size, self.face

        def at(v, base=Vector((0, 0, 0))):                          # along the way the fighter faces, and aside towards the viewer
            return base + Vector((side * v[0], -v[1], v[2])) * s
        place = Vector((x, 0, 0))
        hips = place + at((p["hips"][0], 0, p["hips"][1]))
        turn, lean = math.radians(p["turn"]), math.radians(p["lean"])
        up = at((math.sin(lean), 0, math.cos(lean))).normalized()
        front = at((math.cos(lean), 0, -math.sin(lean))).normalized()
        aside = at((0, 1, 0)).normalized()
        ahead = front * math.cos(turn) + aside * math.sin(turn) * 1.0
        across = aside * math.cos(turn) - front * math.sin(turn)
        half = front * math.cos(turn * 0.4) + aside * math.sin(turn * 0.4)
        chest = hips + up * 0.30 * s
        neck = hips + up * 0.52 * s
        b = dict(hips=hips, chest=chest, neck=neck, up=up, ahead=ahead, across=across, half=half)
        nod = math.radians(p["head"]) + lean * 0.45
        b["look"] = at((math.cos(nod), 0, -math.sin(nod))).normalized()
        b["crown"] = at((math.sin(nod), 0, math.cos(nod))).normalized()
        b["head"] = neck + up * 0.045 * s + b["crown"] * 0.10 * s
        for k, sign in (("a", 1), ("b", -1)):
            shoulder = hips + up * 0.47 * s + across * sign * 0.165 * self.broad * s
            hand = at(p["h" + k], chest + up * 0.05 * s)
            elbow, hand = reach(shoulder, hand, 0.27 * s, 0.25 * s, Vector((0, 0, -1)) - ahead * 0.35 + across * sign * 0.55)
            hip = hips + aside * sign * 0.085 * self.broad * s - up * 0.02 * s
            foot = p["f" + k]
            ankle = place + at((foot[0], foot[1], foot[2] + 0.075))
            knee, ankle = reach(hip, ankle, 0.42 * s, 0.41 * s, front + aside * sign * 0.22 + Vector((0, 0, 0.3)))
            tip = math.radians(foot[3])
            b.update({"shoulder" + k: shoulder, "elbow" + k: elbow, "hand" + k: hand, "hip" + k: hip, "knee" + k: knee, "ankle" + k: ankle,
                      "toe" + k: at((math.cos(tip), 0.12 * sign, -math.sin(tip))).normalized()})
        return b

    def lay(self, b):
        """Puts the parts on the bones."""
        q = self.parts
        along(q["pelvis"], b["hips"], b["hips"] + b["up"], b["half"])
        along(q["trunk"], b["hips"], b["hips"] + b["up"], b["ahead"])
        along(q["head"], b["head"], b["head"] + b["crown"], b["look"])
        for k in "ab":
            bend = b["hand" + k] - b["shoulder" + k]
            along(q["upper" + k], b["shoulder" + k], b["elbow" + k], bend)
            along(q["fore" + k], b["elbow" + k], b["hand" + k], b["up"])
            along(q["thigh" + k], b["hip" + k], b["knee" + k], b["ahead"])
            along(q["shin" + k], b["knee" + k], b["ankle" + k], b["ahead"])
            along(q["foot" + k], b["ankle" + k], b["ankle" + k] + b["toe" + k], Vector((0, 0, 1)))


def mottled(name, colour, other, scale=9.0, place="Object"):
    """A material in two tones, blotched like a small texture; place is what the blotches keep to, UV for a part that bends."""
    m = flat(name, colour)
    t = m.node_tree
    noise, ramp, where = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeValToRGB"), t.nodes.new("ShaderNodeTexCoord")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4.0
    for stop, c, at in zip(ramp.color_ramp.elements, (other, colour), (0.38, 0.62)):
        stop.color, stop.position = (*c, 1.0), at
    t.links.new(where.outputs[place], noise.inputs["Vector"])
    t.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    t.links.new(ramp.outputs["Color"], t.nodes["Principled BSDF"].inputs["Base Color"])
    t.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.75
    return m


def rings(name, rows, mat, n=12):
    """A closed shape through ovals: (height, half width, half depth, forward) each."""
    return smoothly(mesh(name, *loft([oval(z, wide, deep, n, (fore, 0.0)) for z, wide, deep, fore in rows]), [mat]))


def block(name, x, y, z, mat):
    """A box between pairs of x, y and z."""
    verts = [(a, b, c) for c in z for b in y for a in x]
    return mesh(name, verts, [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]], [mat])


def merged(name, pieces, size):
    """Pieces made into one part, in the fighter's size."""
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in pieces:
        o.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    whole = bpy.context.object
    whole.name = name
    whole.data.transform(whole.matrix_world)
    whole.matrix_world = Matrix.Identity(4)
    whole.data.transform(Matrix.Scale(size, 4))
    return whole


def knob(at, r, mat, n=2):
    b = ball("knob", mat, n)
    b.data.transform(Matrix.Translation(at) @ Matrix.Diagonal((*r, 1.0)))
    return b


def foot_of(leather, wide=1.0, sole=None):
    rows = [(-0.070, 0.030, 0.030, -0.040), (-0.045, 0.040, 0.048, -0.022), (0.02, 0.042, 0.050, -0.020), (0.09, 0.048, 0.030, -0.042), (0.15, 0.044, 0.018, -0.054), (0.175, 0.024, 0.010, -0.060)]
    return rings("foot", [(z, w * wide, d, f) for z, w, d, f in rows], sole or leather, 10)


def build_rin(who):
    skin, green, dark = mottled("skin", (0.72, 0.40, 0.24), (0.62, 0.32, 0.18), 5), mottled("jacket", (0.12, 0.235, 0.032), (0.07, 0.15, 0.02), 11), mottled("leggings", (0.055, 0.035, 0.028), (0.03, 0.02, 0.018), 12)
    black, hair, red, white = flat("wraps", (0.02, 0.02, 0.022)), flat("hair", (0.012, 0.012, 0.016)), flat("tie", (0.5, 0.06, 0.04)), flat("eye", (0.75, 0.75, 0.75))
    who.materials = dict(hair=hair, black=black)
    s = who.size
    skirt = smoothly(mesh("skirt", *loft([oval(0.07, 0.122, 0.095, 14), oval(-0.05, 0.168, 0.140, 14), oval(-0.17, 0.205, 0.180, 14)]), [green]))
    belt = rings("belt", [(0.055, 0.126, 0.099, 0), (0.060, 0.130, 0.103, 0), (0.100, 0.128, 0.101, 0), (0.105, 0.124, 0.097, 0)], black, 14)
    who.add("pelvis", merged("rin_pelvis", [rings("hips", [(-0.14, 0.13, 0.10, 0), (-0.05, 0.155, 0.115, 0), (0.06, 0.12, 0.09, 0)], dark), skirt, belt, knob((0.105, 0.0, 0.08), (0.02, 0.03, 0.028), black, 1)], s))
    chest = rings("chest", [(0.05, 0.120, 0.092, 0), (0.15, 0.122, 0.095, 0), (0.27, 0.142, 0.118, 0.012), (0.36, 0.156, 0.118, 0.010), (0.44, 0.150, 0.092, 0), (0.50, 0.085, 0.066, 0)], green, 14)
    vee = mesh("vee", [(0.136, 0.0, 0.25), (0.098, 0.066, 0.47), (0.098, -0.066, 0.47), (0.070, 0.0, 0.52)], [[0, 2, 1], [1, 2, 3]], [skin])
    lapels = [mesh("lapel", [(0.142, 0.0, 0.24), (0.104, k * 0.064, 0.475), (0.092, k * 0.094, 0.470), (0.134, k * 0.030, 0.23)], [[0, 1, 2, 3], [3, 2, 1, 0]], [mottled("collar", (0.10, 0.22, 0.03), (0.06, 0.14, 0.015))]) for k in (-1, 1)]
    who.add("trunk", merged("rin_trunk", [chest, vee, *lapels, rings("neck", [(0.46, 0.047, 0.047, 0), (0.60, 0.040, 0.042, 0.012)], skin)], s))
    for k in "ab":
        who.add("upper" + k, merged("rin_upper", [knob((0, 0, 0.0), (0.066, 0.066, 0.062), green), limb("arm", [(0.0, 0.046), (0.09, 0.048), (0.20, 0.038), (0.275, 0.035)], skin)], s))
        fist = knob((0.0, 0.0, 0.29), (0.040, 0.034, 0.046), skin)
        who.add("fore" + k, merged("rin_fore", [knob((0, 0, 0), (0.036,) * 3, skin), limb("arm", [(0.0, 0.036), (0.07, 0.041), (0.17, 0.031), (0.25, 0.026)], skin),
                                                 limb("wrap", [(0.155, 0.033), (0.16, 0.036), (0.245, 0.033), (0.25, 0.028)], black), fist], s))
        who.add("thigh" + k, merged("rin_thigh", [knob((0, 0, 0), (0.088, 0.084, 0.088), dark), limb("leg", [(-0.02, 0.086), (0.10, 0.086), (0.26, 0.066), (0.42, 0.053)], dark)], s))
        who.add("shin" + k, merged("rin_shin", [knob((0, 0, 0), (0.054,) * 3, dark), limb("leg", [(0.0, 0.052), (0.10, 0.057), (0.22, 0.046), (0.30, 0.040), (0.302, 0.030)], dark),
                                                 limb("ankle", [(0.28, 0.034), (0.36, 0.030), (0.42, 0.034)], skin)], s))
        who.add("foot" + k, merged("rin_foot", [foot_of(skin)], s))
    face = rings("face", [(-0.125, 0.018, 0.020, 0.044), (-0.110, 0.034, 0.038, 0.036), (-0.075, 0.054, 0.064, 0.020), (-0.02, 0.068, 0.082, 0.008), (0.04, 0.072, 0.086, 0.004), (0.09, 0.060, 0.070, 0.0), (0.115, 0.03, 0.035, 0.0)], skin, 16)
    cap = rings("cap", [(-0.085, 0.040, 0.030, -0.052), (-0.04, 0.072, 0.066, -0.028), (0.03, 0.080, 0.084, -0.016), (0.075, 0.076, 0.088, -0.004), (0.110, 0.056, 0.066, -0.004), (0.130, 0.022, 0.028, -0.004)], hair, 16)
    marks = [block("eye", (0.070, 0.0865), sorted((k * 0.018, k * 0.046)), (-0.016, 0.000), white) for k in (-1, 1)] + [block("iris", (0.070, 0.0885), sorted((k * 0.024, k * 0.038)), (-0.016, 0.000), hair) for k in (-1, 1)]
    marks += [block("brow", (0.070, 0.0900), sorted((k * 0.014, k * 0.052)), (0.008, 0.015), hair) for k in (-1, 1)] + [block("mouth", (0.060, 0.0850), (-0.018, 0.018), (-0.073, -0.067), red)]
    nose = mesh("nose", [(0.084, 0.0, 0.0), (0.104, 0.0, -0.040), (0.082, 0.014, -0.044), (0.082, -0.014, -0.044)], [[0, 1, 2], [0, 3, 1], [1, 3, 2]], [skin])
    fringe = [mesh("fringe", [(0.070, k * 0.066, 0.075), (0.092, k * 0.004, 0.085), (0.094, k * 0.034, 0.020), (0.078, k * 0.070, -0.02)], [[0, 1, 2, 3], [3, 2, 1, 0]], [hair]) for k in (-1, 1)]
    who.add("head", merged("rin_head", [face, cap, nose, *marks, *fringe, knob((-0.085, 0, 0.088), (0.026, 0.026, 0.026), red, 1), *[knob((-0.004, k * 0.074, -0.018), (0.014, 0.008, 0.022), skin, 1) for k in (-1, 1)]], s))


def build_korvac(who):
    crimson, trim = mottled("coat", (0.25, 0.012, 0.018), (0.16, 0.007, 0.012), 6), mottled("trim", (0.16, 0.085, 0.035), (0.09, 0.045, 0.02), 14)
    cloth, leather = mottled("trousers", (0.045, 0.043, 0.050), (0.022, 0.021, 0.026), 9), mottled("leather", (0.13, 0.085, 0.055), (0.07, 0.045, 0.03), 12)
    glove, iron = mottled("gloves", (0.04, 0.042, 0.05), (0.02, 0.02, 0.025), 14), mottled("iron", (0.50, 0.50, 0.54), (0.24, 0.24, 0.27), 16)
    skin, hair, slit = mottled("korvac_skin", (0.50, 0.27, 0.17), (0.40, 0.20, 0.12), 6), flat("korvac_hair", (0.016, 0.013, 0.012)), flat("slit", (0.01, 0.01, 0.012))
    iron.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.4
    who.materials = dict(crimson=mottled("skirts", (0.25, 0.012, 0.018), (0.16, 0.007, 0.012), 6, "UV"), trim=trim)
    s = who.size
    belt = rings("belt", [(0.045, 0.178, 0.134, 0), (0.050, 0.184, 0.140, 0), (0.108, 0.184, 0.140, 0), (0.113, 0.178, 0.134, 0)], leather, 16)
    who.add("pelvis", merged("korvac_pelvis", [rings("hips", [(-0.15, 0.15, 0.12, 0), (-0.04, 0.178, 0.13, 0), (0.08, 0.165, 0.122, 0)], cloth, 14), belt, block("buckle", (0.13, 0.152), (-0.036, 0.036), (0.044, 0.114), iron),
                                                block("inner", (0.14, 0.156), (-0.018, 0.018), (0.062, 0.096), slit)], s))
    chest = rings("chest", [(0.05, 0.168, 0.126, 0), (0.15, 0.180, 0.132, 0), (0.28, 0.222, 0.158, 0.012), (0.37, 0.240, 0.160, 0.010), (0.45, 0.215, 0.130, 0), (0.51, 0.105, 0.085, 0)], crimson, 18)
    placket = [block("placket", (0.10, x), (-0.030, 0.030), (z0, z1), cloth) for x, z0, z1 in ((0.138, 0.11, 0.20), (0.158, 0.20, 0.30), (0.174, 0.30, 0.40), (0.150, 0.40, 0.46))]
    edges = [mesh("edge", [(0.136, k * 0.030, 0.10), (0.176, k * 0.030, 0.30), (0.172, k * 0.030, 0.40), (0.128, k * 0.060, 0.49), (0.126, k * 0.084, 0.49), (0.170, k * 0.056, 0.40), (0.172, k * 0.054, 0.30), (0.134, k * 0.054, 0.10)],
                  [[0, 1, 6, 7], [7, 6, 1, 0], [1, 2, 5, 6], [6, 5, 2, 1], [2, 3, 4, 5], [5, 4, 3, 2]], [trim]) for k in (-1, 1)]
    n = 14
    around = [math.radians(38 + 284 * k / n) for k in range(n + 1)]
    tall = [(0.095 * math.cos(a), 0.110 * math.sin(a), 0.475) for a in around] + [(0.118 * math.cos(a) - 0.006, 0.132 * math.sin(a), 0.60 + 0.02 * math.cos(a)) for a in around]
    collar = smoothly(mesh("collar", tall, [q for k in range(n) for q in ([k, k + 1, n + 2 + k, n + 1 + k], [n + 1 + k, n + 2 + k, k + 1, k])], [crimson]))
    who.add("trunk", merged("korvac_trunk", [chest, collar, *placket, *edges, rings("neck", [(0.46, 0.068, 0.068, 0), (0.60, 0.058, 0.060, 0.012)], skin)], s))
    for k in "ab":
        who.add("upper" + k, merged("korvac_upper", [knob((0, 0, 0.01), (0.108, 0.100, 0.100), crimson), limb("arm", [(0.0, 0.092), (0.10, 0.084), (0.22, 0.066), (0.28, 0.062)], crimson)], s))
        who.add("fore" + k, merged("korvac_fore", [knob((0, 0, 0), (0.064,) * 3, crimson), limb("arm", [(0.0, 0.062), (0.06, 0.066), (0.10, 0.060)], crimson),
                                                    limb("bracer", [(0.07, 0.066), (0.075, 0.074), (0.22, 0.056), (0.225, 0.048)], leather), limb("plate", [(0.10, 0.074), (0.105, 0.077), (0.19, 0.064), (0.195, 0.060)], iron),
                                                    knob((0.0, 0.0, 0.285), (0.062, 0.054, 0.066), glove)], s))
        who.add("thigh" + k, merged("korvac_thigh", [knob((0, 0, 0), (0.112, 0.105, 0.11), cloth), limb("leg", [(-0.02, 0.108), (0.10, 0.108), (0.28, 0.084), (0.42, 0.068)], cloth)], s))
        straps = [limb("strap", [(z, 0.070), (z + 0.004, 0.078), (z + 0.040, 0.076), (z + 0.044, 0.068)], leather) for z in (0.10, 0.19, 0.28)]
        who.add("shin" + k, merged("korvac_shin", [knob((0, 0, 0), (0.072, 0.070, 0.070), glove), limb("boot", [(0.0, 0.066), (0.10, 0.074), (0.24, 0.064), (0.42, 0.060)], glove), *straps], s))
        who.add("foot" + k, merged("korvac_foot", [foot_of(glove, 1.3), limb("strap", [(0.02, 0.066), (0.025, 0.070), (0.055, 0.064), (0.06, 0.060)], leather)], s))
    face = rings("face", [(-0.125, 0.030, 0.030, 0.036), (-0.105, 0.048, 0.050, 0.028), (-0.065, 0.062, 0.074, 0.014), (0.0, 0.070, 0.084, 0.006), (0.05, 0.072, 0.086, 0.002), (0.10, 0.056, 0.066, 0.0), (0.12, 0.03, 0.035, 0.0)], skin, 16)
    cap = rings("cap", [(-0.10, 0.040, 0.026, -0.055), (-0.05, 0.072, 0.060, -0.034), (0.02, 0.078, 0.082, -0.016), (0.07, 0.079, 0.090, -0.003), (0.110, 0.062, 0.070, -0.002), (0.135, 0.026, 0.030, -0.002)], hair, 16)
    rows = [(-0.128, 0.036, 0.044, 0.034), (-0.10, 0.056, 0.064, 0.026), (-0.06, 0.070, 0.086, 0.014), (-0.02, 0.076, 0.093, 0.008), (0.03, 0.077, 0.094, 0.006), (0.075, 0.072, 0.088, 0.004)]
    angles = [math.radians(-84 + 14 * k) for k in range(13)]
    verts = [(f + d * math.cos(a), w * math.sin(a), z) for z, w, d, f in rows for a in angles]
    mask = smoothly(mesh("mask", verts, [[r * 13 + k, r * 13 + k + 1, (r + 1) * 13 + k + 1, (r + 1) * 13 + k] for r in range(5) for k in range(12)], [iron]))
    marks = [block("slit", (0.070, 0.1005), sorted((k * 0.014, k * 0.050)), (-0.010, 0.006), slit) for k in (-1, 1)] + [block("ridge", (0.080, 0.112), (-0.008, 0.008), (-0.05, 0.06), iron)]
    marks += [block("grate", (0.060, 0.0965), (y - 0.003, y + 0.003), (-0.100, -0.066), slit) for y in (-0.024, -0.008, 0.008, 0.024)]
    who.add("head", merged("korvac_head", [face, cap, mask, *marks, *[knob((-0.006, k * 0.076, -0.016), (0.016, 0.010, 0.024), skin, 1) for k in (-1, 1)]], s))


# ---- What hangs: the coat, the belt's ends and the ponytail -----------------------------------------------------------------

class Coat:
    """The skirts of Korvac's coat: strips hanging from his belt, open in front, joined into a sheet with a trimmed hem and edges."""

    COUNT = 15

    def __init__(self, who):
        self.who = who
        self.cloth = Cloth([k * who.size for k in (0.15, 0.16, 0.17, 0.17, 0.035)], 0.045, 0.90)
        faces, mats, n = [], [], 6
        for a in range(self.COUNT - 1):
            for k in range(n - 1):
                q = [a * n + k, a * n + k + 1, (a + 1) * n + k + 1, (a + 1) * n + k]
                faces.append(q)
                mats.append(int(k == n - 2))
        self.obj = smoothly(mesh("skirts", [(0, 0, 0)] * (self.COUNT * n), faces, [who.materials["crimson"], who.materials["trim"]], mats))
        uv = self.obj.data.uv_layers.new(name="UVMap")
        for loop, place in zip(self.obj.data.loops, uv.data):
            place.uv = (loop.vertex_index // n * 0.11, loop.vertex_index % n * 0.17)
        solid = self.obj.modifiers.new("thick", "SOLIDIFY")
        solid.thickness, solid.offset = 0.004, 0.0

    def step(self, b):
        s = self.who.size
        roots, outward = [], []
        for k in range(self.COUNT):
            a = math.radians(24 + 312 * k / (self.COUNT - 1))
            out = b["half"] * math.cos(a) + b["up"].cross(b["half"]) * math.sin(a)
            roots.append(b["hips"] + b["up"] * 0.05 * s + (b["half"] * 0.140 * math.cos(a) + b["up"].cross(b["half"]) * 0.184 * math.sin(a)) * s)
            outward.append(out)
        balls = [(b["hip" + k].lerp(b["knee" + k], t), r * s) for k in "ab" for t, r in ((0.2, 0.125), (0.5, 0.118), (0.8, 0.105), (1.0, 0.095))]
        balls += [(b["knee" + k].lerp(b["ankle" + k], t), 0.095 * s) for k in "ab" for t in (0.3, 0.6)]
        return [p for chain in self.cloth.step(roots, outward, balls) for p in chain]


class Tail:
    """Something thin that hangs from a point and tapers: the ponytail, a belt's end."""

    def __init__(self, mat, widths, lengths, flatness=0.7):
        self.widths, self.flatness, self.cloth = widths, flatness, Cloth(lengths, 0.012, 0.95)
        n = len(widths)
        self.obj = smoothly(mesh("tail", [(0, 0, 0)] * (6 * n), loft([[(0, 0, 0)] * 6] * n)[1], [mat]))

    def step(self, root, out, balls):
        chain = self.cloth.step([root], [out], balls)[0]
        verts = []
        for k, (p, w) in enumerate(zip(chain, self.widths)):
            d = (chain[min(k + 1, len(chain) - 1)] - chain[max(k - 1, 0)]).normalized()
            side = d.cross(Vector((0, 1, 0)))
            side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
            over = d.cross(side)
            verts += [p + side * (w * math.cos(math.pi * j / 3)) + over * (w * self.flatness * math.sin(math.pi * j / 3)) for j in range(6)]
        return verts


def shaped(obj, verts):
    obj.data.vertices.foreach_set("co", [c for v in verts for c in v])
    obj.data.update()


# ---- The ring, the lake and the mountains ----------------------------------------------------------------------------------

def lotus():
    """The stone ring: slabs in circles, a kerb, and the lotus's petals standing round it."""
    rng = random.Random(4)
    tones = [mottled(f"stone{k}", (c, c * 0.95, c * 0.84), (c * 0.60, c * 0.58, c * 0.46), 2.6) for k, c in enumerate((0.30, 0.25, 0.34, 0.21))]
    gap = flat("gap", (0.05, 0.05, 0.045))
    mesh("ground", [(4.0 * math.cos(math.pi * k / 24), 4.0 * math.sin(math.pi * k / 24), -0.012) for k in range(48)], [list(range(48))], [gap])
    for (r0, r1), count in zip(((0.0, 0.62), (0.62, 1.35), (1.35, 2.15), (2.15, 2.95), (2.95, 3.72)), (1, 7, 11, 15, 19)):
        for k in range(count):
            a0, a1 = 2 * math.pi * k / count + 0.014 / max(r0, 0.3), 2 * math.pi * (k + 1) / count - 0.014 / max(r0, 0.3)
            steps = [a0 + (a1 - a0) * j / (24 if count == 1 else 5) for j in range((24 if count == 1 else 5) + 1)]
            points = [((r1 - 0.014) * math.cos(a), (r1 - 0.014) * math.sin(a), 0.0) for a in steps]
            points += [((r0 + 0.014) * math.cos(a), (r0 + 0.014) * math.sin(a), 0.0) for a in reversed(steps)] if count > 1 else []
            slab = mesh("slab", points, [list(range(len(points)))], [rng.choice(tones)])
            slab.data.transform(Matrix.Translation((0, 0, rng.uniform(-0.004, 0.004))))
    kerb = loft([[(r * math.cos(math.pi * k / 24), r * math.sin(math.pi * k / 24), z) for k in range(48)] for r, z in ((3.74, -0.3), (3.74, 0.07), (4.12, 0.09), (4.2, -0.5))])
    mesh("kerb", kerb[0], kerb[1][:-2], [tones[1]])
    outline = [(-0.62, 0.0), (-0.66, 0.22), (-0.50, 0.52), (-0.20, 0.72), (0.0, 0.80), (0.20, 0.72), (0.50, 0.52), (0.66, 0.22), (0.62, 0.0)]
    for k in range(18):
        a = 2 * math.pi * (k + 0.5) / 18
        rows = [[(x, d + 0.10 * (x / 0.6) ** 2 * -1 + 0.30 * z, z) for x, z in outline] for d in (0.0, 0.13)]
        petal = mesh("petal", *loft(rows), [tones[k % 2]])
        petal.data.transform(Matrix.Rotation(a - math.pi / 2, 4, "Z") @ Matrix.Translation((0, 4.06, 0.03)))


def scenery(made_up):
    """The painting's own sky, mountains and lake, pieced together from what stands clear of its two fighters, on a curved screen far behind."""
    import numpy as np
    img = bpy.data.images.load(os.path.join(made_up, "paintings", "steel-lotus", "screen-arcade3d.png"))
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[::-1][:round(h * 425 / 800)]
    k = w / 1200
    left, middle, right = (px[:, round(a * k):round(b * k)].copy() for a, b in ((0, 322), (470, 628), (938, 1200)))
    top, foot = round(232 * k), round(300 * k)                          # the arm across the middle piece: what's over and under it, drawn together
    t = np.linspace(0, 1, foot - top)[:, None, None]
    middle[top:foot] = middle[2 * top - foot:top][::-1] * (1 - t) + middle[foot:2 * foot - top][::-1] * t
    level = np.linspace(1, 0, round(150 * k))[:, None, None]                # every piece's sky brought to one blue, so that the seams don't show
    blue = np.mean([piece[:round(60 * k)].mean((0, 1)) for piece in (left, middle, right)], 0)
    for piece in (left, middle, right):
        piece[:len(level)] += (blue - piece[:round(60 * k)].mean((0, 1))) * level
    whole, over = None, round(34 * k)
    fade = np.linspace(0, 1, over)[None, :, None]
    turned_left, turned_middle, turned_right = (piece[:, ::-1] for piece in (left, middle, right))
    for piece in (right, turned_left, turned_middle, turned_right, left, middle, right, turned_left, turned_middle, turned_right):
        if whole is None:
            whole = piece
            continue
        seam = whole[:, -over:] * (1 - fade) + piece[:, :over] * fade
        whole = np.concatenate([whole[:, :-over], seam, piece[:, over:]], 1)
    drop = np.linspace(0, 1, round(60 * k))[:, None, None]                  # plainer towards the top, where it goes on as plain sky
    whole[:len(drop)] = whole[:len(drop)] * drop + blue * (1 - drop)
    whole = np.concatenate([np.broadcast_to(blue, (round(110 * k), whole.shape[1], 4)), whole], 0)
    whole[..., :3] = whole[..., :3] * 0.88 + np.array((0.70, 0.78, 0.90)) * 0.12        # a little haze, so that the fighters stand out
    high, wide = whole.shape[:2]
    made = bpy.data.images.new("scenery", wide, high)
    made.pixels.foreach_set(whole[::-1].astype(np.float32).ravel())
    made.pack()
    m = bpy.data.materials.new("scenery")
    m.use_nodes = True
    nt = m.node_tree
    tex, glow = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeEmission")
    tex.image = made
    nt.links.new(tex.outputs["Color"], glow.inputs["Color"])
    nt.links.new(glow.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    per = 20.0 * k                                                   # the painting's pixels for a degree round the ring
    far, spread, n = 60.0, wide / per, 72
    low, tall = far * math.tan(math.radians(-7.4)), far * 1.06 * math.radians(high / per)
    ahead = (2 * (left.shape[1] + middle.shape[1]) + 2 * right.shape[1] - 5.5 * over) / per              # degrees from its left end to the piece between the
    middle_at = 90 - spread / 2 + ahead                                                                # fighters, which stands straight ahead
    verts = [(far * math.cos(math.radians(middle_at - spread * (i / n - 0.5))), far * math.sin(math.radians(middle_at - spread * (i / n - 0.5))), 1.2 + z) for i in range(n + 1) for z in (low, low + tall)]
    obj = mesh("scenery", verts, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(n)], [m])
    uv = obj.data.uv_layers.new(name="UVMap")
    for poly, i in zip(obj.data.polygons, range(n)):
        for loop, (u, v) in zip(poly.loop_indices, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))):
            uv.data[loop].uv = (u / n, v)


class Spark:
    """A blow's flash: a ball and rays round it, for a few frames."""

    def __init__(self, colour, core):
        hot, inner = flat("spark", colour, 1.6), flat("core", core, 2.0)
        self.core = ball("core", inner, 2)
        self.rays = []
        rng = random.Random(3)
        for k in range(11):
            a, b = 2 * math.pi * k / 11 + rng.uniform(-0.2, 0.2), rng.uniform(-0.5, 0.5)
            ray = mesh("ray", *loft([oval(z, w, w, 4) for z, w in ((0.10, 0.004), (0.3, 0.030), (1.0, 0.001))]), [hot])
            ray.data.transform(Matrix.Scale(rng.uniform(0.7, 1.25), 4))
            self.rays.append((ray, Vector((math.cos(a), b * 0.6, math.sin(a))).normalized()))

    def place(self, at, age):
        on = 0 <= age < 8
        grow = (0.45 + 0.55 * smooth(phase(age, 0, 4))) * 0.42
        hide(self.core, not on or age > 4)
        self.core.matrix_world = Matrix.Translation(at) @ Matrix.Scale(max(0.001, 0.055 * (1 - phase(age, 1, 5))), 4)
        for ray, way in self.rays:
            hide(ray, not on)
            ray.matrix_world = Matrix.Translation(at) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1 - phase(age, 3, 8), 1 - phase(age, 3, 8), 1.0, 1.0)) @ Matrix.Scale(max(0.001, grow), 4)


# ---- The round -------------------------------------------------------------------------------------------------------------

class Round:
    def __init__(self, made_up):
        scenery(made_up)
        lotus()
        self.rin = Fighter(1, 0.98, 1.0, build_rin)
        self.korvac = Fighter(-1, 1.17, 1.22, build_korvac)
        self.coat = Coat(self.korvac)
        hair, black = self.rin.materials["hair"], self.rin.materials["black"]
        self.hair = Tail(hair, (0.020, 0.036, 0.040, 0.030, 0.006), (0.05, 0.07, 0.07, 0.08))
        self.ends = [Tail(black, (0.016, 0.020, 0.022, 0.024), (0.07, 0.07, 0.08), 0.25) for _ in range(2)]
        self.blow, self.block = Spark((1.0, 0.42, 0.05), (1.0, 0.9, 0.55)), Spark((0.25, 0.55, 1.0), (0.8, 0.92, 1.0))
        self.where = {}

    def step(self, f):
        """Everything at frame f: the bones, and what swings, which goes on from the frame before."""
        p, x = acted(RIN_ACTS, RIN, f)
        q, y = acted(KORVAC_ACTS, KORVAC, f)
        sway = 0.012 * math.sin(f / 4.5)
        p, q = (dict(v, hips=(v["hips"][0], v["hips"][1] + sway * (0.3 < v["hips"][1] < 0.95))) for v in (p, q))
        a, b = self.rin.pose(p, x), self.korvac.pose(q, y)
        skirts = self.coat.step(b)
        s = self.rin.size
        back = a["head"] - a["look"] * 0.085 * s + a["crown"] * 0.095 * s
        hair = self.hair.step(back, -a["look"] * 1.6 + a["crown"], [(a["head"], 0.095 * s), (a["neck"] - a["up"] * 0.1 * s, 0.11 * s)])
        knot = a["hips"] + a["up"] * 0.07 * s + a["half"] * 0.115 * s
        legs = [(a["hip" + k].lerp(a["knee" + k], t), 0.10 * s) for k in "ab" for t in (0.3, 0.7)]
        ends = [end.step(knot + Vector((0, 0.02 * k, 0)), a["half"] + Vector((0, 0.5 * k, 0)), legs) for k, end in zip((-1, 1), self.ends)]
        for start, _ in HITS:
            if f == start:
                self.where[start] = max((a["handa"], a["handb"], a["anklea"], a["ankleb"]), key=lambda v: v.x).copy()
        if f == BLOCK:
            self.where[f] = a["handa"].copy()
        return a, b, skirts, hair, ends

    def draw(self, f, state):
        a, b, skirts, hair, ends = state
        self.rin.lay(a)
        self.korvac.lay(b)
        shaped(self.coat.obj, skirts)
        shaped(self.hair.obj, hair)
        for end, verts in zip(self.ends, ends):
            shaped(end.obj, verts)
        last = max((h for h, _ in HITS if h <= f), default=None)
        self.blow.place(self.where.get(last, Vector()) + Vector((0.06, -0.18, 0)), f - last if last else -1)
        self.block.place(self.where.get(BLOCK, Vector()) + Vector((0.1, -0.16, 0)), f - BLOCK)


def view(f, x, y, shake):
    """The camera: it swings in as the round starts, keeps both in the picture, circles the last blow and draws in on the winner."""
    start, over, won = 1 - smooth(phase(f, L.PLAY[0], L.GO[0] + 4)), smooth(phase(f, 266, 300)), smooth(phase(f, L.OVER + 14, L.PLAY[1]))
    middle = (x + y) / 2 * (1 - won) + x * won
    away = 2.95 + 0.5 * abs(y - x) + 0.5 * start - 0.75 * won
    turn = math.radians(-90 + 26 * start + 4 * math.sin(f / 40) - 14 * over)
    aim = Vector((middle, 0.0, 0.98 - 0.12 * over + 0.30 * won))
    at = aim + Vector((away * math.cos(turn), away * math.sin(turn), 0.12 + 0.6 * start))
    return at + Vector((0, 0, shake)), aim + Vector((0, 0, shake))


def marks_at(f):
    """What the display shows at frame f: both bars, what they were before the last blow, the hits in a row, the rounds and the clock."""
    def left(at):
        return max(0.0, 1.0 - sum(h * smooth(phase(at, start, start + 4)) for start, h in HITS))
    hits = 0
    for combo in COMBOS:
        if combo[0] <= f < combo[-1] + 26:
            hits = sum(f >= start for start in combo)
    mine = 1.0 - 0.05 * smooth(phase(f, BLOCK, BLOCK + 4))
    clock = 45 - max(0, min(f, L.OVER) - L.GO[0]) // L.FPS
    return dict(health=(mine, left(f)), was=(mine, left(f - 14)), hits=hits, rounds=(int(f > L.OVER + 20), 0), clock=clock)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    made_up, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    first, last = (int(a) for a in args[2:4]) if len(args) > 3 else L.PLAY
    os.makedirs(out, exist_ok=True)
    scene, camera = stage(L.SCREEN_PX, (0.60, 0.70, 0.88), 0.85, 3.6, (48, 18, -28), 40.0)
    fight = Round(made_up)
    for f in range(L.PLAY[0], last):
        state = fight.step(f)
        if f < first:
            continue
        fight.draw(f, state)
        big = max((h * (1 - phase(f, start, start + 7)) * math.sin((f - start) * 2.2) for start, h in HITS if start <= f < start + 7), default=0.0)
        at, aim = view(f, state[0]["hips"].x, state[1]["hips"].x, 0.16 * big)
        camera.matrix_world = Matrix.Translation(at) @ (aim - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        scene.render.filepath = os.path.join(out, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    with open(os.path.join(out, "marks.json"), "w", encoding="utf-8") as file:
        json.dump({f: marks_at(f) for f in range(*L.PLAY)}, file)
    print(f"Steel Lotus: frames {first} to {last - 1} in {out}")


if __name__ == "__main__":
    main()
