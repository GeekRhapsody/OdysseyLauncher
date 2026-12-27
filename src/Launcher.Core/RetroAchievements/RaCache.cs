using System.Text.Json;
using System.Text.Json.Serialization.Metadata;
using Launcher.Core.Diagnostics;

namespace Launcher.Core.RetroAchievements;

/// <summary>
/// What RetroAchievements last said, in <c>CacheDir/retroachievements/</c>: each console's games, each player's progress
/// in the games they looked at, and badges. A file that can't be read is as good as none. File I/O: never on the main thread.
/// </summary>
internal sealed class RaCache(string folder, ILog log)
{
    /// <summary>Where a ROM is taken out of its archive.</summary>
    public string TempDir => Path.Combine(folder, "temp");

    public RaListFile? Games(int consoleId) => Read(GamesPath(consoleId), RaJsonContext.Default.RaListFile);

    public void SaveGames(int consoleId, RaListFile list) => Write(GamesPath(consoleId), JsonSerializer.SerializeToUtf8Bytes(list, RaJsonContext.Default.RaListFile));

    public RaProgressFile? Progress(string user, int gameId) => Read(ProgressPath(user, gameId), RaJsonContext.Default.RaProgressFile);

    public void SaveProgress(string user, RaProgressFile progress) =>
        Write(ProgressPath(user, progress.Progress.GameId), JsonSerializer.SerializeToUtf8Bytes(progress, RaJsonContext.Default.RaProgressFile));

    public byte[]? Badge(string badge, bool locked)
    {
        var path = BadgePath(badge, locked);
        return File.Exists(path) ? File.ReadAllBytes(path) : null;
    }

    public void SaveBadge(string badge, bool locked, byte[] image) => Write(BadgePath(badge, locked), image);

    private string GamesPath(int consoleId) => Path.Combine(folder, "games", FormattableString.Invariant($"{consoleId}.json"));

    /// <summary>The player's folder starts with <c>u-</c>, so none is a name Windows keeps for itself.</summary>
    private string ProgressPath(string user, int gameId) =>
        Path.Combine(folder, "progress", "u-" + Uri.EscapeDataString(user.ToLowerInvariant()), FormattableString.Invariant($"{gameId}.json"));

    private string BadgePath(string badge, bool locked) => Path.Combine(folder, "badges", $"{badge}{(locked ? "_lock" : string.Empty)}.png");

    private T? Read<T>(string path, JsonTypeInfo<T> type)
        where T : class
    {
        try
        {
            return File.Exists(path) ? JsonSerializer.Deserialize(File.ReadAllBytes(path), type) : null;
        }
        catch (Exception e) when (e is JsonException or IOException or UnauthorizedAccessException)
        {
            log.Write(LogLevel.Warning, $"RetroAchievements: {path} couldn't be read ({e.Message}).");
            return null;
        }
    }

    /// <summary>A file that can't be written is only logged: it's fetched again next time.</summary>
    private void Write(string path, byte[] bytes)
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            var temporary = $"{path}.{Path.GetRandomFileName()}";
            File.WriteAllBytes(temporary, bytes);
            File.Move(temporary, path, overwrite: true);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            log.Write(LogLevel.Warning, $"RetroAchievements: {path} couldn't be written ({e.Message}).");
        }
    }
}
