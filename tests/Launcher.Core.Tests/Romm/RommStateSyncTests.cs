using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// R4: a RetroArch game's savestates synced with RomM (ROADMAP.md R4; docs/romm-api.md, "Savestates"), in the game's
/// default channel beside its save, between two computers (two data folders) with Ana linked to her RomM user, against
/// RomM's channels and snapshots as recorded, in memory. Every way a state can go, a state from another core left, and
/// nothing replaced on either side without a kept copy.
/// </summary>
public sealed class RommStateSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000";
    private const int Ana = 7;
    private const int FZero = 1;
    private const int FZeroFile = 101;
    private const string Core = "snes9x";

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _saves;
    private readonly FakeRommStates _server;
    private Computer _a = null!;
    private Computer _b = null!;

    public RommStateSyncTests()
    {
        _saves = new FakeRommSaves(_handler);
        _saves.UserOf[AnaToken] = Ana;
        _server = new FakeRommStates(_handler, _saves);
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _a = await Computer.OpenAsync(_dir.Combine("a"), _handler);
        _b = await Computer.OpenAsync(_dir.Combine("b"), _handler);
    }

    public ValueTask DisposeAsync()
    {
        _a.Dispose();
        _b.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private static byte[] Bytes(byte value) => [.. "RASTATE\u0001MEM "u8, .. Enumerable.Repeat(value, 64)];

    /// <summary>A state as FCEUmm signs it: another core's than the game's.</summary>
    private static byte[] OtherCores(byte value) => [.. "RASTATE\u0001MEM \0\0\0\0FCS"u8, .. Enumerable.Repeat(value, 64)];

    private byte[]? OnServer(string slot, string core = Core) => _server.Current(Ana, FZeroFile, core, slot)?.Bytes;

    [Fact]
    public async Task Every_slot_and_the_auto_state_go_up_after_the_game_in_one_push()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        _a.WriteState("F-Zero (USA).state3", Bytes(3));
        _a.WriteState("F-Zero (USA).state.auto", Bytes(9));
        _a.WriteState("F-Zero (USA).state.png", [1, 2, 3]);

        var report = await _a.AfterGameAsync();

        Assert.Equal((3, 0), (report.Uploaded, report.Downloaded));
        Assert.Equal(1, _server.Pushes);
        Assert.Equal(["0", "3", "auto"], _server.Slots(Ana, FZeroFile, Core));
        Assert.Equal(Bytes(9), OnServer("auto"));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", Bytes(1)));
    }

    [Fact]
    public async Task A_state_from_another_computer_comes_before_the_launch_under_RetroArch_s_names()
    {
        _a.WriteState("F-Zero (USA).state.auto", Bytes(9));
        _a.WriteState("F-Zero (USA).state2", Bytes(2));
        _a.WriteState("F-Zero (USA).state2.png", [1, 2, 3]);
        await _a.AfterGameAsync();

        var report = await _b.BeforeLaunchAsync();

        Assert.Equal(2, report.Downloaded);
        Assert.Equal(Bytes(9), _b.ReadState("F-Zero (USA).state.auto"));
        Assert.Equal(Bytes(2), _b.ReadState("F-Zero (USA).state2"));
        Assert.Equal([1, 2, 3], _b.ReadState("F-Zero (USA).state2.png"));
    }

    [Fact]
    public async Task RomM_s_web_player_s_state_with_the_same_core_comes_and_another_core_s_is_left()
    {
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(4)));
        _server.PushFromElsewhere(Ana, FZeroFile, "bsnes", ("1", Bytes(5)));

        await _a.BeforeLaunchAsync();
        _a.WriteState("F-Zero (USA).state", Bytes(6));
        await _a.AfterGameAsync();

        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state1")));
        Assert.Equal(Bytes(5), OnServer("1", "bsnes"));
        Assert.Equal(Bytes(6), OnServer("0"));
    }

    [Fact]
    public async Task A_push_keeps_the_server_s_other_slots_of_its_core()
    {
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("5", Bytes(5)));
        _a.WriteState("F-Zero (USA).state", Bytes(1));

        await _a.AfterGameAsync();

        Assert.Equal(["0", "5"], _server.Slots(Ana, FZeroFile, Core));
        Assert.Equal(Bytes(5), _a.ReadState("F-Zero (USA).state5"));
    }

    [Fact]
    public async Task A_state_changed_on_both_sides_is_asked_about_and_the_server_s_kept_or_used()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        await _a.AfterGameAsync();
        await _b.BeforeLaunchAsync();
        _b.WriteState("F-Zero (USA).state", Bytes(2));
        await _b.AfterGameAsync();
        _a.WriteState("F-Zero (USA).state", Bytes(3));
        File.SetLastWriteTimeUtc(_a.StatePath("F-Zero (USA).state"), new DateTime(2026, 12, 19, 14, 32, 5, DateTimeKind.Utc));

        var pulled = await _a.BeforeLaunchAsync();
        var conflict = Assert.Single(pulled.Conflicts);
        await _a.Sync.ResolveAsync(await _a.GameAsync(), _a.Ana, SaveSide.Server, Ct);

        Assert.Equal("F-Zero (USA).state", conflict.Name);
        Assert.Equal(new DateTimeOffset(2026, 12, 19, 14, 32, 5, TimeSpan.Zero), conflict.ChangedHere);
        Assert.Equal(new DateTimeOffset(2026, 12, 14, 16, 1, 0, TimeSpan.Zero), conflict.ChangedOnServer);
        Assert.Equal(Bytes(2), _a.ReadState("F-Zero (USA).state"));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", Bytes(3)));
    }

    [Fact]
    public async Task This_computer_s_state_chosen_in_a_conflict_replaces_the_server_s_kept_here_first()
    {
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(4)));
        _a.WriteState("F-Zero (USA).state", Bytes(1));

        var pulled = await _a.BeforeLaunchAsync();
        await _a.Sync.ResolveAsync(await _a.GameAsync(), _a.Ana, SaveSide.Here, Ct);

        Assert.Single(pulled.Conflicts);
        Assert.Equal(Bytes(1), OnServer("0"));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", Bytes(4)));
    }

    [Fact]
    public async Task A_state_deleted_here_isn_t_brought_back_until_it_changes_there()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        await _a.AfterGameAsync();
        File.Delete(_a.StatePath("F-Zero (USA).state"));

        await _a.BeforeLaunchAsync();
        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state")));

        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(7)));
        await _a.BeforeLaunchAsync();
        Assert.Equal(Bytes(7), _a.ReadState("F-Zero (USA).state"));
    }

    [Fact]
    public async Task Another_emulator_s_state_in_the_core_s_bank_is_left_there_both_ways()
    {
        _server.PushFromElsewhere(Ana, FZeroFile, Core, "ULUS10041_1.00_0.ppst", ("0", Bytes(7)));

        await _a.BeforeLaunchAsync();
        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state")));
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        _a.WriteState("F-Zero (USA).state2", Bytes(2));
        await _a.AfterGameAsync();

        Assert.Equal(Bytes(7), OnServer("0"));
        Assert.Equal(Bytes(2), OnServer("2"));
        Assert.Equal(Bytes(1), _a.ReadState("F-Zero (USA).state"));
    }

    [Fact]
    public async Task A_state_another_core_left_here_isn_t_sent_as_the_game_s_core_s()
    {
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(4)));
        _a.WriteState("F-Zero (USA).state", OtherCores(1));
        _a.WriteState("F-Zero (USA).state2", OtherCores(2));
        _a.WriteState("F-Zero (USA).state3", Bytes(3));

        var report = await _a.AfterGameAsync();
        var status = await _a.Sync.StatusAsync(await _a.GameAsync(), _a.Ana, Ct);

        Assert.Equal((1, 0), (report.Uploaded, report.Downloaded));
        Assert.Equal(["0", "3"], _server.Slots(Ana, FZeroFile, Core));
        Assert.Equal(Bytes(4), OnServer("0"));
        Assert.Equal(OtherCores(1), _a.ReadState("F-Zero (USA).state"));
        Assert.Equal(SaveSyncState.NotSynced, status.Saves.Single(s => s.Slot == "state:2").State);
    }

    [Fact]
    public async Task Before_a_launch_the_server_s_state_takes_the_place_of_another_core_s_kept_first()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(4));
        await _a.AfterGameAsync();
        _a.WriteState("F-Zero (USA).state", OtherCores(1));

        var report = await _a.BeforeLaunchAsync();

        Assert.Empty(report.Conflicts);
        Assert.Equal(Bytes(4), _a.ReadState("F-Zero (USA).state"));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", OtherCores(1)));
    }

    [Fact]
    public async Task Another_core_s_state_in_the_core_s_bank_isn_t_used_here_and_is_downloaded_once()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(4));
        await _a.AfterGameAsync();
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", OtherCores(1)));

        var first = await _a.BeforeLaunchAsync();
        var second = await _a.BeforeLaunchAsync();

        Assert.Equal((0, 0), (first.Downloaded, second.Downloaded));
        Assert.Single(first.Notes);
        Assert.Empty(second.Notes);
        Assert.Equal(Bytes(4), _a.ReadState("F-Zero (USA).state"));
        Assert.Single(_handler.Requests, r => r.Uri.AbsolutePath.StartsWith("/api/states/", StringComparison.Ordinal));
    }

    /// <summary>Batocera calls these cores otherwise, and reads only the bank of its own name; ours and the web player's read ours.</summary>
    [Theory]
    [InlineData("mednafen_psx_hw", "mednafen_psx")]
    [InlineData("mednafen_saturn", "mednafen_saturn_hw")]
    public async Task A_core_Batocera_names_otherwise_shares_its_states_both_ways(string ours, string batoceras)
    {
        _a.UseCore(ours);
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        _a.WriteState("F-Zero (USA).state2", Bytes(2));
        await _a.AfterGameAsync();
        Assert.Equal([Bytes(1), Bytes(2)], [OnServer("0", batoceras)!, OnServer("2", batoceras)!]);
        Assert.Equal([Bytes(1), Bytes(2)], [OnServer("0", ours)!, OnServer("2", ours)!]);

        _server.PushFromElsewhere(Ana, FZeroFile, batoceras, ("0", Bytes(3)));
        var pull = await _a.BeforeLaunchAsync();
        Assert.Equal((1, 0), (pull.Downloaded, pull.Conflicts.Count));
        Assert.Equal(Bytes(3), _a.ReadState("F-Zero (USA).state"));

        _a.WriteState("F-Zero (USA).state2", Bytes(4));
        await _a.AfterGameAsync();
        Assert.Equal([Bytes(3), Bytes(4)], [OnServer("0", batoceras)!, OnServer("2", batoceras)!]);
        Assert.Equal([Bytes(3), Bytes(4)], [OnServer("0", ours)!, OnServer("2", ours)!]);
    }

    [Fact]
    public async Task A_stale_push_is_left_for_the_next_sync()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        _server.RefuseNext = true;

        var first = await _a.AfterGameAsync();
        var second = await _a.AfterGameAsync();

        Assert.Equal(0, first.Uploaded);
        Assert.Single(first.Problems);
        Assert.Equal(1, second.Uploaded);
        Assert.Equal(Bytes(1), OnServer("0"));
    }

    [Fact]
    public async Task The_save_and_the_states_sync_together()
    {
        _a.WriteSave(Bytes(8));
        _a.WriteState("F-Zero (USA).state", Bytes(1));

        var report = await _a.AfterGameAsync();

        Assert.Equal(2, report.Uploaded);
        Assert.Equal(Bytes(8), _saves.Current(Ana, FZero, "autosave")!.Bytes);
        Assert.Equal(Bytes(1), OnServer("0"));
        Assert.Contains("\"emulator\":\"libretro\"", _handler.Requests.Last(r => r.Uri.AbsolutePath == "/api/snapshots").Body, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_pass_sends_a_state_made_offline_and_leaves_a_game_with_no_states_here()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        var passA = await _a.Sync.PassAsync(null, Ct);
        var channelReads = _handler.Count("/api/channels");
        _b.WriteSave(Bytes(8));

        var passB = await _b.Sync.PassAsync(null, Ct);

        Assert.Equal((1, 1), (passA.Uploaded, passB.Uploaded));
        // The one read is for its save's snapshot.
        Assert.Equal(channelReads + 1, _handler.Count("/api/channels"));
        Assert.False(File.Exists(_b.StatePath("F-Zero (USA).state")));
    }

    [Fact]
    public async Task The_Saves_page_lists_the_states_after_the_save_by_slot_with_their_kept_copies()
    {
        _a.WriteSave(Bytes(8));
        _a.WriteState("F-Zero (USA).state2", Bytes(2));
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        _a.WriteState("F-Zero (USA).state.auto", Bytes(9));
        await _a.AfterGameAsync();
        _a.WriteState("F-Zero (USA).state", Bytes(3));

        var status = await _a.Sync.StatusAsync(await _a.GameAsync(), _a.Ana, Ct);
        var kept = await _a.Sync.KeptCopiesAsync(await _a.GameAsync(), _a.Ana, Ct);

        Assert.Equal(SaveSyncState.ToSend, status.State);
        Assert.Equal(
            [("autosave", SaveSyncState.UpToDate), ("state:auto", SaveSyncState.UpToDate), ("state:0", SaveSyncState.ToSend), ("state:2", SaveSyncState.UpToDate)],
            status.Saves.Select(s => (s.Slot, s.State)));
        Assert.Contains(kept, k => k.Save.Name == "F-Zero (USA).state.auto");
    }

    [Fact]
    public async Task A_state_s_kept_copy_is_put_back_and_sent_at_the_next_sync()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        await _a.AfterGameAsync();
        _a.WriteState("F-Zero (USA).state", Bytes(2));
        await _a.AfterGameAsync();
        var save = (await _a.Sync.KeptCopiesAsync(await _a.GameAsync(), _a.Ana, Ct)).Single(k => k.Save.Name == "F-Zero (USA).state");

        await _a.Sync.RestoreAsync(await _a.GameAsync(), _a.Ana, save, save.Copies.Single(c => c.Md5 == SaveFiles.Md5(Bytes(1))), Ct);
        await _a.AfterGameAsync();

        Assert.Equal(Bytes(1), _a.ReadState("F-Zero (USA).state"));
        Assert.Equal(Bytes(1), OnServer("0"));
    }

    [Fact]
    public async Task A_state_too_big_to_sync_is_said_so_on_the_Saves_page()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        using (var file = File.OpenWrite(_a.StatePath("F-Zero (USA).state")))
        {
            file.SetLength(SyncedStates.MaxBytes + 1);
        }

        var status = await _a.Sync.StatusAsync(await _a.GameAsync(), _a.Ana, Ct);

        Assert.Equal(SaveSyncState.NotSynced, status.Saves.Single(s => s.Slot == "state:0").State);
    }

    [Fact]
    public async Task Without_a_way_to_find_the_game_s_file_states_don_t_sync()
    {
        _a.Sync.SyncFile = null;
        _a.WriteState("F-Zero (USA).state", Bytes(1));

        await _a.AfterGameAsync();

        Assert.Equal(0, _handler.Count("/api/channels"));
        Assert.Null(OnServer("0"));
    }

    // ---- The savestate picker --------------------------------------------------------------------------

    [Fact]
    public async Task The_picker_lists_the_states_newest_first_each_with_the_emulator_of_its_session()
    {
        var start = DateTimeOffset.UtcNow.AddDays(-3);
        await _a.PlayedAsync("other", start, TimeSpan.FromHours(1));
        await _a.PlayedAsync("ra", start.AddDays(1), TimeSpan.FromHours(1));
        _a.WriteState("F-Zero (USA).state", Bytes(1), start.AddMinutes(30));
        _a.WriteState("F-Zero (USA).state.auto", Bytes(2), start.AddDays(1).AddHours(1));
        _a.WriteState("F-Zero (USA).state4", Bytes(3), start.AddDays(1).AddSeconds(-2));
        _a.WriteState("F-Zero (USA).state5", Bytes(4), start.AddDays(2));
        _a.WriteState("F-Zero (USA).state.png", [1, 2, 3], start);

        var listed = await _a.Sync.StatesAsync(await _a.GameAsync(), _a.Ana, Ct);

        Assert.Null(listed.Why);
        Assert.True(listed.OnRomm);
        Assert.Equal([("state:5", null), ("state:auto", "ra"), ("state:4", "ra"), ("state:0", "other")], listed.States.Select(s => (s.Save.Slot, s.EmulatorId)));
        Assert.Equal([1, 2, 3], SyncedStates.ReadThumbnail(listed.States[3].Folder, listed.States[3].Save));
        Assert.Equal(0, _handler.Count("/api/"));
    }

    [Fact]
    public async Task The_picker_says_why_it_can_t_list_the_states_of_a_player_whose_saves_aren_t_managed()
    {
        var listed = await _a.Sync.StatesAsync(await _a.GameAsync(), _a.Ana with { ManageSaves = false }, Ct);

        Assert.Empty(listed.States);
        Assert.Contains("Ana", listed.Why, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_state_deleted_in_the_picker_goes_from_here_and_RomM_and_its_copy_can_be_put_back()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        _a.WriteState("F-Zero (USA).state2", Bytes(2));
        _a.WriteState("F-Zero (USA).state2.png", [1, 2, 3]);
        await _a.AfterGameAsync();

        Assert.Equal(StateDeletion.Everywhere, await _a.DeleteAsync("state:2"));

        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state2")));
        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state2.png")));
        Assert.Equal(["0"], _server.Slots(Ana, FZeroFile, Core));

        // Neither computer brings it back.
        await _a.BeforeLaunchAsync();
        await _b.BeforeLaunchAsync();
        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state2")));
        Assert.False(File.Exists(_b.StatePath("F-Zero (USA).state2")));

        var kept = (await _a.Sync.KeptCopiesAsync(await _a.GameAsync(), _a.Ana, Ct)).Single(k => k.Save.Slot == "state:2");
        await _a.Sync.RestoreAsync(await _a.GameAsync(), _a.Ana, kept, kept.Copies[0], Ct);
        await _a.AfterGameAsync();
        Assert.Equal(Bytes(2), OnServer("2"));
    }

    [Fact]
    public async Task The_last_state_deleted_leaves_RomM_none()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        await _a.AfterGameAsync();

        Assert.Equal(StateDeletion.Everywhere, await _a.DeleteAsync("state:0"));

        Assert.Empty(_server.Slots(Ana, FZeroFile, Core));
    }

    [Fact]
    public async Task A_state_deleted_while_RomM_is_out_of_reach_is_deleted_there_by_the_next_sync()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        await _a.AfterGameAsync();
        _handler.Offline = true;

        Assert.Equal(StateDeletion.RommLater, await _a.DeleteAsync("state:0"));
        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state")));

        _handler.Offline = false;
        await _a.BeforeLaunchAsync();
        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state")));
        Assert.Equal(Bytes(1), OnServer("0"));

        await _a.Sync.SendUnsentAsync(null, Ct);
        Assert.Null(OnServer("0"));
    }

    [Fact]
    public async Task A_newer_state_from_another_computer_isn_t_deleted_with_this_one_s()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        await _a.AfterGameAsync();
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(7)));

        await _a.DeleteAsync("state:0");

        Assert.Equal(Bytes(7), OnServer("0"));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", Bytes(1)));
    }

    [Fact]
    public async Task A_state_changed_here_since_it_synced_is_deleted_with_its_older_one_on_RomM_kept_here()
    {
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(1)));
        await _a.BeforeLaunchAsync();
        _a.WriteState("F-Zero (USA).state", Bytes(2));

        Assert.Equal(StateDeletion.Everywhere, await _a.DeleteAsync("state:0"));

        Assert.Null(OnServer("0"));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", Bytes(1)));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", Bytes(2)));
    }

    [Fact]
    public async Task Deleting_a_state_another_core_made_leaves_the_game_s_core_s_alone()
    {
        await _a.PlayedAsync("other", DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.FromHours(2));
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(7)));
        _server.PushFromElsewhere(Ana, FZeroFile, "bsnes", ("0", Bytes(1)));
        _a.WriteState("F-Zero (USA).state", Bytes(1));

        Assert.Equal(StateDeletion.Everywhere, await _a.DeleteAsync("state:0"));

        Assert.Null(OnServer("0", "bsnes"));
        Assert.Equal(Bytes(7), OnServer("0"));
    }

    [Fact]
    public async Task Without_RomM_a_state_is_deleted_here_with_a_copy_kept()
    {
        _a.Sync.SyncFile = null;
        _a.WriteState("F-Zero (USA).state", Bytes(1));

        Assert.Equal(StateDeletion.HereOnly, await _a.DeleteAsync("state:0"));

        Assert.False(File.Exists(_a.StatePath("F-Zero (USA).state")));
        Assert.NotNull(_a.Kept("F-Zero (USA).state", Bytes(1)));
        Assert.Equal(0, _handler.Count("/api/"));
    }

    [Fact]
    public async Task The_sync_before_a_launch_leaves_the_state_the_game_starts_from()
    {
        _a.WriteState("F-Zero (USA).state", Bytes(1));
        _a.WriteState("F-Zero (USA).state2", Bytes(2));
        await _a.AfterGameAsync();
        _server.PushFromElsewhere(Ana, FZeroFile, Core, ("0", Bytes(7)), ("2", Bytes(8)));

        using (_a.Sync.Playing((await _a.GameAsync()).Key, "state:0"))
        {
            await _a.BeforeLaunchAsync();
        }

        Assert.Equal(Bytes(1), _a.ReadState("F-Zero (USA).state"));
        Assert.Equal(Bytes(8), _a.ReadState("F-Zero (USA).state2"));
        await _a.AfterGameAsync();
        Assert.Equal(Bytes(7), _a.ReadState("F-Zero (USA).state"));
    }

    private sealed class Computer : IDisposable
    {
        private readonly string _root;

        private Computer(string root, LibraryService library, RommSaveSync sync)
        {
            _root = root;
            Library = library;
            Sync = sync;
        }

        public LibraryService Library { get; }

        public RommSaveSync Sync { get; }

        public Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        private string Folder => Path.Combine(_root, "data", "saves", "ana", "snes");

        private string Backups => SaveBackups.Root(Path.Combine(_root, "data", "saves"), "ana");

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler)
        {
            var rom = Path.Combine(root, "ROMs", "snes", "F-Zero (USA).sfc");
            Directory.CreateDirectory(Path.GetDirectoryName(rom)!);
            File.WriteAllText(rom, "rom");
            File.WriteAllText(Path.Combine(root, "emu.exe"), "exe");
            var library = await LibraryService.OpenAsync(Load(root), Path.Combine(root, "data"), null, Ct);
            await library.RescanAsync("snes", null, Ct);
            await library.SetRommLinkAsync(new GameKey("snes", "f-zero (usa).sfc"), Server, FZero, Ct);
            await new RommAccounts(library, _ => null).SaveAsync(
                new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, RommStateSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            var sync = new RommSaveSync(library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(handler, disposeHandler: false))
            {
                SyncFile = (romId, _) => Task.FromResult<int?>(romId == FZero ? FZeroFile : null),
            };
            return new Computer(root, library, sync);
        }

        public void UseCore(string core) => Library.Config = Load(_root, core);

        public async Task<GameDetails> GameAsync() => (await Library.GetGameAsync(new GameKey("snes", "f-zero (usa).sfc"), Ct))!;

        public async Task<SaveSyncReport> BeforeLaunchAsync() => await Sync.BeforeLaunchAsync(await GameAsync(), Ana, Ct);

        public async Task<SaveSyncReport> AfterGameAsync() => await Sync.AfterGameAsync(await GameAsync(), Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.Zero, Ct);

        public string StatePath(string name) => Path.Combine(Folder, name);

        public void WriteState(string name, byte[] bytes, DateTimeOffset? at = null)
        {
            Directory.CreateDirectory(Folder);
            File.WriteAllBytes(StatePath(name), bytes);
            if (at is { } written)
            {
                File.SetLastWriteTimeUtc(StatePath(name), written.UtcDateTime);
            }
        }

        /// <summary>A play session of Ana's with <paramref name="emulator"/>.</summary>
        public async Task PlayedAsync(string emulator, DateTimeOffset startedAt, TimeSpan played)
        {
            var key = (await GameAsync()).Key;
            var session = await Library.BeginSessionAsync(key, emulator, "ana", startedAt, Ct);
            await Library.EndSessionAsync(new PlaySessionEnd(session, key, startedAt, played, 0, CountAsPlay: true), Ct);
        }

        /// <summary>Deletes the state in <paramref name="slot"/>, as the picker does.</summary>
        public async Task<StateDeletion> DeleteAsync(string slot)
        {
            var game = await GameAsync();
            var state = (await Sync.StatesAsync(game, Ana, Ct)).States.Single(s => s.Save.Slot == slot);
            return await Sync.DeleteStateAsync(game, Ana, state, Ct);
        }

        public void WriteSave(byte[] bytes) => WriteState("F-Zero (USA).srm", bytes);

        public byte[] ReadState(string name) => File.ReadAllBytes(StatePath(name));

        public KeptCopy? Kept(string name, byte[] bytes) => SaveBackups.Find(Backups, "snes", name, SaveFiles.Md5(bytes));

        public void Dispose()
        {
            Sync.Dispose();
            Library.Dispose();
        }

        private static AppConfig Load(string root, string core = Core)
        {
            var result = new ConfigLoader().Load(new ConfigSources
            {
                HomeDir = root,
                ConfigDir = Path.Combine(root, "config"),
                Settings = new ConfigFile("settings.toml", $"""
                    [paths]
                    rom_root = '{Path.Combine(root, "ROMs")}'

                    [romm]
                    url = '{Server}'

                    [profiles]
                    current = "ana"

                    [profiles.ana]
                    name = "Ana"
                    role = "admin"
                    """),
                Systems = new ConfigFile("systems.toml", "[systems.snes]\nemulator = \"ra\"\n"),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.ra]
                    name = "RetroArch"
                    executable = '{Path.Combine(root, "emu.exe")}'
                    core = '{Path.Combine(root, "cores", core + "_libretro.dll")}'
                    args = ["{"{rom}"}"]
                    saves = "retroarch"

                    [emulators.other]
                    name = "RetroArch: bsnes"
                    executable = '{Path.Combine(root, "emu.exe")}'
                    core = '{Path.Combine(root, "cores", "bsnes_libretro.dll")}'
                    args = ["{"{rom}"}"]
                    saves = "retroarch"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
