namespace Launcher.Core.Launching.Saves;

/// <summary>
/// The options that start a game from one of its savestates (the savestate picker, docs/ARCHITECTURE.md A5 Profiles,
/// "Savestate picker"), for the emulators whose states the launcher finds (<see cref="SyncedStates"/>).
/// </summary>
public static class StateLoading
{
    /// <summary>The file the launcher writes to have RetroArch load its auto state, in <c>DataDir/profiles/</c>.</summary>
    public const string AppendFile = "retroarch-state.cfg";

    private const string AutoLoadKey = "savestate_auto_load";

    /// <summary>
    /// <paramref name="setup"/> with the options that load <paramref name="state"/>, put before the profile's own. RetroArch
    /// takes a slot's number (<c>--entryslot</c>, from 1.21; an older one looks for another file, and starts the game as
    /// usual), which becomes its current slot; its auto state has no number, so its own auto load is turned on for this
    /// launch. It may save either on exit, so both are guarded. PCSX2 and PPSSPP take the state's file.
    /// </summary>
    /// <param name="kind">The emulator's <c>saves</c>.</param>
    /// <exception cref="IOException">RetroArch's config couldn't be read, or the appended one written.</exception>
    public static SaveSetup AddTo(SaveSetup setup, string kind, SyncedSave state, SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(setup);
        ArgumentNullException.ThrowIfNull(state);
        ArgumentNullException.ThrowIfNull(context);
        if (kind != ProfileSaves.RetroArch)
        {
            var path = Path.GetFullPath(Path.Combine(setup.Folder, state.Paths[0]));
            string[] options = kind == ProfileSaves.Pcsx2 ? ["-statefile", path] : [$"--state={path}"];
            return setup with { Arguments = [.. setup.Arguments, .. options] };
        }

        var slot = SyncedStates.RommSlotOf(state);
        var auto = slot == SyncedStates.AutoSlot;
        var guard = ConfigGuard.Record(ProfileSaves.RetroArchConfig(context), [auto ? AutoLoadKey : "state_slot"]);
        return setup with
        {
            Arguments = auto ? ProfileSaves.WithAppended(setup.Arguments, WriteAutoLoad(context)) : [.. setup.Arguments, $"--entryslot={slot}"],
            Guards = [.. setup.Guards, guard],
        };
    }

    private static string WriteAutoLoad(SaveContext context)
    {
        var folder = Path.Combine(context.DataDir, "profiles");
        Directory.CreateDirectory(folder);
        var file = Path.Combine(folder, AppendFile);
        File.WriteAllText(file, $"{AutoLoadKey} = \"true\"\n");
        return file;
    }
}
