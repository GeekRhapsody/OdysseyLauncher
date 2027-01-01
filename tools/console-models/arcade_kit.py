"""What the arcade cabinets' cards share (naomi.py, model3.py and the cabinets after them), in three files, as Blender's Python has no Pillow and the system's
has no bpy: this one, plain Python, the clip's timing and the print's swatches; arcade_kit_build.py, for Blender, the parts and the 3D play; and
arcade_kit_print.py, for Pillow, the printing and the screens.

A card's own layout module, L in all three, holds its measurements. They read from it: ATLAS, REGIONS, VIEWS, COLOURS and SWATCH_AT (the print);
TOP, BUTTONS, STICKS and COIN (the controls); SCREEN and SCREEN_PX (the tube). naomi_layout.py says what each is.
"""


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def phase(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / (f1 - f0)))


def keyed(points, f):
    """The value at frame f between points of (frame, value), eased from one to the next."""
    if f <= points[0][0]:
        return points[0][1]
    for (f0, a), (f1, b) in zip(points, points[1:]):
        if f <= f1:
            return a + (b - a) * smooth(phase(f, f0, f1))
    return points[-1][1]


def pressed(f, spans):
    """How far down a button is (0 to 1), held over spans, two frames down and three up."""
    return max(smooth(phase(f, a - 2, a)) * (1 - smooth(phase(f, b, b + 3))) for a, b in spans)


def swatch(L, name):
    """The middle of a colour's swatch in the print: each is 32 px square, 28 to a row from SWATCH_AT."""
    k = list(L.COLOURS).index(name)
    return L.SWATCH_AT[0] + 16 + 34 * (k % 28), L.SWATCH_AT[1] + 16 + 34 * (k // 28)
