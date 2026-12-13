using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;

namespace Launcher.App.Settings;

/// <summary>
/// One profile's edit screen (A5 Profiles): play as them, change their avatar, rename them or remove them. Opened from
/// the Profiles page (A on a player) and from the profile picker (X on a tile, P1). Also the profiles' shared steps: a
/// name on the on-screen keyboard, and a save that turns profiles on or off, moving the favourites and play history.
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
        var profiles = settings.Services.Config.Settings.Profiles;
        List<Choice> choices = [new("avatar", "Change their avatar", "One of the launcher's, or an image"), new("rename", "Rename", "Its saves stay where they are")];
        if (profile.Id != profiles.Current?.Id)
        {
            choices.Insert(0, new Choice("play", $"Play as {profile.Name}", "Their favourites, play history and saves"));
        }

        choices.Add(new Choice("remove", "Remove", "Their saves stay in the save folder"));
        from.Layer.Push(new ChoicePanel(profile.Name, null, choices, null, choice =>
        {
            switch (choice.Id)
            {
                case "play" when play is not null:
                    play(profile);
                    break;
                case "play":
                    settings.SwitchProfile(from, profile);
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

    private static void Remove(SettingsController settings, UiPanel from, Profile profile)
    {
        var profiles = settings.Services.Config.Settings.Profiles;
        var saveRoot = profiles.SaveRootOf(settings.Services.Paths.DataDir);
        var last = profiles.List.Count == 1;
        var message = last
            ? $"Their saves stay in {Path.Combine(saveRoot, profile.Id)}. With no profiles, emulators go back to their own save folders, and the favourites and play history become everyone's again."
            : $"Their saves stay in {Path.Combine(saveRoot, profile.Id)}, and their favourites and play history stay in the library: a profile named the same gets them back.";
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
            ];
            if (profile.Id == profiles.Current?.Id)
            {
                var next = profiles.List.FirstOrDefault(p => p.Id != profile.Id);
                edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], next?.Id));
            }

            if (last)
            {
                SaveMoving(settings, from, edits, $"{profile.Name} removed.", profile.Id, string.Empty);
            }
            else
            {
                settings.Save(from, edits, $"{profile.Name} removed.");
            }
        }, destructive: true);
    }
}
