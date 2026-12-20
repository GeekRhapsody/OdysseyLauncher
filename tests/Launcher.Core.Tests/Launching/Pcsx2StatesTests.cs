using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>Standalone PCSX2's savestates in a profile's PS2 folder (R6): which files are a game's slots.</summary>
public sealed class Pcsx2StatesTests : IDisposable
{
    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private string Folder => _dir.Combine("ps2");

    private void Write(string name, DateTime? written = null) => _dir.File("ps2/states/" + name, "state", written);

    [Fact]
    public void A_game_s_slots_and_resume_state_are_found_by_its_serial()
    {
        Write("SLUS-20946 (1A2B3C4D).01.p2s");
        Write("SLUS-20946 (1A2B3C4D).10.p2s");
        Write("SLUS-20946 (1A2B3C4D).resume.p2s");
        Write("SLUS-20946 (1A2B3C4D).01.p2s.backup");
        Write("SLUS-20946 (1A2B3C4D).1.p2s");
        Write("SLUS-99999 (0BADF00D).02.p2s");

        var states = SyncedStates.OfPcsx2(Folder, "SLUS_209.46", []);

        Assert.Equal(
            [("state:pcsx2-standalone:1", "states/SLUS-20946 (1A2B3C4D).01.p2s"), ("state:pcsx2-standalone:10", "states/SLUS-20946 (1A2B3C4D).10.p2s"),
             ("state:pcsx2-standalone:auto", "states/SLUS-20946 (1A2B3C4D).resume.p2s")],
            states.Select(s => (s.Slot, s.Paths[0])));
    }

    [Fact]
    public void Without_a_serial_the_states_it_wrote_in_a_session_are_the_game_s()
    {
        Write("SLUS-20946 (1A2B3C4D).03.p2s");
        Write("SLUS-99999 (0BADF00D).03.p2s");

        Assert.Empty(SyncedStates.OfPcsx2(Folder, null, []));
        Assert.Equal(["SLUS-20946 (1A2B3C4D).03.p2s"], SyncedStates.OfPcsx2(Folder, null, ["states/SLUS-20946 (1A2B3C4D)"]).Select(s => s.Name));
    }

    [Fact]
    public void Two_revisions_states_in_a_slot_the_newest_is_the_slot_s()
    {
        Write("SLUS-20946 (1A2B3C4D).02.p2s", new DateTime(2026, 1, 1, 0, 0, 0, DateTimeKind.Utc));
        Write("SLUS-20946 (00C0FFEE).02.p2s", new DateTime(2026, 6, 1, 0, 0, 0, DateTimeKind.Utc));

        Assert.Equal(["SLUS-20946 (00C0FFEE).02.p2s"], SyncedStates.OfPcsx2(Folder, "SLUS-20946", []).Select(s => s.Name));
    }

    [Theory]
    [InlineData("auto", "SLUS-20946 (1A2B3C4D).resume [2026-12-20_13-34-27-262].p2s", "SLUS-20946 (1A2B3C4D).resume.p2s")]
    [InlineData("1", "SLUS-20946 (1A2B3C4D).01 [2026-12-20_13-34-27-245].p2s", "SLUS-20946 (1A2B3C4D).01.p2s")]
    [InlineData("10", "SLUS-20946 (1A2B3C4D).10.p2s", "SLUS-20946 (1A2B3C4D).10.p2s")]
    [InlineData("2", "SLUS-20946 (00C0FFEE).02 [2026-12-20_13-34-27-245].p2s", "SLUS-20946 (00C0FFEE).02.p2s")]
    [InlineData("2", "SLUS-20946 (1A2B3C4D).01 [2026-12-20_13-34-27-245].p2s", null)]
    [InlineData("1", "Game.state1", null)]
    public void A_server_state_is_placed_under_its_own_name(string slot, string serverName, string? name) =>
        Assert.Equal(name, SyncedStates.ForPcsx2Slot(slot, serverName)?.Name);

    [Fact]
    public void A_session_s_states_are_learned_by_their_prefix_and_give_its_serial()
    {
        Write("SLUS-20946 (1A2B3C4D).04.p2s", DateTime.UtcNow);
        Write("SLUS-20946 (1A2B3C4D).resume.p2s", DateTime.UtcNow);
        Write("SLUS-99999 (0BADF00D).02.p2s", DateTime.UtcNow.AddDays(-2));

        var learned = SyncedSaves.Learn("pcsx2", Folder, DateTimeOffset.UtcNow.AddHours(-1));

        Assert.Equal(["states/SLUS-20946 (1A2B3C4D)"], learned);
        Assert.Equal("SLUS-20946", SyncedStates.Pcsx2SerialOfLearned(learned[0]));
        Assert.Null(SyncedStates.Pcsx2SerialOfLearned("PPSSPP_STATE/ULUS10041_1.00"));
    }

    [Theory]
    [InlineData("state:pcsx2-standalone:auto", "Resume")]
    [InlineData("state:pcsx2-standalone:1", "Slot 1")]
    [InlineData("state:pcsx2-standalone:10", "Slot 10")]
    [InlineData("state:auto", "Auto")]
    public void A_state_is_named_as_its_emulator_s_menu_names_it(string slot, string name) => Assert.Equal(name, SyncedStates.MenuName(slot));

    [Fact]
    public void A_record_of_a_PCSX2_state_is_PCSX2_s_and_not_RetroArch_s()
    {
        Assert.Equal("states/SLUS-20946 (1A2B3C4D).resume.p2s", SyncedStates.ForRecord("pcsx2", Folder, "Game.iso", "state:pcsx2-standalone:auto", "SLUS-20946 (1A2B3C4D).resume.p2s")?.Paths[0]);
        Assert.Null(SyncedStates.ForRecord("retroarch", Folder, "Game.iso", "state:pcsx2-standalone:auto", "SLUS-20946 (1A2B3C4D).resume.p2s"));
        Assert.Null(SyncedStates.ForRecord("pcsx2", Folder, "Game.iso", "state:0", "Game.state"));
    }
}
