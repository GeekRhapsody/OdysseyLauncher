"""The plugs at the ends of the console models' cables, so a cable going into a port ends in its real plug, and a cable
leaving a controller (or a hard-wired one leaving a console) in its strain relief.

Each plug is built in its own frame (millimetres): its face at y = 0, against the port; the part that goes into the
port, its nose, behind it (y < 0); its body and its strain relief out along +y; x across, z up. A builder returns the
plug and where its cable leaves it, (0, length, 0). place() then stands it on a port: at a point on the port's face, its
+y along the face's outward normal. The cable is the card's own, starting there and leaving along the normal.

The shapes, from photographs: `dreamcast` (the controller's light grey block, a seam a third of the way along, the
ribbed strain relief in the cable's lilac), `n64` (the N64 controller's grey grip, a thumb's hollow in its top, its
black nose round over a flat bottom), `gamecube` (the GameCube controller's barrel, flat along its top, a ring round
its end), `saturn` (the controller's plug: two wide flat blocks and a ribbed relief),
`nes` (the NES controller's upright ribbed block, a corner cut off its top, and its flanged boot: its cable leaves 4.4
below the port's middle), `snes` (the Super Nintendo controller's wide flat block, a grip across its top, and its two
ringed boot), `xbox` (the Xbox controller's oval
block, stepped down to its ribbed relief), `ps2` (the DualShock 2's wide flat block, its sides ribbed),
`psx` (the first PlayStation controllers' thicker
block, its corners round, the cable out of a hollow in its end), `jaguar` (the Jaguar controller's long block, ridged across its top, and its stepped relief), `dsub` (the 9-pin D plug of Atari's joysticks and the Archimedes's mouse:
its housing a D in section, tapering to the cable), `cx40` (Atari's own joystick's slimmer one: a flat tongue that swells and draws
in to the cord), `neogeo` (the Neo Geo controllers' wide flat block, four fins behind it and a ribbed
relief), `din` (the round DIN plug of cassette leads), `duo` (the PC Engine Duo's and the SuperGrafx's pads' square block over a mini-DIN, six ridges across its
top, and its ribbed relief), `modular` (the
Macintosh keyboard's clear modular plug and its boot), `grommet` (a strain relief where a cable leaves a controller or
a hard-wired cable a console).
"""

import math

from mathutils import Matrix, Vector

from amiga import rounded, solid


def along(name, sections, mat):
    """A solid through sections along y: each (y, outline), the outline (x, z) points, all the same count."""
    return solid(name, [[(x, y, z) for x, z in outline] for y, outline in sections], mat)


def rect(w, h, r, segments=3):
    return rounded(0.0, 0.0, w, h, min(r, w / 2 - 0.01, h / 2 - 0.01), segments)


def circle(r, segments=16):
    return [(r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments))
            for k in range(segments)]


def ribbed(name, y0, rings, mat):
    """A round strain relief from y0: rings of (length, radius), ribbed or tapering."""
    sections, y = [], y0
    for length, r in rings:
        sections.append((y, circle(r)))
        y += length
    return along(name, sections, mat), y


def dreamcast(body, cable):
    """The Dreamcast controller's plug: body(obj) and cable(obj) colour its parts."""
    nose = along("nose", [(-6.0, rect(14.6, 10.6, 3.0)), (0.0, rect(14.6, 10.6, 3.0))], None)
    front = along("plug", [(0.0, rect(17.0, 13.0, 4.0)), (9.0, rect(17.0, 13.0, 4.0)), (9.0, rect(16.2, 12.2, 3.6)),
                           (10.0, rect(16.2, 12.2, 3.6)), (10.0, rect(17.4, 13.4, 4.2)), (25.0, rect(17.4, 13.4, 4.2)),
                           (30.0, rect(14.0, 11.0, 4.0))], None)
    relief, end = ribbed("relief", 29.0, [(2.0, 4.2), (1.0, 4.2), (1.0, 3.7), (1.0, 4.2), (2.0, 4.2), (1.0, 3.7),
                                          (1.0, 4.0), (2.0, 4.0), (1.0, 3.5), (3.0, 3.2), (0.0, 2.6)], None)
    return [(body, nose), (body, front), (cable, relief)], end


def saturn(body, nose, cable):
    """The Saturn controller's plug: a wide flat block against the port and a second behind it, narrowing to a ribbed
    relief; its nose, in the port, a bright metal shell."""
    tip = along("nose", [(-5.0, rect(23.0, 7.0, 1.2)), (0.0, rect(23.0, 7.0, 1.2))], None)
    shell = along("plug", [(0.0, rect(27.4, 12.6, 2.0)), (29.6, rect(27.4, 12.6, 2.0)), (29.6, rect(23.6, 10.8, 1.8)),
                           (31.0, rect(23.6, 10.8, 1.8)), (31.0, rect(25.4, 12.0, 2.0)), (40.0, rect(25.4, 12.0, 2.0)),
                           (45.0, rect(14.0, 10.0, 3.0))], None)
    ribs = [(1.6, 4.6), (0.8, 4.6), (0.8, 3.9), (0.8, 4.4), (1.6, 4.4), (0.8, 3.7), (0.8, 4.1), (1.6, 4.1), (0.8, 3.4),
            (0.8, 3.7), (2.0, 3.6), (0.0, 2.7)]
    relief, end = ribbed("relief", 44.0, ribs, None)
    return [(nose, tip), (body, shell), (cable, relief)], end


def n64(body, nose, cable):
    """The Nintendo 64 controller's plug: its nose round over a flat bottom, its grip a thumb's hollow in its top."""
    def arch(r, low):
        a0 = math.asin(low / r)
        return [(r * math.cos(a), r * math.sin(a)) for a in [-a0 + (math.pi + 2 * a0) * j / 15 for j in range(16)]]

    def grip(w, top, low, r=4.0):
        """A section reaching top above and low below the nose's middle."""
        return [(x, z + (top - low) / 2) for x, z in rect(w, top + low, r, 4)]
    tip = along("nose", [(-1.2, arch(8.2, 4.8)), (3.0, arch(8.2, 4.8))], None)
    shell = along("plug", [(2.6, grip(19.0, 9.6, 7.2)), (3.4, grip(20.4, 10.4, 7.8)), (9.0, grip(20.4, 10.4, 7.8)),
                           (13.0, grip(20.4, 8.8, 7.8)), (20.0, grip(20.0, 8.6, 7.8)), (27.0, grip(19.0, 9.6, 7.4)),
                           (31.0, grip(13.0, 6.6, 6.0, 3.6)), (36.0, grip(10.0, 5.0, 5.0, 3.6))], None)
    relief, end = ribbed("relief", 35.0, [(2.0, 3.6), (4.0, 3.2), (0.0, 2.5)], None)
    return [(nose, tip), (body, shell), (cable, relief)], end


def gamecube(body, nose, cable):
    """The GameCube controller's plug: a barrel in the controller's colour, flat along its top, its end a plain ring the
    cable comes out of; most of its front is down in the port."""
    def barrel(r, top):
        return [(x, min(z, top)) for x, z in circle(r, 24)]
    tip = along("nose", [(-4.6, circle(5.6)), (-3.0, circle(5.6))], None)
    shell = along("plug", [(-3.4, barrel(7.2, 5.4)), (19.6, barrel(7.2, 5.4)), (20.2, circle(7.3, 24)),
                           (24.0, circle(7.3, 24)), (25.2, circle(6.3, 24))], None)
    relief, end = ribbed("relief", 24.6, [(3.0, 2.9), (0.0, 2.1)], None)
    return [(nose, tip), (body, shell), (cable, relief)], end


def nes(body, cable):
    """The NES controller's plug: an upright block, the corner that keys it cut off its top right, ribs across its top,
    sloping down to a flanged boot low at its end."""
    def block(w, z0, z1, cut, r=1.2):
        """A section w wide from z0 to z1, its top right corner cut off by cut."""
        corners = [(-w / 2 + r, z0), (w / 2 - r, z0), (w / 2, z0 + r), (w / 2, z1 - cut * 1.1), (w / 2 - cut, z1),
                   (-w / 2 + r, z1), (-w / 2, z1 - r), (-w / 2, z0 + r)]
        return corners
    nose = along("nose", [(-7.0, block(11.2, -9.4, 9.8, 4.6, 2.6)), (0.4, block(11.2, -9.4, 9.8, 4.6, 2.6))], None)
    sections = [(0.4, block(14.0, -11.6, 11.0, 3.4)), (3.0, block(14.0, -11.6, 11.0, 3.4))]
    for k in range(7):                                      # the ribs' hollows, across the top
        y = 4.0 + 2.2 * k
        sections += [(y, block(14.0, -11.6, 11.0, 3.4)), (y + 0.3, block(14.0, -11.6, 10.3, 3.4)),
                     (y + 1.1, block(14.0, -11.6, 10.3, 3.4)), (y + 1.4, block(14.0, -11.6, 11.0, 3.4))]
    sections += [(20.0, block(14.0, -11.6, 11.0, 3.4)), (31.0, block(10.6, -11.4, 2.6, 1.0)),
                 (41.0, block(10.6, -11.4, 2.6, 1.0)), (41.4, block(12.6, -12.2, 3.4, 1.0)),
                 (43.4, block(12.6, -12.2, 3.4, 1.0))]
    shell = along("plug", sections, None)
    sleeve = along("sleeve", [(43.0, [(x, z - 4.4) for x, z in circle(2.9)]), (43.6, [(x, z - 4.4) for x, z in circle(2.9)])],
                   None)
    return [(body, nose), (body, shell), (cable, sleeve)], 43.4


def snes(body, cable):
    """The Super Nintendo controller's plug: a wide flat block, a grip across its top, its nose round at its left end, and
    a short round boot, a groove round it."""
    def block(w, h):
        return rect(w, h, 1.8)
    nose = along("nose", [(-7.0, rect(34.6, 8.6, 3.6)), (0.6, rect(34.6, 8.6, 3.6))], None)
    shell = along("plug", [(0.6, block(42.8, 13.4)), (1.2, block(44.0, 14.6)), (22.6, block(44.0, 14.6)), (24.0, block(41.6, 12.2))], None)
    grip = along("grip", [(19.0, [(x, z + 7.3) for x, z in rect(17.4, 0.9, 0.4)]), (19.8, [(x, z + 7.3) for x, z in rect(19.0, 1.6, 0.7)]),
                          (21.0, [(x, z + 7.3) for x, z in rect(19.0, 1.6, 0.7)]), (21.8, [(x, z + 7.3) for x, z in rect(17.4, 0.9, 0.4)])], None)
    boot, end = ribbed("boot", 23.4, [(2.6, 7.2), (0.3, 7.2), (0.5, 6.7), (0.3, 6.7), (2.6, 7.1), (0.8, 6.4), (0.0, 5.0)], None)
    return [(body, nose), (body, shell), (body, grip), (body, boot)], end


def xbox(body, cable):
    """The Xbox controller's plug: an oval block that fits the port's hollow, a thicker one behind it narrowing in steps to a
    ribbed relief."""
    nose = along("nose", [(-4.0, rect(19.6, 11.6, 4.6)), (0.0, rect(19.6, 11.6, 4.6))], None)
    shell = along("plug", [(0.0, rect(22.6, 14.6, 5.6)), (12.0, rect(22.6, 14.6, 5.6)), (15.0, rect(20.0, 13.4, 5.6)), (20.6, rect(13.0, 11.4, 5.0))], None)
    relief, end = ribbed("relief", 20.0, [(1.6, 5.6), (0.6, 5.6), (0.6, 4.7), (0.6, 5.2), (1.4, 5.2), (0.6, 4.2), (0.6, 4.6), (1.4, 4.6), (0.6, 3.6),
                                          (3.0, 3.4), (0.0, 2.5)], None)
    return [(body, nose), (body, shell), (cable, relief)], end


def ps2(body, cable):
    """The DualShock 2's plug: a wide flat block, ribbed down its sides, its nose in the port lower than its middle."""
    def block(w, h, up=1.6):
        return [(x, z + up) for x, z in rect(w, h, 1.6)]
    nose = along("nose", [(-3.4, rect(34.6, 4.2, 1.9)), (0.0, rect(34.6, 4.2, 1.9))], None)
    sections = [(0.0, block(39.0, 6.8)), (3.0, block(39.0, 6.8))]
    for k in range(4):                                      # the ribs' hollows, down its two sides
        y = 4.0 + 3.2 * k
        sections += [(y, block(39.0, 6.8)), (y + 0.4, block(37.8, 6.8)), (y + 1.6, block(37.8, 6.8)), (y + 2.0, block(39.0, 6.8))]
    sections += [(20.0, block(39.0, 6.8)), (24.4, block(38.4, 6.6)), (25.8, block(36.0, 5.4))]
    relief = along("relief", [(25.4, [(x, z + 1.0) for x, z in circle(3.0)]), (27.4, [(x, z + 0.6) for x, z in circle(2.7)]), (29.0, circle(2.2))], None)
    return [(body, nose), (body, along("plug", sections, None)), (cable, relief)], 28.6


def psx(body, cable):
    """The first PlayStation controllers' plug: a wide flat block, its far corners round, ribbed down its sides, a round hollow in its
    end that the cable comes out of."""
    def block(w, h, r=2.2):
        return rect(w, h, r)
    nose = along("nose", [(-4.0, rect(36.0, 4.4, 1.9)), (0.0, rect(36.0, 4.4, 1.9))], None)
    sections = [(0.0, block(38.6, 12.4)), (0.8, block(40.4, 13.8))]
    for k in range(4):                                      # the ribs' hollows, down its two sides
        y = 4.0 + 3.6 * k
        sections += [(y, block(40.4, 13.8)), (y + 0.8, block(39.2, 13.8)), (y + 2.0, block(39.2, 13.8)), (y + 2.8, block(40.4, 13.8))]
    sections += [(28.4 - 9.0 * (1 - math.sin(a)), block(40.4 - 18.0 * (1 - math.cos(a)), 13.8 - 1.6 * (1 - math.cos(a)))) for a in [math.radians(15 * k) for k in range(6)]]
    hollow = along("hollow", [(27.0, circle(4.6)), (28.6, circle(4.6))], None)
    return [(body, nose), (body, along("plug", sections, None)), (cable, hollow)], 26.0


def jaguar(body, cable):
    """The Atari Jaguar controller's plug: a long block, four ridges across its top, and a ribbed relief stepping down to the cable."""
    nose = along("nose", [(-5.0, rect(17.4, 9.4, 3.0)), (0.0, rect(17.4, 9.4, 3.0))], None)
    sections = [(0.0, rect(21.0, 14.4, 2.6)), (12.0, rect(21.0, 14.4, 2.6))]
    for k in range(4):                                      # the hollows between the ridges
        y = 13.0 + 4.2 * k
        sections += [(y, rect(21.0, 14.4, 2.6)), (y + 0.5, rect(20.2, 13.4, 2.6)), (y + 2.2, rect(20.2, 13.4, 2.6)), (y + 2.7, rect(21.0, 14.4, 2.6))]
    sections += [(32.0, rect(21.0, 14.4, 2.6)), (34.4, rect(18.6, 12.6, 2.6))]
    ribs = []
    for k in range(5):
        w, h, y = 18.0 - 1.9 * k, 12.4 - 0.9 * k, 34.0 + 2.9 * k
        ribs += [(y, rect(w - 3.0, h - 2.6, 2.0)), (y + 1.2, rect(w - 3.0, h - 2.6, 2.0)), (y + 1.2, rect(w, h, 2.6)), (y + 2.9, rect(w - 0.6, h - 0.6, 2.6))]
    return [(body, nose), (body, along("plug", sections, None)), (cable, along("relief", ribs, None))], 48.2


def neogeo(body, cable):
    """The Neo Geo controllers' plug: a wide flat block, four fins behind it, and a ribbed relief."""
    nose = along("nose", [(-4.0, d_outline(23.6, 20.4, 7.4, 1.6)), (0.6, d_outline(23.6, 20.4, 7.4, 1.6))], None)
    sections = [(0.6, rect(31.0, 13.4, 1.4)), (17.0, rect(31.0, 13.4, 1.4))]
    for k in range(4):                                      # each fin after a gap, a little narrower than the last
        y, w = 17.0 + 2.9 * k, 30.0 - 2.2 * k
        sections += [(y, rect(w - 5.0, 10.0, 1.2)), (y + 1.1, rect(w - 5.0, 10.0, 1.2)), (y + 1.1, rect(w, 13.0, 1.4)), (y + 2.9, rect(w, 13.0, 1.4))]
    relief, end = ribbed("relief", 28.0, [(1.6, 5.4), (0.7, 5.4), (0.7, 4.6), (0.7, 5.2), (1.6, 5.2), (0.7, 4.3), (0.7, 4.8), (1.6, 4.8), (0.7, 4.0), (2.0, 4.0), (0.0, 3.2)], None)
    return [(body, nose), (body, along("plug", sections, None)), (cable, relief)], end


def d_outline(w_top, w_bottom, h, r):
    """A D-sub's section: a trapezoid, wider at the top, its corners rounded."""
    corners = [(-w_bottom / 2, -h / 2), (w_bottom / 2, -h / 2), (w_top / 2, h / 2), (-w_top / 2, h / 2)]
    out = []
    for i, c in enumerate(corners):
        p, q = Vector(corners[i - 1]), Vector(corners[(i + 1) % 4])
        v = Vector(c)
        a, b = v + (p - v).normalized() * r, v + (q - v).normalized() * r
        for k in range(4):                                  # a quadratic round from a to b about the corner
            t = k / 3
            out.append(tuple(a * (1 - t) ** 2 + v * 2 * t * (1 - t) + b * t * t))
    return out


def dsub(body, cable, h=15.0):
    """The 9-pin D plug of a joystick or a mouse: its housing a D in section, h high, tapering to the cable."""
    nose = along("nose", [(-6.0, d_outline(24.0, 20.0, 8.0, 2.0)), (0.0, d_outline(24.0, 20.0, 8.0, 2.0))], None)
    shell = along("plug", [(0.0, d_outline(33.0, 28.0, h, 3.0)), (16.0, d_outline(33.0, 28.0, h, 3.0)),
                           (28.0, d_outline(22.0, 19.0, h * 0.8, 3.5))], None)
    relief, end = ribbed("relief", 27.0, [(4.0, 4.0), (4.0, 3.5), (4.0, 3.0), (0.0, 2.6)], None)
    return [(body, nose), (body, shell), (cable, relief)], end


def cx40(body):
    """The Atari joystick's plug: a flat body no wider than its port, swelling two thirds along, then drawn in to a narrow neck."""
    nose = along("nose", [(-7.0, d_outline(17.6, 15.0, 8.2, 1.4)), (0.4, d_outline(17.6, 15.0, 8.2, 1.4))], None)
    shell = along("plug", [(0.2, rect(16.6, 9.6, 1.4)), (0.8, rect(17.6, 10.4, 1.6)), (12.0, rect(19.6, 11.2, 1.8)), (22.0, rect(21.4, 11.6, 1.9)),
                           (26.5, rect(20.8, 11.6, 2.0)), (30.0, rect(16.6, 11.0, 2.0)), (33.5, rect(12.0, 10.4, 2.0)), (38.0, rect(10.0, 10.0, 2.0)),
                           (43.0, rect(9.4, 9.6, 2.0))], None)
    return [(body, nose), (body, shell)], 43.0


def din(body, cable, r=7.6):
    """A round DIN plug, r its grip's radius (7.6 a full-size DIN's, about 5.5 a mini-DIN's): its metal shell in the
    socket, its grip, its strain relief."""
    k = r / 7.6
    nose = along("nose", [(-8.0, circle(6.0 * k)), (0.0, circle(6.0 * k))], None)
    grip = along("plug", [(0.0, circle(7.6 * k)), (3.0, circle(7.6 * k)), (3.0, circle(7.0 * k)),
                          (5.0, circle(7.0 * k)), (5.0, circle(7.8 * k)), (20.0 * k, circle(7.8 * k)),
                          (26.0 * k, circle(5.4 * k))], None)
    relief, end = ribbed("relief", 26.0 * k - 1.0, [(5.0, max(3.0, 4.0 * k)), (5.0, 3.0), (0.0, 2.6)], None)
    return [(body, nose), (body, grip), (cable, relief)], end


def duo(body, cable):
    """The PC Engine Duo's pad's plug: a mini-DIN in a long square block, ridged across its top, drawn in to a ribbed relief."""
    nose = along("nose", [(-6.0, circle(5.2)), (1.6, circle(5.2))], None)
    shell = along("plug", [(1.2, rect(11.8, 12.6, 1.4)), (2.4, rect(13.0, 13.8, 1.6)), (42.6, rect(13.0, 13.8, 1.6)), (43.6, rect(11.6, 12.4, 1.4))], None)
    ridges = [along("ridge", [(y, [(x, z + 7.0) for x, z in rect(8.4, 0.7, 0.2, 1)]) for y in (at, at + 1.1)], None) for at in range(15, 37, 4)]
    ribs = [(1.6, 5.0), (0.7, 5.0), (0.7, 4.2), (1.6, 4.7), (0.7, 4.7), (0.7, 3.9), (1.6, 4.3), (0.7, 4.3), (0.7, 3.5), (2.4, 3.9), (0.6, 3.6), (0.0, 2.5)]
    relief, end = ribbed("relief", 43.0, ribs, None)
    return [(body, nose), (body, shell), *((body, ridge) for ridge in ridges), (cable, relief)], end


def modular(body, cable):
    """A modular plug, most of it in the jack, its boot out of it."""
    plug = along("plug", [(-12.0, rect(9.6, 7.4, 1.0)), (2.0, rect(9.6, 7.4, 1.0)), (2.0, rect(10.6, 8.4, 1.4)),
                          (8.0, rect(8.0, 6.4, 1.6))], None)
    relief, end = ribbed("relief", 7.5, [(4.0, 3.2), (4.0, 2.6), (0.0, 2.2)], None)
    return [(body, plug), (cable, relief)], end


def grommet(cable, r=5.0):
    """A strain relief where a cable leaves a controller or a console, r its foot's radius."""
    relief, end = ribbed("grommet", -2.0, [(2.0, r), (4.0, r * 0.92), (6.0, r * 0.7), (4.0, r * 0.56), (0.0, 2.6)],
                         None)
    return [(cable, relief)], end


def place(parts, end, mat, at, normal, up=(0.0, 0.0, 1.0)):
    """Builds a plug's parts in mat (each coloured by its painter), stands them on a port (at, a point on its face;
    normal, the face's outward normal) and returns the objects and where the cable leaves, with its direction."""
    y = Vector(normal).normalized()
    z = Vector(up) - y * Vector(up).dot(y)
    if z.length < 1e-6:
        z = Vector((0.0, 1.0, 0.0)) - y * y.y
    z.normalize()
    x = y.cross(z)
    frame = Matrix(((x.x, y.x, z.x, at[0]), (x.y, y.y, z.y, at[1]), (x.z, y.z, z.z, at[2]), (0.0, 0.0, 0.0, 1.0)))
    out = []
    for paint_part, obj in parts:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        obj.data.transform(frame)
        paint_part(obj)
        out.append(obj)
    return out, frame @ Vector((0.0, end, 0.0)), y
