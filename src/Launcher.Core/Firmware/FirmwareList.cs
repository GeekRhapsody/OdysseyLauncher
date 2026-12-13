using System.Globalization;
using Launcher.Core.Config;

namespace Launcher.Core.Firmware;

/// <summary>
/// A file an emulator expects (F1; ARCHITECTURE.md A5, "Firmware"). <see cref="Path"/> is relative to the emulator's
/// firmware folder (RetroArch's system folder, PCSX2's BIOS folder), '/'-separated; "." is the folder itself.
/// </summary>
/// <param name="Md5">The dumps it takes, lower case; none: any file of that name counts.</param>
/// <param name="Folder">A folder the emulator searches whatever the names: any file in it counts, of a size in <see cref="MinSize"/> to <see cref="MaxSize"/> when given.</param>
public sealed record FirmwareFile(
    string Path, string? Description, bool Required, bool Folder, IReadOnlyList<string> Md5, long? MinSize = null, long? MaxSize = null)
{
    /// <summary>The file's own name (<c>dc/dc_boot.bin</c>'s <c>dc_boot.bin</c>), as RomM's file of it would be called.</summary>
    public string FileName => Path[(Path.LastIndexOf('/') + 1)..];

    /// <summary>Whether a file of <paramref name="size"/> bytes can be one of a folder's dumps.</summary>
    public bool Fits(long size) => size >= (MinSize ?? 1) && size <= (MaxSize ?? long.MaxValue);
}

/// <summary>A standalone emulator's firmware: where it looks (a rule of the launcher's, by <see cref="FolderKind"/>) and what it expects there.</summary>
public sealed record EmulatorFirmware(string FolderKind, IReadOnlyList<FirmwareFile> Files);

/// <summary>
/// The firmware each built-in emulator expects (F1): RetroArch's cores by their file's stem
/// (<c>Defaults/firmware.retroarch.toml</c>, written by <c>tools/firmware-list</c> from libretro's MIT-licensed core
/// info and docs) and the standalone emulators by profile id (<c>Defaults/firmware.toml</c>, by hand).
/// </summary>
public sealed class FirmwareList
{
    public const string RetroArchFileName = "firmware.retroarch.toml";
    public const string StandaloneFileName = "firmware.toml";

    private static readonly Lazy<FirmwareList> BuiltInList = new(() =>
        Parse(BuiltInDefaults.Read(RetroArchFileName), BuiltInDefaults.Read(StandaloneFileName)));

    private readonly Dictionary<string, IReadOnlyList<FirmwareFile>> _cores;
    private readonly Dictionary<string, EmulatorFirmware> _emulators;

    private FirmwareList(Dictionary<string, IReadOnlyList<FirmwareFile>> cores, Dictionary<string, EmulatorFirmware> emulators)
    {
        _cores = cores;
        _emulators = emulators;
    }

    /// <summary>The built-in list, read once, on first use (about 3,000 lines: never on the main thread at boot).</summary>
    public static FirmwareList BuiltIn => BuiltInList.Value;

    /// <summary>The cores with firmware, by stem.</summary>
    public IReadOnlyCollection<string> Cores => _cores.Keys;

    /// <summary>The standalone emulators with firmware, by profile id.</summary>
    public IReadOnlyCollection<string> Emulators => _emulators.Keys;

    /// <summary>A RetroArch core's firmware, by its file's stem (<c>swanstation</c>); none when it needs none.</summary>
    public IReadOnlyList<FirmwareFile> ForCore(string stem) => _cores.TryGetValue(stem, out var files) ? files : [];

    /// <summary>A standalone emulator's firmware, by profile id; null when it needs none (or isn't listed yet).</summary>
    public EmulatorFirmware? ForEmulator(string id) => _emulators.GetValueOrDefault(id);

    /// <summary>Whether the list knows any file <paramref name="emulator"/> needs: its core's (by stem), else its own (by id). No I/O.</summary>
    public bool Knows(EmulatorConfig emulator)
    {
        ArgumentNullException.ThrowIfNull(emulator);
        return !emulator.RunFile && (emulator.Core is { } core && FirmwareCheck.CoreStem(core) is { } stem ? _cores.ContainsKey(stem) : _emulators.ContainsKey(emulator.Id));
    }

    /// <summary>Reads the two files. They're the app's own, so anything wrong in them throws (a test reads the built-in ones).</summary>
    public static FirmwareList Parse(ConfigFile retroArch, ConfigFile standalone)
    {
        ArgumentNullException.ThrowIfNull(retroArch);
        ArgumentNullException.ThrowIfNull(standalone);
        var cores = new Dictionary<string, IReadOnlyList<FirmwareFile>>(StringComparer.Ordinal);
        foreach (var (stem, table) in Tables(Tree(retroArch), "cores"))
        {
            cores[stem] = Files(table, $"cores.{stem}");
        }

        var emulators = new Dictionary<string, EmulatorFirmware>(StringComparer.Ordinal);
        foreach (var (id, table) in Tables(Tree(standalone), "emulators"))
        {
            var folder = String(table, "folder", $"emulators.{id}") ?? throw Bad($"emulators.{id}", "has no folder");
            emulators[id] = new EmulatorFirmware(folder, Files(table, $"emulators.{id}"));
        }

        return new FirmwareList(cores, emulators);
    }

    private static TomlTableNode Tree(ConfigFile file)
    {
        var diagnostics = new List<Diagnostic>();
        return TomlTree.ParseBuiltIn(file.Text, file.Source, diagnostics)
            ?? throw new InvalidDataException($"{file.Source}: {string.Join("; ", diagnostics.Select(d => d.ToString()))}");
    }

    private static IEnumerable<(string Key, TomlTableNode Table)> Tables(TomlTableNode root, string name)
    {
        if (!root.TryGet(name, out var node))
        {
            yield break;
        }

        var table = node as TomlTableNode ?? throw Bad(name, "isn't a table");
        foreach (var key in table.Keys)
        {
            table.TryGet(key, out var entry);
            yield return (key, entry as TomlTableNode ?? throw Bad($"{name}.{key}", "isn't a table"));
        }
    }

    private static List<FirmwareFile> Files(TomlTableNode owner, string where)
    {
        if (!owner.TryGet("files", out var node) || node is not TomlArrayNode { IsTableArray: true } array)
        {
            throw Bad(where, "has no [[files]]");
        }

        var files = new List<FirmwareFile>(array.Items.Count);
        foreach (var item in array.Items)
        {
            var file = (TomlTableNode)item;
            var path = String(file, "path", where) ?? throw Bad(where, "has a file with no path");
            files.Add(new FirmwareFile(
                path,
                String(file, "desc", where),
                Boolean(file, "required", where),
                Boolean(file, "folder", where),
                Md5s(file, where),
                Integer(file, "min_size", where),
                Integer(file, "max_size", where)));
        }

        return files;
    }

    private static string? String(TomlTableNode table, string key, string where) => table.TryGet(key, out var node)
        ? node is TomlScalar { Kind: TomlKind.String, Value: string value } ? value : throw Bad($"{where}.{key}", "isn't a string")
        : null;

    private static bool Boolean(TomlTableNode table, string key, string where) => table.TryGet(key, out var node)
        && (node is TomlScalar { Kind: TomlKind.Boolean, Value: bool value } ? value : throw Bad($"{where}.{key}", "isn't a boolean"));

    private static long? Integer(TomlTableNode table, string key, string where) => table.TryGet(key, out var node)
        ? node is TomlScalar { Kind: TomlKind.Integer, Value: long value } ? value : throw Bad($"{where}.{key}", "isn't an integer")
        : null;

    private static List<string> Md5s(TomlTableNode table, string where)
    {
        if (!table.TryGet("md5", out var node))
        {
            return [];
        }

        var md5s = new List<string>();
        foreach (var item in (node as TomlArrayNode ?? throw Bad($"{where}.md5", "isn't an array")).Items)
        {
            if (item is not TomlScalar { Value: string md5 } || md5.Length != 32 || !md5.All(char.IsAsciiHexDigitLower))
            {
                throw Bad($"{where}.md5", "has a value that isn't an MD5 in lower case");
            }

            md5s.Add(md5);
        }

        return md5s;
    }

    private static InvalidDataException Bad(string where, string what) =>
        new(string.Create(CultureInfo.InvariantCulture, $"The built-in firmware list: {where} {what}."));
}
