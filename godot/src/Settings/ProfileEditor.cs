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
/// One profile's edit screen (A5 Profiles): play as them, change their avatar, rename them, whether the launcher
/// manages their saves (P5), their RomM account (R2), their RetroAchievements account, their PIN (optional, any profile's: P4) and role, or remove them,
/// each row only where the current profile may
/// (<see cref="ProfileRules"/>, P2). Opened from the Profiles page (A on a player) and from the profile picker (X on a
/// tile, P1). Also the profiles' shared steps: a name on the on-screen keyboard, adding a profile (its role), and the
/// first profile's save, which moves the favourites and play history there were into it.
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
                    PinPad.Choose(settings.Ui, profile, "4 to 8 digits, asked when someone switches to this profile", hash => settings.SavePin(from, profile, hash, "PIN saved."));
                    break;
                case "no-pin":
                    settings.SavePin(from, profile, null, "PIN removed.");
                    break;
                case "admin":
                    settings.SetRole(from, profile, ProfileRole.Admin);
                    break;
                case "user":
                    settings.SetRole(from, profile, ProfileRole.User);
                    break;
                case "romm":
                    from.Layer.Push(new RommAccountPanel(settings, profile));
                    break;
                case "retroachievements":
                    RetroAchievementsAccount.Open(settings, from, profile);
                    break;
                case "avatar":
                    from.Layer.Push(new AvatarChooser(settings, profile));
                    break;
                case "saves":
                    ChangeManageSaves(settings, from, profile);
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
            choices.Add(new Choice("play", $"Play as {profile.Name}", profile.HasPin ? "Asks for their PIN" : "Their favourites, play history and saves"));
        }

        if (rules.CanEdit(profile))
        {
            choices.Add(new Choice("avatar", own ? "Change your avatar" : "Change their avatar", "One of the launcher's, or an image"));
            choices.Add(new Choice("rename", "Rename", "Its saves stay where they are"));
        }

        // P5: its own choice, or an Admin's for anyone, as its name is.
        if (rules.CanEdit(profile))
        {
            choices.Add(profile.ManageSaves
                ? new Choice("saves", "Don't manage saves", own ? "Leave your saves in each emulator's own folders" : "Leave their saves in each emulator's own folders")
                : new Choice("saves", "Manage saves", own ? "Keep your saves in your own folder and sync them with RomM" : "Keep their saves in their own folder and sync them with RomM"));
        }

        // R2: the RomM user its saves sync with, once there's a server.
        if (settings.Config.Settings.Romm.Url is not null && rules.CanLinkRomm(profile))
        {
            choices.Add(new Choice("romm", "RomM account", !profile.ManageSaves ? "Nothing syncs while saves aren't managed" : own ? "Your saves sync with your own account on the RomM server" : "Their saves sync with their own account on the RomM server"));
        }

        if (rules.CanEdit(profile))
        {
            choices.Add(new Choice("retroachievements", "RetroAchievements account", profile.RetroAchievements is { } account ? RetroAchievementsAccount.Describe(account)
                : own ? "To see your achievements on a game's page, and unlock them as you play" : "To see their achievements on a game's page, and unlock them as they play"));
        }

        if (rules.CanSetPin(profile))
        {
            AddPinChoices(choices, profile, own);
        }

        if (rules.CanChangeRole(profile, ProfileRole.Admin))
        {
            choices.Add(new Choice("admin", "Make them an Admin", "They can change every setting"));
        }

        if (rules.CanChangeRole(profile, ProfileRole.User))
        {
            choices.Add(new Choice("user", own ? "Make yourself a User" : "Make them a User", "Only playing and browsing"));
        }

        if (rules.CanRemove(profile))
        {
            choices.Add(new Choice("remove", "Remove", "Their saves stay in the save folder"));
        }

        return choices;
    }

    /// <summary>The PIN's rows (P4): set one, or change or remove it; for another profile (an Admin's to do), "a new PIN" is for one forgotten.</summary>
    private static void AddPinChoices(List<Choice> choices, Profile profile, bool own)
    {
        if (!profile.HasPin)
        {
            choices.Add(new Choice("pin", own ? "Set a PIN" : "Set a PIN for them", own ? "Optional. Asked when someone switches to you" : "Asked when someone switches to them"));
            return;
        }

        choices.Add(own ? new Choice("pin", "Change your PIN", "Asked when someone switches to you") : new Choice("pin", "Set a new PIN", "If they've forgotten theirs"));
        choices.Add(new Choice("no-pin", own ? "Remove your PIN" : "Remove their PIN", own ? "Then anyone can switch to you" : "Then anyone can switch to them"));
    }

    /// <summary>
    /// Adds a profile (P2): its name, then, when the current profile may add an Admin, Admin or User; then its avatar.
    /// A User adds only Users. No PIN: it sets one from its edit screen if it wants (P4). Not the first profile: the
    /// setup makes that one.
    /// </summary>
    public static void Add(SettingsController settings, UiPanel from)
    {
        ArgumentNullException.ThrowIfNull(settings);
        ArgumentNullException.ThrowIfNull(from);
        AskName(from.Layer, string.Empty, name =>
        {
            if (!settings.Services.Config.Settings.Profiles.Rules.CanAdd(ProfileRole.Admin))
            {
                AddAs(settings, from, name, ProfileRole.User);
                return;
            }

            List<Choice> roles =
            [
                new("user", "User", "Plays and browses, with their own favourites and saves; changes no settings"),
                new("admin", "Admin", "Can also change settings"),
            ];
            from.Layer.Push(new ChoicePanel($"Add {name}", "Admin or User?", roles, "user",
                choice => AddAs(settings, from, name, choice.Id == "admin" ? ProfileRole.Admin : ProfileRole.User)));
        });
    }

    private static void AddAs(SettingsController settings, UiPanel from, string name, ProfileRole role) =>
        settings.AddProfile(from, name, role, profile => from.Layer.Push(new AvatarChooser(settings, profile)));

    /// <summary>A profile's name, typed on the on-screen keyboard; <paramref name="done"/> gets it trimmed.</summary>
    public static void AskName(UiLayer layer, string text, Action<string> done, string title = "Profile name") =>
        OnScreenKeyboard.Open(layer, new KeyboardRequest(
            title,
            text,
            value => done(value.Trim()),
            Placeholder: "Who's playing?",
            Validate: value => string.IsNullOrWhiteSpace(value) ? "Type a name." : null));

    /// <summary>
    /// Saves <paramref name="edits"/>, which make the first profile (P4: the setup's), giving the favourites and play
    /// history of <paramref name="fromProfile"/> (<c>''</c>, from before profiles) to <paramref name="toProfile"/> first,
    /// so the lists read once the config applies find them. They're given back if the save fails; <paramref name="then"/>
    /// runs once it's saved and applied.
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

    /// <summary>
    /// Turns <paramref name="profile"/>'s save management off or on (P5), saying first what becomes of the saves there
    /// are: off, they stay in its folder (never copied back over an emulator's own); on, a copy of the emulators' is offered.
    /// </summary>
    private static void ChangeManageSaves(SettingsController settings, UiPanel from, Profile profile)
    {
        if (profile.ManageSaves)
        {
            var folder = Path.Combine(settings.Services.Config.Settings.Profiles.SaveRootOf(settings.Services.Paths.DataDir), profile.Id);
            ConfirmDialog.Ask(from.Layer, $"Stop managing {profile.Name}'s saves?",
                $"Each emulator will use its own save folder, and nothing will sync with RomM. The saves made so far stay in {folder}. They aren't copied back, so games may show older saves or none. " +
                "Games, updates and DLC installed inside Vita3K, RPCS3, Cemu or Eden may need installing again.",
                "Don't manage", "Cancel", yes =>
                {
                    if (yes)
                    {
                        settings.Save(from, [SettingsController.ManageSavesEdit(profile.Id, false)], $"{profile.Name}'s saves are left to the emulators.");
                    }
                });
            return;
        }

        List<Choice> choices =
        [
            new("copy", "Copy in the emulators' saves", "Saves already in the profile are kept, and the emulators keep theirs"),
            new("leave", "Start with what's in the profile", "The emulators' saves aren't copied"),
        ];
        from.Layer.Push(new ChoicePanel($"Manage {profile.Name}'s saves", "Copy the saves your emulators have now into the profile?", choices, null, choice =>
            settings.Save(from, [SettingsController.ManageSavesEdit(profile.Id, true)], $"The launcher manages {profile.Name}'s saves.", _ =>
            {
                if (choice.Id == "copy")
                {
                    settings.Jobs.CopySavesInto(profile);
                }
            })));
    }

    private static void Remove(SettingsController settings, UiPanel from, Profile profile)
    {
        var profiles = settings.Services.Config.Settings.Profiles;
        var saveRoot = profiles.SaveRootOf(settings.Services.Paths.DataDir);
        var message = $"Their saves stay in {Path.Combine(saveRoot, profile.Id)}, and their favourites and play history stay in the library, so a new profile with the same name gets them back.";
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
                SettingsController.ManageSavesEdit(profile.Id, true),
                .. RetroAchievementsAccount.Edits(profile.Id, null, null),
                SettingsController.PinEdit(profile.Id, null),
                new(ConfigFileKind.Secrets, [Launcher.Core.Scraping.ProviderAccounts.ProfilesSection, profile.Id, Launcher.Core.Scraping.ProviderAccounts.ProfileRommTokenKey], null),
            ];

            // Removing yourself ends your turn: whoever plays next is chosen at the start-up picker, with their PIN if they have one (P2, P4).
            var self = profile.Id == profiles.Current?.Id;
            if (self)
            {
                var next = profiles.List.FirstOrDefault(p => p.Id != profile.Id && p.Role == ProfileRole.User) ?? profiles.List.FirstOrDefault(p => p.Id != profile.Id);
                edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], next?.Id));
            }

            // Its RomM token is revoked while it's still in secrets.toml (R2), then it's removed; its saves stay, on both sides.
            UnlinkRomm(settings, profile.Id, () =>
                settings.Save(from, edits, $"{profile.Name} removed.", self ? _ => settings.ChooseProfileAgain?.Invoke() : null));
        }, destructive: true);
    }
}
