"""The console theme's WonderSwan and WonderSwan Color system models
(godot/themes/console/models/systems/wonderswan.glb and wonderswancolor.glb): Bandai's Skeleton Green WonderSwan and
Crystal Blue WonderSwan Color, standing up.

Built in Blender from the real ones' measurements (wonderswan_layout.py: plans from flattened photographs, depths from
solved ones). Both cases are clear plastic, and are drawn so: the shell is a see-through material (alphaMode BLEND,
docs/ARCHITECTURE.md A7, "See-through materials"), two halves meeting at the seam, and what shows through it is solid
behind it: the main board, its chips, the screen's ribbon and the cartridge's connector at the back, the battery in its
cover, the screw posts, the speaker with its bright disc, the ribs. The face's edge falls away to the sides, further
along the bottom's S; the back is two raised blocks with the cartridge's bay between them, open at the top, over the
sticker's plate and the battery's cover with its bulge. The screen's surround is a plate of its own, its window sunk in
it; the buttons are wedges in tight clovers, on the Color clear caps over pale blue inlays.

The window is the `video` material (A6 Card videos): while the card is focused the launcher plays the theme's video for
it there (godot/themes/console/videos/<kind>.mp4, drawn by wonderswan_video.py), frame for frame with the clip; its own
texture is the screen switched off.

A node tree (card.finish()): the root holding the console; the console holding the cartridge (waiting in its bay, shrunk
to nothing), the Y clover's left and right leaves and X's top one, START, and what switches it on: the WonderSwan's
slider on its left end, the Color's orange POWER.

The `focused` clip (12 s, looping; its timing is wonderswan_layout.py's, which the video follows) is what the WonderSwan
is known for. A cartridge appears over the console showing its label (the WonderSwan's somersaults, the Color's rolls
in), drops into the back; the console is switched on and its name comes up; then it hops round onto its left end and
the game plays upright, moved with the Y clover and fired with X1 in step with the picture; it is switched off, turns
back onto its feet, and the cartridge leaves.

Three materials (case, shell, video) and three textures, within the system model budget. Run from the repo root:

    python tools/console-models/wonderswan_print.py artifacts/made-up-games artifacts/wonderswans
    python tools/console-models/wonderswan_video.py artifacts/made-up-games wonderswan godot/themes/console/videos/wonderswan.mp4
    blender -b --factory-startup --python tools/console-models/wonderswan.py -- artifacts/wonderswans wonderswan godot/themes/console/models/systems/wonderswan.glb

and the last two with wonderswancolor.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handheld as H  # noqa: E402
import wonderswan_layout as L  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, bump, ease_in, ease_out, hop, phase, smooth, wobble  # noqa: E402
from emblems import plate  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join  # noqa: E402
from relief import Sheet, inside, shade, strip  # noqa: E402
from saturn import inset  # noqa: E402

TILT_YAW = 28.0      # degrees about the vertical: its left end, with the clovers, comes towards the viewer
TILT_PITCH = 14.0    # degrees about the horizontal: seen a little from above
ROUGHNESS = dict(case=0.45, shell=0.3, video=0.25)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
SHELL = Atlas(L.SHELL, L.SHELL_REGIONS)
FRONT, BACK = H.face_uv(SHELL, "front", L.FACE_BOX), H.back_uv(SHELL, "back", L.FACE_BOX)
INSIDE, BOARD = H.face_uv(ATLAS, "inside", L.FACE_BOX), H.back_uv(ATLAS, "board", L.FACE_BOX)

everywhere = lambda c, n, kind: True  # noqa: E731


# ---- The clear shell ------------------------------------------------------------------------------------------------

def edges(outline):
    """How far in the face's flat part starts at each point of the outline, by which way the edge faces there."""
    out, n = [], len(outline)
    for i in range(n):
        (ax, az), (bx, bz) = outline[i - 1], outline[(i + 1) % n]
        d = math.hypot(bx - ax, bz - az)
        nx, nz = (bz - az) / d, -(bx - ax) / d             # outwards, the outline running anticlockwise
        side = L.EDGE["right"] if nx > 0 else L.EDGE["left"]
        end = L.EDGE["top"] if nz > 0 else max(2.6, L.FACE_FOOT - outline[i][1])
        out.append((nx, nz, side * nx * nx + end * nz * nz))
    return out


def set_in(outline, normals, t):
    """The outline moved in by t of each point's edge."""
    return [(x - nx * w * t, z - nz * w * t) for (x, z), (nx, nz, w) in zip(outline, normals)]


def front_shell(m, outline, mat):
    """The front half: its side from the seam, the edge rounding in to the face, and the face with its hole for the
    screen's surround, edged round the buttons so that the shade they hold can be baked."""
    normals = edges(outline)
    rings = [[(x, L.SEAM, z) for x, z in outline]]
    steps = 6
    for k in range(steps):
        a = math.pi / 2 * k / steps
        leaning = inset(outline, L.LEAN * (1 - k / steps))
        rings.append([(x, L.EDGE_DROP * (1 - math.sin(a)), z) for x, z in set_in(leaning, normals, 1 - math.cos(a))])
    flat = set_in(outline, normals, 1.0)
    rings.append([(x, 0.0, z) for x, z in flat])
    side = strip("side", rings, mat, closed=True)
    sheet, hole = Sheet(), L.smooth_loop(m["surround"])
    sheet.line(flat, lambda x, z: 0.0, closed=True)
    sheet.line(hole, lambda x, z: 0.0, closed=True)
    for name in L.LEAVES:
        sheet.line(L.leaf(m, name, 0.5)[::2], lambda x, z: 0.0, closed=True)
    keep = lambda x, z: inside(flat, x, z) and not inside(hole, x, z)  # noqa: E731
    sheet.fill(keep, lambda x, z: 0.0, 3.6)
    face = sheet.build("face", keep, mat, place=lambda x, z, y: (x, y, z))
    part = join([side, face], "front")
    weld(part)
    paint(part, mat, FRONT, everywhere)
    return part


def weld(obj):
    """Merges the points where an object's pieces meet, and turns its faces outwards."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    bm.to_mesh(obj.data)
    bm.free()


def back_depth(m, x):
    """How far back the case reaches at x: the raised blocks across the middle, sloping down to the ends."""
    reach = m["width"] / 2
    flat, end = reach - 15.0, reach - 5.0
    return L.BLOCK_BACK - (L.BLOCK_BACK - L.END_BACK) * smooth(phase(abs(x), flat, end))


def back_shell(m, outline, mat):
    """The back half: from the seam round to the raised back, the cartridge's bay cut out of its top."""
    rings, r = [[(x, L.SEAM, z) for x, z in outline]], 2.6
    for k in range(5):
        a = math.pi / 2 * k / 4
        edge = inset(outline, 0.6 + r * (1 - math.cos(a)))
        rings.append([(x, back_depth(m, x) - r * (1 - math.sin(a)), z) for x, z in edge])
    side = strip("side", list(reversed(rings)), mat, closed=True)
    flat = [(x, z) for x, _, z in rings[-1]]
    sheet = Sheet()
    sheet.line(flat, lambda x, z: back_depth(m, x), closed=True)
    keep = lambda x, z: inside(flat, x, z)  # noqa: E731
    sheet.fill(keep, lambda x, z: back_depth(m, x), 6.0)
    back = sheet.build("face", keep, mat, place=lambda x, z, y: (x, y, z), flip=True)
    lid = plate("lid", list(outline), L.SEAM, L.SEAM + 0.001, mat)
    keep_front(lid)
    part = join([side, back, lid], "back")
    weld(part)
    outwards(part)
    x0, x1 = m["bay"]
    boolean(part, box("bay", x0, x1, L.FLOOR, L.DEPTH + 5.0, 43.8, L.HEIGHT + 5.0, mat))
    drop(part, lambda c, n: n.y < -0.9 and c.y < L.SEAM + 0.05)
    paint(part, mat, BACK, everywhere)
    return part


def drop(obj, unwanted):
    """Deletes the faces unwanted(centre, normal) accepts."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if unwanted(f.calc_center_median(), f.normal)], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()


def keep_front(obj):
    drop(obj, lambda c, n: n.y > -0.9)


def outwards(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


def bulge(m, mat):
    """The battery cover's bulge: a long pill rounding over to its top."""
    x0, x1 = m["bulge"]
    x, z, length, width = (x0 + x1) / 2, 14.7, x1 - x0, 17.4
    rise, r = L.DEPTH - L.BLOCK_BACK, 5.4
    rings = [[(px, L.BLOCK_BACK - 0.05, pz) for px, pz in H.stadium(x, z, length, width, n=8)]]
    for k in range(6):
        a = math.pi / 2 * k / 5
        d = 2 * r * (1 - math.cos(a))
        rings.append([(px, L.BLOCK_BACK + rise - r * (1 - math.sin(a)), pz)
                      for px, pz in H.stadium(x, z, length - d, width - d, n=8)])
    part = solid("bulge", rings, mat)
    drop(part, lambda c, n: n.y < -0.9)
    paint(part, mat, BACK, everywhere)
    return part


# ---- What shows through it --------------------------------------------------------------------------------------------

def tube(name, x, z, r, y0, y1, mat, swatch, n=14, width=None):
    """A round post from y0 back to y1; width: a wall this thick instead, open in the middle."""
    circle = H.circle(x, z, r, n)
    holes = (H.circle(x, z, r - width, n),) if width else ()
    return coloured(plate(name, circle, y0, y1, mat, holes), mat, ATLAS, swatch)


def slab(name, x0, x1, y0, y1, z0, z1, mat, swatch):
    return coloured(box(name, x0, x1, y0, y1, z0, z1, mat), mat, ATLAS, swatch)


def insides(m, outline, mat):
    """The main board and what stands on it: its front seen through the face, its back through the back."""
    core = solid("core", [[(x, y, z) for x, z in inset(outline, L.WALL)] for y in (5.4, 9.4)], mat)
    coloured(core, mat, ATLAS, "liner")
    paint(core, mat, INSIDE, lambda c, n, kind: n.y < -0.9)
    paint(core, mat, BOARD, lambda c, n, kind: n.y > 0.9)
    parts = [core]
    parts += [tube("post", x, z, 2.1, 0.8, 5.5, mat, "dark", width=1.1) for x, z in m["posts"]]
    x, z, r = m["speaker"]
    parts.append(tube("speaker", x, z, r + 0.9, 1.6, 5.5, mat, "dark", 28, width=0.9))
    parts.append(tube("disc", x, z, r - 0.1, 3.6, 5.5, mat, "glow", 28))
    left = min(m["surround"])[0]
    parts.append(slab("rib", left - 3.6, left - 2.8, 3.0, 5.5, 25.0, 68.0, mat, "dark"))
    # Behind the board: the main chip, the ribbon's connector, the cartridge's, and the battery with its contacts.
    parts.append(slab("chip", -7.0, 6.0, 9.4, 10.6, 49.8, 62.8, mat, "black"))
    parts.append(slab("ribbon", -26.4, -21.6, 9.4, 10.7, 52.0, 66.0, mat, "white"))
    b0, b1 = m["bay"]
    parts.append(slab("connector", b0 + 2.0, b1 - 2.0, 9.4, L.BLOCK_BACK - 1.0, 34.0, 43.4, mat, "black"))
    for x in (m["door"][0] - 4.2, m["door"][1] + 4.2):
        parts.append(slab("lock", x - 2.4, x + 2.4, 9.4, L.BLOCK_BACK - 1.4, 7.0, 21.5, mat, "black"))
    x0, x1 = m["bulge"]
    parts += battery((x0 + x1) / 2, mat)
    parts += [slab("contact", x - 0.6, x + 0.6, 10.0, 21.0, 9.0, 20.4, mat, "metal") for x in (x0 + 5.6, x1 - 5.6)]
    return parts


def battery(x, mat):
    """An AA battery on its side behind the bulge: 50.5 by 14.5 mm, its positive end the last quarter."""
    out, y, z = [], 15.4, 14.7
    for x0, x1, r, swatch in ((x - 24.6, x + 11.0, 7.25, "battery"), (x + 11.0, x + 24.6, 7.25, "battery_end"),
                              (x + 24.6, x + 25.9, 2.6, "metal")):
        rings = [[(px, y + r * math.cos(2 * math.pi * k / 20), z + r * math.sin(2 * math.pi * k / 20)) for k in range(20)]
                 for px in (x0, x1)]
        out.append(coloured(solid("battery", rings, mat), mat, ATLAS, swatch))
    return out


# ---- What's on the shell ----------------------------------------------------------------------------------------------

def surround(m, mat, video):
    """The screen's surround, its window sunk in it, and the window: the video's surface."""
    x0, x1, z0, z1 = m["window"]
    outline = inset(L.smooth_loop(m["surround"]), 0.45)
    hole = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    part = plate("surround", outline, -0.35, 5.5, mat, (hole,))
    bevel(part, 0.25, segments=1, angle=60.0)
    coloured(part, mat, ATLAS, "surround")
    bx0, bx1, bz0, bz1 = L.SURROUND_BOX
    uv = ATLAS.uv("surround", bx1 - bx0, bz1 - bz0)
    paint(part, mat, lambda co: uv(co.x - bx0, bz1 - co.z), lambda c, n, kind: n.y < -0.5)
    paint(part, mat, ATLAS.swatch("black"), lambda c, n, kind: c.y > 0.0 and x0 - 0.1 < c.x < x1 + 0.1
          and z0 - 0.1 < c.z < z1 + 0.1)
    glass = plate("glass", hole, 0.9, 2.0, mat)
    keep_front(glass)
    paint(glass, video, lambda co: ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0)), everywhere)
    return [part, glass]


def domed(name, rings_of, height, round_, mat, swatch):
    """A button standing height out of the face, its edge rounded: rings_of(d) its outline moved d in."""
    rings = [[(x, 1.0, z) for x, z in rings_of(0.0)]]
    for k in range(4):
        a = math.pi / 2 * k / 3
        rings.append([(x, -height + round_ * (1 - math.sin(a)), z) for x, z in rings_of(round_ * (1 - math.cos(a)))])
    part = solid(name, rings, mat)
    drop(part, lambda c, n: n.y > 0.9)
    return coloured(part, mat, ATLAS, swatch)


def leaf(m, name, mat):
    """A button, where it is on the face, and the place it moves from."""
    part = domed("leaf_" + name, lambda d: L.leaf(m, name, -d), L.LEAF["height"], L.LEAF["round"], mat, "leaf")
    x, z = L.leaf_middle(m, name)
    rx, ry, rw, rh = L.top_region(name)
    half = L.TOP / 2 / 6.6
    uv = lambda co: ((rx + (co.x - x + half) / (2 * half) * rw) / L.ATLAS,  # noqa: E731
                     1 - (ry + (z + half - co.z) / (2 * half) * rh) / L.ATLAS)
    paint(part, mat, uv, lambda c, n, kind: n.y < -0.5)
    return smoothed(part, 50.0), Vector((x, 0.0, z))


def pill(m, name, mat):
    x, z = m["pills"][name]
    length, width, height = m["pill"]
    part = domed(name, lambda d: H.stadium(x, z, length - 2 * d, width - 2 * d, n=7), height, 0.9, mat,
                 "power" if name == "power" else "pill")
    return smoothed(part, 50.0), Vector((x, 0.0, z))


def details(m, mat):
    """The sticker on its plate, the screws, the link port in the right end, and the wheel in the bottom or left."""
    x0, x1, z0, z1 = m["sticker"]
    mid, notch = (x0 + x1) / 2 + 2.0, 10.5
    tab = [(mid - notch, z0), (mid - notch + 2.4, z0 + 3.3), (mid + notch - 2.4, z0 + 3.3), (mid + notch, z0)]
    label = plate("sticker", [(x0, z0)] + tab + [(x1, z0), (x1, z1), (x0, z1)], L.BLOCK_BACK - 0.2, L.BLOCK_BACK + 0.12, mat)
    coloured(label, mat, ATLAS, "white")
    uv = ATLAS.uv("sticker", x1 - x0, z1 - z0)
    paint(label, mat, lambda co: uv(x1 - co.x, z1 - co.z), lambda c, n, kind: n.y > 0.9)
    parts = [label]
    for x, z in m["screws"]:
        y = back_depth(m, x)
        parts.append(tube("screw", x, z, 1.7, y - 0.6, y + 0.06, mat, "metal", 14))
        parts.append(slab("slot", x - 1.1, x + 1.1, y, y + 0.14, z - 0.22, z + 0.22, mat, "black"))
        parts.append(slab("slot", x - 0.22, x + 0.22, y, y + 0.14, z - 1.1, z + 1.1, mat, "black"))
    end, (l0, l1) = m["width"] / 2, m["link"]
    parts.append(slab("link", end - 6.0, end - 1.2, 5.8, 9.8, l0, l1, mat, "dark"))
    parts.append(slab("link", end - 5.0, end - 1.1, 6.4, 9.2, l0 + 1.0, l1 - 1.0, mat, "black"))
    for k in range(4):
        zz = l0 + 2.6 + (l1 - l0 - 5.2) * k / 3
        parts.append(slab("pin", end - 5.0, end - 1.0, 7.0, 7.8, zz - 0.5, zz + 0.5, mat, "gold"))
    if "disc" in m:                                        # the Color's contrast wheel, in its left end
        parts.append(tooth_wheel((-end + 4.6, 9.4, 38.0), mat))
    else:                                                  # the WonderSwan's, in its bottom, and its slider's slot
        parts.append(tooth_wheel((33.0, 9.6, 5.7), mat))
        a, b = m["slider"]
        parts.append(slab("slot", -end - 0.1, -end + 3.0, 7.4, 10.8, b - 3.4, a + 3.4, mat, "dark"))
    return parts


def tooth_wheel(at, mat):
    x, y, z = at
    rings = [[(x + r * math.cos(2 * math.pi * k / 24), yy, z + r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
             for yy, r in ((y - 1.4, 4.7), (y + 1.4, 4.7))]
    return coloured(solid("wheel", rings, mat), mat, ATLAS, "black")


def slider(m, mat):
    """The WonderSwan's power switch, in its left end, at OFF."""
    end, (_, off) = m["width"] / 2, m["slider"]
    part = slab("switch", -end - 0.8, -end + 2.0, 7.8, 10.4, off - 2.2, off + 2.2, mat, "pill")
    bevel(part, 0.35, segments=2)
    return smoothed(part), Vector((-end, 9.1, off))


def cartridge(mat):
    """The cartridge standing on its contacts, its foot's middle at its origin, its label to the back (+y)."""
    c = L.CART
    w, h, t, foot = c["width"], c["height"], c["thickness"], c["foot"]
    split = h - c["body"]
    body = box("cartridge", -w / 2, w / 2, -t / 2, t / 2, split, h, mat)
    bevel(body, 0.6, segments=2, angle=40.0)
    base = box("foot", -foot / 2, foot / 2, -t / 2 + 0.7, t / 2 - 0.7, 0.0, split + 0.5, mat)
    part = coloured(join([body, base], "cartridge"), mat, ATLAS, "cart")
    label, plain = ATLAS.uv("label", w, h), ATLAS.uv("plain", w, h)
    paint(part, mat, lambda co: label(w / 2 - co.x, h - co.z), lambda c_, n, kind: n.y > 0.9)
    paint(part, mat, lambda co: plain(co.x + w / 2, h - co.z), lambda c_, n, kind: n.y < -0.9)
    return smoothed(part, 40.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------

def tap(f, f0, hold=2):
    """A press at f0: in over two frames, held, out over three."""
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def pressed(f, what):
    return max([tap(f, f0, hold) for f0, name, hold in L.INPUTS + L.FIRE if name == what] + [0.0])


def cart_pose(f, seat, colour):
    """The cartridge: in over the top, seated through the game, out again."""
    c0, c1, c2, c3 = L.CART_IN
    o0, o1, o2 = L.CART_OUT
    over = L.HEIGHT + 5.0 - seat.z
    if f < c0 or f >= o2:
        return Pose(scale=HIDDEN)
    if f < c1:
        return Pose(x=34.0 * colour, z=over + 3.0, spin=180.0, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, c0, c1 - 1)))
    if f < c2:                                             # the WonderSwan's turns head over heels, the Color's rolls in
        t = smooth(phase(f, c1 + 6, c2 - 2))
        up = over + 3.0 * (1 - t) + 4.0 * math.sin(math.pi * t)
        a, half = 2 * math.pi * t * (1 - colour), L.CART["height"] / 2          # head over heels about its middle
        return Pose(x=34.0 * (1 - t) * colour, y=-half * math.sin(a), z=up + half * (1 - math.cos(a)), spin=180.0 * (1 - t),
                    pitch=-math.degrees(a), roll=-28.0 * math.sin(math.pi * t) * colour)
    if f < c3:
        return Pose(z=over * (1 - ease_in(phase(f, c2, c3))))
    if f < o0:
        return Pose(z=1.0 * math.exp(-(f - c3) / 3.0) * abs(math.sin(math.pi * (f - c3) / 5.0)))
    if f < o1:
        return Pose(z=(over + 6.0) * ease_out(phase(f, o0, o1)))
    return Pose(z=over + 6.0, scale=max(HIDDEN, 1 - ease_in(phase(f, o1, o2 - 2))))


def on_end(degrees, lift=0.0, **more):
    """The console turned by degrees about the line of sight (90: onto its left end), its middle where it was, so that
    it stays in its cell, and lift above that. Its origin is its bottom's middle, at the depth of its middle."""
    a, h = math.radians(degrees), L.HEIGHT
    return Pose(x=h / 2 * math.sin(a), z=h / 2 * (1 - math.cos(a)) + lift, roll=-degrees, **more)


def console_pose(f, colour):
    """The console: a give as the cartridge lands, a crouch, the hop onto its left end (the Color's with a full twirl
    first), a rock with the game's moves, and back onto its feet."""
    t0, t1 = L.TURN
    b0, b1 = L.BACK_UP
    around = 360.0 * colour
    if f < t0 - 6:
        return Pose(squash=wobble(f, L.CART_IN[3], 0.05, 8, 5))
    if f < t0:
        return Pose(squash=0.08 * math.sin(math.pi * phase(f, t0 - 6, t0)))
    if f < t1:
        t = phase(f, t0, t1)
        turn = 90.0 * back_out(t, 1.2) if not colour else 90.0 * smooth(t)
        return on_end(turn, hop(f, t0, t1 - 2, 14.0 + 8.0 * colour), spin=around * smooth(t))
    if f < b0:
        rock = 2.6 * (pressed(f, "left") - pressed(f, "right"))
        return on_end(90.0 + wobble(f, t1, 4.0, 11, 6) + rock * bump(f, L.GAME, L.POWER_OFF[0]), spin=around)
    if f < b1:
        return on_end(90.0 * (1 - smooth(phase(f, b0, b1 - 2))), hop(f, b0, b1 - 2, 9.0), spin=around)
    return Pose(squash=wobble(f, b1 - 2, 0.05, 8, 5), spin=around)


def timeline_of(kind, m, seat):
    colour = 1.0 if "disc" in m else 0.0

    def timeline(f):
        on = smooth(phase(f, *L.POWER_ON)) * (1 - smooth(phase(f, *L.POWER_OFF)))
        poses = {
            kind: console_pose(f, colour),
            "cartridge": cart_pose(f, seat, colour),
            "start": Pose(y=0.9 * tap(f, L.START, 3)),
        }
        for what, name in L.UPRIGHT.items():
            poses["leaf_" + name] = Pose(y=1.1 * pressed(f, what))
        if colour:
            poses["power"] = Pose(y=0.9 * max(tap(f, L.POWER_ON[0], 3), tap(f, L.POWER_OFF[0], 3)))
        else:
            poses["switch"] = Pose(z=(m["slider"][0] - m["slider"][1]) * on)
        return poses

    return timeline


# ---- Main ------------------------------------------------------------------------------------------------------------

def shell_material(mat):
    """The shell's opacity is its print's alpha; Blended is what the glTF exporter writes as alphaMode BLEND."""
    nodes = mat.node_tree.nodes
    mat.node_tree.links.new(nodes["Image Texture"].outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])
    mat.surface_render_method = "BLENDED"


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, kind, out = os.path.abspath(args[0]), args[1], os.path.abspath(args[2])
    m = L.MODELS[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, f"{kind}_{name}.png"))  # noqa: E731
    mats = materials(dict.fromkeys(ROUGHNESS, "#FFFFFF"), ROUGHNESS,
                     dict(case=load("print"), shell=load("shell"), video=load("screen")))
    shell_material(mats["shell"])
    case, clear = mats["case"], mats["shell"]

    outline = L.smooth_loop(m["outline"], 2)
    moving = {("leaf_" + n): leaf(m, n, case) for n in L.UPRIGHT.values()}
    moving["start"] = pill(m, "start", case)
    if "power" in m["pills"]:
        moving["power"] = pill(m, "power", case)
    else:
        moving["switch"] = slider(m, case)
    still = [leaf(m, n, case)[0] for n in L.LEAVES if "leaf_" + n not in moving]
    still += [pill(m, n, case)[0] for n in m["pills"] if n not in moving]
    solids = [smoothed(p, 40.0) for p in insides(m, outline, case) + surround(m, case, mats["video"]) + details(m, case)]
    shells = [smoothed(p, 38.0) for p in (back_shell(m, outline, clear), bulge(m, clear), front_shell(m, outline, clear))]
    fixed = solids + still + shells
    buttons = [obj for obj, _ in moving.values()]
    glass = [o for o in solids if o.name.startswith("glass")]     # it lights itself
    shade([o for o in fixed + buttons if o not in glass], solids + still + buttons, reach=9.0, strength=0.6, rays=48)
    shade(glass, glass, strength=0.0)

    whole = join(fixed, kind)
    middle = Vector((0.0, (L.BLOCK_BACK) / 2, 0.0))        # it turns about the middle of its depth
    whole.data.transform(Matrix.Translation(-middle))
    parts = {}
    for name, (obj, where) in moving.items():
        obj.data.transform(Matrix.Translation(-where))
        parts[name] = (obj, where - middle)
    seat = Vector(L.seat(m))
    cart = cartridge(case)
    shade([cart], [cart], strength=0.0)
    parts["cartridge"] = (cart, seat - middle)
    finish(kind, whole, parts, timeline_of(kind, m, seat), L.LENGTH, TILT_YAW, TILT_PITCH, out, m["name"], shaded=True,
           turns=True)


if __name__ == "__main__":
    main()
