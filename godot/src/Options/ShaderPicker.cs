using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Files;
using Launcher.Core.Launching;
using Launcher.Core.Launching.Saves;

namespace Launcher.App.Options;

/// <summary>
/// Chooses the shader RetroArch uses for a system or a game (docs/ARCHITECTURE.md A5, "RetroArch shaders"): the
/// well-known presets the user's RetroArch has, then every other through the file picker. The wiki explains the rest,
/// so the list has no notes (the owner's choice, 2026-12-25).
/// </summary>
/// <param name="Title">The list's title.</param>
/// <param name="Emulator">The RetroArch profile that runs the games.</param>
/// <param name="Current">The choice now, a <see cref="RetroArchShaders"/> value; null is a game's system's, or a system's RetroArch settings.</param>
/// <param name="SystemsName">For a game, the name of its system's shader; null for a system.</param>
/// <param name="Chosen">Main thread: the new choice, null as <paramref name="Current"/> is.</param>
internal sealed record ShaderRequest(string Title, EmulatorConfig Emulator, string? Current, string? SystemsName, Action<string?> Chosen);

/// <inheritdoc cref="ShaderRequest"/>
internal static class ShaderPicker
{
    private const string Systems = "*system";
    private const string Browse = "*browse";

    /// <summary>Main thread. Reads what RetroArch has on a worker, then opens the list, unless the user has left <paramref name="from"/>.</summary>
    public static void Open(SettingsController settings, UiPanel from, ShaderRequest request)
    {
        var top = settings.Layer.Top;
        var paths = settings.Services.Paths;
        _ = Task.Run(() =>
        {
            ShaderSource? source = null;
            IReadOnlyList<ShaderPreset> presets = [];
            var installed = false;
            string? problem = null;
            try
            {
                var program = ProgramSearch.System.Resolve(request.Emulator).Emulator.Executable;
                var roaming = System.Environment.GetFolderPath(System.Environment.SpecialFolder.ApplicationData);
                source = RetroArchShaders.Find(new SaveContext(string.Empty, program, paths.DataDir, roaming, paths.HomeDir));
                presets = RetroArchShaders.Recommended(source);
                installed = source.Extension is not null && Directory.Exists(source.Folder);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
            {
                GD.PushWarning($"Shaders: RetroArch's couldn't be read: {e.Message}");
                problem = $"RetroArch's shaders couldn't be read: {e.Message}";
            }

            settings.Ui.Queue.Post(() =>
            {
                if (!GodotObject.IsInstanceValid(from) || settings.Layer.Top != top)
                {
                    return;
                }

                if (source is null)
                {
                    from.ShowStatus(problem!, UiStyle.Bad, 5);
                    return;
                }

                settings.Layer.Push(List(settings, from, request, source, presets, installed));
            });
        });
    }

    private static ChoicePanel List(
        SettingsController settings, UiPanel from, ShaderRequest request, ShaderSource source, IReadOnlyList<ShaderPreset> presets, bool installed)
    {
        var choices = new List<Choice>();
        if (request.SystemsName is { } systems)
        {
            choices.Add(new Choice(Systems, "The system's shader", systems));
        }

        choices.Add(new Choice(RetroArchShaders.Own, RetroArchShaders.NameOf(RetroArchShaders.Own)));
        choices.Add(new Choice(RetroArchShaders.None, RetroArchShaders.NameOf(RetroArchShaders.None)));
        if (request.Current is { } own && own != RetroArchShaders.Own && own != RetroArchShaders.None && !presets.Any(p => p.Value == own))
        {
            choices.Add(new Choice(own, RetroArchShaders.NameOf(own), own));
        }

        choices.AddRange(presets.Select(p => new Choice(p.Value, p.Name, p.Description)));
        if (installed)
        {
            choices.Add(new Choice(Browse, "Browse all shaders…"));
        }

        var none = installed ? null
            : source.Extension is null ? $"RetroArch's video driver ({source.Driver}) can't use shaders."
            : "No shaders found. Get them in RetroArch's Online Updater.";
        var unset = request.SystemsName is null ? RetroArchShaders.Own : Systems;
        return new ChoicePanel(request.Title, null, choices, request.Current ?? unset, choice =>
        {
            if (choice.Id == Browse)
            {
                BrowseAll(settings, from, request, source);
                return;
            }

            request.Chosen(choice.Id == unset ? null : choice.Id);
        }, none);
    }

    private static void BrowseAll(SettingsController settings, UiPanel from, ShaderRequest request, ShaderSource source)
    {
        var current = request.Current is { } value && value.EndsWith(source.Extension!, StringComparison.OrdinalIgnoreCase) ? value : null;
        FilePicker.Open(settings.Ui, new PickerRequest(
            request.Title,
            PickerMode.File,
            PickerUses.Shader,
            file =>
            {
                if (RetroArchShaders.ToValue(source, file) is { } chosen)
                {
                    request.Chosen(chosen);
                    return;
                }

                from.ShowStatus($"Not saved: choose a shader in {source.Folder}.", UiStyle.Bad, 5);
            },
            Filter: new FileFilter("Shaders", [source.Extension!]),
            Start: current is null ? RetroArchShaders.BrowseFolder(source) : Path.GetFullPath(Path.Combine(source.Folder, current))));
    }
}
