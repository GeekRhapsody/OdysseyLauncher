using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using Launcher.Core.Library;
using Launcher.Core.Romm;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>Downloading a RomM game (A5 RomM, "Downloading"): resumed, checked, and never over a file.</summary>
public sealed class RommDownloaderTests : IDisposable
{
    private const string Token = "rmm_test";
    private const string Tag = "\"v1\"";
    private static readonly Uri Server = new("http://romm.test:8080/");
    private static readonly byte[] Data = [.. Enumerable.Range(0, 1000).Select(i => (byte)(i * 7))];
    private static readonly RommPlatform Snes = new() { Id = 1, Slug = "snes", FsSlug = "Nintendo SNES" };

    private readonly TempDir _dir = new();
    private readonly FakeHttpHandler _handler = new();
    private readonly string _folder;

    public RommDownloaderTests()
    {
        _folder = _dir.Combine("ROMs", "snes");
        _handler.On("GET", u => u.AbsolutePath.StartsWith("/api/roms/1/content/", StringComparison.Ordinal), r => Serve(r, Data));
    }

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private string Target => Path.Combine(_folder, "F-Zero (USA).sfc");

    public void Dispose() => _dir.Dispose();

    private static RommRom Rom(string? sha1 = null) => new()
    {
        Id = 1, PlatformId = 1, FsName = "F-Zero (USA).sfc", FullPath = "roms/Nintendo SNES/F-Zero (USA).sfc", HasSimpleSingleFile = true,
        FsSizeBytes = Data.Length, Sha1Hash = sha1 ?? Convert.ToHexString(SHA1.HashData(Data)).ToLowerInvariant(),
    };

    private GameDetails Game(string relPath = "F-Zero (USA).sfc") =>
        new(new GameKey("snes", relPath.ToLowerInvariant()), 1, _folder, relPath, Path.Combine(_folder, relPath), "F-Zero",
            null, null, null, null, null, Data.Length, false, false, null) { Remote = true, RommId = 1 };

    /// <summary>The file, or the rest of it from a range asked for with the file's ETag; the whole file otherwise.</summary>
    private static HttpResponseMessage Serve(RecordedRequest request, byte[] data)
    {
        var from = request.RangeFrom is { } start && request.IfRange == Tag ? start : 0;
        var response = new HttpResponseMessage(from > 0 ? HttpStatusCode.PartialContent : HttpStatusCode.OK)
        {
            Content = new ByteArrayContent(data, (int)from, data.Length - (int)from),
        };
        response.Headers.ETag = EntityTagHeaderValue.Parse(Tag);
        if (from > 0)
        {
            response.Content.Headers.ContentRange = new ContentRangeHeaderValue(from, data.Length - 1, data.Length);
        }

        return response;
    }

    private Task Download(RommDownloadPlan plan, CancellationToken? cancellation = null) =>
        RommDownloader.DownloadAsync(plan, new HttpClient(_handler, disposeHandler: false), Server, Token, TimeProvider.System, null, cancellation ?? Ct);

    [Fact]
    public async Task A_game_arrives_whole_checked_and_in_its_place_with_nothing_left_beside_it()
    {
        var plan = RommDownloader.Plan(Game(), Rom(), Snes);
        await Download(plan);

        Assert.Equal((null, Data.Length, 0L), (plan.Refusal, plan.TotalBytes, plan.DoneBytes));
        Assert.Equal(Data, await File.ReadAllBytesAsync(Target, Ct));
        Assert.Equal(["F-Zero (USA).sfc"], Directory.GetFiles(_folder).Select(Path.GetFileName));
        var request = Assert.Single(_handler.Requests);
        Assert.Equal(("/api/roms/1/content/F-Zero%20%28USA%29.sfc", "", "Bearer " + Token), (request.Uri.AbsolutePath, request.Uri.Query, request.Authorization));
    }

    [Fact]
    public async Task A_stopped_download_carries_on_from_its_part()
    {
        Directory.CreateDirectory(_folder);
        await File.WriteAllBytesAsync(Target + RommDownloader.PartSuffix, Data[..400], Ct);
        await File.WriteAllTextAsync(Target + RommDownloader.TagSuffix, Tag, Ct);

        var plan = RommDownloader.Plan(Game(), Rom(), Snes);
        await Download(plan);

        Assert.Equal(400, plan.DoneBytes);
        Assert.Equal((400L, Tag), (_handler.Requests.Single().RangeFrom, _handler.Requests.Single().IfRange));
        Assert.Equal(Data, await File.ReadAllBytesAsync(Target, Ct));
    }

    [Fact]
    public async Task The_part_of_a_file_that_has_changed_since_is_started_again()
    {
        Directory.CreateDirectory(_folder);
        await File.WriteAllBytesAsync(Target + RommDownloader.PartSuffix, new byte[400], Ct);
        await File.WriteAllTextAsync(Target + RommDownloader.TagSuffix, "\"v0\"", Ct);

        await Download(RommDownloader.Plan(Game(), Rom(), Snes));

        Assert.Equal(Data, await File.ReadAllBytesAsync(Target, Ct));
        Assert.False(File.Exists(Target + RommDownloader.TagSuffix));
    }

    [Fact]
    public async Task A_file_that_isnt_what_RomM_says_is_thrown_away()
    {
        var plan = RommDownloader.Plan(Game(), Rom(sha1: new string('0', 40)), Snes);

        var failure = await Assert.ThrowsAsync<RommDownloadException>(() => Download(plan));

        Assert.Contains("SHA1", failure.Message, StringComparison.Ordinal);
        Assert.Empty(Directory.GetFiles(_folder));
    }

    [Fact]
    public async Task A_zip_is_checked_by_its_size_alone_as_RomMs_hash_is_of_the_game_inside_it()
    {
        byte[] zip = [0x50, 0x4B, 0x03, 0x04, .. Data[4..]];
        _handler.On("GET", u => u.AbsolutePath.StartsWith("/api/roms/1/content/", StringComparison.Ordinal), r => Serve(r, zip));

        await Download(RommDownloader.Plan(Game(), Rom(sha1: new string('0', 40)), Snes));

        Assert.Equal(zip, await File.ReadAllBytesAsync(Target, Ct));
    }

    [Fact]
    public async Task Another_file_where_the_game_goes_is_never_replaced_and_the_same_file_isnt_downloaded_again()
    {
        Directory.CreateDirectory(_folder);
        await File.WriteAllBytesAsync(Target, new byte[10], Ct);
        var other = RommDownloader.Plan(Game(), Rom(), Snes);

        await File.WriteAllBytesAsync(Target, Data, Ct);
        var same = RommDownloader.Plan(Game(), Rom(), Snes);
        await Download(same);

        Assert.Contains("never replaces", other.Refusal, StringComparison.Ordinal);
        Assert.Equal((null, Data.Length), (same.Refusal, same.DoneBytes));
        Assert.Empty(_handler.Requests);
    }

    [Fact]
    public void A_path_from_the_server_that_leads_out_of_the_ROM_folder_is_refused()
    {
        var rom = Rom() with
        {
            HasSimpleSingleFile = false, HasMultipleFiles = true,
            Files = [new RommFile { Id = 9, FileName = "evil.bin", FullPath = "roms/Nintendo SNES/Game/../../../evil.bin", FileSizeBytes = 1 }],
        };

        Assert.Contains("leads out of", RommDownloader.Plan(Game("Game/Game.m3u"), rom, Snes).Refusal, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_folder_games_files_come_one_at_a_time_each_by_its_id()
    {
        byte[] playlist = "Game (Disc 1).chd\n"u8.ToArray();
        _handler.On("GET", u => u.Query == "?file_ids=11", r => Serve(r, playlist));
        var rom = Rom() with
        {
            FsName = "Game", FullPath = "roms/Nintendo SNES/Game", HasSimpleSingleFile = false, HasMultipleFiles = true, Sha1Hash = null,
            Files =
            [
                new RommFile { Id = 10, FileName = "Game (Disc 1).chd", FullPath = "roms/Nintendo SNES/Game/Game (Disc 1).chd", FileSizeBytes = Data.Length },
                new RommFile { Id = 11, FileName = "Game.m3u", FullPath = "roms/Nintendo SNES/Game/Game.m3u", FileSizeBytes = playlist.Length },
            ],
        };

        var plan = RommDownloader.Plan(Game("Game/Game.m3u"), rom, Snes);
        await Download(plan);

        Assert.Equal(Data.Length + playlist.Length, plan.TotalBytes);
        Assert.Equal(["?file_ids=10", "?file_ids=11"], _handler.Requests.Select(r => r.Uri.Query));
        Assert.Equal(Data, await File.ReadAllBytesAsync(Path.Combine(_folder, "Game", "Game (Disc 1).chd"), Ct));
        Assert.Equal(playlist, await File.ReadAllBytesAsync(Path.Combine(_folder, "Game", "Game.m3u"), Ct));
    }

    [Fact]
    public async Task A_cancelled_download_keeps_what_arrived_for_next_time()
    {
        var stalled = new StallingStream(Data[..300]);
        _handler.On("GET", u => u.AbsolutePath.StartsWith("/api/roms/1/content/", StringComparison.Ordinal), _ =>
        {
            var response = new HttpResponseMessage(HttpStatusCode.OK) { Content = new StreamContent(stalled) };
            response.Headers.ETag = EntityTagHeaderValue.Parse(Tag);
            return response;
        });
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(Ct);

        var download = Download(RommDownloader.Plan(Game(), Rom(), Snes), cancel.Token);
        await stalled.Waiting.WaitAsync(Ct);
        await cancel.CancelAsync();

        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => download);
        Assert.Equal(300, new FileInfo(Target + RommDownloader.PartSuffix).Length);
        Assert.Equal(Tag, await File.ReadAllTextAsync(Target + RommDownloader.TagSuffix, Ct));
        Assert.False(File.Exists(Target));
    }

    [Fact]
    public async Task A_refused_token_says_so()
    {
        _handler.On("GET", u => u.AbsolutePath.StartsWith("/api/roms/1/content/", StringComparison.Ordinal),
            _ => FakeHttpHandler.Json("""{"detail": "Forbidden"}""", HttpStatusCode.Forbidden));

        var failure = await Assert.ThrowsAsync<RommDownloadException>(() => Download(RommDownloader.Plan(Game(), Rom(), Snes)));

        Assert.Contains("refused the token", failure.Message, StringComparison.Ordinal);
    }

    /// <summary>A body that gives its bytes, then waits until it's cancelled, as a download over a stalled network does.</summary>
    private sealed class StallingStream(byte[] first) : Stream
    {
        private readonly TaskCompletionSource _waiting = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private bool _given;

        /// <summary>Done once the first bytes have been read and the next read is waiting.</summary>
        public Task Waiting => _waiting.Task;

        public override bool CanRead => true;

        public override bool CanSeek => false;

        public override bool CanWrite => false;

        public override long Length => throw new NotSupportedException();

        public override long Position
        {
            get => throw new NotSupportedException();
            set => throw new NotSupportedException();
        }

        public override async ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken cancellationToken = default)
        {
            if (!_given)
            {
                _given = true;
                first.CopyTo(buffer);
                return first.Length;
            }

            _waiting.TrySetResult();
            await Task.Delay(Timeout.Infinite, cancellationToken);
            return 0;
        }

        public override Task<int> ReadAsync(byte[] buffer, int offset, int count, CancellationToken cancellationToken) =>
            ReadAsync(buffer.AsMemory(offset, count), cancellationToken).AsTask();

        public override int Read(byte[] buffer, int offset, int count) => throw new NotSupportedException();

        public override void Flush()
        {
        }

        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();

        public override void SetLength(long value) => throw new NotSupportedException();

        public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();
    }
}
