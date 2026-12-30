"""The console theme's ZX Spectrum Next system model (godot/themes/console/models/systems/zxnext.glb): the ZX Spectrum Next, its
coloured bars round its right end, with a flat panel on a plain stand behind it, its start-up menu on the screen.

Built in Blender from the real machine's measurements (zxnext_layout.py has them, and the photographs they come from). The top is one
skin carried across the case and down round its right end, its front lip and corners eased, with the lower part set in under it. The four
bars lie on the curl, a hair proud. Each key is a gloss block with a matt pad on it that rises towards its front. The buttons stand out
of the left end, the socket's cover out of the back edge. The grooves, the vents, the sockets, the card slot and the seam are printed:
cut ones would break up in the grid. monitor_stand.py makes the panel's stand. relief.shade() bakes how much of the sky each corner
sees. The printing is one texture drawn by zxnext_print.py, with the glass's still.

The glass's material is `video`: while the card is focused (in the systems grid and on the system's details), the launcher plays the
theme's video for it there (godot/themes/console/videos/zxnext.mp4, drawn by zxnext_video.py), starting it again each time the clip
loops (A6 Card videos); otherwise, and where there's no decoder, it shows its own texture, the start-up menu.

A node tree (card.finish()): the root (the turn to a three-quarter view, TILT_YAW and TILT_PITCH: the right end towards the viewer, the
top tipped up; then the model spec's fit) holding the set; the set holding the four keys the clip presses and RESET.

The `focused` clip (11 s, looping; its timing is zxnext_layout.py's, which the video follows frame for frame): ENTER opens the Browser,
the down key goes to a game (Rotorstorm, which is made up), ENTER loads it and SPACE starts it; the up and down keys fly it and SPACE
fires; then RESET, and the menu again.

Two materials (print, video) and two textures, within the system model budget. Run from the repo root:

    python tools/console-models/zxnext_print.py artifacts/made-up-games artifacts/zxnext
    python tools/console-models/zxnext_video.py artifacts/made-up-games godot/themes/console/videos/zxnext.mp4
    blender -b --factory-startup --python tools/console-models/zxnext.py -- artifacts/zxnext godot/themes/console/models/systems/zxnext.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zxnext_layout as L  # noqa: E402
from amiga import curved, paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import Pose, phase, smooth  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join  # noqa: E402
from monitor_stand import stand  # noqa: E402
from relief import lathe, shade  # noqa: E402
from retro_pc_kit import grid  # noqa: E402

TILT_YAW = -15.0     # degrees about the vertical: its right end comes towards the viewer
TILT_PITCH = 37.0    # degrees about the horizontal: the top tips up towards the viewer
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
P = L.PANEL


def tint(obj, mat, name, keep=None):
    """obj in the swatch `name`, or only the faces keep(centre, normal) accepts."""
    if keep is None:
        return coloured(obj, mat, ATLAS, name)
    paint(obj, mat, ATLAS.swatch(name), lambda c, n, kind: keep(c, n))
    return obj


def printed(obj, mat, region, x0, y1, w, h, place, keep):
    """The faces keep(centre, normal) accepts, printed with a region drawn w x h from (x0, y1), its top left; place(co) gives where a
    corner stands in it. Corners past its edges take its edge."""
    uv = ATLAS.uv(region, w, h)

    def at(co):
        a, b = place(co)
        return uv(min(w, max(0.0, a - x0)), min(h, max(0.0, y1 - b)))
    paint(obj, mat, at, lambda c, n, name: keep(c, n))
    return obj


def from_above(obj, mat, keep):
    return printed(obj, mat, "top", L.LEFT, L.DEPTH, L.UNROLLED - L.LEFT, L.DEPTH, lambda co: (L.unrolled(co.x, co.z), co.y), keep)


# ---- The computer ----------------------------------------------------------------------------------------------------

def across():
    """The skin's sections from the left end to the curl's lower edge: each (x, z, the way out, how far its front edge stands back,
    how far its edge is eased down)."""
    out = []
    r = L.CORNER
    for a, eased in ((0, 0.7), (12, 0.1), (32, 0.0), (52, 0.0), (72, 0.0), (90, 0.0)):
        t = math.sin(math.radians(a))
        out.append((L.LEFT + r * (1 - math.cos(math.radians(a))), L.TOP, (0.0, 1.0), r * (1 - t), eased))
    out += [(x, L.TOP, (0.0, 1.0), 0.0, 0.0) for x in (-120.0, -80.0, -40.0, 0.0, 40.0, 80.0, 115.0)]
    back, up = L.CURL_CORNER
    whole = L.ALONG[-1]
    stops = sorted(set([0.0] + [round(whole * k / 14, 3) for k in range(1, 14)] + [whole - 0.6, whole]))
    for s in stops:
        x, z, out_way = L.curl_at(s)
        t = max(0.0, 1 - (whole - s) / up)
        out.append((x, z, out_way, back * (1 - math.sqrt(1 - t * t)), 0.0))
    return out


def skin(mat):
    """The top: its section, from the front lip to the back, carried across and down round the right end."""
    rings = []
    for x, z, (ox, oz), front, eased in across():
        def at(y, deep):
            return (x - ox * deep, y, z - oz * deep)
        rings.append([at(front, L.SKIN), at(front, 0.9 + eased), at(front + 0.8, eased), at(L.DEPTH - 0.6, eased), at(L.DEPTH, 0.6 + eased),
                      at(L.DEPTH, L.SKIN)])
    part = grid(solid("skin", rings, mat), 24.0, "y")
    tint(part, mat, "wall")
    tint(part, mat, "lip", lambda c, n: c.y < L.CURL_CORNER[0] + 0.5 and n.y < -0.5)    # a lit edge this thin would dot in the grid
    outside = lambda c, n: n.z > 0.5 if c.x < L.FLAT else n.x > 0.05 or n.z > 0.5  # noqa: E731
    from_above(part, mat, lambda c, n: outside(c, n) and abs(n.y) < 0.6)
    return printed(part, mat, "back", -L.RIGHT, L.TOP + 1.0, L.RIGHT - L.LEFT, L.TOP + 1.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.8)


def plan(left, front, right, r, z):
    """The lower part's outline at a height z(y), anticlockwise from its back left."""
    turn = [(left + r - r * math.cos(a), front + r - r * math.sin(a)) for a in (math.radians(v) for v in (0, 30, 60, 90))]
    points = [(left, L.DEPTH - 0.4)] + turn + [(right, front), (right, L.DEPTH - 0.4)]
    return [(x, y, z(y)) for x, y in points]


def under(mat):
    """The lower part: its front and left faces set in from the lip, rounding in to its bottom; its right end inside the curl."""
    w, rings = L.WALL, []

    def floor(y):
        a, b = L.UNDER
        return a + (b - a) * (y - w["y"]) / (L.DEPTH - w["y"])
    for up, side, front in L.UNDERCUT:
        right = L.curl(L.TOP - floor(0.0) - up, "drop") - L.SKIN + 0.4
        rings.append(plan(w["x"] + side, w["y"] + front, right, w["r"], lambda y, up=up: floor(y) + up))
    for z in (16.0, 20.0, L.TOP - L.SKIN + 0.3):
        rings.append(plan(w["x"], w["y"], L.curl(L.TOP - z, "drop") - L.SKIN + 0.4, w["r"], lambda y, z=z: z))
    part = grid(solid("under", rings, mat), 30.0, "xy")
    tint(part, mat, "wall")
    printed(part, mat, "front", L.LEFT, L.TOP, L.RIGHT - L.LEFT, L.TOP, lambda co: (co.x, co.z), lambda c, n: n.y < -0.6)
    printed(part, mat, "left", -L.DEPTH, L.TOP, L.DEPTH, L.TOP, lambda co: (-co.y, co.z), lambda c, n: n.x < -0.72)
    return printed(part, mat, "back", -L.RIGHT, L.TOP + 1.0, L.RIGHT - L.LEFT, L.TOP + 1.0, lambda co: (-co.x, co.z), lambda c, n: n.y > 0.8)


def bars(mat):
    """The four coloured bars: each lies in its groove round the curl, its ends rounded."""
    b, parts = L.BAR, []
    start = L.unrolled(b["x"], L.TOP - L.curl(b["x"]))
    end = L.unrolled(L.curl(b["drop"], "drop"), L.TOP - b["drop"])
    half = b["width"] / 2
    stops = [(0.0, 0.35), (0.5, 0.78), (1.4, 1.0)]
    length = end - start
    inner = [(length * k / 11, 1.0) for k in range(1, 11)]
    spots = stops + [q for q in inner if 2.4 < q[0] < length - 2.4] + [(length - s, w) for s, w in reversed(stops)]
    for name, y in zip(L.BARS, L.GROOVES[1:5]):
        rings = []
        for s, wide in spots:
            x, z, (ox, oz) = L.curl_at(start + s - L.FLAT)
            w = half * wide
            rings.append([(x + ox * d, y + v, z + oz * d) for v, d in ((-w, -0.6), (-w, b["out"] - 0.1), (-w * 0.6, b["out"]), (w * 0.6, b["out"]),
                                                                      (w, b["out"] - 0.1), (w, -0.6))])
        parts.append(tint(solid("bar", rings, mat), mat, name))
    return parts


def fittings(mat):
    """The power light, the cover on the back edge and the buttons that don't move."""
    x, y, r = L.LIGHT
    light = lathe("light", [(r, L.TOP - 0.3), (r, L.TOP + 0.25), (r * 0.6, L.TOP + 0.6), (0.0, L.TOP + 0.7)], mat, 14)
    light.data.transform(Matrix.Translation((x, y, 0.0)))
    from_above(tint(light, mat, "light"), mat, lambda c, n: n.z > 0.3)
    c = L.COVER
    cover = box("cover", *c["x"], c["y"], L.DEPTH + 0.7, c["z"], L.TOP + c["up"], mat)
    bevel(cover, 0.8, 2)
    return [light, tint(cover, mat, "case")] + [button(name, mat) for name in ("drive", "nmi")]


def button(name, mat, at=None):
    """One of the left end's round buttons, about its place or about at."""
    b, y = L.BUTTON, L.BUTTONS[name]
    part = lathe("button", [(b["r"], -1.5), (b["r"], b["out"] - 0.5), (b["r"] - 0.5, b["out"]), (0.0, b["out"])], mat, 16)
    turn = Matrix.Rotation(math.radians(-90.0), 4, "Y")
    part.data.transform(Matrix.Translation(at if at is not None else (L.WALL["x"], y, b["z"])) @ turn)
    return tint(part, mat, name)


# ---- The keys --------------------------------------------------------------------------------------------------------

def pad_z(y, back):
    """How high a pad is at y: it rises from its flat back edge to its front."""
    k = L.KEY
    a, b = back - k["centre"] + k["flat"], back - k["centre"] - k["r"]
    return L.TOP + k["back"] + (k["front"] - k["back"]) * (a - y) / (a - b)


def raised(name, outline, back, mat, inset=0.3):
    """A pad on its key's block: its outline, eased in to a top that slopes."""
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    kx, ky = 1 - 2 * inset / (max(xs) - min(xs)), 1 - 2 * inset / (max(ys) - min(ys))
    low = [(x, y, L.TOP + L.KEY["high"] - 0.3) for x, y in outline]
    rim = [(x, y, pad_z(y, back) - 0.3) for x, y in outline]
    face = [(mx + (x - mx) * kx, my + (y - my) * ky) for x, y in outline]
    return solid(name, [low, rim, [(x, y, pad_z(y, back)) for x, y in face]], mat)


def block(name, outline, mat):
    """A key's gloss block over an outline of straight sides."""
    k = L.KEY
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    top = [(x - math.copysign(k["low"], x - mx), y - math.copysign(k["low"], y - my), L.TOP + k["high"]) for x, y in outline]
    return solid(name, [[(x, y, L.TOP - 0.3) for x, y in outline], [(x, y, L.TOP + k["high"] - k["low"]) for x, y in outline], top], mat)


def pad_outline(x0, x1, middle, steps=12):
    """A pad's plan: a stadium cut flat at its back."""
    r, cut = L.KEY["r"], math.asin(L.KEY["flat"] / L.KEY["r"])
    turn = [cut - (math.pi / 2 + cut) * k / (steps // 2) for k in range(steps // 2 + 1)]
    right = [(x1 - r + r * math.cos(v), middle + r * math.sin(v)) for v in turn]
    return right + [(x0 + x1 - x, y) for x, y in reversed(right)]


def key_solid(key, mat):
    g, s = L.KEY["gap"], L.KEY["side"]
    a, b, low, high = key.x0 + g, key.x1 - g, key.back - L.U + g, key.back - g
    base = tint(block("block", [(a, low), (b, low), (b, high), (a, high)], mat), mat, "block")
    pad = raised("pad", pad_outline(key.x0 + s, key.x1 - s, key.back - L.KEY["centre"]), key.back, mat)
    return finished([base, pad], mat)


def enter_key(mat):
    """ENTER: an L over two rows."""
    g, s = L.KEY["gap"], L.KEY["side"]
    a, b = (L.KEYS_X + v * L.U for v in L.ENTER["x"])
    right, back, r = L.KEYS_X + L.ACROSS * L.U, L.KEYS_Y - L.U, L.KEY["r"]
    step, low = back - L.U, back - 2 * L.U
    base = [tint(block("block", [(p, q), (right - g, q), (right - g, t), (p, t)], mat), mat, "block")
            for p, q, t in ((b + g, low + g, step - g), (a + g, step - g - 0.6, back - g))]
    bottom = low + L.KEY["centre"] - 8.95
    bend = lambda cx, a0, a1: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * t / 5)),  # noqa: E731
                                bottom + r + r * math.sin(math.radians(a0 + (a1 - a0) * t / 5))) for t in range(6)]
    plan_ = ([(a + s + 1.2, back - 5.0), (right - s - 1.4, back - 5.0), (right - s, back - 6.4)] + bend(right - s - r, 0, -90)
             + bend(b + s + r, -90, -180) + [(b + s + 0.6, step - 6.2), (b + s + 1.8, step - 5.0), (a + s - 0.6, step - 5.0), (a + s, step - 4.2)])
    height = lambda y: L.TOP + L.KEY["back"] + (L.KEY["front"] - L.KEY["back"]) * min(1.0, max(0.0, (step - 5.0 - y) / 13.0))  # noqa: E731
    pad = solid("pad", [[(x, y, L.TOP + 1.0) for x, y in plan_], [(x, y, height(y)) for x, y in plan_]], mat)
    return finished(base + [pad], mat)


def finished(parts, mat):
    pad = tint(parts[-1], mat, "rise")
    part = join(parts[:-1] + [pad], "key")
    return smoothed(from_above(part, mat, lambda c, n: n.z > 0.85), 40.0)


PRESSED = dict(up="key_up", down="key_down", space="key_space")


def keyboard(mat):
    """The keys that stay, and the ones the clip presses, by their parts' names."""
    fixed, moving = [], dict(key_enter=enter_key(mat))
    for key in L.keyboard():
        part = key_solid(key, mat)
        if key.name in PRESSED:
            moving[PRESSED[key.name]] = part
        else:
            fixed.append(part)
    return fixed, moving


# ---- The panel -------------------------------------------------------------------------------------------------------

def panel(mat, video):
    """The flat panel on its stand: its frame with the picture sunk in it, the swell behind, its neck and foot, the stand; and its glass."""
    half, low, high, thick = P["half"], P["low"], P["high"], P["thick"]
    middle, (w, h) = P["middle"], P["picture"]
    ring = lambda y, i: [(x, y, z) for x, z in rounded(0.0, (low + high) / 2, 2 * (half - i), high - low - 2 * i, P["r"] - i, 3)]  # noqa: E731
    frame = solid("frame", [ring(0.0, 1.6), ring(1.8, 0.0), ring(thick - 2.0, 0.0), ring(thick, 2.0)], mat)
    boolean(frame, box("sunk", -w / 2 - P["rim"], w / 2 + P["rim"], -5.0, P["recess"], middle - h / 2 - P["rim"], middle + h / 2 + P["rim"], mat))
    grid(frame, 70.0, "xz")
    tint(frame, mat, "panelback")
    printed(frame, mat, "panel", -half, high, 2 * half, high - low, lambda co: (co.x, co.z), lambda c, n: n.y < -0.7)
    tint(frame, mat, "frame", lambda c, n: abs(n.y) < 0.7 and c.y < thick / 2 and not (abs(c.x) < half - 6.0 and low + 8.0 < c.z < high - 6.0))
    tint(frame, mat, "rim", lambda c, n: 0.05 < c.y < P["recess"] - 0.05 and abs(c.x) < half - 6.0 and low + 8.0 < c.z < high - 6.0)
    a, b, deep = P["swell"]
    swell = solid("swell", [[(x, y, z) for x, z in rounded(0.0, middle - 6.0, 2 * a - i, 2 * b - i, 14.0, 3)]
                            for y, i in ((thick - 1.0, 0.0), (thick + deep, 44.0))], mat)
    nx, nd = P["neck"]
    neck = box("neck", -nx, nx, thick + 4.0, thick + 4.0 + nd, 6.0, middle - 60.0, mat)
    fx, fd, fh = P["foot"]
    foot = solid("foot", [[(x, y + P["foot_y"], z) for x, y in rounded(0.0, 0.0, 2 * (fx - i), fd - 2 * i, 24.0 - i, 4)]
                          for z, i in ((0.0, 0.0), (fh - 3.0, 0.0), (fh, 3.0))], mat)
    parts = [frame, tint(swell, mat, "panelback"), tint(neck, mat, "stand"), tint(foot, mat, "stand")]
    glass = curved("glass", w, h, 0.0, lambda u, v: (u, 1.0 - v), video, 1, 1)
    glass.data.transform(Matrix.Translation((0.0, P["recess"] - 0.4, middle)))
    for part in parts + [glass]:
        part.data.transform(Matrix.Translation(L.PANEL_AT))
    x, y, _ = L.PANEL_AT
    shelf = stand(2 * half, fd, L.STAND_HIGH, (x, y + P["foot_y"] - fd / 2), mat)
    return parts + [tint(shelf, mat, "shelf")], glass


# ---- The focused clip ------------------------------------------------------------------------------------------------

def held(f, f0, f1):
    """A key held from f0 to f1: down in two frames, up in three."""
    return smooth(phase(f, f0 - 2, f0)) * (1 - smooth(phase(f, f1, f1 + 3)))


def timeline(f):
    down = -L.KEY["travel"]
    presses = dict(key_enter=[(at, at + 3) for at in (L.BROWSER, L.LOAD)], key_down=[(at, at + 3) for at in L.DOWNS] + L.DIVE,
                   key_up=L.CLIMB, key_space=[(at, at + 3) for at in (L.START,) + L.FIRE])
    poses = {name: Pose(z=down * max(held(f, *span) for span in spans)) for name, spans in presses.items()}
    poses["reset"] = Pose(x=0.9 * held(f, L.RESET, L.RESET + 5))
    return poses


# ---- Main ------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    load = lambda name: bpy.data.images.load(os.path.join(images, name))   # noqa: E731
    m = materials(dict(print="#FFFFFF", video="#FFFFFF"), dict(print=0.5, video=0.6),
                  dict(print=load("zxnext_print.png"), video=load("zxnext_screen.png")))
    mat = m["print"]
    set_, glass = panel(mat, m["video"])
    fixed, moving = keyboard(mat)
    whole = [smoothed(skin(mat), 32.0), smoothed(under(mat), 40.0)] + [smoothed(part, 40.0) for part in bars(mat) + fittings(mat) + set_] + fixed
    parts = {name: (part, Vector()) for name, part in moving.items()}
    parts["reset"] = (smoothed(button("reset", mat), 40.0), Vector())
    for name, (part, _) in parts.items():
        part.name = name
    solids = whole + [spec[0] for spec in parts.values()]
    shade(solids, solids, reach=50.0, strength=0.7, ground=0.0)
    shade([glass], [], strength=0.0)
    finish("zxnext", join(whole + [glass], "zxnext"), parts, timeline, L.LENGTH, TILT_YAW, TILT_PITCH, out, "ZX Spectrum Next", shaded=True)


if __name__ == "__main__":
    main()
