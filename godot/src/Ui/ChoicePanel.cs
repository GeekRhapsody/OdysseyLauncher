using System;
using System.Collections.Generic;
using Godot;
using Launcher.App.Navigation;

namespace Launcher.App.Ui;

/// <summary>One option of a <see cref="ChoicePanel"/>.</summary>
public sealed record Choice(string Id, string Title, string? Detail = null);

/// <summary>
/// Picks one of a list (M7): a theme, a system's emulator, the default provider. The current choice is ticked and
/// focused first; A picks, B leaves it as it was. A <c>note</c> under the choices says more than the subtitle's one line
/// can (2026-12-01: what the media clean-up found). On a tabbed screen (spike) it's a page of the screen, its title the
/// heading, as Ozone opens a list in place; elsewhere a dialog over the panel below.
/// </summary>
public sealed partial class ChoicePanel : ListPanel
{
    private static readonly Hint[] Hints = [new("Choose", Prompt.Accept), new("Keep as it is", Prompt.Back)];

    private readonly Action<Choice> _chosen;
    private SettingRow? _current;

    public ChoicePanel(string title, string? subtitle, IReadOnlyList<Choice> choices, string? currentId, Action<Choice> chosen, string? note = null)
        : base(title, new Vector2(820, 640), dimBelow: ScreenChrome is null)
    {
        _chosen = chosen;
        Subtitle = subtitle;
        foreach (var choice in choices)
        {
            var row = AddRow(choice.Title, choice.Detail, null, () =>
            {
                Close();
                _chosen(choice);
            });
            if (choice.Id == currentId)
            {
                row.Checked = true;
                _current = row;
            }
        }

        if (note is not null)
        {
            AddNote(note);
        }

        SetHints(Hints);
    }

    public override Control? DefaultFocus => _current ?? base.DefaultFocus;
}
