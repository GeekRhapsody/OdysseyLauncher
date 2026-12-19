using System;
using Godot;
using Launcher.Core.Theming;

namespace Launcher.App.Ui;

/// <summary>
/// One row of a settings list (M7): a button with a title, an optional second line (a path, a status) and a value on
/// the right, and from 2026-10-07 an optional picture before them (a search hit's cover). A (or a click) activates it;
/// a row that can be adjusted also takes left and right (a choice cycled in place, as the default provider is).
/// <para>
/// Spike (the settings screen in mkw-recomp's layout): an on-or-off row shows a switch instead of its value
/// (<see cref="Switch"/>), an ordered choice a slider before it (<see cref="ShowSlider"/>), and a row that opens a
/// choice or a page a chevron at its right (<see cref="Opens"/>, and any other adjustable row). On the settings screen's
/// pages a thin rule runs under each row.
/// </para>
/// </summary>
public sealed partial class SettingRow : Button
{
    private static readonly StringName FocusStyle = "focus";
    private static readonly StyleBoxEmpty NoFocus = new();

    /// <summary>The picture's frame: dark, a thin border, the picture a few pixels in.</summary>
    private static readonly StyleBoxFlat PictureFrame = UiStyle.Keep(MakePictureFrame());

    private readonly HBoxContainer _line;
    private readonly Label _title;
    private readonly Label _detail;
    private readonly Label _value;
    private readonly LabelSettings _valueSettings;
    private readonly LabelSettings _detailSettings;
    private readonly RowSlider _slider = new() { Visible = false };
    private readonly RowSwitch _switch = new() { Visible = false };
    private readonly MenuIconView _chevron = new(MenuIcon.Chevron, MenuRole.Dim, 20) { Visible = false };
    private readonly MenuIconView _check = new(MenuIcon.Check, MenuRole.Accent, 20) { Visible = false };
    private TextureRect? _picture;
    private Label? _pictureCaption;
    private float _pictureHeight;
    private Action<int>? _adjuster;
    private bool _opens;
    private bool _rules;

    public SettingRow(string title, string? detail = null, string? value = null, Action? activated = null)
    {
        FocusMode = FocusModeEnum.All;
        SizeFlagsHorizontal = SizeFlags.ExpandFill;
        ClipContents = true;

        var margins = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore };
        margins.SetAnchorsPreset(LayoutPreset.FullRect);
        margins.AddThemeConstantOverride("margin_left", 16);
        margins.AddThemeConstantOverride("margin_right", 16);
        margins.AddThemeConstantOverride("margin_top", 6);
        margins.AddThemeConstantOverride("margin_bottom", 6);
        AddChild(margins);

        var row = new HBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        row.AddThemeConstantOverride("separation", 16);
        margins.AddChild(row);
        _line = row;

        var text = new VBoxContainer { SizeFlagsHorizontal = SizeFlags.ExpandFill, Alignment = BoxContainer.AlignmentMode.Center, MouseFilter = MouseFilterEnum.Ignore };
        text.AddThemeConstantOverride("separation", 0);
        row.AddChild(text);
        _title = UiStyle.Label(title, new LabelSettings { FontSize = UiStyle.RowSize, FontColor = UiStyle.Text });
        _title.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        _title.ClipText = true;
        text.AddChild(_title);
        _detailSettings = new LabelSettings { FontSize = UiStyle.DetailSize, FontColor = UiStyle.Dim };
        _detail = UiStyle.Label(string.Empty, _detailSettings);
        _detail.TextOverrunBehavior = TextServer.OverrunBehavior.TrimEllipsis;
        _detail.ClipText = true;
        text.AddChild(_detail);

        _valueSettings = new LabelSettings { FontSize = UiStyle.DetailSize + 1, FontColor = UiStyle.Accent };
        _value = UiStyle.Label(string.Empty, _valueSettings);
        _value.HorizontalAlignment = HorizontalAlignment.Right;
        _value.VerticalAlignment = VerticalAlignment.Center;
        _value.SizeFlagsVertical = SizeFlags.Fill;
        row.AddChild(_slider);
        row.AddChild(_value);
        row.AddChild(_switch);
        row.AddChild(_chevron);
        row.AddChild(_check);

        Detail = detail;
        Value = value;
        if (activated is not null)
        {
            Pressed += activated;
        }
    }

    public string Title
    {
        get => _title.Text;
        set => _title.Text = value;
    }

    /// <summary>The second line; null hides it (and makes the row shorter).</summary>
    public string? Detail
    {
        get => _detail.Visible ? _detail.Text : null;
        set
        {
            _detail.Text = value ?? string.Empty;
            _detail.Visible = !string.IsNullOrEmpty(value);
            UpdateHeight();
        }
    }

    public string? Value
    {
        get => _value.Text;
        set => _value.Text = value ?? string.Empty;
    }

    public Color ValueColour
    {
        set => _valueSettings.FontColor = value;
    }

    public Color DetailColour
    {
        set => _detailSettings.FontColor = value;
    }

    /// <summary>On or off, shown as a switch in place of the value; null for a row that isn't one (the value shows).</summary>
    public bool? Switch
    {
        get => _switch.Visible ? _switch.On : null;
        set
        {
            _switch.Visible = value is not null;
            _switch.On = value ?? false;
            _switch.Disabled = Disabled;
            _value.Visible = value is null;
            UpdateChevron();
        }
    }

    /// <summary>The value's place in an ordered choice, as a slider before it: <paramref name="step"/> of <paramref name="steps"/>.</summary>
    public void ShowSlider(int step, int steps)
    {
        _slider.Show(step, steps);
        _slider.Visible = true;
        UpdateChevron();
    }

    /// <summary>The choice in use, in a list of them: a tick at the right (spike, as Ozone's lists mark theirs).</summary>
    public bool Checked
    {
        get => _check.Visible;
        set => _check.Visible = value;
    }

    /// <summary>A, or a click, opens a choice or a page: a chevron shows at the right.</summary>
    public bool Opens
    {
        get => _opens;
        set
        {
            _opens = value;
            UpdateChevron();
        }
    }

    /// <summary>A chevron on a row that opens something, and on one adjusted with left and right that isn't a switch or a slider (a choice).</summary>
    private void UpdateChevron() => _chevron.Visible = _opens || (_adjuster is not null && !_switch.Visible && !_slider.Visible);

    public override void _EnterTree()
    {
        // A rule under each row on the settings screen's pages (spike), found once, from the panel the row is in.
        for (var node = GetParent(); node is not null; node = node.GetParent())
        {
            if (node is UiPanel panel)
            {
                _rules = panel.Screen;
                if (panel is ListPanel list && list.GlidesFocusOf(this))
                {
                    // Its page draws the focus itself, gliding from row to row (spike).
                    AddThemeStyleboxOverride(FocusStyle, NoFocus);
                }

                break;
            }
        }

        UpdateHeight();
    }

    public override void _Draw()
    {
        if (_rules)
        {
            var colour = UiStyle.Faint;
            colour.A *= 0.5f;
            DrawRect(new Rect2(8, Size.Y - 1, Size.X - 16, 1), colour);
        }
    }

    /// <summary>
    /// Puts a picture frame of <paramref name="size"/> before the text (a search hit's cover), the row made tall enough
    /// for it. <see cref="SetPicture"/> fills it; until then it's empty.
    /// </summary>
    public void ShowPicture(Vector2 size)
    {
        if (_picture is not null)
        {
            return;
        }

        var frame = new PanelContainer { CustomMinimumSize = size, SizeFlagsVertical = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore };
        frame.AddThemeStyleboxOverride("panel", PictureFrame);
        _picture = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
            MouseFilter = MouseFilterEnum.Ignore,
        };
        frame.AddChild(_picture);
        _pictureCaption = UiStyle.Label(string.Empty, new LabelSettings { FontSize = UiStyle.HintSize - 2, FontColor = UiStyle.Faint }, wrap: true);
        _pictureCaption.HorizontalAlignment = HorizontalAlignment.Center;
        _pictureCaption.VerticalAlignment = VerticalAlignment.Center;
        frame.AddChild(_pictureCaption);
        _line.AddChild(frame);
        _line.MoveChild(frame, 0);
        _pictureHeight = size.Y;
        UpdateHeight();
    }

    /// <summary>
    /// The picture (<see cref="ShowPicture"/>), or, when <paramref name="texture"/> is null, <paramref name="caption"/>
    /// in its frame ("No cover"). The row doesn't own the texture.
    /// </summary>
    public void SetPicture(Texture2D? texture, string? caption = null)
    {
        if (_picture is null || _pictureCaption is null)
        {
            return;
        }

        _picture.Texture = texture;
        _pictureCaption.Text = texture is null ? caption ?? string.Empty : string.Empty;
    }

    private void UpdateHeight()
    {
        var text = _rules ? (_detail.Visible ? 72 : 56) : _detail.Visible ? 66 : 46;
        CustomMinimumSize = new Vector2(0, Math.Max(text, _pictureHeight + 12));
    }

    private static StyleBoxFlat MakePictureFrame()
    {
        var box = UiStyle.FrameBox();
        box.SetCornerRadiusAll(4);
        box.SetContentMarginAll(3);
        return box;
    }

    /// <summary>Left (−1) or right (+1) on the row; null when it can't be adjusted, and the focus moves instead.</summary>
    public Action<int>? Adjuster
    {
        get => _adjuster;
        set
        {
            _adjuster = value;
            UpdateChevron();
        }
    }

    public bool CanAdjust => Adjuster is not null && !Disabled;

    public void Adjust(int direction) => Adjuster?.Invoke(direction);
}
