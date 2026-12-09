using System;
using System.Collections.Generic;
using Godot;
using Launcher.App.Grid;
using Launcher.App.Models;
using Launcher.App.Screens;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Media;
using Launcher.Core.Platform;
using Launcher.Core.Scraping;
using Launcher.Core.Theming;
using Theme = Launcher.Core.Theming.Theme;
using ThemeLook = Launcher.Core.Theming.Look;

namespace Launcher.App.Theming;

/// <summary>
/// A theme resolved for the enabled systems (A6, A7): the themes, and each system's model candidates in precedence
/// order, for its games and its card, and the cards' logos when any card shows one. Built on the thread pool (it reads
/// the manifests, lists the user's model folders and reads the logos' headers); nothing in it touches Godot's scene.
/// </summary>
public sealed class ThemePlan
{
    /// <summary>The key of the theme's default card, which a card no model could be loaded for falls back to.</summary>
    public const string VirtualCards = "";

    private ThemePlan(ThemeSet themes, ModelResolver resolver, IReadOnlyList<Diagnostic> diagnostics, AppConfig config, PlatformPaths paths)
    {
        Paths = paths;
        Themes = themes;
        Resolver = resolver;
        Diagnostics = diagnostics;
        foreach (var system in config.Systems)
        {
            GameCandidates[system.Id] = resolver.GameTemplates(system.Id);
            CardCandidates[system.Id] = resolver.SystemModels(system.Id);

            // A6 region_templates: each region's games have candidates of their own, loaded beside the system's.
            var regions = resolver.RegionsOf(system.Id);
            if (regions.Count > 0)
            {
                Regions[system.Id] = regions;
                foreach (var region in regions)
                {
                    GameCandidates[RegionKey(system.Id, region)] = resolver.GameTemplates(system.Id, region);
                }
            }
        }

        // Favourites, Recently played and All games have no system, but a theme can give each its own card ([systems.favourites]).
        CardCandidates[VirtualCards] = resolver.SystemModels(null);
        CardCandidates[Navigator.FavouritesId] = resolver.SystemModels(Navigator.FavouritesId);
        CardCandidates[Navigator.RecentlyPlayedId] = resolver.SystemModels(Navigator.RecentlyPlayedId);
        CardCandidates[Navigator.AllGamesId] = resolver.SystemModels(Navigator.AllGamesId);

        // A6 logos/: only read when some card's chain shows a logo (a theme without them reads nothing).
        if (AnyCardShowsLogo())
        {
            foreach (var system in config.Systems)
            {
                AddLogo(system.Id);
            }

            AddLogo(Navigator.FavouritesId);
            AddLogo(Navigator.RecentlyPlayedId);
            AddLogo(Navigator.AllGamesId);
        }

        void AddLogo(string id)
        {
            if (resolver.LogoOf(id) is { } file && ThemeLogos.Describe(file.Path, file.Key) is { } logo)
            {
                Logos[id] = logo;
            }
        }
    }

    public ThemeSet Themes { get; }

    /// <summary>The folders it was resolved from (the model cache and log live there too).</summary>
    public PlatformPaths Paths { get; }

    public Theme Active => Themes.Active;

    public ModelResolver Resolver { get; }

    /// <summary>The manifests' problems and the resolver's.</summary>
    public IReadOnlyList<Diagnostic> Diagnostics { get; }

    /// <summary>
    /// Each system's games' candidates by its id, and its region's games' (<see cref="Regions"/>) by
    /// <see cref="RegionKey"/>.
    /// </summary>
    public Dictionary<string, IReadOnlyList<ModelCandidate>> GameCandidates { get; } = new(StringComparer.Ordinal);

    /// <summary>The region codes a theme gives each system's games a template for (A6 <c>region_templates</c>); a system with none isn't in it.</summary>
    public Dictionary<string, IReadOnlyList<string>> Regions { get; } = new(StringComparer.Ordinal);

    public Dictionary<string, IReadOnlyList<ModelCandidate>> CardCandidates { get; } = new(StringComparer.Ordinal);

    /// <summary>Each card's logo, by system id (or the virtual cards' ids); empty when no card shows one.</summary>
    public Dictionary<string, ThemeLogo> Logos { get; } = new(StringComparer.Ordinal);

    /// <summary>A region's games' key in <see cref="GameCandidates"/>; a system's id has no '|'.</summary>
    public static string RegionKey(string systemId, string region) => systemId + "|" + region;

    private bool AnyCardShowsLogo()
    {
        foreach (var candidates in CardCandidates.Values)
        {
            foreach (var candidate in candidates)
            {
                if (candidate.CardSlots is { } slots)
                {
                    foreach (var chain in slots.Values)
                    {
                        if (chain.UsesMedia)
                        {
                            return true;
                        }
                    }
                }
            }
        }

        return false;
    }

    /// <summary>Loads and resolves the theme <paramref name="themeId"/> names. Thread pool only.</summary>
    /// <param name="builtIns">The app's own themes (<see cref="ThemeCatalog.BuiltInSources"/>), read once at boot.</param>
    /// <param name="baseTheme">The base theme, if it's already loaded (at boot, while config loads).</param>
    /// <param name="allowBase">Whether <paramref name="themeId"/> may be the base theme alone (<c>--theme=memory-card</c>).</param>
    public static ThemePlan Build(
        AppConfig config, PlatformPaths paths, string themeId, IReadOnlyList<ThemeSource> builtIns, ThemeLoadResult? baseTheme = null, bool allowBase = false)
    {
        var diagnostics = new List<Diagnostic>();
        var users = ThemeCatalog.UserSources(System.IO.Path.Combine(paths.ConfigDir, ThemeLoader.FolderName), diagnostics);
        var themes = ThemeCatalog.Load(builtIns, users, themeId, diagnostics, baseTheme, allowBase);
        var resolver = new ModelResolver(themes.Active, themes.Base, UserModels.Find(paths.ConfigDir), config, paths.DataDir);
        diagnostics.AddRange(resolver.Diagnostics);
        return new ThemePlan(themes, resolver, diagnostics, config, paths);
    }
}

/// <summary>
/// Main thread: loads a <see cref="ThemePlan"/>'s models, trying each system's candidates in order until one loads, and
/// then gives the grids their templates, the slot layout, and each system's look and colour. Every system's games'
/// templates are loaded, but only the shown systems' cards (2026-10-27, <see cref="UseShownSystems"/>).
/// </summary>
public sealed class ThemeRuntime
{
    private readonly ModelLoader _loader;
    private readonly Dictionary<string, int> _gameChoice = new(StringComparer.Ordinal);
    private readonly Dictionary<string, int> _cardChoice = new(StringComparer.Ordinal);
    private readonly List<ItemTemplate> _gameTemplates = [];
    private readonly List<ItemTemplate> _cardTemplates = [];
    private readonly Dictionary<string, int> _gameTemplateOf = new(StringComparer.Ordinal);
    private readonly Dictionary<string, Dictionary<string, int>> _regionTemplateOf = new(StringComparer.Ordinal);
    private readonly Dictionary<string, int> _cardTemplateOf = new(StringComparer.Ordinal);
    private readonly Dictionary<string, ModelCandidate> _choices = new(StringComparer.Ordinal);
    private readonly Dictionary<string, int> _chosenTemplateOf = new(StringComparer.Ordinal);
    private HashSet<string> _shownCards = WithVirtualCards([]);
    private bool _shownKnown;

    public ThemeRuntime(ThemePlan plan, ModelLoader loader)
    {
        Plan = plan;
        _loader = loader;
        foreach (var system in plan.GameCandidates.Keys)
        {
            _gameChoice[system] = 0;
        }

        foreach (var system in plan.CardCandidates.Keys)
        {
            _cardChoice[system] = 0;
        }
    }

    public ThemePlan Plan { get; }

    /// <summary>
    /// True once every system has a loaded model for its games, and every shown system (<see cref="UseShownSystems"/>)
    /// one for its card.
    /// </summary>
    public bool Ready { get; private set; }

    /// <summary>
    /// True from when the shown systems change, once ready, until <see cref="PollCards"/> has the cards they need.
    /// </summary>
    public bool CardsPending { get; private set; }

    public IReadOnlyList<ItemTemplate> GameTemplates => _gameTemplates;

    public IReadOnlyList<ItemTemplate> CardTemplates => _cardTemplates;

    /// <summary>Which slots the games grid streams media for.</summary>
    public SlotLayout Layout { get; private set; } = SlotLayout.Empty;

    /// <summary>Which slots the systems grid streams logos for (A6 logos/); empty for a theme whose cards show none.</summary>
    public SlotLayout CardLayout { get; private set; } = SlotLayout.Empty;

    public float TransitionSeconds => Plan.Active.LookTransitionMs / 1000f;

    /// <summary>Main thread, each frame until <see cref="Ready"/>: advances loading. True when it has just become ready.</summary>
    public bool Poll()
    {
        if (Ready)
        {
            return false;
        }

        // The games' templates and the virtual cards start loading at once; the systems' cards once the shown systems
        // are known (at boot, once the library is open).
        _loader.Poll();
        var waiting = Advance(Plan.GameCandidates, _gameChoice, systemCard: false, null)
            | Advance(Plan.CardCandidates, _cardChoice, systemCard: true, _shownCards)
            | AdvanceChoices();
        if (waiting || !_shownKnown)
        {
            return false;
        }

        Collect(Plan.GameCandidates, _gameChoice, false, _gameTemplates, _gameTemplateOf, null);
        Collect(Plan.CardCandidates, _cardChoice, true, _cardTemplates, _cardTemplateOf, _shownCards);
        CollectChoices();
        CollectRegions();
        if (_gameTemplates.Count == 0 || _cardTemplates.Count == 0)
        {
            throw new InvalidOperationException($"No model of the theme '{Plan.Active.Id}' or the base theme could be loaded (see the warnings above).");
        }

        Layout = new SlotLayout(_gameTemplates);
        CardLayout = new SlotLayout(_cardTemplates);
        CardsPending = false;
        Ready = true;
        return true;
    }

    /// <summary>
    /// Main thread: the systems the grid shows (2026-10-27), whose cards are loaded; Favourites, Recently played, All
    /// games and the default card always are. Before <see cref="Ready"/>, the theme waits for it. Once ready, a change
    /// makes <see cref="CardsPending"/> true: the new systems' cards load in the background (their entries show the
    /// default card meanwhile), and <see cref="PollCards"/> says when the cards are collected again, to be applied, so
    /// the systems no longer shown can be freed.
    /// </summary>
    public void UseShownSystems(IReadOnlyCollection<string> systemIds)
    {
        var shown = WithVirtualCards(systemIds);
        if (_shownKnown && shown.SetEquals(_shownCards))
        {
            return;
        }

        _shownCards = shown;
        _shownKnown = true;
        CardsPending |= Ready;
    }

    /// <summary>
    /// Main thread, each frame while <see cref="CardsPending"/>: loads the shown systems' cards. True once they're in
    /// and <see cref="CardTemplates"/>, the card indices and <see cref="CardLayout"/> are built again for them.
    /// </summary>
    public bool PollCards()
    {
        if (!CardsPending || !Ready)
        {
            return false;
        }

        _loader.Poll();
        if (Advance(Plan.CardCandidates, _cardChoice, systemCard: true, _shownCards))
        {
            return false;
        }

        _cardTemplates.Clear();
        _cardTemplateOf.Clear();
        Collect(Plan.CardCandidates, _cardChoice, true, _cardTemplates, _cardTemplateOf, _shownCards);
        CardLayout = new SlotLayout(_cardTemplates);
        CardsPending = false;
        return true;
    }

    private static HashSet<string> WithVirtualCards(IReadOnlyCollection<string> systemIds) =>
        new(systemIds, StringComparer.Ordinal) { ThemePlan.VirtualCards, Navigator.FavouritesId, Navigator.RecentlyPlayedId, Navigator.AllGamesId };

    /// <summary>The games grid template index for a system's games (the first template for a system it doesn't know).</summary>
    public int GameTemplateOf(string systemId) => _gameTemplateOf.TryGetValue(systemId, out var t) ? t : 0;

    /// <summary>
    /// The games grid template index a game shows: its chosen template's when that's loaded, else its regions' (its
    /// region tag as written, as <see cref="GameDetails.Region"/> has it), else its system's.
    /// </summary>
    public int GameTemplateOf(string systemId, string? chosen, string? region) =>
        chosen is not null && ChosenTemplateOf(chosen) is var t and >= 0
            ? t
            : RegionTemplates.Pick(RegionCodes.Normalise(region), RegionTemplatesOf(systemId), GameTemplateOf(systemId));

    /// <summary>The games grid template index for each region code a theme gives the system's games one for; null for none.</summary>
    public Dictionary<string, int>? RegionTemplatesOf(string systemId) => _regionTemplateOf.GetValueOrDefault(systemId);

    /// <summary>The games grid template index of a template some game chose (2026-10-07), or -1 when it isn't loaded.</summary>
    public int ChosenTemplateOf(string templateId) => _chosenTemplateOf.TryGetValue(templateId, out var t) ? t : -1;

    /// <summary>
    /// Before the theme is applied: the templates games chose (<c>game_overrides.template</c>), loaded with the systems'
    /// so the slot layout covers them. An id neither theme has is left out (its games show their system's). Called
    /// after <see cref="Ready"/> (at boot the library opens after the theme), it makes the theme collect again.
    /// </summary>
    public void UseGameChoices(IReadOnlyCollection<string> templateIds)
    {
        var added = false;
        foreach (var id in templateIds)
        {
            if (!_choices.ContainsKey(id) && Plan.Resolver.GameChoice(id) is { } candidate)
            {
                _choices[id] = candidate;
                added = true;
            }
        }

        if (added && Ready)
        {
            Ready = false;
            _gameTemplates.Clear();
            _cardTemplates.Clear();
            _gameTemplateOf.Clear();
            _cardTemplateOf.Clear();
            _chosenTemplateOf.Clear();
            _regionTemplateOf.Clear();
        }
    }

    /// <summary>
    /// Main thread, once applied: a game's template was just chosen. True when the grid can draw it as it is: the
    /// template is one it already has (a system's, or another game's choice), or no theme has it (the game shows its
    /// system's). False when it must be loaded, and the theme loaded again with it, for its slots to be streamed.
    /// </summary>
    public bool UseGameChoice(string templateId)
    {
        if (_chosenTemplateOf.ContainsKey(templateId))
        {
            return true;
        }

        if (Plan.Resolver.GameChoice(templateId) is not { } candidate)
        {
            return true;
        }

        var index = _loader.Get(candidate, systemCard: false) is { } template ? _gameTemplates.IndexOf(template) : -1;
        if (index < 0)
        {
            return false;
        }

        _choices[templateId] = candidate;
        _chosenTemplateOf[templateId] = index;
        return true;
    }

    /// <summary>The systems grid template index for a card (a system's id, or a virtual card's); null for the default card.</summary>
    public int CardTemplateOf(string? systemId) =>
        _cardTemplateOf.TryGetValue(systemId ?? ThemePlan.VirtualCards, out var t) ? t : _cardTemplateOf[ThemePlan.VirtualCards];

    /// <summary>
    /// The candidate a system's games use, once ready (the options panel says which: M7); null if none loaded. With
    /// <paramref name="region"/> (a game's region tag as written), the one its region's games use.
    /// </summary>
    public ModelCandidate? GameModelInUse(string systemId, string? region = null)
    {
        var system = GameTemplateOf(systemId);
        var picked = RegionTemplates.Pick(RegionCodes.Normalise(region), RegionTemplatesOf(systemId), system);
        if (picked != system)
        {
            foreach (var (code, index) in _regionTemplateOf[systemId])
            {
                if (index == picked)
                {
                    return InUse(Plan.GameCandidates, _gameChoice, ThemePlan.RegionKey(systemId, code));
                }
            }
        }

        return InUse(Plan.GameCandidates, _gameChoice, systemId);
    }

    /// <summary>
    /// The candidate a system's card uses, once ready; null if none loaded. For a system not shown, whose card isn't
    /// loaded, the one it would try first.
    /// </summary>
    public ModelCandidate? CardModelInUse(string systemId) => InUse(Plan.CardCandidates, _cardChoice, systemId);

    private static ModelCandidate? InUse(Dictionary<string, IReadOnlyList<ModelCandidate>> lists, Dictionary<string, int> choice, string systemId) =>
        lists.TryGetValue(systemId, out var candidates) && choice.TryGetValue(systemId, out var index) && index < candidates.Count
            ? candidates[index]
            : null;

    public ThemeLook LookFor(string? systemId) => Plan.Resolver.LookFor(systemId);

    /// <summary>A card's logo (a system's id, or a virtual card's), or null for none.</summary>
    public MediaRef? LogoOf(string id) => Plan.Logos.TryGetValue(id, out var logo) ? logo.Media : null;

    /// <summary>A system's colour: the theme's, else one made from its id.</summary>
    public Color ColourOf(string systemId) => Palette.ForSystem(Plan.Resolver.ColourOf(systemId), systemId);

    /// <summary>Main thread: starts loading a per-game model (DataDir-relative path) and says where it stands.</summary>
    public ModelState RequestPerGame(string relativePath) => _loader.Request(Plan.Resolver.PerGame(relativePath), systemCard: false);

    /// <summary>The loaded per-game model, or null.</summary>
    public ItemTemplate? PerGame(string relativePath) => _loader.Get(Plan.Resolver.PerGame(relativePath), systemCard: false);

    /// <summary>The per-game model's file, as the loader knows it.</summary>
    public string PerGamePath(string relativePath) => Plan.Resolver.PerGame(relativePath).Path;

    /// <summary>Main thread: a per-game model's file changed, so it's loaded (and processed) again when next requested.</summary>
    public void ForgetPerGame(string relativePath) => _loader.ReleasePerGame(PerGamePath(relativePath));

    /// <summary>Main thread, each frame while per-game models load.</summary>
    public bool PollLoads() => (_loader.Pending > 0 || _loader.HasResults) && _loader.Poll();

    /// <summary>
    /// Requests each list's current candidate (only <paramref name="only"/>'s, when given); moves past failed ones. True
    /// while any is still loading.
    /// </summary>
    private bool Advance(Dictionary<string, IReadOnlyList<ModelCandidate>> lists, Dictionary<string, int> choice, bool systemCard, HashSet<string>? only)
    {
        var waiting = false;
        foreach (var (system, candidates) in lists)
        {
            if (only is not null && !only.Contains(system))
            {
                continue;
            }

            while (choice[system] < candidates.Count)
            {
                var state = _loader.Request(candidates[choice[system]], systemCard);
                if (state == ModelState.Failed)
                {
                    choice[system]++;
                    continue;
                }

                waiting |= state == ModelState.Loading;
                break;
            }
        }

        return waiting;
    }

    /// <summary>Requests the games' chosen templates. True while any is still loading; one that fails is left out.</summary>
    private bool AdvanceChoices()
    {
        var waiting = false;
        foreach (var candidate in _choices.Values)
        {
            waiting |= _loader.Request(candidate, systemCard: false) == ModelState.Loading;
        }

        return waiting;
    }

    private void CollectChoices()
    {
        foreach (var (id, candidate) in _choices)
        {
            if (_loader.Get(candidate, systemCard: false) is not { } template)
            {
                GD.PushWarning($"Themes: the template '{id}' a game chose couldn't be loaded; its games show their system's.");
                continue;
            }

            var index = _gameTemplates.IndexOf(template);
            if (index < 0)
            {
                index = _gameTemplates.Count;
                _gameTemplates.Add(template);
            }

            _chosenTemplateOf[id] = index;
        }
    }

    /// <summary>Each system's region codes' template indices, from their candidates as collected; a region none loaded for has the system's.</summary>
    private void CollectRegions()
    {
        foreach (var (systemId, regions) in Plan.Regions)
        {
            var indices = new Dictionary<string, int>(StringComparer.Ordinal);
            foreach (var region in regions)
            {
                indices[region] = _gameTemplateOf.TryGetValue(ThemePlan.RegionKey(systemId, region), out var t) ? t : GameTemplateOf(systemId);
            }

            _regionTemplateOf[systemId] = indices;
        }
    }

    private void Collect(
        Dictionary<string, IReadOnlyList<ModelCandidate>> lists, Dictionary<string, int> choice, bool systemCard,
        List<ItemTemplate> templates, Dictionary<string, int> indexOf, HashSet<string>? only)
    {
        foreach (var (system, candidates) in lists)
        {
            if (only is not null && !only.Contains(system))
            {
                continue;
            }

            if (choice[system] >= candidates.Count)
            {
                GD.PushWarning($"Themes: no model for {(system.Length == 0 ? "the default card" : system)} could be loaded; another system's is used.");
                continue;
            }

            var template = _loader.Get(candidates[choice[system]], systemCard)!;
            var index = templates.IndexOf(template);
            if (index < 0)
            {
                index = templates.Count;
                templates.Add(template);
            }

            indexOf[system] = index;
        }

        if (!indexOf.ContainsKey(ThemePlan.VirtualCards) && systemCard && templates.Count > 0)
        {
            indexOf[ThemePlan.VirtualCards] = 0;
        }
    }
}
