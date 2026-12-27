using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

namespace Launcher.Core.Launching.Saves;

/// <summary>A save that can't travel: a zipped save past the limits, or a zip from the server that would write outside its place.</summary>
public sealed class SaveFileException(string message) : IOException(message);

/// <summary>
/// A save's bytes and hash (R2), as RomM hashes it (docs/romm-api.md, "Save sync"): a file's MD5, unless the file is
/// itself a zip, which RomM hashes by its contents (a PCSX2 state: <see cref="ZipContents"/>, R6); a zipped save's MD5
/// of its files' <c>"&lt;name&gt;:&lt;md5&gt;"</c> lines sorted by name, which is the hash of the zip it travels as. Writes go
/// beside the file, then replace it; a zip from the server writes its files and never deletes one. Does file I/O.
/// </summary>
public static class SaveFiles
{
    /// <summary>A zipped save's limits (Romora's): the most files, the largest file, and all of it.</summary>
    public const int MaxFiles = 4000;

    public const long MaxFileBytes = 64L * 1024 * 1024;

    public const long MaxTotalBytes = 512L * 1024 * 1024;

    private const string Part = ".odyssey-part";

    /// <summary>A whole folder's last version while the server's takes its place, when it isn't kept (a Switch game's title folder).</summary>
    private const string Replaced = ".odyssey-replaced";

    /// <summary>
    /// Each file's hash by its path, size and time, for this run: a pass hashes every save, and a PC game's copy can be
    /// many files (R3). A file written again has another time, so it's read again; one written within <see cref="Settled"/>
    /// isn't remembered, as its next write may not change its time. A whole save's key is its path; a
    /// zipped save's file's, its MD5 alone, is <see cref="PartKey"/> and its path.
    /// </summary>
    private static readonly System.Collections.Concurrent.ConcurrentDictionary<string, (long Length, DateTime Written, string Md5)> Hashes = new();

    /// <summary>How long after a file's last write its hash is remembered: well over a clock tick's length (Windows' about 15 ms), and too short to read a large state twice.</summary>
    private static readonly TimeSpan Settled = TimeSpan.FromMilliseconds(100);

    /// <summary>The cache's key prefix for a zipped save's file, hashed by its MD5 alone.</summary>
    private const string PartKey = "part:";

    /// <summary>An empty file's MD5: no emulator's save, so neither side's (R10).</summary>
    public const string EmptyMd5 = "d41d8cd98f00b204e9800998ecf8427e";

    /// <summary>
    /// The save's hash here, or null when it isn't here (no file, an empty one, or a PS2 card with no save on it; a zipped save with no file in its
    /// folders). One that sigil translates has sigil's fingerprint, which isn't its bytes' hash (R12).
    /// </summary>
    /// <exception cref="SaveFileException">A zipped save is past the limits, or sigil can't read one it translates.</exception>
    /// <exception cref="InvalidDataException">A file that is a zip has a corrupt entry.</exception>
    public static string? Hash(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        if (save.Sigil is not null)
        {
            return SigilSaves.Collect(folder, save)?.Identity;
        }

        if (!save.Zipped)
        {
            var path = Path.Combine(folder, save.Paths[0]);
            return IsSave(path) ? FileHash(path, whole: true) : null;
        }

        var files = Files(folder, save);
        if (save.IsLoneFile && files.Count == 1)
        {
            return FileHash(files[0].Path, whole: false);
        }

        return files.Count == 0 ? null : CombinedHash(files.Select(f => (f.Name, FileHash(f.Path, whole: false))));
    }

    /// <summary>The save's size here (a zipped save's files together) and when it was last written, for a negotiation.</summary>
    public static (long Size, DateTimeOffset Written) Stat(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        if (save.Sigil is not null)
        {
            return SigilSaves.Stat(folder, save);
        }

        if (!save.Zipped)
        {
            var file = new FileInfo(Path.Combine(folder, save.Paths[0]));
            return file.Exists ? (file.Length, file.LastWriteTimeUtc) : (0, DateTimeOffset.UnixEpoch);
        }

        var files = Files(folder, save).Select(f => new FileInfo(f.Path)).ToList();
        return files.Count == 0
            ? (0, DateTimeOffset.UnixEpoch)
            : (files.Sum(f => f.Length), files.Max(f => f.LastWriteTimeUtc));
    }

    /// <summary>The save as it travels: a file's bytes, or a zip of a zipped save's files (with their times); null when it isn't here.</summary>
    public static byte[]? Read(string folder, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        if (save.Sigil is not null)
        {
            return SigilSaves.Read(folder, save)?.Bytes;
        }

        if (!save.Zipped)
        {
            var path = Path.Combine(folder, save.Paths[0]);
            return IsSave(path) ? File.ReadAllBytes(path) : null;
        }

        var files = Files(folder, save);
        if (files.Count == 0)
        {
            return null;
        }

        if (save.IsLoneFile)
        {
            return File.ReadAllBytes(files[0].Path);
        }

        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, path) in files)
            {
                var entry = zip.CreateEntry(name, CompressionLevel.Optimal);
                entry.LastWriteTime = File.GetLastWriteTime(path);
                using var to = entry.Open();
                using var from = File.OpenRead(path);
                from.CopyTo(to);
            }
        }

        return bytes.ToArray();
    }

    /// <summary>Whether a single file is a save: not an empty one, nor a PS2 card with no save on it, which PCSX2 makes as a game starts.</summary>
    private static bool IsSave(string path) => HasBytes(path) && !(path.EndsWith(".ps2", StringComparison.OrdinalIgnoreCase) && SigilSaves.IsBlankPs2Card(path));

    /// <summary>Whether a file has anything in it: an emulator that stopped while writing can leave an empty one.</summary>
    private static bool HasBytes(string path) => new FileInfo(path) is { Exists: true, Length: > 0 };

    /// <summary>
    /// The save and the clock (<c>.rtc</c>, or null) in the one zip a client that sends a RetroArch game's files together
    /// makes of them (Batocera's: docs/romm-save-sync.md). Written as it is, the zip would be the <c>.srm</c> itself.
    /// </summary>
    /// <exception cref="SaveFileException">The zip holds anything else, so it isn't known what it is.</exception>
    public static (byte[] Save, byte[]? Clock) Unpack(byte[] bytes, string name)
    {
        using var zip = new ZipArchive(new MemoryStream(bytes), ZipArchiveMode.Read);
        ZipArchiveEntry? save = null;
        ZipArchiveEntry? clock = null;
        foreach (var entry in Entries(zip))
        {
            var suffix = entry.FullName == entry.Name ? Path.GetExtension(entry.Name).ToLowerInvariant() : null;
            if (suffix == ".srm" && save is null)
            {
                save = entry;
            }
            else if (suffix == ".rtc" && clock is null)
            {
                clock = entry;
            }
            else
            {
                throw new SaveFileException($"The server's {name} is a zip with a file that isn't the game's save ({entry.FullName}), so it wasn't used.");
            }
        }

        return save is null
            ? throw new SaveFileException($"The server's {name} is a zip without the game's save, so it wasn't used.")
            : (ReadEntry(save), clock is null ? null : ReadEntry(clock));
    }

    /// <summary><see cref="HashOf(byte[], bool)"/> for the save's bytes, a GameCube game's one file among them, which isn't in a zip.</summary>
    /// <exception cref="SaveFileException">A zip past the limits.</exception>
    /// <exception cref="InvalidDataException">A zipped save's bytes aren't a zip, or a zip's entry is corrupt.</exception>
    public static string HashOf(byte[] bytes, SyncedSave save)
    {
        ArgumentNullException.ThrowIfNull(save);
        return save.CardCode is not null && !IsZip(bytes) ? Md5(bytes) : HashOf(bytes, save.Zipped);
    }

    /// <summary>Whether the bytes start as a zip's do.</summary>
    internal static bool IsZip(byte[] bytes) => bytes.AsSpan().StartsWith("PK\x03\x04"u8);

    /// <summary>The hash of a save's bytes as they travel (a zip's of its files, and a file that is a zip's of its contents), as RomM gives it.</summary>
    /// <exception cref="SaveFileException">A zip past the limits.</exception>
    /// <exception cref="InvalidDataException">A zipped save's bytes aren't a zip, or a zip's entry is corrupt.</exception>
    public static string HashOf(byte[] bytes, bool zipped)
    {
        ArgumentNullException.ThrowIfNull(bytes);
        if (!zipped)
        {
            using var stream = new MemoryStream(bytes, writable: false);
            return ZipContents.Hash(stream) ?? Md5(bytes);
        }

        using var zip = new ZipArchive(new MemoryStream(bytes), ZipArchiveMode.Read);
        return CombinedHash(Entries(zip).Select(e => (e.FullName, Md5(ReadEntry(e)))));
    }

    /// <summary>
    /// Puts the save's bytes in place: a file beside its place, then moved over it; a PSP game's zip's files each so,
    /// every one in a save folder in PPSSPP's <see cref="SyncedSaves.SaveData"/>, none deleted; a whole folder's zip (a
    /// PC game's copy, a Wii game's <c>data/</c>) as the folder whole, written beside it,
    /// then moved, a PC game's last version kept as <c>.previous</c> (R3: a save the game deleted mustn't come back); a
    /// GameCube game's zip, or its one file, as its <c>.gci</c> files in its card folder, the game's files it lacks removed (R7). The caller
    /// keeps a copy of what's replaced first.
    /// </summary>
    /// <param name="storedName">The name RomM has it under, for a save sigil translates (<see cref="SigilSaves.Restore"/>).</param>
    /// <exception cref="SaveFileException">A zip with a file outside its place, or past the limits; nothing is written.</exception>
    public static void Write(string folder, SyncedSave save, byte[] bytes, string? storedName = null)
    {
        ArgumentNullException.ThrowIfNull(save);
        ArgumentNullException.ThrowIfNull(bytes);
        if (save.Sigil is not null)
        {
            SigilSaves.Restore(folder, save, bytes, storedName);
            return;
        }

        if (!save.Zipped)
        {
            Replace(Path.Combine(folder, save.Paths[0]), bytes, null);
            return;
        }

        if (save.CardCode is { } lone && !IsZip(bytes))
        {
            var place = ZipRoot(folder, save);
            WriteCard(place, save, lone, [(SyncedSaves.GciName(place, save.Paths, bytes), bytes, null)]);
            return;
        }

        using var zip = new ZipArchive(new MemoryStream(bytes), ZipArchiveMode.Read);
        if (save.Parts is { } parts)
        {
            WriteParts(folder, save, parts, Entries(zip));
            return;
        }

        var root = ZipRoot(folder, save);
        if (save.CardCode is { } code)
        {
            WriteCard(root, save, code, [.. Entries(zip).Select(e => (e.FullName, ReadEntry(e), (DateTime?)e.LastWriteTime.UtcDateTime))]);
            return;
        }

        // A whole folder's files go into a folder beside it, which then replaces it.
        var whole = save.Whole is { } relative ? Path.Combine(folder, relative) : null;
        var targets = save.IsPsp ? PspTargets(Entries(zip), root, save.Name) : Targets(Entries(zip), root, whole ?? root, save.Name);
        var into = whole is null ? null : whole + PcSaves.Writing;
        if (into is not null && Directory.Exists(into))
        {
            Directory.Delete(into, recursive: true);
        }

        foreach (var (entry, target) in targets)
        {
            Replace(into is null ? target : Path.Combine(into, Path.GetRelativePath(whole!, target)), ReadEntry(entry), entry.LastWriteTime.UtcDateTime);
        }

        if (whole is not null)
        {
            ReplaceFolder(whole, into!, save.KeepPrevious);
        }
    }

    /// <summary>
    /// A GameCube game's files into its card folder: each a <c>.gci</c> with a plain name carrying the game's code (no
    /// other game's save is ever written), then the game's files here that didn't come removed, so a save deleted
    /// elsewhere doesn't come back.
    /// </summary>
    /// <exception cref="SaveFileException">A file isn't one of the game's <c>.gci</c> files; nothing is written.</exception>
    private static void WriteCard(string card, SyncedSave save, string code, List<(string Name, byte[] Bytes, DateTime? Written)> files)
    {
        foreach (var (name, bytes, _) in files)
        {
            if (name != Path.GetFileName(name) || !name.EndsWith(".gci", StringComparison.OrdinalIgnoreCase) || !SyncedSaves.IsGci(bytes, code))
            {
                throw new SaveFileException($"The server's {save.Name} has a file that isn't one of the game's saves ({name}), so it wasn't used.");
            }
        }

        foreach (var (name, bytes, written) in files)
        {
            Replace(Path.Combine(card, name), bytes, written);
        }

        foreach (var stale in save.Paths.Except(files.Select(f => f.Name), StringComparer.OrdinalIgnoreCase))
        {
            File.Delete(Path.Combine(card, stale));
        }
    }

    /// <summary>
    /// A zip of parts (R8) into each part's folder: every file is checked to be within a part first, so nothing is
    /// written when one isn't; then each part the zip has is written beside its folder and replaces it whole (a 3DS
    /// save archive is a filesystem, which a stale file can break). A part the zip lacks is left as it is, and so is
    /// <see cref="SyncedSave.Skipped"/> (R11).
    /// </summary>
    /// <exception cref="SaveFileException">A file isn't in one of the parts; nothing is written.</exception>
    private static void WriteParts(string folder, SyncedSave save, IReadOnlyList<SavePart> parts, List<ZipArchiveEntry> entries)
    {
        entries.RemoveAll(e => (save.Skipped is { } skipped && e.FullName.StartsWith(skipped + "/", StringComparison.Ordinal)) || (save.HasSizeFiles && SyncedSaves.IsSizeFile(e.Name)));
        var writes = new List<(string Whole, string Into, List<(ZipArchiveEntry Entry, string Path)> Targets)>();
        foreach (var part in parts)
        {
            var mine = entries.Where(e => e.FullName.StartsWith(part.Prefix + "/", StringComparison.Ordinal)).ToList();
            if (mine.Count > 0)
            {
                var whole = Path.Combine(folder, part.Folder);
                var into = whole + PcSaves.Writing;
                writes.Add((whole, into, Targets(mine, into, into, save.Name, part.Prefix.Length + 1)));
            }
        }

        if (entries.FirstOrDefault(e => !parts.Any(p => e.FullName.StartsWith(p.Prefix + "/", StringComparison.Ordinal))) is { } stray)
        {
            throw new SaveFileException($"The server's {save.Name} has a file outside its place ({stray.FullName}), so it wasn't used.");
        }

        foreach (var (whole, into, targets) in writes)
        {
            if (Directory.Exists(into))
            {
                Directory.Delete(into, recursive: true);
            }

            foreach (var (entry, target) in targets)
            {
                Replace(target, ReadEntry(entry), entry.LastWriteTime.UtcDateTime);
            }

            if (save.HasSizeFiles && Directory.Exists(whole))
            {
                foreach (var size in Directory.EnumerateFiles(whole).Where(f => SyncedSaves.IsSizeFile(Path.GetFileName(f))))
                {
                    File.Copy(size, Path.Combine(into, Path.GetFileName(size)));
                }
            }

            ReplaceFolder(whole, into, keepPrevious: false);
        }
    }

    /// <summary>
    /// Where each of a zip's files goes under <paramref name="root"/> (its name, less its first <paramref name="skip"/>
    /// characters: a part's prefix), all of them within <paramref name="within"/>.
    /// </summary>
    /// <exception cref="SaveFileException">A file would go elsewhere; nothing is written.</exception>
    private static List<(ZipArchiveEntry Entry, string Path)> Targets(List<ZipArchiveEntry> entries, string root, string within, string name, int skip = 0)
    {
        var inside = Path.GetFullPath(within) + Path.DirectorySeparatorChar;
        var targets = new List<(ZipArchiveEntry Entry, string Path)>();
        foreach (var entry in entries)
        {
            var target = Path.GetFullPath(Path.Combine(root, entry.FullName[skip..]));
            if (!target.StartsWith(inside, StringComparison.OrdinalIgnoreCase) || entry.FullName.Contains(':', StringComparison.Ordinal))
            {
                throw new SaveFileException($"The server's {name} has a file outside its place ({entry.FullName}), so it wasn't used.");
            }

            targets.Add((entry, target));
        }

        return targets;
    }

    /// <summary>A PSP zip's <see cref="Targets"/>, its names from the save folders.</summary>
    /// <exception cref="SaveFileException">A file isn't in a save folder; nothing is written.</exception>
    private static List<(ZipArchiveEntry Entry, string Path)> PspTargets(List<ZipArchiveEntry> entries, string saveData, string name)
    {
        var targets = Targets(entries, saveData, saveData, name);
        return targets.FirstOrDefault(t => Path.GetDirectoryName(t.Path) == Path.GetFullPath(saveData)).Entry is { } stray
            ? throw new SaveFileException($"The server's {name} has a file outside its place ({stray.FullName}), so it wasn't used.")
            : targets;
    }

    /// <summary>
    /// <paramref name="written"/> becomes <paramref name="folder"/>, whose last version is kept as <c>.previous</c> with
    /// <paramref name="keepPrevious"/>, else deleted once the new one is in place.
    /// </summary>
    private static void ReplaceFolder(string folder, string written, bool keepPrevious)
    {
        Directory.CreateDirectory(written);
        var previous = folder + (keepPrevious ? PcSaves.Previous : Replaced);
        if (Directory.Exists(folder))
        {
            if (Directory.Exists(previous))
            {
                Directory.Delete(previous, recursive: true);
            }

            Directory.Move(folder, previous);
        }

        Directory.Move(written, folder);
        if (!keepPrevious && Directory.Exists(previous))
        {
            Directory.Delete(previous, recursive: true);
        }
    }

    /// <summary>
    /// The folder a zipped save's names are relative to: its own (<see cref="SyncedSave.Root"/>: a Wii game's title
    /// category, a GameCube game's card, R7), else its whole folder (a PC game's copy, R3),
    /// else PPSSPP's <see cref="SyncedSaves.SaveData"/> (in <see cref="ProfileSaves.PpssppPspFolder"/>).
    /// </summary>
    private static string ZipRoot(string folder, SyncedSave save) =>
        save.Root is { } root ? Path.Combine(folder, root) : save.Whole is { } whole ? Path.Combine(folder, whole)
        : Path.Combine(ProfileSaves.PpssppPspFolder(folder), SyncedSaves.SaveData);

    /// <summary>
    /// A file's hash, read again only when its size or time changed since it was last hashed: a <paramref name="whole"/>
    /// save's as RomM hashes the file (a zip's by its contents), a zipped save's file's its MD5.
    /// </summary>
    private static string FileHash(string path, bool whole)
    {
        var info = new FileInfo(path);
        var key = (whole ? string.Empty : PartKey) + info.FullName;
        if (Hashes.TryGetValue(key, out var known) && known.Length == info.Length && known.Written == info.LastWriteTimeUtc)
        {
            return known.Md5;
        }

        using var stream = File.OpenRead(info.FullName);
        var hash = whole ? ZipContents.Hash(stream) : null;
        if (hash is null)
        {
            stream.Position = 0;
            hash = Convert.ToHexStringLower(MD5.HashData(stream));
        }

        // Written just now, it may be written again within the same tick of the file system's clock, which its time wouldn't show.
        if ((DateTime.UtcNow - info.LastWriteTimeUtc).Duration() > Settled)
        {
            Hashes[key] = (info.Length, info.LastWriteTimeUtc, hash);
        }

        return hash;
    }

    /// <summary>An MD5 as RomM writes it: 32 lower-case hex digits.</summary>
    public static string Md5(byte[] bytes) => Convert.ToHexStringLower(MD5.HashData(bytes));

    private static string CombinedHash(IEnumerable<(string Name, string Md5)> files) =>
        Md5(Encoding.UTF8.GetBytes(string.Join('\n', files.OrderBy(f => f.Name, StringComparer.Ordinal).Select(f => $"{f.Name}:{f.Md5}"))));

    /// <summary>A zipped save's files, each by its name in the zip: its parts' (R8), else those under its zip's root.</summary>
    private static List<(string Name, string Path)> Files(string folder, SyncedSave save)
    {
        if (save.Parts is not { } parts)
        {
            return ZippedFiles(ZipRoot(folder, save), save, [.. save.Paths.Select(p => (p, string.Empty))]);
        }

        return ZippedFiles(folder, save, [.. parts.Select(p => (p.Folder, p.Prefix))]);
    }

    /// <summary>
    /// A zipped save's files under <paramref name="places"/> (folders, or a GameCube game's <c>.gci</c> files: R7),
    /// relative to <paramref name="folder"/>, each by its name in the zip: relative to <paramref name="folder"/>, its
    /// zip's root, with '/'; or, for a part (R8), its prefix and its name relative to the part's folder.
    /// </summary>
    private static List<(string Name, string Path)> ZippedFiles(string folder, SyncedSave save, List<(string Place, string Prefix)> places)
    {
        var files = new List<(string, string)>();
        long total = 0;
        foreach (var (relative, prefix) in places)
        {
            var directory = new DirectoryInfo(Path.Combine(folder, relative));
            IEnumerable<FileInfo> found = directory.Exists ? directory.EnumerateFiles("*", SearchOption.AllDirectories)
                : File.Exists(directory.FullName) ? [new FileInfo(directory.FullName)]
                : [];
            foreach (var file in found)
            {
                if (file.Name.EndsWith(Part, StringComparison.Ordinal) || (save.HasSizeFiles && SyncedSaves.IsSizeFile(file.Name)))
                {
                    continue;
                }

                total += file.Length;
                if (files.Count >= MaxFiles || file.Length > MaxFileBytes || total > MaxTotalBytes)
                {
                    throw new SaveFileException($"{save.Name} is too big to sync: at most {MaxFiles} files, {MaxFileBytes / (1024 * 1024)} MB a file and {MaxTotalBytes / (1024 * 1024)} MB in all.");
                }

                var name = prefix.Length == 0
                    ? Path.GetRelativePath(folder, file.FullName)
                    : prefix + "/" + Path.GetRelativePath(directory.FullName, file.FullName);
                files.Add((name.Replace('\\', '/'), file.FullName));
            }
        }

        return files;
    }

    /// <summary>A zip's files (not its folders), within the limits.</summary>
    private static List<ZipArchiveEntry> Entries(ZipArchive zip)
    {
        var entries = zip.Entries.Where(e => !e.FullName.EndsWith('/')).ToList();
        if (entries.Count > MaxFiles || entries.Any(e => e.Length > MaxFileBytes) || entries.Sum(e => e.Length) > MaxTotalBytes)
        {
            throw new SaveFileException($"The zip is too big: at most {MaxFiles} files, {MaxFileBytes / (1024 * 1024)} MB a file and {MaxTotalBytes / (1024 * 1024)} MB in all.");
        }

        return entries;
    }

    /// <summary>An entry's bytes, read no further than it says it is, as a zip's sizes can lie.</summary>
    private static byte[] ReadEntry(ZipArchiveEntry entry)
    {
        using var stream = entry.Open();
        using var bytes = new MemoryStream((int)entry.Length);
        var buffer = new byte[81920];
        for (int read; (read = stream.Read(buffer)) > 0;)
        {
            if (bytes.Length + read > MaxFileBytes)
            {
                throw new SaveFileException($"{entry.FullName} in the zip is over {MaxFileBytes / (1024 * 1024)} MB.");
            }

            bytes.Write(buffer, 0, read);
        }

        return bytes.ToArray();
    }

    /// <summary>Puts a file in place whole: written beside it, then moved over it, with <paramref name="written"/> as its time when given.</summary>
    internal static void Replace(string path, byte[] bytes, DateTime? written)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        var part = path + Part;
        File.WriteAllBytes(part, bytes);
        if (written is { } time)
        {
            File.SetLastWriteTimeUtc(part, time);
        }

        File.Move(part, path, overwrite: true);
    }
}
