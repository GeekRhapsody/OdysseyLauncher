using Launcher.App.Screens;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Library;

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
        navigator.RemoteGameChosen += ShowRemoteGame;
    }

    /// <summary>A on a game only on the server. Downloading it is RomM's next phase (A5 RomM); until then, this says where it is.</summary>
    private void ShowRemoteGame(GameDetails game)
    {
        if (!_ui!.IsOpen)
        {
            ConfirmDialog.Tell(_ui, game.Title,
                $"It's on your RomM server ({UiStyle.Size(game.SizeBytes)}), not on this computer. Downloading games from RomM is coming in a later version.");
        }
    }
}
