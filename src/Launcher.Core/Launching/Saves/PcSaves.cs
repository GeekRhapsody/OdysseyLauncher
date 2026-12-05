using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Platform;

namespace Launcher.Core.Launching.Saves;

/// <summary>The profile's saves are in a PC game's own folders for this launch, to be copied back after it.</summary>
/// <param name="Copy">The profile's copy of the game's saves.</param>
public sealed record PcSwap(GameKey Game, string Copy, IReadOnlyList<SaveLocation> Locations);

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
/// the folders get the current profile's saves, and after it they're copied into the profile's copy:
/// <list type="number">
/// <item>whose saves are in the folders is recorded (<c>pc_save_owner</c>; none: the first profile's);</item>
/// <item>when it's another profile, their files are copied into their copy, checked, and only then removed from the
/// folders; the current profile's copy goes in (none: the game starts fresh), and the folders are theirs;</item>
/// <item>after the game, the folders' files are copied into the current profile's copy.</item>
/// </list>
/// A copy is replaced whole (written beside it, then moved), its last version kept as <c>&lt;name&gt;.previous</c>.
/// Every member does file I/O: not on the main thread.
/// </summary>
public sealed class PcSaves(LibraryService library, SaveLocations locations)
{
    private const string Previous = ".previous";
    private const string Writing = ".writing";

    private static readonly StringComparer Paths = OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;

    /// <summary>How long a look for save folders after a game may take.</summary>
    public static readonly TimeSpan FindTimeout = TimeSpan.FromMinutes(1);

    /// <summary>The manifest, brought up to date before a rule needs it; null without one.</summary>
    public SaveManifest? Manifest { get; init; }

    /// <summary>A look after a game has ended (<see cref="FindAfter"/>), on a worker thread.</summary>
    public event EventHandler<PcSavesFoundEventArgs>? Found;

    /// <summary>The folders found for the game while it ran, offered on its Saves page.</summary>
    public Task<List<FoundFolder>> FoundAsync(GameKey game, CancellationToken cancellationToken) =>
        library.ReadAsync(c => PcSaveStore.Found(c, game), cancellationToken);

    /// <summary>
    /// Makes a found folder the game's save folder: one of the player's own, the profile that was playing when it was
    /// found owning what's in it now (it was theirs); the others found are forgotten.
    /// </summary>
    public async Task UseFoundAsync(GameKey game, FoundFolder found, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(found);
        var settings = await SettingsAsync(game, cancellationToken).ConfigureAwait(false);
        var stored = SavePaths.Placeholderise(found.Folder, folder: true, locations.Roots);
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

    /// <summary>
    /// Before a launch: puts the current profile's saves in the game's folders. Returns the swap to finish after the
    /// game (null when the saves are shared), and the game's rule (null without profiles).
    /// </summary>
    /// <exception cref="PcSaveException">The saves couldn't be put in place; the launch should stop. Nothing was lost.</exception>
    public async Task<(PcSwap? Swap, SaveRule? Rule)> BeginAsync(GameDetails game, ProfileSettings profiles, string saveRoot, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(profiles);
        if (profiles.Current is not { } current)
        {
            return (null, null);
        }

        await UpdateManifestAsync(cancellationToken).ConfigureAwait(false);
        var rule = await RuleAsync(game, cancellationToken).ConfigureAwait(false);
        if (!rule.Swaps)
        {
            return (null, rule);
        }

        var name = SafeName(rule.Entry ?? Path.GetFileNameWithoutExtension(game.RomPath));
        string CopyOf(string profile) => Path.Combine(ProfileSaves.Folder(saveRoot, profile, game.Key.SystemId), name);
        var owner = await library.ReadAsync(c => PcSaveStore.Owner(c, game.Key), cancellationToken).ConfigureAwait(false) ?? profiles.List[0].Id;
        if (owner != current.Id)
        {
            Swap(rule.Locations, CopyOf(owner), CopyOf(current.Id));
            await library.WriteAsync(c =>
            {
                PcSaveStore.SetOwner(c, game.Key, current.Id);
                return true;
            }, CancellationToken.None).ConfigureAwait(false);
        }

        return (new PcSwap(game.Key, CopyOf(current.Id), rule.Locations), rule);
    }

    /// <summary>After the game: its folders' saves into the profile's copy. Returns what couldn't be done, or null.</summary>
    public static string? End(PcSwap swap)
    {
        ArgumentNullException.ThrowIfNull(swap);
        try
        {
            Mirror(swap.Locations, swap.Copy);
            return null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return $"The game's saves couldn't be copied into the profile's folder ({e.Message}). They're still in the game's own folders, and are copied at its next launch.";
        }
    }

    /// <summary>The owner's saves out of the game's folders into their copy, checked and removed; the current profile's in.</summary>
    private static void Swap(IReadOnlyList<SaveLocation> locations, string ownerCopy, string currentCopy)
    {
        List<(string Path, string Stored)> live;
        try
        {
            live = Mirror(locations, ownerCopy);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new PcSaveException($"The saves in the game's folders couldn't be copied into their profile's folder, so they're left as they are: {e.Message}", e);
        }

        foreach (var (path, stored) in live)
        {
            var copy = new FileInfo(Path.Combine(ownerCopy, stored));
            if (!copy.Exists || copy.Length != new FileInfo(path).Length)
            {
                throw new PcSaveException($"{path} wasn't copied into {ownerCopy} whole, so nothing is changed.");
            }
        }

        try
        {
            foreach (var (path, _) in live)
            {
                File.Delete(path);
            }

            Restore(locations, currentCopy);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            throw new PcSaveException(
                $"The game's folders couldn't be given this profile's saves ({e.Message}). Both players' saves are safe: {ownerCopy} and {currentCopy}.", e);
        }
    }

    /// <summary>
    /// Replaces <paramref name="copy"/> with the files the locations hold now (each under its location's key), keeping
    /// what it had of locations not resolved now. Returns each live file and where it went in the copy.
    /// </summary>
    private static List<(string Path, string Stored)> Mirror(IReadOnlyList<SaveLocation> locations, string copy)
    {
        var writing = copy + Writing;
        if (Directory.Exists(writing))
        {
            Directory.Delete(writing, recursive: true);
        }

        var live = new List<(string, string)>();
        var seen = new HashSet<string>(Paths);
        foreach (var location in locations)
        {
            foreach (var (path, relative) in SavePaths.Files(location))
            {
                var stored = Path.Combine(location.Key, relative.Replace('/', Path.DirectorySeparatorChar));
                if (!seen.Add(stored))
                {
                    continue;
                }

                var target = Path.Combine(writing, stored);
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                File.Copy(path, target);
                File.SetLastWriteTimeUtc(target, File.GetLastWriteTimeUtc(path));
                live.Add((path, stored));
            }
        }

        Directory.CreateDirectory(writing);
        // A file of the player's own sits straight in the copy (its key is ''): its name is its place.
        var keys = new HashSet<string>(locations.Select(l => l.Key.Length > 0 ? l.Key : l.Pattern), Paths);
        if (Directory.Exists(copy))
        {
            foreach (var kept in Directory.EnumerateDirectories(copy).Where(d => !keys.Contains(Path.GetFileName(d))).ToList())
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

    /// <summary>A profile's copy into the game's folders: each location's key's files under its root.</summary>
    private static void Restore(IReadOnlyList<SaveLocation> locations, string copy)
    {
        foreach (var location in locations.Where(l => l.Key.Length == 0))
        {
            var file = Path.Combine(copy, location.Pattern);
            if (File.Exists(file))
            {
                var target = Path.Combine(location.Root, location.Pattern);
                Directory.CreateDirectory(location.Root);
                File.Copy(file, target, overwrite: true);
                File.SetLastWriteTimeUtc(target, File.GetLastWriteTimeUtc(file));
            }
        }

        foreach (var location in locations.Where(l => l.Key.Length > 0).DistinctBy(l => l.Key, Paths))
        {
            var stored = Path.Combine(copy, location.Key);
            if (!Directory.Exists(stored))
            {
                continue;
            }

            foreach (var file in Directory.EnumerateFiles(stored, "*", SearchOption.AllDirectories))
            {
                var target = Path.GetFullPath(Path.Combine(location.Root, Path.GetRelativePath(stored, file)));
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                File.Copy(file, target, overwrite: true);
                File.SetLastWriteTimeUtc(target, File.GetLastWriteTimeUtc(file));
            }
        }
    }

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
