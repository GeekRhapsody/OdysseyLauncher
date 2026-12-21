using System;
using System.Globalization;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// Settings, Library, RomM (2026-12-09, A5 RomM): the RomM server whose games show beside the local ones. Its address;
/// signing in, with RomM's pairing code or a token typed in (secrets.toml only, never shown; Y clears it); the
/// connection's state (A checks again, and for a certificate the system doesn't trust asks whether to trust it);
/// whether its games show; each platform's system; a sync; whether linked profiles' saves sync (R2); and disconnecting.
/// </summary>
public sealed partial class RommPage : ListPanel
{
    private static readonly Hint[] Hints =
        [new("Choose", Prompt.Accept), new("Change", Prompt.LeftRight), new("Clear the token", Prompt.Secondary), new("Back", Prompt.Back)];

    private readonly SettingsController _settings;
    private readonly RommLink _romm;
    private readonly SettingRow _address;
    private readonly SettingRow _connection;
    private readonly SettingRow _pair;
    private readonly SettingRow _token;
    private readonly SettingRow _show;
    private readonly SettingRow _platforms;
    private readonly SettingRow _sync;
    private readonly SettingRow _saves;
    private readonly SettingRow _syncSaves;
    private CredentialSource _tokenSource = CredentialSource.None;
    private int _tokenLoad;
    private bool _pairing;

    public RommPage(SettingsController settings)
        : base("RomM")
    {
        _settings = settings;
        _romm = settings.Romm!;
        Subtitle = "A RomM server's games beside the ones on this computer";
        AddNote("RomM (romm.app) keeps a game library on a server at home. While the launcher can reach it, its games show in their systems, marked \"On RomM\"; without it, only the games on this computer do.");

        AddSection("Server");
        _address = AddRow("Address", activated: () => EditAddress(_settings, this));
        _connection = AddRow("Connection", activated: () => CheckOrTrust(_settings, this, _romm));

        AddSection("Sign in");
        _pair = AddRow("Pair with a code", "In RomM's Client API Tokens, choose Pair on a token, then type the code it shows, such as 3F8N-5FKA (it lasts a minute)",
            activated: AskForCode);
        _token = AddRow("Token", "Checking…", activated: EditToken);

        AddSection("Games");
        _show = AddRow("Show RomM games", "While the server answers. Off, only the games on this computer show", activated: () => SetShow(null));
        _show.Adjuster = direction => SetShow(direction > 0);
        _platforms = AddRow("Platforms", activated: () => Layer.Push(new RommPlatformsPage(_settings)));
        _platforms.Opens = true;
        _sync = AddRow("Sync now", activated: Sync);

        AddSection("Saves");
        _saves = AddRow("Sync saves", activated: () => SetSaves(null));
        _saves.Adjuster = direction => SetSaves(direction > 0);
        _syncSaves = AddRow("Sync all saves", "Checks every game for saves to send or receive. It can take a few minutes",
            activated: SyncAllSaves);

        AddSection("Disconnect");
        var disconnect = AddRow("Disconnect", "Forget this server: its games leave the launcher (those you downloaded stay), with the address and token",
            activated: AskToDisconnect);
        disconnect.DetailColour = UiStyle.Bad;

        SetHints(Hints);
        _settings.ConfigApplied += OnConfigApplied;
        _romm.Changed += Refresh;
        _settings.Jobs.Jobs.Changed += Refresh;
        Refresh();
        LoadToken();
    }

    public override void OnRevealed() => Refresh();

    public override void OnClosed()
    {
        _settings.ConfigApplied -= OnConfigApplied;
        _romm.Changed -= Refresh;
        _settings.Jobs.Jobs.Changed -= Refresh;
    }

    public override bool Handle(NavCommand command)
    {
        if (command != NavCommand.Secondary || GetViewport().GuiGetFocusOwner() != _token)
        {
            return false;
        }

        ClearToken();
        return true;
    }

    /// <summary>The server's state in a few words, for the Library page's RomM row.</summary>
    public static (string Value, Color Colour, string Detail) Describe(RommLink romm)
    {
        ArgumentNullException.ThrowIfNull(romm);
        var status = romm.Status;
        if (romm.Checking && status.State is RommState.Unknown or RommState.Off)
        {
            return ("Checking…", UiStyle.Dim, "Asking the server");
        }

        return status.State switch
        {
            RommState.Off => ("Off", UiStyle.Faint, "Type your RomM server's address to show its games here"),
            RommState.Unknown => ("Not checked", UiStyle.Dim, "Checked once the launcher has started"),
            RommState.Online => ("Online", UiStyle.Good,
                string.Create(CultureInfo.InvariantCulture, $"RomM {status.Version} · {status.Games:N0} games on {status.Platforms} platforms")),
            RommState.Untrusted => ("Not trusted", UiStyle.Warning, "Its certificate isn't one this computer trusts: A shows it, to choose whether to trust it"),
            RommState.Moved => ("Moved", UiStyle.Warning, $"The server answers at {status.MovedTo?.AbsoluteUri} instead: A uses that address"),
            RommState.NoToken => ("Not signed in", UiStyle.Warning, "Pair with a code, or type a token, below"),
            RommState.Refused => ("Refused", UiStyle.Bad, "RomM refused the token: pair again, or type a new token, below"),
            RommState.TooOld => ("Too old", UiStyle.Bad, Sentence(status.Message)),
            _ => ("Offline", UiStyle.Bad, Sentence(status.Message)),
        };
    }

    private static string Sentence(string? text) =>
        string.IsNullOrEmpty(text) ? string.Empty : char.ToUpperInvariant(text[0]) + text[1..] + (text.EndsWith('.') ? string.Empty : ".");

    private void OnConfigApplied(AppConfig config) => Refresh();

    private void Refresh()
    {
        var settings = _settings.Services.Config.Settings.Romm;
        if (settings.Url is { } url)
        {
            _address.Value = url.AbsoluteUri;
            _address.ValueColour = UiStyle.Text;
            _address.Detail = url.Scheme == Uri.UriSchemeHttps
                ? "Encrypted (https)"
                : "Not encrypted (http): the token is sent as it is, which is fine on your own network";
        }
        else
        {
            _address.Value = "Not set";
            _address.ValueColour = UiStyle.Faint;
            _address.Detail = "Its address and port, such as http://192.168.0.10:8080";
        }

        var (value, colour, detail) = Describe(_romm);
        _connection.Value = _romm.Checking ? "Checking…" : value;
        _connection.ValueColour = _romm.Checking ? UiStyle.Dim : colour;
        _connection.Detail = settings.Url is null || _romm.Checking || _romm.Status.State is RommState.Untrusted or RommState.Moved
            ? detail
            : $"{detail.TrimEnd('.')}. A checks again.";

        _show.Switch = settings.ShowRemote;
        _saves.Switch = settings.SyncSaves;
        _saves.Detail = settings.SyncSaves
            ? "Linked profiles' saves sync before and after each game (link one on its edit screen)"
            : "Off: every profile's saves stay on this computer";

        _syncSaves.Value = _romm.SyncingSaves ? "Running" : null;

        var unmapped = _romm.LastSync?.Outcome.Library.Unmapped.Count ?? 0;
        _platforms.Detail = unmapped == 0
            ? "The system each of the server's platforms' games go in"
            : $"{unmapped} platform{(unmapped == 1 ? "'s" : "s'")} games aren't shown: choose a system for them";
        _platforms.DetailColour = unmapped == 0 ? UiStyle.Dim : UiStyle.Warning;

        _sync.Value = _romm.Syncing ? "Running" : null;
        _sync.Detail = _romm.LastSync is { } last
            ? $"Last synced at {last.At.ToString("t", CultureInfo.CurrentCulture)}. {RommLink.Describe(last.Outcome)}"
            : "Brings the server's games up to date. It's done each time the server comes online.";
    }

    // ---- The address and the certificate --------------------------------------------------------

    /// <summary>The server's address on the on-screen keyboard, saved as <c>[romm] url</c> (which checks it). Also the setup's (P4).</summary>
    internal static void EditAddress(SettingsController settings, UiPanel from)
    {
        var current = settings.Services.Config.Settings.Romm.Url;
        OnScreenKeyboard.Open(from.Layer, new KeyboardRequest(
            "RomM server's address",
            current?.AbsoluteUri ?? "http://",
            text => settings.Save(from,
                [new ConfigEdit(ConfigFileKind.Settings, ["romm", "url"], RommAddress.ParseUrl(text)!.AbsoluteUri)],
                "Address saved. Checking the server…"),
            Placeholder: "http://192.168.0.10:8080",
            Subtitle: "With http:// or https://, and its port",
            Validate: text => RommAddress.ParseUrl(text) is null
                ? "Type the server's address with http:// or https:// and its port, such as http://192.168.0.10:8080."
                : null));
    }

    /// <summary>
    /// A checks the server again; when its certificate isn't trusted, asks whether to trust it instead, and when it
    /// answers at another address, whether to use that one. Also the setup's (P4).
    /// </summary>
    internal static void CheckOrTrust(SettingsController controller, UiPanel from, RommLink romm)
    {
        var settings = controller.Services.Config.Settings.Romm;
        if (settings.Url is null)
        {
            EditAddress(controller, from);
            return;
        }

        if (romm.Status is { State: RommState.Untrusted, Certificate: { } fingerprint })
        {
            ConfirmDialog.Ask(from.Layer, "Trust this server?",
                $"{settings.Url.Host}'s certificate isn't one this computer trusts. If it's your server's own (a self-signed one), check its fingerprint is the one your server shows:\n\nSHA-256 {RommAddress.FormatFingerprint(fingerprint)}\n\nThen only this certificate is accepted from it.",
                "Trust it", "Don't", yes =>
                {
                    if (yes)
                    {
                        controller.Save(from, [new ConfigEdit(ConfigFileKind.Settings, ["romm", "certificate"], fingerprint)], "Certificate trusted. Checking the server…");
                    }
                });
            return;
        }

        if (romm.Status is { State: RommState.Moved, MovedTo: { } moved })
        {
            ConfirmDialog.Ask(from.Layer, "Use this address?",
                $"{settings.Url.AbsoluteUri} sends the launcher to\n\n{moved.AbsoluteUri}\n\nThe launcher doesn't follow it on its own: the token would be left behind, and RomM would refuse it.",
                "Use it", "Don't", yes =>
                {
                    if (yes)
                    {
                        controller.Save(from, [new ConfigEdit(ConfigFileKind.Settings, ["romm", "url"], moved.AbsoluteUri)], "Address saved. Checking the server…");
                    }
                });
            return;
        }

        romm.Check();
    }

    // ---- Signing in ---------------------------------------------------------------------------------

    private void AskForCode()
    {
        if (_settings.Services.Config.Settings.Romm.Url is null)
        {
            ShowStatus("Type the server's address first.", UiStyle.Warning, 4);
            return;
        }

        if (_pairing)
        {
            return;
        }

        OnScreenKeyboard.Open(Layer, new KeyboardRequest(
            "RomM's pairing code",
            string.Empty,
            text => Pair(RommAddress.ParsePairingCode(text)!),
            Placeholder: "3F8N-5FKA",
            Subtitle: "The 8 letters and digits RomM shows",
            Validate: text => RommAddress.ParsePairingCode(text) is null ? "Type the 8 letters and digits RomM shows." : null));
    }

    /// <summary>Exchanges the code for the token on the thread pool, then saves it (secrets.toml) and checks the server.</summary>
    private void Pair(string code)
    {
        _pairing = true;
        ShowStatus("Pairing…", UiStyle.Dim);
        var service = _romm.Service;
        _ = Task.Run(async () =>
        {
            string? token = null;
            string? failure = null;
            try
            {
                token = (await service.PairAsync(code, CancellationToken.None).ConfigureAwait(false)).RawToken;
                failure = string.IsNullOrEmpty(token) ? "RomM didn't send a token back." : null;
            }
            catch (Exception e)
            {
                failure = $"Pairing failed: {e.Message}";
                GD.PrintErr($"RomM: {failure}");
            }

            _settings.Ui.Queue.Post(() =>
            {
                _pairing = false;
                if (!IsInstanceValid(this))
                {
                    return;
                }

                if (failure is not null)
                {
                    ShowStatus(failure, UiStyle.Bad, 0);
                    return;
                }

                SaveToken(token, "Paired with RomM. Checking the server…");
            });
        });
    }

    private void EditToken() =>
        OnScreenKeyboard.Open(Layer, new KeyboardRequest(
            "RomM: token",
            string.Empty,
            text => SaveToken(text.Trim(), "Token saved. Checking the server…"),
            Secret: true,
            Placeholder: "rmm_…",
            Subtitle: "A client API token from RomM. Saved only on this computer; Show reveals what you've typed.",
            Validate: text => ConfigInput.CheckCredential(text)
                ?? (text.Trim().StartsWith("rmm_", StringComparison.Ordinal) ? null : "A RomM token starts with rmm_: copy it from RomM's Client API Tokens.")));

    private void SaveToken(string? token, string saved) =>
        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Secrets, ["romm", "token"], token)], saved, then: _ =>
        {
            LoadToken();
            _romm.Check(sync: token is not null);
        });

    private void ClearToken()
    {
        if (_tokenSource == CredentialSource.None)
        {
            ShowStatus("There's no token to clear.", UiStyle.Dim, 3);
            return;
        }

        var environment = _tokenSource == CredentialSource.Environment
            ? $" {ProviderAccounts.EnvironmentVariable("romm", "token")} still sets it: remove that variable too."
            : string.Empty;
        ConfirmDialog.Ask(Layer, "Clear the token?", $"It's removed from this computer, and the server's games are hidden until you sign in again.{environment}",
            "Clear it", "Keep it", yes =>
            {
                if (yes)
                {
                    SaveToken(null, "Token cleared.");
                }
            }, destructive: true);
    }

    /// <summary>Reads secrets.toml (and the environment) off the main thread, then shows whether there's a token.</summary>
    private void LoadToken()
    {
        var load = ++_tokenLoad;
        var configDir = _settings.Services.Paths.ConfigDir;
        _ = Task.Run(() =>
        {
            var source = ProviderAccounts.Load(configDir, builtIn: ProviderAccounts.BuiltIn).Accounts.SourceOf("romm", "token");
            _settings.Ui.Queue.Post(() =>
            {
                if (load != _tokenLoad || !IsInstanceValid(_token))
                {
                    return;
                }

                _tokenSource = source;
                (_token.Value, _token.ValueColour, _token.Detail) = source switch
                {
                    CredentialSource.File => ("••••••••", UiStyle.Good, "Set. A replaces it; Y clears it."),
                    CredentialSource.Environment => ("••••••••", UiStyle.Accent,
                        $"Set by {ProviderAccounts.EnvironmentVariable("romm", "token")}, which overrides the saved one"),
                    _ => ("Not set", UiStyle.Warning, "Type or paste a client API token from RomM, or pair with a code above"),
                };
            });
        });
    }

    // ---- Games ----------------------------------------------------------------------------------------

    /// <param name="on">Shown or not; null turns it the other way. It's saved as <c>[romm] show_remote</c>.</param>
    private void SetShow(bool? on)
    {
        var current = _settings.Services.Config.Settings.Romm.ShowRemote;
        var wanted = on ?? !current;
        if (current != wanted)
        {
            _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["romm", "show_remote"], wanted)],
                wanted ? "RomM's games show while the server answers." : "Only the games on this computer show.");
        }
    }

    /// <param name="on">On or off; null turns it the other way. It's saved as <c>[romm] sync_saves</c>, for everyone (R2).</param>
    private void SetSaves(bool? on)
    {
        var current = _settings.Services.Config.Settings.Romm.SyncSaves;
        var wanted = on ?? !current;
        if (current != wanted)
        {
            _settings.Save(this, [new ConfigEdit(ConfigFileKind.Settings, ["romm", "sync_saves"], wanted)],
                wanted ? "Linked profiles' saves sync with RomM." : "Saves stay on this computer.");
        }
    }

    private void Sync()
    {
        if (_romm.Sync(asked: true))
        {
            ShowStatus("Syncing: the progress card shows how it's going.", UiStyle.Dim, 4);
            return;
        }

        ShowStatus(_romm.Syncing ? "A sync is already running." : "The server isn't online, so there's nothing to sync with.", UiStyle.Warning, 4);
    }

    private void SyncAllSaves()
    {
        var why = !_settings.Services.Config.Settings.Romm.SyncSaves ? "Sync saves is off, above."
            : _romm.Status.State != RommState.Online ? "The server isn't online, so there's nothing to sync with."
            : _romm.SyncingSaves ? "Saves are already syncing: the progress card shows how it's going."
            : !_romm.PassSaves(all: true) ? "Only profiles' saves sync. Add one in Settings > Library > Profiles, then link it to its RomM account."
            : null;
        ShowStatus(why ?? "Syncing all saves: the progress card shows how it's going.", why is null ? UiStyle.Dim : UiStyle.Warning, 4);
    }

    // ---- Disconnecting -----------------------------------------------------------------------------

    private void AskToDisconnect()
    {
        if (_settings.Services.Config.Settings.Romm.Url is null)
        {
            ShowStatus("There's no server to disconnect from.", UiStyle.Dim, 3);
            return;
        }

        ConfirmDialog.Ask(Layer, "Disconnect from RomM?",
            "Its games leave the launcher; those you downloaded stay, as games on this computer. Its address and token are removed from this computer. The token still works until you delete it in RomM (Client API Tokens).",
            "Disconnect", "Keep it", yes =>
            {
                if (!yes)
                {
                    return;
                }

                _settings.Save(this,
                    [
                        new ConfigEdit(ConfigFileKind.Settings, ["romm", "url"], null),
                        new ConfigEdit(ConfigFileKind.Settings, ["romm", "certificate"], null),
                        new ConfigEdit(ConfigFileKind.Secrets, ["romm", "token"], null),
                    ],
                    "Disconnected. Removing the server's games…",
                    then: _ =>
                    {
                        LoadToken();
                        _romm.Forget(failure =>
                        {
                            if (IsInstanceValid(this))
                            {
                                ShowStatus(failure is null ? "Disconnected from RomM." : $"Its games couldn't all be removed: {failure}",
                                    failure is null ? UiStyle.Good : UiStyle.Bad, failure is null ? 5 : 0);
                            }
                        });
                    });
            }, destructive: true);
    }
}
