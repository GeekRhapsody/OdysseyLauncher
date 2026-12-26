using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

/// <summary>Whose a kept copy was: this computer's save, or the server's.</summary>
public enum KeptFrom
{
    Here,
    Server,
}

/// <summary>A kept copy of a save (R2), restorable from the game's Saves page.</summary>
/// <param name="Name">The save's name (<see cref="SyncedSave.Name"/>).</param>
/// <param name="Md5">Its hash, as <see cref="SaveFiles.HashOf"/> gives it.</param>
public sealed record KeptCopy(string Path, string Name, DateTimeOffset At, KeptFrom From, string Md5);

/// <summary>
/// Kept copies of saves (R2, A5 RomM "Save sync"): before a sync replaces a save on either side, and each version a
/// sync sends or brings, a copy goes in <c>&lt;save root&gt;/&lt;profile&gt;/.odyssey-backups/&lt;system&gt;/&lt;save name&gt;/</c>,
/// named by when, whose and its MD5, so they move with the saves. The last <see cref="Kept"/> of a save stay; a copy of
/// bytes already kept isn't made again. Does file I/O.
/// </summary>
public static partial class SaveBackups
{
    public const string FolderName = ".odyssey-backups";

    /// <summary>How many copies of a save are kept.</summary>
    public const int Kept = 5;

    /// <summary>A profile's kept copies' folder.</summary>
    public static string Root(string saveRoot, string profileId) => Path.Combine(saveRoot, profileId, FolderName);

    /// <summary>Keeps <paramref name="bytes"/> as a copy of the save, unless one with its MD5 is there; then the oldest beyond <see cref="Kept"/> go.</summary>
    /// <param name="storedName">The name a save that has several forms (one sigil translates, a GameCube game's) goes by on RomM, which its copy's extension keeps (<see cref="SigilSaves.KeptExtension"/>).</param>
    public static KeptCopy Keep(string root, string systemId, SyncedSave save, byte[] bytes, string md5, KeptFrom from, DateTimeOffset at, string? storedName = null)
    {
        ArgumentNullException.ThrowIfNull(save);
        ArgumentNullException.ThrowIfNull(bytes);
        if (Find(root, systemId, save.Name, md5) is { } kept)
        {
            return kept;
        }

        var folder = Folder(root, systemId, save.Name);
        Directory.CreateDirectory(folder);
        var name = string.Create(CultureInfo.InvariantCulture, $"{at.UtcDateTime:yyyyMMdd-HHmmss-fff}-{(from == KeptFrom.Here ? "here" : "server")}-{md5}{(storedName is null ? Path.GetExtension(save.Name) : SigilSaves.KeptExtension(storedName))}");
        var path = Path.Combine(folder, name);
        File.WriteAllBytes(path + ".odyssey-part", bytes);
        File.Move(path + ".odyssey-part", path, overwrite: true);
        foreach (var old in List(root, systemId, save.Name).Skip(Kept))
        {
            File.Delete(old.Path);
        }

        return new KeptCopy(path, save.Name, at, from, md5);
    }

    /// <summary>The save's kept copies, newest first.</summary>
    public static IReadOnlyList<KeptCopy> List(string root, string systemId, string saveName)
    {
        var folder = Folder(root, systemId, saveName);
        if (!Directory.Exists(folder))
        {
            return [];
        }

        var copies = new List<KeptCopy>();
        foreach (var file in Directory.EnumerateFiles(folder))
        {
            var match = CopyName().Match(Path.GetFileName(file));
            if (match.Success && DateTime.TryParseExact(match.Groups[1].Value, "yyyyMMdd-HHmmss-fff", CultureInfo.InvariantCulture,
                    DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out var at))
            {
                copies.Add(new KeptCopy(file, saveName, new DateTimeOffset(at, TimeSpan.Zero), match.Groups[2].Value == "here" ? KeptFrom.Here : KeptFrom.Server, match.Groups[3].Value));
            }
        }

        return [.. copies.OrderByDescending(c => c.At)];
    }

    /// <summary>A kept copy with this MD5, or null.</summary>
    public static KeptCopy? Find(string root, string systemId, string saveName, string md5) =>
        List(root, systemId, saveName).FirstOrDefault(c => c.Md5 == md5);

    /// <summary>
    /// Puts a kept copy back as the save, keeping the save as it is first (when it's there). The next sync sends it, as
    /// any change here.
    /// </summary>
    /// <exception cref="SaveFileException">A zipped copy with a file outside its place.</exception>
    public static void Restore(string root, string systemId, string folder, SyncedSave save, KeptCopy copy, DateTimeOffset at)
    {
        ArgumentNullException.ThrowIfNull(save);
        ArgumentNullException.ThrowIfNull(copy);
        KeepHere(root, systemId, folder, save, at);
        SaveFiles.Write(folder, save, File.ReadAllBytes(copy.Path), SigilSaves.NameOfKept(copy.Path));
    }

    /// <summary>Keeps a copy of the save as it is here, when it's here.</summary>
    public static void KeepHere(string root, string systemId, string folder, SyncedSave save, DateTimeOffset at)
    {
        ArgumentNullException.ThrowIfNull(save);
        var unit = save.Sigil is null ? null : SigilSaves.Read(folder, save);
        if ((unit?.Bytes ?? (save.Sigil is null ? SaveFiles.Read(folder, save) : null)) is { } current)
        {
            Keep(root, systemId, save, current, SaveFiles.HashOf(current, save), KeptFrom.Here, at, unit?.Name ?? save.SentName);
        }
    }

    /// <summary>A save's copies' folder: by its name, which is unique to its game in its system's folder.</summary>
    private static string Folder(string root, string systemId, string saveName) => Path.Combine(root, systemId, saveName);

    [GeneratedRegex(@"^(\d{8}-\d{6}-\d{3})-(here|server)-([0-9a-f]{32})(\.[^.]*)?$", RegexOptions.CultureInvariant)]
    private static partial Regex CopyName();
}
