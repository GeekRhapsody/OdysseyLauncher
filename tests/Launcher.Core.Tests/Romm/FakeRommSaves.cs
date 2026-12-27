using System.Net;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// RomM 5.5's save sync as recorded from the owner's server (docs/romm-api.md, "Save sync"), in memory, on a
/// <see cref="FakeHttpHandler"/>: devices by hostname, negotiation (each slot's current save, as RomM answers it),
/// uploads adding a version to a slot with RomM's time tag, downloads and sessions. Saves are kept by user, as RomM keeps
/// them; a test sets <see cref="UserOf"/>'s tokens.
/// </summary>
internal sealed class FakeRommSaves
{
    private readonly Lock _lock = new();
    private int _nextSave = 100;
    private int _nextSession = 1;

    public FakeRommSaves(FakeHttpHandler handler)
    {
        handler
            .OnAsync("POST", At("/api/devices"), (r, ct) => AnswerAsync(() => Register(r), ct))
            .OnAsync("POST", At("/api/sync/negotiate"), (r, ct) => AnswerAsync(() => Negotiate(r), ct))
            .OnAsync("GET", At("/api/saves"), (r, ct) => AnswerAsync(() => List(r), ct))
            .OnAsync("POST", At("/api/saves"), (r, ct) => AnswerAsync(() => Upload(r), ct))
            .OnAsync("GET", u => u.AbsolutePath.StartsWith("/api/saves/", StringComparison.Ordinal) && u.AbsolutePath.EndsWith("/content", StringComparison.Ordinal),
                (r, ct) => AnswerAsync(() => Download(r), ct))
            .OnAsync("POST", u => u.AbsolutePath.StartsWith("/api/sync/sessions/", StringComparison.Ordinal), (r, ct) => AnswerAsync(() => Complete(r), ct))
            .OnAsync("POST", At("/api/play-sessions"), (r, ct) => AnswerAsync(() => AddPlays(r), ct))
            .OnAsync("GET", At("/api/play-sessions"), (r, ct) => AnswerAsync(() => ListPlays(r), ct));
    }

    /// <summary>A save on the server: one version in a slot.</summary>
    public sealed record Stored(int Id, int User, int RomId, string Slot, string Emulator, string FileName, byte[] Bytes, string Md5, string? Core = null);

    /// <summary>The user each token belongs to (a profile's own).</summary>
    public Dictionary<string, int> UserOf { get; } = [];

    /// <summary>Every version ever uploaded, oldest first (RomM keeps them in the slot's channel).</summary>
    public List<Stored> Saves { get; } = [];

    public Dictionary<string, string> Devices { get; } = [];

    /// <summary>The save each slot's channel holds as its current, by a test (or a snapshot push): RomM then offers it, not the newest version.</summary>
    public Dictionary<(int User, int RomId, string Slot), Head> Heads { get; } = [];

    /// <summary>A channel's current: its save, and whether it's hardcore, when RomM leaves plain uploads out of it.</summary>
    public sealed record Head(Stored Save, bool IsHardcore = false, string? Device = null);

    /// <summary>The saves each device holds as it last sent or fetched them, which RomM leaves out when they aren't listed.</summary>
    private readonly HashSet<(string Device, int Save)> _held = [];

    /// <summary>The device that uploaded each save.</summary>
    private readonly Dictionary<int, string> _origins = [];

    /// <summary>A file name RomM refuses (422), as it does a save it can't store.</summary>
    public string? Refuses { get; set; }

    /// <summary>The channel a save's slot files into, by id.</summary>
    public static string ChannelId(int romId, string slot) => $"saves-{romId}-{slot}";

    public int Completed { get; private set; }

    /// <summary>The play sessions RomM has, by user: their device, ROM, start and length.</summary>
    public List<(int User, string Device, int Rom, string Start, long Ms)> Plays { get; } = [];

    /// <summary>Made to answer slowly (a slow server), for the time limits.</summary>
    public TimeSpan Delay { get; set; }

    /// <summary>Puts a save on the server as another device would have: a new version in its slot.</summary>
    public Stored Put(int user, int romId, string slot, string fileName, byte[] bytes, string emulator = "retroarch", bool zipped = false, string? core = null)
    {
        lock (_lock)
        {
            var stem = Path.GetFileNameWithoutExtension(fileName);
            var tagged = $"{stem} [2026-12-13_22-{Saves.Count:00}-00-000]{Path.GetExtension(fileName)}";
            var stored = new Stored(_nextSave++, user, romId, slot, emulator, tagged, bytes, SaveFiles.HashOf(bytes, zipped), core);
            Saves.Add(stored);
            return stored;
        }
    }

    /// <summary>The slot's current save (its newest version), or null.</summary>
    public Stored? Current(int user, int romId, string slot)
    {
        lock (_lock)
        {
            return Saves.LastOrDefault(s => s.User == user && s.RomId == romId && s.Slot == slot);
        }
    }

    private static Func<Uri, bool> At(string path) => uri => uri.AbsolutePath == path;

    /// <summary>Answers after <see cref="Delay"/>, which the client abandons as it would a slow server's.</summary>
    private async Task<HttpResponseMessage> AnswerAsync(Func<HttpResponseMessage> answer, CancellationToken cancellationToken)
    {
        if (Delay > TimeSpan.Zero)
        {
            await Task.Delay(Delay, cancellationToken);
        }

        lock (_lock)
        {
            return answer();
        }
    }

    private int User(RecordedRequest request) => UserOf[request.Authorization!["Bearer ".Length..]];

    private HttpResponseMessage Register(RecordedRequest request)
    {
        var hostname = JsonNode.Parse(request.Body!)!["hostname"]!.GetValue<string>();
        var key = $"{User(request)}:{hostname}";
        var created = !Devices.ContainsKey(key);
        if (created)
        {
            Devices[key] = $"device-{Devices.Count + 1}";
        }

        return FakeHttpHandler.Json($$"""{"device_id": "{{Devices[key]}}", "name": "x", "created_at": "2026-12-13T22:07:54+00:00"}""", created ? HttpStatusCode.Created : HttpStatusCode.OK);
    }

    private HttpResponseMessage Negotiate(RecordedRequest request)
    {
        var body = JsonNode.Parse(request.Body!)!;
        var user = User(request);
        if (!Devices.ContainsValue(body["device_id"]!.GetValue<string>()))
        {
            return FakeHttpHandler.Json("""{"detail": "Device not found"}""", HttpStatusCode.NotFound);
        }

        var romIds = body["rom_ids"] is JsonArray ids ? ids.Select(i => i!.GetValue<int>()).ToHashSet() : null;
        var emulators = body["emulators"] is JsonArray e ? e.Select(i => i!.GetValue<string>()).ToHashSet() : null;
        var client = body["saves"]!.AsArray().Select(s => (Rom: s!["rom_id"]!.GetValue<int>(), Slot: s["slot"]!.GetValue<string>(), Name: s["file_name"]!.GetValue<string>(), Hash: s["content_hash"]!.GetValue<string>())).ToList();
        var current = Saves.Where(s => s.User == user && (romIds is null || romIds.Contains(s.RomId) || client.Any(c => c.Rom == s.RomId)) && (emulators is null || emulators.Contains(s.Emulator)))
            .GroupBy(s => (s.RomId, s.Slot)).Select(g => g.Last()).Where(s => !Heads.ContainsKey((user, s.RomId, s.Slot)))
            .Concat(Heads.Where(h => h.Key.User == user && (romIds is null || romIds.Contains(h.Key.RomId)) && (emulators is null || emulators.Contains(h.Value.Save.Emulator))).Select(h => h.Value.Save))
            .ToList();
        var device = body["device_id"]!.GetValue<string>();
        var restore = body["restore_unlisted"]?.GetValue<bool>() ?? false;
        current.RemoveAll(s => !restore && _held.Contains((device, s.Id)) && !client.Any(c => c.Rom == s.RomId && c.Slot == s.Slot));
        var operations = new JsonArray();
        foreach (var save in current)
        {
            var mine = client.FirstOrDefault(c => c.Rom == save.RomId && c.Slot == save.Slot);
            var operation = Operation(mine.Name is null ? "download" : mine.Hash == save.Md5 ? "no_op" : "upload", save.RomId, save.Id, save.FileName, save.Slot, save.Emulator, save.Md5);
            operation["server_updated_at"] = TimeOf(save);
            operations.Add(operation);
        }

        foreach (var (rom, slot, name, _) in client.Where(c => !current.Any(s => s.RomId == c.Rom && s.Slot == c.Slot)))
        {
            operations.Add(Operation("upload", rom, null, name, slot, null, null));
        }

        return FakeHttpHandler.Json(new JsonObject { ["session_id"] = _nextSession++, ["operations"] = operations }.ToJsonString());
    }

    private static JsonObject Operation(string action, int rom, int? id, string name, string slot, string? emulator, string? hash) => new()
    {
        ["action"] = action, ["rom_id"] = rom, ["save_id"] = id, ["file_name"] = name, ["slot"] = slot, ["emulator"] = emulator,
        ["reason"] = "fake", ["server_content_hash"] = hash,
    };

    /// <summary>Every version, whoever wrote it, without its core, as RomM lists them.</summary>
    private HttpResponseMessage List(RecordedRequest request) =>
        FakeHttpHandler.Json(JsonSerializer.Serialize(Saves.Where(s => s.User == User(request) && (request.Query("rom_id") is not { } rom || rom == $"{s.RomId}")).Select(s => new
        {
            id = s.Id, rom_id = s.RomId, file_name = s.FileName, slot = s.Slot, emulator = s.Emulator, content_hash = s.Md5, updated_at = TimeOf(s), origin_device_id = _origins.GetValueOrDefault(s.Id),
        })));

    /// <summary>When a save was stored, as RomM says it: its tag's time.</summary>
    public static string? TimeOf(Stored save) =>
        SyncedSaves.TimeOfTag(save.FileName)?.ToString("yyyy-MM-ddTHH:mm:sszzz", System.Globalization.CultureInfo.InvariantCulture);

    private HttpResponseMessage Upload(RecordedRequest request)
    {
        var bytes = FilePart(request.BodyBytes!);
        var name = Encoding.UTF8.GetString(request.BodyBytes!).Split("filename=", 2)[1].Split(['\r', ';'], 2)[0].Trim('"');
        if (name == Refuses)
        {
            return FakeHttpHandler.Json("""{"detail": "it can't be stored"}""", HttpStatusCode.UnprocessableEntity);
        }

        var zipped = name.EndsWith(".zip", StringComparison.Ordinal);
        var stored = Put(User(request), int.Parse(request.Query("rom_id")!, System.Globalization.CultureInfo.InvariantCulture), request.Query("slot")!,
            name, bytes, request.Query("emulator")!, zipped, request.Query("core"));
        _held.Add((request.Query("device_id")!, stored.Id));
        _origins[stored.Id] = request.Query("device_id")!;
        var slot = (stored.User, stored.RomId, stored.Slot);
        if (Heads.TryGetValue(slot, out var head) && !head.IsHardcore && MayLoad(head.Save, stored))
        {
            Heads[slot] = new Head(stored);
        }

        return FakeHttpHandler.Json(JsonSerializer.Serialize(new
        {
            id = stored.Id, rom_id = stored.RomId, file_name = stored.FileName, slot = stored.Slot, emulator = stored.Emulator,
            content_hash = request.Query("content_hash") ?? stored.Md5, file_size_bytes = bytes.Length, channel_id = ChannelId(stored.RomId, stored.Slot),
        }));
    }

    /// <summary>RomM's <c>may_load</c>: whether an upload's emulator loads the slot's current, by core when both name one.</summary>
    private static bool MayLoad(Stored current, Stored upload) =>
        current.Core is not null && upload.Core is not null ? current.Core == upload.Core : current.Emulator == upload.Emulator;

    private HttpResponseMessage Download(RecordedRequest request)
    {
        var id = int.Parse(request.Uri.Segments[3].TrimEnd('/'), System.Globalization.CultureInfo.InvariantCulture);
        if (request.Query("optimistic") is null)
        {
            _held.Add((request.Query("device_id")!, id));
        }

        return Saves.FirstOrDefault(s => s.Id == id) is { } save
            ? FakeHttpHandler.Bytes(save.Bytes, "application/octet-stream")
            : FakeHttpHandler.Json("""{"detail": "not found"}""", HttpStatusCode.NotFound);
    }

    private HttpResponseMessage Complete(RecordedRequest request)
    {
        Completed++;
        return FakeHttpHandler.Json("""{"session": {"id": 1, "status": "COMPLETED"}, "play_session_ingest": null}""");
    }

    private HttpResponseMessage AddPlays(RecordedRequest request)
    {
        var body = JsonNode.Parse(request.Body!)!;
        var device = body["device_id"]!.GetValue<string>();
        var (created, skipped) = (0, 0);
        foreach (var play in body["sessions"]!.AsArray())
        {
            var entry = (User(request), device, play!["rom_id"]!.GetValue<int>(), play["start_time"]!.ToString(), play["duration_ms"]!.GetValue<long>());
            if (Plays.Contains(entry))
            {
                skipped++;
                continue;
            }

            Plays.Add(entry);
            created++;
        }

        return FakeHttpHandler.Json($$"""{"results": [], "created_count": {{created}}, "skipped_count": {{skipped}}}""");
    }

    private HttpResponseMessage ListPlays(RecordedRequest request)
    {
        var rom = int.Parse(request.Query("rom_id")!, System.Globalization.CultureInfo.InvariantCulture);
        var user = User(request);
        var list = new JsonArray();
        foreach (var play in Plays.Where(p => p.User == user && p.Rom == rom))
        {
            list.Add(new JsonObject { ["id"] = list.Count + 1, ["device_id"] = play.Device, ["rom_id"] = play.Rom, ["duration_ms"] = play.Ms });
        }

        return FakeHttpHandler.Json(list.ToJsonString());
    }

    /// <summary>The multipart body's file part (<c>saveFile</c>): its bytes between the headers' blank line and the next boundary.</summary>
    private static byte[] FilePart(byte[] body)
    {
        var text = Encoding.Latin1.GetString(body);
        var boundary = text[..text.IndexOf("\r\n", StringComparison.Ordinal)];
        var part = text.IndexOf("name=saveFile", StringComparison.Ordinal);
        var start = text.IndexOf("\r\n\r\n", part, StringComparison.Ordinal) + 4;
        var end = text.IndexOf("\r\n" + boundary, start, StringComparison.Ordinal);
        return body[start..end];
    }
}
