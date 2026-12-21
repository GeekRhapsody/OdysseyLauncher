using Launcher.Core.Config;

namespace Launcher.Core.Profiles;

/// <summary>A profile's role (P2, A5 Profiles, "Roles"): settings.toml's <c>role</c>, <c>"admin"</c> or <c>"user"</c> (the default).</summary>
public enum ProfileRole
{
    User,
    Admin,
}

/// <summary>
/// When the launcher starts on the profile picker (2026-12-14, A5 Profiles, "The start-up picker"): settings.toml's
/// <c>[profiles] start_picker</c>, an Admin's setting, in <see cref="DisplayNames.StartPickers"/>' order.
/// </summary>
public enum StartPicker
{
    /// <summary>
    /// <c>"pin"</c>, the default: after a profile with a PIN, so it's asked before that profile's launcher is reached
    /// (P4; <c>"admin"</c> until then, when every Admin had one and only they did).
    /// </summary>
    Pin,

    /// <summary><c>"never"</c>: the last profile used opens straight away, with no PIN.</summary>
    Never,

    /// <summary><c>"always"</c>: whenever there are profiles, after a User too.</summary>
    Always,
}

/// <summary>
/// What only an Admin can do (P2, A5 Profiles, "Roles"). The app hides every action of these for a User, entirely:
/// a row, an option, a hint or a key that would do nothing isn't there. In P2 each is the same check; they're kept
/// apart so the app says which it means, and each has its test.
/// </summary>
public enum AdminRight
{
    /// <summary>A setting stored for everyone: Settings' pages but Profiles and About's read-only rows, a system's page, Favourites' and All games' pages.</summary>
    Settings,

    /// <summary>Checking for and installing an update.</summary>
    Updates,

    /// <summary>The theme downloader, and T (the next theme).</summary>
    Themes,

    /// <summary>A game's emulator, memory card and saves (PC games' save folders, entry, Steam Cloud, "Use it").</summary>
    Emulation,

    /// <summary>Scraping a game, a system or missing art, manual matching, the art chooser, resetting a game.</summary>
    Scraping,

    /// <summary>A game's title and metadata, media and model, and Save to RomM.</summary>
    Editing,

    /// <summary>Deleting a game's files.</summary>
    Deleting,

    /// <summary>Rescans: F5, Shift+F5 and the Library page's.</summary>
    Rescanning,

    /// <summary>Cancelling a background job.</summary>
    Jobs,
}

/// <summary>
/// Who may do what (P2, A5 Profiles, "Roles"), for the current profile: the one rule every screen asks. With no
/// profiles (the headless case: the app always has one, P4), whoever uses the launcher is an Admin. Admins and Users
/// add profiles, a User only Users; only an Admin removes one, never the last one nor the last Admin; a User edits only
/// itself, and links only its own RomM account (R2). Any profile may have a PIN (P4), its own to set or remove, or an
/// Admin's for anyone; it's asked only when switching to that profile or playing one game as it, and at start-up when
/// the picker shows (<see cref="StartsOnPicker"/>).
/// </summary>
public sealed class ProfileRules(ProfileSettings profiles)
{
    private readonly ProfileSettings _profiles = profiles ?? throw new ArgumentNullException(nameof(profiles));

    /// <summary>The current profile is an Admin, or there are no profiles.</summary>
    public bool IsAdmin => _profiles.Current is not { Role: ProfileRole.User };

    /// <summary>Whether the current profile may do <paramref name="right"/>'s actions; for a User none is shown.</summary>
    public bool Allows(AdminRight right) => Enum.IsDefined(right) && IsAdmin;

    /// <summary>An Admin adds either role; a User only Users.</summary>
    public bool CanAdd(ProfileRole role) => IsAdmin || role == ProfileRole.User;

    /// <summary>A profile's name and avatar: an Admin edits anyone's, a User its own.</summary>
    public bool CanEdit(Profile target)
    {
        ArgumentNullException.ThrowIfNull(target);
        return IsAdmin || target.Id == _profiles.Current?.Id;
    }

    /// <summary>Only an Admin removes a profile, never the last one (P4: there's always one) nor the last Admin.</summary>
    public bool CanRemove(Profile target)
    {
        ArgumentNullException.ThrowIfNull(target);
        return IsAdmin && _profiles.List.Count > 1 && !(target.Role == ProfileRole.Admin && AdminCount == 1);
    }

    /// <summary>An Admin makes a User an Admin, or an Admin a User, but never the last Admin.</summary>
    public bool CanChangeRole(Profile target, ProfileRole role)
    {
        ArgumentNullException.ThrowIfNull(target);
        return IsAdmin && target.Role != role && !(target.Role == ProfileRole.Admin && AdminCount == 1);
    }

    /// <summary>
    /// Setting, changing or removing <paramref name="target"/>'s PIN (P4): any profile its own, an Admin anyone's (one
    /// forgotten, say).
    /// </summary>
    public bool CanSetPin(Profile target)
    {
        ArgumentNullException.ThrowIfNull(target);
        return IsAdmin || target.Id == _profiles.Current?.Id;
    }

    /// <summary>A profile's RomM account (R2): an Admin links or unlinks anyone's, a User only its own.</summary>
    public bool CanLinkRomm(Profile target)
    {
        ArgumentNullException.ThrowIfNull(target);
        return IsAdmin || target.Id == _profiles.Current?.Id;
    }

    /// <summary>Switching to <paramref name="target"/>, or playing one game as it, asks its PIN: one with a PIN that isn't the current profile.</summary>
    public bool NeedsPin(Profile target)
    {
        ArgumentNullException.ThrowIfNull(target);
        return target.HasPin && target.Id != _profiles.Current?.Id;
    }

    /// <summary>
    /// The launcher starts on the profile picker, as <see cref="ProfileSettings.StartPicker"/> says: by default after a
    /// profile with a PIN, so it's asked before that profile's launcher is reached. Never with no profiles, as there's
    /// no one to choose.
    /// </summary>
    public bool StartsOnPicker => _profiles.StartPicker switch
    {
        StartPicker.Never => false,
        StartPicker.Always => _profiles.List.Count > 0,
        _ => _profiles.Current is { HasPin: true },
    };

    private int AdminCount
    {
        get
        {
            var count = 0;
            foreach (var profile in _profiles.List)
            {
                count += profile.Role == ProfileRole.Admin ? 1 : 0;
            }

            return count;
        }
    }
}
