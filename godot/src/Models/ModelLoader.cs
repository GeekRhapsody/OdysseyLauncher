using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.Core.Media;
using Launcher.Core.Models;
using Launcher.Core.Theming;

namespace Launcher.App.Models;

public enum ModelState
{
    Loading,
    Ready,
    Failed,
}

/// <summary>
/// Loads model candidates into <see cref="ItemTemplate"/>s without file I/O on the main thread (A3, A7). A user's model
/// (per-game, in the media folder; the user's per-system ones, <c>ConfigDir/models/</c>; a user theme's) comes from <see cref="ModelCache"/>, which inspects it against
/// its budget, scales its textures down and remembers the result, so a bad file is caught before Godot parses it and
/// only processed once; a built-in theme's is read from the PCK. Every model is then parsed by
/// <see cref="GltfDocument"/> and converted on its own worker, so they load in parallel, and the main thread only
/// adopts the result, within a time budget per frame. Models are kept while a theme uses them (a theme switch reloads
/// user files and frees what the new theme doesn't use, <see cref="ReleaseUnused"/>; <see cref="ReleasePerGame"/>
/// drops per-game models no list needs). A candidate that's rejected or fails
/// is logged to the model log the user can read (<c>DataDir/logs/models.log</c>), and the next candidate in line is used.
/// </summary>
public sealed class ModelLoader
{
    private const double PollBudgetMs = 2;

    /// <summary>
    /// The model files read since the last collection, in bytes, above which the end of a batch of loads collects
    /// (<see cref="CollectAfterLoads"/>).
    /// </summary>
    private const long CollectAfterBytes = 8L * 1024 * 1024;
    private const string PerGameSuffix = "|" + nameof(ModelKind.PerGame);

    private readonly Dictionary<string, Entry> _entries = new(StringComparer.Ordinal);
    private readonly Dictionary<string, ConvertedModel> _models = new(StringComparer.Ordinal);
    private readonly Dictionary<string, string> _failed = new(StringComparer.Ordinal);
    private readonly HashSet<string> _loading = new(StringComparer.Ordinal);
    private readonly List<(ConvertedModel Model, bool PerGame)> _retired = [];
    private readonly ConcurrentQueue<(string File, ConvertedModel? Model, string? Error, double WorkerMs)> _parsed = new();
    private long _bytesSinceCollect;
    private ModelCache? _cache;
    private ModelLog? _log;

    private sealed class Entry(ModelCandidate candidate, bool systemCard, string file)
    {
        public ModelCandidate Candidate { get; } = candidate;

        public bool SystemCard { get; } = systemCard;

        /// <summary>The loaded file's key: its path and the budget it's held to.</summary>
        public string File { get; } = file;

        public ModelState State { get; set; } = ModelState.Loading;

        public ItemTemplate? Template { get; set; }
    }

    /// <summary>Loads still in flight.</summary>
    public int Pending => _loading.Count;

    /// <summary>Loads finished on a worker that the main thread hasn't adopted yet.</summary>
    public bool HasResults => !_parsed.IsEmpty;

    /// <summary>
    /// Where processed user models are cached and problems logged. Set before the first user model is requested (the
    /// boot does it as soon as the theme is resolved); without it, user models are processed each time and unlogged.
    /// </summary>
    public void UseFolders(string cacheDir, string dataDir, IImageDecoder? decoder)
    {
        _log = new ModelLog(dataDir);
        _cache = new ModelCache(cacheDir, decoder, _log);
    }

    /// <summary>Main thread. Starts loading the candidate's file, unless it's loaded or loading, and says where it stands.</summary>
    public ModelState Request(ModelCandidate candidate, bool systemCard)
    {
        var key = EntryKey(candidate, systemCard);
        if (_entries.TryGetValue(key, out var entry))
        {
            return entry.State;
        }

        var kind = KindOf(candidate, systemCard);
        var file = $"{candidate.Path}|{kind}";
        entry = new Entry(candidate, systemCard, file);
        _entries[key] = entry;
        if (!_models.ContainsKey(file) && !_failed.ContainsKey(file) && _loading.Add(file))
        {
            Start(candidate, kind, file);
        }

        Settle(entry);
        return entry.State;
    }

    /// <summary>The loaded template, or null while it loads or if it failed.</summary>
    public ItemTemplate? Get(ModelCandidate candidate, bool systemCard) =>
        _entries.TryGetValue(EntryKey(candidate, systemCard), out var entry) ? entry.Template : null;

    public ModelState StateOf(ModelCandidate candidate, bool systemCard) =>
        _entries.TryGetValue(EntryKey(candidate, systemCard), out var entry) ? entry.State : ModelState.Loading;

    /// <summary>
    /// Main thread, each frame while anything loads: adopts the loads that are done, for up to 2 ms (a list of hundreds
    /// of per-game models finishing together mustn't make one long frame). True when something changed.
    /// </summary>
    public bool Poll()
    {
        var changed = false;
        var start = System.Diagnostics.Stopwatch.GetTimestamp();
        while (System.Diagnostics.Stopwatch.GetElapsedTime(start).TotalMilliseconds < PollBudgetMs && _parsed.TryDequeue(out var result))
        {
            Finished(result.File, result.Model, result.Error);
            if (result.Model is { } model && !result.File.EndsWith(PerGameSuffix, StringComparison.Ordinal))
            {
                GD.Print(FormattableString.Invariant(
                    $"Models: {Path.GetFileName(result.File[..result.File.LastIndexOf('|')])} parsed and converted in {result.WorkerMs:0.0} ms on a worker ({model.Triangles} triangles{(model.Scene is null ? string.Empty : ", with clips")})."));
            }

            changed = true;
        }

        if (changed && _loading.Count == 0)
        {
            CollectAfterLoads();
        }

        return changed;
    }

    /// <summary>
    /// Main thread, when the last load of a batch is adopted (2026-10-08): converting models leaves garbage several
    /// times their files' size (the parsed glTF's arrays, the meshes' lists, the decoded images: about 60 MB for the
    /// console theme's system models), which the app's SustainedLowLatency mode, avoiding blocking full collections,
    /// left in the working set. After enough has been read, a background full collection frees it without stopping
    /// the main thread.
    /// </summary>
    private void CollectAfterLoads()
    {
        if (Interlocked.Read(ref _bytesSinceCollect) < CollectAfterBytes)
        {
            return;
        }

        Interlocked.Exchange(ref _bytesSinceCollect, 0);
        GC.Collect(2, GCCollectionMode.Forced, blocking: false);
    }

    /// <summary>
    /// Main thread: user files are read again next time (a theme switch picks up edited models). The grids still draw
    /// the forgotten models until the next theme is applied, so they're freed then (<see cref="ReleaseUnused"/>).
    /// </summary>
    public void ForgetUserModels()
    {
        foreach (var (key, entry) in new List<KeyValuePair<string, Entry>>(_entries))
        {
            if (entry.Candidate.Origin == ThemeOrigin.User && entry.State != ModelState.Loading)
            {
                _entries.Remove(key);
                if (_models.Remove(entry.File, out var model))
                {
                    _retired.Add((model, entry.Candidate.Level == ModelLevel.UserGame));
                }

                _failed.Remove(entry.File);
            }
        }
    }

    /// <summary>
    /// Main thread, once a theme has been applied and the grids hold only its templates (and the per-game models'
    /// lists): frees every model none of <paramref name="inUse"/> is (2026-10-16). Models used to stay for the session,
    /// so switching from a theme with big models (Console's) to one with small ones (Slab's) gave none of their video
    /// memory back until a restart. Per-game models are left to <see cref="ReleasePerGame"/>: a game list may still
    /// hold one forgotten for the switch, so only its node tree is freed, as before. Loads in flight finish. Returns
    /// how many models were freed (per-game ones not counted).
    /// </summary>
    public int ReleaseUnused(IReadOnlyCollection<ItemTemplate> inUse)
    {
        var freed = 0;
        var keep = new HashSet<string>(StringComparer.Ordinal);
        foreach (var (key, entry) in new List<KeyValuePair<string, Entry>>(_entries))
        {
            if (entry.State != ModelState.Ready || entry.Candidate.Level == ModelLevel.UserGame || IsInUse(entry.Template!))
            {
                keep.Add(entry.File);
            }
            else
            {
                _entries.Remove(key);
            }
        }

        foreach (var file in new List<string>(_models.Keys))
        {
            if (!keep.Contains(file) && _models.Remove(file, out var model))
            {
                _retired.Add((model, false));
            }
        }

        foreach (var (model, perGame) in _retired)
        {
            if (!perGame)
            {
                model.Free();
                freed++;
            }
            else if (model.Scene is { } scene && GodotObject.IsInstanceValid(scene))
            {
                scene.QueueFree();
            }
        }

        _retired.Clear();
        return freed;

        bool IsInUse(ItemTemplate template)
        {
            foreach (var used in inUse)
            {
                if (used == template)
                {
                    return true;
                }
            }

            return false;
        }
    }

    /// <summary>
    /// Main thread: drops the per-game models whose files aren't in <paramref name="keep"/> (the lists shown or cached),
    /// so a session browsing many systems doesn't keep every model it has seen. They load again when needed.
    /// </summary>
    public void ReleasePerGame(IReadOnlySet<string> keep)
    {
        foreach (var (key, entry) in new List<KeyValuePair<string, Entry>>(_entries))
        {
            if (entry.Candidate.Level == ModelLevel.UserGame && entry.State != ModelState.Loading && !keep.Contains(entry.Candidate.Path))
            {
                _entries.Remove(key);
                if (_models.Remove(entry.File, out var model))
                {
                    model.Scene?.QueueFree();
                }

                _failed.Remove(entry.File);
            }
        }
    }

    /// <summary>Main thread: forgets one per-game model's file, so it's loaded again when next requested.</summary>
    public void ReleasePerGame(string path)
    {
        foreach (var (key, entry) in new List<KeyValuePair<string, Entry>>(_entries))
        {
            if (entry.Candidate.Level == ModelLevel.UserGame && entry.State != ModelState.Loading && entry.Candidate.Path == path)
            {
                _entries.Remove(key);
                if (_models.Remove(entry.File, out var model))
                {
                    model.Scene?.QueueFree();
                }

                _failed.Remove(entry.File);
            }
        }
    }

    /// <summary>
    /// Main thread, at exit, once <see cref="GodotWork.Quit"/> has waited for the loads: frees the models' node trees,
    /// which are never in the scene tree. That includes loads finished but not adopted yet (a quit in the first
    /// frames): a mesh node left alive crashes the engine's shutdown, whose renderer frees its mesh before its instance.
    /// </summary>
    public void FreeScenes()
    {
        while (_parsed.TryDequeue(out var result))
        {
            if (result.Model is { } finished)
            {
                _retired.Add((finished, false));
            }
        }

        foreach (var model in _models.Values)
        {
            _retired.Add((model, false));
        }

        foreach (var (model, _) in _retired)
        {
            if (model.Scene is { } scene && GodotObject.IsInstanceValid(scene))
            {
                scene.Free();
            }
        }

        _retired.Clear();
        _models.Clear();
        _entries.Clear();
    }

    private static ModelKind KindOf(ModelCandidate candidate, bool systemCard) =>
        systemCard ? ModelKind.SystemModel : candidate.Level == ModelLevel.UserGame ? ModelKind.PerGame : ModelKind.GameTemplate;

    private static string EntryKey(ModelCandidate candidate, bool systemCard) => systemCard ? "card|" + candidate.Key : candidate.Key;

    private void Start(ModelCandidate candidate, ModelKind kind, string file)
    {
        var path = candidate.Path;
        var description = candidate.Description;
        var builtIn = candidate.Origin == ThemeOrigin.BuiltIn;
        var cache = _cache;
        var log = _log;
        _ = Task.Run(() =>
        {
            // Parsing and converting call into Godot: once the app is quitting, a load not started never begins (GodotWork).
            if (!GodotWork.TryEnter())
            {
                return;
            }

            var clock = System.Diagnostics.Stopwatch.StartNew();
            try
            {
                byte[] bytes;
                if (builtIn)
                {
                    // The app's own themes are trusted: Core's tests check their models, so they're read as they are.
                    if (!File.Exists(path))
                    {
                        _parsed.Enqueue((file, null, "the file doesn't exist", 0));
                        return;
                    }

                    bytes = File.ReadAllBytes(path);
                }
                else
                {
                    // Inspected, fitted to its budget and cached (or rejected, and logged) before Godot sees it.
                    var cached = (cache ?? new ModelCache(Path.Combine(Path.GetTempPath(), "odyssey-models"), null, null)).Get(path, kind, description);
                    if (cached.Path is null)
                    {
                        _parsed.Enqueue((file, null, $"it was rejected: {string.Join("; ", cached.Report.Errors)} (see {log?.Path ?? "the model log"})", 0));
                        return;
                    }

                    bytes = File.ReadAllBytes(cached.Path);
                }

                Interlocked.Add(ref _bytesSinceCollect, bytes.Length);
                var model = ModelConverter.Convert(bytes, Path.GetFileNameWithoutExtension(path), moveParts: kind != ModelKind.PerGame, out var error);
                if (model is null && !builtIn)
                {
                    log?.Write(Launcher.Core.Diagnostics.LogLevel.Error, $"{description}: Godot couldn't load it: {error}. The next model in line is used instead");
                }

                _parsed.Enqueue((file, model, error, clock.Elapsed.TotalMilliseconds));
            }
            catch (Exception e)
            {
                log?.Write(Launcher.Core.Diagnostics.LogLevel.Error, $"{description}: couldn't be loaded: {e.Message}. The next model in line is used instead");
                _parsed.Enqueue((file, null, e.Message, 0));
            }
            finally
            {
                GodotWork.Exit();
            }
        });
    }

    private void Finished(string file, ConvertedModel? model, string? error)
    {
        _loading.Remove(file);
        if (model is null)
        {
            _failed[file] = error ?? "it couldn't be loaded";
        }
        else
        {
            _models[file] = model;
            foreach (var warning in model.Warnings)
            {
                GD.PushWarning($"Models: {file}: {warning}.");
            }
        }

        foreach (var entry in _entries.Values)
        {
            if (entry.State == ModelState.Loading && entry.File == file)
            {
                Settle(entry);
            }
        }
    }

    private void Settle(Entry entry)
    {
        if (_failed.TryGetValue(entry.File, out var error))
        {
            entry.State = ModelState.Failed;
            GD.PushWarning($"Models: {entry.Candidate.Description} ({entry.Candidate.Path}) can't be used: {error}. The next model in line is used.");
            return;
        }

        if (!_models.TryGetValue(entry.File, out var model))
        {
            return;
        }

        entry.Template = new ItemTemplate(entry.Candidate, entry.SystemCard, model);
        entry.State = ModelState.Ready;
        if (entry.Candidate.Template?.ShapeFromMedia == true && !entry.SystemCard && !entry.Template.ShapeFromMedia)
        {
            GD.PushWarning($"Models: {entry.Candidate.Description} ({entry.Candidate.Path}) has animation clips, so it keeps its own shape: shape = \"media\" is for static boxes.");
        }
    }
}
