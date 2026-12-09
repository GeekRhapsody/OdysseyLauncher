using System;
using System.Globalization;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Screens;

/// <summary>
/// "Downloading <title>" over the whole screen (A5 RomM, "Downloading"): a game coming from the RomM server
/// (<see cref="RommService.DownloadAsync"/> on a worker), with a bar, how much has arrived, the speed and the time left.
/// B asks whether to stop; what has arrived is kept, so downloading the game again carries on from there. Once it's
/// here, the screen closes and <c>done</c> gets the game, now on this computer, to launch; a failure is told in a dialog.
/// </summary>
public sealed partial class DownloadScreen : UiPanel
{
    private const double RefreshSeconds = 0.25;

    /// <summary>How much each new reading moves the speed shown: enough to follow a change, not to flicker.</summary>
    private const double SpeedSmoothing = 0.3;

    private static readonly Hint[] Hints = [new("Stop", Prompt.Back)];

    private readonly RommService _romm;
    private readonly RommDownloadPlan _plan;
    private readonly MainThreadQueue _queue;
    private readonly Action<GameDetails> _done;
    private readonly CancellationTokenSource _cancel = new();
    private readonly ProgressSink _progress;
    private readonly ProgressBar _bar;
    private readonly Label _amount;
    private readonly Label _rate;
    private RommDownloadProgress _shown;
    private double _sinceRefresh;
    private double _bytesPerSecond;
    private bool _started;
    private bool _ended;

    public DownloadScreen(RommService romm, RommDownloadPlan plan, MainThreadQueue queue, Action<GameDetails> done)
        : base(plan.Game.Title, Vector2.Zero, PanelPlacement.FullScreen)
    {
        _romm = romm;
        _plan = plan;
        _queue = queue;
        _done = done;
        _progress = new ProgressSink(new RommDownloadProgress(plan.DoneBytes, plan.TotalBytes));
        _shown = _progress.Last;

        var centre = new CenterContainer { SizeFlagsVertical = SizeFlags.ExpandFill, MouseFilter = MouseFilterEnum.Ignore };
        Body.AddChild(centre);
        var column = new VBoxContainer { CustomMinimumSize = new Vector2(720, 0), MouseFilter = MouseFilterEnum.Ignore };
        column.AddThemeConstantOverride("separation", 14);
        centre.AddChild(column);
        var title = UiStyle.Label($"Downloading {plan.Game.Title}", UiStyle.Title, wrap: true);
        title.HorizontalAlignment = HorizontalAlignment.Center;
        column.AddChild(title);
        var from = UiStyle.Label($"From your RomM server into {plan.Folder}", UiStyle.Detail, wrap: true);
        from.HorizontalAlignment = HorizontalAlignment.Center;
        column.AddChild(from);
        _bar = JobsHud.Bar(Fraction(_shown));
        column.AddChild(_bar);
        _amount = UiStyle.Label(Amount(_shown), UiStyle.Body);
        _amount.HorizontalAlignment = HorizontalAlignment.Center;
        column.AddChild(_amount);
        _rate = UiStyle.Label("Starting…", UiStyle.Detail);
        _rate.HorizontalAlignment = HorizontalAlignment.Center;
        column.AddChild(_rate);
        var hints = new HintBar(UiStyle.Hint) { SizeFlagsHorizontal = SizeFlags.ShrinkCenter };
        column.AddChild(hints);
        hints.Show(Hints);
    }

    public override Control? DefaultFocus => null;

    /// <summary>Menu would open the settings under it: ignored while the game downloads.</summary>
    public override bool Handle(NavCommand command) => command == NavCommand.Menu;

    /// <summary>B: asks whether to stop, saying what's kept.</summary>
    public override void GoBack()
    {
        if (_ended || _cancel.IsCancellationRequested)
        {
            return;
        }

        ConfirmDialog.Ask(Layer, "Stop the download?",
            $"What has arrived is kept: downloading {_plan.Game.Title} again carries on from there.",
            "Stop", "Keep going", stop =>
            {
                if (stop && !_ended)
                {
                    _cancel.Cancel();
                    _rate.Text = "Stopping…";
                }
            });
    }

    public override void Tick(double delta)
    {
        base.Tick(delta);
        if (!_started)
        {
            _started = true;
            Start();
        }

        // A few times a second, and only when it moved on: a label's text is a string made per change.
        _sinceRefresh += delta;
        var now = _progress.Last;
        if (_sinceRefresh < RefreshSeconds || now == _shown || _cancel.IsCancellationRequested)
        {
            return;
        }

        var speed = (now.Received - _shown.Received) / _sinceRefresh;
        _bytesPerSecond = _bytesPerSecond <= 0 ? speed : _bytesPerSecond + (SpeedSmoothing * (speed - _bytesPerSecond));
        _sinceRefresh = 0;
        _shown = now;
        _bar.Value = Fraction(now);
        _amount.Text = Amount(now);
        _rate.Text = _bytesPerSecond > 0
            ? $"{UiStyle.Size((long)_bytesPerSecond)}/s · {TimeLeft((now.Total - now.Received) / _bytesPerSecond)}"
            : "Waiting for the server…";
    }

    private static double Fraction(RommDownloadProgress progress) => progress.Total > 0 ? (double)progress.Received / progress.Total : 0;

    private static string Amount(RommDownloadProgress progress) => $"{UiStyle.Size(progress.Received)} of {UiStyle.Size(progress.Total)}";

    private static string TimeLeft(double seconds) => seconds switch
    {
        < 60 => "less than a minute left",
        < 3600 => string.Create(CultureInfo.InvariantCulture, $"about {Math.Ceiling(seconds / 60):0} min left"),
        _ => string.Create(CultureInfo.InvariantCulture, $"about {seconds / 3600:0.#} h left"),
    };

    private void Start()
    {
        var token = _cancel.Token;
        _ = Task.Run(async () =>
        {
            try
            {
                var game = await _romm.DownloadAsync(_plan, _progress, token).ConfigureAwait(false);
                _queue.Post(() => End(game, null));
            }
            catch (OperationCanceledException)
            {
                GD.Print($"RomM: the download of {_plan.Game.Title} was stopped; what arrived is kept.");
                _queue.Post(() => End(null, null));
            }
            catch (RommDownloadException e)
            {
                GD.Print($"RomM: {_plan.Game.Title} wasn't downloaded: {e.Message}");
                _queue.Post(() => End(null, e.Message));
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: downloading {_plan.Game.Title} failed: {e}");
                _queue.Post(() => End(null, e.Message));
            }
        }, token);
    }

    /// <param name="game">The game, now on this computer; null when it was stopped or failed.</param>
    /// <param name="failure">Why it failed, for the dialog; null when it didn't.</param>
    private void End(GameDetails? game, string? failure)
    {
        _ended = true;
        var layer = Layer;
        if (!IsInstanceValid(this))
        {
            return;
        }

        // A "stop?" question still open goes with the screen.
        if (layer?.Top is ConfirmDialog question)
        {
            question.Close();
        }

        Close();
        if (failure is not null && layer is not null)
        {
            ConfirmDialog.Tell(layer, $"{_plan.Game.Title} wasn't downloaded", failure);
        }
        else if (game is not null)
        {
            _done(game);
        }
    }

    public override void OnClosed()
    {
        // Closed some other way while it works (the launcher quitting): stop, keeping what arrived.
        if (!_ended)
        {
            _cancel.Cancel();
        }
    }

    /// <summary>The worker's latest progress, read a few times a second (<see cref="Progress{T}"/> would post through Godot's context, unbudgeted).</summary>
    private sealed class ProgressSink(RommDownloadProgress first) : IProgress<RommDownloadProgress>
    {
        private readonly object _gate = new();
        private RommDownloadProgress _last = first;

        public RommDownloadProgress Last
        {
            get
            {
                lock (_gate)
                {
                    return _last;
                }
            }
        }

        public void Report(RommDownloadProgress value)
        {
            lock (_gate)
            {
                _last = value;
            }
        }
    }
}
