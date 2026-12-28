using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Diagnostics;
using Launcher.App.Grid;
using Launcher.App.Launching;
using Launcher.App.Models;
using Launcher.App.Navigation;
using Launcher.App.Options;
using Launcher.App.Screens;
using Launcher.App.Settings;
using Launcher.App.Textures;
using Launcher.App.Theming;
using Launcher.App.Ui;
using Launcher.Core;
using Launcher.Core.Config;
using Launcher.Core.Diagnostics;
using Launcher.Core.Library;
using Launcher.Core.Platform;

namespace Launcher.App.Boot;

/// <summary>
/// The main scene (A1 Boot, A3 boot path). Boots straight into the systems grid:
/// <list type="number">
/// <item>On the thread pool: settings and systems config, the theme (its manifests, and each system's model
/// candidates), then library.db and the systems query.</item>
/// <item>Meanwhile on the main thread: the camera, the cover array and the overlay; then, as soon as the theme is
/// resolved, its models load (Godot's loader threads for built-in ones, a worker for user files).</item>
/// <item>When both are done, the look and the grids are built and the systems grid is bound; the next drawn frame is
/// <c>interactive</c>.</item>
/// <item>After that, a warm-up spread over a few frames: every pipeline drawn once, the first cover upload, the
/// glyphs, the launch controller and the status indicators. Nothing is scanned at boot; systems never scanned are scanned after it
/// (every system, with <c>[scanning] scan_at_launch</c>).</item>
/// </list>
/// </summary>
public partial class Main : Node3D
{
    public const float FieldOfView = 40.0f;
    public const float CameraDistance = 6.2f;

    private const int CoverSlots = 64;
    private const int MaxSystemSlots = 64;

    /// <summary>Over everything the boot builds.</summary>
    private const int StartupLogoLayer = 50;

    private const float SystemRowsVisible = 2.7f;
    private const float GameRowsVisible = 3.2f;

    /// <summary>How long quitting waits for background work still calling into Godot (a model takes well under a second).</summary>
    private static readonly TimeSpan QuitWait = TimeSpan.FromSeconds(5);

    /// <summary>Command-line arguments that choose the window, which settings.toml's then leaves alone at boot.</summary>
    private static readonly string[] WindowArguments =
        ["--resolution", "--fullscreen", "-f", "--windowed", "-w", "--maximized", "-m", "--position", "--screen", "-e", "--editor"];

    /// <summary>Command-line arguments that choose the renderer, which settings.toml's driver then leaves alone.</summary>
    private static readonly string[] DriverArguments = ["--rendering-driver", "--rendering-method"];

    private readonly MainThreadQueue _queue = new();
    private readonly CancellationTokenSource _shutdown = new();
    private readonly ModelLoader _loader = new();
    private DebugOptions _options = DebugOptions.None;
    private AppServices? _services;
    private ThemePlan? _plan;
    private DisplaySettings? _bootDisplay;
    private ThemeRuntime? _theme;
    private LookStage? _look;
    private Wallpapers? _wallpapers;
    private Exception? _bootFailure;
    private Camera3D _camera = null!;
    private TextureStreamer? _streamer;
    private TextureStreamer? _cardStreamer;
    private ItemGrid? _systemsGrid;
    private ItemGrid? _gamesGrid;
    private InfoOverlay? _overlay;
    private CanvasLayer? _startupLogo;
    private Navigator? _navigator;
    private LaunchController? _launch;
    private ScrollBench? _scrollBench;
    private MemoryLog? _memoryLog;
    private UiLayer? _ui;
    private LibraryJobs? _jobs;
    private SettingsController? _settings;
    private IPowerControl? _power;
    private StatusBar? _statusBar;

    /// <summary>The current profile's id (A5 Profiles), to know when a saved config changes it.</summary>
    private string? _profileId;
    private Launcher.Core.Media.IVideoDecoder? _videoDecoder;
    private DeviceStatusMonitor? _deviceStatus;
    private Stage _stage = Stage.Loading;
    private int _warmUpFrame;
    private SubViewport? _glyphWarmUp;
    private bool _waitingForFirstFrame;
    private bool _choicesGiven;
    private bool _headless;
    private string _executableDir = ".";

    /// <summary>The display settings last applied, so a config change that leaves them alone doesn't touch the window.</summary>
    private DisplaySettings? _display;

    private enum Stage
    {
        Loading,
        WaitingForFrame,
        WarmingUp,
        Running,
        Failed,
    }

    public override void _Ready()
    {
        DebugHooks.Timeline.Mark(StartupMarks.MainReady);
        _options = DebugHooks.Options;
        _headless = DisplayServer.GetName() == "headless";
        GD.Print(
            $"Launcher.Core {CoreInfo.Version} | Godot {Engine.GetVersionInfo()["string"].AsString()} | " +
            $"{RuntimeInformation.FrameworkDescription} | " +
            $"{RenderingServer.GetCurrentRenderingMethod()}/{RenderingServer.GetCurrentRenderingDriverName()}");

        if (_options.MemoryLogPath is { } memoryLog)
        {
            _memoryLog = new MemoryLog(memoryLog);
            AddChild(_memoryLog);
        }

        var executableDir = Path.GetDirectoryName(OS.GetExecutablePath()) ?? ".";
        _executableDir = executableDir;

        // The app's own themes are a folder beside its executable, outside the PCK (A6 Locations); run from the editor
        // binary, the project's.
        var themesDir = OS.HasFeature("editor")
            ? ProjectSettings.GlobalizePath("res://" + Launcher.Core.Theming.ThemeLoader.FolderName)
            : Path.Combine(executableDir, Launcher.Core.Theming.ThemeLoader.FolderName);
        if (OS.HasFeature("editor"))
        {
            Launcher.Core.Launching.Saves.SigilSaves.UseEditorFolder(ProjectSettings.GlobalizePath("res://.godot/mono/temp/bin/Debug"));
            // Where a build puts OdysseyBrowser.exe, which an export has beside the launcher.
            Launcher.Core.Config.ConfigSources.UseEditorFolder(
                Path.GetFullPath(Path.Combine(ProjectSettings.GlobalizePath("res://"), "..", "src", "Launcher.Browser", "bin", "Debug", "net10.0")));
        }

        var options = _options;
        var token = _shutdown.Token;
        var headless = _headless;
        var badges = headless ? Task.CompletedTask : Task.Run(BadgeIcons.Load, token);
        _ = Task.Run(async () =>
        {
            try
            {
                var services = await AppServices.LoadAsync(options, executableDir, themesDir, headless ? null : ShowEarly, token).ConfigureAwait(false);
                await badges.ConfigureAwait(false);
                _services = services;
            }
            catch (Exception e) when (e is not OperationCanceledException)
            {
                _bootFailure = e;
            }
        }, token);

        if (_headless)
        {
            // No rendering: only the services, for --launch.
            return;
        }

        HoldLogo(true);
        NavInput.RegisterActions();
        MousePointer.Start();
        StartButtonPrompts();
        _camera = new Camera3D { Fov = FieldOfView, Position = new Vector3(0, 0, CameraDistance), Current = true };
        AddChild(_camera);

        // The environment, gradient and lights are made now, while the main thread would only wait; the theme's look
        // is shown on them once it's known.
        _wallpapers = new Wallpapers(_queue);
        _look = new LookStage(this, _camera, wallpapers: _wallpapers);
        ApplyRenderScale();
        GetViewport().SizeChanged += OnViewportSizeChanged;

        // Pool textures are created at boot and only updated while browsing (A3). The cover-class array is made now,
        // since nearly every theme's templates have a cover (A7); a theme's other slots get theirs once its models are in.
        if (!_options.NoTextures)
        {
            // POC: the games grid reads the scraped images themselves, not baked BC7 derivatives.
            _streamer = new TextureStreamer(CoverSlots, TextureStreamer.DefaultWorkers, directSources: true);
            _streamer.CreateBootArray();

            // The first layer update can take tens of milliseconds (M1), so it's done now, while the DB opens, rather
            // than in the first frames after interactive.
            _streamer.WarmUpload();
        }

        _overlay = new InfoOverlay { Visible = !_options.NoOverlay };
        AddChild(_overlay);

        // The settings screens' layer (M7): hidden and idle until the settings open. Its contents are built on demand.
        _ui = new UiLayer();
        AddChild(_ui);

        _startupLogo = new CanvasLayer { Layer = StartupLogoLayer, Name = "StartupLogo" };
        _startupLogo.AddChild(new StartupLogo());
        AddChild(_startupLogo);

        // The games grid needs nothing from the theme or the library until it's given templates, so it's built now,
        // while the main thread would only wait for them: its title atlas and slot-state texture are its dearest parts.
        _gamesGrid = new ItemGrid(_streamer, default, CoverSlots, blockSize: 160, spines: true, systemCards: false)
        {
            RowsVisible = GameRowsVisible,
            Name = "Games",
            Visible = false,
        };
        AddChild(_gamesGrid);
    }

    public override void _ExitTree()
    {
        _shutdown.Cancel();

        // Work on other threads still calling into Godot (a model's conversion, say) finishes before the engine shuts
        // down, or the process crashes in the interop; work not yet started never begins (GodotWork).
        var waited = System.Diagnostics.Stopwatch.StartNew();
        var left = GodotWork.Quit(QuitWait);
        if (left > 0)
        {
            GD.PushWarning($"Quit: {left} background job(s) still calling into Godot after {QuitWait.TotalSeconds:0} s; quitting anyway.");
        }
        else if (waited.ElapsedMilliseconds > 0)
        {
            GD.Print(FormattableString.Invariant($"Quit: waited {waited.Elapsed.TotalMilliseconds:0} ms for background work."));
        }
        if (_waitingForFirstFrame)
        {
            RenderingServer.FramePostDraw -= OnFramePostDraw;
        }

        _scrollBench?.Dispose();
        _deviceStatus?.Dispose();

        // A scrape still running pauses (it stays queued) before the library closes; so does a RomM sync.
        _romm?.Dispose();
        _jobs?.Dispose();
        _loader.FreeScenes();
        _streamer?.Dispose();
        _cardStreamer?.Dispose();
        _services?.Dispose();
    }

    public override void _Process(double delta)
    {
        _queue.Drain();
        switch (_stage)
        {
            case Stage.Loading:
                PollBoot();
                return;
            case Stage.Failed:
                return;
        }

        if (_headless)
        {
            return;
        }

        if (_stage == Stage.WarmingUp)
        {
            WarmUpStep();
        }

        _scrollBench?.Update(delta);
        StepNavScript();
        MousePointer.Tick(delta, _launch?.IsInputBlocked ?? false);
        _ui!.Update(delta);
        _jobs?.Jobs.Tick(delta);
        _statusBar?.Tick(delta);
        _navigator?.Update(delta);
        var dt = (float)delta;

        // The focused card's video, and a game's video and its sound, stop under the settings, a system's or a game's
        // details or options, and the power menu (a system's details play its card's video on their own view).
        _systemsGrid!.VideosSuspended = _ui.IsOpen;
        _systemsGrid.Tick(dt);
        _gamesGrid!.VideosSuspended = _ui.IsOpen;
        _gamesGrid.Tick(dt);
        _overlay!.UpdateLabels(_systemsGrid, _gamesGrid);
        _gamesGrid.PumpTextures(TextureStreamer.DefaultBudgetBytes, _options.UploadCap);
        if (_cardStreamer is { Layout.ChannelCount: > 0 })
        {
            _systemsGrid.PumpTextures(TextureStreamer.DefaultBudgetBytes, _options.UploadCap);
        }
    }

    // ---- Boot -----------------------------------------------------------------------------------

    /// <summary>What the main thread can start on before the library is open. Thread pool: <see cref="_plan"/> is written last.</summary>
    private void ShowEarly(ThemePlan plan, DisplaySettings display)
    {
        _bootDisplay = display;
        Volatile.Write(ref _plan, plan);
    }

    private void PollBoot()
    {
        if (_bootFailure is { } failure)
        {
            _stage = Stage.Failed;
            GD.PushError($"Boot failed: {failure}");
            if (!_headless)
            {
                _startupLogo?.QueueFree();
                HoldLogo(false);
                _overlay?.SetStatus($"Odyssey Launcher couldn't open its library. {failure.Message}");
            }

            if (_options.IsActive || _options.LaunchRequested)
            {
                GetTree().Quit(1);
            }

            return;
        }

        if (_headless)
        {
            if (_services is not null)
            {
                _stage = Stage.Running;
                if (_options.LaunchRequested)
                {
                    Launch().StartDebugLaunch(_options);
                }
            }

            return;
        }

        // The theme's models start loading as soon as the theme is resolved, while the DB opens.
        if (_theme is null && Volatile.Read(ref _plan) is { } plan)
        {
            // Before the grid's first frame, which can take seconds: a window that changes size loses what it shows, and
            // the logo is still drawn every frame here.
            ApplyDisplaySettings(_bootDisplay!, boot: true);

            // User models are processed into CacheDir/models/ and their problems logged to DataDir/logs/models.log (A7).
            _loader.UseFolders(plan.Paths.CacheDir, plan.Paths.DataDir, AppServices.CreateImageDecoder());
            _theme = new ThemeRuntime(plan, _loader);

            // The theme's wallpaper (A6 Background) is decoded on the thread pool meanwhile; the look shows its gradient
            // until it's in, and it fades in then.
            if (plan.Active.Look.Background.Wallpaper is { } wallpaper)
            {
                _wallpapers!.Request(wallpaper);
            }
        }

        // The templates games chose and the systems the grid shows (whose cards are loaded: 2026-10-27) are known once
        // the library is open; the theme isn't ready before then.
        if (_theme is not null && _services is { } opened && !_choicesGiven)
        {
            _choicesGiven = true;
            _theme.UseGameChoices(opened.GameTemplateChoices);
            _theme.UseShownSystems(Navigator.ShownSystemIds(opened.Systems, opened.Config));
        }

        try
        {
            if (_theme?.Poll() == true)
            {
                DebugHooks.Timeline.Mark(BootMarks.ModelsLoaded);
            }
        }
        catch (InvalidOperationException e)
        {
            _bootFailure = e;
            return;
        }

        // --boot-frames: a movie's boot lasts the same number of frames on every run.
        if (_services is not { } services || _theme is not { Ready: true } || Engine.GetFramesDrawn() < _options.BootFrames)
        {
            return;
        }

        BuildScene(services);
        _stage = Stage.WaitingForFrame;
        _waitingForFirstFrame = true;
        RenderingServer.FramePostDraw += OnFramePostDraw;
    }

    /// <summary>
    /// The first frames take seconds each on a CPU (the grid's first compiles every pipeline). Without a GPU, an X server
    /// keeps the logo in the window until <c>interactive</c>, whatever happens to the window (2026-12-23).
    /// </summary>
    private static void HoldLogo(bool hold)
    {
        if (DisplayServer.GetName() != "X11" || RenderingServer.GetVideoAdapterType() != RenderingDevice.DeviceType.Cpu)
        {
            return;
        }

        var display = (nint)DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.DisplayHandle);
        var window = (nint)DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle);
        if (!hold)
        {
            PlatformServices.ReleaseX11Picture(display, window);
            return;
        }

        var size = DisplayServer.WindowGetSize();
        using var picture = StartupLogo.Picture(size);
        var pixels = picture.GetData();
        for (var i = 0; i < pixels.Length; i += 4)
        {
            (pixels[i], pixels[i + 2]) = (pixels[i + 2], pixels[i]);
        }

        PlatformServices.HoldX11Picture(display, window, pixels, size.X, size.Y);
    }

    private void BuildScene(AppServices services)
    {
        _streamer?.SetFolders(services.Paths.CacheDir, services.Library.MediaDir, services.Library.RommArtDir);

        var clock = System.Diagnostics.Stopwatch.StartNew();
        var theme = _theme!;
        _look!.Show(theme.LookFor(null), 0);
        var lookMs = clock.Elapsed.TotalMilliseconds;
        _gamesGrid!.SetBackground(_look.Backdrop);
        _gamesGrid.SetMotion(theme.Plan.Active.Motion);
        _gamesGrid.SetTemplates(theme.GameTemplates);
        var templatesMs = clock.Elapsed.TotalMilliseconds;

        // Every system the grid can show fits in the pool, with room for the columns to change; the virtual systems are
        // 3 more. That's every enabled system, with games or not: the settings show the empty ones without a restart
        // (2026-10-27), and a pool can't grow, so one sized for fewer would cost the grid columns once they appear.
        var systemSlots = Math.Clamp(services.Systems.Count + 3 + ItemGrid.MaxColumns, 24, MaxSystemSlots);

        // The cards' logos (A6 logos/) stream through a streamer of their own, one worker, whose arrays are only made
        // for a theme whose cards show logos; for any other it's never asked for anything.
        if (!_options.NoTextures)
        {
            _cardStreamer = new TextureStreamer(systemSlots, 1);
            _cardStreamer.SetFolders(Launcher.Core.Media.ThemeLogos.CacheRoot(services.Paths.CacheDir), services.Library.MediaDir, services.Library.RommArtDir);
        }

        _systemsGrid = new ItemGrid(_cardStreamer, _look.Backdrop, systemSlots, blockSize: 192, spines: false, systemCards: true)
        {
            RowsVisible = SystemRowsVisible,
            Name = "Systems",
        };
        _systemsGrid.SetMotion(theme.Plan.Active.Motion);
        _systemsGrid.SetTemplates(theme.CardTemplates);
        var gridsMs = clock.Elapsed.TotalMilliseconds;
        AddChild(_systemsGrid);
        _gamesGrid.Visible = true;
        var addMs = clock.Elapsed.TotalMilliseconds;
        UpdateGridViews();
        // With only the cover class, the boot array is enough. Other slots' 256² array comes from a worker: the games grid
        // isn't on screen before then, and shows each slot's fallback if it is.
        _streamer?.Prepare(theme.Layout, _queue, _gamesGrid.EnableTextures);
        DebugHooks.Timeline.Mark(BootMarks.SceneBuilt);

        ButtonPrompts.Choose(_options.ButtonIcons ?? services.Config.Settings.Ui.ButtonIcons);
        ApplyUiSize(services.Config.Settings.Ui.Size);
        _navigator = new Navigator(services, _queue, _systemsGrid, _gamesGrid, _overlay!, _look, _loader, theme)
        {
            Streamer = _streamer,
            CardStreamer = _cardStreamer,
            LayoutOverride = _options.Layout,
        };
        AddChild(_navigator);
        _navigator.ShowSystems();
        _navigator.InstallCardLayout(theme);

        // Every template's pipeline is drawn in the first frame, faded into the background (A3), so it's compiled
        // before interactive rather than in a hitch just after it.
        _gamesGrid.BeginWarmUp();
        _startupLogo?.QueueFree();
        DebugHooks.Timeline.Mark(BootMarks.SystemsGridBound);
        GD.Print(FormattableString.Invariant($"Boot: look {lookMs:0.0} ms, games templates {templatesMs - lookMs:0.0} ms, systems grid {gridsMs - templatesMs:0.0} ms, added in {addMs - gridsMs:0.0} ms, bound in {clock.Elapsed.TotalMilliseconds - addMs:0.0} ms."));
        GD.Print($"Theme: '{theme.Plan.Active.Id}' ({theme.Plan.Active.Name}): {theme.GameTemplates.Count} game template(s), {theme.CardTemplates.Count} system model(s); media slots: {theme.Layout}.");
        DebugHooks.Theme = (theme.Plan.Active.Id, theme.Layout.ToString());

        var games = 0;
        foreach (var system in services.Systems)
        {
            games += system.GameCount;
        }

        var shownSystems = Navigator.SystemCards(services.Systems, services.Config).Count;

        DebugHooks.Library = new BenchLibrary(shownSystems + 2, games, null, 0);
        GCSettings.LatencyMode = GCLatencyMode.SustainedLowLatency;
    }

    private void OnFramePostDraw()
    {
        // Interactive: the systems grid, bound from the DB, is on screen and input is handled from here on.
        RenderingServer.FramePostDraw -= OnFramePostDraw;
        _waitingForFirstFrame = false;
        DebugHooks.MarkInteractive();
        CallDeferred(MethodName.OnInteractive);
    }



    private void OnInteractive()
    {
        HoldLogo(false);
        _memoryLog?.Mark("browsing");
        var ourCode = DebugHooks.Timeline.Between(StartupMarks.AutoloadEnterTree, StartupMarks.Interactive);
        var marks = new System.Text.StringBuilder();
        foreach (var (name, ms) in DebugHooks.Timeline.ToDictionary())
        {
            marks.Append(FormattableString.Invariant($" {name} {ms:0}"));
        }

        GD.Print(FormattableString.Invariant($"Boot: interactive, {ourCode:0.0} ms after our first code. Marks (ms since the process started):{marks}"));
        _stage = Stage.WarmingUp;
        _warmUpFrame = 0;
    }

    /// <summary>One step per frame, so no single frame carries the whole warm-up.</summary>
    private void WarmUpStep()
    {
        var step = _warmUpFrame++;
        switch (step)
        {
            case 0:
                _gamesGrid!.EndWarmUp();
                break;
            case 1:
                BuildSettings();
                break;
            case 2:
                _navigator!.Launcher = Launch();
                break;
            case >= 3 and < 3 + GlyphSteps:
                // The sizes the title atlases draw at, a third of printable ASCII per frame: a title's first
                // appearance would otherwise rasterise its glyphs mid-scroll.
                var glyph = step - 3;
                _glyphWarmUp?.QueueFree();
                _glyphWarmUp = GlyphWarmUp(
                    (glyph / GlyphChunks) switch
                    {
                        0 => _gamesGrid!.AtlasFontSizes.Block,
                        1 => _gamesGrid!.AtlasFontSizes.Spine,
                        _ => _systemsGrid!.AtlasFontSizes.Block,
                    },
                    glyph % GlyphChunks);
                AddChild(_glyphWarmUp);
                break;
            case 3 + GlyphSteps:
                _glyphWarmUp?.QueueFree();
                _glyphWarmUp = null;
                BuildStatusBar();
                BuildSounds();
                BuildPowerControl();
                _stage = Stage.Running;
                DebugHooks.Timeline.Mark(BootMarks.WarmUpDone);
                AfterWarmUp();
                break;
        }
    }

    private int _navScriptStep = -1;
    private int _navScriptWait;
    private bool _navScriptTurning;

    /// <summary>--nav-script: one step every few frames, through the navigator as the controller would.</summary>
    private void StepNavScript()
    {
        if (_navScriptStep < 0 || _navScriptStep >= _options.NavScript.Count || ++_navScriptWait < DebugOptions.NavScriptStepFrames)
        {
            return;
        }

        _navScriptWait = 0;
        if (_navScriptTurning)
        {
            SendTurn(0, 0);
        }

        var step = _options.NavScript[_navScriptStep++];
        var command = step switch
        {
            "up" => NavCommand.Up,
            "down" => NavCommand.Down,
            "left" => NavCommand.Left,
            "right" => NavCommand.Right,
            "pageup" => NavCommand.PageUp,
            "pagedown" => NavCommand.PageDown,
            "letterprevious" => NavCommand.LetterPrevious,
            "letternext" => NavCommand.LetterNext,
            "first" => NavCommand.First,
            "last" => NavCommand.Last,
            "accept" => NavCommand.Accept,
            "back" => NavCommand.Back,
            "favourite" => NavCommand.Favourite,
            "zoom" => NavCommand.Inspect,
            "menu" => NavCommand.Menu,
            "x" => NavCommand.Alternate,
            "y" => NavCommand.Secondary,
            "power" => NavCommand.Power,
            _ => NavCommand.None,
        };
        if (command != NavCommand.None && _ui!.IsOpen)
        {
            _ui.Run(command);
        }
        else if (command != NavCommand.None)
        {
            _navigator!.Run(command);
        }
        else if (step == "theme")
        {
            _navigator!.SwitchTheme(null);
        }
        else if (step == "rescan")
        {
            _navigator!.Rescan(null, RescanMedia.All);
        }
        else if (step == "quick-rescan")
        {
            _navigator!.Rescan(null, RescanMedia.SystemsWithNewGames);
        }
        else if (step is "click" or "scroll" or "type")
        {
            SendInput(step);
        }
        else if (step == "turn")
        {
            // The right stick held right and a little up until the next step.
            SendTurn(1, -0.6f);
        }

        GD.Print($"Nav script: {step} -> {(_ui!.Top is { } panel ? $"{panel.Name} '{panel.Heading}', focus {FocusName(GetViewport().GuiGetFocusOwner())}" : _navigator!.Describe())} (frame {Engine.GetFramesDrawn()})");
    }

    private void AfterWarmUp()
    {
        if (_options.NavScript.Count > 0)
        {
            _navScriptStep = 0;
        }

        var services = _services!;
        if (_options.LaunchRequested)
        {
            Launch().StartDebugLaunch(_options);
            return;
        }

        if (_options.BenchRequested && _options.BenchScenario == BenchScenario.Scroll)
        {
            _scrollBench = new ScrollBench(_navigator!, _streamer, _options, services);
            return;
        }

        if (_options.StartSystem is { } start && !_navigator!.EnterSystem(start, _options.StartIndex))
        {
            GD.PushWarning($"--start-system: '{start}' isn't in the systems grid.");
        }

        if (_options.Open is { } open)
        {
            OpenForDebug(open);
        }

        // A3: nothing is scanned at boot; the scans start now (StartScans), but not during a bench, which measures a
        // library as it is, nor while the setup is open (P4), whose ROMs folder may change: it starts them when it ends.
        if (!_options.BenchRequested)
        {
            // Covers with no derivative (the user's own art, or art from an earlier version) are baked after the
            // scans, or now if there are none (M4).
            _navigator!.BakeAfterScans = true;
            _navigator.BakeLogos();
            _ = services.CheckInstallsAsync();
            _romm?.Check();
            ReadFirmwareList();
            _scansHeld = _setup is not null;
            if (!_scansHeld)
            {
                StartScans();
            }
        }
    }

    /// <summary>
    /// The settings screen and what it drives (M7), built in the warm-up after interactive: the job runner (rescans
    /// and scrapes with progress, which the navigator's rescans use too), the progress cards, and the controller.
    /// </summary>
    private void BuildSettings()
    {
        var services = _services!;
        var navigator = _navigator!;

        // The theme's menus (A6 Menus) before any is built: its colours now, its font once loaded on a worker.
        MenuLook.Init(_queue, this);
        MenuLook.Use(navigator.Theme.Plan.Active.Menu);
        _jobs = new LibraryJobs(services, _queue);
        navigator.Jobs = _jobs;
        navigator.InputSuspended = () => _ui!.IsOpen;
        var hud = new JobsHud(_jobs.Jobs);
        AddChild(hud);
        _videoDecoder = PlatformServices.CreateVideoDecoder();
        var context = new UiContext(_ui!, _queue, PlatformServices.CreateFileLocations(services.Paths.HomeDir), services.Paths.HomeDir,
            services.Paths.DataDir, () => services.Config.Settings.RomRoot, AppServices.CreateImageDecoder(), _videoDecoder, PlatformServices.CreatePdfRenderer());
        _settings = new SettingsController(services, context, _jobs) { Rescan = navigator.Rescan, ThemesList = _options.ThemesList, UpdateFeed = _options.UpdateFeed };
        BuildRomm(navigator);
        navigator.PlayerWanted += ChoosePlayer;
        _profileId = services.Config.Settings.Profiles.Current?.Id;
        StartProfiles();
        _settings.ConfigApplied += config =>
        {
            _launch?.ApplyConfig(config);
            ApplyDisplaySettings(config.Settings.Display, boot: false);
            navigator.OnConfigChanged();
            _statusBar?.Apply(config.Settings.Ui);
            _statusBar?.ShowProfile(config.Settings.Profiles.Current?.Name);
            ShowCurrentAvatar();
            if (config.Settings.Profiles.Current?.Id != _profileId)
            {
                _profileId = config.Settings.Profiles.Current?.Id;
                navigator.OnProfileChanged();
            }

            OnRoleApplied(config.Settings.Profiles);

            ButtonPrompts.Choose(_options.ButtonIcons ?? config.Settings.Ui.ButtonIcons);
            ApplyUiSize(config.Settings.Ui.Size);
        };
        _settings.ThemeChosen += id =>
        {
            if (id != navigator.ThemeId)
            {
                navigator.SwitchTheme(id);
            }
        };

        // A download installed or updated the theme in use (A6 Downloading themes): loaded again from its new files.
        _settings.ThemeUpdated += id =>
        {
            if (id == navigator.ThemeId)
            {
                navigator.ReloadTheme();
            }
        };

        // The media folder moved (2026-10-04): sources are read there, per-game models' paths come from the theme's
        // resolution, and a rescan indexes it (only a folder used as it is has different files, but a move can leave some).
        _settings.MediaFolderChanged += mediaDir =>
        {
            _streamer?.SetFolders(services.Paths.CacheDir, mediaDir, services.Library.RommArtDir);
            _cardStreamer?.SetFolders(Launcher.Core.Media.ThemeLogos.CacheRoot(services.Paths.CacheDir), mediaDir, services.Library.RommArtDir);
            navigator.ReloadTheme();
            navigator.Rescan(null, RescanMedia.All);
        };
        navigator.SettingsRequested += () =>
        {
            if (!_ui!.IsOpen)
            {
                _settings.Open();
            }
        };

        // X on a system or a game: its options (M7 part 2). Scrapes and edits rename games in the grid in place.
        // Favourites and All games have a page of their own: their view and order (2026-11-10).
        var options = new ItemOptions(_settings, navigator);
        _settings.Options = options;
        navigator.SystemOptionsRequested += id =>
        {
            if (_ui!.IsOpen)
            {
                return;
            }

            if (id is Navigator.FavouritesId or Navigator.AllGamesId)
            {
                options.OpenList(id);
            }
            else
            {
                options.OpenSystem(id);
            }
        };
        navigator.GameOptionsRequested += id =>
        {
            if (!_ui!.IsOpen)
            {
                options.OpenGame(id);
            }
        };
        _jobs.GamesUpdated += navigator.OnGamesUpdated;
        _jobs.GameDeleted += navigator.OnGameDeleted;

        // The focused system card plays its theme's video (A6 Card videos), in the grid and on its details' view, and the
        // focused game its own on a template that shows it (A6 Game videos), with the same decoder. A game's details are
        // on its screen's Game and Details tabs (X, spike).
        _systemsGrid!.VideoDecoder = _videoDecoder;
        _gamesGrid!.VideoDecoder = _videoDecoder;
        ModelView.VideoDecoder = _videoDecoder;

        // Y on a system: its details, with its card's model large.
        navigator.SystemDetailsRequested += entry =>
        {
            if (!_ui!.IsOpen)
            {
                SystemDetailsPanel.Open(context, services, () => navigator.Theme, entry);
            }
        };

        // Y on a game: its savestates.
        navigator.StatesRequested += OpenStates;

        // View (Select) or P in the grids: restart, shut down or sleep the system, or quit.
        navigator.PowerRequested += () =>
        {
            if (!_ui!.IsOpen)
            {
                OpenPowerMenu();
            }
        };
        _ui!.Blocked = () => _launch?.IsInputBlocked ?? false;

        // The overlay's text is about the grid (its controls, the focused game), so it steps aside for the settings.
        // The progress cards stay (spike: the settings screen has no list of jobs since its tabs replaced its main page).
        // It stays, but for its hints, under a panel that keeps the grid in view (the savestate picker).
        _ui.Opened += () =>
        {
            var kept = _ui.Top is { KeepsGrid: true };
            _overlay!.Visible = kept && !_options.NoOverlay;
            _overlay.HintsVisible = !kept;
        };
        _ui.AllClosed += () =>
        {
            _overlay!.Visible = !_options.NoOverlay;
            _overlay.HintsVisible = true;
        };

        // A full-screen image or video has the whole window: the status indicators step aside for it.
        _ui.TopChanged += ShowStatusBar;
    }

    private void ShowStatusBar()
    {
        if (_statusBar is { } bar)
        {
            bar.Visible = !_options.NoOverlay && _ui?.Top is not { FullScreen: true };
            bar.MatchScreenHeading(UiPanel.ScreenChrome is not null);
        }
    }

    /// <summary>The navigation sounds (2026-10-10), loaded on the thread pool and handed to the navigator.</summary>
    private void BuildSounds()
    {
        _ = Task.Run(() =>
        {
            var streams = UiSounds.LoadStreams();
            if (streams.Tock is null || streams.Whoosh is null || streams.Ok is null || streams.Back is null)
            {
                GD.PushWarning("Boot: a navigation sound didn't load (res://sounds/), so it stays silent.");
            }

            _queue.Post(() =>
            {
                if (_shutdown.IsCancellationRequested || _navigator is null)
                {
                    return;
                }

                var sounds = new UiSounds(_services!, streams);
                AddChild(sounds);
                _navigator.Sounds = sounds;
                _ui!.Sounds = sounds;
            });
        });
    }

    /// <summary>
    /// The controls' button icons (A1 Button icons): the pads connected now, and every kind's glyphs, loaded on the
    /// thread pool from the start, so the overlay's first hints have them.
    /// </summary>
    private void StartButtonPrompts()
    {
        ButtonPrompts.Start();
        _ = Task.Run(() =>
        {
            if (ButtonPrompts.LoadGlyphs() is { } glyphs)
            {
                _queue.Post(() => ButtonPrompts.UseGlyphs(glyphs));
            }
        });
    }

    /// <summary>
    /// The status indicators, top right (time, battery, network), and the monitor that reads the device's state on the
    /// thread pool, delivering it only when it changes; paused while a game runs. Built in the warm-up, after the
    /// launch controller and after the glyphs, whose frames are the warm-up's dearest.
    /// </summary>
    private void BuildStatusBar()
    {
        // First uses cost milliseconds, so they happen on the thread pool: the local time zone (DateTime.Now reads it
        // from the registry), the culture's time format, the icons, and the monitor (System.Net.NetworkInformation's
        // first load). Only the nodes are made on the main thread, once that's done.
        var fake = _options.FakeStatus;
        _ = Task.Run(() =>
        {
            _ = DateTime.Now.ToString("t", System.Globalization.CultureInfo.CurrentCulture);
            var icons = StatusBar.LoadIcons();
            MenuIcons.Load();
            var monitor = new DeviceStatusMonitor(fake is { } status ? new FixedDeviceStatus(status) : PlatformServices.CreateDeviceStatus());
            _queue.Post(() =>
            {
                if (_shutdown.IsCancellationRequested)
                {
                    monitor.Dispose();
                    return;
                }

                var bar = new StatusBar(icons);
                AddChild(bar);
                bar.Apply(_services!.Config.Settings.Ui);
                bar.ShowProfile(_services.Config.Settings.Profiles.Current?.Name);
                _statusBar = bar;
                ShowCurrentAvatar();
                ShowStatusBar();
                monitor.Changed += status => _queue.Post(() => bar.Show(status));
                monitor.Changed += status => _queue.Post(() => _romm?.OnNetwork(status));
                _deviceStatus = monitor;
                _settings!.DeviceStatus = monitor;
                if (_launch is { } launch)
                {
                    launch.GameModeEntered += monitor.Pause;
                    launch.GameModeLeft += monitor.Resume;
                }

                _ = Task.Run(monitor.Start);
            });
        });
    }

    /// <summary>
    /// The power menu's system calls, built on the thread pool and asked there what they can do (on Linux that's
    /// logind, over D-Bus), so the menu opens with the answers known and no I/O on the main thread.
    /// </summary>
    private void BuildPowerControl() =>
        _ = Task.Run(() =>
        {
            var power = PlatformServices.CreatePowerControl();
            foreach (var action in (ReadOnlySpan<PowerAction>)[PowerAction.Restart, PowerAction.ShutDown, PowerAction.Sleep])
            {
                _ = power.Unavailable(action);
            }

            _queue.Post(() => _power = power);
        });

    /// <summary>
    /// The nav script's input steps: real events through <see cref="Input.ParseInputEvent"/>, as the mouse and
    /// keyboard send them, so a capture checks the mouse and typing paths too.
    /// </summary>
    private void SendInput(string step)
    {
        switch (step)
        {
            case "click" when GetViewport().GuiGetFocusOwner() is { } control:
                var at = control.GetGlobalRect().GetCenter();
                Input.ParseInputEvent(new InputEventMouseMotion { Position = at, GlobalPosition = at });
                foreach (var pressed in (ReadOnlySpan<bool>)[true, false])
                {
                    Input.ParseInputEvent(new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = pressed, Position = at, GlobalPosition = at });
                }

                break;
            case "scroll":
                var middle = GetViewport().GetVisibleRect().GetCenter();
                Input.ParseInputEvent(new InputEventMouseMotion { Position = middle, GlobalPosition = middle });
                for (var notch = 0; notch < 3; notch++)
                {
                    Input.ParseInputEvent(new InputEventMouseButton { ButtonIndex = MouseButton.WheelDown, Pressed = true, Position = middle, GlobalPosition = middle, Factor = 1 });
                    Input.ParseInputEvent(new InputEventMouseButton { ButtonIndex = MouseButton.WheelDown, Pressed = false, Position = middle, GlobalPosition = middle, Factor = 1 });
                }

                break;
            case "type":
                foreach (var c in "Ok 1")
                {
                    var key = c == ' ' ? Key.Space : c is >= '0' and <= '9' ? Key.Key0 + (c - '0') : Key.A + (char.ToUpperInvariant(c) - 'A');
                    foreach (var pressed in (ReadOnlySpan<bool>)[true, false])
                    {
                        Input.ParseInputEvent(new InputEventKey { Keycode = key, PhysicalKeycode = key, Unicode = c, Pressed = pressed, ShiftPressed = char.IsUpper(c) });
                    }
                }

                break;
        }
    }

    /// <summary>
    /// The nav script's <c>turn</c>: the right stick's position, as a joypad's motion events. From a device of its own:
    /// a real pad (the Deck's controls) sends its sticks' motion all the time, and on the same device would undo it.
    /// </summary>
    private void SendTurn(float x, float y)
    {
        const int device = 15;
        Input.ParseInputEvent(new InputEventJoypadMotion { Device = device, Axis = JoyAxis.RightX, AxisValue = x });
        Input.ParseInputEvent(new InputEventJoypadMotion { Device = device, Axis = JoyAxis.RightY, AxisValue = y });
        _navScriptTurning = x != 0 || y != 0;
    }

    /// <summary><c>--open</c>: shows a settings screen or component for a capture.</summary>
    private void OpenForDebug(string target)
    {
        var settings = _settings!;
        var context = settings.Ui;
        var start = _options.OpenPath;
        switch (target)
        {
            case "settings":
                settings.Open();
                break;
            case "keyboard":
                OnScreenKeyboard.Open(_ui!, new KeyboardRequest("Type a path", OperatingSystem.IsWindows() ? @"\\nas\roms\Mega Drive" : "/home/me/ROMs", text => GD.Print($"Keyboard: done, '{text}'."),
                    Subtitle: @"A folder, or a network share (\\server\share)", Placeholder: @"D:\ROMs"));
                break;
            case "folder-picker":
                FilePicker.Open(context, new PickerRequest("Choose a folder", PickerMode.Folder, "debug-folder", path => GD.Print($"Picker: chose {path}."), Start: start));
                break;
            case "image-picker":
                FilePicker.Open(context, new PickerRequest("Choose an image", PickerMode.File, "debug-image", path => GD.Print($"Picker: chose {path}."),
                    Filter: Launcher.Core.Files.FileFilter.Images, Start: start, Thumbnails: true));
                break;
            case "program-picker":
                FilePicker.Open(context, new PickerRequest("Choose the emulator's program", PickerMode.File, "debug-program", path => GD.Print($"Picker: chose {path}."),
                    Filter: Launcher.Core.Files.FileFilter.Executables, Start: start));
                break;
            case "confirm":
                settings.Open();
                ConfirmDialog.Ask(_ui!, "Remove this folder?", @"D:\ROMs\Mega Drive" + "\n\nMega Drive won't be scanned there any more, and its games from there leave the library (their favourites and play history are kept, for if you add it back).",
                    "Remove it", "Keep it", yes => GD.Print($"Confirm: {(yes ? "yes" : "no")}."), destructive: true);
                break;
            case "power":
                OpenPowerMenu();
                break;
            case "profile-picker" or "avatars" or "pin":
                OpenProfilesForDebug(target);
                break;
            case "setup":
                OpenSetup();
                break;
            case "romm-account" or "saves" or "save-conflict":
                OpenSavesForDebug(target);
                break;
            case "progress":
                // A job with made-up numbers, so the card and its row can be captured mid-run.
                var job = _jobs!.Jobs.Start("demo", "Scraping missing metadata (--open=progress)", "games", () => GD.Print("Progress: cancel pressed."));
                job.Report(412, 3000, 3);
                job.SetNote("IGDB has no Twitch application credentials, so it's skipped.");
                _jobs.Jobs.End(_jobs.Jobs.Start("demo", "Scanning your ROM folders", "systems", null), JobState.Finished, "Done: 12 new games, 0 removed.");
                break;
            case "match":
                OpenMatchForDebug(art: false);
                break;
            case "art":
                OpenMatchForDebug(art: true);
                break;
            case "details" or "achievements":
                OpenDetailsForDebug(target);
                break;
            case "manual":
                OpenManualForDebug();
                break;
            case "running":
                Launch().ShowRunningScreenForDebug("Example Game");
                break;
            case "romm":
                settings.Open();
                GetTree().CreateTimer(0).Timeout += () => _ui!.Push(new RommPage(settings));
                break;
            case "themes":
                // A frame after the settings, as when its row opens it (the settings' first focus lands on a page then hidden).
                settings.Open();
                GetTree().CreateTimer(0).Timeout += () => _ui!.Push(new ThemeDownloaderPage(settings));
                break;
            case "browser-game":
                settings.Open();
                GetTree().CreateTimer(0).Timeout += () =>
                {
                    var library = new LibraryPage(settings);
                    _ui!.Push(library);
                    library.AddBrowserGame(_options.OpenPath ?? string.Empty);
                };
                break;
            case "update":
                // About's "Check for updates" pressed: with --update-feed, from a local folder, so nothing is fetched.
                settings.Open();
                GetTree().CreateTimer(0).Timeout += () =>
                {
                    var about = new AboutPage(settings);
                    _ui!.Push(about);
                    settings.Updater.Check(about);
                };
                break;
        }
    }

    /// <summary>As many achievements as a large set has, so its list can be timed.</summary>
    private const int MadeUpAchievementCount = 250;

    /// <summary>
    /// <c>--open=details</c>: the screen of the game at <c>--start-index</c> of <c>--start-system</c> on its Game tab, as X
    /// opens it (its id read off the main thread). <c>--open=achievements</c>: on its RetroAchievements tab, with a made-up
    /// set and progress; nothing is fetched. The game's details screen it opened before is its Game and Details tabs now (spike).
    /// </summary>
    private void OpenDetailsForDebug(string target)
    {
        var services = _services!;
        var context = _settings!.Ui;
        var system = _options.StartSystem;
        var index = _options.StartIndex ?? 0;
        _ = Task.Run(async () =>
        {
            long? id = null;
            if (system is not null)
            {
                var list = await services.Library.GetGamesAsync(system, CancellationToken.None).ConfigureAwait(false);
                if (list.Games.Count > 0)
                {
                    id = list.Games[Math.Clamp(index, 0, list.Games.Count - 1)].GameId;
                }
            }

            context.Queue.Post(() =>
            {
                if (id is null)
                {
                    GD.PushWarning($"--open={target} needs --start-system with games in it.");
                    return;
                }

                if (target == "achievements" && _settings!.Options is { } options)
                {
                    options.MadeUpView = MadeUpAchievements.View(MadeUpAchievementCount);
                    options.OpenGame(id.Value, GameTab.RetroAchievements);
                    return;
                }

                _settings!.Options?.OpenGame(id.Value);
            });
        });
    }

    /// <summary>
    /// <c>--open=manual</c>: the manual of the game at <c>--start-index</c> of <c>--start-system</c>, as A on its card in
    /// the details screen opens it (its file read off the main thread).
    /// </summary>
    private void OpenManualForDebug()
    {
        var services = _services!;
        var context = _settings!.Ui;
        var system = _options.StartSystem;
        var index = _options.StartIndex ?? 0;
        _ = Task.Run(async () =>
        {
            string? file = null;
            if (system is not null)
            {
                var list = await services.Library.GetGamesAsync(system, CancellationToken.None).ConfigureAwait(false);
                if (list.Games.Count > 0)
                {
                    var id = list.Games[Math.Clamp(index, 0, list.Games.Count - 1)].GameId;
                    foreach (var row in await services.Library.GetGameMediaInfoAsync(id, CancellationToken.None).ConfigureAwait(false))
                    {
                        if (row.Kind == Launcher.Core.Media.MediaKinds.Manual)
                        {
                            file = services.Library.MediaPath(row.Media.Path);
                        }
                    }
                }
            }

            context.Queue.Post(() =>
            {
                if (file is null)
                {
                    GD.PushWarning("--open=manual needs --start-system and --start-index on a game with a manual.");
                    return;
                }

                _ui!.Push(new ManualViewer(context, file, "Manual"));
            });
        });
    }

    /// <summary>
    /// <c>--open=match</c>: the game options and the match panel over made-up results, for the game at
    /// <c>--start-index</c> of <c>--start-system</c> (read off the main thread). Nothing is searched or scraped. With
    /// <paramref name="art"/> (<c>--open=art</c>), the art chooser over made-up images too, as choosing a SteamGridDB
    /// result opens it.
    /// </summary>
    private void OpenMatchForDebug(bool art)
    {
        var library = _services!.Library;
        var options = _settings!.Options!;
        var queue = _settings.Ui.Queue;
        var system = _options.StartSystem;
        var index = _options.StartIndex ?? 0;
        _ = Task.Run(async () =>
        {
            Launcher.Core.Library.GameDetails? game = null;
            if (system is not null)
            {
                var list = await library.GetGamesAsync(system, CancellationToken.None).ConfigureAwait(false);
                if (list.Games.Count > 0)
                {
                    game = await library.GetGameAsync(list.Games[Math.Clamp(index, 0, list.Games.Count - 1)].GameId, CancellationToken.None).ConfigureAwait(false);
                }
            }

            queue.Post(() =>
            {
                if (game is null)
                {
                    GD.PushWarning($"--open={(art ? "art" : "match")} needs --start-system with games in it.");
                    return;
                }

                // The match panel a frame later, as when the options' row opens it.
                options.ShowGame(game, GameTab.Scraping);
                GetTree().CreateTimer(0).Timeout += () =>
                {
                    _ui!.Push(new GameMatchPanel(options, game,
                        (provider, id, _) => GD.Print($"Match: would scrape with {provider} {id}."),
                        GameMatchPanel.MadeUpResults(game, options.SystemName(game.Key.SystemId))));
                    if (art)
                    {
                        _ui.Push(GameArtPanel.MadeUp(options, game));
                    }
                };
            });
        });
    }

    /// <summary>
    /// The launch controller, built in the warm-up (building it at boot cost 10–24 ms of start-up:
    /// docs/perf/m3-launching.md), or on first use by --launch.
    /// </summary>
    private LaunchController Launch()
    {
        if (_launch is not null)
        {
            return _launch;
        }

        _launch = new LaunchController(_services!);
        AddChild(_launch);
        if (_navigator is { } navigator)
        {
            _launch.GameModeEntered += navigator.OnGameModeEntered;
            _launch.GameModeLeft += navigator.OnGameModeLeft;
            _launch.LaunchEnded += navigator.FinishLaunch;
            _launch.FirmwareMissing += AskFirmware;
            _launch.SaveConflict += AskSaveConflict;
            _launch.SavesProblem += ShowSavesProblem;
            _launch.SavesNote += ShowSavesNote;
        }

        // After the navigator's handlers, so "running" is sampled once the textures are evicted.
        if (_memoryLog is { } log)
        {
            _launch.GameModeEntered += () => log.Mark("running");
            _launch.GameModeLeft += () => log.Mark("returned");
        }

        return _launch;
    }

    /// <summary>The glyph warm-up: 3 font sizes, printable ASCII in 3 parts of 32 characters, one part a frame.</summary>
    private const int GlyphChunks = 3;
    private const int GlyphSteps = 3 * GlyphChunks;

    /// <summary>
    /// Draws a part of printable ASCII once at a font size, so its glyphs are rasterised now rather than the first
    /// time a title needs them. The glyph cache is shared, so a small hidden viewport is enough. Anything beyond ASCII
    /// is rasterised when first shown: all of Latin-1 at every UI size cost about 130 MB and a 150–220 ms frame, and
    /// all of ASCII at one size up to 39 ms (docs/perf/m5-navigation.md).
    /// </summary>
    private static SubViewport GlyphWarmUp(int fontSize, int chunk)
    {
        var text = new System.Text.StringBuilder(32);
        for (var c = 0x20 + chunk * 32; c < Math.Min(0x7F, 0x20 + (chunk + 1) * 32); c++)
        {
            text.Append((char)c);
        }

        var viewport = new SubViewport { Size = new Vector2I(16, 16), RenderTargetUpdateMode = SubViewport.UpdateMode.Once, TransparentBg = true, Disable3D = true };
        viewport.AddChild(new Label { Text = text.ToString(), LabelSettings = new LabelSettings { FontSize = fontSize } });
        return viewport;
    }

    // ---- Display ----------------------------------------------------------------------------------

    private void OnViewportSizeChanged()
    {
        GD.Print($"Display: the window is now {DisplayServer.WindowGetSize().X}x{DisplayServer.WindowGetSize().Y} ({DisplayServer.WindowGetMode()}), frame {Engine.GetFramesDrawn()}.");
        ApplyRenderScale();
        UpdateGridViews();
    }

    /// <summary>
    /// <c>[ui] size</c> (A1 "UI size"; <c>--ui-size</c> wins): the whole 2D UI is scaled as the window's content, and
    /// the grids leave their room for the overlay's text at the same scale. Nothing when it's the scale in use.
    /// </summary>
    private void ApplyUiSize(UiSize size)
    {
        var scale = UiStyle.ScaleOf(_options.UiSize ?? size);
        var window = GetTree().Root;
        if (window.ContentScaleFactor == scale)
        {
            return;
        }

        window.ContentScaleFactor = scale;
        _systemsGrid!.OverlayScale = scale;
        _gamesGrid!.OverlayScale = scale;
        UpdateGridViews();
    }

    private void UpdateGridViews()
    {
        var size = GetViewport().GetVisibleRect().Size;
        var aspect = size.Y > 0 ? size.X / size.Y : 1.6f;
        var height = 2 * CameraDistance * Mathf.Tan(Mathf.DegToRad(FieldOfView / 2));
        _systemsGrid?.SetView(height, aspect, CameraDistance);
        _gamesGrid?.SetView(height, aspect, CameraDistance);
    }

    /// <summary>
    /// A3: the 3D at <c>[display] render_resolution</c> (by default at most 1080p, so half resolution at 4K), never above
    /// the window's; a window always uses the automatic one. Bilinear unless --upscaler says otherwise; --render-scale wins.
    /// </summary>
    private void ApplyRenderScale()
    {
        var viewport = GetViewport();
        var windowHeight = DisplayServer.WindowGetSize().Y;
        var resolution = _display?.EffectiveRenderResolution ?? RenderResolution.Automatic;
        var scale = _options.RenderScale ?? resolution.ScaleFor(windowHeight);
        viewport.Scaling3DScale = (float)scale;
        viewport.Scaling3DMode = _options.Upscaler == Upscaler.Fsr ? Viewport.Scaling3DModeEnum.Fsr : Viewport.Scaling3DModeEnum.Bilinear;
        DebugHooks.RenderScale = scale;
    }

    /// <summary>
    /// settings.toml's <c>[display]</c> graphics settings (2026-10-08): the screen mode and window size, the 3D
    /// resolution, the anisotropic filtering and the anti-aliasing, each applied only when it changed. At boot the window is left as the
    /// command line made it, if it chose one, and a debug facility measuring a window never has it changed. The driver
    /// can only change at start-up: when settings.toml's isn't the one running, the override the next start reads is
    /// brought in line (off the main thread), unless the command line chose the driver or this is an editor run.
    /// </summary>
    private void ApplyDisplaySettings(DisplaySettings display, bool boot)
    {
        var previous = _display;
        _display = display;
        if (previous is null || previous.AnisotropicFiltering != display.AnisotropicFiltering)
        {
            var anisotropy = AnisotropyOf(display.AnisotropicFiltering);
            GetViewport().AnisotropicFilteringLevel = anisotropy;
            ModelView.Anisotropy = anisotropy;
        }

        // A details screen's model view reads this from the main viewport when it's shown.
        GetViewport().Msaa3D = display.AntiAliasing switch
        {
            >= 4 => Viewport.Msaa.Msaa4X,
            >= 2 => Viewport.Msaa.Msaa2X,
            _ => Viewport.Msaa.Disabled,
        };

        var windowChanged = previous is null || previous.ScreenMode != display.ScreenMode || previous.WindowSize != display.WindowSize;
        if (windowChanged && !_options.IsActive && !(boot && CommandLineHas(WindowArguments)))
        {
            ApplyWindow(display);
        }

        if (previous is null || previous.EffectiveRenderResolution != display.EffectiveRenderResolution)
        {
            ApplyRenderScale();
        }

        if (boot)
        {
            SyncRenderingOverride(display.RenderingDriver);
        }
    }

    /// <summary>
    /// The whole command line, the engine's arguments too (<see cref="OS.GetCmdlineArgs"/> leaves out the ones the
    /// engine processed, such as <c>--fullscreen</c>).
    /// </summary>
    private static bool CommandLineHas(string[] names)
    {
        foreach (var arg in System.Environment.GetCommandLineArgs())
        {
            foreach (var name in names)
            {
                if (arg == name || arg.StartsWith(name + "=", StringComparison.Ordinal))
                {
                    return true;
                }
            }
        }

        return false;
    }

    private static void ApplyWindow(DisplaySettings display)
    {
        switch (display.ScreenMode)
        {
            case ScreenMode.Fullscreen:
                DisplayServer.WindowSetMode(DisplayServer.WindowMode.ExclusiveFullscreen);
                break;
            case ScreenMode.Borderless:
                DisplayServer.WindowSetMode(DisplayServer.WindowMode.Fullscreen);
                break;
            default:
                if (DisplayServer.WindowGetMode() != DisplayServer.WindowMode.Windowed)
                {
                    DisplayServer.WindowSetMode(DisplayServer.WindowMode.Windowed);
                }

                // No bigger than the screen's usable area, and centred in it.
                var usable = DisplayServer.ScreenGetUsableRect(DisplayServer.WindowGetCurrentScreen());
                var size = new Vector2I(Math.Min(display.WindowSize.Width, usable.Size.X), Math.Min(display.WindowSize.Height, usable.Size.Y));
                DisplayServer.WindowSetSize(size);
                DisplayServer.WindowSetPosition(usable.Position + ((usable.Size - size) / 2));
                break;
        }
    }

    /// <summary>The engine's level for <c>anisotropic_filtering</c>'s samples (0, 2, 4, 8 or 16).</summary>
    public static Viewport.AnisotropicFiltering AnisotropyOf(int samples) => samples switch
    {
        >= 16 => Viewport.AnisotropicFiltering.Anisotropy16X,
        >= 8 => Viewport.AnisotropicFiltering.Anisotropy8X,
        >= 4 => Viewport.AnisotropicFiltering.Anisotropy4X,
        >= 2 => Viewport.AnisotropicFiltering.Anisotropy2X,
        _ => Viewport.AnisotropicFiltering.Disabled,
    };

    /// <summary>
    /// When settings.toml's driver isn't the one running (hand-edited, or the override was lost), the override beside
    /// the executable is brought in line for the next start. An engine that fell back from Vulkan to D3D12 leaves an
    /// unchanged file unwritten.
    /// </summary>
    private void SyncRenderingOverride(RenderingDriver wanted)
    {
        if (OS.HasFeature("editor") || !OperatingSystem.IsWindows() || CommandLineHas(DriverArguments)
            || RenderingServer.GetCurrentRenderingDriverName() == DisplayNames.Name(wanted))
        {
            return;
        }

        var executableDir = _executableDir;
        _ = Task.Run(() =>
        {
            var problem = RenderingOverride.Write(executableDir, wanted);
            GD.Print(problem ?? $"Display: settings.toml asks for {DisplayNames.Name(wanted)}, so the next start uses it ({RenderingOverride.FileName}).");
        });
    }
}
