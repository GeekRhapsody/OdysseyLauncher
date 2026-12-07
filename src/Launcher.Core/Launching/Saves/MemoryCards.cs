using Launcher.Core.Config;
using Launcher.Core.Library;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Launching.Saves;

/// <summary>The cards a launch puts in the emulator's slots: the shared folder cards, or the game's file card (<paramref name="FileName"/>).</summary>
public sealed record MemoryCardChoice(MemoryCardMode Mode, string? FileName);

/// <summary>
/// The memory cards a PS2 game uses with profiles (A5 Profiles, "PS2 memory cards"): its system's <c>memory_card</c>,
/// unless it has a choice of its own (userdata.db's <c>game_overrides</c>). A game's file card is named after its file.
/// </summary>
public sealed class MemoryCards(LibraryService library)
{
    /// <summary>The game's own choice, or null for its system's.</summary>
    public Task<MemoryCardMode?> GetAsync(GameKey game, CancellationToken cancellationToken) =>
        library.ReadAsync(c => Read(c, game), cancellationToken);

    /// <summary>The game's own choice; null goes back to its system's.</summary>
    public Task SetAsync(GameKey game, MemoryCardMode? mode, CancellationToken cancellationToken) =>
        library.WriteAsync(c => Write(c, game, mode), cancellationToken);

    /// <summary>The cards for a launch of <paramref name="game"/>.</summary>
    public async Task<MemoryCardChoice> ChooseAsync(GameDetails game, MemoryCardMode systemMode, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(game);
        var mode = await GetAsync(game.Key, cancellationToken).ConfigureAwait(false) ?? systemMode;
        return new MemoryCardChoice(mode, mode == MemoryCardMode.File ? FileName(game.RomPath) : null);
    }

    /// <summary>
    /// A game's file card: its file's name with PCSX2's extension for a PS2 card (<c>Bloody Roar 4 (Europe).chd</c>'s is
    /// <c>Bloody Roar 4 (Europe).ps2</c>), without a disc tag, as a game's saves carry on from one disc to the next.
    /// </summary>
    public static string FileName(string romPath) => Scanning.TitleParser.WithoutDisc(Path.GetFileNameWithoutExtension(romPath)) + ".ps2";

    private static MemoryCardMode? Read(SqliteConnection connection, GameKey game)
    {
        using var command = connection.CreateCommand();
        command.CommandText = "SELECT memory_card FROM user.game_overrides WHERE system_id = $system AND path_key = $key";
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        return command.ExecuteScalar() switch
        {
            "file" => MemoryCardMode.File,
            "folder" => MemoryCardMode.Folder,
            _ => null,
        };
    }

    private static bool Write(SqliteConnection connection, GameKey game, MemoryCardMode? mode)
    {
        using var command = connection.CreateCommand();
        command.CommandText = """
            INSERT INTO user.game_overrides (system_id, path_key, memory_card) VALUES ($system, $key, $mode)
            ON CONFLICT (system_id, path_key) DO UPDATE SET memory_card = excluded.memory_card
            """;
        command.Parameters.AddWithValue("$system", game.SystemId);
        command.Parameters.AddWithValue("$key", game.PathKey);
        command.Parameters.AddWithValue("$mode", mode switch
        {
            MemoryCardMode.File => "file",
            MemoryCardMode.Folder => "folder",
            _ => DBNull.Value,
        });
        command.ExecuteNonQuery();
        return true;
    }
}
