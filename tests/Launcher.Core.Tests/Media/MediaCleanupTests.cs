using Launcher.Core.Media;
using Launcher.Core.Tests.Scraping;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Media;

public sealed class MediaCleanupTests : IDisposable
{
    private static readonly DateTimeOffset Now = new(2026, 12, 1, 14, 32, 10, TimeSpan.Zero);
    private static readonly DateTime Modified = new(2021, 5, 6, 7, 8, 9, DateTimeKind.Utc);
    private readonly TempDir _dir = new();
    private readonly ListLog _log = new();

    private string MediaDir => _dir.Combine("media");

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public void Dispose() => _dir.Dispose();

    private string Media(string relPath) => _dir.File("media/" + relPath, "art", Modified);

    private IReadOnlyList<MediaCleanupFile> Find(string systemId, params string[] keepKeys) =>
        MediaCleanup.Find(MediaDir, systemId, keepKeys, [], Ct);

    private MediaCleanupResult Run(IReadOnlyList<MediaCleanupFile> files, MediaCleanupAction action, CancellationToken? cancel = null) =>
        MediaCleanup.Run(MediaDir, files, action, Now, _log, null, cancel ?? Ct);

    [Fact]
    public void Find_lists_only_files_in_a_kinds_folder_that_no_game_would_use()
    {
        Media("snes/covers/Gone.png");
        Media("snes/covers/Kept.png");             // the game's name without the ROM's extension
        Media("snes/covers/Also Kept.sfc.jpg");    // the game's whole name
        Media("snes/covers/CASE KEPT.WEBP");       // match keys ignore case, as the scan's do
        Media("snes/covers/Sub/Deep.png");
        Media("snes/covers/Sub/Deep Gone.png");
        Media("snes/covers/Strange.gif");          // not a format the scan indexes
        Media("snes/videos/Gone.mp4");
        Media("snes/videos/Gone.png");             // not the videos folder's format
        Media("snes/manuals/Gone.pdf");
        Media("snes/models/Gone.glb");
        Media("snes/fanart/Gone.png");             // ES-DE's folder: never the launcher's
        Media("snes/Loose.png");
        Media("megadrive/covers/Gone.png");        // another system

        var files = Find("snes", "kept.sfc", "also kept.sfc", "case kept.sfc", "sub/deep.sfc");

        Assert.Equal(
            ["media/snes/covers/Gone.png", "media/snes/covers/Sub/Deep Gone.png", "media/snes/videos/Gone.mp4", "media/snes/manuals/Gone.pdf", "media/snes/models/Gone.glb"],
            files.Select(f => f.Path));
        Assert.Equal(["cover", "cover", "video", "manual", "model"], files.Select(f => f.Kind));
        Assert.Equal("sub/deep gone", files[1].MatchKey);
        Assert.All(files, f => Assert.Equal(3, f.SizeBytes));
    }

    [Fact]
    public void Find_never_looks_in_the_archive_or_in_a_system_with_no_folder()
    {
        Media(MediaCleanup.ArchiveFolderName + "/2026-01-01 10.00/snes/covers/Old.png");

        Assert.Empty(Find("snes"));
        Assert.Empty(Find(MediaCleanup.ArchiveFolderName));
    }

    [Fact]
    public void Archiving_moves_each_file_under_a_dated_folder_keeping_its_path_and_time()
    {
        Media("snes/covers/Gone.png");
        Media("snes/covers/Sub/Deep Gone.png");
        Media("snes/covers/Kept.png");
        Media("snes/videos/Gone.mp4");
        Media("psx/manuals/Gone.pdf");
        var files = Find("snes", "kept.sfc").Concat(Find("psx")).ToList();

        var result = Run(files, MediaCleanupAction.Archive);

        // Named by the time it's given, the caller's local time.
        var run = _dir.Combine("media", "Archived media", "2026-12-01 14.32");
        Assert.Equal(new MediaCleanupResult(MediaCleanupAction.Archive, 4, 0, 0, 0, run, false), result);
        foreach (var path in new[] { "snes/covers/Gone.png", "snes/covers/Sub/Deep Gone.png", "snes/videos/Gone.mp4", "psx/manuals/Gone.pdf" })
        {
            Assert.False(File.Exists(MediaFolder.FullPath(MediaDir, "media/" + path)), path);
            var archived = MediaFolder.FullPath(run, "media/" + path);
            Assert.True(File.Exists(archived), path);
            Assert.Equal(Modified, File.GetLastWriteTimeUtc(archived));
        }

        Assert.True(File.Exists(_dir.Combine("media", "snes", "covers", "Kept.png")));

        // The folders it emptied go, but not the system's folder, and not a folder with a file left in it.
        Assert.False(Directory.Exists(_dir.Combine("media", "snes", "covers", "Sub")));
        Assert.False(Directory.Exists(_dir.Combine("media", "snes", "videos")));
        Assert.True(Directory.Exists(_dir.Combine("media", "snes", "covers")));
        Assert.True(Directory.Exists(_dir.Combine("media", "psx")));
        Assert.False(Directory.Exists(_dir.Combine("media", "psx", "manuals")));
        Assert.Contains("Info: Archived: media/snes/covers/Gone.png", _log.Lines);
    }

    [Fact]
    public void A_second_run_in_the_same_minute_gets_a_folder_of_its_own()
    {
        Media("snes/covers/First.png");
        var first = Run(Find("snes"), MediaCleanupAction.Archive);
        Media("snes/covers/Second.png");

        var second = Run(Find("snes"), MediaCleanupAction.Archive);

        Assert.Equal(first.ArchiveFolder + " (2)", second.ArchiveFolder);
        Assert.True(File.Exists(Path.Combine(second.ArchiveFolder!, "snes", "covers", "Second.png")));
        Assert.True(File.Exists(Path.Combine(first.ArchiveFolder!, "snes", "covers", "First.png")));
    }

    [Fact]
    public void Deleting_removes_the_files_read_only_ones_too_and_counts_those_already_gone()
    {
        Media("snes/covers/Gone.png");
        var readOnly = Media("snes/screenshots/Gone.png");
        File.SetAttributes(readOnly, FileAttributes.ReadOnly);
        var vanishing = Media("snes/logos/Gone.png");
        var files = Find("snes");
        File.Delete(vanishing);

        var result = Run(files, MediaCleanupAction.Delete);

        Assert.Equal(new MediaCleanupResult(MediaCleanupAction.Delete, 2, 0, 1, 0, null, false), result);
        Assert.False(File.Exists(readOnly));
        Assert.False(Directory.Exists(_dir.Combine("media", "snes", "covers")));
        Assert.True(Directory.Exists(_dir.Combine("media", "snes")));
        Assert.False(Directory.Exists(_dir.Combine("media", MediaCleanup.ArchiveFolderName)));
        Assert.Contains("Info: Deleted: media/snes/covers/Gone.png", _log.Lines);
    }

    [Fact]
    public void A_file_in_use_is_counted_and_logged_and_the_rest_carry_on()
    {
        Assert.SkipUnless(OperatingSystem.IsWindows(), "Only Windows refuses to delete or move a file another program has open.");
        var locked = Media("snes/covers/A Locked.png");
        Media("snes/covers/B Free.png");
        var files = Find("snes");

        MediaCleanupResult result;
        using (new FileStream(locked, FileMode.Open, FileAccess.Read, FileShare.None))
        {
            result = Run(files, MediaCleanupAction.Delete);
        }

        Assert.Equal((1, 1), (result.Done, result.Failed));
        Assert.True(File.Exists(locked));
        Assert.Contains(_log.Lines, l => l.StartsWith("Warning: Not deleted: media/snes/covers/A Locked.png: ", StringComparison.Ordinal));
    }

    [Fact]
    public void Archiving_nothing_leaves_no_archive_folder()
    {
        var gone = Media("snes/covers/Gone.png");
        var files = Find("snes");
        File.Delete(gone);

        var result = Run(files, MediaCleanupAction.Archive);

        Assert.Equal((0, 1, (string?)null), (result.Done, result.Gone, result.ArchiveFolder));
        Assert.False(Directory.Exists(_dir.Combine("media", MediaCleanup.ArchiveFolderName)));
    }

    [Fact]
    public void Stopping_keeps_what_was_done_and_leaves_the_rest()
    {
        Media("snes/covers/A.png");
        Media("snes/covers/B.png");
        Media("snes/covers/C.png");
        using var cancel = new CancellationTokenSource();
        var progress = new SyncProgress(p =>
        {
            if (p.Files == 1)
            {
                cancel.Cancel();
            }
        });

        var result = MediaCleanup.Run(MediaDir, Find("snes"), MediaCleanupAction.Delete, Now, _log, progress, cancel.Token);

        Assert.True(result.Cancelled);
        Assert.Equal(1, result.Done);
        Assert.False(File.Exists(_dir.Combine("media", "snes", "covers", "A.png")));
        Assert.True(File.Exists(_dir.Combine("media", "snes", "covers", "B.png")));
        Assert.True(File.Exists(_dir.Combine("media", "snes", "covers", "C.png")));
    }

    /// <summary>Reports on the caller's thread (Progress&lt;T&gt; posts to the thread pool).</summary>
    private sealed class SyncProgress(Action<MediaMoveProgress> report) : IProgress<MediaMoveProgress>
    {
        public void Report(MediaMoveProgress value) => report(value);
    }
}
