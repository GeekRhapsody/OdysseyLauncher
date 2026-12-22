using Launcher.Core.Launching.Saves;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// R4: RomM's channels, snapshots and states as the client reads and sends them, on answers recorded from the owner's
/// RomM 5.5.2 (docs/romm-api.md, "Savestates"); RetroArch's state files as RomM's slots; and the file a ROM's channels key to.
/// </summary>
public sealed class RommStateClientTests
{
    private const string Token = "rmm_cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000cccc0000";
    private static readonly Uri Server = new("http://romm.test:8080/");

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private static (RommClient Client, FakeHttpHandler Handler) Create()
    {
        var handler = new FakeHttpHandler();
        var http = new ScraperHttp(new HttpClient(handler), TimeProvider.System, (_, _) => Task.CompletedTask, new RetryPolicy(1, TimeSpan.Zero, TimeSpan.Zero), new ListLog());
        var gate = new ProviderGate(RommClient.Provider, 2, null, null, TimeProvider.System, (_, _) => Task.CompletedTask);
        return (new RommClient(Server, Token, http, gate), handler);
    }

    private static string Fixture(string name) => RommClientTests.Fixture(Path.Combine("states", name));

    [Fact]
    public async Task The_web_player_s_channel_has_its_state_in_its_core_s_bank()
    {
        var (client, handler) = Create();
        handler.On("GET", u => u.AbsolutePath == "/api/channels", _ => FakeHttpHandler.Json(Fixture("channels-web-player.json")));

        var channel = Assert.Single(await client.GetChannelsAsync(10252, "device-1", Ct));

        Assert.Equal((RommChannel.DefaultLabel, true, 25), (channel.Label, channel.IsOwn, channel.CurrentSnapshotId));
        var state = channel.Current!.States!["fceumm"]["0"];
        Assert.Equal((17, "0abf8c648d0a34be28d5509f0f1569ab", 22000L), (state.Id, state.ContentHash, state.FileSizeBytes));
        Assert.Equal(25, state.Screenshot!.Id);
        Assert.Contains("rom_file_id=10252", Assert.Single(handler.Requests).Uri.Query, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_push_sends_its_core_s_whole_bank_and_the_files_RomM_lacks_and_no_save()
    {
        var (client, handler) = Create();
        handler.On("POST", u => u.AbsolutePath == "/api/snapshots", _ => FakeHttpHandler.Json(Fixture("push.json"), System.Net.HttpStatusCode.Created));
        var push = new RommSnapshotPush(100605, null, null, "retroarch", "gambatte",
            new Dictionary<string, string> { ["0"] = "e7fc2c78c59544067d8db88c078957be", ["auto"] = "dfa534c64ad1aed0bc28daf33a942b58" },
            [new RommStateFile("0", "Amida (Japan).state", [1, 2, 3], [9], "Amida (Japan).state.png")], "device-1");

        var result = await client.PushSnapshotAsync(push, Ct);

        Assert.Equal(26, result.Snapshot!.Id);
        Assert.Equal(19, result.Snapshot.States!["gambatte"]["auto"].Id);
        var body = System.Text.Encoding.Latin1.GetString(Assert.Single(handler.Requests).BodyBytes!);
        Assert.Contains("\"expected_current_id\":null", body, StringComparison.Ordinal);
        Assert.Contains("\"label\":\"default\"", body, StringComparison.Ordinal);
        Assert.Contains("\"states\":{\"gambatte\":{\"0\":\"e7fc2c78c59544067d8db88c078957be\",\"auto\":\"dfa534c64ad1aed0bc28daf33a942b58\"}}", body, StringComparison.Ordinal);
        Assert.DoesNotContain("\"save\"", body, StringComparison.Ordinal);
        Assert.Contains("state:gambatte:0", body, StringComparison.Ordinal);
        Assert.Contains("state:gambatte:0:screenshot", body, StringComparison.Ordinal);
        Assert.Contains("Amida (Japan).state.png", body, StringComparison.Ordinal);
        Assert.DoesNotContain("state:gambatte:auto", body, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_stale_push_answers_the_channel_s_current()
    {
        var (client, handler) = Create();
        handler.On("POST", u => u.AbsolutePath == "/api/snapshots", _ => FakeHttpHandler.Json(Fixture("push-stale.json"), System.Net.HttpStatusCode.Conflict));
        var push = new RommSnapshotPush(100605, "01a27563-60f4-7728-b94f-c6ae5f39d0e4", 26, "retroarch", "gambatte", new Dictionary<string, string>(), [], "device-1");

        var result = await client.PushSnapshotAsync(push, Ct);

        Assert.Null(result.Snapshot);
        Assert.Equal(27, result.Current!.Id);
        Assert.Equal(20, result.Current.States!["gambatte"]["0"].Id);
    }

    [Fact]
    public async Task A_save_upload_s_snapshot_keeps_the_states_bank()
    {
        var (client, handler) = Create();
        handler.On("GET", u => u.AbsolutePath == "/api/channels", _ => FakeHttpHandler.Json(Fixture("channels-after-save.json")));

        var channel = Assert.Single(await client.GetChannelsAsync(100605, "device-1", Ct));

        Assert.Equal(29, channel.CurrentSnapshotId);
        Assert.Equal(["0", "auto"], channel.Current!.States!["gambatte"].Keys.Order(StringComparer.Ordinal));
    }

    [Theory]
    [InlineData("F-Zero (USA).state", "state:0")]
    [InlineData("F-Zero (USA).state7", "state:7")]
    [InlineData("F-Zero (USA).state.auto", "state:auto")]
    public void RetroArch_s_state_files_are_RomM_s_slots(string name, string slot)
    {
        using var dir = new TempDir();
        dir.File($"saves/{name}", "x");
        foreach (var other in (string[])["F-Zero (USA).state.png", "F-Zero (USA).state07", "F-Zero (USA).srm", "Other.state"])
        {
            dir.File($"saves/{other}", "x");
        }

        var state = Assert.Single(SyncedStates.Of(dir.Combine("saves"), "C:/roms/F-Zero (USA).sfc"));

        Assert.Equal((slot, name), (state.Slot, state.Name));
        Assert.Equal(name, SyncedStates.ForSlot("C:/roms/F-Zero (USA).sfc", SyncedStates.RommSlotOf(state))!.Name);
    }

    [Fact]
    public void A_slot_RetroArch_has_no_file_for_isn_t_a_state()
    {
        Assert.Null(SyncedStates.ForSlot("F-Zero (USA).sfc", "quick"));
        Assert.Null(SyncedStates.ForSlot("F-Zero (USA).sfc", "1000"));
    }

    [Fact]
    public void Standalone_PPSSPP_s_slot_files_are_RomM_s_slots_in_a_bank_of_their_own()
    {
        using var dir = new TempDir();
        foreach (var name in (string[])["ULUS10041_1.00_0.ppst", "ULUS10041_1.00_0.jpg", "ULUS10041_1.00_4.ppst", "ULUS10041_1.00_0.undo.ppst",
            "ULUS10041_1.00_0.undo.jpg", "load_undo.ppst", "ULUS10041_1.00_1.ppst.tmp", "ULUS10041_1.00_0.name.txt", "ULES00001_1.00_0.ppst"])
        {
            dir.File($"psp/PPSSPP_STATE/{name}", "x");
        }

        var states = SyncedStates.OfPpsspp(dir.Combine("psp"), "C:/roms/Lumines [ULUS10041].cso", []);

        Assert.Equal(
            [("state:ppsspp-standalone:0", "ULUS10041_1.00_0.ppst", "PPSSPP_STATE/ULUS10041_1.00_0.ppst"), ("state:ppsspp-standalone:4", "ULUS10041_1.00_4.ppst", "PPSSPP_STATE/ULUS10041_1.00_4.ppst")],
            states.Select(s => (s.Slot, s.Name, s.Paths[0])));
        Assert.Equal(["0", "4"], states.Select(SyncedStates.RommSlotOf));
        Assert.Equal("ULUS10041_1.00_0.jpg", Path.GetFileName(SyncedStates.Thumbnail(dir.Combine("psp"), states[0])));
    }

    [Fact]
    public void A_game_whose_id_isn_t_read_has_the_PPSSPP_states_it_wrote_in_a_session()
    {
        using var dir = new TempDir();
        dir.File("psp/PPSSPP_STATE/ULUS10041_1.00_0.ppst", "x", DateTime.UtcNow);
        dir.File("psp/PPSSPP_STATE/ULES00001_1.00_0.ppst", "x", DateTime.UtcNow.AddDays(-1));

        var learned = SyncedSaves.Learn(ProfileSaves.Ppsspp, dir.Combine("psp"), DateTimeOffset.UtcNow.AddHours(-1));

        Assert.Empty(SyncedStates.OfPpsspp(dir.Combine("psp"), "C:/roms/Lumines.cso", []));
        Assert.Equal(["PPSSPP_STATE/ULUS10041_1.00"], learned);
        Assert.Equal("ULUS10041_1.00_0.ppst", Assert.Single(SyncedStates.OfPpsspp(dir.Combine("psp"), "C:/roms/Lumines.cso", learned)).Name);
    }

    [Theory]
    [InlineData("0", "ULUS10041_1.00_0 [2026-12-16_16-37-36-616].ppst", "ULUS10041_1.00_0.ppst")]
    [InlineData("12", "ULUS10041_1.01_12.ppst", "ULUS10041_1.01_12.ppst")]
    [InlineData("1", "ULUS10041_1.00_0.ppst", null)]
    [InlineData("0", "Elsewhere [2026-12-16_16-37-36-616].state", null)]
    [InlineData("0", "ULUS10041_1.00_0.undo.ppst", null)]
    [InlineData("0", "../ULUS10041_1.00_0.ppst", null)]
    public void A_server_PPSSPP_state_keeps_its_name_when_it_s_a_slot_file_of_its_slot(string slot, string serverName, string? name)
    {
        var state = SyncedStates.ForPpssppSlot("C:/saves/ana/psp", slot, serverName);

        Assert.Equal(name, state?.Name);
        Assert.Equal(name is null ? null : "PPSSPP_STATE/" + name, state?.Paths[0]);
    }

    [Theory]
    [InlineData("state:auto", "Auto")]
    [InlineData("state:0", "Slot 0")]
    [InlineData("state:12", "Slot 12")]
    [InlineData("state:ppsspp-standalone:0", "Slot 1")]
    [InlineData("state:ppsspp-standalone:4", "Slot 5")]
    public void A_state_is_named_as_its_emulator_s_menu_names_its_slot(string slot, string name)
    {
        Assert.Equal(name, SyncedStates.MenuName(slot));
    }

    [Fact]
    public void A_record_is_a_state_of_its_own_emulator_s_only()
    {
        const string Folder = "C:/saves/ana/psp";
        const string Rom = "C:/roms/Lumines [ULUS10041].cso";

        Assert.Equal("Lumines [ULUS10041].state3", SyncedStates.ForRecord(ProfileSaves.RetroArch, Folder, Rom, "state:3", "Lumines [ULUS10041].state3")?.Name);
        Assert.Equal("ULUS10041_1.00_3.ppst", SyncedStates.ForRecord(ProfileSaves.Ppsspp, Folder, Rom, "state:ppsspp-standalone:3", "ULUS10041_1.00_3.ppst")?.Name);
        Assert.Null(SyncedStates.ForRecord(ProfileSaves.RetroArch, Folder, Rom, "state:ppsspp-standalone:3", "ULUS10041_1.00_3.ppst"));
        Assert.Null(SyncedStates.ForRecord(ProfileSaves.Ppsspp, Folder, Rom, "state:3", "Lumines [ULUS10041].state3"));
        Assert.Null(SyncedStates.ForRecord(ProfileSaves.Ppsspp, Folder, Rom, "autosave", "ULUS10041.zip"));
    }

    [Fact]
    public void Another_system_s_PPSSPP_states_are_in_its_folder_s_PSP_folder()
    {
        var state = SyncedStates.ForPpssppSlot("C:/saves/ana/pspminis", "0", "ULUS10041_1.00_0.ppst")!;

        Assert.Equal("PSP/PPSSPP_STATE/ULUS10041_1.00_0.ppst", state.Paths[0]);
    }

    [Fact]
    public void A_rom_s_channels_key_to_its_loader_else_its_first_game_file_by_name()
    {
        RommFile File(int id, string name, string? category = "game", bool missing = false) => new() { Id = id, FileName = name, Category = category, MissingFromFs = missing };

        Assert.Equal(3, RommService.SyncFile([File(1, "Game (Track 1).bin"), File(2, "Game (Track 2).bin"), File(3, "Game.cue")])!.Id);
        Assert.Equal(5, RommService.SyncFile([File(4, "b.zip"), File(5, "A.zip"), File(6, "0 manual.pdf", "manual"), File(7, "0.zip", missing: true)])!.Id);
        Assert.Equal(8, RommService.SyncFile([File(8, "Game.zip", category: null)])!.Id);
        Assert.Null(RommService.SyncFile([File(9, "Update.zip", "update")]));
    }
}
