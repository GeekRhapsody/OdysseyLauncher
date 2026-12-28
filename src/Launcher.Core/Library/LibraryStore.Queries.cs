using Launcher.Core.Config;
using Launcher.Core.Media;
using Launcher.Core.Scraping;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Library;

// The grids' and details' reads, apart from the scan's writes (split at 1,500 lines: CLAUDE.md).
internal static partial class LibraryStore
{
    /// <param name="showRemote">Whether the RomM server's games count (A5 RomM): while it's online.</param>
    public static List<SystemSummary> GetSystems(SqliteConnection connection, AppConfig config, bool showRemote = false)
    {
        var rows = new Dictionary<string, (int Count, long? ScannedAt)>(StringComparer.Ordinal);
        using (var command = connection.CreateCommand())
        {
            command.CommandText = showRemote
                ? "SELECT system_id, game_count + remote_count, scanned_at FROM systems"
                : "SELECT system_id, game_count, scanned_at FROM systems";
            using var reader = command.ExecuteReader();
            while (reader.Read())
            {
                rows[reader.GetString(0)] = (reader.GetInt32(1), reader.IsDBNull(2) ? null : reader.GetInt64(2));
            }
        }

        var systems = new List<SystemSummary>(config.Systems.Count);
        foreach (var system in config.Systems)
        {
            var found = rows.TryGetValue(system.Id, out var row);
            systems.Add(new SystemSummary(
                system.Id,
                system.Name,
                found ? row.Count : 0,
                found && row.ScannedAt is { } ms ? DateTimeOffset.FromUnixTimeMilliseconds(ms) : null));
        }

        return systems;
    }

    // The grid queries select only what a cell draws. Title order uses games_by_system when no title is
    // overridden; the COALESCE keeps overridden titles in their own place. Another order (A4 Grid queries) joins what
    // it sorts by, and sorts in a temporary B-tree, as All games always does.
    // The cover: the media folder's, else RomM's art for a remote game (romm_art, joined only when there's no media row:
    // A5 RomM, "Art on demand").
    private const string CoverColumns =
        "COALESCE(m.path, a.path), f.added_at IS NOT NULL, COALESCE(m.width, a.width), COALESCE(m.height, a.height), "
        + "COALESCE(m.size_bytes, a.size_bytes), COALESCE(m.mtime_ms, a.mtime_ms)";

    private const string GamesColumns =
        "g.game_id, COALESCE(o.title, g.title), " + CoverColumns + ", o.template, o.sort_name, g.region, g.remote";

    private const string GamesFrom = """
        FROM games g
        LEFT JOIN user.game_overrides o ON o.system_id = g.system_id AND o.path_key = g.path_key
        LEFT JOIN user.favourites f ON f.profile = $profile AND f.system_id = g.system_id AND f.path_key = g.path_key
        LEFT JOIN media m ON m.game_id = g.game_id AND m.kind = 'cover'
        LEFT JOIN romm_art a ON a.game_id = g.game_id AND a.kind = 'cover' AND m.game_id IS NULL
        """;

    // A remote game (only on the RomM server, A5 RomM) shows only while the server is online ($remote).
    private const string Visible = "COALESCE(o.hidden, 0) = 0 AND (g.remote = 0 OR $remote)";
    private const string TitleKey = "COALESCE(o.sort_title, g.sort_title)";
    private const string PlayStatsJoin = "LEFT JOIN user.play_stats p ON p.profile = $profile AND p.system_id = g.system_id AND p.path_key = g.path_key";
    private const string ReleaseDate = "NULLIF(COALESCE(o.release_date, mt.release_date), '')";

    /// <summary>
    /// A system's games query in <paramref name="ordering"/>'s order. Descending reverses what the sort names; ties go
    /// by title, A to Z (then by id, so the order is stable); a game without a date the sort needs (never played, no
    /// release date, a creation time never read) comes last either way. A game never played has no play time.
    /// </summary>
    /// <param name="allSystems">
    /// Every system's games (All games), each row starting with its system's id, as the virtual lists' rows do; else
    /// one system's (<c>$system</c>).
    /// </param>
    /// <param name="systemSet">
    /// More than 0: the games of that many systems (a group's card, A5 Grouped systems), <c>$s0</c> on, each row
    /// starting with its system's id as in All games.
    /// </param>
    /// <param name="favourites">Every system's favourites (Favourites, 2026-11-10), each row starting with its system's id.</param>
    internal static string GamesSql(GamesOrdering ordering, bool allSystems = false, int systemSet = 0, bool favourites = false)
    {
        var direction = ordering.Order == SortOrder.Descending ? " DESC" : string.Empty;
        var several = allSystems || favourites || systemSet > 0;
        var select = $"SELECT {(several ? "g.system_id, " : string.Empty)}{GamesColumns}\n{GamesFrom}";
        var where = favourites ? $"WHERE f.added_at IS NOT NULL AND {Visible}"
            : allSystems ? $"WHERE {Visible}"
            : systemSet > 0 ? $"WHERE g.system_id IN ({ParameterList(systemSet)}) AND {Visible}"
            : $"WHERE g.system_id = $system AND {Visible}";
        return ordering.Sort switch
        {
            GameSort.LastPlayed => $"""
                {select}
                {PlayStatsJoin}
                {where}
                ORDER BY p.last_played_at IS NULL, p.last_played_at{direction}, {TitleKey}, g.game_id
                """,
            GameSort.PlayTime => $"""
                {select}
                {PlayStatsJoin}
                {where}
                ORDER BY COALESCE(p.total_seconds, 0){direction}, {TitleKey}, g.game_id
                """,
            GameSort.Added => $"""
                {select}
                {where}
                ORDER BY g.added_ms IS NULL, g.added_ms{direction}, {TitleKey}, g.game_id
                """,
            GameSort.ReleaseDate => $"""
                {select}
                LEFT JOIN metadata mt ON mt.game_id = g.game_id
                {where}
                ORDER BY {ReleaseDate} IS NULL, {ReleaseDate}{direction}, {TitleKey}, g.game_id
                """,
            _ => $"""
                {select}
                {where}
                ORDER BY {TitleKey}{direction}, g.game_id{direction}
                """,
        };
    }

    // Uses the partial index play_stats_recent.
    private const string RecentSql = $"""
        SELECT g.system_id, g.game_id, COALESCE(o.title, g.title), {CoverColumns}, o.template, o.sort_name, g.region, g.remote
        FROM user.play_stats p
        JOIN games g ON g.system_id = p.system_id AND g.path_key = p.path_key
        LEFT JOIN user.game_overrides o ON o.system_id = g.system_id AND o.path_key = g.path_key
        LEFT JOIN user.favourites f ON f.profile = $profile AND f.system_id = g.system_id AND f.path_key = g.path_key
        LEFT JOIN media m ON m.game_id = g.game_id AND m.kind = 'cover'
        LEFT JOIN romm_art a ON a.game_id = g.game_id AND a.kind = 'cover' AND m.game_id IS NULL
        WHERE p.profile = $profile AND p.last_played_at IS NOT NULL AND COALESCE(o.hidden, 0) = 0 AND (g.remote = 0 OR $remote)
        ORDER BY p.last_played_at DESC
        LIMIT $limit
        """;

    public static List<GameRow> GetGames(
        SqliteConnection connection, string systemId, GamesOrdering ordering, string profile, int capacityHint, bool showRemote = false)
    {
        using var command = connection.CreateCommand();
        command.CommandText = GamesSql(ordering);
        command.Parameters.AddWithValue("$system", systemId);
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$remote", showRemote);
        using var reader = command.ExecuteReader();
        var games = new List<GameRow>(capacityHint);
        while (reader.Read())
        {
            games.Add(new GameRow(
                reader.GetInt64(0),
                reader.GetString(1),
                reader.IsDBNull(2) ? null : reader.GetString(2),
                reader.GetBoolean(3),
                Aspect(reader, 4),
                reader.IsDBNull(6) ? 0 : reader.GetInt64(6),
                reader.IsDBNull(7) ? 0 : reader.GetInt64(7),
                NullableString(reader, 8),
                NullableString(reader, 9),
                RegionCodes.Normalise(NullableString(reader, 10)),
                reader.GetBoolean(11)));
        }

        return games;
    }

    private const string GameMediaColumns = "m.game_id, m.kind, m.path, m.width, m.height, m.size_bytes, m.mtime_ms";

    /// <summary>
    /// The media rows <paramref name="where"/> picks from <paramref name="from"/> (<c>MEDIA m</c> in it standing for the
    /// table), then RomM's art for remote games (<c>romm_art</c>) of the kinds a game has no media row of (A5 RomM, "Art
    /// on demand"). Each half reads its table by its keys, so the second costs nothing when there's no RomM art.
    /// </summary>
    private static string MediaRows(string from, string where) => $"""
        SELECT {GameMediaColumns} FROM {from.Replace("MEDIA", "media", StringComparison.Ordinal)} WHERE {where}
        UNION ALL
        SELECT {GameMediaColumns} FROM {from.Replace("MEDIA", "romm_art", StringComparison.Ordinal)} WHERE {where}
          AND NOT EXISTS (SELECT 1 FROM media x WHERE x.game_id = m.game_id AND x.kind = m.kind)
        """;

    /// <summary>Through <c>games_by_system</c>, then each game's <c>media</c> rows by primary key.</summary>
    public static List<GameMediaRow> GetGameMedia(SqliteConnection connection, string systemId, IReadOnlyList<string> kinds)
    {
        using var command = connection.CreateCommand();
        command.CommandText = MediaRows("games g JOIN MEDIA m ON m.game_id = g.game_id",
            $"g.system_id = $system AND m.kind IN ({KindParameters(command, kinds)})");
        command.Parameters.AddWithValue("$system", systemId);
        var rows = new List<GameMediaRow>();
        ReadGameMedia(command, rows);
        return rows;
    }

    /// <summary>Several systems' media (a group's card), through <c>games_by_system</c> as one system's is.</summary>
    public static List<GameMediaRow> GetGameMedia(SqliteConnection connection, IReadOnlyList<string> systemIds, IReadOnlyList<string> kinds)
    {
        using var command = connection.CreateCommand();
        command.CommandText = MediaRows("games g JOIN MEDIA m ON m.game_id = g.game_id",
            $"g.system_id IN ({ParameterList(systemIds.Count)}) AND m.kind IN ({KindParameters(command, kinds)})");
        BindSystems(command, systemIds);
        var rows = new List<GameMediaRow>();
        ReadGameMedia(command, rows);
        return rows;
    }

    /// <summary>Every game's media of these kinds (All games), through <c>media</c>'s kind.</summary>
    public static List<GameMediaRow> GetAllGameMedia(SqliteConnection connection, IReadOnlyList<string> kinds)
    {
        using var command = connection.CreateCommand();
        command.CommandText = MediaRows("MEDIA m", $"m.kind IN ({KindParameters(command, kinds)})");
        var rows = new List<GameMediaRow>();
        ReadGameMedia(command, rows);
        return rows;
    }

    public static List<GameMediaRow> GetGameMedia(SqliteConnection connection, IReadOnlyList<long> gameIds, IReadOnlyList<string> kinds)
    {
        const int Chunk = 500;
        var rows = new List<GameMediaRow>();
        for (var start = 0; start < gameIds.Count; start += Chunk)
        {
            using var command = connection.CreateCommand();
            var ids = new string[Math.Min(Chunk, gameIds.Count - start)];
            for (var i = 0; i < ids.Length; i++)
            {
                ids[i] = "$g" + i.ToString(System.Globalization.CultureInfo.InvariantCulture);
                command.Parameters.AddWithValue(ids[i], gameIds[start + i]);
            }

            command.CommandText = MediaRows("MEDIA m", $"m.game_id IN ({string.Join(", ", ids)}) AND m.kind IN ({KindParameters(command, kinds)})");
            ReadGameMedia(command, rows);
        }

        return rows;
    }

    /// <summary>
    /// Every media row of one game (the game options panel); with <paramref name="rommArt"/>, then RomM's art of the
    /// kinds it has none of, as the grid shows it (its details screen: A5 RomM, "Art on demand").
    /// </summary>
    public static List<GameMediaInfo> GetGameMediaInfo(SqliteConnection connection, long gameId, bool rommArt = false)
    {
        using var command = connection.CreateCommand();
        command.CommandText = rommArt
            ? MediaRows("MEDIA m", "m.game_id = $id") + " ORDER BY 2"
            : $"SELECT {GameMediaColumns} FROM media m WHERE m.game_id = $id ORDER BY m.kind";
        command.Parameters.AddWithValue("$id", gameId);
        var rows = new List<GameMediaInfo>();
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            rows.Add(new GameMediaInfo(
                reader.GetString(1),
                new MediaRef(reader.GetString(2), Aspect(reader, 3),
                    reader.IsDBNull(5) ? 0 : reader.GetInt64(5), reader.IsDBNull(6) ? 0 : reader.GetInt64(6)),
                reader.IsDBNull(3) ? null : reader.GetInt32(3),
                reader.IsDBNull(4) ? null : reader.GetInt32(4)));
        }

        return rows;
    }

    /// <summary>A game's title and metadata, the scraped values and the user's apart.</summary>
    public static GameMetadataEdit? GetMetadataEdit(SqliteConnection connection, GameKey key)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT g.title, o.title, o.sort_name, mt.source, mt.description, mt.release_date, mt.developer, mt.publisher, mt.genre,
                   mt.players, mt.rating, o.description, o.release_date, o.developer, o.publisher, o.genre, o.players, o.rating,
                   mt.age_ratings
            FROM games g
            LEFT JOIN user.game_overrides o ON o.system_id = g.system_id AND o.path_key = g.path_key
            LEFT JOIN metadata mt ON mt.game_id = g.game_id
            WHERE g.system_id = $system AND g.path_key = $key
            """;
        command.Parameters.AddWithValue("$system", key.SystemId);
        command.Parameters.AddWithValue("$key", key.PathKey);
        using var reader = command.ExecuteReader();
        if (!reader.Read())
        {
            return null;
        }

        var scraped = reader.IsDBNull(3) ? null : new GameMetadata(
            NullableString(reader, 4), NullableString(reader, 5), NullableString(reader, 6), NullableString(reader, 7),
            NullableString(reader, 8), NullableString(reader, 9), reader.IsDBNull(10) ? null : reader.GetDouble(10), reader.GetString(3))
        {
            AgeRatings = AgeRatings.Parse(NullableString(reader, 18)),
        };
        var overrides = new MetadataOverride(
            NullableString(reader, 11), NullableString(reader, 12), NullableString(reader, 13), NullableString(reader, 14),
            NullableString(reader, 15), NullableString(reader, 16), reader.IsDBNull(17) ? null : reader.GetDouble(17));
        return new GameMetadataEdit(key, reader.GetString(0), NullableString(reader, 1), NullableString(reader, 2), scraped, overrides);
    }

    /// <summary><c>$s0, $s1, ...</c>: the parameters <see cref="BindSystems"/> binds.</summary>
    private static string ParameterList(int count)
    {
        var names = new string[count];
        for (var i = 0; i < count; i++)
        {
            names[i] = "$s" + i.ToString(System.Globalization.CultureInfo.InvariantCulture);
        }

        return string.Join(", ", names);
    }

    private static void BindSystems(SqliteCommand command, IReadOnlyList<string> systemIds)
    {
        for (var i = 0; i < systemIds.Count; i++)
        {
            command.Parameters.AddWithValue("$s" + i.ToString(System.Globalization.CultureInfo.InvariantCulture), systemIds[i]);
        }
    }

    private static string KindParameters(SqliteCommand command, IReadOnlyList<string> kinds)
    {
        var names = new string[kinds.Count];
        for (var i = 0; i < kinds.Count; i++)
        {
            names[i] = "$k" + i.ToString(System.Globalization.CultureInfo.InvariantCulture);
            command.Parameters.AddWithValue(names[i], kinds[i]);
        }

        return string.Join(", ", names);
    }

    private static void ReadGameMedia(SqliteCommand command, List<GameMediaRow> rows)
    {
        using var reader = command.ExecuteReader();
        while (reader.Read())
        {
            rows.Add(new GameMediaRow(reader.GetInt64(0), reader.GetString(1), new MediaRef(
                reader.GetString(2),
                Aspect(reader, 3),
                reader.IsDBNull(5) ? 0 : reader.GetInt64(5),
                reader.IsDBNull(6) ? 0 : reader.GetInt64(6))));
        }
    }

    /// <summary>Every visible favourite (Favourites), in <paramref name="ordering"/>'s order.</summary>
    public static List<VirtualGameRow> GetFavourites(SqliteConnection connection, GamesOrdering ordering, AppConfig config, bool showRemote = false) =>
        ReadVirtual(connection, GamesSql(ordering, favourites: true), null, config, showRemote);

    public static List<VirtualGameRow> GetRecentlyPlayed(SqliteConnection connection, int limit, AppConfig config, bool showRemote = false) =>
        ReadVirtual(connection, RecentSql, limit, config, showRemote);

    /// <summary>Every visible game of every system (All games), in <paramref name="ordering"/>'s order.</summary>
    public static List<VirtualGameRow> GetAllGames(SqliteConnection connection, GamesOrdering ordering, AppConfig config, bool showRemote = false) =>
        ReadVirtual(connection, GamesSql(ordering, allSystems: true), null, config, showRemote, 4096);

    /// <summary>
    /// Several systems' visible games (a group's card, A5 Grouped systems) in <paramref name="ordering"/>'s order,
    /// merged as All games is: each row with its own system.
    /// </summary>
    public static List<VirtualGameRow> GetGames(
        SqliteConnection connection, IReadOnlyList<string> systemIds, GamesOrdering ordering, AppConfig config, bool showRemote = false) =>
        ReadVirtual(connection, GamesSql(ordering, systemSet: systemIds.Count), null, config, showRemote, 256, systemIds);

    private static List<VirtualGameRow> ReadVirtual(
        SqliteConnection connection, string sql, int? limit, AppConfig config, bool showRemote, int capacityHint = 0, IReadOnlyList<string>? systemIds = null)
    {
        using var command = connection.CreateCommand();
        command.CommandText = sql;
        command.Parameters.AddWithValue("$profile", ProfileOf(config));
        command.Parameters.AddWithValue("$remote", showRemote);
        if (limit is not null)
        {
            command.Parameters.AddWithValue("$limit", limit.Value);
        }

        if (systemIds is not null)
        {
            BindSystems(command, systemIds);
        }

        using var reader = command.ExecuteReader();
        var rows = new List<VirtualGameRow>(capacityHint);
        while (reader.Read())
        {
            // Rows of systems that are now disabled stay until the next full rescan drops them.
            var system = config.FindSystem(reader.GetString(0));
            if (system is null)
            {
                continue;
            }

            rows.Add(new VirtualGameRow(system.Id, new GameRow(
                reader.GetInt64(1),
                reader.GetString(2),
                reader.IsDBNull(3) ? null : reader.GetString(3),
                reader.GetBoolean(4),
                Aspect(reader, 5),
                reader.IsDBNull(7) ? 0 : reader.GetInt64(7),
                reader.IsDBNull(8) ? 0 : reader.GetInt64(8),
                NullableString(reader, 9),
                NullableString(reader, 10),
                RegionCodes.Normalise(NullableString(reader, 11)),
                reader.GetBoolean(12))));
        }

        return rows;
    }

    /// <summary>Width over height from the two columns at <paramref name="widthOrdinal"/>; 0 when either is unknown.</summary>
    private static float Aspect(SqliteDataReader reader, int widthOrdinal)
    {
        if (reader.IsDBNull(widthOrdinal) || reader.IsDBNull(widthOrdinal + 1))
        {
            return 0;
        }

        var height = reader.GetInt32(widthOrdinal + 1);
        return height > 0 ? (float)reader.GetInt32(widthOrdinal) / height : 0;
    }

    // The user's metadata overrides win over scraped values, field by field (M4).
    private const string GameDetailsSql = """
        SELECT g.system_id, g.path_key, d.path, g.rel_path, COALESCE(o.title, g.title), g.region, g.languages,
               g.revision, g.disc, g.tags, g.size_bytes, f.added_at IS NOT NULL, COALESCE(o.hidden, 0), o.title,
               o.emulator, g.game_id,
               COALESCE(mt.source, CASE WHEN COALESCE(o.description, o.release_date, o.developer, o.publisher, o.genre, o.players, o.rating) IS NOT NULL THEN 'user' END),
               COALESCE(o.description, mt.description), COALESCE(o.release_date, mt.release_date),
               COALESCE(o.developer, mt.developer), COALESCE(o.publisher, mt.publisher), COALESCE(o.genre, mt.genre),
               COALESCE(o.players, mt.players), COALESCE(o.rating, mt.rating),
               ss.status, ss.providers, ss.scraped_at, o.template, g.remote, g.romm_id, mt.age_ratings, o.shader,
               COALESCE(o.browser_whole_page, 0), COALESCE(o.browser_cursor, 0)
        FROM games g
        JOIN rom_dirs d ON d.dir_id = g.dir_id
        LEFT JOIN user.game_overrides o ON o.system_id = g.system_id AND o.path_key = g.path_key
        LEFT JOIN user.favourites f ON f.profile = $profile AND f.system_id = g.system_id AND f.path_key = g.path_key
        LEFT JOIN metadata mt ON mt.game_id = g.game_id
        LEFT JOIN scrape_state ss ON ss.game_id = g.game_id
        """;

    public static GameDetails? GetGame(SqliteConnection connection, long gameId, string profile)
    {
        using var command = connection.CreateCommand();
        command.CommandText = GameDetailsSql + " WHERE g.game_id = $id";
        command.Parameters.AddWithValue("$id", gameId);
        command.Parameters.AddWithValue("$profile", profile);
        return ReadGame(command);
    }

    /// <summary>Uses the <c>UNIQUE (system_id, path_key)</c> index.</summary>
    public static GameDetails? GetGame(SqliteConnection connection, GameKey key, string profile)
    {
        using var command = connection.CreateCommand();
        command.CommandText = GameDetailsSql + " WHERE g.system_id = $system AND g.path_key = $key";
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$system", key.SystemId);
        command.Parameters.AddWithValue("$key", key.PathKey);
        return ReadGame(command);
    }

    private static GameDetails? ReadGame(SqliteCommand command)
    {
        using var reader = command.ExecuteReader();
        if (!reader.Read())
        {
            return null;
        }

        var romDir = reader.GetString(2);
        var relPath = reader.GetString(3);
        return new GameDetails(
            new GameKey(reader.GetString(0), reader.GetString(1)),
            reader.GetInt64(15),
            romDir,
            relPath,
            Path.GetFullPath(Path.Combine(romDir, relPath.Replace('/', Path.DirectorySeparatorChar))),
            reader.GetString(4),
            NullableString(reader, 5),
            NullableString(reader, 6),
            NullableString(reader, 7),
            reader.IsDBNull(8) ? null : reader.GetInt32(8),
            NullableString(reader, 9),
            reader.GetInt64(10),
            reader.GetBoolean(11),
            reader.GetInt64(12) != 0,
            NullableString(reader, 13),
            NullableString(reader, 14),
            reader.IsDBNull(16) ? null : new GameMetadata(
                NullableString(reader, 17),
                NullableString(reader, 18),
                NullableString(reader, 19),
                NullableString(reader, 20),
                NullableString(reader, 21),
                NullableString(reader, 22),
                reader.IsDBNull(23) ? null : reader.GetDouble(23),
                reader.GetString(16))
            {
                AgeRatings = AgeRatings.Parse(NullableString(reader, 30)),
            },
            reader.IsDBNull(24) ? null : new ScrapeInfo(
                reader.GetString(24),
                NullableString(reader, 25) is { } providers ? providers.Split(',') : [],
                DateTimeOffset.FromUnixTimeMilliseconds(reader.GetInt64(26))),
            NullableString(reader, 27))
        {
            Remote = reader.GetBoolean(28),
            RommId = reader.IsDBNull(29) ? null : reader.GetInt64(29),
            ShaderOverride = NullableString(reader, 31),
            Browser = new Launching.BrowserGameOptions(reader.GetInt64(32) != 0, reader.GetInt64(33) != 0),
        };
    }

    public static PlayStats? GetPlayStats(SqliteConnection connection, GameKey game, string profile)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT play_count, total_seconds, last_played_at FROM user.play_stats
            WHERE profile = $profile AND system_id = $system AND path_key = $key
            """;
        command.Parameters.AddWithValue("$profile", profile);
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        using var reader = command.ExecuteReader();
        return reader.Read()
            ? new PlayStats(
                reader.GetInt32(0),
                TimeSpan.FromSeconds(reader.GetInt64(1)),
                reader.IsDBNull(2) ? null : DateTimeOffset.FromUnixTimeMilliseconds(reader.GetInt64(2)))
            : null;
    }

    private static string? NullableString(SqliteDataReader reader, int ordinal) =>
        reader.IsDBNull(ordinal) ? null : reader.GetString(ordinal);
}
