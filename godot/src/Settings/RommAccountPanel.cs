using System;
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
/// A profile's RomM account (R2; ARCHITECTURE.md A5 RomM, "Save sync"), from its edit screen: the RomM user its saves
/// sync with, linked by the pairing code RomM shows that user, or by its username and password, which make the profile's
/// token once and are never kept; and unlinking, which revokes it. The token goes in secrets.toml under the profile.
/// Only where <see cref="Launcher.Core.Profiles.ProfileRules.CanLinkRomm"/> allows: an Admin's for anyone, a User's for itself.
/// </summary>
public sealed partial class RommAccountPanel : ListPanel
{
    private static readonly Hint[] Hints = [new("Choose", Prompt.Accept), new("Back", Prompt.Back)];

    private readonly SettingsController _settings;
    private readonly Profile _profile;
    private readonly RommAccounts _accounts;
    private bool _busy;
    private int _generation;

    public RommAccountPanel(SettingsController settings, Profile profile)
        : base("RomM account")
    {
        _settings = settings;
        _profile = profile;
        var configDir = settings.Services.Paths.ConfigDir;
        _accounts = new RommAccounts(settings.Services.Library, id => ProviderAccounts.Load(configDir, builtIn: ProviderAccounts.BuiltIn).Accounts.ProfileRommToken(id));
        Subtitle = $"{profile.Name}'s saves on your RomM server";
        AddNote("Reading…");
        SetHints(Hints);
        Load();
    }

    /// <summary>The profile's link, read off the main thread, then the rows.</summary>
    private void Load()
    {
        var generation = ++_generation;
        var (accounts, id, queue) = (_accounts, _profile.Id, _settings.Ui.Queue);
        _ = Task.Run(async () =>
        {
            RommAccount? account = null;
            try
            {
                account = await accounts.GetAsync(id, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: {id}'s account couldn't be read: {e.Message}");
            }

            queue.Post(() =>
            {
                if (generation == _generation && IsInstanceValid(this))
                {
                    Build(account);
                }
            });
        });
    }

    private void Build(RommAccount? account)
    {
        ClearRows(out var focused);
        AddRows(account);
        FocusRow(Math.Max(focused, 0));
    }

    private void AddRows(RommAccount? account)
    {
        var server = _settings.Services.Config.Settings.Romm.Url;
        if (server is null)
        {
            AddNote("Set up your RomM server first: Settings > Library > RomM server.", UiStyle.Warning);
            return;
        }

        if (account is not null && account.Server == server.AbsoluteUri)
        {
            AddRow("Linked to", _profile.ManageSaves
                ? $"{_profile.Name}'s saves sync with this RomM user's"
                : $"Nothing syncs: the launcher doesn't manage {_profile.Name}'s saves. Turn that on from their profile", account.Username);
            AddSection("Link to another account");
            AddLinkRows();
            var unlink = AddRow("Unlink", "Their saves stay on this computer and on the server; the launcher's token for them is revoked", activated: AskToUnlink);
            unlink.DetailColour = UiStyle.Bad;
            return;
        }

        AddNote(account is null
            ? $"Link {_profile.Name} to their own account on your RomM server, and their saves sync with it: before a game, after it, and when the server comes back."
            : $"{_profile.Name} was linked on another RomM server. Link them again here.");
        AddLinkRows();
    }

    private void AddLinkRows()
    {
        AddRow("Pair with a code", $"In RomM, signed in as {_profile.Name}: make a client API token, choose Pair, then type its code here", activated: AskForCode);
        AddRow("Sign in with a username and password", "Used once to make this profile's token: the password is never kept", activated: AskForUsername);
        AddNote($"A token to pair needs the scopes {string.Join(", ", RommClient.ProfileScopes)}.", UiStyle.Dim);
    }

    private void AskForCode()
    {
        if (_busy)
        {
            return;
        }

        OnScreenKeyboard.Open(Layer, new KeyboardRequest(
            "RomM's pairing code",
            string.Empty,
            text => Link(accounts => accounts.LinkWithCodeAsync(_profile, RommAddress.ParsePairingCode(text)!, CancellationToken.None)),
            Placeholder: "3F8N-5FKA",
            Subtitle: $"The 8 letters and digits RomM shows {_profile.Name}",
            Validate: text => RommAddress.ParsePairingCode(text) is null ? "Type the 8 letters and digits RomM shows." : null));
    }

    private void AskForUsername()
    {
        if (_busy)
        {
            return;
        }

        OnScreenKeyboard.Open(Layer, new KeyboardRequest(
            "RomM username",
            string.Empty,
            username => OnScreenKeyboard.Open(Layer, new KeyboardRequest(
                $"{username.Trim()}'s RomM password",
                string.Empty,
                password => Link(accounts => accounts.LinkWithPasswordAsync(_profile, username.Trim(), password, CancellationToken.None)),
                Secret: true,
                Subtitle: "Used once to make this profile's token, never kept. Show reveals what you've typed",
                Validate: text => text.Length == 0 ? "Type the password." : null)),
            Placeholder: _profile.Name,
            Validate: text => string.IsNullOrWhiteSpace(text) ? "Type the username." : null));
    }

    /// <summary>Links on the thread pool, then saves the token in secrets.toml and records the link; a refusal is said here.</summary>
    private void Link(Func<RommAccounts, Task<RommLinkResult>> link)
    {
        _busy = true;
        ShowStatus("Linking…", UiStyle.Dim);
        var accounts = _accounts;
        _ = Task.Run(async () =>
        {
            RommLinkResult? linked = null;
            string? failure = null;
            try
            {
                linked = await link(accounts).ConfigureAwait(false);
            }
            catch (Exception e) when (e is ProviderException or InvalidOperationException or System.Net.Http.HttpRequestException)
            {
                failure = $"Not linked: {e.Message}";
                GD.PrintErr($"RomM: {failure}");
            }

            _settings.Ui.Queue.Post(() => Linked(linked, failure));
        });
    }

    private void Linked(RommLinkResult? linked, string? failure)
    {
        _busy = false;
        if (!IsInstanceValid(this))
        {
            return;
        }

        if (linked is null)
        {
            ShowStatus(failure, UiStyle.Bad, 0);
            return;
        }

        _settings.Save(this, [new ConfigEdit(ConfigFileKind.Secrets, [ProviderAccounts.ProfilesSection, _profile.Id, ProviderAccounts.ProfileRommTokenKey], linked.Token)],
            $"Linked to {linked.Account.Username}.", then: result =>
            {
                if (!result.Saved)
                {
                    return;
                }

                var accounts = _accounts;
                _ = Task.Run(async () =>
                {
                    await accounts.SaveAsync(linked, CancellationToken.None).ConfigureAwait(false);
                    _settings.Ui.Queue.Post(() =>
                    {
                        if (IsInstanceValid(this))
                        {
                            Load();
                        }

                        // Their saves sync at once: a check that finds the server online syncs it, then its saves.
                        _settings.Romm?.Check(sync: true);
                    });
                });
            });
    }

    private void AskToUnlink() =>
        ConfirmDialog.Ask(Layer, $"Unlink {_profile.Name}?", "Their saves stay where they are, on this computer and on the server, and stop syncing. The launcher's RomM token for them is revoked.",
            "Unlink", "Keep", yes =>
            {
                if (yes)
                {
                    Unlink();
                }
            }, destructive: true);

    private void Unlink()
    {
        _busy = true;
        ShowStatus("Unlinking…", UiStyle.Dim);
        var (accounts, id) = (_accounts, _profile.Id);
        _ = Task.Run(async () =>
        {
            try
            {
                await accounts.UnlinkAsync(id, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: {id} couldn't be unlinked: {e.Message}");
            }

            _settings.Ui.Queue.Post(() =>
            {
                _busy = false;
                if (IsInstanceValid(this))
                {
                    _settings.Save(this, [new ConfigEdit(ConfigFileKind.Secrets, [ProviderAccounts.ProfilesSection, id, ProviderAccounts.ProfileRommTokenKey], null)],
                        "Unlinked.", then: _ => Load());
                }
            });
        });
    }
}
