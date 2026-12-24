using System;
using Godot;
using Launcher.App.Models;
using Launcher.Core.Models;

namespace Launcher.App.Grid;

public sealed partial class ItemGrid
{
    // ---- Moving parts (A7, 2026-12-24) ---------------------------------------------------------------

    /// <summary>A part's texels in its cell's row of the part-state texture: the three rows of its transform.</summary>
    private const int PartTexels = 3;

    // The cells whose parts the shader moves, by their row of the texture (-1 for a free one). Two are all there can be:
    // the focused one and the one it left, which another focus change puts back to rest at once (UpdateFocus).
    private readonly int[] _partCells = [-1, -1];

    // Where those cells' clips have their models' parts (item.gdshaderinc's part_state).
    private readonly Image _partImage;
    private readonly ImageTexture _partTexture;

    /// <summary>
    /// Once a frame, after the frame's changes of clip: moves on the clips of the cells whose parts the shader moves
    /// (<see cref="ItemTemplate.Parts"/>) and writes where they have them. Their node trees have no meshes: the cell
    /// stays drawn with its template's MultiMesh. Allocates nothing.
    /// </summary>
    private void UpdateParts(float dt)
    {
        var moved = false;
        for (var row = 0; row < _partCells.Length; row++)
        {
            if (_partCells[row] is >= 0 and var cell)
            {
                var scene = _cellScene[cell]!;
                scene.Player?.Advance(dt);
                WriteParts(row, scene);
                moved = true;
            }
        }

        if (moved)
        {
            _partTexture.Update(_partImage);
        }
    }

    private void WriteParts(int row, SceneInstance scene)
    {
        var parts = scene.Template.Parts!;
        for (var p = 0; p < parts.Length; p++)
        {
            var move = scene.Parts![p].GlobalTransform * parts[p].FromMesh;
            var (x, y, z) = (move.Basis.Row0, move.Basis.Row1, move.Basis.Row2);
            _partImage.SetPixel(p * PartTexels, row, new Color(x.X, x.Y, x.Z, move.Origin.X));
            _partImage.SetPixel(p * PartTexels + 1, row, new Color(y.X, y.Y, y.Z, move.Origin.Y));
            _partImage.SetPixel(p * PartTexels + 2, row, new Color(z.X, z.Y, z.Z, move.Origin.Z));
        }
    }

    /// <summary>The cell's row of the part-state texture (one of <see cref="_partCells"/>).</summary>
    private int PartRow(int cell) => _partCells[0] == cell ? 0 : 1;

    /// <summary>
    /// Readies a node tree that only carries its model's clips: it stands where the merged mesh does, apart from the
    /// grid, and its clips move on when the grid does, so its parts are read in the frame they're moved in.
    /// </summary>
    private static Node3D[]? FindParts(ItemTemplate model, Node3D root, AnimationPlayer? player)
    {
        if (model.Parts is not { } parts)
        {
            return null;
        }

        root.TopLevel = true;
        root.Transform = Transform3D.Identity; // Detached, it keeps the place it had in the grid.
        if (player is not null)
        {
            player.CallbackModeProcess = AnimationMixer.AnimationCallbackModeProcess.Manual;
        }

        return Array.ConvertAll(parts, part => root.GetNode<Node3D>(part.Path));
    }
}
