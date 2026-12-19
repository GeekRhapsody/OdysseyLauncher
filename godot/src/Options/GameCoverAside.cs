using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Screens;
using Launcher.App.Ui;
using Launcher.Core.Library;
using Launcher.Core.Media;

namespace Launcher.App.Options;

/// <summary>
/// A game's cover and a few of its facts, read once for its options' screen (spike: Ozone's thumbnail bar) and shown by
/// each tab page's <see cref="GameCoverAside"/>. Everything is read and decoded on the thread pool, as the details screen
/// does (<c>GameDetailsPanel.LoadAsync</c>); <see cref="Changed"/> comes on the main thread once it's there.
/// </summary>
public sealed class GameCover
{
    /// <summary>The cover's longest side, decoded: twice the panel's width, for a window larger than the UI's 1280×800.</summary>
    private const int CoverSide = 512;

    /// <summary>The facts shown, of the details screen's (<see cref="DetailsFormatter.GameFields"/>), in its order.</summary>
    private static readonly HashSet<string> Shown = ["Released", "Genre", "Developer", "Players", "Last played", "Play time"];

    private GameCover(string title) => Title = title;

    /// <summary>Main thread: the cover and the facts came (or it's known there's no cover).</summary>
    public event Action? Changed;

    public string Title { get; }

    public bool Loaded { get; private set; }

    public Texture2D? Texture { get; private set; }

    public IReadOnlyList<(string Label, string Value)> Fields { get; private set; } = [];

    /// <summary>Main thread: starts reading <paramref name="game"/>'s cover and facts.</summary>
    public static GameCover Load(ItemOptions options, GameDetails game)
    {
        ArgumentNullException.ThrowIfNull(options);
        ArgumentNullException.ThrowIfNull(game);
        var cover = new GameCover(game.Title);
        var (library, config, decoder, queue) = (options.Library, options.Settings.Services.Config, options.Ui.Decoder, options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            Texture2D? texture = null;
            IReadOnlyList<(string, string)> fields = [];
            try
            {
                var media = await library.GetShownMediaInfoAsync(game.GameId, CancellationToken.None).ConfigureAwait(false);
                if (media.FirstOrDefault(m => m.Kind == MediaKinds.Cover) is { } front)
                {
                    texture = Thumbnails.Load(library.MediaPath(front.Media.Path), CoverSide, decoder, out _);
                }

                var stats = await library.GetPlayStatsAsync(game.Key, CancellationToken.None).ConfigureAwait(false);
                fields = DetailsFormatter.GameFields(game, stats, config, DateTimeOffset.Now).Where(f => Shown.Contains(f.Label)).ToList();
            }
            catch (Exception e)
            {
                GD.PushWarning($"Options: couldn't read {game.Key.SystemId}/{game.Key.PathKey}'s cover and details: {e.Message}");
            }

            queue.Post(() =>
            {
                (cover.Texture, cover.Fields, cover.Loaded) = (texture, fields, true);
                cover.Changed?.Invoke();
            });
        });
        return cover;
    }
}

/// <summary>
/// The panel at the right of a game's options' tab pages (spike: Ozone's thumbnail bar): its cover in a frame (or "No
/// cover"), its title, and a few facts, from a <see cref="GameCover"/> shared by the screen's pages.
/// </summary>
public sealed partial class GameCoverAside : VBoxContainer
{
    private const float Width = 250;
    private const float CoverHeight = 310;

    private readonly GameCover _cover;
    private readonly TextureRect _image;
    private readonly Label _caption;
    private readonly VBoxContainer _fields;

    public GameCoverAside(GameCover cover)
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

        var title = UiStyle.Label(cover.Title, new LabelSettings { FontSize = UiStyle.RowSize, FontColor = UiStyle.Text }, wrap: true);
        AddChild(title);
        _fields = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
        _fields.AddThemeConstantOverride("separation", 6);
        AddChild(_fields);
        Refresh();
    }

    public override void _EnterTree() => _cover.Changed += Refresh;

    public override void _ExitTree() => _cover.Changed -= Refresh;

    /// <summary>Main thread: what the cover has so far.</summary>
    private void Refresh()
    {
        _image.Texture = _cover.Texture;
        _caption.Text = _cover.Texture is not null ? string.Empty : _cover.Loaded ? "No cover" : string.Empty;
        foreach (var child in _fields.GetChildren())
        {
            _fields.RemoveChild(child);
            child.QueueFree();
        }

        foreach (var (label, value) in _cover.Fields)
        {
            var line = new VBoxContainer { MouseFilter = MouseFilterEnum.Ignore };
            line.AddThemeConstantOverride("separation", 0);
            line.AddChild(UiStyle.Label(label, new LabelSettings { FontSize = UiStyle.HintSize, FontColor = UiStyle.Dim }));
            var text = UiStyle.Label(value, new LabelSettings { FontSize = UiStyle.DetailSize, FontColor = UiStyle.Text }, wrap: true);
            line.AddChild(text);
            _fields.AddChild(line);
        }
    }
}
