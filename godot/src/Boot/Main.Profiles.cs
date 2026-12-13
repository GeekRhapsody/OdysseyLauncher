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
/// Profiles in the app (A5 Profiles, P1): the power menu and its profile picker, the picker before a game whose system
/// asks who's playing, and the current profile's avatar in the status indicators.
/// </summary>
public partial class Main
{
    /// <summary>The avatar the status indicators show: its profile's id and avatar, so a change is seen; null for none.</summary>
    private string? _avatarShown;

    /// <summary>The status indicators' avatar when it was made for them (an image from disk), disposed when it's replaced.</summary>
    private Texture2D? _avatarOwned;

    private void OpenPowerMenu()
    {
        // Until the warm-up has asked the system what it can do (a moment after start-up), View does nothing.
        if (_power is null || _settings is null)
        {
            GD.Print("Power: not ready yet.");
            return;
        }

        _ui!.Push(new PowerMenu(_power, _queue, () => GetTree().Quit(), _services!.Config.Settings.Profiles, OpenProfilePicker));
    }

    /// <summary>The power menu's "Profile picker": the profile chosen becomes the current one, and the menu closes.</summary>
    private void OpenProfilePicker(PowerMenu menu)
    {
        var settings = _settings!;
        var current = _services!.Config.Settings.Profiles.Current;
        _ui!.Push(new ProfilePicker(settings, current is null ? "Who's playing?" : $"Playing as {current.Name}", profile =>
        {
            if (profile.Id == settings.Services.Config.Settings.Profiles.Current?.Id)
            {
                menu.Close();
                return;
            }

            settings.SwitchProfile(menu, profile, menu.Close);
        }, manage: true));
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

        _ui!.Push(new ProfilePicker(settings, $"Who's playing {game.Title}?", profile => done(profile), manage: false, cancelled: () => done(null)));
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
    /// <c>--open=profile-picker</c>: the power menu's picker; <c>--open=avatars</c>: the current profile's avatar chooser
    /// (a made-up profile's when there are none, for which choosing saves nothing that's used).
    /// </summary>
    private void OpenProfilesForDebug(string target)
    {
        var settings = _settings!;
        if (target == "profile-picker")
        {
            var current = settings.Services.Config.Settings.Profiles.Current;
            _ui!.Push(new ProfilePicker(settings, current is null ? "Who's playing?" : $"Playing as {current.Name}",
                profile => GD.Print($"Profile picker: would switch to '{profile.Id}'."), manage: true));
            return;
        }

        settings.Open();
        var profile = settings.Services.Config.Settings.Profiles.Current ?? new Profile("example", "Example");
        GetTree().CreateTimer(0).Timeout += () => _ui!.Push(new AvatarChooser(settings, profile));
    }
}
