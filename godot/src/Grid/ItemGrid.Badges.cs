using System;
using Godot;
using Launcher.App.Theming;
using Launcher.App.Ui;

namespace Launcher.App.Grid;

public sealed partial class ItemGrid
{
    // ---- Badges ---------------------------------------------------------------------------------

    // A game's badges (GameBadges; shaders/badge.gdshader) are a quad at its item's top right front corner that takes
    // the item's transform, so it follows every layout, the scroll and the focus: one MultiMesh, an instance per pool
    // cell. A disc is this share of the items' height, kept between two shares of the view's height so it's readable on
    // small items and doesn't cover big ones, and stands out from the corner by a share of itself.
    private const int BadgeRow = 2;
    private const float BadgeSize = 0.17f;
    private const float BadgeSmallest = 0.032f;
    private const float BadgeBiggest = 0.055f;
    private const float BadgeOverhang = 0.22f;
    private const float BadgeGap = 0.012f;
    private const float BadgeLaunchFadeSeconds = 0.12f;
    private static readonly Shader BadgeShader = GD.Load<Shader>("res://shaders/badge.gdshader");

    // Null for a grid of system cards, which have none. Then per pool cell: its badges, the quad's place on its item,
    // the bob's scale (the item's over the quad's), and the opacity last written.
    private readonly MultiMesh? _badges;
    private readonly MultiMeshInstance3D? _badgeNode;
    private readonly ShaderMaterial? _badgeMaterial;
    private readonly GameBadges[] _cellBadges;
    private readonly Transform3D[] _badgePlace;
    private readonly float[] _badgeBob;
    private readonly float[] _badgeOpacity;
    private bool _showBadges;

    /// <summary>Main thread, once the icons are loaded: whether the games' badges show (<c>[ui] show_badges</c>).</summary>
    public void ShowBadges(bool shown)
    {
        if (_badgeNode is null)
        {
            return;
        }

        _showBadges = shown;
        _badgeNode.Visible = shown;
        _badgeMaterial!.SetShaderParameter(ShaderParams.BadgeStar, BadgeIcons.Favourite is { } star ? star : default(Variant));
        _badgeMaterial.SetShaderParameter(ShaderParams.BadgeCloud, BadgeIcons.Remote is { } cloud ? cloud : default(Variant));
    }

    /// <summary>The badges' one draw: made with the grid, so binding a cell allocates nothing.</summary>
    private static (MultiMesh Badges, MultiMeshInstance3D Node, ShaderMaterial Material) MakeBadges(int cells)
    {
        // Its origin is its top right corner. It's drawn after the see-through cases (A7), which it's in front of.
        var quad = new QuadMesh { Size = new Vector2(BadgeRow, 1), CenterOffset = new Vector3(-BadgeRow / 2f, -0.5f, 0) };
        var badges = GridMultiMesh.Create(quad, cells);
        for (var cell = 0; cell < cells; cell++)
        {
            badges.SetInstanceTransform(cell, Hidden);
        }

        var material = new ShaderMaterial { Shader = BadgeShader, RenderPriority = 1 };
        material.SetShaderParameter(ShaderParams.BadgeStarColour, BadgeIcons.FavouriteColour);
        material.SetShaderParameter(ShaderParams.BadgeCloudColour, BadgeIcons.RemoteColour);
        material.SetShaderParameter(ShaderParams.BadgeDiscColour, BadgeIcons.DiscColour);
        var node = new MultiMeshInstance3D
        {
            Name = "Badges",
            Multimesh = badges,
            MaterialOverride = material,
            CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
            Visible = false,
        };
        return (badges, node, material);
    }

    /// <summary>
    /// The cell's item, its model or its media changed: puts its badges at its corner. After its slots are resolved, as
    /// they shape a box made to its art (<see cref="DrawnSize"/>).
    /// </summary>
    private void UpdateBadges(int cell)
    {
        if (_badges is null)
        {
            return;
        }

        if (_cellBadges[cell] == GameBadges.None)
        {
            _badges.SetInstanceTransform(cell, Hidden);
            return;
        }

        var size = DrawnSize(cell);
        var disc = Math.Clamp(_itemHeight * BadgeSize, _viewHeight * BadgeSmallest / _scale, _viewHeight * BadgeBiggest / _scale)
            / Math.Max(_cellFit[cell], 0.0001f);
        var corner = new Vector3(size.X / 2 + disc * BadgeOverhang, size.Y + disc * BadgeOverhang, size.Z / 2 + BadgeGap);
        _badgePlace[cell] = new Transform3D(Basis.Identity.Scaled(new Vector3(disc, disc, disc)), corner);
        _badgeBob[cell] = 1 / disc;
        PlaceBadges(cell, cell == _focusCell ? _focusDrawn : cell == _previousCell ? _previousDrawn : _cellBase[cell]);
        WriteBadges(cell);
    }

    /// <summary>The cell's item is drawn at <paramref name="item"/>, so its badges go with it.</summary>
    private void PlaceBadges(int cell, Transform3D item)
    {
        if (_cellBadges[cell] != GameBadges.None)
        {
            _badges!.SetInstanceTransform(cell, item * _badgePlace[cell]);
        }
    }

    private void HideBadges(int cell)
    {
        if (_cellBadges[cell] != GameBadges.None)
        {
            _cellBadges[cell] = GameBadges.None;
            _badges!.SetInstanceTransform(cell, Hidden);
        }
    }

    /// <summary>The cell's per-instance data (badge.gdshader), its bob the item's (<see cref="WriteCustom"/>).</summary>
    private void WriteBadges(int cell)
    {
        if (_cellBadges[cell] == GameBadges.None)
        {
            return;
        }

        var bobs = cell != _focusCell && _cellModel[cell]?.HasClip(Core.Models.ModelClip.Idle) != true;
        _badgeOpacity[cell] = BadgeOpacity(cell);
        _badges!.SetInstanceCustomData(cell, new Color((int)_cellBadges[cell], bobs ? _cellPhase[cell] : -1, _badgeBob[cell], _badgeOpacity[cell]));
    }

    /// <summary>Each frame, for the focused item and the one it left: their badges fade as they're inspected or launch.</summary>
    private void FadeBadges(int cell)
    {
        if (_cellBadges[cell] != GameBadges.None && BadgeOpacity(cell) != _badgeOpacity[cell])
        {
            WriteBadges(cell);
        }
    }

    /// <summary>
    /// Out of the way of an inspected item's art, and gone while an item launches and until its clip has blended back: a
    /// case that opens would leave them in the air.
    /// </summary>
    private float BadgeOpacity(int cell)
    {
        if (cell == _previousCell)
        {
            return 1 - _previousInspect;
        }

        if (cell != _focusCell)
        {
            return 1;
        }

        return _launchTime >= 0
            ? Math.Clamp(1 - _launchTime / BadgeLaunchFadeSeconds, 0, 1 - _inspectBlend)
            : Math.Min(1 - _inspectBlend, 1 - _launchSettle / ClipBlendSeconds);
    }

    /// <summary>For the warm-up: one quad in view, faded out with the grid, so its pipeline is compiled (<see cref="BeginWarmUp"/>); or not.</summary>
    private void WarmBadges(bool warm)
    {
        if (_badgeNode is not null)
        {
            _badges!.SetInstanceTransform(0, warm ? new Transform3D(Basis.Identity, new Vector3(0, 0, -2)) : Hidden);
            _badgeNode.Visible = warm || _showBadges;
        }
    }
}
