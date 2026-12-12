using System;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Screens;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Library;
using Launcher.Core.Romm;

namespace Launcher.App.Boot;

// The RomM server (A5 RomM): its link, built with the settings, and what it drives.
public partial class Main
{
    private RommLink? _romm;

    /// <summary>
    /// The link to the RomM server, built with the settings: the settings' RomM page uses it, its checks show and hide
    /// the server's games in the grids, and saved <c>[romm]</c> changes reach it. It first checks after the warm-up.
    /// </summary>
    private void BuildRomm(Navigator navigator)
    {
        var romm = new RommLink(_services!, _jobs!.Jobs, _queue);
        _romm = romm;
        _settings!.Romm = romm;
        _settings.ConfigApplied += romm.OnConfigApplied;
        romm.LibraryChanged += navigator.OnRemoteChanged;
        _services!.RommArt = romm.Art;
        navigator.RemoteGameChosen += game => OfferDownload(navigator, game);
    }

    /// <summary>
    /// A on a game only on the server (A5 RomM, "Downloading"): offline, says so; otherwise plans its download on a
    /// worker (its files, what's here already, the room for it), then asks whether to download and play it.
    /// </summary>
    private void OfferDownload(Navigator navigator, GameDetails game)
    {
        if (_ui!.IsOpen || _romm is not { } romm)
        {
            return;
        }

        if (romm.Status.State != RommState.Online)
        {
            ConfirmDialog.Tell(_ui, game.Title,
                $"It's on your RomM server, which the launcher can't reach right now: {RommPage.Describe(romm).Detail.TrimEnd('.')}.");
            return;
        }

        _ = Task.Run(async () =>
        {
            try
            {
                var plan = await romm.Service.PlanDownloadAsync(game.Key, CancellationToken.None).ConfigureAwait(false);
                _queue.Post(() => AskToDownload(navigator, romm, game, plan));
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: the download of {game.Title} couldn't be planned: {e}");
                _queue.Post(() => ConfirmDialog.Tell(_ui, game.Title, $"It can't be downloaded: {e.Message}"));
            }
        });
    }

    private void AskToDownload(Navigator navigator, RommLink romm, GameDetails game, RommDownloadPlan? plan)
    {
        if (_ui!.IsOpen)
        {
            return;
        }

        if (plan is null)
        {
            ConfirmDialog.Tell(_ui, game.Title, "It's on this computer now: press A again to play it.");
            return;
        }

        var free = plan.FreeBytes is { } bytes ? $"{UiStyle.Size(bytes)} free there" : "Its free space can't be told";
        if (plan.Refusal is not null)
        {
            ConfirmDialog.Tell(_ui, $"{game.Title} can't be downloaded", $"{plan.Refusal}\n\nIt's {UiStyle.Size(plan.TotalBytes)}. {free}.");
            return;
        }

        var resumed = plan.DoneBytes > 0 ? $" {UiStyle.Size(plan.DoneBytes)} of it came before, so it carries on from there." : string.Empty;
        ConfirmDialog.Ask(_ui, $"Download {game.Title}?",
            $"{UiStyle.Size(plan.TotalBytes)} from your RomM server, into\n{plan.Folder}\n\n{free}.{resumed} It starts once it's here.",
            "Download and play", "Cancel", yes =>
            {
                if (yes)
                {
                    _ui.Push(new DownloadScreen(romm.Service, plan, _queue, local => Downloaded(navigator, local)));
                }
            });
    }

    /// <summary>
    /// The game is here: its art goes into the media folder now (A5 RomM, "Art on demand"), and it's launched if it's
    /// still the one focused, which the download screen kept it.
    /// </summary>
    private void Downloaded(Navigator navigator, GameDetails game)
    {
        _jobs!.SaveRommArt(game.Key, _romm!.Art);
        if (!navigator.LaunchDownloaded(game))
        {
            ConfirmDialog.Tell(_ui!, game.Title, "It's downloaded: press A on it to play.");
        }
    }
}
