"""The fronts of the retro PC cards' cases, one for each set: each builds its moulding, its bays and what stands on it
from its layout, with retro_pc_case.py's parts, and returns its parts. Blender's Python.
"""

import math

from mathutils import Matrix

from amiga import solid
from mega_drive_cartridge import bevel, box
from relief import strip
from retro_pc_kit import cylinder, grid, print_front


def lights(case, y):
    """The lights that are on all along, standing a little out of the front, and the sockets of the others."""
    parts = []
    for name, (a, b) in case.s.LEDS.items():
        colour = case.s.LED_LIT.get(name, "led_off")
        x, z = case.at(a, b)
        parts.append(case.tint(cylinder("led", x, z, 2.0, y - 0.7, y + 1.0, case.mat, 14, tip=1.2), colour))
    return parts


def badge(case, y, atlas_uv):
    """The badge: a thin plate, its face printed from the atlas's `badge`."""
    a, b, w, h = case.s.BADGE
    x, z = case.at(a, b)
    plate = box("badge", x, x + w, y - 1.0, y + 0.5, z - h, z, case.mat)
    bevel(plate, 0.4, segments=1)
    case.tint(plate, "chrome")
    return [print_front(plate, case.mat, atlas_uv("badge", w, h), x, z)]


def at_desktop(case, atlas_uv):
    """DOS's: the lid's lip, the framed panel with its controls and louvres, the bays and the post beside them."""
    s = case.s
    body = case.bezel()
    a, b, w, h = s.PANEL["at"]
    out = s.PANEL["out"]
    floor = s.PANEL["deep"] - out                             # the recess's floor
    case.hole(body, a + 3.0, b + 3.0, w - 6.0, h - 6.0, 14.0)
    for kind, da, db in s.DRIVES:
        case.bay(body, da, db, 148.0 if kind == "cdrom" else 146.0, 41.3)
    parts = [grid(case.printed(body, 0.3), 22.0),
             grid(case.block("lip", 0.0, 0.0, case.c["w"], s.LID["h"], -s.LID["out"], 3.0, "bezel", 2.0), 30.0, "x")]
    panel = case.block("panel", a, b, w, h, -out, 12.0, "bezel", 2.0, printed=False)
    ia, ib, iw, ih = s.PANEL["inner"]
    case.hole(panel, ia, ib, iw, ih, s.PANEL["deep"], -out, "bezel")
    lv = s.LOUVRES
    pitch = (lv["b"][1] - lv["b"][0]) / lv["count"]
    for k in range(lv["count"]):                              # each leans in to its top edge
        (x0, z1), (x1, _z) = case.at(lv["a"][0], lv["b"][0] + pitch * k), case.at(lv["a"][1], 0.0)
        z0, y = z1 - pitch * 0.62, floor - 3.0
        case.cut(panel, solid("louvre", [[(x0, y, z1), (x1, y, z1), (x1, y, z0 + 1.0), (x0, y, z0 + 1.0)],
                                         [(x0, floor + 6.0, z1), (x1, floor + 6.0, z1), (x1, floor - 0.05, z0),
                                          (x0, floor - 0.05, z0)]], case.mat), "bezel_dark")
    ca, cb, cw, ch = s.CONTROLS
    case.hole(panel, ca - 1.0, cb - 1.0, cw + 2.0, ch + 2.0, 2.0, floor, "bezel_dark")
    parts.append(grid(case.printed(panel, floor + 0.3), 20.0, "xz"))
    plate_y = floor + 0.8
    parts.append(grid(case.block("controls", ca, cb, cw, ch, plate_y, plate_y + 3.0, "bezel", 0.8), 9.0))
    for name, (ra, rb, rw, rh), y in (("rib", s.RIB, floor - 2.6), ("door", s.DOOR, floor - 1.4),
                                      ("post", s.POST, -3.0)):
        parts.append(grid(case.block(name, ra, rb, rw, rh, y, 4.0, "bezel", 1.0), 22.0, "xz"))
    da, db, dw, dh, _text = s.DISPLAY                         # the turbo display's window, in a frame on the door
    y = floor - 1.4
    frame = case.block("display", da, db, dw, dh, y - 1.2, y + 1.0, "bezel", 1.0, printed=False)
    case.hole(frame, da + 2.0, db + 2.0, dw - 4.0, dh - 4.0, 0.9, y - 1.2)
    parts.append(case.printed(frame, y + 0.2))
    parts += case.keylock(*s.KEYLOCK, plate_y) + lights(case, plate_y) + badge(case, floor, atlas_uv)
    for kind, ba, bb, bw, bh, stand, colour in s.BUTTONS:
        parts += case.button(kind, ba, bb, bw, bh, plate_y, stand, colour)
    for kind, da, db in s.DRIVES:
        if kind == "floppy525":
            parts += case.floppy525(da, db, 0.0)
        elif kind == "adapter35":
            parts += case.adapter35(da, db, 0.0, eject=False)
        else:
            parts += case.blank(da, db, 146.0, 41.3, 0.0)
    return parts


def slim_desktop(case, atlas_uv):
    """Windows 3.x's: a flat front, its bays, and the lines cut in it from each control at 45 degrees."""
    s = case.s
    body = case.bezel()
    w = case.c["w"]
    case.bay(body, 182.0, 8.0, 148.0, 42.0)
    case.bay(body, 183.0, 50.8, 146.0, 41.3)
    case.bay(body, *s.DRIVES[2][1:], 25.4, 101.6)
    lines = [(0.0, 7.0, w, 7.0, 1.3, 1.2), (4.0, s.VEE_FOOT, w - 4.0, s.VEE_FOOT, 1.3, 1.2)]
    for foot, top in zip(s.VEE, s.VEE_TOP):
        lines.append((foot, s.VEE_FOOT, foot + s.VEE_FOOT - top, top, 1.3, 1.2))
    case.grooves(body, lines)
    low, high = s.VEE_VENT
    for foot in s.VEE:                                        # each line's vent: a slot leaning in from its left edge
        ends = [(foot + s.VEE_FOOT - low, low), (foot + s.VEE_FOOT - high, high)]
        ring = [case.at(*ends[0]), case.at(ends[0][0] + 7.0, ends[0][1]), case.at(ends[1][0] + 7.0, ends[1][1]),
                case.at(*ends[1])]
        back = [6.0, 0.05, 0.05, 6.0]
        case.cut(body, solid("vent", [[(x, -3.0, z) for x, z in ring],
                                      [(x, y, z) for (x, z), y in zip(ring, back)]], case.mat), "bezel_dark")
    parts = [grid(case.printed(body, 0.3), 23.0, "xz")]
    parts += case.keylock(*s.KEYLOCK, 0.0) + lights(case, 0.0) + badge(case, 0.0, atlas_uv)
    for kind, ba, bb, bw, bh, stand, colour in s.BUTTONS:
        parts += case.button(kind, ba, bb, bw, bh, 0.0, stand, colour)
    parts += case.cd_face(182.0, 8.0, 0.0, (7.0, 4.0, 134.0, 17.0), [(124.0, 28.4, 14.0, 5.6)])
    parts.append(case.block("tray", 189.0, 12.0, 134.0, 17.0, -0.8, 6.0, "drive", 0.8))
    parts += case.floppy525(183.0, 50.8, 0.0)
    return parts + case.floppy35(*s.DRIVES[2][1:], 0.0, upright=True)


def along(points, b):
    """A curve's a at b down it: points (a, b), top first."""
    for (a0, b0), (a1, b1) in zip(points, points[1:]):
        if b <= b1:
            return a0 + (a1 - a0) * max(0.0, b - b0) / (b1 - b0)
    return points[-1][0]


def tower(case, atlas_uv):
    """Windows 9x's: a bowed front, its bays in a pocket whose sides curve in to its foot, the panel under them standing
    out of the pocket and running into the front at its foot, its slanting buttons and its claws of vents."""
    s = case.s
    body = case.bezel()
    left, right = s.POCKET["left"], s.POCKET["right"]
    ring = [case.at(a, b) for a, b in left] + [case.at(a, b) for a, b in reversed(right)]
    case.cut(body, solid("pocket", [[(x, y, z) for x, z in ring] for y in (-25.0, s.FACE_Y)], case.mat), "bezel")
    sizes = {"cdrom": (148.0, 42.0), "blank525": (148.0, 42.0), "floppy35": (101.6, 25.4), "blank35": (101.6, 25.4)}
    for kind, a, b in s.DRIVES:
        case.bay(body, a, b, *sizes[kind], s.FACE_Y)
    parts = [grid(case.printed(body, s.FACE_Y + 0.3), 24.0, "xz")]
    parts.append(door(case))
    for kind, a, b in s.DRIVES:
        y = s.FACE_Y - 0.4
        if kind == "cdrom":
            t0, t1, u0, u1 = s.TRAY["front"]
            parts += case.cd_face(a, b, y, (t0 - a, u0 - b, t1 - t0, u1 - u0), [(107.0, 28.8, 12.0, 5.0)])
        elif kind == "floppy35":
            parts += case.floppy35(a, b, y)
        else:
            parts += case.blank(a, b, *sizes[kind], y)
    parts += badge(case, s.FACE_Y, atlas_uv)
    for a, b, w, h, out, colour in s.OVALS:
        parts += oval(case, a, b, w, h, out, colour)
    for name, (a, b) in s.LEDS.items():
        parts += oval(case, a, b, 11.0, 4.4, 0.5, s.LED_LIT.get(name, "led_off"))
    for (a0, b0), (a1, b1) in s.CLAWS:                        # the vents: a claw's slit, widest near its foot
        rows = []
        for t, wide in ((0.0, 0.1), (0.35, 0.9), (0.7, 1.7), (0.9, 1.6), (1.0, 0.2)):
            a, b = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
            x, z = case.at(a, b)
            rows.append([(x - wide, s.surface(a, b) - 0.2, z), (x + wide, s.surface(a, b) - 0.2, z)])
        parts.append(case.tint(strip("claw", rows[::-1], case.mat), "vent"))
    a, b, w, h = s.STICKER
    x, z = case.at(a, b)
    rows = [[(x + w * i / 4, s.surface(a + w * i / 4, b + h * (1 - j)) - 0.15, z - h * (1 - j)) for i in range(5)]
            for j in (0, 1)]
    parts.append(case.printed(case.tint(strip("sticker", rows, case.mat), "bezel"), None))
    return parts


def door(case):
    """The panel under the tower's bays, its top edge a ledge standing out of the pocket."""
    s = case.s
    foot, columns, steps = s.POCKET["left"][-1][1], 16, 12
    rows = []
    for j in range(steps + 1):
        row = []
        for i in range(columns + 1):
            t = i / columns
            b = s.LIP[0][1]
            for _ in range(4):                                # where this column meets this row's height
                a = along(s.POCKET["left"], b) * (1 - t) + along(s.POCKET["right"], b) * t
                b = s.lip(a) + (foot - s.lip(a)) * j / steps
            x, z = case.at(a, b)
            row.append((x, s.surface(a, b), z))
        rows.append(row)
    ledge = [(x, s.FACE_Y + 0.5, z) for x, _y, z in rows[0]]
    soft = [(x, y + 1.2, z + 0.5) for x, y, z in rows[0]]     # its edge rounded over
    return case.tint(strip("door", (rows[::-1] + [soft, ledge]), case.mat), "bezel")


def oval(case, a, b, w, h, out, colour):
    """A slanting oval button on the tower's panel, in its dark rim."""
    s = case.s
    x, z = case.at(a, b)
    y = s.surface(a, b)
    parts = []
    for name, k, y0, tint in (("rim", 0.7, y - 0.35, "vent"), (colour, 0.0, y - out, colour)):
        rx, rz = w / 2 + k, h / 2 + k
        tip = 0.98 if name == "rim" else 0.72                  # a button's domed, its rim flat
        rings = [[(rx * q * math.cos(2 * math.pi * i / 28), v, rz * q * math.sin(2 * math.pi * i / 28))
                  for i in range(28)] for v, q in ((y0, tip), (y0 + 0.5, 1.0), (y + 3.0, 1.0))]
        part = solid("oval", rings, case.mat)
        part.data.transform(Matrix.Translation((x, 0.0, z)) @ Matrix.Rotation(-math.radians(s.SLANT), 4, "Y"))
        parts.append(case.tint(part, tint))
    return parts


FRONTS = dict(dos=at_desktop, windows3x=slim_desktop, windows9x=tower)
