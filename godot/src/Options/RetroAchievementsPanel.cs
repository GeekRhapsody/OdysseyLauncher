using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Profiles;
using Launcher.Core.RetroAchievements;
using Launcher.Core.Scraping;

namespace Launcher.App.Options;

/// <summary>
/// A game's RetroAchievements tab (docs/ARCHITECTURE.md A5 "RetroAchievements"): the current profile's own progress in its
/// achievements, each with its badge, the newest unlocked first, then the locked ones in the set's order. What was kept
/// from last time shows at once, and the answer replaces it. Without a key, an account or a match it says so, with the
/// row that puts it right where the profile may. Everything is read, fetched and decoded on the thread pool.
/// </summary>
public sealed partial class RetroAchievementsPanel : ListPanel
{
    private const int SearchResults = 12;
    private const int BadgesAtOnce = 4;

    /// <summary>What a frame may spend on adding rows: a set can have hundreds, which at once would stall the launcher.</summary>
    private const double RowsBudgetMs = 4;

    private static readonly Vector2 BadgeSize = new(52, 52);

    /// <summary>RetroAchievements' badges are 64 pixels.</summary>
    private static readonly Vector2I BadgePixels = new(64, 64);

    private readonly ItemOptions _options;
    private readonly GameDetails _game;
    private readonly RaView? _madeUp;
    private readonly CancellationTokenSource _closed = new();
    private readonly Dictionary<int, SettingRow> _rows = [];
    private readonly Dictionary<(string Badge, bool Locked), ImageTexture?> _badges = [];
    private readonly Queue<Action> _pending = new();
    private RaView? _shown;
    private Profile? _player;
    private Label? _state;
    private int _generation;

    /// <param name="madeUp">For <c>--open=achievements</c>: shown as it is, with drawn badges and nothing fetched.</param>
    public RetroAchievementsPanel(ItemOptions options, GameDetails game, RaView? madeUp = null)
        : base("RetroAchievements")
    {
        _options = options;
        _game = game;
        _madeUp = madeUp;
        AddNote("Reading…");
        SetHints(CommonHints.ChooseBack);
        _options.Settings.ConfigApplied += OnConfigApplied;
        Reload();
    }

    /// <summary>Adds the next achievements' rows, as many as the frame has time for.</summary>
    public override void Tick(double delta)
    {
        base.Tick(delta);
        if (_pending.Count == 0)
        {
            return;
        }

        var started = Stopwatch.GetTimestamp();
        do
        {
            _pending.Dequeue()();
        }
        while (_pending.Count > 0 && Stopwatch.GetElapsedTime(started).TotalMilliseconds < RowsBudgetMs);
    }

    private ProfileRules Rules => _options.Settings.Services.Config.Settings.Profiles.Rules;

    public override void OnClosed()
    {
        _options.Settings.ConfigApplied -= OnConfigApplied;
        _generation++;
        _closed.Cancel();
        foreach (var badge in _badges.Values)
        {
            badge?.Dispose();
        }

        _badges.Clear();
    }

    /// <summary>Back from the key's page, which isn't in settings.toml.</summary>
    public override void OnRevealed()
    {
        if (_shown?.Status is RaStatus.NoKey or RaStatus.Failed)
        {
            Reload();
        }
    }

    private void OnConfigApplied(AppConfig config)
    {
        if (config.Settings.Profiles.Current != _player)
        {
            // Another player, or their account: built again, even for the same progress.
            _state = null;
            Reload();
        }
    }

    private void Reload()
    {
        var generation = ++_generation;
        _player = _options.Settings.Services.Config.Settings.Profiles.Current;
        if (_madeUp is not null)
        {
            _options.Ui.Queue.Post(() => ShowIfCurrent(generation, _madeUp));
            return;
        }

        var (service, player, game, queue, closed) = (_options.Settings.Services.RetroAchievements, _player, _game, _options.Ui.Queue, _closed.Token);
        _ = Task.Run(async () =>
        {
            try
            {
                await service.LoadAsync(game, player, view => queue.Post(() => ShowIfCurrent(generation, view)), closed).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                // The tab closed.
            }
            catch (Exception e)
            {
                GD.PushError($"RetroAchievements: {game.Key.SystemId}/{game.Key.PathKey}: {e}");
                queue.Post(() => ShowIfCurrent(generation, new RaView(RaStatus.Failed, Problem: "The achievements couldn't be read.")));
            }
        });
    }

    /// <summary>Main thread: shows a view, unless the tab closed or asked again meanwhile.</summary>
    private void ShowIfCurrent(int generation, RaView view)
    {
        if (generation != _generation || !IsInstanceValid(this))
        {
            return;
        }

        var same = _state is not null && _shown is { Progress: { } before } && view.Progress is { } now && _shown.Match == view.Match
            && before.Award == now.Award && before.Achievements.SequenceEqual(now.Achievements);
        _shown = view;
        if (same)
        {
            // The answer was what's there: only its age changed.
            ShowState(view);
            return;
        }

        ClearRows(out var focused);
        _rows.Clear();
        _pending.Clear();
        _state = null;
        Build(view);

        // The row that had the focus must be there to take it back.
        while (_rows.Count <= focused && _pending.TryDequeue(out var add))
        {
            add();
        }

        FocusRow(focused);
        LoadBadges(view.Progress);
    }

    private void Build(RaView view)
    {
        switch (view.Status)
        {
            case RaStatus.NotSupported:
                AddNote($"RetroAchievements has no achievements for {_options.SystemName(_game.Key.SystemId)} games.");
                return;
            case RaStatus.NoKey:
                BuildNoKey();
                return;
            case RaStatus.NoAccount:
                AddNote("Add your RetroAchievements account to see your achievements here. It's free to join at retroachievements.org.");
                AddRow("Add your account", "Sign in, or just your username", activated: () => RetroAchievementsAccount.Open(_options.Settings, this, _player!)).Opens = true;
                return;
            case RaStatus.UnknownVersion:
                AddNote("RetroAchievements doesn't know this version of the game, so playing it unlocks nothing. Another region or revision may work.", UiStyle.Warning);
                break;
            case RaStatus.NotFound:
                AddNote("RetroAchievements has no achievements for a game with this title.");
                break;
            case RaStatus.Failed:
                AddNote(view.Problem ?? "The achievements couldn't be read.", UiStyle.Warning);
                AddRow("Try again", activated: Reload);
                break;
            default:
                BuildProgress(view, view.Progress!);
                return;
        }

        AddChoice(view.Match);
    }

    private void BuildNoKey()
    {
        if (!Rules.Allows(AdminRight.Settings))
        {
            AddNote("An Admin sets up RetroAchievements in Settings, Library.");
            return;
        }

        AddNote("The launcher needs a RetroAchievements web API key. One key does for every player.");
        AddRow("Set up RetroAchievements", "Settings, Library, RetroAchievements", activated: () => Layer.Push(new ProviderPage(_options.Settings, RaService.Provider))).Opens = true;
    }

    private void BuildProgress(RaView view, RaProgress progress)
    {
        if (progress.Achievements.Count == 0)
        {
            AddNote("This game has no achievements yet.");
            AddChoice(view.Match);
            return;
        }

        AddRow($"{progress.Earned} of {progress.Achievements.Count} unlocked",
            string.Create(CultureInfo.InvariantCulture, $"{progress.EarnedPoints:N0} of {progress.Points:N0} points · {progress.EarnedHardcore} in hardcore mode"), AwardName(progress.Award))
            .ValueColour = UiStyle.Good;
        _state = AddNote(string.Empty);
        ShowState(view);
        if (view.Match?.Method == RaMatchMethod.Title)
        {
            AddNote("Matched by its title: the launcher can't check this file, so it may be a version that unlocks nothing.", UiStyle.Warning);
        }

        if (_player?.RetroAchievements is { SignedIn: false })
        {
            AddRow("Sign in to unlock achievements", "In the games you play here in RetroArch, PCSX2 and Dolphin", activated: () => RetroAchievementsAccount.Open(_options.Settings, this, _player)).Opens = true;
        }

        AddChoice(view.Match);
        AddAchievements("Unlocked", progress, progress.Achievements.Where(a => a.Earned is not null).OrderByDescending(a => a.Earned));
        AddAchievements("Locked", progress, progress.Achievements.Where(a => a.Earned is null).OrderBy(a => a.Order));
    }

    /// <summary>Whose progress it is, and how old when it isn't this moment's.</summary>
    private void ShowState(RaView view)
    {
        var from = view.Fetched is { } at ? at.ToLocalTime().ToString("d MMMM yyyy, HH:mm", CultureInfo.InvariantCulture) : string.Empty;
        _state!.Text = view switch
        {
            { Problem: { } problem } => $"{problem} This is from {from}.",
            { Updating: true } => $"{_player?.RetroAchievements?.Name}'s progress from {from}. Updating…",
            _ => $"{_player?.RetroAchievements?.Name}'s progress",
        };
    }

    private void AddAchievements(string section, RaProgress progress, IEnumerable<RaAchievement> achievements)
    {
        var list = achievements.ToList();
        if (list.Count == 0)
        {
            return;
        }

        _pending.Enqueue(() => AddSection($"{section} ({list.Count})"));
        foreach (var achievement in list)
        {
            _pending.Enqueue(() => AddAchievement(achievement, progress));
        }
    }

    private void AddAchievement(RaAchievement achievement, RaProgress progress)
    {
        var points = $"{achievement.Points} point{(achievement.Points == 1 ? string.Empty : "s")}";
        var detail = achievement is { Type: "missable", Earned: null } ? $"Missable · {achievement.Description}" : achievement.Description;
        var row = AddRow(achievement.Title, detail, $"{points}\n{(achievement.Earned is { } earned ? Date(earned) : Share(achievement, progress))}", () => Tell(achievement, progress));
        row.ValueColour = achievement.Earned is null ? UiStyle.Dim : UiStyle.Good;
        row.ShowPicture(BadgeSize);
        _rows[achievement.Id] = row;
        if (_badges.TryGetValue((achievement.Badge, achievement.Earned is null), out var badge))
        {
            row.SetPicture(badge);
        }
    }

    /// <summary>A on an achievement: everything about it, as a row cuts a long description short.</summary>
    private void Tell(RaAchievement achievement, RaProgress progress)
    {
        var text = $"{achievement.Description}\n\n{achievement.Points} point{(achievement.Points == 1 ? string.Empty : "s")}. {Share(achievement, progress)} of players have it.";
        text += achievement.Type switch
        {
            "missable" => " It can be missed.",
            "progression" => " It's part of finishing the game.",
            "win_condition" => " It finishes the game.",
            _ => string.Empty,
        };
        text += achievement switch
        {
            { Earned: null } => "\n\nNot unlocked yet.",
            { EarnedHardcore: { } hardcore } => $"\n\nUnlocked in hardcore mode on {Date(hardcore)}.",
            { Earned: { } earned } => $"\n\nUnlocked on {Date(earned)}.",
        };
        ConfirmDialog.Tell(Layer, achievement.Title, text);
    }

    private static string Share(RaAchievement achievement, RaProgress progress) =>
        progress.Players == 0 ? "0%" : (Math.Min(1.0, (double)achievement.Players / progress.Players) * 100).ToString("0.#", CultureInfo.InvariantCulture) + "%";

    private static string Date(DateTimeOffset at) => at.ToLocalTime().ToString("d MMMM yyyy", CultureInfo.InvariantCulture);

    private static string? AwardName(string? award) => award switch
    {
        "mastered" => "Mastered",
        "completed" => "Completed",
        "beaten-hardcore" => "Beaten in hardcore",
        "beaten-softcore" => "Beaten",
        _ => null,
    };

    // ---- Choosing the game ------------------------------------------------------------------------------

    /// <summary>An Admin's: the match is the game's, so every profile's.</summary>
    private void AddChoice(RaMatch? match)
    {
        if (!Rules.Allows(AdminRight.Editing))
        {
            return;
        }

        AddRow(match is null ? "Choose the game yourself" : "Change the game", match?.Method switch
        {
            RaMatchMethod.Manual => "Chosen by hand",
            RaMatchMethod.Hash => "Found by its file: this version unlocks achievements",
            RaMatchMethod.Romm => "Found by your RomM server",
            RaMatchMethod.Title => "Found by its title",
            _ => "Search RetroAchievements' games for this system",
        }, activated: () => OnScreenKeyboard.Open(Layer, new KeyboardRequest("Search RetroAchievements", _game.Title, Search, Placeholder: "The game's title"))).Opens = true;
        if (match?.Method == RaMatchMethod.Manual)
        {
            AddRow("Match it again", "Forget the choice", activated: () => Choose(null));
        }
    }

    private void Search(string term)
    {
        ShowStatus("Searching…", UiStyle.Dim);
        var (service, systemId, queue, closed) = (_options.Settings.Services.RetroAchievements, _game.Key.SystemId, _options.Ui.Queue, _closed.Token);
        _ = Task.Run(async () =>
        {
            IReadOnlyList<RaGame> found = [];
            string? problem = null;
            try
            {
                found = await service.SearchAsync(systemId, term, SearchResults, closed).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                return;
            }
            catch (Exception e)
            {
                problem = e is ProviderException failure ? RaService.Explain(failure) : e.Message;
            }

            queue.Post(() =>
            {
                if (IsInstanceValid(this) && !closed.IsCancellationRequested)
                {
                    Offer(found, problem);
                }
            });
        });
    }

    private void Offer(IReadOnlyList<RaGame> found, string? problem)
    {
        if (found.Count == 0)
        {
            ShowStatus(problem ?? "RetroAchievements has no games for this system.", UiStyle.Warning, 5);
            return;
        }

        ShowStatus(null);
        var choices = found.Select(g => new Choice(g.Id.ToString(CultureInfo.InvariantCulture), g.Title, $"{g.Achievements} achievements")).ToList();
        Layer.Push(new ChoicePanel("Choose the game", _game.Title, choices, _shown?.Match?.GameId.ToString(CultureInfo.InvariantCulture),
            choice => Choose(int.Parse(choice.Id, CultureInfo.InvariantCulture))));
    }

    private void Choose(int? raGameId)
    {
        ShowStatus("Saving…", UiStyle.Dim);
        var (service, key, queue) = (_options.Settings.Services.RetroAchievements, _game.Key, _options.Ui.Queue);
        _ = Task.Run(async () =>
        {
            string? problem = null;
            try
            {
                await service.ChooseAsync(key, raGameId, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushError($"RetroAchievements: {key.SystemId}/{key.PathKey}'s match couldn't be saved: {e.Message}");
                problem = $"Not saved: {e.Message}";
            }

            queue.Post(() =>
            {
                if (IsInstanceValid(this))
                {
                    ShowStatus(problem ?? "Saved.", problem is null ? UiStyle.Good : UiStyle.Warning, 3);
                    Reload();
                }
            });
        });
    }

    // ---- Badges -----------------------------------------------------------------------------------------

    /// <summary>Main thread: the badges not loaded yet, in the rows' order.</summary>
    private void LoadBadges(RaProgress? progress)
    {
        var wanted = (progress?.Achievements ?? []).Where(a => !_badges.ContainsKey((a.Badge, a.Earned is null)))
            .OrderByDescending(a => a.Earned ?? DateTimeOffset.MinValue).ThenBy(a => a.Order).ToList();
        if (wanted.Count == 0)
        {
            return;
        }

        var (service, queue, closed, madeUp) = (_options.Settings.Services.RetroAchievements, _options.Ui.Queue, _closed.Token, _madeUp is not null);
        _ = Task.Run(async () =>
        {
            try
            {
                await Parallel.ForEachAsync(wanted, new ParallelOptions { MaxDegreeOfParallelism = BadgesAtOnce, CancellationToken = closed }, async (achievement, token) =>
                {
                    var bytes = madeUp ? null : await service.GetBadgeAsync(achievement, token).ConfigureAwait(false);
                    var texture = madeUp ? MadeUpAchievements.Badge(achievement, BadgePixels) : bytes is null ? null : Thumbnails.FromBytes(bytes, BadgePixels);
                    queue.Post(() => BadgeLoaded(achievement, texture));
                }).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                // The tab closed.
            }
        });
    }

    private void BadgeLoaded(RaAchievement achievement, ImageTexture? texture)
    {
        if (!IsInstanceValid(this) || _closed.IsCancellationRequested || !_badges.TryAdd((achievement.Badge, achievement.Earned is null), texture))
        {
            texture?.Dispose();
            return;
        }

        if (_rows.TryGetValue(achievement.Id, out var row) && IsInstanceValid(row))
        {
            row.SetPicture(texture);
        }
    }
}
