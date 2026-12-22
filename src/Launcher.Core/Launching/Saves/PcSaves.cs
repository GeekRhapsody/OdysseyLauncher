using System.Globalization;
using System.Text;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Platform;

namespace Launcher.Core.Launching.Saves;

/// <summary>The profile's saves are in a PC game's own folders for this launch, to be copied back after it.</summary>
/// <param name="Copy">The profile's copy of the game's saves.</param>
/// <param name="Player">The profile playing, whose saves the folders hold.</param>
public sealed record PcSwap(GameKey Game, string Copy, IReadOnlyList<SaveLocation> Locations, string Player);

/// <summary>
/// A PC game's saves made ready for a launch (<see cref="PcSaves.PrepareAsync"/>), before a pull from RomM may change
/// the player's copy (R3); <see cref="PcSaves.PutInPlaceAsync"/> then gives the game's folders the player's saves.
/// </summary>
/// <param name="Owner">Whose saves the game's folders hold (none recorded: the first profile's).</param>
/// <param name="Stamp">What the game's folders held once made ready (<see cref="PcSaves.Stamp"/>).</param>
public sealed record PcPrepared(GameKey Game, SaveRule Rule, string Owner, string Player, string OwnerCopy, string PlayerCopy, string Stamp);

/// <summary>What a look for a PC game's save folders after it ran found (<see cref="PcSaves.FindAfter"/>), or why it couldn't look.</summary>
public sealed class PcSavesFoundEventArgs(GameKey game, IReadOnlyList<FoundSave> found, string? problem) : EventArgs
{
    public GameKey Game { get; } = game;

    public IReadOnlyList<FoundSave> Found { get; } = found;

    public string? Problem { get; } = problem;
}

/// <summary>Why a PC game's saves couldn't be put in place; the launch stops, and nothing was lost.</summary>
public sealed class PcSaveException(string message, Exception? inner = null) : Exception(message, inner);

/// <summary>
/// A PC game's saves for profiles (A5 Profiles, "PC games"). A PC game saves in its own folders, so before a launch
/// the folders get the playing profile's saves (the current one, or another chosen for the game: A5 Profiles), and
/// after it they're copied into that profile's copy:
/// <list type="number">
/// <item>whose saves are in the folders is recorded (<c>pc_save_owner</c>; none: the first profile's), with a stamp of
/// what they held when the launcher last left them;</item>
/// <item>before a launch (<see cref="PrepareAsync"/>), when they're the player's and changed since (the game was played
/// outside the launcher), they're copied into the player's copy, so it's up to date for a pull from RomM (R3);</item>
/// <item>then (<see cref="PutInPlaceAsync"/>), when they're another profile's, their files are copied into their copy,
/// checked, and only then removed from the folders, and the player's copy goes in (none: the game starts fresh); when
/// they're the player's and the copy changed (a pull, a kept copy put back), the copy replaces them;</item>
/// <item>after the game, the folders' files are copied into the playing profile's copy.</item>
/// </list>
/// A copy is replaced whole (written beside it, then moved), its last version kept as <c>&lt;name&gt;.previous</c>.
/// Every member does file I/O: not on the main thread.
/// </summary>
public sealed class PcSaves(LibraryService library, SaveLocations locations)
{
    /// <summary>A copy's last version, beside it.</summary>
    internal const string Previous = ".previous";

    /// <summary>A copy being written, beside it, before it replaces the copy.</summary>
    internal const string Writing = ".writing";

    private static readonly StringComparer Paths = OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;

    /// <summary>How long a look for save folders after a game may take.</summary>
    public static readonly TimeSpan FindTimeout = TimeSpan.FromMinutes(1);

    /// <summary>The manifest, brought up to date before a rule needs it; null without one.</summary>
    public SaveManifest? Manifest { get; init; }

    /// <summary>A look after a game has ended (<see cref="FindAfter"/>), on a worker thread.</summary>
    public event EventHandler<PcSavesFoundEventArgs>? Found;

    /// <summary>The folders and files found for the game while it ran, offered on its Saves page.</summary>
    public Task<List<FoundFolder>> FoundAsync(GameKey game, CancellationToken cancellationToken) =>
        library.ReadAsync(c => PcSaveStore.Found(c, game), cancellationToken);

    /// <summary>
    /// Makes a found folder or file the game's save folder or file: one of the player's own, the profile that was
    /// playing when it was found owning what's in it now (it was theirs); the others found are forgotten.
    /// </summary>
    public async Task UseFoundAsync(GameKey game, FoundFolder found, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(found);
        var settings = await SettingsAsync(game, cancellationToken).ConfigureAwait(false);
        var stored = SavePaths.Placeholderise(found.Path, folder: !found.IsFile, locations.Roots);
        await library.WriteAsync(c =>
        {
            PcSaveStore.SetSettings(c, game, settings with { OwnPaths = [.. settings.OwnPaths.Where(p => p != stored), stored] });
            PcSaveStore.SetOwner(c, game, found.Profile);
            PcSaveStore.ClearFound(c, game);
            return true;
        }, cancellationToken).ConfigureAwait(false);
    }

    /// <summary>
    /// After a game whose save location isn't known (<see cref="SaveRule.Unknown"/>) has run: looks, in the background,
    /// for the folders it wrote to since <paramref name="since"/> (<see cref="SaveFinder"/>), and keeps them for its Saves
    /// page with <paramref name="profile"/>, who was playing. <see cref="Found"/> says what came of it.
    /// </summary>
    /// <param name="leaveOut">Folders whose writes aren't the game's (the launcher's own, the save root).</param>
    public void FindAfter(GameDetails game, string profile, DateTimeOffset since, IReadOnlyList<string> leaveOut)
    {
        ArgumentNullException.ThrowIfNull(game);
        var (names, folder) = Names(game);
        var roots = locations.Roots;
        _ = Task.Run(async () =>
        {
            try
            {
                using var timeout = new CancellationTokenSource(FindTimeout);
                var found = SaveFinder.Find(names, folder, since, roots, leaveOut, timeout.Token);
                if (found.Count > 0)
                {
                    var now = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
                    await library.WriteAsync(c =>
                    {
                        PcSaveStore.AddFound(c, game.Key, found, profile, now);
                        return true;
                    }, CancellationToken.None).ConfigureAwait(false);
                }

                Found?.Invoke(this, new PcSavesFoundEventArgs(game.Key, found, null));
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or OperationCanceledException or Microsoft.Data.Sqlite.SqliteException)
            {
                Found?.Invoke(this, new PcSavesFoundEventArgs(game.Key, [], e.Message));
            }
        });
    }

    /// <summary>
    /// What the game is called, for the folders it writes to: its title, and for a shortcut or a program its program's
    /// name and its folder's; and that folder, the game's own (none for a Steam shortcut or a script).
    /// </summary>
    private static (List<string> Names, string? Folder) Names(GameDetails game)
    {
        var target = Path.GetExtension(game.RomPath).ToUpperInvariant() switch
        {
            ".LNK" => ShellLink.TargetOf(game.RomPath),
            ".EXE" => game.RomPath,
            _ => null,
        };
        List<string> names = [game.Title];
        if (target is null || Path.GetDirectoryName(target) is not { } folder)
        {
            return (names, null);
        }

        names.Add(Path.GetFileNameWithoutExtension(target));
        names.Add(Path.GetFileName(folder));
        return (names, folder);
    }

    /// <summary>The game's save settings (its options page).</summary>
    public Task<GameSaveSettings> SettingsAsync(GameKey game, CancellationToken cancellationToken) =>
        library.ReadAsync(c => PcSaveStore.Settings(c, game), cancellationToken);

    public Task SetSettingsAsync(GameKey game, GameSaveSettings settings, CancellationToken cancellationToken) =>
        library.WriteAsync(c =>
        {
            PcSaveStore.SetSettings(c, game, settings);
            return true;
        }, cancellationToken);

    /// <summary>Where the game's saves are, and whose rule says so (or why they're shared).</summary>
    public async Task<SaveRule> RuleAsync(GameDetails game, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        var settings = await SettingsAsync(game.Key, cancellationToken).ConfigureAwait(false);
        return locations.For(game.Title, game.RomPath, settings);
    }

    /// <summary>A profile's copy of the game's saves: <c>&lt;save root&gt;/&lt;profile&gt;/&lt;system&gt;/&lt;entry, or the file's name&gt;</c>.</summary>
    public static string CopyOf(string saveRoot, string profile, GameDetails game, SaveRule rule)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(rule);
        return Path.Combine(ProfileSaves.Folder(saveRoot, profile, game.Key.SystemId), SafeName(rule.Entry ?? Path.GetFileNameWithoutExtension(game.RomPath)));
    }

    /// <summary>
    /// Before a launch, and before a pull from RomM (R3): the game's rule, whose saves its folders hold, and the
    /// player's copy. When the folders are the player's and changed since the launcher last left them (the game was
    /// played outside it, or never launched before R3), they're copied into the player's copy first, so the copy is
    /// what the game last saved. Folders with no file never replace a copy: a drive not connected looks the same as
    /// saves deleted. Null when the saves are shared, with the rule; and for a player whose saves aren't managed (P5)
    /// unless the folders hold a managed profile's, which must be put away before the game saves over them.
    /// </summary>
    /// <param name="player">The profile playing: the current one, or another chosen for this game.</param>
    /// <exception cref="PcSaveException">The folders couldn't be copied; the launch should stop. Nothing was lost.</exception>
    public async Task<(PcPrepared? Prepared, SaveRule? Rule)> PrepareAsync(
        GameDetails game, ProfileSettings profiles, Profile player, string saveRoot, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(profiles);
        ArgumentNullException.ThrowIfNull(player);

        await UpdateManifestAsync(cancellationToken).ConfigureAwait(false);
        var rule = await RuleAsync(game, cancellationToken).ConfigureAwait(false);
        if (!rule.Swaps)
        {
            return (null, rule);
        }

        var (recordedOwner, recorded) = await library.ReadAsync(c => PcSaveStore.OwnerAndStamp(c, game.Key), cancellationToken).ConfigureAwait(false);
        var owner = recordedOwner ?? profiles.List[0].Id;
        if (!player.ManageSaves && profiles.List.Any(p => p.Id == owner && !p.ManageSaves))
        {
            return (null, rule);
        }

        var playerCopy = CopyOf(saveRoot, player.Id, game, rule);
        var live = Listing(rule.Locations);
        var stamp = Stamp(live);
        if (owner == player.Id && live.Count > 0 && stamp != recorded && stamp != Stamp(Listing(InCopy(rule.Locations, playerCopy))))
        {
            CatchUp(rule.Locations, playerCopy);
            await RecordAsync(game.Key, owner, stamp).ConfigureAwait(false);
        }

        return (new PcPrepared(game.Key, rule, owner, player.Id, CopyOf(saveRoot, owner, game, rule), playerCopy, stamp), rule);
    }

    /// <summary>
    /// After <see cref="PrepareAsync"/>, and a pull that may have changed the player's copy: the player's saves in the
    /// game's folders. Another profile's go into their copy, checked, before they're removed and the player's copy goes
    /// in. The player's own are replaced by their copy only when it has files and differs from them, and only if the
    /// folders didn't change since they were made ready. Returns the swap to finish after the game.
    /// </summary>
    /// <exception cref="PcSaveException">The saves couldn't be put in place; the launch should stop. Nothing was lost.</exception>
    public async Task<PcSwap> PutInPlaceAsync(PcPrepared prepared)
    {
        ArgumentNullException.ThrowIfNull(prepared);
        var locations = prepared.Rule.Locations;
        if (prepared.Owner != prepared.Player)
        {
            Swap(locations, prepared.OwnerCopy, prepared.PlayerCopy);
        }
        else
        {
            var live = Listing(locations);
            if (Stamp(live) != prepared.Stamp)
            {
                throw new PcSaveException("The game's saves changed while they were being made ready, so they're left as they are. Launch it again.");
            }

            var copy = Listing(InCopy(locations, prepared.PlayerCopy));
            if (copy.Count > 0 && Stamp(copy) != prepared.Stamp)
            {
                Replace(live, locations, prepared.PlayerCopy, copy);
            }
        }

        await RecordAsync(prepared.Game, prepared.Player, Stamp(Listing(locations))).ConfigureAwait(false);
        return new PcSwap(prepared.Game, prepared.PlayerCopy, locations, prepared.Player);
    }

    /// <summary>After the game: its folders' saves into the profile's copy, and their stamp. Returns what couldn't be done, or null.</summary>
    public async Task<string?> EndAsync(PcSwap swap)
    {
        ArgumentNullException.ThrowIfNull(swap);
        try
        {
            var live = Mirror(swap.Locations, swap.Copy);
            await RecordAsync(swap.Game, swap.Player, Stamp(live)).ConfigureAwait(false);
            return null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or Microsoft.Data.Sqlite.SqliteException)
        {
            return $"The game's saves couldn't be copied into the profile's folder ({e.Message}). They're still in the game's own folders, and are copied at its next launch.";
        }
    }

    /// <summary>Records whose saves the game's folders hold, and what they hold now. Never cancelled: the folders have changed.</summary>
    private Task RecordAsync(GameKey game, string owner, string stamp) =>
        library.WriteAsync(c =>
        {
            PcSaveStore.SetOwner(c, game, owner, stamp);
            return true;
        }, CancellationToken.None);

    /// <summary>The owner's saves out of the game's folders into their copy, checked and removed; the current profile's in.</summary>
    private static void Swap(IReadOnlyList<SaveLocation> locations, string ownerCopy, string currentCopy)
    {
        var live = CatchUp(locations, ownerCopy);
        try
        {
            foreach (var file in live)
            {
                File.Delete(file.Path);
            }

            Restore(locations, currentCopy);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new PcSaveException(
                $"The game's folders couldn't be given this profile's saves ({e.Message}). Both players' saves are safe: {ownerCopy} and {currentCopy}.", e);
        }
    }

    /// <summary>The game's folders' files copied into <paramref name="copy"/> and checked there; returns them.</summary>
    /// <exception cref="PcSaveException">A file couldn't be copied, or wasn't copied whole; the folders are left as they are.</exception>
    private static List<LiveFile> CatchUp(IReadOnlyList<SaveLocation> locations, string copy)
    {
        List<LiveFile> live;
        try
        {
            live = Mirror(locations, copy);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new PcSaveException($"The saves in the game's folders couldn't be copied into their profile's folder, so they're left as they are: {e.Message}", e);
        }

        foreach (var file in live)
        {
            var copied = new FileInfo(Path.Combine(copy, file.Stored));
            if (!copied.Exists || copied.Length != file.Length)
            {
                throw new PcSaveException($"{file.Path} wasn't copied into {copy} whole, so nothing is changed.");
            }
        }

        return live;
    }

    /// <summary>
    /// The player's copy over the player's own saves in the game's folders: its files put in, then the folders' files it
    /// hasn't removed (the copy before a pull replaced it is a kept copy, and its <c>.previous</c>).
    /// </summary>
    private static void Replace(List<LiveFile> live, IReadOnlyList<SaveLocation> locations, string copy, List<LiveFile> copied)
    {
        try
        {
            Restore(locations, copy);
            var kept = copied.Select(f => f.Stored).ToHashSet(Paths);
            foreach (var file in live.Where(f => !kept.Contains(f.Stored)))
            {
                File.Delete(file.Path);
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new PcSaveException($"The game's folders couldn't be given the saves in {copy} ({e.Message}). They're safe there, and the next launch tries again.", e);
        }
    }

    /// <summary>
    /// Replaces <paramref name="copy"/> with the files the locations hold now (each under its location's key), keeping
    /// what it had of locations not resolved now. Returns each live file and where it went in the copy.
    /// </summary>
    private static List<LiveFile> Mirror(IReadOnlyList<SaveLocation> locations, string copy)
    {
        var writing = copy + Writing;
        if (Directory.Exists(writing))
        {
            Directory.Delete(writing, recursive: true);
        }

        var live = Listing(locations);
        foreach (var file in live)
        {
            var target = Path.Combine(writing, file.Stored);
            Directory.CreateDirectory(Path.GetDirectoryName(target)!);
            File.Copy(file.Path, target);
            File.SetLastWriteTimeUtc(target, file.Written);
        }

        Directory.CreateDirectory(writing);
        if (Directory.Exists(copy))
        {
            foreach (var kept in Directory.EnumerateDirectories(copy).Where(d => !locations.Any(l => SavePaths.Keeps(l, Path.GetFileName(d)))).ToList())
            {
                Directory.Move(kept, Path.Combine(writing, Path.GetFileName(kept)));
            }

            var previous = copy + Previous;
            if (Directory.Exists(previous))
            {
                Directory.Delete(previous, recursive: true);
            }

            Directory.Move(copy, previous);
        }

        Directory.Move(writing, copy);
        return live;
    }

    /// <summary>A profile's copy into the game's folders: what each location keeps (under its key) back under its root.</summary>
    private static void Restore(IReadOnlyList<SaveLocation> locations, string copy)
    {
        foreach (var location in locations)
        {
            foreach (var (file, relative) in SavePaths.Files(location with { Root = Path.Combine(copy, location.Key) }))
            {
                var target = Path.GetFullPath(Path.Combine(location.Root, relative));
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                File.Copy(file, target, overwrite: true);
                File.SetLastWriteTimeUtc(target, File.GetLastWriteTimeUtc(file));
            }
        }
    }

    /// <summary>The locations as they are in a profile's copy: each under its key there.</summary>
    private static List<SaveLocation> InCopy(IReadOnlyList<SaveLocation> locations, string copy) =>
        [.. locations.Select(l => l with { Root = Path.Combine(copy, l.Key) })];

    /// <summary>
    /// The files the locations hold now, each with its place in a profile's copy (its location's key, then its path
    /// from the location's root; the first location's of two places), size and time.
    /// </summary>
    private static List<LiveFile> Listing(IReadOnlyList<SaveLocation> locations)
    {
        var files = new List<LiveFile>();
        var seen = new HashSet<string>(Paths);
        foreach (var location in locations)
        {
            foreach (var (path, relative) in SavePaths.Files(location))
            {
                var stored = Path.Combine(location.Key, relative.Replace('/', Path.DirectorySeparatorChar));
                if (seen.Add(stored))
                {
                    var info = new FileInfo(path);
                    files.Add(new LiveFile(path, stored, info.Length, info.LastWriteTimeUtc));
                }
            }
        }

        return files;
    }

    /// <summary>A hash of the files' places, sizes and times: whether a game's folders (or a copy) hold the same, without reading them.</summary>
    private static string Stamp(List<LiveFile> files) =>
        SaveFiles.Md5(Encoding.UTF8.GetBytes(string.Join('\n',
            files.Select(f => string.Create(CultureInfo.InvariantCulture, $"{f.Stored.Replace('\\', '/')}\t{f.Length}\t{f.Written.Ticks}")).Order(StringComparer.Ordinal))));

    /// <summary>A file of a game's saves: where it is, its place in a profile's copy, its size and time.</summary>
    private sealed record LiveFile(string Path, string Stored, long Length, DateTime Written);

    /// <summary>The manifest, downloaded or checked when it's due; a failure leaves the copy there is (or none).</summary>
    private async Task UpdateManifestAsync(CancellationToken cancellationToken)
    {
        if (Manifest is not { NeedsCheck: true } manifest)
        {
            return;
        }

        try
        {
            await manifest.UpdateAsync(force: false, null, cancellationToken).ConfigureAwait(false);
        }
        catch (Scraping.ProviderException)
        {
            // The rule says the saves are shared when there's no copy at all; an old one is still used.
        }
    }

    private static string SafeName(string name)
    {
        var invalid = Path.GetInvalidFileNameChars();
        var safe = new string([.. name.Select(c => Array.IndexOf(invalid, c) >= 0 || c is '/' or '\\' or ':' ? '_' : c)]).Trim().TrimEnd('.');
        return safe.Length == 0 ? "game" : safe;
    }
}
