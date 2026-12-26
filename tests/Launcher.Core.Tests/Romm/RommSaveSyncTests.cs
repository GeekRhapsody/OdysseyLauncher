using System.Diagnostics;
using System.IO.Compression;
using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// R2's sync end to end (A5 RomM, "Save sync"): two computers (two data folders) with Ana's profile linked to her RomM
/// user, against RomM's save sync as recorded, in memory. Every way a save can go, and nothing replaced, on either side,
/// without a kept copy of what it replaced.
/// </summary>
public sealed class RommSaveSyncTests : IAsyncLifetime
{
    private static readonly Uri Server = new("http://romm.test:8080/");
    private const string AnaToken = "rmm_aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000aaaa0000";
    private const int Ana = 7;
    private const int FZero = 1;
    private const int Lumines = 2;
    private const int LuminesFile = 102;

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly FakeRommSaves _server;
    private readonly FakeRommStates _states;
    private Computer _a = null!;
    private Computer _b = null!;

    public RommSaveSyncTests()
    {
        _server = new FakeRommSaves(_handler);
        _server.UserOf[AnaToken] = Ana;
        _states = new FakeRommStates(_handler, _server);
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

    private static byte[] Bytes(byte value) => [.. Enumerable.Repeat(value, 64)];

    private FakeRommSaves.Stored? OnServer(string slot = "autosave") => _server.Current(Ana, FZero, slot);

    /// <summary>Both computers find Lumines's ROM file, which its states' channel is keyed to (R4, R5).</summary>
    private void UseStates() =>
        _a.Sync.SyncFile = _b.Sync.SyncFile = (romId, _) => Task.FromResult<int?>(romId == Lumines ? LuminesFile : null);

    [Fact]
    public async Task A_save_only_here_is_sent_after_the_game()
    {
        _a.WriteSave(Bytes(1));

        var report = await _a.AfterGameAsync();

        Assert.Equal((1, 0), (report.Uploaded, report.Downloaded));
        Assert.Equal(Bytes(1), OnServer()!.Bytes);
        Assert.Equal(("F-Zero (USA).srm", "retroarch", "snes9x"), (SyncedSaves.WithoutTimeTag(OnServer()!.FileName), OnServer()!.Emulator, OnServer()!.Core));
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync()).State);
        Assert.NotNull(_a.Kept(Bytes(1)));
    }

    [Fact]
    public async Task A_save_only_there_comes_before_the_launch()
    {
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(2));

        var report = await _a.BeforeLaunchAsync();

        Assert.Equal((0, 1), (report.Uploaded, report.Downloaded));
        Assert.Equal(Bytes(2), _a.ReadSave());
        Assert.Equal(KeptFrom.Server, _a.Kept(Bytes(2))!.From);
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync()).State);
    }

    [Fact]
    public async Task The_same_save_on_both_sides_moves_nothing()
    {
        _a.WriteSave(Bytes(3));
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(3));

        var report = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal((0, 0), (report.Uploaded, report.Downloaded));
        Assert.Single(_server.Saves);
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync()).State);
    }

    [Fact]
    public async Task A_save_changed_here_goes_up_with_the_server_s_copy_kept()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _a.WriteSave(Bytes(4));
        Assert.Equal(SaveSyncState.ToSend, (await _a.StatusAsync()).State);

        var report = await _a.AfterGameAsync();

        Assert.Equal(1, report.Uploaded);
        Assert.Equal(Bytes(4), OnServer()!.Bytes);
        Assert.NotNull(_a.Kept(Bytes(1)));
    }

    [Fact]
    public async Task The_server_s_copy_is_fetched_to_be_kept_when_no_copy_of_it_is()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        Directory.Delete(_a.Backups, recursive: true);
        _a.WriteSave(Bytes(4));

        await _a.AfterGameAsync();

        Assert.Equal(KeptFrom.Server, _a.Kept(Bytes(1))!.From);
        Assert.Contains(_handler.Requests, r => r.Uri.AbsolutePath.EndsWith("/content", StringComparison.Ordinal) && r.Query("optimistic") == "false");
    }

    [Fact]
    public async Task A_save_changed_there_comes_down_with_this_one_kept()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(5));

        var report = await _a.BeforeLaunchAsync();

        Assert.Equal(1, report.Downloaded);
        Assert.Equal(Bytes(5), _a.ReadSave());
        Assert.NotNull(_a.Kept(Bytes(1)));
    }

    [Fact]
    public async Task A_save_changed_on_both_sides_is_asked_before_the_launch_and_nothing_moves()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _a.WriteSave(Bytes(6));
        File.SetLastWriteTimeUtc(_a.SavePath(), new DateTime(2026, 12, 19, 14, 32, 5, DateTimeKind.Utc));
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(7));

        var report = await _a.BeforeLaunchAsync();

        var conflict = Assert.Single(report.Conflicts);
        Assert.Equal(("ana", "autosave", "F-Zero (USA).srm"), (conflict.Profile, conflict.Slot, conflict.Name));
        Assert.Equal(new DateTimeOffset(2026, 12, 19, 14, 32, 5, TimeSpan.Zero), conflict.ChangedHere);
        Assert.Equal(new DateTimeOffset(2026, 12, 13, 22, 1, 0, TimeSpan.Zero), conflict.ChangedOnServer);
        Assert.Equal(Bytes(6), _a.ReadSave());
        Assert.Equal(Bytes(7), OnServer()!.Bytes);
        Assert.Equal(SaveSyncState.Conflict, (await _a.StatusAsync()).State);
    }

    [Fact]
    public async Task Keeping_this_computer_s_save_sends_it_with_the_server_s_kept()
    {
        await MakeConflictAsync();

        await _a.Sync.ResolveAsync(await _a.GameAsync(), _a.Ana, SaveSide.Here, Ct);

        Assert.Equal(Bytes(6), OnServer()!.Bytes);
        Assert.Equal(KeptFrom.Server, _a.Kept(Bytes(7))!.From);
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync()).State);
    }

    [Fact]
    public async Task Keeping_the_server_s_save_brings_it_with_this_one_kept()
    {
        await MakeConflictAsync();

        await _a.Sync.ResolveAsync(await _a.GameAsync(), _a.Ana, SaveSide.Server, Ct);

        Assert.Equal(Bytes(7), _a.ReadSave());
        Assert.Equal(KeptFrom.Here, _a.Kept(Bytes(6))!.From);
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync()).State);
    }

    [Fact]
    public async Task After_a_game_the_session_wins_a_conflict_with_the_server_s_kept_here()
    {
        await MakeConflictAsync();

        var report = await _a.AfterGameAsync();

        Assert.Equal(1, report.Uploaded);
        Assert.Equal(Bytes(6), OnServer()!.Bytes);
        Assert.NotNull(_a.Kept(Bytes(7)));
        Assert.Equal(3, _server.Saves.Count(s => s.RomId == FZero));
    }

    [Fact]
    public async Task A_pass_never_settles_a_conflict()
    {
        await MakeConflictAsync();

        var report = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal((0, 0), (report.Uploaded, report.Downloaded));
        Assert.Equal(Bytes(6), _a.ReadSave());
        Assert.Equal(Bytes(7), OnServer()!.Bytes);
    }

    [Fact]
    public async Task A_save_gone_from_here_comes_back_before_the_launch_and_not_in_a_pass()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        File.Delete(_a.SavePath());

        var pass = await _a.Sync.PassAsync(null, Ct);
        Assert.False(File.Exists(_a.SavePath()));
        var pull = await _a.BeforeLaunchAsync();

        Assert.Equal((0, 0, 1, 0), (pass.Downloaded, pass.Uploaded, pull.Downloaded, pull.Uploaded));
        Assert.Equal(Bytes(1), _a.ReadSave());
        Assert.Equal(Bytes(1), OnServer()!.Bytes);
    }

    [Fact]
    public async Task A_save_folder_deleted_here_stays_deleted_as_a_game_may_delete_its_own()
    {
        _a.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(3));
        await _a.AfterGameAsync(Lumines);
        Directory.Delete(_a.PspPath("SAVEDATA/ULUS10041DATA00"), recursive: true);

        var pull = await _a.BeforeLaunchAsync(Lumines);

        Assert.Equal(0, pull.Downloaded);
        Assert.False(Directory.Exists(_a.PspPath("SAVEDATA/ULUS10041DATA00")));
    }

    [Fact]
    public async Task An_empty_save_file_is_no_save_and_never_replaces_the_server_s()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _a.WriteSave([]);

        var after = await _a.AfterGameAsync();
        Assert.Equal(Bytes(1), OnServer()!.Bytes);
        await _a.BeforeLaunchAsync();

        Assert.Equal(0, after.Uploaded);
        Assert.Equal(Bytes(1), _a.ReadSave());
    }

    [Fact]
    public async Task An_empty_save_on_the_server_doesn_t_replace_this_one()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", []);

        await _a.BeforeLaunchAsync();

        Assert.Equal(Bytes(1), _a.ReadSave());
    }

    [Fact]
    public async Task A_save_RomM_refuses_doesn_t_stop_the_others()
    {
        _a.WriteSave(Bytes(1));
        File.WriteAllBytes(Path.ChangeExtension(_a.SavePath(), ".rtc"), Bytes(2));
        _a.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(3));
        _server.Refuses = "F-Zero (USA).srm";

        var pass = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal(2, pass.Uploaded);
        Assert.Contains("F-Zero (USA).srm", Assert.Single(pass.Problems), StringComparison.Ordinal);
        Assert.Equal(Bytes(2), OnServer("autosave.rtc")!.Bytes);
        Assert.NotNull(_server.Current(Ana, Lumines, "autosave"));
    }

    [Fact]
    public async Task A_save_another_program_holds_open_doesn_t_stop_the_others()
    {
        _a.WriteSave(Bytes(1));
        _a.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(3));
        using var open = new FileStream(_a.SavePath(), FileMode.Open, FileAccess.ReadWrite, FileShare.None);

        var pass = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal(1, pass.Uploaded);
        Assert.Contains("F-Zero (USA).srm", Assert.Single(pass.Problems), StringComparison.Ordinal);
    }

    [Fact]
    public async Task An_upload_RomM_leaves_out_as_another_core_s_becomes_the_current()
    {
        // The game's core was changed: the channel's current is the old core's save, which RomM keeps offering.
        await HeldAsync(core: "bsnes");
        _a.WriteSave(Bytes(2));

        var after = await _a.AfterGameAsync();
        var pull = await _a.BeforeLaunchAsync();
        await _b.BeforeLaunchAsync();

        Assert.Empty(after.Problems);
        Assert.Equal(0, pull.Downloaded);
        Assert.Equal(Bytes(2), _a.ReadSave());
        Assert.Equal(Bytes(2), _b.ReadSave());
        Assert.Equal(Bytes(2), _server.Heads[(Ana, FZero, "autosave")].Save.Bytes);
    }

    [Fact]
    public async Task An_upload_left_out_and_then_overtaken_isn_t_rolled_back_and_goes_again()
    {
        await HeldAsync(core: "bsnes");
        _a.WriteSave(Bytes(2));
        _states.RefuseNext = true;

        var after = await _a.AfterGameAsync();
        var pull = await _a.BeforeLaunchAsync();
        Assert.Equal(Bytes(2), _a.ReadSave());
        await _a.Sync.SendUnsentAsync(null, Ct);

        Assert.Single(after.Problems);
        Assert.Equal(0, pull.Downloaded);
        Assert.Equal(Bytes(2), _server.Heads[(Ana, FZero, "autosave")].Save.Bytes);
    }

    [Fact]
    public async Task A_hardcore_save_on_the_server_stays_the_current_and_never_comes_back_over_a_newer_one()
    {
        await HeldAsync(hardcore: true);
        _a.WriteSave(Bytes(2));

        var after = await _a.AfterGameAsync();
        var pull = await _a.BeforeLaunchAsync();
        await _a.Sync.PassAsync(null, Ct);

        Assert.Empty(after.Problems);
        Assert.Contains("hardcore", Assert.Single(after.Notes), StringComparison.Ordinal);
        Assert.Equal((0, 0), (pull.Downloaded, pull.Conflicts.Count));
        Assert.Equal(Bytes(2), _a.ReadSave());
        Assert.Contains(_server.Saves, s => s.Bytes.SequenceEqual(Bytes(2)));
        Assert.Equal(Bytes(1), _server.Heads[(Ana, FZero, "autosave")].Save.Bytes);
    }

    [Fact]
    public async Task A_hardcore_save_changed_after_ours_was_left_out_is_asked_about()
    {
        await HeldAsync(hardcore: true);
        _a.WriteSave(Bytes(2));
        await _a.AfterGameAsync();
        _server.Heads[(Ana, FZero, "autosave")] = new(_server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(9), core: "snes9x"), IsHardcore: true);

        var pull = await _a.BeforeLaunchAsync();

        Assert.Single(pull.Conflicts);
        Assert.Equal(Bytes(2), _a.ReadSave());
    }

    [Fact]
    public async Task States_aren_t_pushed_onto_a_hardcore_save_and_nothing_is_left_to_retry()
    {
        await HeldAsync(hardcore: true);
        File.WriteAllBytes(Path.ChangeExtension(_a.SavePath(), ".state"), Bytes(4));

        var after = await _a.AfterGameAsync();

        Assert.Equal(0, _states.Pushes);
        Assert.Empty(after.Problems);
        Assert.Contains("savestates", Assert.Single(after.Notes), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_conflict_names_the_device_the_server_s_save_is_from()
    {
        FindFZero();
        await MakeConflictAsync();
        _server.Heads[(Ana, FZero, "autosave")] = new(OnServer()!, Device: "Steam Deck");
        var pull = await _a.BeforeLaunchAsync();

        var named = await _a.Sync.WithDevicesAsync(await _a.GameAsync(), _a.Ana, pull.Conflicts, Ct);
        _handler.Offline = true;
        var offline = await _a.Sync.WithDevicesAsync(await _a.GameAsync(), _a.Ana, pull.Conflicts, Ct);

        Assert.Equal("Steam Deck", Assert.Single(named).ServerDevice);
        Assert.Null(Assert.Single(offline).ServerDevice);
    }

    [Fact]
    public async Task A_slow_server_holds_a_conflict_s_question_up_no_longer_than_a_second()
    {
        FindFZero();
        await MakeConflictAsync();
        _server.Heads[(Ana, FZero, "autosave")] = new(OnServer()!);
        var pull = await _a.BeforeLaunchAsync();
        _a.Sync.SyncFile = async (_, ct) =>
        {
            await Task.Delay(TimeSpan.FromSeconds(30), ct);
            return 101;
        };

        var started = Stopwatch.GetTimestamp();
        var named = await _a.Sync.WithDevicesAsync(await _a.GameAsync(), _a.Ana, pull.Conflicts, Ct);

        Assert.Null(Assert.Single(named).ServerDevice);
        Assert.InRange(Stopwatch.GetElapsedTime(started), TimeSpan.Zero, TimeSpan.FromSeconds(10));
    }

    [Fact]
    public async Task A_profile_whose_saves_aren_t_managed_syncs_nothing_and_sends_what_was_waiting_once_they_are()
    {
        await _a.Sync.StartingAsync(await _a.GameAsync(), _a.Ana);
        _a.WriteSave(Bytes(1));
        _a.ManageSaves(false);
        _handler.Requests.Clear();

        Assert.False(_a.Sync.Applies(await _a.GameAsync(), _a.Ana));
        Assert.Equal(SaveSyncState.Off, (await _a.StatusAsync()).State);
        await _a.BeforeLaunchAsync();
        await _a.Sync.SendUnsentAsync(null, Ct);
        await _a.Sync.PassAsync(null, Ct);
        Assert.Empty(_handler.Requests);

        _a.ManageSaves(true);
        Assert.Equal(1, (await _a.Sync.SendUnsentAsync(null, Ct)).Uploaded);
    }

    [Fact]
    public async Task A_game_cut_short_leaves_its_save_to_be_sent_by_the_next_pass()
    {
        await _a.Sync.StartingAsync(await _a.GameAsync(), _a.Ana);
        _a.WriteSave(Bytes(1));

        var report = await _a.Sync.SendUnsentAsync(null, Ct);
        _handler.Requests.Clear();
        await _a.Sync.SendUnsentAsync(null, Ct);

        Assert.Equal(1, report.Uploaded);
        Assert.Empty(_handler.Requests);
    }

    [Fact]
    public async Task Batocera_s_save_with_this_game_s_core_comes_down_and_another_core_s_doesn_t()
    {
        FindFZero();
        _server.Heads[(Ana, FZero, "autosave")] = new(_server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(5), "libretro", core: "snes9x"));
        await _a.BeforeLaunchAsync();
        _server.Heads[(Ana, FZero, "autosave")] = new(_server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(6), "libretro", core: "bsnes"));

        var pull = await _a.BeforeLaunchAsync();
        var pass = await _b.Sync.PassAsync(null, Ct);

        Assert.Equal(Bytes(5), _a.ReadSave());
        Assert.Equal((0, 0), (pull.Downloaded, pass.Downloaded));
        Assert.False(File.Exists(_b.SavePath()));
    }

    [Fact]
    public async Task Batocera_s_zip_of_a_save_and_its_clock_comes_as_its_two_files()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        PutZip(("F-Zero (USA).srm", Bytes(5)), ("F-Zero (USA).rtc", Bytes(6)));

        var pull = await _a.BeforeLaunchAsync();
        var again = await _a.BeforeLaunchAsync();

        Assert.Equal((1, 0), (pull.Downloaded, again.Downloaded));
        Assert.Equal(Bytes(5), _a.ReadSave());
        Assert.Equal(Bytes(6), File.ReadAllBytes(Path.ChangeExtension(_a.SavePath(), ".rtc")));
        Assert.NotNull(_a.Kept(Bytes(1)));
        Assert.NotNull(_a.Kept(Bytes(5)));
    }

    [Fact]
    public async Task A_zip_with_anything_else_in_it_isn_t_written_as_the_save()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        PutZip(("F-Zero (USA).srm", Bytes(5)), ("other/thing.bin", Bytes(6)));

        var pull = await _a.BeforeLaunchAsync();

        Assert.Single(pull.Problems);
        Assert.Equal(Bytes(1), _a.ReadSave());
    }

    [Fact]
    public async Task Batocera_s_zip_replaced_by_this_computer_s_save_is_kept_as_a_save_that_can_be_put_back()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        PutZip(("F-Zero (USA).srm", Bytes(5)), ("F-Zero (USA).rtc", Bytes(6)));

        var after = await _a.AfterGameAsync();

        Assert.Equal(1, after.Uploaded);
        Assert.NotNull(_a.Kept(Bytes(5)));
        Assert.Equal(Bytes(1), _server.Heads[(Ana, FZero, "autosave")].Save.Bytes);
    }

    [Fact]
    public async Task A_first_save_makes_its_channel_s_snapshot_as_Batocera_s_and_carries_on_on_the_other_computer()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));

        var first = await _a.AfterGameAsync();
        await _b.BeforeLaunchAsync();
        Assert.Equal(Bytes(1), _b.ReadSave());
        _b.WriteSave(Bytes(2));
        await _b.AfterGameAsync();
        await _a.BeforeLaunchAsync();

        Assert.Empty(first.Problems);
        Assert.Equal(Bytes(2), _a.ReadSave());
        Assert.Equal(("libretro", "snes9x"), (Head!.Save.Emulator, Head.Save.Core));
        Assert.Equal(Bytes(2), Head.Save.Bytes);
        Assert.Single(_states.Copied);
    }

    [Fact]
    public async Task A_launch_with_nothing_new_reads_the_channels_once_as_before_for_the_states_alone()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        var before = _handler.Count("/api/channels");

        await _a.BeforeLaunchAsync();

        Assert.Equal(before + 1, _handler.Count("/api/channels"));
    }

    [Fact]
    public async Task A_first_snapshot_that_fails_leaves_the_save_to_be_sent_again()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        _states.FailNext = true;

        var after = await _a.AfterGameAsync();
        Assert.Single(after.Problems);
        await _b.BeforeLaunchAsync();
        Assert.False(File.Exists(_b.SavePath()));
        await _a.Sync.SendUnsentAsync(null, Ct);
        await _b.BeforeLaunchAsync();

        Assert.Equal(Bytes(1), Head!.Save.Bytes);
        Assert.Equal(Bytes(1), _b.ReadSave());
        Assert.Equal(Bytes(1), _a.ReadSave());
    }

    [Fact]
    public async Task A_first_snapshot_another_device_got_in_before_is_asked_about()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        _states.RefuseNext = true;

        var after = await _a.AfterGameAsync();
        _server.Heads[(Ana, FZero, "autosave")] = new(_server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(9), "libretro", core: "snes9x"));
        var pull = await _a.BeforeLaunchAsync();

        Assert.Single(after.Problems);
        Assert.Single(pull.Conflicts);
        Assert.Equal(Bytes(1), _a.ReadSave());
    }

    [Fact]
    public async Task A_pass_makes_the_snapshot_a_save_already_in_sync_lacks_and_only_once()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        Assert.Equal("retroarch", OnServer()!.Emulator);
        FindFZero();

        await _a.BeforeLaunchAsync();
        Assert.Empty(_states.Copied);
        var pass = await _a.Sync.PassAsync(null, Ct);
        var again = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal((0, 0, 0), (pass.Uploaded, again.Uploaded, pass.Problems.Count));
        Assert.Single(_states.Copied);
        Assert.Equal(("libretro", "snes9x"), (Head!.Save.Emulator, Head.Save.Core));
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync()).State);
    }

    [Fact]
    public async Task A_clock_keeps_its_own_slot_and_label_and_still_carries_on_on_the_other_computer()
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        File.WriteAllBytes(Path.ChangeExtension(_a.SavePath(), ".rtc"), Bytes(2));

        await _a.AfterGameAsync();
        await _b.BeforeLaunchAsync();

        Assert.Equal("retroarch", OnServer("autosave.rtc")!.Emulator);
        Assert.Equal(Bytes(2), File.ReadAllBytes(Path.ChangeExtension(_b.SavePath(), ".rtc")));
    }

    [Fact]
    public async Task A_save_sent_while_the_channel_holds_another_core_s_unseen_replaces_it_with_that_one_kept()
    {
        FindFZero();
        _server.Heads[(Ana, FZero, "autosave")] = new(_server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(7), "libretro", core: "bsnes"));
        _a.WriteSave(Bytes(1));

        var after = await _a.AfterGameAsync();
        await _b.BeforeLaunchAsync();

        Assert.Empty(after.Problems);
        Assert.Equal(Bytes(1), Head!.Save.Bytes);
        Assert.Equal(Bytes(1), _b.ReadSave());
        Assert.Equal(KeptFrom.Server, _a.Kept(Bytes(7))!.From);
    }

    [Theory]
    [InlineData("eeprom")]
    [InlineData("backup.ram")]
    public async Task Batocera_s_save_in_a_form_not_read_yet_is_left_both_ways(string name)
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _server.Heads[(Ana, FZero, "autosave")] = new(_server.Put(Ana, FZero, "autosave", name, Bytes(5), "libretro", core: "snes9x"));

        var pull = await _a.BeforeLaunchAsync();
        _a.WriteSave(Bytes(2));
        var after = await _a.AfterGameAsync();

        Assert.Equal((0, 0, 0), (pull.Downloaded, pull.Conflicts.Count, after.Uploaded));
        Assert.Single(pull.Notes);
        Assert.Equal(Bytes(2), _a.ReadSave());
        Assert.Equal(Bytes(5), Head!.Save.Bytes);
    }

    [Fact]
    public async Task A_save_deleted_there_isn_t_deleted_here_nor_sent_back()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _server.Saves.Clear();

        var pass = await _a.Sync.PassAsync(null, Ct);
        var after = await _a.AfterGameAsync();

        Assert.Equal((0, 0), (pass.Uploaded, after.Uploaded));
        Assert.Empty(_server.Saves);
        Assert.Equal(Bytes(1), _a.ReadSave());
    }

    [Fact]
    public async Task A_game_played_on_one_computer_carries_on_on_the_other_and_back()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();

        await _b.BeforeLaunchAsync();
        Assert.Equal(Bytes(1), _b.ReadSave());
        _b.WriteSave(Bytes(2));
        await _b.AfterGameAsync();

        await _a.BeforeLaunchAsync();
        Assert.Equal(Bytes(2), _a.ReadSave());
        Assert.Equal(2, _server.Devices.Count);
    }

    [Fact]
    public async Task A_PSP_game_s_save_folders_travel_as_one_zip()
    {
        // The profile's psp folder is PPSSPP's PSP folder itself (ProfileSaves.PpssppPspFolder).
        _a.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(1));
        _a.WritePsp("SAVEDATA/ULUS10041DATA00/PARAM.SFO", Bytes(2));
        await _a.AfterGameAsync(Lumines);

        var zip = _server.Current(Ana, Lumines, "autosave")!;
        await _b.BeforeLaunchAsync(Lumines);

        Assert.Equal(("ULUS10041.zip", "ppsspp", null), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator, zip.Core));
        using (var archive = new ZipArchive(new MemoryStream(zip.Bytes)))
        {
            Assert.Equal(["ULUS10041DATA00/DATA.BIN", "ULUS10041DATA00/PARAM.SFO"], archive.Entries.Select(e => e.FullName).Order(StringComparer.Ordinal));
        }

        Assert.Equal(Bytes(2), File.ReadAllBytes(_b.PspPath("SAVEDATA/ULUS10041DATA00/PARAM.SFO")));
        Assert.Equal(SaveSyncState.UpToDate, (await _b.StatusAsync(Lumines)).State);
    }

    [Fact]
    public async Task A_PSP_save_synced_in_the_old_zip_isn_t_a_change_and_goes_up_again_after_the_game()
    {
        await SyncOldPspAsync();

        var pull = await _a.BeforeLaunchAsync(Lumines);
        Assert.Equal(SaveSyncState.UpToDate, (await _a.StatusAsync(Lumines)).State);
        var after = await _a.AfterGameAsync(Lumines);
        var pass = await _a.Sync.PassAsync(null, Ct);
        await _b.BeforeLaunchAsync(Lumines);

        Assert.Equal((0, 0, 0), (pull.Downloaded, pull.Uploaded, pull.Conflicts.Count));
        Assert.Equal((1, 0), (after.Uploaded, pass.Uploaded));
        using (var archive = new ZipArchive(new MemoryStream(_server.Current(Ana, Lumines, "autosave")!.Bytes)))
        {
            Assert.Equal("ULUS10041DATA00/DATA.BIN", Assert.Single(archive.Entries).FullName);
        }

        Assert.Equal(Bytes(1), File.ReadAllBytes(_b.PspPath("SAVEDATA/ULUS10041DATA00/DATA.BIN")));
    }

    [Fact]
    public async Task A_PSP_save_synced_in_the_old_zip_and_changed_there_comes_down_and_changed_on_both_sides_is_asked()
    {
        await SyncOldPspAsync();
        _server.Put(Ana, Lumines, "autosave", "ULUS10041.zip", Zip(("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(4))), "ppsspp", zipped: true);
        var pull = await _a.BeforeLaunchAsync(Lumines);
        Assert.Equal((1, 0), (pull.Downloaded, pull.Conflicts.Count));
        Assert.Equal(Bytes(4), File.ReadAllBytes(_a.PspPath("SAVEDATA/ULUS10041DATA00/DATA.BIN")));

        _a.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(5));
        _server.Put(Ana, Lumines, "autosave", "ULUS10041.zip", Zip(("ULUS10041DATA00/DATA.BIN", Bytes(6))), "ppsspp", zipped: true);
        var both = await _a.BeforeLaunchAsync(Lumines);

        Assert.Single(both.Conflicts);
        Assert.Equal(Bytes(5), File.ReadAllBytes(_a.PspPath("SAVEDATA/ULUS10041DATA00/DATA.BIN")));
    }

    [Theory]
    [InlineData("ppsspp", 1)]
    [InlineData("other", 0)]
    public async Task Batocera_s_PSP_save_from_RetroArch_s_core_comes_down_when_its_core_is_PPSSPP_s(string core, int downloaded)
    {
        _states.RomOf[LuminesFile] = Lumines;
        UseStates();
        _server.Heads[(Ana, Lumines, "autosave")] =
            new(_server.Put(Ana, Lumines, "autosave", "ULUS10041.zip", Zip(("ULUS10041DATA00/DATA.BIN", Bytes(3))), "libretro", zipped: true, core: core));

        var pull = await _a.BeforeLaunchAsync(Lumines);

        Assert.Equal(downloaded, pull.Downloaded);
        Assert.Equal(downloaded == 1, File.Exists(_a.PspPath("SAVEDATA/ULUS10041DATA00/DATA.BIN")));
    }

    [Fact]
    public async Task A_PSP_game_on_RetroArch_s_core_syncs_PPSSPP_s_save_folders_and_carries_on_in_PPSSPP()
    {
        // R5: PPSSPP's core keeps its memory stick in RetroArch's save folder, the profile's psp folder, which PPSSPP
        // takes for its PSP folder, so its saves are the same SAVEDATA folders as standalone PPSSPP's, and the same zip.
        _a.Use(psp: "ra-psp");
        _a.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(1));
        await _a.AfterGameAsync(Lumines);

        var zip = _server.Current(Ana, Lumines, "autosave")!;
        Assert.Equal(("ULUS10041.zip", "ppsspp", null), (SyncedSaves.WithoutTimeTag(zip.FileName), zip.Emulator, zip.Core));
        await _b.BeforeLaunchAsync(Lumines);
        Assert.Equal(Bytes(1), File.ReadAllBytes(_b.PspPath("SAVEDATA/ULUS10041DATA00/DATA.BIN")));

        _b.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(2));
        await _b.AfterGameAsync(Lumines);
        await _a.BeforeLaunchAsync(Lumines);
        Assert.Equal(Bytes(2), File.ReadAllBytes(_a.PspPath("SAVEDATA/ULUS10041DATA00/DATA.BIN")));
    }

    [Fact]
    public async Task A_PSP_game_on_RetroArch_s_core_keeps_its_states_in_the_core_s_bank()
    {
        UseStates();
        _a.Use(psp: "ra-psp");
        _a.WritePsp("Lumines [ULUS10041].state", Bytes(3));

        await _a.AfterGameAsync(Lumines);

        Assert.Equal(Bytes(3), _states.Current(Ana, LuminesFile, "ppsspp", "0")?.Bytes);
    }

    [Fact]
    public async Task Standalone_PPSSPP_s_states_go_up_in_a_bank_of_their_own_and_come_down_on_the_other_computer()
    {
        UseStates();
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.ppst", Bytes(1));
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.jpg", [0xFF, 0xD8, 1]);
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_2.ppst", Bytes(2));
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.undo.ppst", Bytes(3));
        _a.WritePsp("PPSSPP_STATE/load_undo.ppst", Bytes(4));

        await _a.AfterGameAsync(Lumines);

        Assert.Equal(["0", "2"], _states.Slots(Ana, LuminesFile, SyncedStates.PpssppBank));
        Assert.Empty(_states.Slots(Ana, LuminesFile, "ppsspp"));
        Assert.Equal(["ULUS10041_1.00_0.jpg"], _states.Screenshots);
        await _b.BeforeLaunchAsync(Lumines);
        Assert.Equal(Bytes(1), File.ReadAllBytes(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.ppst")));
        Assert.Equal(Bytes(2), File.ReadAllBytes(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_2.ppst")));
        Assert.False(File.Exists(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.undo.ppst")));
        Assert.False(File.Exists(_b.PspPath("PPSSPP_STATE/load_undo.ppst")));
        Assert.Equal([0xFF, 0xD8, 1], File.ReadAllBytes(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.jpg")));
        Assert.False(File.Exists(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_2.jpg")));
    }

    [Fact]
    public async Task A_state_brought_over_another_brings_its_screenshot_and_never_keeps_the_old_one_s()
    {
        UseStates();
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.ppst", Bytes(1));
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.jpg", [1]);
        await _a.AfterGameAsync(Lumines);
        await _b.BeforeLaunchAsync(Lumines);
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.ppst", Bytes(2));
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.jpg", [2]);
        await _a.AfterGameAsync(Lumines);

        await _b.BeforeLaunchAsync(Lumines);
        Assert.Equal([2], File.ReadAllBytes(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.jpg")));

        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.ppst", Bytes(3));
        File.Delete(_a.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.jpg"));
        await _a.AfterGameAsync(Lumines);
        await _b.BeforeLaunchAsync(Lumines);
        Assert.Equal(Bytes(3), File.ReadAllBytes(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.ppst")));
        Assert.False(File.Exists(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.jpg")));
    }

    [Fact]
    public async Task A_state_already_here_without_its_screenshot_gets_it_once_at_the_next_sync()
    {
        UseStates();
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.ppst", Bytes(1));
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.jpg", [1]);
        await _a.AfterGameAsync(Lumines);
        _states.ScreenshotsFail = true;

        var failed = await _b.BeforeLaunchAsync(Lumines);
        Assert.Equal((1, 0), (failed.Downloaded, failed.Problems.Count));
        Assert.Equal(Bytes(1), File.ReadAllBytes(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.ppst")));
        Assert.False(File.Exists(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.jpg")));

        _states.ScreenshotsFail = false;
        var next = await _b.BeforeLaunchAsync(Lumines);
        var asked = _handler.Count("/api/screenshots/");
        await _b.BeforeLaunchAsync(Lumines);

        Assert.Equal(0, next.Downloaded);
        Assert.Equal([1], File.ReadAllBytes(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.jpg")));
        Assert.Equal(asked, _handler.Count("/api/screenshots/"));
    }

    [Fact]
    public async Task A_game_moved_between_RetroArch_s_core_and_standalone_PPSSPP_keeps_each_one_s_states_apart()
    {
        UseStates();
        _a.Use(psp: "ra-psp");
        _a.WritePsp("Lumines [ULUS10041].state", Bytes(1));
        await _a.AfterGameAsync(Lumines);
        _a.Use();
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.ppst", Bytes(2));

        var report = await _a.AfterGameAsync(Lumines);
        await _b.BeforeLaunchAsync(Lumines);

        Assert.Empty(report.Conflicts);
        Assert.Equal(Bytes(1), _states.Current(Ana, LuminesFile, "ppsspp", "0")?.Bytes);
        Assert.Equal(Bytes(2), _states.Current(Ana, LuminesFile, SyncedStates.PpssppBank, "0")?.Bytes);
        Assert.True(File.Exists(_b.PspPath("PPSSPP_STATE/ULUS10041_1.00_0.ppst")));
        Assert.False(File.Exists(_b.PspPath("Lumines [ULUS10041].state")));
    }

    [Fact]
    public async Task The_Saves_page_lists_standalone_PPSSPP_s_states_and_not_the_core_s_of_a_game_moved_from_it()
    {
        UseStates();
        _a.Use(psp: "ra-psp");
        _a.WritePsp("Lumines [ULUS10041].state", Bytes(1));
        await _a.AfterGameAsync(Lumines);
        _a.Use();
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_0.ppst", Bytes(2));
        await _a.AfterGameAsync(Lumines);

        var status = await _a.StatusAsync(Lumines);
        var kept = await _a.Sync.KeptCopiesAsync(await _a.GameAsync(Lumines), _a.Ana, Ct);

        Assert.Equal([("state:ppsspp-standalone:0", "ULUS10041_1.00_0.ppst", SaveSyncState.UpToDate)], status.Saves.Select(s => (s.Slot, s.Name, s.State)));
        Assert.Equal(["ULUS10041_1.00_0.ppst"], kept.Select(k => k.Save.Name));
    }

    [Fact]
    public async Task A_pass_sends_a_standalone_PPSSPP_state_made_offline()
    {
        UseStates();
        _a.WritePsp("PPSSPP_STATE/ULUS10041_1.00_1.ppst", Bytes(5));

        await _a.Sync.PassAsync(null, Ct);

        Assert.Equal(Bytes(5), _states.Current(Ana, LuminesFile, SyncedStates.PpssppBank, "1")?.Bytes);
    }

    [Fact]
    public async Task A_pass_brings_a_save_of_a_game_never_played_here()
    {
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(8));

        var report = await _b.Sync.PassAsync(null, Ct);

        Assert.Equal(1, report.Downloaded);
        Assert.Equal(Bytes(8), _b.ReadSave());
    }

    [Fact]
    public async Task A_save_another_emulator_wrote_isn_t_this_one_s()
    {
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA)_1.mcd", Bytes(9), emulator: "duckstation");

        var report = await _a.BeforeLaunchAsync();

        Assert.Equal(0, report.Downloaded);
        Assert.False(File.Exists(_a.SavePath()));
    }

    [Fact]
    public async Task A_save_changed_in_RomM_s_web_player_with_this_game_s_core_comes_down()
    {
        // The owner's report (2026-12-14): the web player names a save's emulator after its core, as RetroArch's.
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(5), emulator: "snes9x");

        var report = await _a.BeforeLaunchAsync();

        Assert.Equal(1, report.Downloaded);
        Assert.Equal(Bytes(5), _a.ReadSave());
        Assert.NotNull(_a.Kept(Bytes(1)));
    }

    [Fact]
    public async Task A_web_player_save_from_another_core_isn_t_this_one_s()
    {
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(5), emulator: "bsnes");

        var report = await _a.BeforeLaunchAsync();

        Assert.Equal(0, report.Downloaded);
        Assert.False(File.Exists(_a.SavePath()));
    }

    [Fact]
    public async Task A_pass_brings_a_web_player_save_of_a_game_never_played_here()
    {
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(8), emulator: "snes9x");

        var report = await _b.Sync.PassAsync(null, Ct);

        Assert.Equal(1, report.Downloaded);
        Assert.Equal(Bytes(8), _b.ReadSave());
    }

    [Fact]
    public async Task A_download_that_isn_t_what_RomM_says_isn_t_used()
    {
        _a.WriteSave(Bytes(1));
        var stored = _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(2));
        _server.Saves[^1] = stored with { Md5 = new string('0', 32) };
        await _a.Sync.ResolveAsync(await _a.GameAsync(), _a.Ana, SaveSide.Server, Ct);

        Assert.Equal(Bytes(1), _a.ReadSave());
    }

    [Fact]
    public async Task Offline_the_launch_goes_on_with_the_saves_here()
    {
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(2));
        _handler.Offline = true;

        var report = await _a.BeforeLaunchAsync();

        Assert.False(report.Reached);
        Assert.NotEmpty(report.Problems);
        Assert.False(File.Exists(_a.SavePath()));
    }

    [Fact]
    public async Task A_save_that_couldn_t_be_sent_after_the_game_goes_once_the_server_is_back_and_only_once()
    {
        _a.WriteSave(Bytes(1));
        _handler.Offline = true;
        await _a.AfterGameAsync();
        _handler.Offline = false;

        var report = await _a.Sync.SendUnsentAsync(null, Ct);
        _handler.Requests.Clear();
        await _a.Sync.SendUnsentAsync(null, Ct);

        Assert.Equal(1, report.Uploaded);
        Assert.Equal(Bytes(1), OnServer()!.Bytes);
        Assert.Empty(_handler.Requests);
    }

    [Fact]
    public async Task Only_a_pass_over_every_game_looks_at_saves_that_were_never_played_here()
    {
        _a.WriteSave(Bytes(1));

        var unsent = await _a.Sync.SendUnsentAsync(null, Ct);
        Assert.Empty(_handler.Requests);
        var pass = await _a.Sync.PassAsync(null, Ct);

        Assert.Equal((0, 1), (unsent.Uploaded, pass.Uploaded));
    }

    [Fact]
    public async Task A_save_sent_after_the_game_leaves_nothing_to_send_again()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _handler.Requests.Clear();

        await _a.Sync.SendUnsentAsync(null, Ct);

        Assert.Empty(_handler.Requests);
    }

    [Fact]
    public async Task A_game_started_after_a_pass_looked_at_it_is_left_alone_and_still_sent_later()
    {
        _a.WriteSave(Bytes(1));
        _handler.Offline = true;
        await _a.AfterGameAsync();
        _handler.Offline = false;
        var game = await _a.GameAsync();
        IDisposable? playing = null;

        var during = await _a.Sync.PassAsync(new AfterLooking(() => playing ??= _a.Sync.Playing(game.Key)), Ct);
        Assert.Null(OnServer());
        playing!.Dispose();
        var after = await _a.Sync.SendUnsentAsync(null, Ct);

        Assert.Equal((0, 1), (during.Uploaded, after.Uploaded));
        Assert.Equal(Bytes(1), OnServer()!.Bytes);
    }

    [Fact]
    public async Task A_server_that_can_t_be_reached_is_said_so_the_app_checks_it_again()
    {
        var unreachable = 0;
        _a.Sync.ServerUnreachable += () => Interlocked.Increment(ref unreachable);
        _handler.Offline = true;

        await _a.BeforeLaunchAsync();
        _handler.Offline = false;
        _server.Delay = TimeSpan.FromSeconds(5);
        await _a.BeforeLaunchAsync();

        Assert.Equal(2, unreachable);
    }

    [Fact]
    public async Task A_server_known_to_be_offline_isn_t_asked()
    {
        using var sync = _a.NewSync(() => RommState.Offline);

        var report = await sync.BeforeLaunchAsync(await _a.GameAsync(), _a.Ana, Ct);

        Assert.False(report.Reached);
        Assert.Empty(_handler.Requests);
    }

    [Fact]
    public async Task A_slow_server_holds_the_launch_up_no_longer_than_the_limit()
    {
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(2));
        _server.Delay = TimeSpan.FromSeconds(5);
        var clock = Stopwatch.StartNew();

        var report = await _a.BeforeLaunchAsync();

        Assert.True(report.TimedOut);
        // The lower bound allows the timer to fire a little early against the Stopwatch, as Linux's does (1.998 s seen).
        Assert.InRange(clock.Elapsed, RommSaveSync.PullLimit - TimeSpan.FromMilliseconds(100), RommSaveSync.PullLimit + TimeSpan.FromSeconds(1.5));
        Assert.False(File.Exists(_a.SavePath()));
    }

    [Fact]
    public async Task Why_a_game_s_saves_don_t_sync_is_said_and_nothing_is_asked()
    {
        var game = await _a.GameAsync();
        var ben = _a.Library.Config.Settings.Profiles.List.Single(p => p.Id == "ben");
        var unlinkedGame = (await _a.Library.GetGameAsync(new GameKey("snes", "unlinked (usa).sfc"), Ct))!;
        var dolphin = (await _a.Library.GetGameAsync(new GameKey("gc", "game.iso"), Ct))!;

        var states = new List<SaveSyncState>
        {
            (await _a.Sync.StatusAsync(game, null, Ct)).State,
            (await _a.Sync.StatusAsync(game, ben, Ct)).State,
            (await _a.Sync.StatusAsync(unlinkedGame, _a.Ana, Ct)).State,
            (await _a.Sync.StatusAsync(dolphin, _a.Ana, Ct)).State,
        };
        _a.Use(syncSaves: false);
        states.Add((await _a.Sync.StatusAsync(game, _a.Ana, Ct)).State);
        _a.Use(systemSync: false);
        states.Add((await _a.Sync.StatusAsync(game, _a.Ana, Ct)).State);
        await _a.Sync.BeforeLaunchAsync(game, _a.Ana, Ct);

        Assert.Equal([SaveSyncState.Off, SaveSyncState.NotLinked, SaveSyncState.NotOnRomm, SaveSyncState.NotSynced, SaveSyncState.Off, SaveSyncState.Off], states);
        Assert.Empty(_handler.Requests);
    }

    [Fact]
    public async Task A_kept_copy_is_put_back_and_sent_at_the_next_sync()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _a.WriteSave(Bytes(2));
        await _a.AfterGameAsync();
        var game = await _a.GameAsync();
        var kept = Assert.Single(await _a.Sync.KeptCopiesAsync(game, _a.Ana, Ct));
        var first = kept.Copies.Single(c => c.Md5 == SaveFiles.Md5(Bytes(1)));

        await _a.Sync.RestoreAsync(game, _a.Ana, kept, first, Ct);
        await _a.AfterGameAsync();

        Assert.Equal(Bytes(1), _a.ReadSave());
        Assert.Equal(Bytes(1), OnServer()!.Bytes);
    }

    [Fact]
    public async Task A_game_s_play_session_goes_to_RomM_with_this_device()
    {
        _a.WriteSave(Bytes(1));

        await _a.Sync.AfterGameAsync(await _a.GameAsync(), _a.Ana, DateTimeOffset.UtcNow.AddMinutes(-30), TimeSpan.FromMinutes(25), Ct);

        var play = Assert.Single(_server.Plays);
        Assert.Equal((Ana, FZero, 25 * 60_000L), (play.User, play.Rom, play.Ms));
        Assert.Equal(_server.Devices.Values.Single(), play.Device);
    }

    [Fact]
    public async Task Play_sessions_wait_offline_and_go_once_the_server_is_back()
    {
        _handler.Offline = true;
        await _a.Sync.AfterGameAsync(await _a.GameAsync(), _a.Ana, DateTimeOffset.UtcNow.AddHours(-2), TimeSpan.FromMinutes(10), Ct);
        await _a.Sync.AfterGameAsync(await _a.GameAsync(), _a.Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.FromMinutes(20), Ct);
        Assert.Empty(_server.Plays);

        _handler.Offline = false;
        await _a.Sync.PassAsync(null, Ct);
        await _a.Sync.PassAsync(null, Ct);

        Assert.Equal([10 * 60_000L, 20 * 60_000L], _server.Plays.Select(p => p.Ms).Order());
    }

    [Fact]
    public async Task A_game_whose_saves_don_t_sync_still_sends_its_play_session()
    {
        var dolphin = (await _a.Library.GetGameAsync(new GameKey("gc", "game.iso"), Ct))!;

        await _a.Sync.AfterGameAsync(dolphin, _a.Ana, DateTimeOffset.UtcNow.AddMinutes(-5), TimeSpan.FromMinutes(4), Ct);

        Assert.Equal(3, Assert.Single(_server.Plays).Rom);
    }

    [Fact]
    public async Task Time_played_elsewhere_is_the_ROM_s_sessions_on_other_devices()
    {
        await _a.Sync.AfterGameAsync(await _a.GameAsync(), _a.Ana, DateTimeOffset.UtcNow.AddHours(-3), TimeSpan.FromMinutes(30), Ct);
        await _b.Sync.AfterGameAsync(await _b.GameAsync(), _b.Ana, DateTimeOffset.UtcNow.AddHours(-2), TimeSpan.FromMinutes(45), Ct);
        _server.Plays.Add((Ana, "web-player", FZero, "2026-12-01T10:00:00Z", 15 * 60_000));

        var elsewhere = await _a.Sync.PlayedElsewhereAsync(await _a.GameAsync(), _a.Ana, Ct);
        _handler.Offline = true;
        var offline = await _a.Sync.PlayedElsewhereAsync(await _a.GameAsync(), _a.Ana, Ct);

        Assert.Equal(TimeSpan.FromMinutes(60), elsewhere);
        Assert.Null(offline);
    }

    /// <summary>Both computers find F-Zero's ROM file, whose channels are its saves' (<see cref="FakeRommSaves.Heads"/>).</summary>
    private void FindFZero()
    {
        _states.RomOf[101] = FZero;
        _a.Sync.SyncFile = _b.Sync.SyncFile = (romId, _) => Task.FromResult<int?>(romId == FZero ? 101 : null);
    }

    /// <summary>F-Zero synced here, its channel's current now a save RomM won't replace with a plain upload.</summary>
    private async Task HeldAsync(string core = "snes9x", bool hardcore = false)
    {
        FindFZero();
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _server.Heads[(Ana, FZero, "autosave")] = new(OnServer()! with { Core = core }, hardcore);
    }

    /// <summary>F-Zero's default channel's current, or null.</summary>
    private FakeRommSaves.Head? Head => _server.Heads.GetValueOrDefault((Ana, FZero, "autosave"));

    /// <summary>Lumines's save on both sides and in its record as it was synced until 2026-12-26, its zip's names from <c>SAVEDATA/</c>.</summary>
    private async Task SyncOldPspAsync()
    {
        _a.WritePsp("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(1));
        var stored = _server.Put(Ana, Lumines, "autosave", "ULUS10041.zip", Zip(("SAVEDATA/ULUS10041DATA00/DATA.BIN", Bytes(1))), "ppsspp", zipped: true);
        var record = new StoredRecord("ULUS10041.zip", stored.Md5, stored.Md5, stored.Id, stored.Md5, 1);
        await _a.Library.WriteAsync(c =>
        {
            RommSaveStore.SetRecord(c, "ana", new GameKey("psp", "lumines [ulus10041].cso"), "autosave", Lumines, record);
            return true;
        }, Ct);
    }

    /// <summary>Batocera's push of a save of several files: one zip, its slot's current.</summary>
    private void PutZip(params (string Name, byte[] Bytes)[] files) =>
        _server.Heads[(Ana, FZero, "autosave")] = new(_server.Put(Ana, FZero, "autosave", "F-Zero (USA).zip", Zip(files), "libretro", zipped: true, core: "snes9x"));

    private static byte[] Zip(params (string Name, byte[] Bytes)[] files)
    {
        using var bytes = new MemoryStream();
        using (var zip = new ZipArchive(bytes, ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, content) in files)
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write(content);
            }
        }

        return bytes.ToArray();
    }

    private async Task MakeConflictAsync()
    {
        _a.WriteSave(Bytes(1));
        await _a.AfterGameAsync();
        _a.WriteSave(Bytes(6));
        _server.Put(Ana, FZero, "autosave", "F-Zero (USA).srm", Bytes(7));
    }

    /// <summary>One computer: its data folder, library and sync, with Ana linked.</summary>
    /// <summary>Runs <paramref name="act"/> once a pass has looked at every game, before it syncs any.</summary>
    private sealed class AfterLooking(Action act) : IProgress<JobProgress>
    {
        public void Report(JobProgress value)
        {
            if (value.Phase == "looking" && value.Done == value.Total)
            {
                act();
            }
        }
    }

    private sealed class Computer : IDisposable
    {
        private readonly string _root;
        private readonly FakeHttpHandler _handler;

        private Computer(string root, FakeHttpHandler handler, LibraryService library)
        {
            _root = root;
            _handler = handler;
            Library = library;
            Sync = NewSync(null);
        }

        public LibraryService Library { get; }

        public RommSaveSync Sync { get; }

        public Profile Ana => Library.Config.Settings.Profiles.List.Single(p => p.Id == "ana");

        public string Backups => SaveBackups.Root(Path.Combine(_root, "data", "saves"), "ana");

        public static async Task<Computer> OpenAsync(string root, FakeHttpHandler handler)
        {
            foreach (var rom in (string[])["snes/F-Zero (USA).sfc", "snes/Unlinked (USA).sfc", "psp/Lumines [ULUS10041].cso", "gc/Game.iso"])
            {
                var path = Path.Combine(root, "ROMs", rom);
                Directory.CreateDirectory(Path.GetDirectoryName(path)!);
                File.WriteAllText(path, "rom");
            }

            File.WriteAllText(Path.Combine(root, "emu.exe"), "exe");
            var library = await LibraryService.OpenAsync(Load(root, true, true, "psp"), Path.Combine(root, "data"), null, Ct);
            foreach (var system in (string[])["snes", "psp", "gc"])
            {
                await library.RescanAsync(system, null, Ct);
            }

            await library.SetRommLinkAsync(new GameKey("snes", "f-zero (usa).sfc"), Server, FZero, Ct);
            await library.SetRommLinkAsync(new GameKey("psp", "lumines [ulus10041].cso"), Server, Lumines, Ct);
            await library.SetRommLinkAsync(new GameKey("gc", "game.iso"), Server, 3, Ct);
            var accounts = new RommAccounts(library, _ => null);
            await accounts.SaveAsync(new RommLinkResult(new RommAccount("ana", Server.AbsoluteUri, RommSaveSyncTests.Ana, "ana", 41, null), AnaToken), Ct);
            return new Computer(root, handler, library);
        }

        public RommSaveSync NewSync(Func<RommState>? state) =>
            new(Library, id => id == "ana" ? AnaToken : null, (_, _) => new HttpClient(_handler, disposeHandler: false)) { ServerState = state };

        public void Use(bool syncSaves = true, bool systemSync = true, string psp = "psp") => Library.Config = Load(_root, syncSaves, systemSync, psp);

        public void ManageSaves(bool manage)
        {
            var (config, profiles) = (Library.Config, Library.Config.Settings.Profiles);
            List<Profile> list = [.. profiles.List.Select(p => p.Id == "ana" ? p with { ManageSaves = manage } : p)];
            Library.Config = config with { Settings = config.Settings with { Profiles = profiles with { List = list, Current = list[0] } } };
        }

        public async Task<GameDetails> GameAsync(int rom = FZero) =>
            (await Library.GetGameAsync(rom == FZero ? new GameKey("snes", "f-zero (usa).sfc") : new GameKey("psp", "lumines [ulus10041].cso"), Ct))!;

        public async Task<SaveSyncReport> BeforeLaunchAsync(int rom = FZero) => await Sync.BeforeLaunchAsync(await GameAsync(rom), Ana, Ct);

        public async Task<SaveSyncReport> AfterGameAsync(int rom = FZero) => await Sync.AfterGameAsync(await GameAsync(rom), Ana, DateTimeOffset.UtcNow.AddHours(-1), TimeSpan.Zero, Ct);

        public async Task<GameSaveStatus> StatusAsync(int rom = FZero) => await Sync.StatusAsync(await GameAsync(rom), Ana, Ct);

        public string SavePath() => Path.Combine(_root, "data", "saves", "ana", "snes", "F-Zero (USA).srm");

        public void WriteSave(byte[] bytes)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(SavePath())!);
            File.WriteAllBytes(SavePath(), bytes);
        }

        public byte[] ReadSave() => File.ReadAllBytes(SavePath());

        public string PspPath(string relative) => Path.Combine(_root, "data", "saves", "ana", "psp", relative);

        public void WritePsp(string relative, byte[] bytes)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(PspPath(relative))!);
            File.WriteAllBytes(PspPath(relative), bytes);
        }

        /// <summary>The kept copy of these bytes of F-Zero's save, or null.</summary>
        public KeptCopy? Kept(byte[] bytes) => SaveBackups.Find(Backups, "snes", "F-Zero (USA).srm", SaveFiles.Md5(bytes));

        public void Dispose()
        {
            Sync.Dispose();
            Library.Dispose();
        }

        private static AppConfig Load(string root, bool syncSaves, bool systemSync, string psp)
        {
            var exe = Path.Combine(root, "emu.exe");
            var result = new ConfigLoader().Load(new ConfigSources
            {
                HomeDir = root,
                ConfigDir = Path.Combine(root, "config"),
                Settings = new ConfigFile("settings.toml", $"""
                    [paths]
                    rom_root = '{Path.Combine(root, "ROMs")}'

                    [romm]
                    url = '{Server}'
                    sync_saves = {(syncSaves ? "true" : "false")}

                    [profiles]
                    current = "ana"

                    [profiles.ana]
                    name = "Ana"
                    role = "admin"

                    [profiles.ben]
                    name = "Ben"
                    """),
                Systems = new ConfigFile("systems.toml", $"""
                    [systems.snes]
                    emulator = "ra"
                    romm_sync = {(systemSync ? "true" : "false")}

                    [systems.psp]
                    emulator = "{psp}"

                    [systems.gc]
                    emulator = "dolphin"
                    """),
                Emulators = new ConfigFile("emulators.toml", $"""
                    [emulators.ra]
                    name = "RetroArch"
                    executable = '{exe}'
                    core = '{Path.Combine(root, "cores", "snes9x_libretro.dll")}'
                    args = ["{"{rom}"}"]
                    saves = "retroarch"

                    [emulators.psp]
                    name = "PPSSPP"
                    executable = '{exe}'
                    args = ["{"{rom}"}"]
                    saves = "ppsspp"

                    [emulators.ra-psp]
                    name = "RetroArch: PPSSPP"
                    executable = '{exe}'
                    core = '{Path.Combine(root, "cores", "ppsspp_libretro.dll")}'
                    args = ["{"{rom}"}"]
                    saves = "retroarch"

                    [emulators.dolphin]
                    name = "Dolphin"
                    executable = '{exe}'
                    args = ["{"{rom}"}"]
                    saves = "dolphin"
                    """),
                FileExists = null,
            });
            Assert.False(result.HasErrors, string.Join('\n', result.Diagnostics));
            return result.Config;
        }
    }
}
