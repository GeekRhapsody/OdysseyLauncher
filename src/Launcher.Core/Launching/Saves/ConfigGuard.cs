using System.Text;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// Some keys of another program's config, as they were before a launch (A5 Profiles): an emulator that saves its
/// settings on exit can write a profile's save folder into its own config, and <see cref="Restore"/> puts back what was
/// there, so the emulator started on its own uses its own folders again. A key is a line that starts with its name and
/// then '=' or a space (<c>savefile_directory = "saves"</c>, Mednafen's <c>filesys.path_sav sav</c>); only the first
/// line of each is looked at, so the keys must be ones the file has once, outside any section.
/// </summary>
public sealed class ConfigGuard
{
    private readonly string _file;
    private readonly Dictionary<string, string?> _original;

    private ConfigGuard(string file, Dictionary<string, string?> original)
    {
        _file = file;
        _original = original;
    }

    public string File => _file;

    /// <summary>Reads <paramref name="keys"/>' lines from <paramref name="file"/>; a missing file has none of them.</summary>
    public static ConfigGuard Record(string file, IReadOnlyList<string> keys)
    {
        ArgumentNullException.ThrowIfNull(file);
        ArgumentNullException.ThrowIfNull(keys);
        var lines = System.IO.File.Exists(file) ? ReadLines(file) : [];
        var original = new Dictionary<string, string?>(StringComparer.Ordinal);
        foreach (var key in keys)
        {
            var index = IndexOf(lines, key);
            original[key] = index < 0 ? null : lines[index];
        }

        return new ConfigGuard(file, original);
    }

    /// <summary>
    /// Puts each key's line back as it was (removing one that wasn't there), writing the file only if a key changed.
    /// Returns whether it was written.
    /// </summary>
    /// <exception cref="IOException">The file couldn't be read or written.</exception>
    public bool Restore()
    {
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
            var index = IndexOf(lines, key);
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
                lines.Add(original);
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

    private static int IndexOf(List<string> lines, string key)
    {
        for (var i = 0; i < lines.Count; i++)
        {
            var line = lines[i].TrimStart();
            if (line.StartsWith(key, StringComparison.Ordinal) && line.Length > key.Length && line[key.Length] is '=' or ' ' or '\t')
            {
                return i;
            }
        }

        return -1;
    }
}
