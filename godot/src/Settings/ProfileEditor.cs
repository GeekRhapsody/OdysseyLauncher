using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>
/// One profile's edit screen (A5 Profiles): play as them, change their avatar, rename them, their RomM account (R2),
/// their PIN and role, or remove them, each row only where the current profile may (<see cref="ProfileRules"/>, P2). Opened from the Profiles
/// page (A on a player) and from the profile picker (X on a tile, P1). Also the profiles' shared steps: a name on the
/// on-screen keyboard, adding a profile (its role and an Admin's PIN), and a save that turns profiles on or off, moving
/// the favourites and play history.
/// </summary>
public static class ProfileEditor
{
    /// <param name="from">The panel the edit screen opens over, which shows how a save went.</param>
    /// <param name="play">What "Play as" does; null switches to the profile.</param>
    public static void Open(SettingsController settings, UiPanel from, Profile profile, Action<Profile>? play = null)
    {
        ArgumentNullException.ThrowIfNull(settings);
        ArgumentNullException.ThrowIfNull(from);
        ArgumentNullException.ThrowIfNull(profile);
        from.Layer.Push(new ChoicePanel(profile.Name, RoleText(profile.Role), Choices(settings.Services, profile), null, choice =>
        {
            switch (choice.Id)
            {
                case "play" when play is not null:
                    play(profile);
                    break;
                case "play" when settings.Services.Config.Settings.Profiles.Rules.NeedsPin(profile):
                    PinPad.Ask(settings, from, profile, () => settings.SwitchProfile(from, profile));
                    break;
                case "play":
                    settings.SwitchProfile(from, profile);
                    break;
                case "pin":
                    PinPad.Choose(settings.Ui, profile, "4 to 8 digits, asked for when someone switches to them", hash => settings.SavePin(from, profile, hash, "PIN saved."));
                    break;
                case "admin":
                    PinPad.Choose(settings.Ui, profile, "An Admin has a PIN: 4 to 8 digits", hash => settings.SavePin(from, profile, hash, $"{profile.Name} is an Admin."));
                    break;
                case "user":
                    settings.MakeUser(from, profile);
                    break;
                case "romm":
                    from.Layer.Push(new RommAccountPanel(settings, profile));
                    break;
                case "avatar":
                    from.Layer.Push(new AvatarChooser(settings, profile));
                    break;
                case "rename":
                    AskName(from.Layer, profile.Name, name =>
                        settings.Save(from, [new ConfigEdit(ConfigFileKind.Settings, ["profiles", profile.Id, "name"], name)], "Renamed."));
                    break;
                default:
                    Remove(settings, from, profile);
                    break;
            }
        }));
    }

    /// <summary>"Admin" or "User", as the Profiles page and the edit screen show a profile's role.</summary>
    public static string RoleText(ProfileRole role) => role == ProfileRole.Admin ? "Admin" : "User";

    /// <summary>The edit screen's rows for <paramref name="profile"/>: only what the current profile may do to it (P2).</summary>
    private static List<Choice> Choices(Boot.AppServices settings, Profile profile)
    {
        var profiles = settings.Config.Settings.Profiles;
        var rules = profiles.Rules;
        var own = profile.Id == profiles.Current?.Id;
        var choices = new List<Choice>();
        if (!own)
        {
            choices.Add(new Choice("play", $"Play as {profile.Name}", profile.Role == ProfileRole.Admin ? "Asks for their PIN" : "Their favourites, play history and saves"));
        }

        if (rules.CanEdit(profile))
        {
            choices.Add(new Choice("avatar", own ? "Change your avatar" : "Change their avatar", "One of the launcher's, or an image"));
            choices.Add(new Choice("rename", "Rename", "Its saves stay where they are"));
        }

        // R2: the RomM user its saves sync with, once there's a server.
        if (settings.Config.Settings.Romm.Url is not null && rules.CanLinkRomm(profile))
        {
            choices.Add(new Choice("romm", "RomM account", own ? "Your saves sync with your own account on the RomM server" : "Their saves sync with their own account on the RomM server"));
        }

        if (rules.CanSetPin(profile))
        {
            choices.Add(own ? new Choice("pin", "Change your PIN", "Asked for when someone switches to you") : new Choice("pin", "Set a new PIN", "If they've forgotten theirs"));
        }

        if (rules.CanChangeRole(profile, ProfileRole.Admin))
        {
            choices.Add(new Choice("admin", "Make them an Admin", "They can change every setting; they set a PIN now"));
        }

        if (rules.CanChangeRole(profile, ProfileRole.User))
        {
            choices.Add(new Choice("user", own ? "Make yourself a User" : "Make them a User", "Only playing and browsing; the PIN is removed"));
        }

        if (rules.CanRemove(profile))
        {
            choices.Add(new Choice("remove", "Remove", "Their saves stay in the save folder"));
        }

        return choices;
    }

    /// <summary>
    /// Adds a profile (P2): its name, then, when the current profile may add an Admin, Admin or User, and an Admin's PIN
    /// twice; then its avatar. A User adds only Users. Not the first profile: the Profiles page adds that one.
    /// </summary>
    public static void Add(SettingsController settings, UiPanel from)
    {
        ArgumentNullException.ThrowIfNull(settings);
        ArgumentNullException.ThrowIfNull(from);
        AskName(from.Layer, string.Empty, name =>
        {
            if (!settings.Services.Config.Settings.Profiles.Rules.CanAdd(ProfileRole.Admin))
            {
                AddAs(settings, from, name, ProfileRole.User, null);
                return;
            }

            List<Choice> roles =
            [
                new("user", "User", "Plays and browses, with their own favourites and saves; changes no settings"),
                new("admin", "Admin", "Can also change settings; needs a PIN"),
            ];
            from.Layer.Push(new ChoicePanel($"Add {name}", "Admin or User?", roles, "user", choice =>
            {
                if (choice.Id == "user")
                {
                    AddAs(settings, from, name, ProfileRole.User, null);
                    return;
                }

                PinPad.Choose(settings.Ui, new Profile(string.Empty, name), "An Admin's PIN: 4 to 8 digits, asked for when someone switches to them",
                    hash => AddAs(settings, from, name, ProfileRole.Admin, hash));
            }));
        });
    }

    private static void AddAs(SettingsController settings, UiPanel from, string name, ProfileRole role, string? hash) =>
        settings.AddProfile(from, name, role, hash, profile => from.Layer.Push(new AvatarChooser(settings, profile)));

    /// <summary>A profile's name, typed on the on-screen keyboard; <paramref name="done"/> gets it trimmed.</summary>
    public static void AskName(UiLayer layer, string text, Action<string> done) =>
        OnScreenKeyboard.Open(layer, new KeyboardRequest(
            "Profile name",
            text,
            value => done(value.Trim()),
            Placeholder: "Who's playing?",
            Validate: value => string.IsNullOrWhiteSpace(value) ? "Type a name." : null));

    /// <summary>
    /// Saves <paramref name="edits"/>, which turn profiles on or off, giving the favourites and play history of
    /// <paramref name="fromProfile"/> to <paramref name="toProfile"/> first, so the lists read once the config applies
    /// find them. They're given back if the save fails; <paramref name="then"/> runs once it's saved and applied.
    /// </summary>
    public static void SaveMoving(SettingsController settings, UiPanel from, List<ConfigEdit> edits, string saved, string fromProfile, string toProfile, Action? then = null)
    {
        ArgumentNullException.ThrowIfNull(settings);
        ArgumentNullException.ThrowIfNull(from);
        from.ShowStatus("Saving…", UiStyle.Dim);
        var writer = settings.Writer();
        var library = settings.Services.Library;
        _ = Task.Run(async () =>
        {
            ConfigSaveResult result;
            try
            {
                await library.MoveUserDataAsync(fromProfile, toProfile, CancellationToken.None).ConfigureAwait(false);
                result = SettingsController.Write(writer, edits);
                if (!result.Saved)
                {
                    await library.MoveUserDataAsync(toProfile, fromProfile, CancellationToken.None).ConfigureAwait(false);
                }
            }
            catch (Exception e)
            {
                GD.PushError($"Profiles: the favourites and play history couldn't be moved: {e.Message}");
                result = new ConfigSaveResult($"The favourites and play history couldn't be moved: {e.Message}", [], null, null);
            }

            settings.Ui.Queue.Post(() => settings.Apply(from, edits, result, saved, then is null ? null : _ => then()));
        });
    }

    /// <summary>R2: a removed profile's RomM link goes, its token revoked, on the thread pool (a failure is logged); then <paramref name="then"/>, on the main thread.</summary>
    private static void UnlinkRomm(SettingsController settings, string profileId, Action then)
    {
        var configDir = settings.Services.Paths.ConfigDir;
        var accounts = new Launcher.Core.Romm.RommAccounts(settings.Services.Library,
            id => Launcher.Core.Scraping.ProviderAccounts.Load(configDir, builtIn: Launcher.Core.Scraping.ProviderAccounts.BuiltIn).Accounts.ProfileRommToken(id));
        _ = Task.Run(async () =>
        {
            try
            {
                await accounts.UnlinkAsync(profileId, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushError($"RomM: {profileId}'s link couldn't be removed: {e.Message}");
            }

            settings.Ui.Queue.Post(then);
        });
    }

    private static void Remove(SettingsController settings, UiPanel from, Profile profile)
    {
        var profiles = settings.Services.Config.Settings.Profiles;
        var saveRoot = profiles.SaveRootOf(settings.Services.Paths.DataDir);
        var last = profiles.List.Count == 1;
        var message = last
            ? $"Their saves stay in {Path.Combine(saveRoot, profile.Id)}. With no profiles, emulators go back to their own save folders, and the favourites and play history become everyone's again."
            : $"Their saves stay in {Path.Combine(saveRoot, profile.Id)}, and their favourites and play history stay in the library, so a new profile with the same name gets them back.";
        ConfirmDialog.Ask(from.Layer, $"Remove {profile.Name}?", message, "Remove", "Keep", yes =>
        {
            if (!yes)
            {
                return;
            }

            List<ConfigEdit> edits =
            [
                new(ConfigFileKind.Settings, ["profiles", profile.Id, "name"], null),
                new(ConfigFileKind.Settings, ["profiles", profile.Id, "avatar"], null),
                new(ConfigFileKind.Settings, ["profiles", profile.Id, "role"], null),
                SettingsController.PinEdit(profile.Id, null),
                new(ConfigFileKind.Secrets, [Launcher.Core.Scraping.ProviderAccounts.ProfilesSection, profile.Id, Launcher.Core.Scraping.ProviderAccounts.ProfileRommTokenKey], null),
            ];

            // Removing yourself ends your turn: whoever plays next is chosen at the start-up picker, an Admin with its PIN (P2).
            var self = profile.Id == profiles.Current?.Id;
            if (self)
            {
                var next = profiles.List.FirstOrDefault(p => p.Id != profile.Id && p.Role == ProfileRole.User) ?? profiles.List.FirstOrDefault(p => p.Id != profile.Id);
                edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], next?.Id));
            }

            // Its RomM token is revoked while it's still in secrets.toml (R2), then it's removed; its saves stay, on both sides.
            UnlinkRomm(settings, profile.Id, () =>
            {
                if (last)
                {
                    SaveMoving(settings, from, edits, $"{profile.Name} removed.", profile.Id, string.Empty);
                }
                else
                {
                    settings.Save(from, edits, $"{profile.Name} removed.", self ? _ => settings.ChooseProfileAgain?.Invoke() : null);
                }
            });
        }, destructive: true);
    }
}
