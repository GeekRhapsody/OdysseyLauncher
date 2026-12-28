#if TOOLS
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using Godot;

namespace Launcher.App.Tools;

/// <summary>
/// Publishes the launcher's other programs when a Windows export ends, and puts them beside the exported executable,
/// none needing .NET on the user's PC:
/// <list type="bullet">
/// <item><c>OdysseyUpdater.exe</c>, the update helper (<c>src/Launcher.Updater</c>; docs/ARCHITECTURE.md A1 "Updates"), with
/// Native AOT, which needs the Visual Studio C++ build tools (on the owner's PC and GitHub's Windows runners);</item>
/// <item><c>OdysseyBrowser.exe</c>, the browser for games on web pages (<c>src/Launcher.Browser</c>; A5 "Browser games"), one
/// file with its own .NET, and Microsoft's <c>WebView2Loader.dll</c> with its licence.</item>
/// </list>
/// If one fails, the export goes without it: the error says why, and the release workflow refuses such an export.
/// </summary>
[Tool]
public partial class ProgramsExportPlugin : EditorExportPlugin
{
    private const string BrowserLicence = "licenses/webview2/LICENSE.txt";
    private static readonly TimeSpan Timeout = TimeSpan.FromMinutes(10);

    private static readonly Program[] Programs =
    [
        new("Launcher.Updater", "updater", "OdysseyUpdater.exe", [], "can't update itself. Native AOT needs the Visual Studio C++ build tools"),
        new("Launcher.Browser", "browser", "OdysseyBrowser.exe", ["WebView2Loader.dll", BrowserLicence], "can't play browser games"),
    ];

    private string? _exportDir;

    public override string _GetName() => "OdysseyPrograms";

    public override void _ExportBegin(string[] features, bool isDebug, string path, uint flags)
    {
        // A preset's path is relative to the project; the command line's is absolute.
        _exportDir = Array.IndexOf(features, "windows") >= 0
            ? Path.GetDirectoryName(Path.GetFullPath(Path.Combine(ProjectSettings.GlobalizePath("res://"), path)))
            : null;
    }

    public override void _ExportEnd()
    {
        if (_exportDir is null)
        {
            return;
        }

        var exportDir = _exportDir;
        _exportDir = null;
        foreach (var program in Programs)
        {
            if (Publish(program, exportDir) is { } problem)
            {
                GD.PushError($"Odyssey export: {problem} So the export has no {program.FileName} and {program.Without}.");
            }
        }
    }

    /// <summary>Publishes one program and copies its files into the export. Returns what went wrong, or null.</summary>
    private static string? Publish(Program program, string exportDir)
    {
        var repo = Path.GetFullPath(Path.Combine(ProjectSettings.GlobalizePath("res://"), ".."));
        var project = Path.Combine(repo, "src", program.Project, program.Project + ".csproj");
        var output = Path.Combine(repo, "artifacts", program.OutputFolder);
        var start = new ProcessStartInfo("dotnet") { WorkingDirectory = repo };
        foreach (var argument in new[] { "publish", project, "-c", "ExportRelease", "-r", "win-x64", "-o", output, "-nologo" })
        {
            start.ArgumentList.Add(argument);
        }

        // As in the release workflow: no build servers, which would outlive the publish (ToolProcess ends any that do).
        start.Environment["MSBUILDDISABLENODEREUSE"] = "1";
        start.Environment["DOTNET_CLI_USE_MSBUILD_SERVER"] = "0";
        start.Environment["UseSharedCompilation"] = "false";
        // Visual Studio 18's vcvarsall.bat runs vswhere.exe from PATH, and the AOT compiler's targets read its "not
        // recognised" message as the linker's folder: put the installer's folder (where vswhere.exe is) first.
        var installer = Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.ProgramFilesX86), "Microsoft Visual Studio", "Installer");
        start.Environment["PATH"] = installer + Path.PathSeparator + System.Environment.GetEnvironmentVariable("PATH");
        try
        {
            // In a job of its own, ended when the publish exits: the linker leaves vctip.exe (its telemetry) running,
            // holding Godot's output pipe, and the console wrapper waited for it 15 minutes on GitHub's runner.
            var result = Launcher.Core.Platform.ToolProcess.Run(start, Timeout);
            if (result.ExitCode is null)
            {
                return $"publishing {program.FileName} took over {Timeout.TotalMinutes:0} minutes.";
            }

            if (result.ExitCode != 0)
            {
                return $"publishing {program.FileName} failed (exit code {result.ExitCode}).\n{Tail(result.Output)}\n";
            }

            foreach (var file in (string[])[program.FileName, .. program.Others])
            {
                var to = Path.Combine(exportDir, file);
                Directory.CreateDirectory(Path.GetDirectoryName(to)!);
                File.Copy(Path.Combine(output, file), to, overwrite: true);
            }

            GD.Print($"Odyssey export: published {program.FileName} ({new FileInfo(Path.Combine(output, program.FileName)).Length / 1024} KB) to {exportDir}");
            return null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or System.ComponentModel.Win32Exception or InvalidOperationException)
        {
            return $"couldn't publish {program.FileName} ({e.Message}).";
        }
    }

    private static string Tail(string log)
    {
        var lines = new List<string>(log.Split('\n'));
        return string.Join('\n', lines.GetRange(Math.Max(0, lines.Count - 20), Math.Min(20, lines.Count)));
    }

    /// <param name="Project">Its project, in <c>src/</c>.</param>
    /// <param name="OutputFolder">Where in <c>artifacts/</c> it's published.</param>
    /// <param name="Others">The files that go with it.</param>
    /// <param name="Without">What an export without it can't do, and why it might have failed.</param>
    private sealed record Program(string Project, string OutputFolder, string FileName, string[] Others, string Without);
}
#endif
