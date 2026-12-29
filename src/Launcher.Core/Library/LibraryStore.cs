using Launcher.Core.Config;
using Launcher.Core.Media;
using Launcher.Core.Scanning;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

/// <summary>The SQL behind <see cref="LibraryService"/>. Every method runs on a connection it's given.</summary>
internal static partial class LibraryStore
{
    // ---- Reads -----------------------------------------------------------------------------------

    public static Dictionary<string, PlaylistEntry> LoadPlaylists(SqliteConnection connection, string systemId)
    {
        var playlists = new Dictionary<string, PlaylistEntry>(StringComparer.Ordinal);
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT path_key, size_bytes, mtime_ms, refs FROM playlists WHERE system_id = $system";
        command.Parameters.AddWithValue("$system", systemId);
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            var refs = reader.GetString(3);
            var key = reader.GetString(0);
            playlists[key] = new PlaylistEntry(
                key, reader.GetInt64(1), reader.GetInt64(2), refs.Length == 0 ? [] : refs.Split('\n'));
        }

        return playlists;
    }

    /// <summary>The system's indexed images, by stored path, for <see cref="MediaScanner.Scan"/>'s cache.</summary>
    public static Dictionary<string, MediaEntry> LoadMedia(SqliteConnection connection, string systemId)
    {
        var entries = new Dictionary<string, MediaEntry>(StringComparer.Ordinal);
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT m.path, m.size_bytes, m.mtime_ms, m.width, m.height FROM media m JOIN games g ON g.game_id = m.game_id
            WHERE g.system_id = $system AND m.size_bytes IS NOT NULL AND m.mtime_ms IS NOT NULL
              AND m.width IS NOT NULL AND m.height IS NOT NULL
            """;
        command.Parameters.AddWithValue("$system", systemId);
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            // A file matched by several games (by stem) has one row each; they're all the same entry.
            entries.TryAdd(reader.GetString(0), new MediaEntry(reader.GetInt64(1), reader.GetInt64(2), reader.GetInt32(3), reader.GetInt32(4)));
        }

        return entries;
    }

    /// <summary>The system's games' <c>path_key</c>s, for <see cref="MediaScanner.Scan"/> to index only their media.</summary>
    /// <param name="remoteOnly">Only its remote games' (A5 RomM): those a scan doesn't find, but whose media it indexes.</param>
    public static List<string> LoadGameKeys(SqliteConnection connection, string systemId, bool remoteOnly = false)
    {
        using var command = connection.CreateCommand();
        command.CommandText = remoteOnly
            ? "SELECT path_key FROM games WHERE system_id = $system AND remote = 1"
            : "SELECT path_key FROM games WHERE system_id = $system";
        command.Parameters.AddWithValue("$system", systemId);
        using var reader = command.ExecuteReader();
        var keys = new List<string>();
        while (reader.Read())
        {
            keys.Add(reader.GetString(0));
        }

        return keys;
    }

    /// <summary>
    /// The games a file named after <paramref name="game"/> (its <c>path_key</c>, or that without the ROM's extension)
    /// can be media for, as <see cref="WriteMedia"/> matches files: a game with either key, and every game whose key is
    /// either plus an extension. For <see cref="ApplyGameMedia"/>.
    /// </summary>
    public static List<MediaGame> LoadGamesSharingMedia(SqliteConnection connection, GameKey game)
    {
        var name = MediaStore.NameOf(game.PathKey);
        using var command = connection.CreateCommand();

        // '/' sorts straight after '.', so [x + '.', x + '/') is every key that's x plus something after a dot.
        command.CommandText = """
            SELECT game_id, path_key, rel_path FROM games WHERE system_id = $system
              AND (path_key IN ($key, $name)
                OR (path_key >= $key || '.' AND path_key < $key || '/')
                OR (path_key >= $name || '.' AND path_key < $name || '/'))
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$name", name);
        var games = new List<MediaGame>();
        ReadMediaGames(command, games);
        games.RemoveAll(g => g.PathKey != game.PathKey && g.PathKey != name
            && MediaStore.NameOf(g.PathKey) is var stem && stem != game.PathKey && stem != name);
        return games;
    }

    /// <summary>The full path of each of the system's games' files, for finding their saves (A5 Profiles).</summary>
    public static List<string> LoadRomPaths(SqliteConnection connection, string systemId)
    {
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT d.path, g.rel_path FROM games g JOIN rom_dirs d ON d.dir_id = g.dir_id WHERE g.system_id = $system";
        command.Parameters.AddWithValue("$system", systemId);
        using var reader = command.ExecuteReader();
        var paths = new List<string>();
        while (reader.Read())
        {
            paths.Add(Path.GetFullPath(Path.Combine(reader.GetString(0), reader.GetString(1).Replace('/', Path.DirectorySeparatorChar))));
        }

        return paths;
    }

    /// <summary>The indexed images of <paramref name="kind"/> of these games, by stored path, for <see cref="MediaScanner.Probe"/>'s cache.</summary>
    public static Dictionary<string, MediaEntry> LoadMediaOf(SqliteConnection connection, IReadOnlyList<MediaGame> games, string kind)
    {
        var entries = new Dictionary<string, MediaEntry>(StringComparer.Ordinal);
        foreach (var row in LoadMediaRows(connection, null, games, kind).Values)
        {
            if (row is { SizeBytes: { } size, MtimeMs: { } mtime, Width: { } width, Height: { } height })
            {
                entries.TryAdd(row.Path, new MediaEntry(size, mtime, width, height));
            }
        }

        return entries;
    }

    // ---- User data writes --------------------------------------------------------------------------

    public static void SetFavourite(SqliteConnection connection, GameKey game, bool favourite, string profile, long now)
    {
        using var command = connection.CreateCommand();
        command.CommandText = favourite
            ? "INSERT INTO user.favourites (system_id, path_key, added_at, profile) VALUES ($system, $key, $now, $profile) ON CONFLICT DO NOTHING"
            : "DELETE FROM user.favourites WHERE profile = $profile AND system_id = $system AND path_key = $key";
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$now", now);
        command.ExecuteNonQuery();
    }

    // sort_title is the key of the user's sort title (sort_name) if there is one, else of their title (A4 userdata.db).
    public static void SetTitleOverride(SqliteConnection connection, GameKey game, string? title)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, title, sort_title) VALUES ($system, $key, $title, $sort)
            ON CONFLICT (system_id, path_key) DO UPDATE SET title = excluded.title,
                sort_title = CASE WHEN sort_name IS NULL THEN excluded.sort_title ELSE sort_title END
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$title", (object?)title ?? DBNull.Value);
        command.Parameters.AddWithValue("$sort", title is null ? DBNull.Value : TitleParser.SortKey(title));
        command.ExecuteNonQuery();
    }

    public static void SetSortTitleOverride(SqliteConnection connection, GameKey game, string? sortTitle)
    {
        using var read = connection.CreateCommand();
        read.CommandText = "SELECT title FROM user.game_overrides WHERE system_id = $system AND path_key = $key";
        read.Parameters.AddWithValue("$system", game.SystemId);
        read.Parameters.AddWithValue("$key", game.PathKey);
        var sortBy = sortTitle ?? read.ExecuteScalar() as string;

        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, sort_name, sort_title) VALUES ($system, $key, $name, $sort)
            ON CONFLICT (system_id, path_key) DO UPDATE SET sort_name = excluded.sort_name, sort_title = excluded.sort_title
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$name", (object?)sortTitle ?? DBNull.Value);
        command.Parameters.AddWithValue("$sort", sortBy is null ? DBNull.Value : TitleParser.SortKey(sortBy));
        command.ExecuteNonQuery();
    }

    public static void SetMetadataOverride(SqliteConnection connection, GameKey game, MetadataOverride values)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, description, release_date, developer, publisher, genre, players, rating)
            VALUES ($system, $key, $description, $release, $developer, $publisher, $genre, $players, $rating)
            ON CONFLICT (system_id, path_key) DO UPDATE SET description = excluded.description,
                release_date = excluded.release_date, developer = excluded.developer, publisher = excluded.publisher,
                genre = excluded.genre, players = excluded.players, rating = excluded.rating
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$description", (object?)values.Description ?? DBNull.Value);
        command.Parameters.AddWithValue("$release", (object?)values.ReleaseDate ?? DBNull.Value);
        command.Parameters.AddWithValue("$developer", (object?)values.Developer ?? DBNull.Value);
        command.Parameters.AddWithValue("$publisher", (object?)values.Publisher ?? DBNull.Value);
        command.Parameters.AddWithValue("$genre", (object?)values.Genre ?? DBNull.Value);
        command.Parameters.AddWithValue("$players", (object?)values.Players ?? DBNull.Value);
        command.Parameters.AddWithValue("$rating", (object?)values.Rating ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    public static void SetHidden(SqliteConnection connection, GameKey game, bool hidden)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, hidden) VALUES ($system, $key, $hidden)
            ON CONFLICT (system_id, path_key) DO UPDATE SET hidden = excluded.hidden
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$hidden", hidden ? 1 : 0);
        command.ExecuteNonQuery();
    }

    public static void SetEmulatorOverride(SqliteConnection connection, GameKey game, string? emulator)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, emulator) VALUES ($system, $key, $emulator)
            ON CONFLICT (system_id, path_key) DO UPDATE SET emulator = excluded.emulator
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$emulator", (object?)emulator ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    /// <summary>The shader the user chose for one game (2026-12-25); null goes back to its system's.</summary>
    public static void SetShaderOverride(SqliteConnection connection, GameKey game, string? shader)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, shader) VALUES ($system, $key, $shader)
            ON CONFLICT (system_id, path_key) DO UPDATE SET shader = excluded.shader
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$shader", (object?)shader ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    /// <summary>How the user plays a game on a web page (2026-12-28).</summary>
    public static void SetBrowserOptions(SqliteConnection connection, GameKey game, Launching.BrowserGameOptions options)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, browser_whole_page, browser_cursor) VALUES ($system, $key, $page, $cursor)
            ON CONFLICT (system_id, path_key) DO UPDATE SET browser_whole_page = excluded.browser_whole_page, browser_cursor = excluded.browser_cursor
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$page", options.WholePage ? 1 : DBNull.Value);
        command.Parameters.AddWithValue("$cursor", options.CursorOn ? 1 : DBNull.Value);
        command.ExecuteNonQuery();
    }

    /// <summary>The template the user chose for one game (2026-10-07); null goes back to its system's.</summary>
    public static void SetGameTemplate(SqliteConnection connection, GameKey game, string? template)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, template) VALUES ($system, $key, $template)
            ON CONFLICT (system_id, path_key) DO UPDATE SET template = excluded.template
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$template", (object?)template ?? DBNull.Value);
        command.ExecuteNonQuery();
    }

    /// <summary>Every template id some game has chosen, each once, for the theme to load with its own.</summary>
    public static List<string> GetChosenTemplates(SqliteConnection connection)
    {
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT DISTINCT template FROM user.game_overrides WHERE template IS NOT NULL ORDER BY template";
        using var reader = command.ExecuteReader();
        var ids = new List<string>();
        while (reader.Read())
        {
            ids.Add(reader.GetString(0));
        }

        return ids;
    }

    /// <summary>
    /// A deleted game's rows (2026-10-03), in one transaction: the game (its metadata, media rows, matches and scrape
    /// state go with it), the cached playlists among its files, and the system's count. userdata.db keeps its rows,
    /// as for any file that disappears (A4 Orphans).
    /// </summary>
    public static void RemoveDeletedGame(SqliteConnection connection, GameKey game, IReadOnlyList<string> deletedKeys)
    {
        using var transaction = connection.BeginTransaction();
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.Parameters.AddWithValue("$system", game.SystemId);
        var key = command.Parameters.AddWithValue("$key", game.PathKey);
        command.CommandText = "DELETE FROM games WHERE system_id = $system AND path_key = $key";
        command.ExecuteNonQuery();

        command.CommandText = "DELETE FROM playlists WHERE system_id = $system AND path_key = $key";
        foreach (var deleted in deletedKeys)
        {
            key.Value = deleted;
            command.ExecuteNonQuery();
        }

        command.CommandText = "UPDATE systems SET game_count = (SELECT COUNT(*) FROM games WHERE system_id = $system AND remote = 0) WHERE system_id = $system";
        command.ExecuteNonQuery();
        transaction.Commit();
    }

    // ---- Play history ----------------------------------------------------------------------------

    public static long BeginSession(SqliteConnection connection, GameKey game, string emulator, string profile, long startedAtMs)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.play_sessions (system_id, path_key, emulator, started_at, profile) VALUES ($system, $key, $emulator, $started, $profile)
            RETURNING session_id
            """;
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$emulator", emulator);
        command.Parameters.AddWithValue("$started", startedAtMs);
        return (long)command.ExecuteScalar()!;
    }

    /// <summary>The profile's sessions of the game, newest first: the emulator, and when each started and ended (null while it runs).</summary>
    public static List<(string Emulator, DateTimeOffset StartedAt, DateTimeOffset? EndedAt)> Sessions(SqliteConnection connection, GameKey game, string profile)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT emulator, started_at, ended_at FROM user.play_sessions
            WHERE system_id = $system AND path_key = $key AND profile = $profile ORDER BY started_at DESC
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$profile", profile);
        using var reader = command.ExecuteReader();
        var sessions = new List<(string, DateTimeOffset, DateTimeOffset?)>();
        while (reader.Read())
        {
            sessions.Add((reader.GetString(0), DateTimeOffset.FromUnixTimeMilliseconds(reader.GetInt64(1)),
                reader.IsDBNull(2) ? null : DateTimeOffset.FromUnixTimeMilliseconds(reader.GetInt64(2))));
        }

        return sessions;
    }

    public static void EndSession(SqliteConnection connection, PlaySessionEnd end)
    {
        var endedAt = end.StartedAt.ToUnixTimeMilliseconds() + (long)end.Duration.TotalMilliseconds;
        using var transaction = connection.BeginTransaction();
        string? profile;
        using (var close = connection.CreateCommand())
        {
            close.Transaction = transaction;
            close.CommandText = "UPDATE user.play_sessions SET ended_at = $ended, exit_code = $code WHERE session_id = $id RETURNING profile";
            close.Parameters.AddWithValue("$id", end.SessionId);
            close.Parameters.AddWithValue("$ended", endedAt);
            close.Parameters.AddWithValue("$code", (object?)end.ExitCode ?? DBNull.Value);
            profile = close.ExecuteScalar() as string;
        }

        // The session's profile, which a switch during the game doesn't change.
        if (end.CountAsPlay && profile is not null)
        {
            AddPlay(connection, transaction, end.Game, profile, (long)Math.Round(end.Duration.TotalSeconds, MidpointRounding.AwayFromZero), endedAt);
        }

        transaction.Commit();
    }

    /// <summary>
    /// Sessions still open were left by a launcher that died while a game ran (A4). How long the game ran isn't
    /// known, so each is closed at its start time: it counts as a play, with no play time.
    /// </summary>
    public static int CloseOrphanedSessions(SqliteConnection connection)
    {
        using var transaction = connection.BeginTransaction();
        var open = new List<(long Id, GameKey Game, long StartedAt, string Profile)>();
        using (var select = connection.CreateCommand())
        {
            select.Transaction = transaction;
            select.CommandText = "SELECT session_id, system_id, path_key, started_at, profile FROM user.play_sessions WHERE ended_at IS NULL";
            using var reader = select.ExecuteReader();
            while (reader.Read())
            {
                open.Add((reader.GetInt64(0), new GameKey(reader.GetString(1), reader.GetString(2)), reader.GetInt64(3), reader.GetString(4)));
            }
        }

        foreach (var (id, game, startedAt, profile) in open)
        {
            using var close = connection.CreateCommand();
            close.Transaction = transaction;
            close.CommandText = "UPDATE user.play_sessions SET ended_at = started_at WHERE session_id = $id";
            close.Parameters.AddWithValue("$id", id);
            close.ExecuteNonQuery();
            AddPlay(connection, transaction, game, profile, 0, startedAt);
        }

        transaction.Commit();
        return open.Count;
    }

    private static void AddPlay(SqliteConnection connection, SqliteTransaction transaction, GameKey game, string profile, long seconds, long playedAtMs)
    {
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = """
            INSERT INTO user.play_stats (system_id, path_key, play_count, total_seconds, last_played_at, profile)
            VALUES ($system, $key, 1, $seconds, $played, $profile)
            ON CONFLICT (profile, system_id, path_key) DO UPDATE SET
                play_count = play_count + 1,
                total_seconds = total_seconds + excluded.total_seconds,
                last_played_at = MAX(COALESCE(last_played_at, 0), excluded.last_played_at)
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$seconds", seconds);
        command.Parameters.AddWithValue("$played", playedAtMs);
        command.Parameters.AddWithValue("$profile", profile);
        command.ExecuteNonQuery();
    }

    /// <summary>
    /// Gives one profile's favourites and play history to another (A5 Profiles): those from before profiles ('') to the
    /// first profile when it's made, and back when the last is removed. A row the other already has stays where it is.
    /// </summary>
    public static void MoveUserData(SqliteConnection connection, string from, string to)
    {
        using var transaction = connection.BeginTransaction();
        foreach (var sql in (ReadOnlySpan<string>)[
            "UPDATE OR IGNORE user.favourites SET profile = $to WHERE profile = $from",
            "UPDATE OR IGNORE user.play_stats SET profile = $to WHERE profile = $from",
            "UPDATE user.play_sessions SET profile = $to WHERE profile = $from"])
        {
            using var command = connection.CreateCommand();
            command.Transaction = transaction;
            command.CommandText = sql;
            command.Parameters.AddWithValue("$from", from);
            command.Parameters.AddWithValue("$to", to);
            command.ExecuteNonQuery();
        }

        transaction.Commit();
    }

    /// <summary>The current profile's id, or '' with no profiles: what the user data's <c>profile</c> columns hold (A5 Profiles).</summary>
    internal static string ProfileOf(AppConfig config) => ProfileOf(config.Settings.Profiles.Current);

    /// <summary>A profile's id in the user data: '' with no profiles (A5 Profiles).</summary>
    internal static string ProfileOf(Profile? profile) => profile?.Id ?? string.Empty;

    /// <summary>User data stored under an alias (e.g. imported as 'genesis') moves to the canonical id (A4).</summary>
    public static void RekeyAliases(SqliteConnection connection, AppConfig config)
    {
        using var transaction = connection.BeginTransaction();
        foreach (var system in config.Systems)
        {
            foreach (var alias in system.Aliases)
            {
                foreach (var table in (ReadOnlySpan<string>)["favourites", "play_stats", "manual_matches", "game_overrides", "romm_links", "game_title_ids"])
                {
                    // OR IGNORE: a row that already exists under the canonical id wins; the alias row stays as an orphan.
                    Execute(connection, transaction, $"UPDATE OR IGNORE user.{table} SET system_id = $id WHERE system_id = $alias", system.Id, alias);
                }

                Execute(connection, transaction, "UPDATE user.play_sessions SET system_id = $id WHERE system_id = $alias", system.Id, alias);
            }
        }

        transaction.Commit();
    }

    private static void Execute(SqliteConnection connection, SqliteTransaction transaction, string sql, string id, string alias)
    {
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = sql;
        command.Parameters.AddWithValue("$id", id);
        command.Parameters.AddWithValue("$alias", alias);
        command.ExecuteNonQuery();
    }

    // ---- Scan results ----------------------------------------------------------------------------

    /// <param name="Remote">Only on the RomM server (A5 RomM): a scan never deletes it, and a file found at its path makes it local.</param>
    private sealed record Existing(long GameId, long DirId, string RelPath, long SizeBytes, long MtimeMs, long? AddedMs, bool Remote);

    /// <summary>
    /// Writes scan results in one transaction: rows are inserted, updated or deleted by <c>path_key</c>, so a
    /// case-only rename keeps its game id and its user data, and unchanged rows aren't written at all.
    /// </summary>
    /// <param name="media">The media found for each scan, at the same index; null entries (or a null list) leave media alone.</param>
    /// <param name="keepOnly">When set, systems not in this set are deleted (a full rescan).</param>
    /// <param name="added">When set, collects the games this scan added (their scraped data is restored after, M4).</param>
    /// <param name="mediaChanged">When set, collects the games whose media rows changed (M6).</param>
    public static List<SystemScanSummary> Apply(
        SqliteConnection connection,
        IReadOnlyList<SystemScan> scans,
        IReadOnlyList<MediaScan?>? media,
        IReadOnlySet<string>? keepOnly,
        long now,
        List<GameKey>? added = null,
        List<GameKey>? mediaChanged = null)
    {
        var summaries = new List<SystemScanSummary>(scans.Count);
        using var transaction = connection.BeginTransaction();
        using var statements = new Statements(connection, transaction);
        for (var i = 0; i < scans.Count; i++)
        {
            summaries.Add(ApplyOne(connection, transaction, statements, scans[i], media?[i], now, added, mediaChanged));
        }

        if (keepOnly is not null)
        {
            using var list = connection.CreateCommand();
            list.Transaction = transaction;
            list.CommandText = "SELECT system_id FROM systems";
            var stale = new List<string>();
            using (var reader = list.ExecuteReader())
            {
                while (reader.Read())
                {
                    if (!keepOnly.Contains(reader.GetString(0)))
                    {
                        stale.Add(reader.GetString(0));
                    }
                }
            }

            foreach (var systemId in stale)
            {
                using var delete = connection.CreateCommand();
                delete.Transaction = transaction;
                delete.CommandText = "DELETE FROM systems WHERE system_id = $system";
                delete.Parameters.AddWithValue("$system", systemId);
                delete.ExecuteNonQuery();
            }
        }

        transaction.Commit();
        return summaries;
    }

    private static SystemScanSummary ApplyOne(
        SqliteConnection connection, SqliteTransaction transaction, Statements s, SystemScan scan, MediaScan? media, long now,
        List<GameKey>? addedKeys, List<GameKey>? mediaChanged)
    {
        var system = scan.SystemId;
        s.Bind(s.InsertSystem, ("$system", system));
        s.InsertSystem.ExecuteNonQuery();

        // Folders: keep ids for folders that are still listed, so their games aren't touched.
        var oldDirs = new Dictionary<string, (long Id, long Position)>(StringComparer.Ordinal);
        s.Bind(s.SelectDirs, ("$system", system));
        using (var reader = s.SelectDirs.ExecuteReader())
        {
            while (reader.Read())
            {
                oldDirs[reader.GetString(1)] = (reader.GetInt64(0), reader.GetInt64(2));
            }
        }

        var dirIds = new long[scan.RomDirs.Count];
        for (var i = 0; i < scan.RomDirs.Count; i++)
        {
            if (oldDirs.Remove(scan.RomDirs[i], out var old))
            {
                dirIds[i] = old.Id;
                if (old.Position != i)
                {
                    s.Bind(s.UpdateDirPosition, ("$id", old.Id), ("$position", i));
                    s.UpdateDirPosition.ExecuteNonQuery();
                }
            }
            else
            {
                s.Bind(s.InsertDir, ("$system", system), ("$position", i), ("$path", scan.RomDirs[i]));
                dirIds[i] = (long)s.InsertDir.ExecuteScalar()!;
            }
        }

        var existing = new Dictionary<string, Existing>(StringComparer.Ordinal);
        s.Bind(s.SelectGames, ("$system", system));
        using (var reader = s.SelectGames.ExecuteReader())
        {
            while (reader.Read())
            {
                existing[reader.GetString(1)] = new Existing(
                    reader.GetInt64(0), reader.GetInt64(2), reader.GetString(3), reader.GetInt64(4), reader.GetInt64(5),
                    reader.IsDBNull(6) ? null : reader.GetInt64(6), reader.GetBoolean(7));
            }
        }

        int added = 0, updated = 0, unchanged = 0;
        foreach (var game in scan.Games)
        {
            var dirId = dirIds[game.DirIndex];
            long? addedMs = game.CreatedMs > 0 ? game.CreatedMs : null;
            if (!existing.Remove(game.PathKey, out var old))
            {
                var title = TitleParser.Parse(FileStem(game.RelPath));
                s.Bind(s.InsertGame,
                    ("$system", system), ("$dir", dirId), ("$rel", game.RelPath), ("$key", game.PathKey),
                    ("$size", game.SizeBytes), ("$mtime", game.MtimeMs), ("$added", addedMs));
                BindTitle(s, s.InsertGame, title);
                s.InsertGame.ExecuteNonQuery();
                added++;
                addedKeys?.Add(new GameKey(system, game.PathKey));
                continue;
            }

            var renamed = !string.Equals(old.RelPath, game.RelPath, StringComparison.Ordinal);
            var contentChanged = old.SizeBytes != game.SizeBytes || old.MtimeMs != game.MtimeMs;
            if (!renamed && !contentChanged && old.DirId == dirId && old.AddedMs == addedMs && !old.Remote)
            {
                unchanged++;
                continue;
            }

            s.Bind(s.UpdateGame,
                ("$id", old.GameId), ("$dir", dirId), ("$rel", game.RelPath), ("$size", game.SizeBytes),
                ("$mtime", game.MtimeMs), ("$added", addedMs), ("$changed", contentChanged ? 1 : 0));
            s.UpdateGame.ExecuteNonQuery();
            if (renamed)
            {
                // A case-only rename changes the file-name title too, unless the game has a scraped title.
                var title = TitleParser.Parse(FileStem(game.RelPath));
                if (ScrapedTitle(connection, transaction, old.GameId) is { } scraped)
                {
                    title = title with { Title = scraped, SortTitle = TitleParser.SortKey(scraped) };
                }

                s.Bind(s.UpdateTitle, ("$id", old.GameId));
                BindTitle(s, s.UpdateTitle, title);
                s.UpdateTitle.ExecuteNonQuery();
            }

            updated++;
        }

        var removed = 0;
        foreach (var gone in existing.Values)
        {
            if (gone.Remote)
            {
                continue;
            }

            s.Bind(s.DeleteGame, ("$id", gone.GameId));
            s.DeleteGame.ExecuteNonQuery();
            removed++;
        }

        // A folder no longer scanned goes, unless remote games are to be downloaded into it: it then stays, unscanned.
        foreach (var (_, oldDir) in oldDirs)
        {
            s.Bind(s.DeleteDir, ("$id", oldDir.Id));
            s.DeleteDir.ExecuteNonQuery();
        }

        ApplyPlaylists(connection, transaction, s, system, scan.Playlists);
        if (media is not null)
        {
            ApplyMedia(connection, transaction, system, media, mediaChanged);
        }

        s.Bind(s.UpdateSystem, ("$system", system), ("$now", now));
        s.UpdateSystem.ExecuteNonQuery();
        return new SystemScanSummary(system, added, updated, removed, unchanged, scan.FilesSeen, scan.PlaylistsRead);
    }

    /// <summary>One system's media alone, in a transaction of their own (no ROM scan).</summary>
    public static void ApplyMediaOnly(SqliteConnection connection, string systemId, MediaScan media, List<GameKey> changed)
    {
        using var transaction = connection.BeginTransaction();
        ApplyMedia(connection, transaction, systemId, media, changed);
        transaction.Commit();
    }

    /// <summary>
    /// The media rows of one <paramref name="kind"/> of <paramref name="games"/> (<see cref="LoadGamesSharingMedia"/>),
    /// made to match <paramref name="files"/> (<see cref="MediaScanner.Probe"/>), in a transaction of their own. Every
    /// other row stays as it is.
    /// </summary>
    public static void ApplyGameMedia(
        SqliteConnection connection, string systemId, string kind, IReadOnlyList<MediaGame> games, IReadOnlyList<MediaFile> files, List<GameKey> changed)
    {
        using var transaction = connection.BeginTransaction();
        var existing = LoadMediaRows(connection, transaction, games, kind);
        WriteMedia(connection, transaction, systemId, files, games, existing, changed);
        transaction.Commit();
    }

    private static void ApplyPlaylists(
        SqliteConnection connection, SqliteTransaction transaction, Statements s, string system, IReadOnlyList<PlaylistEntry> playlists)
    {
        var old = new Dictionary<string, (long Size, long Mtime, string Refs)>(StringComparer.Ordinal);
        using (var select = connection.CreateCommand())
        {
            select.Transaction = transaction;
            select.CommandText = "SELECT path_key, size_bytes, mtime_ms, refs FROM playlists WHERE system_id = $system";
            select.Parameters.AddWithValue("$system", system);
            using var reader = select.ExecuteReader();
            while (reader.Read())
            {
                old[reader.GetString(0)] = (reader.GetInt64(1), reader.GetInt64(2), reader.GetString(3));
            }
        }

        foreach (var playlist in playlists)
        {
            var refs = string.Join('\n', playlist.Refs);
            if (old.Remove(playlist.PathKey, out var previous)
                && previous.Size == playlist.SizeBytes && previous.Mtime == playlist.MtimeMs && previous.Refs == refs)
            {
                continue;
            }

            s.Bind(s.UpsertPlaylist,
                ("$system", system), ("$key", playlist.PathKey), ("$size", playlist.SizeBytes),
                ("$mtime", playlist.MtimeMs), ("$refs", refs));
            s.UpsertPlaylist.ExecuteNonQuery();
        }

        foreach (var gone in old.Keys)
        {
            s.Bind(s.DeletePlaylist, ("$system", system), ("$key", gone));
            s.DeletePlaylist.ExecuteNonQuery();
        }
    }

    private readonly record struct MediaRow(string Path, long? SizeBytes, long? MtimeMs, int? Width, int? Height);

    /// <summary>A game, as media is matched to it: <c>rel_path</c> for the names its files may have.</summary>
    public readonly record struct MediaGame(long GameId, string PathKey, string RelPath);

    /// <summary>Makes the system's media rows match the media folder (<see cref="WriteMedia"/>).</summary>
    private static void ApplyMedia(
        SqliteConnection connection, SqliteTransaction transaction, string system, MediaScan media, List<GameKey>? changed)
    {
        var existing = new Dictionary<(long GameId, string Kind), MediaRow>();
        using (var select = connection.CreateCommand())
        {
            select.Transaction = transaction;
            select.CommandText = """
                SELECT m.game_id, m.kind, m.path, m.size_bytes, m.mtime_ms, m.width, m.height
                FROM media m JOIN games g ON g.game_id = m.game_id
                WHERE g.system_id = $system
                """;
            select.Parameters.AddWithValue("$system", system);
            ReadMediaRows(select, existing);
        }

        if (media.Files.Count == 0 && existing.Count == 0)
        {
            return;
        }

        var games = new List<MediaGame>();
        using (var select = connection.CreateCommand())
        {
            select.Transaction = transaction;
            select.CommandText = "SELECT game_id, path_key, rel_path FROM games WHERE system_id = $system";
            select.Parameters.AddWithValue("$system", system);
            ReadMediaGames(select, games);
        }

        WriteMedia(connection, transaction, system, media.Files, games, existing, changed);
    }

    /// <summary>The media rows of one kind of these games, by game and kind.</summary>
    private static Dictionary<(long GameId, string Kind), MediaRow> LoadMediaRows(
        SqliteConnection connection, SqliteTransaction? transaction, IReadOnlyList<MediaGame> games, string kind)
    {
        var rows = new Dictionary<(long GameId, string Kind), MediaRow>();
        using var select = connection.CreateCommand();
        select.Transaction = transaction;
        select.CommandText = "SELECT game_id, kind, path, size_bytes, mtime_ms, width, height FROM media WHERE game_id = $id AND kind = $kind";
        foreach (var game in games)
        {
            select.Parameters.Clear();
            select.Parameters.AddWithValue("$id", game.GameId);
            select.Parameters.AddWithValue("$kind", kind);
            ReadMediaRows(select, rows);
        }

        return rows;
    }

    /// <summary>Reads <c>game_id, kind, path, size_bytes, mtime_ms, width, height</c> rows.</summary>
    private static void ReadMediaRows(SqliteCommand select, Dictionary<(long GameId, string Kind), MediaRow> rows)
    {
        using var reader = select.ExecuteReader();
        while (reader.Read())
        {
            rows[(reader.GetInt64(0), reader.GetString(1))] = new MediaRow(
                reader.GetString(2),
                reader.IsDBNull(3) ? null : reader.GetInt64(3),
                reader.IsDBNull(4) ? null : reader.GetInt64(4),
                reader.IsDBNull(5) ? null : reader.GetInt32(5),
                reader.IsDBNull(6) ? null : reader.GetInt32(6));
        }
    }

    /// <summary>Reads <c>game_id, path_key, rel_path</c> rows.</summary>
    private static void ReadMediaGames(SqliteCommand select, List<MediaGame> games)
    {
        using var reader = select.ExecuteReader();
        while (reader.Read())
        {
            games.Add(new MediaGame(reader.GetInt64(0), reader.GetString(1), reader.GetString(2)));
        }
    }

    /// <summary>
    /// Makes <paramref name="existing"/>, the media rows of <paramref name="games"/>, match <paramref name="files"/>. A
    /// file matches the game whose <c>path_key</c> is its match key; otherwise every game whose <c>path_key</c> is its
    /// match key plus an extension. Every kind (images, videos, per-game models) is matched the same way, whether a
    /// scrape or the user put the file there.
    /// </summary>
    private static void WriteMedia(
        SqliteConnection connection, SqliteTransaction transaction, string system, IReadOnlyList<MediaFile> files,
        IReadOnlyList<MediaGame> games, Dictionary<(long GameId, string Kind), MediaRow> existing, List<GameKey>? changed)
    {
        var byKey = new Dictionary<string, long>(StringComparer.Ordinal);
        var keyOf = new Dictionary<long, string>();
        var byStem = new Dictionary<string, List<long>>(StringComparer.Ordinal);
        foreach (var game in games)
        {
            byKey[game.PathKey] = game.GameId;
            keyOf[game.GameId] = game.PathKey;
            var stem = MediaStore.NameOf(game.PathKey);
            if (stem.Length == game.PathKey.Length)
            {
                continue;
            }

            if (!byStem.TryGetValue(stem, out var ids))
            {
                byStem[stem] = ids = [];
            }

            ids.Add(game.GameId);
        }

        // Exact matches first, so they win over a stem match of the same kind.
        var wanted = new Dictionary<(long GameId, string Kind), MediaFile>();
        foreach (var file in files)
        {
            if (byKey.TryGetValue(file.MatchKey, out var id))
            {
                wanted.TryAdd((id, file.Kind), file);
            }
        }

        foreach (var file in files)
        {
            if (byStem.TryGetValue(file.MatchKey, out var ids))
            {
                foreach (var id in ids)
                {
                    wanted.TryAdd((id, file.Kind), file);
                }
            }
        }

        using var upsert = connection.CreateCommand();
        upsert.Transaction = transaction;
        upsert.CommandText = """
            INSERT INTO media (game_id, kind, path, width, height, size_bytes, mtime_ms)
            VALUES ($id, $kind, $path, $width, $height, $size, $mtime)
            ON CONFLICT (game_id, kind) DO UPDATE SET path = excluded.path, width = excluded.width, height = excluded.height,
                size_bytes = excluded.size_bytes, mtime_ms = excluded.mtime_ms
            """;
        foreach (var ((id, kind), file) in wanted)
        {
            if (existing.Remove((id, kind), out var old)
                && old == new MediaRow(file.Path, file.SizeBytes, file.MtimeMs, file.Width, file.Height))
            {
                continue;
            }

            upsert.Parameters.Clear();
            upsert.Parameters.AddWithValue("$id", id);
            upsert.Parameters.AddWithValue("$kind", kind);
            upsert.Parameters.AddWithValue("$path", file.Path);
            upsert.Parameters.AddWithValue("$width", file.Width is { } width ? width : DBNull.Value);
            upsert.Parameters.AddWithValue("$height", file.Height is { } height ? height : DBNull.Value);
            upsert.Parameters.AddWithValue("$size", file.SizeBytes);
            upsert.Parameters.AddWithValue("$mtime", file.MtimeMs);
            upsert.ExecuteNonQuery();
            Changed(id);
        }

        using var delete = connection.CreateCommand();
        delete.Transaction = transaction;
        delete.CommandText = "DELETE FROM media WHERE game_id = $id AND kind = $kind";
        foreach (var (id, kind) in existing.Keys)
        {
            delete.Parameters.Clear();
            delete.Parameters.AddWithValue("$id", id);
            delete.Parameters.AddWithValue("$kind", kind);
            delete.ExecuteNonQuery();
            Changed(id);
        }

        void Changed(long id)
        {
            if (changed is not null && keyOf.TryGetValue(id, out var key) && !changed.Contains(new GameKey(system, key)))
            {
                changed.Add(new GameKey(system, key));
            }
        }
    }

    private static string? ScrapedTitle(SqliteConnection connection, SqliteTransaction transaction, long gameId)
    {
        using var command = connection.CreateCommand();
        command.Transaction = transaction;
        command.CommandText = "SELECT title FROM metadata WHERE game_id = $id";
        command.Parameters.AddWithValue("$id", gameId);
        return command.ExecuteScalar() as string;
    }

    internal static string FileStemOf(string relPath) => FileStem(relPath);

    private static void BindTitle(Statements s, SqliteCommand command, TitleInfo title) =>
        s.Bind(command, false,
            ("$title", title.Title), ("$sort", title.SortTitle), ("$region", title.Region),
            ("$languages", title.Languages), ("$revision", title.Revision), ("$disc", title.Disc), ("$tags", title.Tags));

    private static string FileStem(string relPath)
    {
        var slash = relPath.LastIndexOf('/');
        var name = slash < 0 ? relPath : relPath[(slash + 1)..];
        var dot = name.LastIndexOf('.');
        return dot > 0 ? name[..dot] : name;
    }

    /// <summary>Prepared statements, reused for every row of a scan.</summary>
    private sealed class Statements : IDisposable
    {
        private readonly List<SqliteCommand> _all = [];

        public Statements(SqliteConnection connection, SqliteTransaction transaction)
        {
            SqliteCommand Make(string sql)
            {
                var command = connection.CreateCommand();
                command.Transaction = transaction;
                command.CommandText = sql;
                _all.Add(command);
                return command;
            }

            InsertSystem = Make("INSERT INTO systems (system_id) VALUES ($system) ON CONFLICT DO NOTHING");
            UpdateSystem = Make("""
                UPDATE systems SET scanned_at = $now,
                    game_count = (SELECT COUNT(*) FROM games WHERE system_id = $system AND remote = 0),
                    remote_count = (SELECT COUNT(*) FROM games WHERE system_id = $system AND remote = 1)
                WHERE system_id = $system
                """);
            SelectDirs = Make("SELECT dir_id, path, position FROM rom_dirs WHERE system_id = $system");
            InsertDir = Make("INSERT INTO rom_dirs (system_id, position, path) VALUES ($system, $position, $path) RETURNING dir_id");
            UpdateDirPosition = Make("UPDATE rom_dirs SET position = $position WHERE dir_id = $id");
            DeleteDir = Make("""
                DELETE FROM rom_dirs WHERE dir_id = $id AND NOT EXISTS (SELECT 1 FROM games WHERE dir_id = $id);
                UPDATE rom_dirs SET position = -1 WHERE dir_id = $id;
                """);
            SelectGames = Make("SELECT game_id, path_key, dir_id, rel_path, size_bytes, mtime_ms, added_ms, remote FROM games WHERE system_id = $system");
            InsertGame = Make("""
                INSERT INTO games (system_id, dir_id, rel_path, path_key, size_bytes, mtime_ms, added_ms,
                                   title, sort_title, region, languages, revision, disc, tags)
                VALUES ($system, $dir, $rel, $key, $size, $mtime, $added, $title, $sort, $region, $languages, $revision, $disc, $tags)
                """);
            // New content invalidates the hashes.
            UpdateGame = Make("""
                UPDATE games SET dir_id = $dir, rel_path = $rel, size_bytes = $size, mtime_ms = $mtime, added_ms = $added, remote = 0,
                    crc32 = CASE WHEN $changed THEN NULL ELSE crc32 END,
                    md5 = CASE WHEN $changed THEN NULL ELSE md5 END,
                    sha1 = CASE WHEN $changed THEN NULL ELSE sha1 END
                WHERE game_id = $id
                """);
            UpdateTitle = Make("""
                UPDATE games SET title = $title, sort_title = $sort, region = $region, languages = $languages,
                    revision = $revision, disc = $disc, tags = $tags
                WHERE game_id = $id
                """);
            DeleteGame = Make("DELETE FROM games WHERE game_id = $id");
            UpsertPlaylist = Make("""
                INSERT INTO playlists (system_id, path_key, size_bytes, mtime_ms, refs) VALUES ($system, $key, $size, $mtime, $refs)
                ON CONFLICT (system_id, path_key) DO UPDATE SET size_bytes = excluded.size_bytes,
                    mtime_ms = excluded.mtime_ms, refs = excluded.refs
                """);
            DeletePlaylist = Make("DELETE FROM playlists WHERE system_id = $system AND path_key = $key");
        }

        public SqliteCommand InsertSystem { get; }

        public SqliteCommand UpdateSystem { get; }

        public SqliteCommand SelectDirs { get; }

        public SqliteCommand InsertDir { get; }

        public SqliteCommand UpdateDirPosition { get; }

        public SqliteCommand DeleteDir { get; }

        public SqliteCommand SelectGames { get; }

        public SqliteCommand InsertGame { get; }

        public SqliteCommand UpdateGame { get; }

        public SqliteCommand UpdateTitle { get; }

        public SqliteCommand DeleteGame { get; }

        public SqliteCommand UpsertPlaylist { get; }

        public SqliteCommand DeletePlaylist { get; }

        /// <summary>Sets parameters by name, creating them on first use. Clears the others first unless told not to.</summary>
        public void Bind(SqliteCommand command, params (string Name, object? Value)[] values) => Bind(command, true, values);

        public void Bind(SqliteCommand command, bool clear, params (string Name, object? Value)[] values)
        {
            if (clear)
            {
                command.Parameters.Clear();
            }

            foreach (var (name, value) in values)
            {
                if (command.Parameters.Contains(name))
                {
                    command.Parameters[name].Value = value ?? DBNull.Value;
                }
                else
                {
                    command.Parameters.AddWithValue(name, value ?? DBNull.Value);
                }
            }
        }

        public void Dispose()
        {
            foreach (var command in _all)
            {
                command.Dispose();
            }
        }
    }
}
