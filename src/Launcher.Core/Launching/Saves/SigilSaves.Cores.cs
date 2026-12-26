namespace Launcher.Core.Launching.Saves;

// A game moved from one core to another (R12, 2026-12-26). The DS's and Saturn's cores each keep a file of their own, so the
// one a core left behind is still there when the game comes back to it, and would be taken for a change and sent over
// the newer save. So the core whose files have the game's save is remembered, and the save carried into the current
// core's before a launch or a sync. The other systems' cores share one file, or have only the one core.
public static partial class SigilSaves
{
    /// <summary>What remembers the core that has the game's save, beside the shared files' state.</summary>
    private const string CoreFile = ".core";

    /// <summary>
    /// Carries the game's save into its current core's files from those of the core that has it, when that's another one;
    /// what was in them is kept first. Whether it did.
    /// </summary>
    /// <exception cref="SaveFileException">The save can't be read, or the current core has no place for it; nothing is changed.</exception>
    public static bool CarryOver(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        if (save.Sigil is not { Platform: Ds or Saturn })
        {
            return false;
        }

        var game = Ready(save);
        var carried = Holder(folder, game) is { } holder && Carry(folder, save, holder);
        Remember(folder, save);
        return carried;
    }

    /// <summary>The game has been played, or is about to be, on its current core: its save is in that core's files from now on.</summary>
    public static void Remember(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        if (save.Sigil is { Platform: Ds or Saturn } game && ReadCore(folder, game) != CoreText(game))
        {
            SaveFiles.Replace(StatePath(folder, game, CoreFile), System.Text.Encoding.UTF8.GetBytes(CoreText(game)), null);
        }
    }

    private static bool Carry(string folder, SyncedSave save, SigilGame holder)
    {
        if (Collect(folder, save with { Sigil = holder }) is not { } unit || unit.Identity == Collect(folder, save)?.Identity)
        {
            return false;
        }

        SaveBackups.KeepHere(Path.Combine(Path.GetDirectoryName(folder)!, SaveBackups.FolderName), Path.GetFileName(folder), folder, save, DateTimeOffset.UtcNow);
        Restore(folder, save, unit.Bytes, unit.Name);
        return true;
    }

    /// <summary>
    /// The core that has the game's save when it isn't the current one: the one remembered, or, for a game not seen since
    /// this was remembered, the one whose own files were written last (a shared file's time is any game's). Null for none.
    /// </summary>
    private static SigilGame? Holder(string folder, SigilGame game)
    {
        if (ReadCore(folder, game) is { } text)
        {
            return text == CoreText(game) ? null : FromText(game, text);
        }

        var newest = Cores[game.Platform].Values.Distinct(StringComparer.Ordinal).Append(game.Layout)
            .Select(layout => layout == game.Layout ? game : game with { Layout = layout, Options = new Dictionary<string, string>() })
            .Where(g => !g.SharesFile)
            .Select(g => (Game: g, Written: Files(folder, g).Select(f => File.GetLastWriteTimeUtc(Path.Combine(folder, f))).DefaultIfEmpty(DateTime.MinValue).Max()))
            .OrderByDescending(g => g.Written).ThenByDescending(g => g.Game == game)
            .FirstOrDefault();
        return newest.Game is null || newest.Written == DateTime.MinValue || newest.Game == game || game.SharesFile ? null : newest.Game;
    }

    /// <summary>The core and the options that decide its files, a line each.</summary>
    private static string CoreText(SigilGame game) =>
        string.Join('\n', game.Options.OrderBy(o => o.Key, StringComparer.Ordinal).Select(o => $"{o.Key}={o.Value}").Prepend(game.Layout));

    private static SigilGame? FromText(SigilGame game, string text)
    {
        var lines = text.Split('\n');
        return !Cores[game.Platform].ContainsValue(lines[0]) ? null
            : game with { Layout = lines[0], Options = lines.Skip(1).Select(l => l.Split('=', 2)).Where(o => o.Length == 2).ToDictionary(o => o[0], o => o[1], StringComparer.Ordinal) };
    }

    private static string? ReadCore(string folder, SigilGame game) =>
        StatePath(folder, game, CoreFile) is var file && File.Exists(file) ? File.ReadAllText(file) : null;
}
