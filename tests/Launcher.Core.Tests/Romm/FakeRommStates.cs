using System.Net;
using System.Text;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Romm;

/// <summary>
/// RomM 5.5's channels and snapshots as recorded from the owner's server (docs/romm-api.md, "Savestates"), in memory, on
/// a <see cref="FakeHttpHandler"/>: each user's default channel on a ROM file, its snapshots' banks (core → slot →
/// state), a push that names every slot of its core (a slot left out is deleted) and is refused (409, with the current)
/// when it's stale, unchanged states kept by RomM's hash, and state downloads. Users are <see cref="FakeRommSaves.UserOf"/>'s.
/// </summary>
internal sealed partial class FakeRommStates
{
    private readonly Lock _lock = new();
    private readonly FakeRommSaves _saves;
    private readonly Dictionary<(int User, int File), Channel> _channels = [];
    private readonly List<State> _states = [];
    private int _nextSnapshot = 500;
    private int _nextState = 900;

    public FakeRommStates(FakeHttpHandler handler, FakeRommSaves saves)
    {
        _saves = saves;
        handler
            .On("GET", u => u.AbsolutePath == "/api/channels", Channels)
            .On("POST", u => u.AbsolutePath == "/api/snapshots", Push)
            .On("GET", u => u.AbsolutePath.StartsWith("/api/states/", StringComparison.Ordinal) && u.AbsolutePath.EndsWith("/content", StringComparison.Ordinal), Download)
            .On("GET", u => u.AbsolutePath.StartsWith("/api/screenshots/", StringComparison.Ordinal) && u.AbsolutePath.EndsWith("/content", StringComparison.Ordinal), DownloadScreenshot);
    }

    /// <summary>A state the server holds: its id, name with RomM's time tag, bytes and RomM's hash of them.</summary>
    public sealed record State(int Id, string FileName, byte[] Bytes, string Md5)
    {
        /// <summary>The screenshot pushed with it, whose id is <see cref="ScreenshotId"/>.</summary>
        public byte[]? Screenshot { get; init; }

        public int ScreenshotId => Id + 5000;
    }

    /// <summary>Whether the server fails when asked for a screenshot (HTTP 500).</summary>
    public bool ScreenshotsFail { get; set; }

    /// <summary>Refuses the next push as stale, as when another device pushed between its read and its push.</summary>
    public bool RefuseNext { get; set; }

    /// <summary>The ROM each file is of, for the saves' channels (<see cref="FakeRommSaves.Heads"/>), when a test uses them.</summary>
    public Dictionary<int, int> RomOf { get; } = [];

    /// <summary>The pushes refused as stale.</summary>
    public int Refused { get; private set; }

    /// <summary>The pushes made.</summary>
    public int Pushes { get; private set; }

    /// <summary>The file names of the screenshots pushes sent, in order.</summary>
    public List<string> Screenshots { get; } = [];

    /// <summary>
    /// Another device's push (RomM's web player, or another computer): <paramref name="slots"/> become the current
    /// snapshot's bank of <paramref name="core"/> (the other slots of that core kept).
    /// </summary>
    public void PushFromElsewhere(int user, int fileId, string core, params (string Slot, byte[] Bytes)[] slots) =>
        PushFromElsewhere(user, fileId, core, "Elsewhere.state", slots);

    /// <summary>As above, its files named <paramref name="fileName"/>: another emulator's state.</summary>
    public void PushFromElsewhere(int user, int fileId, string core, string fileName, params (string Slot, byte[] Bytes)[] slots)
    {
        lock (_lock)
        {
            var channel = ChannelOf(user, fileId);
            var bank = Copy(channel.Current?.Bank);
            var cores = bank.TryGetValue(core, out var existing) ? existing : bank[core] = [];
            foreach (var (slot, bytes) in slots)
            {
                cores[slot] = Store(fileName, bytes);
            }

            channel.Current = new Snapshot(_nextSnapshot++, bank);
        }
    }

    /// <summary>The current snapshot's state in a slot of a core, or null.</summary>
    public State? Current(int user, int fileId, string core, string slot)
    {
        lock (_lock)
        {
            return _channels.GetValueOrDefault((user, fileId))?.Current?.Bank.GetValueOrDefault(core)?.GetValueOrDefault(slot);
        }
    }

    /// <summary>The current snapshot's slots of a core.</summary>
    public IReadOnlyList<string> Slots(int user, int fileId, string core)
    {
        lock (_lock)
        {
            IEnumerable<string> slots = (IEnumerable<string>?)_channels.GetValueOrDefault((user, fileId))?.Current?.Bank.GetValueOrDefault(core)?.Keys ?? [];
            return [.. slots.Order(StringComparer.Ordinal)];
        }
    }

    private static Dictionary<string, Dictionary<string, State>> Copy(Dictionary<string, Dictionary<string, State>>? bank) =>
        bank?.ToDictionary(c => c.Key, c => new Dictionary<string, State>(c.Value)) ?? [];

    private Channel ChannelOf(int user, int fileId)
    {
        if (!_channels.TryGetValue((user, fileId), out var channel))
        {
            channel = _channels[(user, fileId)] = new Channel($"channel-{user}-{fileId}", fileId);
        }

        return channel;
    }

    private State Store(string name, byte[] bytes, byte[]? screenshot = null)
    {
        var stem = Path.GetFileNameWithoutExtension(name);
        // RomM's hash: a state that is a zip (PCSX2's) by its contents (ZipContentsTests pins it to RomM's own).
        var state = new State(_nextState++, $"{stem} [2026-12-14_16-{_states.Count:00}-00-000]{Path.GetExtension(name)}", bytes, SaveFiles.HashOf(bytes, zipped: false)) { Screenshot = screenshot };
        _states.Add(state);
        return state;
    }

    private int User(RecordedRequest request) => _saves.UserOf[request.Authorization!["Bearer ".Length..]];

    private HttpResponseMessage Channels(RecordedRequest request)
    {
        lock (_lock)
        {
            var fileId = int.Parse(request.Query("rom_file_id")!, System.Globalization.CultureInfo.InvariantCulture);
            var list = new JsonArray();
            if (RomOf.TryGetValue(fileId, out var rom))
            {
                foreach (var (key, head) in _saves.Heads.Where(h => h.Key.User == User(request) && h.Key.RomId == rom))
                {
                    list.Add(Json(key.Slot, head, _channels.GetValueOrDefault((key.User, fileId))));
                }

                // A slot only plain uploads went to has a channel with no current.
                foreach (var slot in _saves.Saves.Where(s => s.User == User(request) && s.RomId == rom && !_saves.Heads.ContainsKey((s.User, rom, s.Slot))).Select(s => s.Slot).Distinct())
                {
                    list.Add(new JsonObject
                    {
                        ["id"] = FakeRommSaves.ChannelId(rom, slot), ["label"] = slot == SyncedSaves.Autosave ? "default" : slot, ["is_own"] = true,
                        ["is_hardcore"] = false, ["current_snapshot_id"] = null, ["current"] = null,
                    });
                }

                return FakeHttpHandler.Json(list.ToJsonString());
            }

            if (_channels.GetValueOrDefault((User(request), fileId)) is { } channel)
            {
                list.Add(new JsonObject
                {
                    ["id"] = channel.Id, ["label"] = "default", ["is_own"] = true, ["current_snapshot_id"] = channel.Current?.Id,
                    ["rom_file_id"] = fileId, ["current"] = channel.Current is { } current ? Json(current) : null,
                });
            }

            return FakeHttpHandler.Json(list.ToJsonString());
        }
    }

    private HttpResponseMessage Push(RecordedRequest request)
    {
        lock (_lock)
        {
            var parts = Parts(request.BodyBytes!);
            var manifest = JsonNode.Parse(Encoding.UTF8.GetString(parts["manifest"].Bytes))!;
            if (manifest["save"]?["copy_of"] is { } copied)
            {
                return CopySave(User(request), manifest, copied.GetValue<int>());
            }

            var channel = ChannelOf(User(request), manifest["rom_file_id"]!.GetValue<int>());
            var expected = manifest["expected_current_id"]?.GetValue<int>();
            if (expected != channel.Current?.Id || RefuseNext)
            {
                RefuseNext = false;
                Refused++;
                return FakeHttpHandler.Json(new JsonObject { ["current"] = channel.Current is { } current ? Json(current) : null }.ToJsonString(), HttpStatusCode.Conflict);
            }

            var bank = Copy(channel.Current?.Bank);
            foreach (var (core, slots) in manifest["states"]!.AsObject())
            {
                var named = new Dictionary<string, State>();
                foreach (var (slot, hash) in slots!.AsObject())
                {
                    var md5 = hash!.GetValue<string>();
                    var state = parts.TryGetValue($"state:{core}:{slot}", out var part)
                        ? Store(part.FileName, part.Bytes, parts.TryGetValue($"state:{core}:{slot}:screenshot", out var picture) ? picture.Bytes : null)
                        : _states.LastOrDefault(s => s.Md5 == md5);
                    if (state is null || state.Md5 != md5)
                    {
                        return FakeHttpHandler.Json($$"""{"detail": "the server lacks {{md5}}"}""", HttpStatusCode.UnprocessableEntity);
                    }

                    named[slot] = state;
                }

                bank[core] = named;
            }

            Pushes++;
            Screenshots.AddRange(parts.Where(p => p.Key.EndsWith(":screenshot", StringComparison.Ordinal)).Select(p => p.Value.FileName));
            channel.Current = new Snapshot(_nextSnapshot++, bank);
            return FakeHttpHandler.Json(Json(channel.Current).ToJsonString(), HttpStatusCode.Created);
        }
    }

    /// <summary>Fails the next push (HTTP 500), as a server that goes down after an upload does.</summary>
    public bool FailNext { get; set; }

    /// <summary>The saves pushes copied into their channels, by id.</summary>
    public List<int> Copied { get; } = [];

    /// <summary>
    /// A push of one of the user's own saves (<c>copy_of</c>), which becomes its slot's current, by the emulator and core
    /// the push names; refused when it's stale.
    /// </summary>
    private HttpResponseMessage CopySave(int user, JsonNode manifest, int saveId)
    {
        var save = _saves.Saves.Single(s => s.Id == saveId && s.User == user);
        var key = (user, save.RomId, save.Slot);
        var channel = _channels.GetValueOrDefault((user, manifest["rom_file_id"]!.GetValue<int>()));
        var head = _saves.Heads.GetValueOrDefault(key);
        if (FailNext)
        {
            FailNext = false;
            return FakeHttpHandler.Json("{}", HttpStatusCode.BadRequest);
        }

        if (head is { IsHardcore: true })
        {
            return FakeHttpHandler.Json("""{"hardcore_downgrade": true}""", HttpStatusCode.Conflict);
        }

        if (RefuseNext || manifest["expected_current_id"]?.GetValue<int>() != (head is null ? null : SnapshotOf(head)))
        {
            RefuseNext = false;
            Refused++;
            return FakeHttpHandler.Json(new JsonObject { ["current"] = head is null ? null : Json(save.Slot, head, channel)["current"]!.DeepClone() }.ToJsonString(), HttpStatusCode.Conflict);
        }

        Copied.Add(saveId);
        _saves.Heads[key] = new FakeRommSaves.Head(save with { Emulator = manifest["emulator"]!.GetValue<string>(), Core = manifest["core"]?.GetValue<string>() });
        return FakeHttpHandler.Json(Json(save.Slot, _saves.Heads[key], channel)["current"]!.ToJsonString(), HttpStatusCode.Created);
    }

    private static int SnapshotOf(FakeRommSaves.Head head) => 10_000 + head.Save.Id;

    /// <summary>A save's channel, as RomM lists it: its current's save, core and device, and its bank of states.</summary>
    private static JsonObject Json(string slot, FakeRommSaves.Head head, Channel? states)
    {
        var current = states?.Current is { } snapshot ? Json(snapshot) : new JsonObject { ["states"] = new JsonObject() };
        current["id"] = SnapshotOf(head);
        current["created_at"] = FakeRommSaves.TimeOf(head.Save);
        current["save"] = new JsonObject { ["id"] = head.Save.Id, ["file_name"] = head.Save.FileName, ["content_hash"] = head.Save.Md5, ["emulator"] = head.Save.Emulator, ["core"] = head.Save.Core };
        current["device"] = head.Device is null ? null : new JsonObject { ["id"] = "device-" + head.Device, ["name"] = head.Device };
        return new JsonObject
        {
            ["id"] = FakeRommSaves.ChannelId(head.Save.RomId, slot), ["label"] = slot == SyncedSaves.Autosave ? "default" : slot, ["is_own"] = true,
            ["is_hardcore"] = head.IsHardcore, ["current_snapshot_id"] = SnapshotOf(head), ["current"] = current,
        };
    }

    private HttpResponseMessage Download(RecordedRequest request)
    {
        lock (_lock)
        {
            var id = int.Parse(request.Uri.Segments[3].TrimEnd('/'), System.Globalization.CultureInfo.InvariantCulture);
            return _states.FirstOrDefault(s => s.Id == id) is { } state
                ? FakeHttpHandler.Bytes(state.Bytes, "application/octet-stream")
                : FakeHttpHandler.Json("""{"detail": "not found"}""", HttpStatusCode.NotFound);
        }
    }

    private HttpResponseMessage DownloadScreenshot(RecordedRequest request)
    {
        lock (_lock)
        {
            if (ScreenshotsFail)
            {
                return FakeHttpHandler.Json("{}", HttpStatusCode.InternalServerError);
            }

            var id = int.Parse(request.Uri.Segments[3].TrimEnd('/'), System.Globalization.CultureInfo.InvariantCulture);
            return _states.FirstOrDefault(s => s.ScreenshotId == id)?.Screenshot is { } screenshot
                ? FakeHttpHandler.Bytes(screenshot, "image/jpeg")
                : FakeHttpHandler.Json("""{"detail": "not found"}""", HttpStatusCode.NotFound);
        }
    }

    private static JsonObject Json(Snapshot snapshot)
    {
        var states = new JsonObject();
        foreach (var (core, slots) in snapshot.Bank)
        {
            var bank = new JsonObject();
            foreach (var (slot, state) in slots)
            {
                bank[slot] = new JsonObject
                {
                    ["id"] = state.Id, ["file_name"] = state.FileName, ["file_size_bytes"] = state.Bytes.Length, ["content_hash"] = state.Md5,
                    ["screenshot"] = state.Screenshot is null ? null : new JsonObject
                    {
                        ["id"] = state.ScreenshotId, ["download_path"] = $"/api/screenshots/{state.ScreenshotId}/content",
                    },
                };
            }

            states[core] = bank;
        }

        return new JsonObject { ["id"] = snapshot.Id, ["kind"] = "channel", ["save"] = null, ["states"] = states };
    }

    /// <summary>A multipart body's parts by name: each one's file name (or none) and bytes.</summary>
    private static Dictionary<string, (string FileName, byte[] Bytes)> Parts(byte[] body)
    {
        var text = Encoding.Latin1.GetString(body);
        var boundary = text[..text.IndexOf("\r\n", StringComparison.Ordinal)];
        var parts = new Dictionary<string, (string, byte[])>(StringComparer.Ordinal);
        var at = 0;
        while ((at = text.IndexOf(boundary + "\r\n", at, StringComparison.Ordinal)) >= 0)
        {
            var headers = text.IndexOf("\r\n\r\n", at, StringComparison.Ordinal);
            var start = headers + 4;
            var end = text.IndexOf("\r\n" + boundary, start, StringComparison.Ordinal);
            var head = text[at..headers];
            var name = NamePart().Match(head).Groups[1].Value;
            var file = FileNamePart().Match(head) is { Success: true } m ? m.Groups[1].Value : string.Empty;
            parts[name] = (file, body[start..end]);
            at = end;
        }

        return parts;
    }

    [GeneratedRegex("""name="?([^";\r]+)"?""", RegexOptions.CultureInvariant)]
    private static partial Regex NamePart();

    [GeneratedRegex("""filename="?([^";\r]+)"?""", RegexOptions.CultureInvariant)]
    private static partial Regex FileNamePart();

    private sealed record Snapshot(int Id, Dictionary<string, Dictionary<string, State>> Bank);

    private sealed class Channel(string id, int fileId)
    {
        public string Id { get; } = id;

        public int FileId { get; } = fileId;

        public Snapshot? Current { get; set; }
    }
}
