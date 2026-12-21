using Launcher.Core.Romm;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// R2's one rule (A5 RomM, "Save sync"): every way a save can go, by MD5s against the last sync. "A" is what both
/// sides had at the last sync, "H" a change here, "S" a change on the server.
/// </summary>
public class SaveDecisionTests
{
    private static readonly SyncRecord Synced = new("A", "A");

    [Theory]
    // Never synced.
    [InlineData(null, null, false, SaveAction.Nothing)]      // neither side has one
    [InlineData("H", null, false, SaveAction.Upload)]        // only here
    [InlineData(null, "S", false, SaveAction.Download)]      // only there
    [InlineData("A", "A", false, SaveAction.Same)]           // the same on both sides
    [InlineData("H", "S", false, SaveAction.Conflict)]       // both have one, different
    // Synced before.
    [InlineData("A", "A", true, SaveAction.Same)]            // unchanged: only the record (Same keeps it as it is)
    [InlineData("H", "A", true, SaveAction.Upload)]          // changed here
    [InlineData("A", "S", true, SaveAction.Download)]        // changed on the server
    [InlineData("H", "S", true, SaveAction.Conflict)]        // changed on both sides
    [InlineData("X", "X", true, SaveAction.Same)]            // changed on both sides to the same bytes
    [InlineData(null, "A", true, SaveAction.Missing)]        // gone from here, the server's unchanged: a launch may bring it back (R10)
    [InlineData(null, "S", true, SaveAction.Download)]       // deleted here, changed on the server: it comes back
    [InlineData("A", null, true, SaveAction.Nothing)]        // deleted on the server, unchanged here: not sent back
    [InlineData("H", null, true, SaveAction.Upload)]         // deleted on the server, changed here: sent
    [InlineData(null, null, true, SaveAction.Nothing)]       // deleted on both sides
    public void Each_way_a_save_can_go(string? here, string? server, bool synced, SaveAction expected) =>
        Assert.Equal(expected, SaveDecision.Decide(here, server, synced ? Synced : null));

    [Fact]
    public void A_save_never_here_and_unchanged_on_the_server_is_missing()
    {
        Assert.Equal(SaveAction.Missing, SaveDecision.Decide(null, "A", new SyncRecord(null, "A")));
        Assert.Equal(SaveAction.Download, SaveDecision.Decide(null, "S", new SyncRecord(null, "A")));
    }
}
