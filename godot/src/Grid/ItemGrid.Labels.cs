using System;
using Godot;

namespace Launcher.App.Grid;

public sealed partial class ItemGrid
{
    // ---- Labels ---------------------------------------------------------------------------------

    // A grid with labels (GridLayout.Labels): the room under each row for its items' labels, as a share of the view's
    // height (two lines of Screens/GridLabels.cs's text in the overlay's 800-pixel base), the same on screen whatever the
    // items' size (times OverlayScale); the gap between an item's foot and its label, over the items' height; and the rows' spacing over the
    // items' height, less than the grid's since the labels' room parts the rows too.
    public const float LabelRoom = 0.064f;
    private const float LabelGap = 0.03f;
    private const float LabelledPitchYFactor = 1.18f;

    // The labels under the items (GridLayout.Labels; Screens/GridLabels.cs draws them in the overlay): whether the bound
    // layout has them, each cell's title, where its label's top middle shows (shares of the view's width and height from
    // its top left), its scale (1 at rest; the grid's zoom and depth in transitions), and a count that changes whenever
    // any label's title, place or focus may have.
    private bool _labels;
    private readonly string?[] _cellTitle;
    private readonly Vector2[] _labelAt;
    private readonly float[] _labelScale;
    private int _labelsVersion;

    // Where the focused item and the one it left are drawn this frame (in the grid's root), and the screen they cover,
    // which the labels leave to them (Screens/GridLabels.cs).
    private Transform3D _focusDrawn;
    private Transform3D _previousDrawn;
    private Projection _focusedCover = NoCover;
    private Projection _previousCover = NoCover;

    /// <summary>A cover of nothing (shaders/grid_label.gdshader): its own label's share down is below the screen's top.</summary>
    private static readonly Projection NoCover = new(new Vector4(0, 0, 0, -1), Vector4.Zero, Vector4.Zero, Vector4.Zero);

    /// <summary>Whether the bound layout shows each item's title under it (<see cref="GridLayout.Labels"/>).</summary>
    public bool HasLabels => _labels && _source is not null;

    /// <summary>Changes whenever a label's title, place or focus may have (each frame the grid moves, and not otherwise).</summary>
    public int LabelsVersion => _labelsVersion;

    /// <summary>A column's width at rest, as a share of the view's width: a label's.</summary>
    public float LabelWidth => _pitchX * _scale / (_viewHeight * _viewAspect);

    /// <summary>The room under each row for its labels, as a share of the view's height.</summary>
    public float LabelRoomShare => LabelRoom * OverlayScale;

    /// <summary>
    /// Where the focused item, and the one it left (easing back), show, as shaders/grid_label.gdshader takes it: the
    /// labels hide there, so an item that grows over another's label draws over it.
    /// </summary>
    public Projection FocusedCover => _focusedCover;

    /// <inheritdoc cref="FocusedCover"/>
    public Projection PreviousCover => _previousCover;

    /// <summary>
    /// The cell's label, if the layout has labels and the cell is bound: its title, where its top middle shows (shares of
    /// the view's width and height from its top left), its scale (1 at rest), and whether its item is focused.
    /// </summary>
    public bool TryGetLabel(int cell, out string title, out Vector2 at, out float scale, out bool focused)
    {
        title = _cellTitle[cell] ?? string.Empty;
        at = _labelAt[cell];
        scale = _labelScale[cell];
        focused = cell == _focusCell;
        return _labels && _cellItem[cell] >= 0;
    }

    /// <summary>
    /// A grid with labels: each bound cell's label goes under its item's foot, as the camera shows it. The focused item
    /// (and the one it left, easing back) grows and comes nearer, so its label moves down out of its way. Counts a change
    /// only when a label moved. Allocates nothing.
    /// </summary>
    private void UpdateLabels()
    {
        if (!_labels)
        {
            return;
        }

        var moved = false;
        var gap = _itemHeight * LabelGap;
        for (var cell = 0; cell < _maxCells; cell++)
        {
            if (_cellItem[cell] < 0)
            {
                continue;
            }

            var foot = FlatOrigin(cell);
            foot.Y -= gap;
            var at = Project(foot, out var nearer);
            var blend = cell == _focusCell ? _focusBlend : cell == _previousCell ? _previousBlend : 0;
            if (blend > 0)
            {
                var focused = FocusedFoot(cell, blend, cell == _focusCell ? _inspectBlend : _previousInspect);
                focused.Y -= gap;
                at.Y = Math.Max(at.Y, Project(focused, out _).Y);
            }

            var scale = _zoom * nearer;
            if (at != _labelAt[cell] || scale != _labelScale[cell])
            {
                _labelAt[cell] = at;
                _labelScale[cell] = scale;
                moved = true;
            }
        }

        if (moved)
        {
            _labelsVersion++;
        }

        _focusedCover = CoverOf(_focusCell, _focusDrawn);
        _previousCover = CoverOf(_previousCell, _previousDrawn);
    }

    /// <summary>
    /// Where a focused item (or one easing back), drawn at <paramref name="transform"/>, shows, for shaders/grid_label.gdshader
    /// (which says how it's laid out): the camera's ray through a point on screen, taken into the item's box as a unit
    /// box, and the share down from which its own label shows, which it never covers; with no cell, it covers nothing.
    /// Only these two items outgrow their cells, so only they can cover another's label.
    /// </summary>
    private Projection CoverOf(int cell, Transform3D transform)
    {
        if (cell < 0 || _cellItem[cell] < 0)
        {
            return NoCover;
        }

        // The view's world (Project's) to the grid's root, to the item, to its box: the model stands on its origin,
        // centred on its vertical (docs/THEMING.md's model spec).
        var rootScale = _scale * _zoom;
        var size = DrawnSize(cell);
        var toRoot = new Transform3D(Basis.Identity.Scaled(Vector3.One / rootScale), -_rootOrigin / rootScale);
        var toBox = Transform3D.Identity.Scaled(Vector3.One / size.Max(new Vector3(0.0001f, 0.0001f, 0.0001f))) * transform.AffineInverse() * toRoot;

        // A point on screen meets the grid's plane (z = 0, the view's height tall) on the camera's ray.
        var wide = _viewHeight * _viewAspect;
        var across = toBox.Basis * new Vector3(wide, 0, 0);
        var down = toBox.Basis * new Vector3(0, -_viewHeight, 0);
        var topLeft = toBox * new Vector3(-wide / 2, _viewHeight / 2, 0);
        var camera = toBox * new Vector3(0, 0, _cameraDistance);
        return new Projection(
            new Vector4(across.X, across.Y, across.Z, _labelAt[cell].Y),
            new Vector4(down.X, down.Y, down.Z, 0),
            new Vector4(topLeft.X, topLeft.Y, topLeft.Z, 0),
            new Vector4(camera.X, camera.Y, camera.Z, 0));
    }

    /// <summary>
    /// The foot of a focused item (or of one easing back), as <see cref="FocusTransform"/> draws it but without the
    /// player's turn or a launch: lower by its growth, and lifted towards the camera.
    /// </summary>
    private Vector3 FocusedFoot(int cell, float blend, float inspect)
    {
        var eased = blend * blend * (3 - 2 * blend);
        var inspected = inspect * inspect * (3 - 2 * inspect);
        var scale = 1 + (_focusScale - 1) * eased * (1 - inspected);
        var rest = _cellBase[cell].Origin;
        return new Vector3(rest.X, rest.Y + HalfHeight(cell) * _cellCurve[cell] * (1 - scale), rest.Z + _focusLift * eased * (1 - inspected));
    }

    /// <summary>
    /// Where a point in the grid's root shows, as shares of the view's width and height from its top left, through the
    /// camera (Main's: on the z axis, <see cref="_cameraDistance"/> from the grid's plane, whose height the view's is);
    /// <paramref name="nearer"/> is how much bigger its depth draws it than the plane would.
    /// </summary>
    private Vector2 Project(Vector3 local, out float nearer)
    {
        var world = _rootOrigin + local * (_scale * _zoom);
        nearer = _cameraDistance / Math.Max(_cameraDistance - world.Z, 0.01f);
        return new Vector2(0.5f + world.X * nearer / (_viewHeight * _viewAspect), 0.5f - world.Y * nearer / _viewHeight);
    }
}
