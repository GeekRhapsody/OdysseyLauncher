using System;
using System.Collections.Generic;
using Godot;
using Launcher.App.Navigation;
using Launcher.Core.Theming;

namespace Launcher.App.Ui;

/// <summary>
/// Hosts the settings screens and their dialogs (M7) as a stack of <see cref="UiPanel"/>s over the dimmed grid, and
/// drives them: once a frame it polls <see cref="NavInput"/> (the same commands and repeat as the grids) and gives the
/// top panel the command, then does what's left itself: moves the focus with <see cref="Control.FindValidFocusNeighbor"/>,
/// presses the focused button, goes back. Panels under the top one can't take focus or clicks. The mouse works
/// through Godot's own GUI events; Godot's keyboard and gamepad navigation actions are emptied (NavInput), so
/// nothing moves twice. While the stack is empty, the layer is hidden and costs nothing.
/// </summary>
public sealed partial class UiLayer : CanvasLayer
{
    /// <summary>Rows a page up or down moves the focus in a list of rows.</summary>
    public const int PageRows = 6;

    /// <summary>How much of the dimming is left under a panel that keeps the grid in view (<see cref="UiPanel.KeepsGrid"/>).</summary>
    private const float LightDim = 0.4f;

    private readonly List<UiPanel> _stack = [];
    private readonly NavInput _input = new();
    private readonly ColorRect _dim;

    /// <summary>Black under the dimming while the settings screen is open (spike), so no page of it shows the grid.</summary>
    private readonly ColorRect _backdrop;

    public UiLayer()
    {
        Name = "Ui";
        Layer = 4;
        Visible = false;
        _backdrop = new ColorRect { Color = Colors.Black, MouseFilter = Control.MouseFilterEnum.Stop, Visible = false };
        _backdrop.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_backdrop);
        _dim = new ColorRect { Color = UiStyle.Colour(MenuRole.Scrim), MouseFilter = Control.MouseFilterEnum.Stop };
        _dim.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        AddChild(_dim);
        UiStyle.Follow(this);
    }

    /// <summary>The first panel opened: the grid's input and overlay step aside.</summary>
    public event Action? Opened;

    /// <summary>The last panel closed: the grid has the input again.</summary>
    public event Action? AllClosed;

    /// <summary>A panel was pushed or popped, so <see cref="Top"/> may be another.</summary>
    public event Action? TopChanged;

    public bool IsOpen => _stack.Count > 0;

    public UiPanel? Top => _stack.Count > 0 ? _stack[^1] : null;

    /// <summary>The menus' sounds (spike, as the Switch's), once the warm-up has made them; null until then.</summary>
    public UiSounds? Sounds { get; set; }

    /// <summary>True while input is blocked for the whole app (a game running).</summary>
    public Func<bool>? Blocked { get; set; }

    /// <summary>Shows <paramref name="panel"/> on top, focused. Main thread.</summary>
    public void Push(UiPanel panel)
    {
        // A page of a tabbed screen comes in from the right over another of its pages, and fades in as the screen opens.
        panel.PlayEntrance(Top is { Screen: true } && !panel.IsDialog ? 1 : 0);
        if (Top is { } below)
        {
            below.LastFocus = GetViewport().GuiGetFocusOwner() is { } owner && below.IsAncestorOf(owner) ? owner : below.LastFocus;
            below.FocusBehaviorRecursive = Control.FocusBehaviorRecursiveEnum.Disabled;
            below.MouseBehaviorRecursive = Control.MouseBehaviorRecursiveEnum.Disabled;
            if (!panel.IsDialog)
            {
                below.Visible = false;
            }
        }

        panel.Layer = this;
        // A tabbed screen's pages are opaque: black under them, and no dimming, which one frame of a tab switch drew over the page.
        _backdrop.Visible = UiPanel.ScreenChrome is not null;
        _dim.Visible = !_backdrop.Visible;
        _stack.Add(panel);
        _dim.SelfModulate = new Color(1, 1, 1, _stack[0].KeepsGrid ? LightDim : 1);
        AddChild(panel);
        if (!Visible)
        {
            Visible = true;
            Opened?.Invoke();
        }
        _input.Reset();
        Callable.From(panel.FocusDefault).CallDeferred();
        TopChanged?.Invoke();
    }

    /// <summary>
    /// Puts <paramref name="panel"/> in <paramref name="old"/>'s place on the stack and frees <paramref name="old"/>, with
    /// no Opened or AllClosed between them: the settings screen's tabs swapping their pages (spike). Main thread.
    /// </summary>
    public void Replace(UiPanel old, UiPanel panel)
    {
        var index = _stack.IndexOf(old);
        if (index < 0)
        {
            return;
        }

        panel.Layer = this;
        _stack[index] = panel;
        var at = old.GetIndex();
        RemoveChild(old);
        old.OnClosed();
        old.QueueFree();
        AddChild(panel);
        if (panel.GetIndex() != at)
        {
            MoveChild(panel, at);
        }
        if (Top == panel)
        {
            panel.PlayEntrance(0);

            // The input isn't reset: a held direction goes on through the tabs.
            Callable.From(panel.FocusDefault).CallDeferred();
            TopChanged?.Invoke();
        }
        else
        {
            panel.Visible = false;
            panel.FocusBehaviorRecursive = Control.FocusBehaviorRecursiveEnum.Disabled;
            panel.MouseBehaviorRecursive = Control.MouseBehaviorRecursiveEnum.Disabled;
        }
    }

    /// <summary>Takes <paramref name="panel"/> (and anything above it) off the stack and frees it.</summary>
    public void Pop(UiPanel panel)
    {
        var index = _stack.IndexOf(panel);
        if (index < 0)
        {
            return;
        }

        // Only a page closing over a page slides the one under back in; a dialog closing leaves it where it is.
        var closingPage = !panel.IsDialog;
        for (var i = _stack.Count - 1; i >= index; i--)
        {
            var closing = _stack[i];
            _stack.RemoveAt(i);
            RemoveChild(closing);
            closing.OnClosed();
            closing.QueueFree();
        }

        _input.Reset();
        if (Top is { } top)
        {
            if (top.Screen && !top.IsDialog && closingPage)
            {
                top.PlayEntrance(-1);
            }

            top.Visible = true;
            top.FocusBehaviorRecursive = Control.FocusBehaviorRecursiveEnum.Inherited;
            top.MouseBehaviorRecursive = Control.MouseBehaviorRecursiveEnum.Inherited;
            top.OnRevealed();
            Callable.From(top.FocusDefault).CallDeferred();
            TopChanged?.Invoke();
            return;
        }

        Visible = false;
        GetViewport().GuiReleaseFocus();
        UiPanel.ScreenChrome = null;
        UiPanel.ScreenHeading = UiPanel.DefaultHeading;
        AllClosed?.Invoke();
        TopChanged?.Invoke();
    }

    /// <summary>Closes every panel.</summary>
    public void CloseAll()
    {
        if (_stack.Count > 0)
        {
            Pop(_stack[0]);
        }
    }

    /// <summary>Menu: every panel closes, but for one that only a choice closes (the start-up picker, P2) and those below it.</summary>
    private void CloseToPinned()
    {
        for (var i = _stack.Count - 1; i >= 0; i--)
        {
            if (_stack[i].Pinned)
            {
                if (i + 1 < _stack.Count)
                {
                    Pop(_stack[i + 1]);
                }

                return;
            }
        }

        CloseAll();
    }

    /// <summary>Main thread, once a frame (called by Main, before the grids).</summary>
    public void Update(double delta)
    {
        if (Top is not { } top)
        {
            return;
        }

        top.Tick(delta);
        var command = _input.Poll(delta, Blocked?.Invoke() ?? false, keyboard: !top.CapturesKeyboard);
        if (command != NavCommand.None)
        {
            Run(command);
        }
    }

    /// <summary>One command to the top panel, from the controller or keyboard, or from <c>--nav-script</c>.</summary>
    public void Run(NavCommand command)
    {
        if (Top is not { } top || top.Handle(command))
        {
            return;
        }

        var focused = GetViewport().GuiGetFocusOwner();
        if (focused is null || !top.IsAncestorOf(focused))
        {
            top.FocusDefault();
            if (command is NavCommand.Up or NavCommand.Down or NavCommand.Left or NavCommand.Right)
            {
                return;
            }

            focused = GetViewport().GuiGetFocusOwner();
        }

        var before = focused;
        var adjustable = focused is SettingRow { CanAdjust: true };
        switch (command)
        {
            case NavCommand.Up:
                Move(top, focused, Side.Top);
                break;
            case NavCommand.Down:
                Move(top, focused, Side.Bottom);
                break;
            case NavCommand.Left:
                if (focused is SettingRow { CanAdjust: true } left)
                {
                    left.Adjust(-1);
                }
                else
                {
                    Move(top, focused, Side.Left);
                }

                break;
            case NavCommand.Right:
                if (focused is SettingRow { CanAdjust: true } right)
                {
                    right.Adjust(1);
                }
                else
                {
                    Move(top, focused, Side.Right);
                }

                break;
            case NavCommand.PageUp or NavCommand.PageDown:
                for (var i = 0; i < PageRows && focused is not null; i++)
                {
                    focused = Move(top, focused, command == NavCommand.PageUp ? Side.Top : Side.Bottom);
                }

                break;
            case NavCommand.First:
                UiPanel.FirstFocusable(Region(top, focused))?.GrabFocus();
                break;
            case NavCommand.Last:
                UiPanel.LastFocusable(Region(top, focused))?.GrabFocus();
                break;
            case NavCommand.Accept:
                if (focused is BaseButton { Disabled: false } button)
                {
                    button.EmitSignal(BaseButton.SignalName.Pressed);
                }

                break;
            case NavCommand.Back:
                GoBack(top, focused);
                break;
            case NavCommand.Menu:
                CloseToPinned();
                break;
        }

        PlaySound(command, before, adjustable);
    }

    /// <summary>
    /// The command's sound (spike): OK for A on a button, Back for B and Menu, and the tock for a move that took the focus
    /// somewhere or a value that was adjusted; nothing for a move blocked at an edge.
    /// </summary>
    private void PlaySound(NavCommand command, Control? before, bool adjustable)
    {
        if (Sounds is not { } sounds)
        {
            return;
        }

        switch (command)
        {
            case NavCommand.Accept when before is BaseButton { Disabled: false }:
                sounds.Accept();
                break;
            case NavCommand.Back or NavCommand.Menu:
                sounds.Back();
                break;
            case NavCommand.Left or NavCommand.Right when adjustable:
                sounds.Tock();
                break;
            case NavCommand.Up or NavCommand.Down or NavCommand.Left or NavCommand.Right or NavCommand.PageUp or NavCommand.PageDown
                or NavCommand.First or NavCommand.Last when GetViewport().GuiGetFocusOwner() != before:
                sounds.Tock();
                break;
        }
    }

    /// <summary>B or Escape: in a settings tab's page (spike), back to its tab first, which closes the settings from there.</summary>
    private static void GoBack(UiPanel top, Control? focused)
    {
        if (top.Sidebar is { Focusable: true } sidebar && focused is not null && !sidebar.IsAncestorOf(focused))
        {
            top.ContentFocus = focused;
            sidebar.FocusTab();
            return;
        }

        top.GoBack();
    }

    /// <summary>Moves the focus to the neighbour on <paramref name="side"/> inside the top panel; returns the new focus.</summary>
    private static Control? Move(UiPanel top, Control? from, Side side)
    {
        if (from is null)
        {
            return null;
        }

        var next = from.FindValidFocusNeighbor(side);
        if (next is null || !top.IsAncestorOf(next))
        {
            return from;
        }

        if (top.Sidebar is { Focusable: true } sidebar && sidebar.IsAncestorOf(from) != sidebar.IsAncestorOf(next))
        {
            return CrossSidebar(top, sidebar, from, side);
        }

        next.GrabFocus();
        return next;
    }

    /// <summary>
    /// A move between a tab's page and the tabs beside it (spike): only sideways, onto the current tab (the tab nearest
    /// the focus would select another) or back where the focus was in the page; up and down stay on their side.
    /// </summary>
    private static Control? CrossSidebar(UiPanel top, TabSidebar sidebar, Control from, Side side)
    {
        if (side == Side.Left && !sidebar.IsAncestorOf(from))
        {
            top.ContentFocus = from;
            sidebar.FocusTab();
        }
        else if (side == Side.Right && sidebar.IsAncestorOf(from))
        {
            top.FocusContent();
        }
        else
        {
            return from;
        }

        return top.GetViewport().GuiGetFocusOwner();
    }

    /// <summary>Where First and Last go: the tabs while they have the focus, the page's own controls on a settings page, else the panel.</summary>
    private static Control Region(UiPanel top, Control? focused) => top.Sidebar switch
    {
        { } sidebar when focused is not null && sidebar.IsAncestorOf(focused) => sidebar,
        not null => top.ContentRoot,
        _ => top,
    };
}
