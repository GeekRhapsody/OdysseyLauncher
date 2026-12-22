namespace Launcher.Core.Launching.Saves;

/// <summary>
/// What a Vita game's save needs to be found in a profile's folder (R11): its save folder's name
/// (<see cref="TitleId.ReadVitaSave"/>, another title's id for some games), when it's known, and Vita3K's user
/// (<see cref="ProfileSaves.Vita3KUser"/>).
/// </summary>
public sealed record VitaGame(string? SaveId, string User);

// Vita3K (A5 RomM, "Save sync", vita3k), in the shape RomM's sigil converts and Batocera sends (docs/romm-api.md, "Wii U
// and Vita"): a game's save folder in the profile's memory card, ux0/user/<user>/savedata/<save id>, as one zip of
// "<save id>/...", so each computer's own user takes it. Its trophies, kept apart, aren't synced (the owner's choice).
public static partial class SyncedSaves
{
    /// <summary>The game's save, whether it's here or not; none without its save folder's name.</summary>
    private static List<SyncedSave> Vita(VitaGame? game) => game?.SaveId is not { } id ? [] :
    [
        new SyncedSave(Autosave, id + ".zip", [], Zipped: true) { Parts = [new SavePart(id, $"ux0/user/{game.User}/savedata/{id}")] },
    ];
}
