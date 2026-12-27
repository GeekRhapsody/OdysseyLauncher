using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.App.Screens;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Romm;

namespace Launcher.App.Options;

/// <summary>
/// What a game's screen shows of it (spike: the tabs that replaced its details screen), read when the screen opens, and
/// again when the game changes while it's open (a scrape, an edit, a new image), and shared by its pages: the cover and
/// a few facts (<see cref="GameCoverAside"/>), the screenshot, video and description (the Game tab, <see cref="GameOverviewPanel"/>), and every fact with the manual (the Details tab, <see cref="GameFactsPanel"/>).
/// Everything is read and decoded on the thread pool; <see cref="Changed"/> comes on the main thread each time it's there.
/// </summary>
public sealed class GameInfo
{
    /// <summary>The cover's longest side, decoded: twice the panel's width, for a window larger than the UI's 1280×800.</summary>
    private const int CoverSide = 512;

    /// <summary>The screenshot's longest side, decoded: the Game tab shows it about 600 wide at 1280×800.</summary>
    private const int ScreenshotSide = 1280;

    /// <summary>The age rating marks (tools/age-ratings/): <c>&lt;board&gt;/&lt;rating&gt;.png</c>, as <see cref="AgeRatings"/> names them.</summary>
    private const string RatingsFolder = "res://ratings/";

    /// <summary>The longest the screen waits for a RomM game's art (A5 RomM, "Art on demand"), as the details screen did.</summary>
    private static readonly TimeSpan RommArtWait = TimeSpan.FromSeconds(3);

    /// <summary>The facts the cover panel shows, of <see cref="DetailsFormatter.GameFields"/>, in its order.</summary>
    private static readonly HashSet<string> KeyFieldLabels = ["Released", "Genre", "Developer", "Players", "Last played", "Play time"];

    private readonly ItemOptions _options;
    private readonly GameKey _key;

    /// <summary>The latest read's number: one that a later read, or the screen closing, overtook is dropped.</summary>
    private int _generation;

    private GameInfo(ItemOptions options, GameDetails game)
    {
        _options = options;
        _key = game.Key;
        Title = game.Title;
    }

    /// <summary>Main thread: everything came (or it's known what isn't there), or came again after a change.</summary>
    public event Action? Changed;

    public string Title { get; private set; }

    public bool Loaded { get; private set; }

    public Texture2D? Cover { get; private set; }

    /// <summary>The screenshot, else the hero art: the Game tab's picture.</summary>
    public Texture2D? Screenshot { get; private set; }

    public string? VideoPath { get; private set; }

    public string? ManualPath { get; private set; }

    public string? Description { get; private set; }

    /// <summary>Every fact of the game (<see cref="DetailsFormatter.GameFields"/>), for the Details tab.</summary>
    public IReadOnlyList<(string Label, string Value)> Fields { get; private set; } = [];

    /// <summary>The few the cover panel shows.</summary>
    public IReadOnlyList<(string Label, string Value)> KeyFields { get; private set; } = [];

    /// <summary>The marks of its age ratings for the scraping regions' boards (<see cref="AgeRatings.ForRegions"/>), for the cover panel. Shared: never dispose one.</summary>
    public IReadOnlyList<Texture2D> AgeRatingMarks { get; private set; } = [];

    /// <summary>
    /// Main thread: starts reading <paramref name="game"/>'s art, play history and saves, and follows its changes until
    /// the layer's last panel closes. Call it before the screen opens.
    /// </summary>
    public static GameInfo Load(ItemOptions options, GameDetails game)
    {
        ArgumentNullException.ThrowIfNull(options);
        ArgumentNullException.ThrowIfNull(game);
        var info = new GameInfo(options, game);
        options.Jobs.GamesUpdated += info.OnGamesUpdated;
        options.Library.MediaChanged += info.OnMediaChanged;
        options.Layer.AllClosed += info.OnScreenClosed;
        info.StartRead(game);
        return info;
    }

    private void OnScreenClosed()
    {
        _options.Jobs.GamesUpdated -= OnGamesUpdated;
        _options.Library.MediaChanged -= OnMediaChanged;
        _options.Layer.AllClosed -= OnScreenClosed;
        _generation++;
    }

    private void OnGamesUpdated(IReadOnlyList<GameKey> games)
    {
        if (games.Contains(_key))
        {
            StartRead(null);
        }
    }

    /// <summary>A worker thread: a scrape, a reset or a chosen image changed the game's media.</summary>
    private void OnMediaChanged(object? sender, MediaChangedEventArgs e)
    {
        if (e.Games is null || e.Games.Contains(_key))
        {
            _options.Ui.Queue.Post(() => StartRead(null));
        }
    }

    /// <summary>
    /// Main thread: reads everything on the thread pool. <paramref name="opened"/> is the game as the screen opened; null
    /// reads it again after a change, without asking for RomM's art, whose arrival is itself such a change.
    /// </summary>
    private void StartRead(GameDetails? opened)
    {
        var generation = ++_generation;
        var (services, decoder, queue) = (_options.Settings.Services, _options.Ui.Decoder, _options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            Read? read = null;
            try
            {
                var game = opened ?? await services.Library.GetGameAsync(_key, CancellationToken.None).ConfigureAwait(false);
                if (game is null)
                {
                    return;
                }

                read = await ReadAsync(services, decoder, game, fetchRommArt: opened is not null).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushWarning($"Options: couldn't read {_key.SystemId}/{_key.PathKey}'s art and details: {e.Message}");
            }

            queue.Post(() =>
            {
                if (generation == _generation)
                {
                    Take(read);
                }
            });
        });
    }

    private void Take(Read? read)
    {
        if (read is not null)
        {
            (Title, Cover, Screenshot) = (read.Title, read.Cover, read.Screenshot);
            (VideoPath, ManualPath, Description) = (read.Video, read.Manual, read.Description);
            Fields = read.Fields;
            AgeRatingMarks = read.AgeRatingMarks;
            KeyFields = read.Fields.Where(f => KeyFieldLabels.Contains(f.Label)).ToList();
        }

        Loaded = true;
        Changed?.Invoke();
    }

    /// <summary>Off the main thread: what the details screen read (its <c>LoadAsync</c>), and the two pictures decoded.</summary>
    private static async Task<Read> ReadAsync(Boot.AppServices services, IImageDecoder? decoder, GameDetails game, bool fetchRommArt)
    {
        var library = services.Library;
        var config = services.Config;
        var stats = await library.GetPlayStatsAsync(game.Key, CancellationToken.None).ConfigureAwait(false);
        if (fetchRommArt && game.Remote && services.RommArt is { } art)
        {
            await FetchRommArtAsync(art, config, game.GameId).ConfigureAwait(false);
        }

        var media = await library.GetShownMediaInfoAsync(game.GameId, CancellationToken.None).ConfigureAwait(false);
        string? PathOf(string kind) => media.FirstOrDefault(m => m.Kind == kind) is { } row ? library.MediaPath(row.Media.Path) : null;

        // R2: only with a server and a profile whose saves are managed (P5); read from the save files and the records, no network.
        GameSaveStatus? saves = null;
        TimeSpan? elsewhere = null;
        if (config.Settings.Profiles.Current is { ManageSaves: true } profile && config.Settings.Romm.Url is not null && !game.Remote)
        {
            saves = await services.SaveSync.StatusAsync(game, profile, CancellationToken.None).ConfigureAwait(false);

            // R2 phase 5: asked of the server only while it's known to answer, and never for longer than a moment.
            elsewhere = await services.SaveSync.PlayedElsewhereAsync(game, profile, CancellationToken.None).ConfigureAwait(false);
        }

        var cover = PathOf(MediaKinds.Cover) is { } coverPath ? Thumbnails.Load(coverPath, CoverSide, decoder, out _) : null;
        var shot = PathOf(MediaKinds.Screenshot) ?? PathOf(MediaKinds.Hero);
        var screenshot = shot is not null ? Thumbnails.Load(shot, ScreenshotSide, decoder, out _) : null;

        // The owner's choice (2026-12-20): the marks of the regions' boards, else every one the game has.
        var marks = new List<Texture2D>();
        var ratings = AgeRatings.ForRegions(game.Metadata?.AgeRatings ?? [], config.Settings.Scraping.Regions);
        if (ratings.Count > 0 && GodotWork.TryEnter())
        {
            try
            {
                marks.AddRange(ratings.Select(r => ResourceLoader.Load<Texture2D>($"{RatingsFolder}{r.Board}/{r.Rating}.png")).OfType<Texture2D>());
            }
            finally
            {
                GodotWork.Exit();
            }
        }

        return new Read(game.Title, cover, screenshot, PathOf(MediaKinds.Video), PathOf(MediaKinds.Manual), game.Metadata?.Description,
            DetailsFormatter.GameFields(game, stats, config, DateTimeOffset.Now, saves, elsewhere), marks);
    }

    /// <summary>A game only on the RomM server: its art fetched now, for up to <see cref="RommArtWait"/> (the rest shows as it comes, <see cref="OnMediaChanged"/>).</summary>
    private static async Task FetchRommArtAsync(RommArtCache art, AppConfig config, long gameId)
    {
        var fetch = art.FetchAsync(gameId, config.Settings.Scraping.Media, CancellationToken.None);
        try
        {
            await fetch.WaitAsync(RommArtWait).ConfigureAwait(false);
        }
        catch (TimeoutException)
        {
            GD.Print($"Options: RomM's art for game {gameId} is still coming; it shows once it's here.");
        }
    }

    private sealed record Read(
        string Title, Texture2D? Cover, Texture2D? Screenshot, string? Video, string? Manual, string? Description,
        IReadOnlyList<(string Label, string Value)> Fields, IReadOnlyList<Texture2D> AgeRatingMarks);
}
