using System;
using System.Collections.Generic;
using Godot;

namespace Launcher.App.Ui;

/// <summary>
/// A panel whose body is a scrolling column of <see cref="SettingRow"/>s under optional section labels. The column
/// keeps <see cref="ScrollContainer.FollowFocus"/> on, without which Godot's focus search skips the rows scrolled out
/// of view, but its scroll is put right at the end of the frame: Godot scrolls by the focused row's place on screen,
/// which only changes when the container is laid out again, after the frame, so several focus moves in one frame (a
/// page up or down is six) each added their own scroll and overshot, the column jumping about. The scroll kept is
/// worked out from the row's place in the column, which scrolling doesn't change. The same scroll runs when the column's
/// height changes (the status line under it coming or going), which would otherwise leave a row at the bottom half hidden.
/// </summary>
public abstract partial class ListPanel : UiPanel
{
    public static readonly Vector2 PageSize = new(980, 680);

    private readonly ScrollContainer _scroll;
    private readonly HashSet<Label> _sections = [];
    private readonly Callable _scrollToFocus;
    private Viewport? _viewport;
    private Control? _scrollTarget;
    private int _scrollFrom;
    private ulong _scrollFromFrame = ulong.MaxValue;
    private int _rebuildScroll;

    /// <param name="scrolls">
    /// False for a short, fixed list (the power menu): the column never scrolls and the panel grows to fit every row,
    /// since a disabled scroll's minimum height is its content's.
    /// </param>
    /// <remarks>A page (not a dialog) opened while the settings screen is open is one of its pages (<see cref="PanelPlacement.Screen"/>).</remarks>
    protected ListPanel(string title, Vector2? size = null, bool dimBelow = false, bool scrolls = true)
        : base(title, size ?? PageSize, ScreenChrome is not null && !dimBelow ? PanelPlacement.Screen : PanelPlacement.Centre, dimBelow)
    {
        _scroll = new ScrollContainer
        {
            FollowFocus = true,
            HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled,
            VerticalScrollMode = scrolls ? ScrollContainer.ScrollMode.Auto : ScrollContainer.ScrollMode.Disabled,
            SizeFlagsVertical = SizeFlags.ExpandFill,
        };
        Body.AddChild(_scroll);
        _scroll.Resized += OnScrollResized;
        _scrollToFocus = Callable.From(ScrollToFocus);
        Rows = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        Rows.AddThemeConstantOverride("separation", Screen ? 0 : 4);
        _scroll.AddChild(Rows);
    }

    protected VBoxContainer Rows { get; }

    public override Control? DefaultFocus => FirstFocusable(Rows);

    public override void _EnterTree()
    {
        _viewport = GetViewport();
        _viewport.GuiFocusChanged += OnFocusChanged;
    }

    public override void _ExitTree()
    {
        if (_viewport is not null)
        {
            _viewport.GuiFocusChanged -= OnFocusChanged;
            _viewport = null;
        }
    }

    private void OnFocusChanged(Control focused)
    {
        if (!Rows.IsAncestorOf(focused))
        {
            return;
        }

        ScrollToAtFrameEnd(focused);
    }

    /// <summary>
    /// The column got taller or shorter (the status line under it came or went): keeps the focused row in view. A
    /// wrapping status line takes more than one layout pass to settle, the column first too short, then right, so each
    /// pass scrolls again from where the list was before the first.
    /// </summary>
    private void OnScrollResized()
    {
        if (_viewport?.GuiGetFocusOwner() is { } focused && Rows.IsAncestorOf(focused))
        {
            ScrollToAtFrameEnd(focused);
        }
    }

    private void ScrollToAtFrameEnd(Control target)
    {
        var frame = Engine.GetProcessFrames();
        if (frame != _scrollFromFrame)
        {
            // The frame's first move or resize: Godot's follow has scrolled at most once, and rightly, so far.
            _scrollFromFrame = frame;
            _scrollFrom = _scroll.ScrollVertical;
        }

        if (_scrollTarget is null)
        {
            _scrollToFocus.CallDeferred();
        }

        _scrollTarget = target;
    }

    /// <summary>End of the frame: the last focus change's row, scrolled to once, over what Godot's follow did.</summary>
    private void ScrollToFocus()
    {
        var target = _scrollTarget;
        _scrollTarget = null;
        if (target is not null && IsInstanceValid(target) && Rows.IsAncestorOf(target))
        {
            ScrollTo(target, _scrollFrom);
        }
    }

    /// <summary>
    /// Scrolls the least from <paramref name="from"/> that shows all of <paramref name="control"/> (a row under a
    /// section heading shows the heading too, and the first row everything above it). Its place is taken in the column,
    /// which scrolling doesn't move until the container is laid out again.
    /// </summary>
    private void ScrollTo(Control control, int from)
    {
        var top = control.GlobalPosition.Y - Rows.GlobalPosition.Y;
        var bottom = top + control.Size.Y;
        if (control == FirstFocusable(Rows))
        {
            top = 0;
        }
        else if (control.GetParent() == Rows && control.GetIndex() > 0 && Rows.GetChild(control.GetIndex() - 1) is Label heading
            && _sections.Contains(heading))
        {
            top = heading.Position.Y;
        }

        var view = _scroll.Size.Y;
        double scroll = from;
        if (top < scroll || bottom - top > view)
        {
            scroll = top;
        }
        else if (bottom > scroll + view)
        {
            scroll = bottom - view;
        }

        _scroll.ScrollVertical = (int)Math.Round(scroll);
    }

    protected SettingRow AddRow(string title, string? detail = null, string? value = null, Action? activated = null)
    {
        var row = new SettingRow(title, detail, value, activated);
        Rows.AddChild(row);
        return row;
    }

    protected Label AddSection(string text)
    {
        var label = UiStyle.Label(text, UiStyle.Section);
        label.CustomMinimumSize = new Vector2(0, 30);
        label.VerticalAlignment = VerticalAlignment.Bottom;

        // A tab's page whose first section is the tab's own name (a system's Emulator tab): the tab beside it says it.
        label.Visible = !(Rows.GetChildCount() == 0 && Sidebar is { Focusable: true, CurrentTitle: { } tab } && tab == text);
        Rows.AddChild(label);
        _sections.Add(label);
        return label;
    }

    protected Label AddNote(string text, Color? colour = null)
    {
        var label = UiStyle.Label(text, new LabelSettings { FontSize = UiStyle.DetailSize, FontColor = colour ?? UiStyle.Dim }, wrap: true);
        Rows.AddChild(label);
        return label;
    }

    /// <summary>Removes every row, for a page that rebuilds itself; <paramref name="focusedIndex"/> is the focused row's place.</summary>
    protected void ClearRows(out int focusedIndex)
    {
        focusedIndex = -1;
        _rebuildScroll = _scroll.ScrollVertical;
        var owner = GetViewport()?.GuiGetFocusOwner();
        var rows = new List<SettingRow>();
        CollectRows(Rows, rows);
        for (var i = 0; i < rows.Count; i++)
        {
            if (rows[i] == owner)
            {
                focusedIndex = i;
            }
        }

        foreach (var child in Rows.GetChildren())
        {
            Rows.RemoveChild(child);
            child.QueueFree();
        }

        _sections.Clear();
    }

    /// <summary>Focuses the <paramref name="index"/>th row (clamped), after <see cref="ClearRows"/> and a rebuild.</summary>
    protected void FocusRow(int index)
    {
        if (index < 0)
        {
            return;
        }

        var rows = new List<SettingRow>();
        CollectRows(Rows, rows);
        if (rows.Count > 0)
        {
            FocusRebuilt(rows[Math.Min(index, rows.Count - 1)]);
        }
    }

    /// <summary>
    /// Focuses <paramref name="control"/> after <see cref="ClearRows"/> and a rebuild, the list staying where it was
    /// unless the control would be out of view (2026-11-06): moving or turning on a region in the middle of the list
    /// mustn't jump it. Controls added this frame have no place yet, so Godot's follow and ours would scroll to the
    /// top: the scroll is put back and the control scrolled to once it's laid out.
    /// </summary>
    protected void FocusRebuilt(Control control)
    {
        if (Layer?.Top != this)
        {
            // A page rebuilt under another panel gets its focus back from FocusDefault when it's on top again.
            return;
        }

        control.GrabFocus();
        _scroll.ScrollVertical = _rebuildScroll;
        _scrollTarget = null;
        ScrollToLater(control);
    }

    private async void ScrollToLater(Control control)
    {
        await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        if (IsInstanceValid(control) && control.IsInsideTree() && IsInstanceValid(_scroll) && Rows.IsAncestorOf(control))
        {
            ScrollTo(control, _scroll.ScrollVertical);
        }
    }

    /// <summary>Every row under <paramref name="node"/>, in order (rows can sit inside a line with other controls).</summary>
    private static void CollectRows(Node node, List<SettingRow> rows)
    {
        foreach (var child in node.GetChildren())
        {
            if (child is SettingRow row)
            {
                rows.Add(row);
            }
            else
            {
                CollectRows(child, rows);
            }
        }
    }
}
