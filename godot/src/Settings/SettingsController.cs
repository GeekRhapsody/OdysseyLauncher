using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>
/// The main settings screen's logic (M7): opens it, saves what its pages change and applies it without a restart.
/// A save runs on the thread pool through <see cref="ConfigWriter"/> (the user's TOML files, comments kept, only
/// changed values, validated first; credentials to secrets.toml only). Then, on the main thread, the new config goes
/// to the library and launcher at once, a new theme is switched to, ROM folder changes rescan what they affect, and
/// new credentials or scraping settings give the next scrape a new service.
/// </summary>
public sealed class SettingsController(AppServices services, UiContext ui, LibraryJobs jobs)
{
    public AppServices Services { get; } = services;

    public UiContext Ui { get; } = ui;

    public LibraryJobs Jobs { get; } = jobs;

    public UiLayer Layer => Ui.Layer;

    /// <summary>The item options (M7 part 2), which a system's page also shows: its models and "scrape this system".</summary>
    public Options.ItemOptions? Options { get; set; }

    /// <summary>The RomM server's link (A5 RomM), for its page; set when the settings are built.</summary>
    public RommLink? Romm { get; set; }

    /// <summary>The device's battery and network, read for the status indicators; null until the warm-up builds them.</summary>
    public DeviceStatusMonitor? DeviceStatus { get; set; }

    /// <summary>Main thread: config changed (the navigator refreshes what it shows, the launcher uses it next launch).</summary>
    public event Action<AppConfig>? ConfigApplied;

    /// <summary>Main thread: a theme was chosen and saved; the navigator switches to it.</summary>
    public event Action<string>? ThemeChosen;

    /// <summary>
    /// Main thread: the media folder is another one now (moved, or settings name a folder that has media already), with
    /// its path. The texture streamer reads sources there, and the navigator loads the theme again (per-game models'
    /// paths) and rescans (indexing it).
    /// </summary>
    public event Action<string>? MediaFolderChanged;

    /// <summary>
    /// Main thread: a theme's files changed on disk (a download installed or updated it, 2026-10-16), with its id; the
    /// navigator loads it again if it's the theme in use.
    /// </summary>
    public event Action<string>? ThemeUpdated;

    /// <summary><c>--themes-list</c>: a local theme list the downloader reads instead of fetching the published one.</summary>
    public string? ThemesList { get; set; }

    /// <summary>The theme downloader (A6 Downloading themes), made the first time its page opens.</summary>
    public ThemeDownloader Themes => _themes ??= new ThemeDownloader(this, ThemesList);

    private ThemeDownloader? _themes;

    /// <summary><c>--update-feed</c>: a local folder "Check for updates" reads releases from instead of GitHub.</summary>
    public string? UpdateFeed { get; set; }

    /// <summary>"Check for updates" (2026-10-18), made the first time it's used.</summary>
    public AppUpdater Updater => _updater ??= new AppUpdater(this, UpdateFeed);

    private AppUpdater? _updater;

    /// <summary>
    /// Main thread: makes <paramref name="profile"/> the current one (A5 Profiles), saved as settings.toml's
    /// <c>current</c> so it's the one at the next start; <paramref name="then"/> runs once it's applied.
    /// </summary>
    public void SwitchProfile(UiPanel from, Profile profile, Action? then = null)
    {
        ArgumentNullException.ThrowIfNull(profile);
        GD.Print($"Profiles: switching to '{profile.Id}'.");
        Save(from, [new ConfigEdit(ConfigFileKind.Settings, ["profiles", "current"], profile.Id)], $"Playing as {profile.Name}",
            then is null ? null : _ => then());
    }

    /// <summary>
    /// Main thread: adds a profile called <paramref name="name"/> with <paramref name="role"/> (P2) and the first
    /// built-in avatar no profile has (P1), with no PIN (P4: it sets one from its edit screen if it wants);
    /// <paramref name="then"/> gets it once it's saved and applied. Not the first profile: the setup makes that one,
    /// giving it what there was before profiles.
    /// </summary>
    public void AddProfile(UiPanel from, string name, ProfileRole role, Action<Profile>? then = null)
    {
        var profiles = Services.Config.Settings.Profiles;
        var id = profiles.NewId(name);
        var profile = new Profile(id, name, Avatars.NextFree(profiles, id), role);
        var edits = NewProfileEdits(profile, null);
        if (role == ProfileRole.Admin)
        {
            edits.AddRange(AdminsKept(null));
        }

        Save(from, edits, $"{name} added.", then is null ? null : _ => then(profile));
    }

    /// <summary>
    /// Every Admin's <c>role</c> written out but <paramref name="except"/>'s (P2): after an upgrade, the first profile
    /// is the Admin only while no profile says <c>role = "admin"</c>, so another written as one would make it a User.
    /// </summary>
    private List<ConfigEdit> AdminsKept(string? except)
    {
        var edits = new List<ConfigEdit>();
        foreach (var profile in Services.Config.Settings.Profiles.List)
        {
            if (profile.Role == ProfileRole.Admin && profile.Id != except)
            {
                edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", profile.Id, "role"], "admin"));
            }
        }

        return edits;
    }

    /// <summary>
    /// Main thread: gives <paramref name="profile"/> <paramref name="role"/> (P2); its PIN stays, being the profile's
    /// (P4). Never the last Admin a User: the edit screen offers it only otherwise.
    /// </summary>
    public void SetRole(UiPanel from, Profile profile, ProfileRole role)
    {
        ArgumentNullException.ThrowIfNull(profile);
        var edits = AdminsKept(profile.Id);
        edits.Add(new ConfigEdit(ConfigFileKind.Settings, ["profiles", profile.Id, "role"], RoleValue(role)));
        Save(from, edits, $"{profile.Name} is {(role == ProfileRole.Admin ? "an Admin" : "a User")}.");
    }

    /// <summary>A new profile's lines: its name, avatar and role (and its saves not managed) in settings.toml, and its PIN's hash, if it has one, in secrets.toml.</summary>
    public static List<ConfigEdit> NewProfileEdits(Profile profile, string? pinHash)
    {
        ArgumentNullException.ThrowIfNull(profile);
        List<ConfigEdit> edits =
        [
            new(ConfigFileKind.Settings, ["profiles", profile.Id, "name"], profile.Name),
            new(ConfigFileKind.Settings, ["profiles", profile.Id, "avatar"], profile.Avatar),
            new(ConfigFileKind.Settings, ["profiles", profile.Id, "role"], RoleValue(profile.Role)),
        ];
        if (!profile.ManageSaves)
        {
            edits.Add(ManageSavesEdit(profile.Id, false));
        }

        if (pinHash is not null)
        {
            edits.Add(PinEdit(profile.Id, pinHash));
        }

        return edits;
    }

    /// <summary>A profile's <c>manage_saves</c> (P5), written only when it's off: true is the default.</summary>
    public static ConfigEdit ManageSavesEdit(string profileId, bool manage) =>
        new(ConfigFileKind.Settings, ["profiles", profileId, "manage_saves"], manage ? null : false);

    /// <summary>settings.toml's <c>role</c> for <paramref name="role"/>.</summary>
    public static string RoleValue(ProfileRole role) => role == ProfileRole.Admin ? "admin" : "user";

    /// <summary>A profile's PIN hash in secrets.toml (P2); null removes it.</summary>
    public static ConfigEdit PinEdit(string profileId, string? hash) => new(ConfigFileKind.Secrets, ["profiles", profileId, "pin"], hash);

    /// <summary>Main thread: saves <paramref name="hash"/> as <paramref name="profile"/>'s PIN (P4: any profile's); null removes it.</summary>
    public void SavePin(UiPanel from, Profile profile, string? hash, string saved)
    {
        ArgumentNullException.ThrowIfNull(profile);
        GD.Print(hash is null ? $"Profiles: '{profile.Id}''s PIN removed." : $"Profiles: a new PIN for '{profile.Id}'.");
        Save(from, [PinEdit(profile.Id, hash)], saved);
    }

    /// <summary>
    /// The start-up picker (P2), set by the app: opened again, over nothing, when the current profile is removed, so
    /// whoever plays next is chosen (with their PIN, if they have one).
    /// </summary>
    public Action? ChooseProfileAgain { get; set; }

    /// <summary>
    /// Main thread: gives <paramref name="profile"/> <paramref name="avatar"/> (a built-in's id, or an image's file name
    /// in DataDir/avatars, P1), then deletes its other images there; <paramref name="then"/> runs once it's saved.
    /// </summary>
    public void SetAvatar(UiPanel from, Profile profile, string avatar, Action? then = null)
    {
        ArgumentNullException.ThrowIfNull(profile);
        Save(from, [new ConfigEdit(ConfigFileKind.Settings, ["profiles", profile.Id, "avatar"], avatar)], "Avatar saved.", applied =>
        {
            DeleteOtherAvatars(profile.Id, avatar);
            then?.Invoke();
        });
    }

    /// <summary>
    /// Once the config names <paramref name="avatar"/>, deletes the profile's other images in DataDir/avatars on the
    /// thread pool (P1); a failure is logged.
    /// </summary>
    public void DeleteOtherAvatars(string profileId, string avatar)
    {
        var (dataDir, keep) = (Services.Paths.DataDir, Avatars.IsImage(avatar) ? avatar : null);
        _ = Task.Run(() =>
        {
            try
            {
                AvatarImages.DeleteOthers(dataDir, profileId, keep);
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException)
            {
                GD.PushWarning($"Profiles: {profileId}'s old avatar images couldn't be deleted: {e.Message}");
            }
        });
    }

    /// <summary>Main thread: raises <see cref="ThemeUpdated"/>.</summary>
    public void ThemeFilesChanged(string id) => ThemeUpdated?.Invoke(id);

    /// <summary>
    /// Main thread, from the Library section and the folder pages: rescan the given systems (null: all), indexing the
    /// media folders the <see cref="RescanMedia"/> says (the navigator's rescan, so the grid refreshes after it).
    /// </summary>
    public Action<IReadOnlyList<string>?, RescanMedia>? Rescan { get; set; }

    public bool IsOpen => Layer.IsOpen;

    /// <summary>Opens the settings screen on its first tab.</summary>
    public UiPanel Open() => SettingsScreen.Open(this);

    public ConfigWriter Writer() =>
        new(Services.Paths.ConfigDir, Services.Paths.HomeDir) { CheckInstallsFor = Services.SystemsWithGames() };

    /// <summary>
    /// Checks and saves <paramref name="edits"/> off the main thread, then applies them. <paramref name="check"/>
    /// runs first on the thread pool (it may do I/O: does the folder exist?) and returns why not to save, or null.
    /// <paramref name="saved"/> is shown on <paramref name="from"/> once it's done; <paramref name="then"/> runs after.
    /// </summary>
    public void Save(UiPanel from, IReadOnlyList<ConfigEdit> edits, string saved, Action<ConfigSaveResult>? then = null, Func<string?>? check = null)
    {
        from.ShowStatus("Saving…", UiStyle.Dim);
        var writer = Writer();
        _ = Task.Run(() =>
        {
            ConfigSaveResult result;
            try
            {
                result = check?.Invoke() is { } problem ? new ConfigSaveResult(problem, [], null, null) : Write(writer, edits);
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException)
            {
                result = new ConfigSaveResult($"The settings couldn't be written: {e.Message}", [], null, null);
            }

            Ui.Queue.Post(() => Apply(from, edits, result, saved, then));
        });
    }

    /// <summary>
    /// Thread pool: writes <paramref name="edits"/> with a <see cref="Writer"/> made on the main thread, as
    /// <see cref="Save"/> does, without applying them: the caller passes the result to <see cref="Apply"/> on the main
    /// thread. For a save that's one step of a longer job (moving the media folder).
    /// </summary>
    public static ConfigSaveResult Write(ConfigWriter writer, IReadOnlyList<ConfigEdit> edits)
    {
        ArgumentNullException.ThrowIfNull(writer);
        try
        {
            return writer.Save(edits);
        }
        catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException)
        {
            return new ConfigSaveResult($"The settings couldn't be written: {e.Message}", [], null, null);
        }
    }

    /// <summary>Main thread: the new media folder is in use (<see cref="MediaFolderChanged"/>).</summary>
    public void MediaFolderMoved(string mediaDir) => MediaFolderChanged?.Invoke(mediaDir);

    /// <summary>Main thread: applies a <see cref="Write"/>'s result, or tells why it wasn't saved, as <see cref="Save"/> does.</summary>
    public void Apply(UiPanel from, IReadOnlyList<ConfigEdit> edits, ConfigSaveResult result, string saved, Action<ConfigSaveResult>? then = null)
    {
        if (!result.Saved)
        {
            from.ShowStatus(null);
            ConfirmDialog.Tell(Layer, "Not saved", result.Problem!);
            return;
        }

        if (result.Config is { } config)
        {
            Services.ApplyConfig(config);
            foreach (var diagnostic in config.Diagnostics)
            {
                if (diagnostic.Severity != Severity.Info)
                {
                    GD.Print(diagnostic.ToString());
                }
            }

            ConfigApplied?.Invoke(config.Config);
        }

        var scraperChanged = false;
        foreach (var edit in edits)
        {
            // A profile's PIN (P2) and RetroAchievements' key are in secrets.toml too, but change nothing a scrape uses.
            if (result.Accounts is not null && edit.File == ConfigFileKind.Secrets && edit.Path is not ["profiles" or Launcher.Core.RetroAchievements.RaService.Provider, ..])
            {
                scraperChanged = true;
            }

            if (edit.File == ConfigFileKind.Settings && edit.Path.Count > 0 && edit.Path[0] == "scraping")
            {
                scraperChanged = true;
            }

            if (edit.File == ConfigFileKind.Settings && edit.Path is ["display", "theme"] && edit.Value is string theme)
            {
                ThemeChosen?.Invoke(theme);
            }
        }

        if (scraperChanged)
        {
            Jobs.ScraperChanged();
        }

        GD.Print(result.ChangedFiles.Count == 0
            ? "Settings: nothing changed."
            : $"Settings: saved {string.Join(", ", result.ChangedFiles)}.");
        from.ShowStatus(result.ChangedFiles.Count == 0 ? "No change: that's already the setting." : saved, UiStyle.Good, 5);
        then?.Invoke(result);
    }
}
