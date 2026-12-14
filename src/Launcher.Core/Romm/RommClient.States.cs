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
    /// Pushes a game's states into its channel (<c>POST /api/snapshots</c>): the snapshot made, or the channel's current
    /// when the push was stale (409; RomM keeps it as a branch).
    /// </summary>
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
                        form.Add(new ByteArrayContent(thumbnail), part + ":screenshot", file.FileName + ".png");
                    }
                }

                return form;
            },
            "sending states",
            cancellationToken,
            SaveTimeout,
            conflict: true).ConfigureAwait(false) ?? throw Gone("sending states");
        return reply.Status == 409
            ? new RommPushResult(null, Parse(reply, RommJsonContext.Default.RommSnapshotConflict, "sending states").Current)
            : new RommPushResult(Parse(reply, RommJsonContext.Default.RommSnapshotInfo, "sending states"), null);
    }

    /// <summary>A state's bytes (<c>GET /api/states/{id}/content</c>); null when RomM no longer has it.</summary>
    public async Task<byte[]?> DownloadStateAsync(int stateId, CancellationToken cancellationToken)
    {
        var path = string.Create(CultureInfo.InvariantCulture, $"api/states/{stateId}/content");
        var reply = await SendAsync(HttpMethod.Get, path, null, "downloading a state", cancellationToken, SaveTimeout).ConfigureAwait(false);
        return reply?.Body;
    }

    /// <summary>A push's manifest: no <c>save</c>, so the channel's is carried; <c>expected_current_id</c> always, null for an empty channel.</summary>
    private static JsonObject Manifest(RommSnapshotPush push)
    {
        var slots = new JsonObject();
        foreach (var (slot, md5) in push.Bank)
        {
            slots[slot] = md5;
        }

        var manifest = new JsonObject
        {
            ["rom_file_id"] = push.RomFileId,
            ["expected_current_id"] = push.ExpectedCurrentId,
            ["states"] = new JsonObject { [push.Core] = slots },
            ["emulator"] = push.Emulator,
            ["core"] = push.Core,
        };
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
