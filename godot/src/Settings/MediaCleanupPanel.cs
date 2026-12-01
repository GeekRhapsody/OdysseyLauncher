using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Options;
using Launcher.App.Ui;
using Launcher.Core.Library;
using Launcher.Core.Media;

namespace Launcher.App.Settings;

/// <summary>
/// Cleans up the media folder (2026-12-01, A4 "Cleaning up the media folder"): every system's, from the media folder
/// page, or one system's, from its page. First it looks (the ROM folders rescanned, then the files no game would use:
/// <see cref="LibraryService.PlanMediaCleanupAsync"/>), then asks whether to move them into the media folder's
/// <c>Archived media</c> or delete them, then does it (<see cref="LibraryService.CleanUpMediaAsync"/>), each a panel of
/// this kind with a bar and Stop. It stays on top while it works (Menu doesn't close the settings), and closing the
/// window stops it first, then quits.
/// </summary>
public sealed partial class MediaCleanupPanel : UiPanel
{
    private static readonly Hint[] LookingHints = [new("Stop", Prompt.Accept, Prompt.Back)];
    private static readonly Hint[] WorkingHints = [new("Stop: what's done stays done", Prompt.Accept, Prompt.Back)];

    private readonly SettingsController _settings;
    private readonly string? _systemId;
    private readonly MediaCleanupPlan? _plan;
    private readonly MediaCleanupAction _action;
    private readonly Action _changed;
    private readonly CancellationTokenSource _cancel = new();
    private readonly Latest<JobProgress> _scan = new();
    private readonly Latest<MediaMoveProgress> _files = new();
    private readonly Label _counts;
    private readonly ProgressBar _bar;
    private readonly Button _stop;
    private JobProgress? _shownScan;
    private MediaMoveProgress _shownFiles = new(-1, 0, 0, 0);
    private SceneTree? _tree;
    private bool _started;
    private bool _quitWhenDone;

    /// <summary>Looks for one system's unused media (<paramref name="systemId"/>), or every system's.</summary>
    /// <param name="changed">Main thread: files were archived or deleted (the media folder page counts its files again).</param>
    public MediaCleanupPanel(SettingsController settings, string? systemId, Action changed)
        : this(settings, Title(settings, systemId), systemId, null, MediaCleanupAction.Archive, changed)
    {
    }

    private MediaCleanupPanel(SettingsController settings, string title, string? systemId, MediaCleanupPlan? plan, MediaCleanupAction action, Action changed)
        : base(title, new Vector2(760, 0), PanelPlacement.Centre, dimBelow: true)
    {
        _settings = settings;
        _systemId = systemId;
        _plan = plan;
        _action = action;
        _changed = changed;
        var what = plan is not null
            ? action == MediaCleanupAction.Archive ? $"Moving them into {MediaCleanup.ArchiveFolderName} in {settings.Services.Library.MediaDir}" : "Deleting them"
            : systemId is null ? "Rescanning your ROM folders, then looking for media no game uses" : $"Rescanning {SystemName(settings, systemId)}'s ROM folders, then looking for media none of its games uses";
        var text = UiStyle.Label(what, UiStyle.Body, wrap: true);
        text.CustomMinimumSize = new Vector2(700, 0);
        Body.AddChild(text);
        _counts = UiStyle.Label(plan is null ? "Starting…" : string.Empty, UiStyle.Detail);
        Body.AddChild(_counts);
        _bar = JobsHud.Bar(0);
        Body.AddChild(_bar);
        Body.AddChild(new Control { CustomMinimumSize = new Vector2(0, 8), MouseFilter = MouseFilterEnum.Ignore });
        var buttons = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.End, MouseFilter = MouseFilterEnum.Ignore };
        Body.AddChild(buttons);
        _stop = new Button { Text = "Stop", CustomMinimumSize = new Vector2(180, 46), FocusMode = FocusModeEnum.All };
        _stop.Pressed += Stop;
        buttons.AddChild(_stop);
        SetHints(plan is null ? LookingHints : WorkingHints);
        if (plan is not null)
        {
            ShowFiles(new MediaMoveProgress(0, plan.Files.Count, 0, plan.Bytes));
        }
    }

    /// <summary>Menu would close the settings under it: it's ignored until it's done.</summary>
    public override bool Handle(NavCommand command) => command == NavCommand.Menu;

    public override void GoBack() => Stop();

    public override void Tick(double delta)
    {
        base.Tick(delta);
        if (!_started)
        {
            _started = true;
            Start();
        }

        if (_cancel.IsCancellationRequested)
        {
            return;
        }

        // Only when it moved on: a label's text is a string made per change, not per frame.
        if (_plan is null)
        {
            if (_scan.Value is { } scan && !ReferenceEquals(scan, _shownScan))
            {
                ShowScan(scan);
            }
        }
        else if (_files.Value is { } files && files.Files != _shownFiles.Files)
        {
            ShowFiles(files);
        }
    }

    private void ShowScan(JobProgress progress)
    {
        _shownScan = progress;
        if (progress.Current is { } current)
        {
            _counts.Text = $"Scanning {current}";
            return;
        }

        _bar.Value = progress.Total > 0 ? (double)progress.Done / progress.Total : 0;
    }

    private void ShowFiles(MediaMoveProgress progress)
    {
        _shownFiles = progress;
        _counts.Text = string.Create(CultureInfo.InvariantCulture,
            $"{progress.Files:N0} of {progress.TotalFiles:N0} files · {UiStyle.Size(progress.Bytes)} of {UiStyle.Size(progress.TotalBytes)}");
        _bar.Value = progress.TotalFiles > 0 ? (double)progress.Files / progress.TotalFiles : 0;
    }

    private void Stop()
    {
        if (_cancel.IsCancellationRequested)
        {
            return;
        }

        _cancel.Cancel();
        _stop.Disabled = true;
        _counts.Text = "Stopping…";
    }

    public override void _Notification(int what)
    {
        base._Notification(what);
        if (what == NotificationWMCloseRequest && _tree is not null)
        {
            // AutoAcceptQuit is off while it works: stop, then quit.
            _quitWhenDone = true;
            Stop();
        }
    }

    public override void OnClosed() => _cancel.Cancel();

    private void Start()
    {
        _tree = GetTree();
        _tree.AutoAcceptQuit = false;
        if (_plan is null)
        {
            Look();
        }
        else
        {
            Clean(_plan);
        }
    }

    private void Look()
    {
        var library = _settings.Services.Library;
        var queue = _settings.Ui.Queue;
        var token = _cancel.Token;
        var systemId = _systemId;
        _ = Task.Run(async () =>
        {
            try
            {
                var plan = await library.PlanMediaCleanupAsync(systemId, _scan, token).ConfigureAwait(false);
                GD.Print(string.Create(CultureInfo.InvariantCulture,
                    $"Media clean-up: {plan.Files.Count} unused file(s), {plan.Bytes} bytes, in {systemId ?? "every system"}; skipped: {string.Join(", ", plan.SkippedSystems)}."));
                queue.Post(() => Found(plan));
            }
            catch (OperationCanceledException)
            {
                queue.Post(() => End("Stopped", "Nothing in the media folder was changed.", false));
            }
            catch (Exception e)
            {
                GD.PrintErr($"Media clean-up: looking failed: {e}");
                queue.Post(() => End("Couldn't look", $"The media folder couldn't be checked: {e.Message}", false));
            }
        });
    }

    /// <summary>Main thread: what was found, and the question what to do with it.</summary>
    private void Found(MediaCleanupPlan plan)
    {
        var layer = Layer;
        if (!End(null, null, false) || layer is null)
        {
            return;
        }

        var skipped = Skipped(_settings, plan);
        if (plan.Files.Count == 0)
        {
            var nothing = plan.SystemId is { } id && plan.SkippedSystems.Count > 0
                ? $"{SystemName(_settings, id)}'s ROM folders can't all be reached, so its media couldn't be checked. Connect the drive or share, then try again."
                : $"Every file in {(plan.SystemId is { } one ? $"{SystemName(_settings, one)}'s media" : "the media folder")} belongs to a game.{skipped}";
            ConfirmDialog.Tell(layer, "No unused media", nothing);
            return;
        }

        var count = string.Create(CultureInfo.InvariantCulture, $"{plan.Files.Count:N0} file{(plan.Files.Count == 1 ? string.Empty : "s")} ({UiStyle.Size(plan.Bytes)})");
        var whose = plan.SystemId is { } system ? $"none of {SystemName(_settings, system)}'s games uses" : "no game uses";
        layer.Push(new ChoicePanel("Unused media", $"{count} that {whose}", [
            new Choice("archive", $"Move them to {MediaCleanup.ArchiveFolderName}", "Into a dated folder in Archived media, in your media folder"),
            new Choice("delete", "Delete them", "For good: they don't go to the Recycle Bin"),
        ], null, choice =>
        {
            if (choice.Id == "archive")
            {
                layer.Push(new MediaCleanupPanel(_settings, "Archiving unused media", plan.SystemId, plan, MediaCleanupAction.Archive, _changed));
                return;
            }

            ConfirmDialog.Ask(layer, "Delete unused media?", $"Delete {count} for good? {(plan.Files.Count == 1 ? "It doesn't" : "They don't")} go to the Recycle Bin, and can't be brought back.",
                "Delete them", "Keep them", yes =>
                {
                    if (yes)
                    {
                        layer.Push(new MediaCleanupPanel(_settings, "Deleting unused media", plan.SystemId, plan, MediaCleanupAction.Delete, _changed));
                    }
                }, destructive: true);
        }, $"{Breakdown(plan)}{skipped}\n\nArchived files keep their system's and kind's folders ({Folders(plan.Files[0])}…), so copying a system's folder back into the media folder restores them."));
    }

    private void Clean(MediaCleanupPlan plan)
    {
        var library = _settings.Services.Library;
        var queue = _settings.Ui.Queue;
        var token = _cancel.Token;
        var action = _action;
        _ = Task.Run(async () =>
        {
            try
            {
                var result = await library.CleanUpMediaAsync(plan, action, _files, token).ConfigureAwait(false);
                GD.Print(string.Create(CultureInfo.InvariantCulture,
                    $"Media clean-up: {action}: {result.Done} done, {result.Failed} failed, {result.Gone} gone, {result.Kept} kept{(result.Cancelled ? ", stopped" : string.Empty)}{(result.ArchiveFolder is { } folder ? $", into {folder}" : string.Empty)}."));
                queue.Post(() => End(result.Cancelled ? "Stopped" : "Media cleaned up", Outcome(result, library.MediaCleanupLogPath()), result.Done > 0));
            }
            catch (OperationCanceledException)
            {
                queue.Post(() => End("Stopped", "Stopped before any file was touched.", false));
            }
            catch (Exception e)
            {
                GD.PrintErr($"Media clean-up: failed: {e}");
                queue.Post(() => End("The clean-up failed", e.Message, false));
            }
        });
    }

    private static string Outcome(MediaCleanupResult result, string logPath)
    {
        var text = new StringBuilder();
        var files = result.Done == 1 ? "file" : "files";
        if (result.Action == MediaCleanupAction.Archive)
        {
            text.Append(CultureInfo.InvariantCulture, $"{result.Done:N0} {files} moved to:\n{result.ArchiveFolder ?? MediaCleanup.ArchiveFolderName}\n\n");
        }
        else
        {
            text.Append(CultureInfo.InvariantCulture, $"{result.Done:N0} {files} deleted.\n\n");
        }
        if (result.Failed > 0)
        {
            text.Append(CultureInfo.InvariantCulture, $"{result.Failed:N0} couldn't be (another program may have had them open), and stay where they were. ");
        }

        if (result.Kept > 0)
        {
            text.Append(CultureInfo.InvariantCulture, $"{result.Kept:N0} belong to games added meanwhile, and were left alone. ");
        }

        if (result.Gone > 0)
        {
            text.Append(CultureInfo.InvariantCulture, $"{result.Gone:N0} had gone already. ");
        }

        return text.Append("Each file is listed in:\n").Append(logPath).ToString();
    }

    /// <summary>
    /// Main thread: closes the panel and, unless <paramref name="title"/> is null, says how it ended. False when the
    /// window was closed meanwhile (the app quits now) or the panel had gone already.
    /// </summary>
    private bool End(string? title, string? message, bool changed)
    {
        var layer = Layer;
        var tree = _tree;
        _tree = null;
        if (tree is not null)
        {
            tree.AutoAcceptQuit = true;
        }

        if (!IsInstanceValid(this) || layer is null)
        {
            return false;
        }

        Close();
        if (changed)
        {
            _changed();
        }

        if (_quitWhenDone && tree is not null)
        {
            GD.Print("Media clean-up: quitting, as the window was closed.");
            tree.Quit();
            return false;
        }

        if (title is not null)
        {
            ConfirmDialog.Tell(layer, title, message ?? string.Empty);
        }

        return true;
    }

    /// <summary>"By system: Mega Drive: 700 · SNES: 112 · …", or for one system its counts by kind.</summary>
    private string Breakdown(MediaCleanupPlan plan)
    {
        var counts = plan.SystemId is not null
            ? plan.Files.GroupBy(f => f.Kind).Select(g => (Name: GameMediaPanel.SlotName(g.Key), Count: g.Count()))
            : plan.Files.GroupBy(f => f.SystemId).Select(g => (Name: SystemName(_settings, g.Key), Count: g.Count()));
        var ordered = counts.OrderByDescending(c => c.Count).ThenBy(c => c.Name, StringComparer.Ordinal).ToList();
        var text = new StringBuilder(plan.SystemId is null ? "By system: " : "By kind: ");
        text.AppendJoin(" · ", ordered.Take(8).Select(c => string.Create(CultureInfo.InvariantCulture, $"{c.Name}: {c.Count:N0}")));
        if (ordered.Count > 8)
        {
            text.Append(CultureInfo.InvariantCulture, $" and {ordered.Count - 8:N0} more systems");
        }

        return text.Append('.').ToString();
    }

    /// <summary>"snes/covers/": the folders a file keeps in the archive.</summary>
    private static string Folders(MediaCleanupFile file)
    {
        var parts = file.Path.Split('/');
        return $"{parts[1]}/{parts[2]}/";
    }

    private static string Skipped(SettingsController settings, MediaCleanupPlan plan) =>
        plan.SkippedSystems.Count == 0 || plan.SystemId is not null
            ? string.Empty
            : $"\n\nNot checked, as their ROM folders can't all be reached: {string.Join(", ", plan.SkippedSystems.Select(id => SystemName(settings, id)))}.";

    private static string Title(SettingsController settings, string? systemId) =>
        systemId is null ? "Cleaning up the media folder" : $"Cleaning up {SystemName(settings, systemId)}'s media";

    private static string SystemName(SettingsController settings, string id) => settings.Services.Config.FindSystem(id)?.Name ?? id;

    /// <summary>A worker's latest progress, read once a frame (<see cref="Progress{T}"/> would post through Godot's context, unbudgeted).</summary>
    private sealed class Latest<T> : IProgress<T>
    {
        private readonly object _gate = new();
        private T? _value;
        private bool _has;

        /// <summary>The latest report, or null before the first.</summary>
        public T? Value
        {
            get
            {
                lock (_gate)
                {
                    return _has ? _value : default;
                }
            }
        }

        public void Report(T value)
        {
            lock (_gate)
            {
                _value = value;
                _has = true;
            }
        }
    }
}
