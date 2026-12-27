using System.Globalization;
using System.Text.Json.Nodes;

namespace Launcher.Core.Romm;

// A profile's savestates (R4; docs/romm-api.md, "Savestates"), as recorded from the owner's RomM 5.5.2: they travel in
// the game's sync channel, a bank of states in each snapshot, beside its save. Through the profile's own token and gate.
public sealed partial class RommClient
{
    /// <summary>The caller's channels on a ROM file, each with its current snapshot (<c>GET /api/channels</c>).</summary>
    public async Task<IReadOnlyList<RommChannel>> GetChannelsAsync(int romFileId, string deviceId, CancellationToken cancellationToken)
    {
        var path = string.Create(CultureInfo.InvariantCulture, $"api/channels?rom_file_id={romFileId}&device_id={Uri.EscapeDataString(deviceId)}");
        var reply = await SendAsync(HttpMethod.Get, path, null, "reading a game's channels", cancellationToken).ConfigureAwait(false)
            ?? throw Gone("reading a game's channels");
        return Parse(reply, RommJsonContext.Default.ListRommChannel, "reading a game's channels");
    }

    /// <summary>
    /// Pushes a game's states, or a copy of one of its saves, into its channel (<c>POST /api/snapshots</c>): the snapshot
    /// made, or the channel's current when the push was stale (409; RomM keeps it as a branch), or neither when it would
    /// replace a hardcore save (409).
    /// </summary>
    /// <exception cref="Launching.Saves.SaveFileException">RomM refused the states themselves.</exception>
    public async Task<RommPushResult> PushSnapshotAsync(RommSnapshotPush push, CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(push);
        var manifest = Manifest(push).ToJsonString();
        var reply = await SendAsync(
            HttpMethod.Post,
            "api/snapshots?device_id=" + Uri.EscapeDataString(push.DeviceId),
            () =>
            {
                var form = new MultipartFormDataContent { { new StringContent(manifest), "manifest" } };
                foreach (var file in push.Files)
                {
                    var part = $"state:{push.Core}:{file.Slot}";
                    form.Add(new ByteArrayContent(file.Bytes), part, file.FileName);
                    if (file.Thumbnail is { } thumbnail)
                    {
                        form.Add(new ByteArrayContent(thumbnail), part + ":screenshot", file.ThumbnailName);
                    }
                }

                return form;
            },
            "sending states",
            cancellationToken,
            SaveTimeout,
            answered: true).ConfigureAwait(false) ?? throw Gone("sending states");
        ThrowIfRefused(reply, "the game's states");
        if (reply.Status != 409)
        {
            return new RommPushResult(Parse(reply, RommJsonContext.Default.RommSnapshotInfo, "sending states"), null);
        }

        var conflict = Parse(reply, RommJsonContext.Default.RommSnapshotConflict, "sending states");
        return new RommPushResult(null, conflict.Current) { HardcoreDowngrade = conflict.HardcoreDowngrade };
    }

    /// <summary>A state's bytes (<c>GET /api/states/{id}/content</c>); null when RomM no longer has it.</summary>
    public async Task<byte[]?> DownloadStateAsync(int stateId, CancellationToken cancellationToken)
    {
        var path = string.Create(CultureInfo.InvariantCulture, $"api/states/{stateId}/content");
        var reply = await SendAsync(HttpMethod.Get, path, null, "downloading a state", cancellationToken, SaveTimeout).ConfigureAwait(false);
        return reply?.Body;
    }

    /// <summary>A state's screenshot's bytes (<c>GET /api/screenshots/{id}/content</c>); null when RomM no longer has it.</summary>
    public async Task<byte[]?> DownloadScreenshotAsync(int screenshotId, CancellationToken cancellationToken)
    {
        var path = string.Create(CultureInfo.InvariantCulture, $"api/screenshots/{screenshotId}/content");
        var reply = await SendAsync(HttpMethod.Get, path, null, "downloading a state's screenshot", cancellationToken).ConfigureAwait(false);
        return reply?.Body;
    }

    /// <summary>
    /// A push's manifest: <c>expected_current_id</c> always, null for an empty channel; what's left out (<c>save</c>, or
    /// <c>states</c> in a save's copy) is carried from the channel's current. A core named with no slots loses its last ones.
    /// </summary>
    private static JsonObject Manifest(RommSnapshotPush push)
    {
        var manifest = new JsonObject
        {
            ["rom_file_id"] = push.RomFileId,
            ["expected_current_id"] = push.ExpectedCurrentId,
            ["emulator"] = push.Emulator,
        };
        if (push.Core is { } core)
        {
            manifest["core"] = core;
            if (push.Bank.Count > 0 || push.CopyOfSave is null)
            {
                manifest["states"] = new JsonObject(push.AlsoBanks.Prepend(core)
                    .Select(name => KeyValuePair.Create(name, (JsonNode?)new JsonObject(push.Bank.Select(s => KeyValuePair.Create(s.Key, (JsonNode?)s.Value))))));
            }
        }

        if (push.CopyOfSave is { } copied)
        {
            manifest["save"] = new JsonObject { ["copy_of"] = copied };
        }

        if (push.ChannelId is { } channel)
        {
            manifest["channel_id"] = channel;
        }
        else
        {
            manifest["label"] = RommChannel.DefaultLabel;
        }

        return manifest;
    }
}
