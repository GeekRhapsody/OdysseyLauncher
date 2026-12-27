using System;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Theming;

namespace Launcher.App.Options;

/// <summary>
/// A game's Game tab (spike: it replaced the game's details screen): its screenshot (else its hero art), which its video
/// replaces three seconds after the tab shows, playing on a loop (straight back to its start) while the tab is on top, and
/// under it its description,
/// which up and down scroll once the focus is on it. From the <see cref="GameInfo"/> the game's screen shares.
/// </summary>
public sealed partial class GameOverviewPanel : UiPanel
{
    /// <summary>How long the screenshot shows before the video takes its place.</summary>
    private const double VideoDelaySeconds = 3;

    /// <summary>The picture's share of the column's height against the description's 1 (7 to 3: about 70 %), and its least height.</summary>
    private const float PictureShare = 7f / 3;
    private const float PictureMinHeight = 200;
    private const float ScrollStep = 60;

    private static readonly Hint[] Hints = [new("Scroll", Prompt.UpDown), new("Back", Prompt.Back)];

    private readonly GameInfo _info;
    private readonly UiContext _ui;
    private readonly TextureRect _picture;
    private readonly Label _caption;
    private readonly PanelContainer _text;
    private readonly ScrollContainer _scroll;
    private readonly Label _description;
    private readonly AudioStreamPlayer _sound = new() { Name = "Sound" };
    private VideoPlayback? _video;
    private string? _videoPath;
    private double _shownFor;
    private bool _videoFailed;

    public GameOverviewPanel(UiContext ui, GameInfo info)
        : base(info.Title, new Vector2(1180, 720), PagePlacement())
    {
        _ui = ui;
        _info = info;
        AddChild(_sound);

        var frame = new PanelContainer
        {
            CustomMinimumSize = new Vector2(0, PictureMinHeight),
            SizeFlagsVertical = SizeFlags.ExpandFill,
            SizeFlagsStretchRatio = PictureShare,
            MouseFilter = MouseFilterEnum.Ignore,
        };
        frame.AddThemeStyleboxOverride("panel", UiStyle.FrameBox());
        Body.AddChild(frame);
        _picture = new TextureRect
        {
            ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize,
            StretchMode = TextureRect.StretchModeEnum.KeepAspectCentered,
            TextureFilter = TextureFilterEnum.LinearWithMipmaps,
            MouseFilter = MouseFilterEnum.Ignore,
        };
        frame.AddChild(_picture);
        _caption = UiStyle.Label(string.Empty, new LabelSettings { FontSize = UiStyle.HintSize, FontColor = UiStyle.Faint });
        _caption.HorizontalAlignment = HorizontalAlignment.Center;
        _caption.VerticalAlignment = VerticalAlignment.Center;
        frame.AddChild(_caption);

        // The description: one focusable block that up and down scroll, as the details screen's was.
        _text = new PanelContainer { FocusMode = FocusModeEnum.All, SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Pass };
        _text.AddThemeStyleboxOverride("panel", TextBox(false));
        _text.FocusEntered += () => _text.AddThemeStyleboxOverride("panel", TextBox(true));
        _text.FocusExited += () => _text.AddThemeStyleboxOverride("panel", TextBox(false));
        Body.AddChild(_text);
        _scroll = new ScrollContainer { HorizontalScrollMode = ScrollContainer.ScrollMode.Disabled, FollowFocus = false };
        _text.AddChild(_scroll);
        _description = UiStyle.Label(string.Empty, UiStyle.Body, wrap: true);
        _description.SizeFlagsHorizontal = SizeFlags.ExpandFill;
        _scroll.AddChild(_description);

        SetHints(Hints);
        Refresh();
    }

    public override Control? DefaultFocus => _text;

    public override void _EnterTree() => _info.Changed += Refresh;

    public override void _ExitTree() => _info.Changed -= Refresh;

    public override void OnClosed() => StopVideo();

    public override bool Handle(NavCommand command) =>
        command is NavCommand.Up or NavCommand.Down or NavCommand.PageUp or NavCommand.PageDown
        && GetViewport().GuiGetFocusOwner() == _text
        && Scroll(command);

    /// <summary>
    /// Once a frame while it's on top: the video starts after the delay, then plays, from its start again as it ends (its
    /// last frame showing until the first is back). One that can't play leaves the screenshot, and isn't tried again.
    /// </summary>
    public override void Tick(double delta)
    {
        base.Tick(delta);
        _shownFor += delta;
        if (_video is { } video)
        {
            video.Tick(delta);
            if (video.Error is not null)
            {
                _videoFailed = true;
                StopVideo();
            }
            else if (video.Ended)
            {
                video.Dispose();
                _video = StartVideo();
            }
            else if (video.Texture is { } frame && _picture.Texture != frame)
            {
                _picture.Texture = frame;
            }

            return;
        }

        if (_shownFor >= VideoDelaySeconds && !_videoFailed)
        {
            _video = StartVideo();
        }
    }

    private VideoPlayback? StartVideo() =>
        _info.VideoPath is { } path && _ui.Video is { } decoder ? new VideoPlayback(decoder, path, _sound) : null;

    /// <summary>Main thread: what the game's info has so far; a video that a change replaced or removed stops.</summary>
    private void Refresh()
    {
        if (_videoPath != _info.VideoPath)
        {
            _videoPath = _info.VideoPath;
            _videoFailed = false;
            StopVideo();
        }

        if (_video is null)
        {
            _picture.Texture = _info.Screenshot;
        }

        _caption.Text = _info.Screenshot is not null || !_info.Loaded ? string.Empty : "No screenshot";
        _description.Text = _info.Loaded ? _info.Description ?? "No description yet: scrape the game, or write one on its Metadata tab." : string.Empty;
    }

    /// <summary>The video stops and the screenshot is back; it plays again after the delay.</summary>
    private void StopVideo()
    {
        if (_video is null)
        {
            return;
        }

        _video.Dispose();
        _video = null;
        _picture.Texture = _info.Screenshot;
    }

    private bool Scroll(NavCommand command)
    {
        var bar = _scroll.GetVScrollBar();
        var page = Math.Max(ScrollStep, _scroll.Size.Y - ScrollStep);
        var step = command switch
        {
            NavCommand.Up => -ScrollStep,
            NavCommand.Down => ScrollStep,
            NavCommand.PageUp => -page,
            _ => page,
        };
        var bottom = Math.Max(0, bar.MaxValue - bar.Page);
        _scroll.ScrollVertical = (int)Math.Clamp(_scroll.ScrollVertical + step, 0, bottom);
        return true;
    }

    private static StyleBoxFlat TextBox(bool focused)
    {
        // A row's focus fill would make the whole block a slab of colour: a lighter one is enough for something this big.
        var box = UiStyle.RowBox(UiStyle.Colour(focused ? MenuRole.RowHover : MenuRole.CardPlain));
        box.ContentMarginLeft = box.ContentMarginRight = 18;
        box.ContentMarginTop = box.ContentMarginBottom = 12;
        return box;
    }
}
