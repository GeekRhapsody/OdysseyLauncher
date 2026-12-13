using System.Globalization;
using System.Security.Cryptography;
using Launcher.Core.Diagnostics;

namespace Launcher.Core.Firmware;

/// <summary>
/// Firmware files' MD5s (F1), kept in <c>CacheDir/firmware-hashes.tsv</c> with each file's size and time, so a file is
/// hashed again only when it changed: a check reads no file whose size and time are as they were. Rebuildable: a lost
/// cache only costs a hash of each file. Thread-safe; file I/O, so never on the main thread.
/// </summary>
public sealed class FirmwareHashes(string cacheFile, ILog? log = null)
{
    public const string FileName = "firmware-hashes.tsv";

    private readonly ILog _log = log ?? new NullLog();
    private readonly Lock _lock = new();
    private Dictionary<string, (long Size, long Ticks, string Md5)>? _entries;
    private bool _changed;

    /// <summary>How many files have been hashed (not taken from the cache), for tests and the log.</summary>
    public int Hashed { get; private set; }

    /// <summary>The file's MD5, in lower case; null when it can't be read (logged).</summary>
    public string? Md5Of(string path)
    {
        ArgumentNullException.ThrowIfNull(path);
        var info = new FileInfo(path);
        lock (_lock)
        {
            _entries ??= Load();
            if (info.Exists && _entries.TryGetValue(info.FullName, out var known) && known.Size == info.Length && known.Ticks == info.LastWriteTimeUtc.Ticks)
            {
                return known.Md5;
            }

            try
            {
                using var stream = info.OpenRead();
                var md5 = Convert.ToHexStringLower(MD5.HashData(stream));
                _entries[info.FullName] = (info.Length, info.LastWriteTimeUtc.Ticks, md5);
                _changed = true;
                Hashed++;
                return md5;
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                _log.Write(LogLevel.Warning, $"Firmware: {path} couldn't be read ({e.Message}), so its version can't be told.");
                return null;
            }
        }
    }

    /// <summary>Writes the cache when a file was hashed since it was read (written beside it, then moved over it).</summary>
    public void Save()
    {
        lock (_lock)
        {
            if (!_changed || _entries is null)
            {
                return;
            }

            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(cacheFile)!);
                var part = cacheFile + ".part";
                File.WriteAllLines(part, _entries.Select(e => string.Create(CultureInfo.InvariantCulture, $"{e.Value.Md5}\t{e.Value.Size}\t{e.Value.Ticks}\t{e.Key}")));
                File.Move(part, cacheFile, overwrite: true);
                _changed = false;
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                _log.Write(LogLevel.Warning, $"Firmware: the hash cache {cacheFile} couldn't be written ({e.Message}); files are hashed again next time.");
            }
        }
    }

    private Dictionary<string, (long, long, string)> Load()
    {
        var entries = new Dictionary<string, (long, long, string)>(OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal);
        try
        {
            if (!File.Exists(cacheFile))
            {
                return entries;
            }

            foreach (var line in File.ReadLines(cacheFile))
            {
                var parts = line.Split('\t', 4);
                if (parts.Length == 4 && long.TryParse(parts[1], NumberStyles.None, CultureInfo.InvariantCulture, out var size)
                    && long.TryParse(parts[2], NumberStyles.None, CultureInfo.InvariantCulture, out var ticks))
                {
                    entries[parts[3]] = (size, ticks, parts[0]);
                }
            }
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            _log.Write(LogLevel.Warning, $"Firmware: the hash cache {cacheFile} couldn't be read ({e.Message}); files are hashed again.");
        }

        return entries;
    }
}
