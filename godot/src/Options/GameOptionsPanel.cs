using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Screens;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Files;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Models;
using Launcher.Core.Scraping;

namespace Launcher.App.Options;

/// <summary>
/// One game's options (M7 part 2), opened with X on the game: the emulator it launches with, its model (a template of
/// the theme's or the base theme's, from 2026-10-07, or its own), its title and metadata, its images (one per media slot, the user's own or scraped), "scrape this game", "clear
/// metadata" and, last, "delete this game" (its file, and a playlist's files, from the ROM folder). Every change is saved at once (userdata.db for edits and the emulator, files in the media folder for
/// images and the model) and shows in the grid without a restart.
/// <para>
/// Spike (mkw-recomp's layout): the options are a <see cref="TabScreen"/> of their own (<c>ItemOptions.ShowGame</c>), and
/// this page is one of its tabs (<see cref="GameTab"/>): Options (its emulator, shader, memory card and model, Y removing its own emulator, shader,
/// model or chosen template), Scraping (with Save to RomM) or Delete. Saves, Media and Metadata are their own pages. The
/// game's system and file are the screen's footer's (<see cref="UiPanel.FooterContext"/>, set by <c>ItemOptions.ShowGame</c>).
/// </para>
/// </summary>
public sealed partial class GameOptionsPanel : ListPanel
{
    private const string OwnModel = "*own";
    private const string SystemsTemplate = "";

    private readonly ItemOptions _options;
    private readonly GameTab _tab;
    private readonly SettingRow? _emulator;
    private readonly SettingRow? _shader;
    private readonly SettingRow? _memoryCard;
    private readonly SettingRow? _wholePage;
    private readonly SettingRow? _cursorOn;
    private readonly SettingRow? _model;
    private readonly SettingRow? _scrape;
    private GameDetails _game;
    private (string Path, ModelReport Report)? _ownModel;
    private MemoryCardMode? _card;
    private int _generation;
    private bool _scraping;
    private bool _deleting;

    public GameOptionsPanel(ItemOptions options, GameDetails game, GameTab tab)
        : base(game.Title)
    {
        _options = options;
        _game = game;
        _tab = tab;
        switch (tab)
        {
            case GameTab.Options:
                _emulator = AddRow("Emulator", activated: ChooseEmulator);
                _emulator.Opens = true;
                _shader = AddRow("Shader", activated: ChooseShader);
                _shader.Opens = true;
                _memoryCard = AddRow("Memory card", activated: ChooseMemoryCard);
                _memoryCard.Opens = true;
                _wholePage = AddRow("Show the whole page", "When the game isn't found on it", activated: () => SetBrowser(_game.Browser with { WholePage = !_game.Browser.WholePage }));
                _wholePage.Adjuster = direction => SetBrowser(_game.Browser with { WholePage = direction > 0 });
                _cursorOn = AddRow("Start with the cursor on", "For a game played with a mouse", activated: () => SetBrowser(_game.Browser with { CursorOn = !_game.Browser.CursorOn }));
                _cursorOn.Adjuster = direction => SetBrowser(_game.Browser with { CursorOn = direction > 0 });
                _model = AddRow("Model", activated: ChooseModel);
                _model.Opens = true;
                break;
            case GameTab.Scraping:
                _scrape = AddRow("Scrape this game", activated: Scrape);
                _scrape.Opens = true;
                AddRow("Reset this game", "Removes what was scraped, every image (yours too), its model and your edits", activated: AskToClear)
                    .DetailColour = UiStyle.Warning;
                AddRommRows();
                break;
            case GameTab.Delete:
                AddRow("Delete this game", DeleteDetail(game), activated: AskToDelete).DetailColour = UiStyle.Bad;
                break;
        }

        SetHints(tab == GameTab.Options ? CommonHints.ChooseRemoveBack : CommonHints.ChooseBack);
        _options.Jobs.GamesUpdated += OnGamesUpdated;
        _options.Library.MediaChanged += OnMediaChanged;
        ShowGame();
        Reload();
    }

    public override void OnRevealed() => Reload();

    public override void OnClosed()
    {
        _options.Jobs.GamesUpdated -= OnGamesUpdated;
        _options.Library.MediaChanged -= OnMediaChanged;
        RemoveRommHandlers();
    }

    public override bool Handle(NavCommand command)
    {
        if (command == NavCommand.Secondary && _emulator is not null && GetViewport().GuiGetFocusOwner() == _emulator)
        {
            if (_game.EmulatorOverride is not null)
            {
                SetEmulator(null);
            }

            return true;
        }

        if (command == NavCommand.Secondary && _shader is not null && GetViewport().GuiGetFocusOwner() == _shader)
        {
            if (_game.ShaderOverride is not null)
            {
                SetShader(null);
            }

            return true;
        }

        if (command == NavCommand.Secondary && _model is not null && GetViewport().GuiGetFocusOwner() == _model)
        {
            if (_ownModel is null && _game.TemplateOverride is not null)
            {
                SetTemplate(null);
            }
            else
            {
                RemoveModel();
            }

            return true;
        }

        return false;
    }

    private void OnGamesUpdated(IReadOnlyList<GameKey> games)
    {
        if (games.Contains(_game.Key))
        {
            Reload();
        }
    }

    /// <summary>A worker thread: an import, a scrape or a clear changed the game's media.</summary>
    private void OnMediaChanged(object? sender, MediaChangedEventArgs e)
    {
        if (e.Games is null || e.Games.Contains(_game.Key))
        {
            _options.Ui.Queue.Post(() =>
            {
                if (IsInstanceValid(this))
                {
                    Reload();
                }
            });
        }
    }

    /// <summary>Reads the game, its model and its media again, off the main thread.</summary>
    private void Reload()
    {
        var generation = ++_generation;
        var key = _game.Key;
        var options = _options;

        // Only the Scraping tab saves to RomM. Where a save would go takes reading the whole catalogue (most of a second for
        // 32,000 ROMs, longer during a sync), which would hold back what the other tabs' rows show after a press.
        var romm = _tab == GameTab.Scraping && RommOnline ? options.Settings.Romm : null;
        _ = Task.Run(async () =>
        {
            try
            {
                var game = await options.Library.GetGameAsync(key, CancellationToken.None).ConfigureAwait(false);
                if (game is null)
                {
                    return;
                }

                var model = await options.Models.GetGameModelAsync(key, CancellationToken.None).ConfigureAwait(false);
                var card = await options.Settings.Services.MemoryCards.GetAsync(key, CancellationToken.None).ConfigureAwait(false);
                var rommTarget = await ReadRommTargetAsync(romm, key).ConfigureAwait(false);
                options.Ui.Queue.Post(() =>
                {
                    if (generation != _generation || !IsInstanceValid(this))
                    {
                        return;
                    }

                    (_game, _ownModel, _card, _rommTarget) = (game, model, card, rommTarget);
                    ShowGame();
                });
            }
            catch (Exception e)
            {
                GD.PushWarning($"Options: couldn't read {key.SystemId}/{key.PathKey}: {e.Message}");
            }
        });
    }

    /// <summary>
    /// A game's Saves page: a PC game's save places and its saves with RomM (R3), or an emulator game's saves with RomM
    /// and their kept copies (R2); null for an emulator game with no profile whose saves are managed (P5).
    /// </summary>
    public static ListPanel? SavesPanel(ItemOptions options, GameDetails game)
    {
        var config = options.Settings.Services.Config;
        var system = config.FindSystem(game.Key.SystemId);
        if (config.Emulators.TryGetValue(game.EmulatorOverride ?? system?.Emulator ?? string.Empty, out var runs) && runs.RunFile)
        {
            return new GameSavesPanel(options, game);
        }

        return config.Settings.Profiles.Current is { ManageSaves: true } profile ? new RommSavesPanel(options, game, profile) : null;
    }

    /// <summary>
    /// Whether the game has a Saves tab: a game that runs its own file (A5 Profiles, "PC games") saves in its own
    /// folders, and an emulator's whose saves sync with RomM has the profile's saves and their kept copies (R2), unless they
    /// aren't managed (P5).
    /// </summary>
    public static bool HasSaves(ItemOptions options, GameDetails game)
    {
        var config = options.Settings.Services.Config;
        var system = config.FindSystem(game.Key.SystemId);
        config.Emulators.TryGetValue(game.EmulatorOverride ?? system?.Emulator ?? string.Empty, out var runs);
        return runs is { RunFile: true }
            || (config.Settings.Profiles.Current is { ManageSaves: true } && !game.Remote && SyncedSaves.Supports(runs?.Saves, MemoryCardMode.File));
    }

    private void ShowGame()
    {
        Heading = _game.Title;
        switch (_tab)
        {
            case GameTab.Options:
                ShowLaunching();
                ShowModel();
                break;
            case GameTab.Scraping:
                ShowScraping();
                break;
        }
    }

    private void ShowLaunching()
    {
        if (_emulator is null || _shader is null || _memoryCard is null)
        {
            return;
        }

        var config = _options.Settings.Services.Config;
        var system = config.FindSystem(_game.Key.SystemId);
        string NameOf(string id) => config.Emulators.TryGetValue(id, out var e) ? e.Name : id;
        config.Emulators.TryGetValue(_game.EmulatorOverride ?? system?.Emulator ?? string.Empty, out var runs);

        _shader.Visible = RetroArchShaders.Supports(runs?.Saves);
        _shader.Value = _game.ShaderOverride is null ? null : "Its own";
        _shader.Detail = _game.ShaderOverride is { } shader ? RetroArchShaders.NameOf(shader) : $"The system's: {RetroArchShaders.NameOf(system?.Shader)}";

        ShowBrowser(runs?.Saves == ProfileSaves.OdysseyBrowser);

        // With profiles, a game PCSX2 runs has the system's memory cards or its own (A5 Profiles, PCSX2).
        _memoryCard.Visible = config.Settings.Profiles.ManagesSaves && runs?.Saves == ProfileSaves.Pcsx2;
        var systemCards = system?.MemoryCard ?? MemoryCardMode.Folder;
        _memoryCard.Value = _card is null ? "The system's" : "Its own";
        _memoryCard.Detail = MemoryCardText(_card ?? systemCards);
        if (_game.EmulatorOverride is { } own)
        {
            _emulator.Detail = config.Emulators.ContainsKey(own) ? NameOf(own) : $"'{own}', which isn't configured any more: it can't launch until another is chosen";
            _emulator.DetailColour = config.Emulators.ContainsKey(own) ? UiStyle.Dim : UiStyle.Warning;
            _emulator.Value = "Its own";
        }
        else
        {
            _emulator.Detail = system is null ? "The system's" : $"The system's: {NameOf(system.Emulator)}";
            _emulator.DetailColour = UiStyle.Dim;
            _emulator.Value = null;
        }
    }

    /// <param name="runs">Whether the launcher's own browser runs the game (A5 "Browser games").</param>
    private void ShowBrowser(bool runs)
    {
        if (_wholePage is null || _cursorOn is null)
        {
            return;
        }

        (_wholePage.Visible, _cursorOn.Visible) = (runs, runs);
        (_wholePage.Switch, _cursorOn.Switch) = (_game.Browser.WholePage, _game.Browser.CursorOn);
    }

    private void SetBrowser(BrowserGameOptions options)
    {
        if (options == _game.Browser)
        {
            return;
        }

        var key = _game.Key;
        Run(library => library.SetBrowserOptionsAsync(key, options, CancellationToken.None),
            options.WholePage != _game.Browser.WholePage
                ? options.WholePage ? "Its whole page is shown." : "Only the game is shown."
                : options.CursorOn ? "It starts with the cursor on." : "It starts with the pad playing the game.");
    }

    private void ShowModel()
    {
        if (_model is null)
        {
            return;
        }

        if (_ownModel is { } model)
        {
            _model.Detail = $"Its own, {ItemOptions.ModelsText(model.Report).Split('\n')[0]} · Y removes it";
            _model.DetailColour = UiStyle.Dim;
            _model.Value = "Its own";
        }
        else if (_game.TemplateOverride is { } chosen)
        {
            var resolver = _options.Theme.Plan.Resolver;
            var known = resolver.TemplateOf(resolver.Active, chosen) is not null;
            _model.Detail = known
                ? $"'{chosen}', chosen for this game · Y goes back to the system's"
                : $"'{chosen}', which the theme doesn't have: it shows the system's template · Y goes back to it";
            _model.DetailColour = known ? UiStyle.Dim : UiStyle.Warning;
            _model.Value = "Chosen";
        }
        else
        {
            _model.Detail = $"The system's: {_options.Theme.GameModelInUse(_game.Key.SystemId, _game.Region)?.Description ?? "its template"} · A chooses a template or a .glb";
            _model.DetailColour = UiStyle.Dim;
            _model.Value = null;
        }
    }

    private void ShowScraping()
    {
        if (_scrape is null)
        {
            return;
        }

        _scrape.Detail = _game.Scrape switch
        {
            null => "Never scraped",
            { Status: "ok" } s => $"Found by {string.Join(" and ", s.Providers.Select(ScrapingPage.NameOf))}, {DetailsFormatter.Relative(s.ScrapedAt, DateTimeOffset.Now)}",
            { Status: "partial" } s => $"Found by {string.Join(" and ", s.Providers.Select(ScrapingPage.NameOf))}, but a provider failed, {DetailsFormatter.Relative(s.ScrapedAt, DateTimeOffset.Now)}",
            { Status: "not_found" } s => $"Not found, {DetailsFormatter.Relative(s.ScrapedAt, DateTimeOffset.Now)}: scrape it again and choose its game, searching for another name if need be",
            { } s => $"Failed {DetailsFormatter.Relative(s.ScrapedAt, DateTimeOffset.Now)}: a provider couldn't be reached",
        };
        _scrape.Value = _scraping ? "Running" : null;
        ShowRomm();
    }

    // ---- Emulator ------------------------------------------------------------------------------------

    private void ChooseEmulator()
    {
        var config = _options.Settings.Services.Config;
        var system = config.FindSystem(_game.Key.SystemId);
        var systemsName = system is not null && config.Emulators.TryGetValue(system.Emulator, out var e) ? e.Name : system?.Emulator ?? "?";
        var choices = new List<Choice> { new(string.Empty, "The system's emulator", systemsName) };

        // Only what the system offers (2026-10-18), as its page does, then the game's own override if it's none of them.
        var offered = new List<string>(system?.OfferedEmulators() ?? []);
        var systemCount = offered.Count;
        if (_game.EmulatorOverride is { } own && !offered.Contains(own))
        {
            offered.Add(own);
        }

        for (var i = 0; i < offered.Count; i++)
        {
            if (config.Emulators.TryGetValue(offered[i], out var profile))
            {
                choices.Add(new Choice(profile.Id, profile.Name, (i >= systemCount ? "Not one the system offers · " : string.Empty) + profile.ProgramText));
            }
        }

        Layer.Push(new ChoicePanel($"Emulator for {_game.Title}", "Only this game; the others keep the system's", choices, _game.EmulatorOverride ?? string.Empty,
            choice => SetEmulator(choice.Id.Length == 0 ? null : choice.Id)));
    }

    /// <param name="id">Null goes back to the system's (Y on the row does too).</param>
    private void SetEmulator(string? id)
    {
        var key = _game.Key;
        var config = _options.Settings.Services.Config;
        var used = id ?? config.FindSystem(key.SystemId)?.Emulator ?? "?";
        var name = config.Emulators.TryGetValue(used, out var e) ? e.Name : used;
        Run(library => library.SetEmulatorOverrideAsync(key, id, CancellationToken.None),
            id is null ? $"It launches with the system's emulator, {name}." : $"It launches with {name}.");
    }

    private void ChooseShader()
    {
        var config = _options.Settings.Services.Config;
        var system = config.FindSystem(_game.Key.SystemId);
        if (!config.Emulators.TryGetValue(_game.EmulatorOverride ?? system?.Emulator ?? string.Empty, out var runs))
        {
            return;
        }

        ShaderPicker.Open(_options.Settings, this, new ShaderRequest(
            $"Shader for {_game.Title}", runs, _game.ShaderOverride, RetroArchShaders.NameOf(system?.Shader), SetShader));
    }

    /// <param name="shader">Null goes back to the system's (Y on the row does too).</param>
    private void SetShader(string? shader)
    {
        var key = _game.Key;
        var systems = RetroArchShaders.NameOf(_options.Settings.Services.Config.FindSystem(key.SystemId)?.Shader);
        Run(library => library.SetShaderOverrideAsync(key, shader, CancellationToken.None),
            shader is null ? $"It uses the system's shader: {systems}." : $"Its shader: {RetroArchShaders.NameOf(shader)}.");
    }

    /// <summary>What a choice of memory cards means for this game.</summary>
    private string MemoryCardText(MemoryCardMode mode) => mode == MemoryCardMode.Folder
        ? "Shared folder cards. The game sees only its own saves"
        : $"Its own card, {MemoryCards.FileName(_game.RomPath)}. Slot 2 is empty";

    private void ChooseMemoryCard()
    {
        var systemCards = _options.Settings.Services.Config.FindSystem(_game.Key.SystemId)?.MemoryCard ?? MemoryCardMode.Folder;
        var choices = new List<Choice>
        {
            new(string.Empty, "The system's", MemoryCardText(systemCards)),
            new("folder", "Folder cards", MemoryCardText(MemoryCardMode.Folder)),
            new("file", "Its own card", $"{MemoryCards.FileName(_game.RomPath)}. Folder card saves stay there"),
        };
        var current = _card switch
        {
            MemoryCardMode.Folder => "folder",
            MemoryCardMode.File => "file",
            _ => string.Empty,
        };
        var (key, cards) = (_game.Key, _options.Settings.Services.MemoryCards);
        Layer.Push(new ChoicePanel($"Memory card for {_game.Title}", "Only this game; the others keep the system's", choices, current, choice =>
        {
            MemoryCardMode? mode = choice.Id switch
            {
                "folder" => MemoryCardMode.Folder,
                "file" => MemoryCardMode.File,
                _ => null,
            };
            Run(_ => cards.SetAsync(key, mode, CancellationToken.None),
                mode is null ? "It uses the system's memory cards." : $"It uses {choice.Title.ToLowerInvariant()}.");
        }));
    }

    /// <summary>A library write off the main thread, then a status, a reload and the grid told.</summary>
    private void Run(Func<LibraryService, Task> write, string done)
    {
        var options = _options;
        var key = _game.Key;
        _ = Task.Run(async () =>
        {
            string? failure = null;
            try
            {
                await write(options.Library).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                failure = e.Message;
            }

            options.Ui.Queue.Post(() =>
            {
                options.GameEdited(key);
                if (IsInstanceValid(this))
                {
                    ShowStatus(failure is null ? done : $"Not saved: {failure}", failure is null ? UiStyle.Good : UiStyle.Bad, 5);
                    Reload();
                }
            });
        });
    }

    // ---- Model ---------------------------------------------------------------------------------------

    /// <summary>The system's template, the user's own model, or any template of the theme's or the base theme's.</summary>
    private void ChooseModel()
    {
        var choices = new List<Choice>
        {
            new(SystemsTemplate, "The system's template", _options.Theme.GameModelInUse(_game.Key.SystemId, _game.Region)?.Description ?? "Whatever the theme gives it"),
            new(OwnModel, "Your own model…", "A .glb, or a zip of an OBJ model, for this game only"),
        };
        choices.AddRange(ItemOptions.TemplateChoices(_options.Theme.Plan.Resolver));
        var current = _ownModel is not null ? OwnModel : _game.TemplateOverride ?? SystemsTemplate;
        Layer.Push(new ChoicePanel($"Model for {_game.Title}",
            _ownModel is null ? "Only this game; the others keep the system's" : "Only this game. Choosing a template deletes its own model",
            choices, current, choice =>
            {
                if (choice.Id == OwnModel)
                {
                    PickModel();
                    return;
                }

                SetTemplate(choice.Id.Length == 0 ? null : choice.Id);
            }));
    }

    /// <summary>
    /// Saves the game's template (null: its system's), deleting its own model first, which would still be drawn instead.
    /// A template the grid has loaded shows at once; another loads the theme again, so its slots are streamed.
    /// </summary>
    private void SetTemplate(string? templateId)
    {
        var options = _options;
        var key = _game.Key;
        var removeModel = _ownModel is not null;
        ShowStatus("Saving…", UiStyle.Dim);
        _ = Task.Run(async () =>
        {
            string? failure = null;
            try
            {
                if (removeModel)
                {
                    await options.Models.RemoveGameModelAsync(key, CancellationToken.None).ConfigureAwait(false);
                }

                await options.Library.SetGameTemplateAsync(key, templateId, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                failure = e.Message;
            }

            options.Ui.Queue.Post(() =>
            {
                string message;
                if (failure is not null)
                {
                    message = $"Not saved: {failure}";
                }
                else if (templateId is null || options.Theme.UseGameChoice(templateId))
                {
                    options.GameEdited(key);
                    message = templateId is null ? "It shows its system's template." : $"It shows '{templateId}'.";
                }
                else
                {
                    // The grid reads the list again when the theme is applied.
                    options.SystemModelsChanged();
                    message = $"Saved: '{templateId}'. Reloading the theme…";
                }

                if (IsInstanceValid(this))
                {
                    ShowStatus(message, failure is null ? UiStyle.Good : UiStyle.Bad, 5);
                    Reload();
                }
            });
        });
    }

    private void PickModel()
    {
        FilePicker.Open(_options.Ui, new PickerRequest(
            $"A model for {_game.Title}",
            PickerMode.File,
            PickerUses.Model,
            ImportModel,
            Filter: FileFilter.ModelImports,
            Subtitle: "A .glb, or a zip of an OBJ model (.obj, .mtl and its textures): it replaces the system's template for this game"));
    }

    private void ImportModel(string file)
    {
        ShowStatus("Checking the model…", UiStyle.Dim);
        var options = _options;
        var key = _game.Key;
        _ = Task.Run(async () =>
        {
            ModelImportResult result;
            try
            {
                result = await options.Models.ImportGameModelAsync(key, file, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException)
            {
                result = new ModelImportResult(ModelImportStatus.Unsupported, null, false, null, [e.Message]);
            }

            options.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this))
                {
                    return;
                }

                ShowStatus(null);
                Reload();
                ConfirmDialog.Tell(Layer, result.Status == ModelImportStatus.Imported ? "Model imported" : "Model not imported", ItemOptions.Describe(result));
            });
        });
    }

    private void RemoveModel()
    {
        if (_ownModel is not { } model)
        {
            ShowStatus("It shows a template: there's no model of its own to remove.", UiStyle.Dim, 4);
            return;
        }

        var options = _options;
        var key = _game.Key;
        var after = _game.TemplateOverride is { } chosen ? $"'{chosen}', the template chosen for it" : "its system's template";
        ConfirmDialog.Ask(Layer, "Remove its model?", $"{model.Path} is deleted, and the game shows {after} again.", "Remove it", "Keep it", yes =>
        {
            if (!yes)
            {
                return;
            }

            _ = Task.Run(async () =>
            {
                var result = await options.Models.RemoveGameModelAsync(key, CancellationToken.None).ConfigureAwait(false);
                options.Ui.Queue.Post(() =>
                {
                    if (IsInstanceValid(this))
                    {
                        ShowStatus(result.Status switch
                        {
                            ModelRemoveStatus.Removed => "Its model was removed.",
                            _ => "It had no model of its own.",
                        }, result.Status == ModelRemoveStatus.Removed ? UiStyle.Good : UiStyle.Warning, 6);
                        Reload();
                    }
                });
            });
        }, destructive: true);
    }

    // ---- Scraping ------------------------------------------------------------------------------------

    /// <summary>Matching is manual here: the match panel searches every provider, and the user chooses the game.</summary>
    private void Scrape()
    {
        if (_scraping)
        {
            ShowStatus("It's being scraped already.", UiStyle.Dim, 4);
            return;
        }

        Layer.Push(new GameMatchPanel(_options, _game, ScrapeWith));
    }

    private void ScrapeWith(string provider, string providerGameId, IReadOnlyList<ArtChoice> art)
    {
        if (!IsInstanceValid(this) || _scraping)
        {
            return;
        }

        if (!_options.Jobs.ScrapeGame(_game.Key, _game.Title, Scraped, (provider, providerGameId), art))
        {
            ShowStatus("It's being scraped already.", UiStyle.Dim, 4);
            return;
        }

        _scraping = true;
        if (_scrape is not null)
        {
            _scrape.Value = "Running";
        }
        ShowStatus($"Scraping {_game.Title}…", UiStyle.Dim);
    }

    private void Scraped(string outcome)
    {
        _scraping = false;
        if (IsInstanceValid(this))
        {
            ShowStatus(outcome, UiStyle.Text, 8);
            Reload();
        }
    }

    private void AskToClear()
    {
        var title = _game.Title;
        ConfirmDialog.Ask(Layer, "Reset this game?",
            $"This removes, for {title}:\n" +
            "• everything scraped: its metadata, its scraped images and the saved responses\n" +
            "• all its images, including the ones you chose yourself (their files are deleted)\n" +
            "• its own model\n" +
            "• your edits to its title and metadata\n\n" +
            "Its favourite, play history, emulator and chosen template stay. Scrape it again to get its metadata back.",
            "Reset it", "Keep it", yes =>
            {
                if (yes)
                {
                    Clear();
                }
            }, destructive: true);
    }

    private void Clear()
    {
        ShowStatus("Resetting…", UiStyle.Dim);
        var options = _options;
        var key = _game.Key;
        _ = Task.Run(async () =>
        {
            string message;
            try
            {
                var result = await options.Jobs.ClearGameAsync(key, CancellationToken.None).ConfigureAwait(false);
                message = !result.Found
                    ? "It isn't in the library any more."
                    : string.Create(CultureInfo.InvariantCulture, $"Reset: {result.FilesDeleted} file{(result.FilesDeleted == 1 ? string.Empty : "s")} removed.")
                      + (result.KeptSharedArt.Count > 0 ? $" Kept {string.Join(", ", result.KeptSharedArt)}: other games of that name use it." : string.Empty);
            }
            catch (Exception e)
            {
                message = $"It couldn't be reset: {e.Message}";
            }

            options.Ui.Queue.Post(() =>
            {
                if (IsInstanceValid(this))
                {
                    ShowStatus(message, UiStyle.Text, 8);
                    Reload();
                }
            });
        });
    }

    // ---- Deleting ------------------------------------------------------------------------------------

    /// <summary>The kinds of file whose game isn't the file: deleting the shortcut leaves the game installed.</summary>
    private static bool IsShortcut(string relPath) =>
        System.IO.Path.GetExtension(relPath).ToLowerInvariant() is ".lnk" or ".url" or ".bat" or ".cmd";

    private static string DeleteDetail(GameDetails game)
    {
        var name = System.IO.Path.GetFileName(game.RelPath);
        return IsShortcut(game.RelPath) ? $"Deletes {name} for good; the game it starts stays installed"
            : Launcher.Core.Scanning.PlaylistParser.IsPlaylist(System.IO.Path.GetExtension(game.RelPath)) ? $"Deletes {name} and every file it lists, for good"
            : $"Deletes {name} from its ROM folder, for good";
    }

    /// <summary>Finds what would go (a playlist's files are read off the main thread), then asks.</summary>
    private void AskToDelete()
    {
        if (_deleting)
        {
            return;
        }

        if (_scraping)
        {
            ShowStatus("It's being scraped: delete it once that's done.", UiStyle.Dim, 4);
            return;
        }

        ShowStatus("Finding its files…", UiStyle.Dim);
        var options = _options;
        var key = _game.Key;
        _ = Task.Run(async () =>
        {
            GameDeletePlan? plan = null;
            string? failure = null;
            try
            {
                plan = await options.Jobs.PlanDeleteAsync(key, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                failure = e.Message;
            }

            options.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this))
                {
                    return;
                }

                ShowStatus(null);
                if (plan is null)
                {
                    ShowStatus(failure is null ? "It isn't in the library any more." : $"Its files couldn't be read: {failure}", UiStyle.Bad, 6);
                }
                else if (plan.IsFolder)
                {
                    ShowStatus("It's a folder, which the launcher doesn't delete: delete it in Explorer, then rescan.", UiStyle.Dim, 6);
                }
                else if (Layer.Top == this)
                {
                    ConfirmDialog.Ask(Layer, "Delete this game?", DeleteQuestion(plan), "Delete it", "Keep it", yes =>
                    {
                        if (yes)
                        {
                            Delete(plan);
                        }
                    }, destructive: true);
                }
            });
        });
    }

    /// <summary>The question: every file that goes (the first few, for a long playlist), what stays, and why.</summary>
    private static string DeleteQuestion(GameDeletePlan plan)
    {
        const int shown = 6;
        var text = (plan.Files.Count == 1 ? "This file is" : "These files are") + " deleted for good (not to the Recycle Bin):\n";
        foreach (var file in plan.Files.Take(shown))
        {
            text += $"• {file.RelPath}\n";
        }

        if (plan.Files.Count > shown)
        {
            var more = plan.Files.Count - shown;
            text += string.Create(CultureInfo.InvariantCulture, $"• and {more} more file{(more == 1 ? string.Empty : "s")}\n");
        }

        text += (plan.Files.Count == 1
            ? $"\n{UiStyle.Size(plan.TotalBytes)}, in:\n"
            : string.Create(CultureInfo.InvariantCulture, $"\n{plan.Files.Count} files, {UiStyle.Size(plan.TotalBytes)}, in:\n")) + plan.RomDir;
        if (plan.Shared.Count > 0)
        {
            text += $"\n\nKept, because another game's playlist lists them too: {string.Join(", ", plan.Shared)}.";
        }

        if (plan.Missing.Count > 0)
        {
            text += $"\n\nIt also lists {string.Join(", ", plan.Missing)}, which {(plan.Missing.Count == 1 ? "isn't" : "aren't")} there.";
        }

        if (plan.FoundInSteam)
        {
            text += "\n\nIt's a shortcut found in Steam, so the game stays installed and comes back at the next scan while Settings > Library > " +
                "Find installed Steam games is on. Uninstall it in Steam to take it away for good.";
        }
        else if (IsShortcut(plan.Files[0].RelPath))
        {
            text += $"\n\nIt's a shortcut: the game it starts stays installed. Uninstall that from {(OperatingSystem.IsWindows() ? "Windows or its store" : "its store")}.";
        }

        return text + "\n\nIts images, favourite and play history are kept, and come back if you add the game again.";
    }

    private void Delete(GameDeletePlan plan)
    {
        _deleting = true;
        ShowStatus("Deleting…", UiStyle.Dim);
        var options = _options;
        _ = Task.Run(async () =>
        {
            GameDeleteResult? result = null;
            string? failure = null;
            try
            {
                result = await options.Jobs.DeleteGameAsync(plan, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                failure = e.Message;
            }

            options.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this))
                {
                    return;
                }

                _deleting = false;
                ShowStatus(null);
                if (result is not { Deleted: true })
                {
                    var why = result?.Failed.FirstOrDefault() is { } first ? $"{first.RelPath} couldn't be deleted: {first.Message}" : $"It couldn't be deleted: {failure}";
                    ConfirmDialog.Tell(Layer, "Not deleted", why + "\n\nNothing was deleted.");
                    return;
                }

                // The game is gone, so its options close; the grid reads its list again (LibraryJobs.GameDeleted).
                var layer = Layer;
                Close();
                if (result.Failed.Count > 0)
                {
                    ConfirmDialog.Tell(layer, "Partly deleted",
                        string.Create(CultureInfo.InvariantCulture, $"{plan.Title} was deleted ({result.FilesDeleted} files, {UiStyle.Size(result.BytesFreed)}), but these couldn't be, and are still in the ROM folder:\n")
                        + string.Join("\n", result.Failed.Select(f => $"• {f.RelPath}: {f.Message}")));
                }
            });
        });
    }
}

/// <summary>The tabs of a game's options (<c>ItemOptions.ShowGame</c>), in their order.</summary>
public enum GameTab
{
    /// <summary>Its screenshot or video, and its description (<see cref="GameOverviewPanel"/>).</summary>
    Game,

    /// <summary>Every fact of it, and its manual (<see cref="GameFactsPanel"/>).</summary>
    Details,

    /// <summary>How it launches and looks: its emulator, memory card and model.</summary>
    Options,
    Saves,

    /// <summary>The current profile's achievements (<see cref="RetroAchievementsPanel"/>).</summary>
    RetroAchievements,
    Media,
    Metadata,
    Scraping,
    Delete,
}
