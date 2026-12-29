#if TOOLS
using Godot;

namespace Launcher.App.Tools;

/// <summary>
/// The editor plugin that adds <see cref="ThemesExportPlugin"/> and <see cref="ProgramsExportPlugin"/>, so every export
/// (the editor's, and <c>--export-release</c> from the command line) puts the app's themes, the update helper and the browser beside
/// the executable. Editor builds only.
/// </summary>
[Tool]
public partial class OdysseyExportPlugin : EditorPlugin
{
    private ThemesExportPlugin? _themes;
    private ProgramsExportPlugin? _programs;

    public override void _EnterTree()
    {
        _themes = new ThemesExportPlugin();
        AddExportPlugin(_themes);
        _programs = new ProgramsExportPlugin();
        AddExportPlugin(_programs);
    }

    public override void _ExitTree()
    {
        if (_themes is not null)
        {
            RemoveExportPlugin(_themes);
            _themes = null;
        }

        if (_programs is not null)
        {
            RemoveExportPlugin(_programs);
            _programs = null;
        }
    }
}
#endif
