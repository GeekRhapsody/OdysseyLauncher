using Launcher.App.Screens;
using Launcher.App.Ui;

namespace Launcher.App.Options;

/// <summary>
/// A game's Details tab (spike: with the Game tab, it replaced the game's details screen): "Read the manual" when it has
/// one (<see cref="ManualViewer"/>), then every fact the library has of it (its metadata, its file name's tags, its play
/// history, how it launches, where its data came from, its saves with RomM), a row each, from the screen's <see cref="GameInfo"/>.
/// </summary>
public sealed partial class GameFactsPanel : ListPanel
{
    private readonly UiContext _ui;
    private readonly GameInfo _info;

    public GameFactsPanel(UiContext ui, GameInfo info)
        : base(info.Title)
    {
        _ui = ui;
        _info = info;
        SetHints(CommonHints.ChooseBack);
        Build();
    }

    public override void _EnterTree()
    {
        base._EnterTree();
        _info.Changed += Rebuild;
    }

    public override void _ExitTree()
    {
        base._ExitTree();
        _info.Changed -= Rebuild;
    }

    private void Rebuild()
    {
        ClearRows(out var focused);
        Build();
        FocusRow(focused);
    }

    private void Build()
    {
        if (!_info.Loaded)
        {
            AddNote("Reading…");
            return;
        }

        if (_info.ManualPath is { } manual)
        {
            AddRow("Read the manual", activated: () => Layer.Push(new ManualViewer(_ui, manual, "Manual"))).Opens = true;
        }

        AddSection("Facts");
        foreach (var (label, value) in _info.Fields)
        {
            AddRow(label, value);
        }
    }
}
