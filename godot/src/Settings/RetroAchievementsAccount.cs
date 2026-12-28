using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.RetroAchievements;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// A profile's RetroAchievements account (docs/ARCHITECTURE.md A5 "RetroAchievements"), from its edit screen and a game's
/// RetroAchievements tab. Signed in, with the password typed once and never kept, emulators play with it too (<see cref="Launcher.Core.Launching.LaunchAchievements"/>); with only
/// its username, looked up with the launcher's key, its progress shows and that's all. The name goes in settings.toml
/// with the account's permanent id, the token in secrets.toml. Only where
/// <see cref="Launcher.Core.Profiles.ProfileRules.CanEdit"/> allows.
/// </summary>
public static class RetroAchievementsAccount
{
    /// <summary>Signs in, adds the username alone, or changes or removes the account there is.</summary>
    public static void Open(SettingsController settings, UiPanel from, Profile profile)
    {
        ArgumentNullException.ThrowIfNull(settings);
        ArgumentNullException.ThrowIfNull(from);
        ArgumentNullException.ThrowIfNull(profile);
        from.Layer.Push(new ChoicePanel("RetroAchievements account", profile.RetroAchievements is { } now ? Describe(now) : null, Choices(profile.RetroAchievements), null, choice =>
        {
            switch (choice.Id)
            {
                case "sign-in":
                    AskToSignIn(settings, from, profile);
                    break;
                case "name":
                    AskName(settings, from, profile);
                    break;
                case "sign-out":
                    settings.Save(from, [TokenEdit(profile.Id, null)], "Signed out. Their progress still shows.");
                    break;
                default:
                    settings.Save(from, Edits(profile.Id, null, null), $"{profile.RetroAchievements?.Name} removed.");
                    break;
            }
        }));
    }

    /// <summary>An account at a glance: its name, and whether emulators play with it.</summary>
    public static string Describe(RaAccount account)
    {
        ArgumentNullException.ThrowIfNull(account);
        return account.SignedIn ? $"{account.Name}, signed in" : $"{account.Name}, progress only";
    }

    /// <summary>The profile's lines for <paramref name="user"/> and its token; null removes them. A name typed alone takes the token of the last with it.</summary>
    public static List<ConfigEdit> Edits(string profileId, RaUser? user, string? token) =>
    [
        new(ConfigFileKind.Settings, ["profiles", profileId, "retroachievements"], user?.Name),
        new(ConfigFileKind.Settings, ["profiles", profileId, "retroachievements_id"], user?.Id),
        TokenEdit(profileId, token),
    ];

    private static ConfigEdit TokenEdit(string profileId, string? token) =>
        new(ConfigFileKind.Secrets, [ProviderAccounts.ProfilesSection, profileId, ProviderAccounts.ProfileRetroAchievementsTokenKey], token);

    private static List<Choice> Choices(RaAccount? account) => account switch
    {
        null =>
        [
            new("sign-in", "Sign in", "Shows your progress, and unlocks achievements in RetroArch, PCSX2, Dolphin and PPSSPP"),
            new("name", "Only show my progress", "Your username, with no password"),
        ],
        { SignedIn: false } =>
        [
            new("sign-in", "Sign in", "Unlocks achievements in the games you play in RetroArch, PCSX2, Dolphin and PPSSPP"),
            new("name", "Change the username", $"Now {account.Name}"),
            new("remove", "Remove the account", "Its achievements stay on RetroAchievements"),
        ],
        _ =>
        [
            new("sign-in", "Sign in again", "If the password has changed, or as someone else"),
            new("sign-out", "Sign out", "Your progress still shows, but games you play here unlock nothing for it"),
            new("remove", "Remove the account", "Its achievements stay on RetroAchievements"),
        ],
    };

    private static void AskToSignIn(SettingsController settings, UiPanel from, Profile profile) =>
        OnScreenKeyboard.Open(from.Layer, new KeyboardRequest(
            "RetroAchievements username",
            profile.RetroAchievements?.Name ?? string.Empty,
            name => OnScreenKeyboard.Open(from.Layer, new KeyboardRequest(
                $"{name.Trim()}'s RetroAchievements password",
                string.Empty,
                password => SignIn(settings, from, profile, name.Trim(), password),
                Secret: true,
                Subtitle: "Used once to sign in, never kept. Show reveals what you've typed",
                Validate: ConfigInput.CheckCredential)),
            Placeholder: profile.Name,
            Subtitle: $"{profile.Name}'s name on retroachievements.org",
            Validate: ConfigInput.CheckCredential));

    private static void AskName(SettingsController settings, UiPanel from, Profile profile) =>
        OnScreenKeyboard.Open(from.Layer, new KeyboardRequest(
            "RetroAchievements username",
            profile.RetroAchievements?.Name ?? string.Empty,
            name => Look(settings, from, "Looking for the player…",
                async service => await service.FindUserAsync(name.Trim(), CancellationToken.None).ConfigureAwait(false) is { } user ? (user, null) : null,
                $"RetroAchievements has no player called {name.Trim()}. Check the spelling.",
                (user, _) => settings.Save(from, Edits(profile.Id, user, null), $"{profile.Name} is {user.Name} on RetroAchievements.")),
            Placeholder: profile.Name,
            Subtitle: $"{profile.Name}'s name on retroachievements.org. No password is needed",
            Validate: ConfigInput.CheckCredential));

    private static void SignIn(SettingsController settings, UiPanel from, Profile profile, string name, string password) =>
        Look(settings, from, "Signing in…",
            async service =>
            {
                var signedIn = await service.SignInAsync(name, password, CancellationToken.None).ConfigureAwait(false);
                return (signedIn.User, signedIn.Token);
            },
            string.Empty,
            (user, token) =>
            {
                // The id there was, when it's the same player and the launcher's key couldn't say.
                var known = user.Id is null && profile.RetroAchievements is { } last && last.Name.Equals(user.Name, StringComparison.OrdinalIgnoreCase) ? user with { Id = last.Id } : user;
                settings.Save(from, Edits(profile.Id, known, token), $"Signed in. Games {profile.Name} plays unlock achievements for {user.Name}.");
            });

    /// <summary>Asks RetroAchievements on the thread pool, then <paramref name="found"/> on the main thread; a refusal is told.</summary>
    /// <param name="none">What's told when the answer is null: there's no such player.</param>
    private static void Look(
        SettingsController settings, UiPanel from, string status, Func<RaService, Task<(RaUser User, string? Token)?>> ask, string none, Action<RaUser, string?> found)
    {
        from.ShowStatus(status, UiStyle.Dim);
        var (service, queue) = (settings.Services.RetroAchievements, settings.Ui.Queue);
        _ = Task.Run(async () =>
        {
            (RaUser User, string? Token)? answer = null;
            var problem = none;
            try
            {
                answer = await ask(service).ConfigureAwait(false);
            }
            catch (ProviderException e)
            {
                problem = e.Failure is ProviderFailure.Transient ? RaService.Explain(e) : e.Message;
            }
            catch (InvalidOperationException)
            {
                problem = "The launcher needs a RetroAchievements web API key first. An Admin adds it in Settings, Library, RetroAchievements.";
            }
            catch (Exception e)
            {
                GD.PushError($"RetroAchievements: the account couldn't be checked: {e.GetType().Name}");
                problem = "The account couldn't be checked.";
            }

            queue.Post(() =>
            {
                if (!GodotObject.IsInstanceValid(from))
                {
                    return;
                }

                from.ShowStatus(null);
                if (answer is { } user)
                {
                    found(user.User, user.Token);
                }
                else
                {
                    ConfirmDialog.Tell(settings.Layer, "RetroAchievements account", problem);
                }
            });
        });
    }
}
