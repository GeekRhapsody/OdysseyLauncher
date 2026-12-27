using Godot;
using Launcher.App.Ui;

namespace Launcher.App.Options;

/// <summary>
/// The panel at the right of a game's options' tab pages (spike: Ozone's thumbnail bar): its cover in a frame (or "No
/// cover"), its title, a few facts, and at the bottom its age rating marks, from the <see cref="GameInfo"/> the screen's
/// pages share.
/// </summary>
public sealed partial class GameCoverAside : VBoxContainer
{
    private const float Width = 250;
    private const float CoverHeight = 310;

    /// <summary>Each age rating mark's height (its width follows its shape), and the gap below them, as the panel's top margin.</summary>
    private const float MarkHeight = 56;
    private const float BottomGap = 18;

    private readonly GameInfo _cover;
    private readonly TextureRect _image;
    private readonly Label _caption;
    private readonly Label _title;
    private readonly VBoxContainer _fields;
    private readonly HFlowContainer _marks;

    public GameCoverAside(GameInfo cover)
    {
        _cover = cover;
        CustomMinimumSize = new Vector2(Width, 0);
        MouseFilter = MouseFilterEnum.Ignore;
        AddThemeConstantOverride("separation", 10);

        var frame = new PanelContainer { CustomMinimumSize = new Vector2(Width, CoverHeight), MouseFilter = MouseFilterEnum.Ignore };
        frame.AddThemeStyleboxOverride("panel", UiStyle.FrameBox());
        AddChild(frame);
        _image = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
            TextureFilter = TextureFilterEnum.LinearWithMipmaps,
            MouseFilter = MouseFilterEnum.Ignore,
        };
        frame.AddChild(_image);
        _caption = UiStyle.Label(string.Empty, new LabelSettings { FontSize = UiStyle.HintSize, FontColor = UiStyle.Faint });
        _caption.HorizontalAlignment = HorizontalAlignment.Center;
        _caption.VerticalAlignment = VerticalAlignment.Center;
        frame.AddChild(_caption);

        _title = UiStyle.Label(cover.Title, new LabelSettings { FontSize = UiStyle.RowSize, FontColor = UiStyle.Text }, wrap: true);
        AddChild(_title);
        _fields = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        _fields.AddThemeConstantOverride("separation", 6);
        AddChild(_fields);
        AddChild(new Control { SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore });
        _marks = new HFlowContainer { MouseFilter = MouseFilterEnum.Ignore };
        _marks.AddThemeConstantOverride("h_separation", 10);
        _marks.AddThemeConstantOverride("v_separation", 10);
        AddChild(_marks);
        AddChild(new Control { CustomMinimumSize = new Vector2(0, BottomGap), MouseFilter = MouseFilterEnum.Ignore });
        Refresh();
    }

    public override void _EnterTree() => _cover.Changed += Refresh;

    public override void _ExitTree() => _cover.Changed -= Refresh;

    /// <summary>Main thread: what the cover has so far.</summary>
    private void Refresh()
    {
        _title.Text = _cover.Title;
        _image.Texture = _cover.Cover;
        _caption.Text = _cover.Cover is not null ? string.Empty : _cover.Loaded ? "No cover" : string.Empty;
        foreach (var child in _fields.GetChildren())
        {
            _fields.RemoveChild(child);
            child.QueueFree();
        }

        foreach (var (label, value) in _cover.KeyFields)
        {
            var line = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
            line.AddThemeConstantOverride("separation", 0);
            line.AddChild(UiStyle.Label(label, new LabelSettings { FontSize = UiStyle.HintSize, FontColor = UiStyle.Dim }));
            var text = UiStyle.Label(value, new LabelSettings { FontSize = UiStyle.DetailSize, FontColor = UiStyle.Text }, wrap: true);
            line.AddChild(text);
            _fields.AddChild(line);
        }

        foreach (var child in _marks.GetChildren())
        {
            _marks.RemoveChild(child);
            child.QueueFree();
        }

        foreach (var mark in _cover.AgeRatingMarks)
        {
            _marks.AddChild(new TextureRect
            {
                Texture = mark,
                CustomMinimumSize = new Vector2(0, MarkHeight),
                ExpandMode = TextureRect.ExpandModeEnum.FitWidthProportional,
                StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
                TextureFilter = TextureFilterEnum.LinearWithMipmaps,
                MouseFilter = MouseFilterEnum.Ignore,
            });
        }
    }
}
