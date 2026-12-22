using System;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Romm;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

// The setup's last step (P4): the RomM server, optional. Its address and connection as the RomM page has them, then one
// sign-in that makes this computer's token and links the new profile (RommAccounts.SignInAsync). A server already
// signed in (an upgrade) offers only the profile's link; other ways to sign in are the RomM page's.
public sealed partial class SetupWizard
{
    private bool _signingIn;

    private void OnRommChanged()
    {
        if (_step == 3 && IsInstanceValid(this))
        {
            Rebuild();
        }
    }

    private void BuildRomm()
    {
        SetStep("Your RomM server", "your RomM server (optional)");
        AddNote("RomM (romm.app) is a game library server you run at home. Its games show beside yours, ready to download" +
            (Created is { ManageSaves: false } ? ". No server?" : ", and your saves follow you between computers. No server?") + " Press Finish. You can add one later in Settings > Library.");
        var romm = _settings.Romm;
        var url = _settings.Services.Config.Settings.Romm.Url;
        AddRow("Address", url is null ? "Its address and port, such as http://192.168.0.10:8080" : null, url?.AbsoluteUri ?? "Not set",
            () => RommPage.EditAddress(_settings, this));
        if (url is not null && romm is not null)
        {
            var (value, colour, detail) = RommPage.Describe(romm);
            var connection = AddRow("Connection", detail, romm.Checking ? "Checking…" : value, () => RommPage.CheckOrTrust(_settings, this, romm));
            connection.ValueColour = colour;
            AddSignInRows(romm);
        }

        AddRow("Finish", "Starts the launcher and looks for your games", activated: Finish);
    }

    private void AddSignInRows(RommLink romm)
    {
        if (Created is not { } profile)
        {
            return;
        }

        if (romm.Status.State == RommState.Online)
        {
            // Nothing would sync while its saves aren't managed (P5): its edit screen links it later.
            if (!profile.ManageSaves)
            {
                return;
            }

            AddRow($"Link {profile.Name}'s saves", "So your saves sync with your RomM account", activated: () => Layer.Push(new RommAccountPanel(_settings, profile)));
            return;
        }

        // Signing in needs a server that answers and wants a token: the connection row deals with the rest first.
        if (romm.Status.State is not (RommState.NoToken or RommState.Refused))
        {
            return;
        }

        AddRow("Sign in", "Your RomM username and password, used once and never kept", _signingIn ? "Signing in…" : null, AskForUsername);
        AddRow("Other ways to sign in", "A pairing code or a token, on the RomM page", activated: () => Layer.Push(new RommPage(_settings)));
    }

    private void AskForUsername()
    {
        if (_signingIn || Created is not { } profile)
        {
            return;
        }

        OnScreenKeyboard.Open(Layer, new KeyboardRequest(
            "RomM username",
            string.Empty,
            username => OnScreenKeyboard.Open(Layer, new KeyboardRequest(
                $"{username.Trim()}'s RomM password",
                string.Empty,
                password => SignIn(profile, username.Trim(), password),
                Secret: true,
                Subtitle: "Used once and never kept. Show reveals what you've typed",
                Validate: text => text.Length == 0 ? "Type the password." : null)),
            Placeholder: profile.Name,
            Validate: text => string.IsNullOrWhiteSpace(text) ? "Type the username." : null));
    }

    /// <summary>Signs in on the thread pool (<see cref="RommAccounts.SignInAsync"/>), then saves both tokens and records the link.</summary>
    private void SignIn(Launcher.Core.Config.Profile profile, string username, string password)
    {
        _signingIn = true;
        ShowStatus("Signing in…", UiStyle.Dim);
        Rebuild();
        var accounts = Accounts();
        _ = Task.Run(async () =>
        {
            RommSignInResult? signedIn = null;
            string? failure = null;
            try
            {
                signedIn = await accounts.SignInAsync(profile, username, password, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e) when (e is ProviderException or InvalidOperationException or System.Net.Http.HttpRequestException)
            {
                failure = $"Not signed in: {e.Message}";
                GD.PrintErr($"RomM: {failure}");
            }

            _settings.Ui.Queue.Post(() => SignedIn(profile, signedIn, failure, accounts));
        });
    }

    private void SignedIn(Launcher.Core.Config.Profile profile, RommSignInResult? signedIn, string? failure, RommAccounts accounts)
    {
        _signingIn = false;
        if (!IsInstanceValid(this))
        {
            return;
        }

        if (signedIn is null)
        {
            ShowStatus(failure, UiStyle.Bad, 0);
            Rebuild();
            return;
        }

        var saved = signedIn.CanWrite
            ? $"Signed in as {signedIn.Link.Account.Username}."
            : $"Signed in as {signedIn.Link.Account.Username}. Your RomM account can only read, so Save to RomM needs an Editor's.";
        _settings.Save(this,
            [
                new ConfigEdit(ConfigFileKind.Secrets, ["romm", "token"], signedIn.DeviceToken),
                new ConfigEdit(ConfigFileKind.Secrets, [ProviderAccounts.ProfilesSection, profile.Id, ProviderAccounts.ProfileRommTokenKey], signedIn.Link.Token),
            ],
            saved,
            then: result =>
            {
                if (!result.Saved)
                {
                    return;
                }

                _ = Task.Run(async () =>
                {
                    try
                    {
                        await accounts.SaveAsync(signedIn.Link, CancellationToken.None).ConfigureAwait(false);
                    }
                    catch (Exception e)
                    {
                        GD.PushError($"RomM: {profile.Id}'s link couldn't be recorded: {e.Message}");
                    }

                    // A check that finds the server online syncs it, then the profile's saves.
                    _settings.Ui.Queue.Post(() => _settings.Romm?.Check(sync: true));
                });
            });
    }

    private RommAccounts Accounts()
    {
        var configDir = _settings.Services.Paths.ConfigDir;
        return new RommAccounts(_settings.Services.Library, id => ProviderAccounts.Load(configDir, builtIn: ProviderAccounts.BuiltIn).Accounts.ProfileRommToken(id));
    }
}
