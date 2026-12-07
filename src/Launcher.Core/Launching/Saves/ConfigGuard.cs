using System.Text;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// Some keys of another program's config, as they were before a launch (A5 Profiles): an emulator that saves its
/// settings on exit can write a profile's save folder into its own config, and <see cref="Restore"/> puts back what was
/// there, so the emulator started on its own uses its own folders again. A key is a line that starts with its name and
/// then '=', ':' or a space (<c>savefile_directory = "saves"</c>, Mednafen's <c>filesys.path_sav sav</c>, YAML's
/// <c>pref-path: ...</c>), in the whole file or in one INI section; only the first line of each is looked at. A guard of a whole file
/// (<see cref="RecordFile"/>) puts back all of it, or deletes it if it wasn't there.
/// </summary>
public sealed class ConfigGuard
{
    private readonly string _file;
    private readonly Dictionary<string, string?> _original;
    private readonly string? _section;
    private readonly bool _whole;
    private readonly byte[]? _contents;

    private ConfigGuard(string file, Dictionary<string, string?> original, string? section = null, bool whole = false, byte[]? contents = null)
    {
        _file = file;
        _original = original;
        _section = section;
        _whole = whole;
        _contents = contents;
    }

    public string File => _file;

    /// <summary>The copy of a file the launcher keeps the first time it changes it (<c>IniText.BackupSuffix</c>).</summary>
    private const string BackupSuffix = ".odyssey-backup";

    /// <summary>Reads <paramref name="keys"/>' lines from <paramref name="file"/>; a missing file has none of them.</summary>
    /// <param name="saveRoot">
    /// A line naming a folder in it was left by a launch that never put it back (the launcher closed during the game):
    /// the line kept the first time the launcher changed the file (its backup) is taken instead, else none.
    /// </param>
    /// <param name="section">The INI section the keys are in (as written in its header); null: anywhere in the file.</param>
    /// <param name="left">
    /// Another key of the file says a launch never put it back, though these keys' lines don't name the save root (a
    /// file name relative to a folder that does): every line is the backup's, as for a line that names it.
    /// </param>
    public static ConfigGuard Record(string file, IReadOnlyList<string> keys, string? saveRoot = null, string? section = null, bool left = false)
    {
        ArgumentNullException.ThrowIfNull(file);
        ArgumentNullException.ThrowIfNull(keys);
        var lines = System.IO.File.Exists(file) ? ReadLines(file) : [];
        List<string>? backup = null;
        var original = new Dictionary<string, string?>(StringComparer.Ordinal);
        foreach (var key in keys)
        {
            var index = IndexOf(lines, key, section);
            var line = index < 0 ? null : lines[index];
            if (saveRoot is not null && (left || line is not null && Names(line, saveRoot)))
            {
                backup ??= System.IO.File.Exists(file + BackupSuffix) ? ReadLines(file + BackupSuffix) : [];
                var before = IndexOf(backup, key, section);
                line = before < 0 || Names(backup[before], saveRoot) ? null : backup[before];
            }

            original[key] = line;
        }

        return new ConfigGuard(file, original, section);
    }

    /// <summary>
    /// All of <paramref name="file"/> as it is now; a missing file is deleted again by <see cref="Restore"/>. One that
    /// names a folder in <paramref name="saveRoot"/> is taken from its backup, as <see cref="Record"/> does.
    /// </summary>
    public static ConfigGuard RecordFile(string file, string? saveRoot = null)
    {
        ArgumentNullException.ThrowIfNull(file);
        var contents = System.IO.File.Exists(file) ? System.IO.File.ReadAllBytes(file) : null;
        if (contents is not null && saveRoot is not null && Names(Encoding.UTF8.GetString(contents), saveRoot))
        {
            contents = System.IO.File.Exists(file + BackupSuffix) ? System.IO.File.ReadAllBytes(file + BackupSuffix) : null;
        }

        return new ConfigGuard(file, [], whole: true, contents: contents);
    }

    /// <summary>
    /// Puts each key's line back as it was (removing one that wasn't there), writing the file only if a key changed.
    /// Returns whether it was written.
    /// </summary>
    /// <exception cref="IOException">The file couldn't be read or written.</exception>
    public bool Restore()
    {
        if (_whole)
        {
            return RestoreFile();
        }

        if (!System.IO.File.Exists(_file))
        {
            return false;
        }

        var bytes = System.IO.File.ReadAllBytes(_file);
        var bom = bytes.Length >= 3 && bytes[0] == 0xEF && bytes[1] == 0xBB && bytes[2] == 0xBF;
        var text = new UTF8Encoding(false).GetString(bytes, bom ? 3 : 0, bom ? bytes.Length - 3 : bytes.Length);
        var newline = text.Contains("\r\n", StringComparison.Ordinal) ? "\r\n" : "\n";
        var lines = Split(text);
        var changed = false;
        foreach (var (key, original) in _original)
        {
            var index = IndexOf(lines, key, _section);
            var current = index < 0 ? null : lines[index];
            if (current == original)
            {
                continue;
            }

            changed = true;
            if (original is null)
            {
                lines.RemoveAt(index);
            }
            else if (index < 0)
            {
                Insert(lines, original);
            }
            else
            {
                lines[index] = original;
            }
        }

        if (!changed)
        {
            return false;
        }

        var body = new UTF8Encoding(false).GetBytes(string.Join(newline, lines) + (lines.Count > 0 ? newline : string.Empty));
        var temporary = _file + ".saving";
        System.IO.File.WriteAllBytes(temporary, bom ? [0xEF, 0xBB, 0xBF, .. body] : body);
        System.IO.File.Move(temporary, _file, overwrite: true);
        return true;
    }

    private bool RestoreFile()
    {
        var exists = System.IO.File.Exists(_file);
        if (_contents is null)
        {
            if (exists)
            {
                System.IO.File.Delete(_file);
            }

            return exists;
        }

        if (exists && System.IO.File.ReadAllBytes(_file).AsSpan().SequenceEqual(_contents))
        {
            return false;
        }

        System.IO.File.WriteAllBytes(_file, _contents);
        return true;
    }

    /// <summary>Whether <paramref name="text"/> names a folder in <paramref name="saveRoot"/>, with either kind of slash.</summary>
    internal static bool Names(string text, string saveRoot) =>
        text.Replace('\\', '/').Contains(saveRoot.Replace('\\', '/'), StringComparison.OrdinalIgnoreCase);

    private static List<string> ReadLines(string file) => Split(System.IO.File.ReadAllText(file));

    private static List<string> Split(string text)
    {
        var lines = new List<string>(text.Split('\n'));
        if (lines.Count > 0 && lines[^1].Length == 0)
        {
            lines.RemoveAt(lines.Count - 1);
        }

        for (var i = 0; i < lines.Count; i++)
        {
            lines[i] = lines[i].TrimEnd('\r');
        }

        return lines;
    }

    /// <summary>A line put back where none is now: at the end of its section (made again if it's gone), else of the file.</summary>
    private void Insert(List<string> lines, string line)
    {
        if (_section is null)
        {
            lines.Add(line);
            return;
        }

        var (start, end) = Range(lines, _section);
        if (start < 0)
        {
            lines.Add("[" + _section + "]");
            lines.Add(line);
            return;
        }

        while (end > start && lines[end - 1].Trim().Length == 0)
        {
            end--;
        }

        lines.Insert(end, line);
    }

    /// <summary>The lines of <paramref name="section"/> after its header; the whole file when it's null; (-1, -1) when it's not there.</summary>
    private static (int Start, int End) Range(List<string> lines, string? section)
    {
        if (section is null)
        {
            return (0, lines.Count);
        }

        var header = "[" + section + "]";
        var start = lines.FindIndex(l => l.Trim().Equals(header, StringComparison.OrdinalIgnoreCase));
        if (start < 0)
        {
            return (-1, -1);
        }

        var end = start + 1;
        while (end < lines.Count && !lines[end].TrimStart().StartsWith('['))
        {
            end++;
        }

        return (start + 1, end);
    }

    private static int IndexOf(List<string> lines, string key, string? section)
    {
        var (start, end) = Range(lines, section);
        for (var i = Math.Max(start, 0); i < end; i++)
        {
            var line = lines[i].TrimStart();
            if (line.StartsWith(key, StringComparison.Ordinal) && line.Length > key.Length && line[key.Length] is '=' or ':' or ' ' or '\t')
            {
                return i;
            }
        }

        return -1;
    }
}
