using System;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Screens;
using Launcher.App.Settings;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Library;

namespace Launcher.App.Boot;

/// <summary>
/// Profiles in the app (A5 Profiles, P1, P2): the power menu and its profile picker, the picker before a game whose
/// system asks who's playing, the start-up picker after a profile with a PIN, an Admin's panels closed when the current profile is
/// a User, and the current profile's avatar in the status indicators.
/// </summary>
public partial class Main
{
    /// <summary>Whether the current profile was an Admin when the config was last applied (P2).</summary>
    private bool _admin = true;

    /// <summary>The avatar the status indicators show: its profile's id and avatar, so a change is seen; null for none.</summary>
    private string? _avatarShown;

    /// <summary>The status indicators' avatar when it was made for them (an image from disk), disposed when it's replaced.</summary>
    private Texture2D? _avatarOwned;

    /// <param name="withPicker">The "Profile picker" row: not over the start-up picker, which is one.</param>
    private void OpenPowerMenu(bool withPicker = true)
    {
        // Until the warm-up has asked the system what it can do (a moment after start-up), View does nothing.
        if (_power is null || _settings is null)
        {
            GD.Print("Power: not ready yet.");
            return;
        }

        var profiles = withPicker ? _services!.Config.Settings.Profiles : ProfileSettings.None;
        _ui!.Push(new PowerMenu(_power, _queue, () => GetTree().Quit(), profiles, OpenProfilePicker));
    }

    /// <summary>
    /// Once the settings are built (the warm-up's second frame): the launcher opens on the picker when
    /// <c>[profiles] start_picker</c> says so, by default after a profile with a PIN, so it's asked before that
    /// profile's launcher is reached (P2, P4). Not for <c>--launch</c>, a bench, <c>--start-system</c> or <c>--open</c>, which ignore roles.
    /// </summary>
    private void StartProfiles()
    {
        var settings = _settings!;
        settings.ChooseProfileAgain = OpenStartPicker;
        var rules = settings.Services.Config.Settings.Profiles.Rules;
        _admin = rules.IsAdmin;
        if (StartSetup())
        {
            return;
        }

        if (rules.StartsOnPicker && !_options.LaunchRequested && !_options.BenchRequested && _options.StartSystem is null && _options.Open is null)
        {
            OpenStartPicker();
        }
    }

    /// <summary>
    /// The start-up picker (P2): every panel closed, then the tiles, each with a PIN asking it even when it's the
    /// current profile. Nothing closes it but a choice; View is the power menu (without its picker row).
    /// </summary>
    private void OpenStartPicker()
    {
        var settings = _settings!;
        _ui!.CloseAll();
        ProfilePicker? picker = null;
        picker = new ProfilePicker(settings, "Who's playing?", profile =>
        {
            if (profile.Id == settings.Services.Config.Settings.Profiles.Current?.Id)
            {
                picker!.Close();
                return;
            }

            settings.SwitchProfile(picker!, profile, picker!.Close);
        }, PickerUse.Start, power: () => OpenPowerMenu(withPicker: false));
        GD.Print("Profiles: the start-up picker.");
        _ui.Push(picker);
    }

    /// <summary>
    /// Main thread, as the config applies: when the current profile stops being an Admin (a switch, or its role), the
    /// panels open are an Admin's, so they close (P2); the grids' hints follow the role.
    /// </summary>
    private void OnRoleApplied(ProfileSettings profiles)
    {
        var admin = profiles.Rules.IsAdmin;
        if (admin == _admin)
        {
            return;
        }

        _admin = admin;
        GD.Print($"Profiles: the current profile is {(admin ? "an Admin" : "a User")}.");
        if (!admin)
        {
            _ui!.CloseAll();
        }

        _navigator!.ShowHints();
    }

    /// <summary>The nav script's log of the focus: a row's or a button's text, so a walk shows every row it passed.</summary>
    private static string FocusName(Control? focus) => focus switch
    {
        null => "none",
        Launcher.App.Ui.SettingRow row => $"row '{row.Title}'",
        AvatarTile tile => $"tile '{tile.GetMeta("profile", "+").AsString()}'",
        Button { Text: { Length: > 0 } text } => $"button '{text}'",
        _ => focus.Name,
    };

    /// <summary>The power menu's "Profile picker": the profile chosen becomes the current one, and the menu closes.</summary>
    private void OpenProfilePicker(PowerMenu menu)
    {
        var settings = _settings!;
        // The power menu has this row only with a current profile.
        var current = _services!.Config.Settings.Profiles.Current!;
        _ui!.Push(new ProfilePicker(settings, $"Playing as {current.Name}", profile =>
        {
            if (profile.Id == settings.Services.Config.Settings.Profiles.Current?.Id)
            {
                menu.Close();
                return;
            }

            settings.SwitchProfile(menu, profile, menu.Close);
        }, PickerUse.Switch));
    }

    /// <summary>
    /// The navigator's <see cref="Navigator.PlayerWanted"/>: who plays <paramref name="game"/>, from the picker, for that
    /// one game (P1). Back cancels the launch. Before the settings are built (a moment after start-up), the current profile plays.
    /// </summary>
    private void ChoosePlayer(GameDetails game, Action<Profile?> done)
    {
        if (_settings is not { } settings)
        {
            done(_services!.Config.Settings.Profiles.Current);
            return;
        }

        _ui!.Push(new ProfilePicker(settings, $"Who's playing {game.Title}?", profile => done(profile), PickerUse.Player, cancelled: () => done(null)));
    }

    /// <summary>Main thread: the current profile's avatar in the status indicators, loaded on a worker when it changed.</summary>
    private void ShowCurrentAvatar()
    {
        if (_statusBar is not { } bar)
        {
            return;
        }

        var profile = _services!.Config.Settings.Profiles.Current;
        var key = profile is null ? null : $"{profile.Id}/{profile.Avatar}";
        if (key == _avatarShown)
        {
            return;
        }

        _avatarShown = key;
        if (profile is null)
        {
            ReplaceAvatar(bar, null, false);
            return;
        }

        var dataDir = _services.Paths.DataDir;
        _ = Task.Run(() =>
        {
            var texture = AvatarTextures.Load(profile, dataDir, out var owned);
            _queue.Post(() =>
            {
                if (key != _avatarShown || !IsInstanceValid(bar))
                {
                    if (owned)
                    {
                        texture?.Dispose();
                    }

                    return;
                }

                ReplaceAvatar(bar, texture, owned);
            });
        });
    }

    private void ReplaceAvatar(StatusBar bar, Texture2D? texture, bool owned)
    {
        bar.ShowAvatar(texture);
        _avatarOwned?.Dispose();
        _avatarOwned = owned ? texture : null;
    }

    /// <summary>
    /// <c>--open=pin</c>: the PIN pad entering a made-up PIN, 2580, for the current profile, hashed in memory: nothing is
    /// read or saved, and a right PIN only logs (P2).
    /// <c>--open=profile-picker</c>: the power menu's picker; <c>--open=avatars</c>: the current profile's avatar chooser
    /// (a made-up profile's when there are none, for which choosing saves nothing that's used).
    /// </summary>
    private void OpenProfilesForDebug(string target)
    {
        var settings = _settings!;
        if (target == "pin")
        {
            var who = settings.Services.Config.Settings.Profiles.Current ?? new Profile("example", "Example", Role: Launcher.Core.Profiles.ProfileRole.Admin);
            _ = Task.Run(() =>
            {
                var hash = Launcher.Core.Profiles.Pins.Hash("2580");
                _queue.Post(() => PinPad.Enter(settings.Ui, who, hash, () => GD.Print("PIN pad: the right PIN.")));
            });
            return;
        }

        if (target == "profile-picker")
        {
            var current = settings.Services.Config.Settings.Profiles.Current;
            _ui!.Push(new ProfilePicker(settings, current is null ? "Who's playing?" : $"Playing as {current.Name}",
                profile => GD.Print($"Profile picker: would switch to '{profile.Id}'."), PickerUse.Switch));
            return;
        }

        settings.Open();
        var profile = settings.Services.Config.Settings.Profiles.Current ?? new Profile("example", "Example");
        GetTree().CreateTimer(0).Timeout += () => _ui!.Push(new AvatarChooser(settings, profile));
    }
}
