using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Screens;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Models;
using Launcher.Core.Profiles;

namespace Launcher.App.Options;

/// <summary>
/// The item options panels (M7 part 2): X on a system or a game in the grids opens its options, on the settings
/// screen's layer and with its components (pickers, keyboard, dialogs, progress). It owns the services they use (the
/// user's models and images) and tells the grid what changed: a game's media and model follow the library's
/// MediaChanged, its title and details <see cref="LibraryJobs.GamesUpdated"/>, and a system's own models or
/// template a theme reload, so nothing needs a restart.
/// </summary>
public sealed class ItemOptions
{
    private readonly Navigator _navigator;
    private bool _opening;

    public ItemOptions(SettingsController settings, Navigator navigator)
    {
        Settings = settings;
        _navigator = navigator;
        var services = settings.Services;
        Models = new ModelImportService(services.Library, services.Paths, settings.Ui.Decoder);
        Art = new UserArtService(services.Library, services.Derivatives);
    }

    public SettingsController Settings { get; }

    public ModelImportService Models { get; }

    public UserArtService Art { get; }

    /// <summary><c>--open=achievements</c>: what the RetroAchievements tab shows instead of the game's (<see cref="MadeUpAchievements"/>).</summary>
    public Launcher.Core.RetroAchievements.RaView? MadeUpView { get; set; }

    public LibraryJobs Jobs => Settings.Jobs;

    public UiLayer Layer => Settings.Layer;

    public UiContext Ui => Settings.Ui;

    public LibraryService Library => Settings.Services.Library;

    /// <summary>The theme the grids show, to say which model a system and its games use.</summary>
    public Theming.ThemeRuntime Theme => _navigator.Theme;

    /// <summary>Opens a system's options, a screen of tabs of their own (spike). Main thread.</summary>
    public UiPanel OpenSystem(string systemId) => SystemPage.OpenTabs(Settings, systemId);

    /// <summary>
    /// Opens Favourites' or All games' options (their view and order), full screen as a system's are, but alone: one
    /// short list needs no tabs (spike). Main thread.
    /// </summary>
    public void OpenList(string id) =>
        TabScreen.OpenAlone(Layer, id == Navigator.FavouritesId ? "Favourites" : "All games", MenuIcon.GamesView, () => new VirtualListPage(Settings, id));

    /// <summary>Opens a game's options once its details are read (off the main thread). Main thread.</summary>
    public void OpenGame(long gameId, GameTab first = GameTab.Game)
    {
        if (_opening)
        {
            return;
        }

        _opening = true;
        var library = Library;
        _ = Task.Run(async () =>
        {
            GameDetails? game = null;
            try
            {
                game = await library.GetGameAsync(gameId, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushError($"Options: couldn't read game {gameId}: {e.Message}");
            }

            Ui.Queue.Post(() =>
            {
                _opening = false;
                if (game is not null && !Layer.IsOpen)
                {
                    ShowGame(game, first);
                }
            });
        });
    }

    /// <summary>
    /// Main thread: <paramref name="game"/>'s screen (spike), a screen of tabs of its own, on <paramref name="first"/> (or
    /// the first tab, for one it hasn't): Game (its screenshot or video, and description) and Details (every fact, and its
    /// manual), which replaced its details screen; Options, Saves (where a game has them, <see cref="GameOptionsPanel.HasSaves"/>);
    /// RetroAchievements (the current profile's progress, <see cref="RetroAchievementsPanel"/>); Media, Metadata, Scraping, and Delete (only for a game with a file here: one only
    /// on the RomM server has none, A5 RomM). A User (P2) changes nothing of a game, so it has only Game, Details and
    /// RetroAchievements. Also for <c>--open</c>'s captures.
    /// </summary>
    public UiPanel ShowGame(GameDetails game, GameTab first = GameTab.Game)
    {
        ArgumentNullException.ThrowIfNull(game);
        var info = GameInfo.Load(this, game);
        var editing = Settings.Services.Config.Settings.Profiles.Rules.Allows(AdminRight.Editing);
        var tabs = new List<ScreenTab>();
        var kinds = new List<GameTab>();

        // The game's system and file, in each page's footer, rather than under every tab's title.
        var context = $"{SystemName(game.Key.SystemId)} · {game.RelPath}{(game.Remote ? " · On your RomM server" : string.Empty)}";
        void Add(GameTab kind, SidebarTab tab, Func<UiPanel> page)
        {
            kinds.Add(kind);

            // The cover panel on every tab but Media, whose grid of cards needs the width.
            tabs.Add(new ScreenTab(tab, () =>
            {
                var made = page();
                made.FooterContext = context;
                return made;
            }, Aside: kind != GameTab.Media));
        }

        Add(GameTab.Game, new("Game", MenuIcon.Launching), () => new GameOverviewPanel(Ui, info));
        Add(GameTab.Details, new("Details", MenuIcon.About), () => new GameFactsPanel(Ui, info));
        if (editing)
        {
            Add(GameTab.Options, new("Options", MenuIcon.Options, GroupStart: true), () => new GameOptionsPanel(this, game, GameTab.Options));
        }

        // HasSaves means SavesPanel has a page for it: a PC game's, or with a profile, the synced saves'.
        if (editing && GameOptionsPanel.HasSaves(this, game))
        {
            Add(GameTab.Saves, new("Saves", MenuIcon.Saves), () => GameOptionsPanel.SavesPanel(this, game)!);
        }

        Add(GameTab.RetroAchievements, new("RetroAchievements", MenuIcon.Achievements), () => new RetroAchievementsPanel(this, game, MadeUpView));
        if (editing)
        {
            AddEditingTabs(game, Add);
        }

        var screen = new TabScreen(Layer, game.Title, MenuIcon.Systems, tabs, () => new GameCoverAside(info));
        info.Changed += () => screen.SetHeading(info.Title);
        return screen.Open(Math.Max(0, kinds.IndexOf(first)));
    }

    /// <summary>The tabs that change the game: Media, Metadata, Scraping and, for one with a file here, Delete.</summary>
    private void AddEditingTabs(GameDetails game, Action<GameTab, SidebarTab, Func<UiPanel>> add)
    {
        add(GameTab.Media, new("Media", MenuIcon.Media), () => new GameMediaPanel(this, game));
        add(GameTab.Metadata, new("Metadata", MenuIcon.Metadata), () => new GameMetadataPanel(this, game.Key, game.Title));
        add(GameTab.Scraping, new("Scraping", MenuIcon.Scraping), () => new GameOptionsPanel(this, game, GameTab.Scraping));
        if (!game.Remote)
        {
            add(GameTab.Delete, new("Delete", MenuIcon.Delete, GroupStart: true), () => new GameOptionsPanel(this, game, GameTab.Delete));
        }
    }

    /// <summary>
    /// Main thread: a system's own models or its template choice changed, so the theme is resolved again and applied
    /// (in the background, as a theme switch is).
    /// </summary>
    public void SystemModelsChanged() => _navigator.ReloadTheme();

    /// <summary>Main thread: a game's title, metadata or emulator was edited.</summary>
    public void GameEdited(GameKey game) => Jobs.GameEdited(game);

    /// <summary>
    /// The game templates a system or a game can choose (M7 part 2; a game's from 2026-10-07): the active theme's, then
    /// the base theme's, each id once, in id order within each theme.
    /// </summary>
    public static List<Choice> TemplateChoices(Launcher.Core.Theming.ModelResolver resolver)
    {
        var choices = new List<Choice>();
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var theme in (Launcher.Core.Theming.Theme[])[resolver.Active, resolver.Base])
        {
            var ids = new List<string>(theme.Templates.Keys);
            ids.Sort(StringComparer.Ordinal);
            foreach (var id in ids)
            {
                if (seen.Add(id))
                {
                    choices.Add(new Choice(id, id, $"From {theme.Name}"));
                }
            }
        }

        return choices;
    }

    /// <summary>The system's name, from config.</summary>
    public string SystemName(string systemId) => Settings.Services.Config.FindSystem(systemId)?.Name ?? systemId;

    /// <summary>A model import's outcome, written for the user (a dialog's text).</summary>
    public static string Describe(ModelImportResult result)
    {
        var text = result.Status switch
        {
            ModelImportStatus.Imported => result.Converted ? "Converted from OBJ and imported." : "Imported.",
            ModelImportStatus.Rejected => "It wasn't imported, and nothing changed.",
            ModelImportStatus.NotInLibrary => "It isn't in the library any more: rescan first.",
            _ => "It isn't a model the launcher can import.",
        };
        if (result.Report is { } report)
        {
            text += "\n\n" + ModelsText(report);
        }

        foreach (var message in result.Messages)
        {
            text += "\n• " + message;
        }

        return text;
    }

    /// <summary>A model's counts and problems from its report.</summary>
    public static string ModelsText(ModelReport report)
    {
        var text = FormattableString.Invariant(
            $"{report.Triangles:N0} triangle{Plural(report.Triangles)}, {report.Materials} material{Plural(report.Materials)}, {report.Textures} texture{Plural(report.Textures)}");
        if (report.Slots.Count > 0)
        {
            text += "; shows " + string.Join(", ", report.Slots);
        }

        foreach (var error in report.Errors)
        {
            text += "\n• " + error;
        }

        foreach (var warning in report.Warnings)
        {
            text += "\n• " + warning;
        }

        return text;
    }

    private static string Plural(int count) => count == 1 ? string.Empty : "s";
}
