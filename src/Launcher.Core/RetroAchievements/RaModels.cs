using System.Text.Json.Serialization;

namespace Launcher.Core.RetroAchievements;

/// <summary>A game with achievements, from RetroAchievements' list of a console's.</summary>
/// <param name="Hashes">Its ROMs' hashes (<see cref="RaHasher"/>), in lower case.</param>
public sealed record RaGame(int Id, string Title, int Achievements, IReadOnlyList<string> Hashes);

/// <param name="Id">The account's permanent id (a ULID): its name can change.</param>
public sealed record RaUser(string Name, string? Id);

/// <summary>An account signed in with its password: the token emulators play with. The password is never kept.</summary>
public sealed record RaSignedIn(RaUser User, string Token)
{
    public override string ToString() => $"RaSignedIn ({User.Name}, token redacted)";
}

/// <summary>One achievement, and when the player earned it.</summary>
/// <param name="Badge">Its picture's name.</param>
/// <param name="Type"><c>progression</c>, <c>win_condition</c>, <c>missable</c> or null.</param>
/// <param name="Order">Its place in the set.</param>
/// <param name="Players">How many players have earned it.</param>
/// <param name="Earned">Null: not yet.</param>
/// <param name="EarnedHardcore">Null: not in hardcore mode.</param>
public sealed record RaAchievement(
    int Id, string Title, string Description, int Points, string Badge, string? Type, int Order, int Players, DateTimeOffset? Earned, DateTimeOffset? EarnedHardcore);

/// <summary>A game's achievements with one player's progress in them.</summary>
/// <param name="Players">How many players have earned any of them.</param>
/// <param name="Award"><c>mastered</c>, <c>completed</c>, <c>beaten-hardcore</c>, <c>beaten-softcore</c> or null.</param>
public sealed record RaProgress(int GameId, string Title, int Players, string? Award, IReadOnlyList<RaAchievement> Achievements)
{
    [JsonIgnore]
    public int Earned => Achievements.Count(a => a.Earned is not null);

    [JsonIgnore]
    public int EarnedHardcore => Achievements.Count(a => a.EarnedHardcore is not null);

    [JsonIgnore]
    public int Points => Achievements.Sum(a => a.Points);

    [JsonIgnore]
    public int EarnedPoints => Achievements.Sum(a => a.Earned is null ? 0 : a.Points);
}

/// <summary>How a game was matched to RetroAchievements'.</summary>
public enum RaMatchMethod
{
    /// <summary>The user chose it.</summary>
    Manual,

    /// <summary>By its ROM's hash: playing this file earns achievements.</summary>
    Hash,

    /// <summary>The RomM server matched it.</summary>
    Romm,

    /// <summary>By its title, for a ROM the launcher can't hash: this version of the game may not be a supported one.</summary>
    Title,
}

public sealed record RaMatch(int GameId, RaMatchMethod Method);

public enum RaStatus
{
    /// <summary>RetroAchievements has no console for the game's system.</summary>
    NotSupported,

    /// <summary>The launcher has no web API key.</summary>
    NoKey,

    /// <summary>The profile has no RetroAchievements account.</summary>
    NoAccount,

    /// <summary>The ROM's hash isn't one of the console's: this version of the game isn't supported.</summary>
    UnknownVersion,

    /// <summary>The ROM can't be hashed, and no game with achievements has its title.</summary>
    NotFound,

    /// <summary>There's <see cref="RaView.Progress"/> to show.</summary>
    Ready,

    /// <summary>Nothing to show: <see cref="RaView.Problem"/> says why.</summary>
    Failed,
}

/// <summary>What a game's RetroAchievements tab shows.</summary>
/// <param name="Fetched">When <paramref name="Progress"/> was fetched.</param>
/// <param name="Updating">The progress is an earlier visit's, and a newer one is on its way.</param>
/// <param name="Problem">Why there's no newer progress, for the user.</param>
public sealed record RaView(RaStatus Status, RaMatch? Match = null, RaProgress? Progress = null, DateTimeOffset? Fetched = null, bool Updating = false, string? Problem = null);

/// <summary>A console's games, as kept in the cache.</summary>
internal sealed record RaListFile(DateTimeOffset Fetched, IReadOnlyList<RaGame> Games);

/// <summary>A player's progress in a game, as kept in the cache.</summary>
internal sealed record RaProgressFile(DateTimeOffset Fetched, RaProgress Progress);

[JsonSerializable(typeof(RaListFile))]
[JsonSerializable(typeof(RaProgressFile))]
internal sealed partial class RaJsonContext : JsonSerializerContext;
