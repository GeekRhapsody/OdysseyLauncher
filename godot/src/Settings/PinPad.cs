using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Boot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Profiles;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// An Admin's PIN (P2, A5 Profiles, "The PIN"), on a number pad a pad can use: 1 to 9, then Delete, 0 and OK. The D-pad
/// moves, A presses, X or B deletes a digit (B with none typed cancels), Menu is OK; a keyboard's digits, Backspace,
/// Enter and Escape work too, and so does the mouse. OK is always pressed, so the PIN's length isn't given away.
/// Entering checks it against the hash on a worker, with wrong tries locking it for a while (<see cref="PinLock"/>);
/// setting asks for it twice, then hands its hash on.
/// </summary>
public sealed partial class PinPad : UiPanel
{
    private static readonly Hint[] Hints = [new("Press", Prompt.Accept), new("Delete", Prompt.Alternate), new("OK", Prompt.Menu), new("Back", Prompt.Back)];

    /// <summary>Wrong tries, for every profile, for as long as the launcher runs.</summary>
    private static readonly PinLock Tries = new(TimeProvider.System);

    private readonly MainThreadQueue _queue;
    private readonly Profile _profile;
    private readonly string? _hash;
    private readonly Action<string> _done;
    private readonly Action? _cancelled;
    private readonly Label _dots;
    private readonly Label _message;
    private readonly List<Button> _keys = [];
    private string _typed = string.Empty;
    private string? _first;
    private bool _busy;
    private bool _finished;

    /// <param name="hash">Entering: the PIN's hash, which <paramref name="done"/> gets back once it's typed right. Null: setting one, whose new hash <paramref name="done"/> gets.</param>
    private PinPad(MainThreadQueue queue, string title, string subtitle, Profile profile, string? hash, Action<string> done, Action? cancelled)
        : base(title, new Vector2(520, 0), dimBelow: true)
    {
        _queue = queue;
        _profile = profile;
        _hash = hash;
        _done = done;
        _cancelled = cancelled;
        Subtitle = subtitle;

        _dots = UiStyle.Label(string.Empty, UiStyle.Title);
        _dots.HorizontalAlignment = HorizontalAlignment.Center;
        _dots.CustomMinimumSize = new Vector2(0, 56);
        Body.AddChild(_dots);
        _message = UiStyle.Label(string.Empty, new LabelSettings { FontSize = UiStyle.DetailSize, FontColor = UiStyle.Bad });
        _message.HorizontalAlignment = HorizontalAlignment.Center;
        _message.CustomMinimumSize = new Vector2(0, 30);
        Body.AddChild(_message);

        var grid = new GridContainer { Columns = 3, SizeFlagsHorizontal = SizeFlags.ShrinkCenter, MouseFilter = MouseFilterEnum.Ignore };
        grid.AddThemeConstantOverride("h_separation", 10);
        grid.AddThemeConstantOverride("v_separation", 10);
        Body.AddChild(grid);
        foreach (var label in (ReadOnlySpan<string>)["1", "2", "3", "4", "5", "6", "7", "8", "9", "Delete", "0", "OK"])
        {
            var key = new Button { Text = label, CustomMinimumSize = new Vector2(132, 64), FocusMode = FocusModeEnum.All };
            key.Pressed += label switch
            {
                "Delete" => Delete,
                "OK" => Confirm,
                _ => () => Type(label[0]),
            };
            grid.AddChild(key);
            _keys.Add(key);
        }

        ShowTyped();
        SetHints(Hints);
    }

    public override bool CapturesKeyboard => true;

    public override Control? DefaultFocus => _keys[4];

    /// <summary>
    /// Asks <paramref name="profile"/>'s PIN, read from secrets.toml on a worker; <paramref name="ok"/> runs once it's
    /// typed right. An Admin with none (an upgrade, or one removed by hand when it was forgotten) sets one instead,
    /// saved with its role before <paramref name="ok"/>. Back runs <paramref name="cancelled"/>.
    /// </summary>
    public static void Ask(SettingsController settings, UiPanel from, Profile profile, Action ok, Action? cancelled = null)
    {
        ArgumentNullException.ThrowIfNull(settings);
        ArgumentNullException.ThrowIfNull(from);
        ArgumentNullException.ThrowIfNull(profile);
        var configDir = settings.Services.Paths.ConfigDir;
        _ = Task.Run(() =>
        {
            string? hash = null;
            try
            {
                hash = ProviderAccounts.Load(configDir, builtIn: ProviderAccounts.BuiltIn).Accounts.PinHash(profile.Id);
            }
            catch (Exception e) when (e is System.IO.IOException or UnauthorizedAccessException)
            {
                GD.PushError($"Profiles: secrets.toml couldn't be read for {profile.Id}'s PIN: {e.Message}");
            }

            settings.Ui.Queue.Post(() =>
            {
                if (!GodotObject.IsInstanceValid(from) || !from.IsInsideTree())
                {
                    return;
                }

                if (Pins.IsHash(hash))
                {
                    Enter(settings.Ui, profile, hash!, ok, cancelled);
                    return;
                }

                GD.Print($"Profiles: '{profile.Id}' is an Admin with no PIN, so it sets one.");
                Choose(settings.Ui, profile, $"{profile.Name} is an Admin: set a PIN for them.", newHash =>
                    settings.SavePin(from, profile, newHash, "PIN set.", ok), cancelled);
            });
        });
    }

    /// <summary>Asks <paramref name="profile"/>'s PIN, whose hash is <paramref name="hash"/>; <paramref name="ok"/> runs once it's typed right.</summary>
    public static void Enter(UiContext ui, Profile profile, string hash, Action ok, Action? cancelled = null)
    {
        ArgumentNullException.ThrowIfNull(ui);
        ArgumentNullException.ThrowIfNull(profile);
        ui.Layer.Push(new PinPad(ui.Queue, $"Enter {profile.Name}'s PIN.", "An Admin's profile", profile, hash, _ => ok(), cancelled));
    }

    /// <summary>A new PIN for <paramref name="profile"/>, typed twice; <paramref name="done"/> gets its hash (made on a worker).</summary>
    public static void Choose(UiContext ui, Profile profile, string subtitle, Action<string> done, Action? cancelled = null)
    {
        ArgumentNullException.ThrowIfNull(ui);
        ArgumentNullException.ThrowIfNull(profile);
        ui.Layer.Push(new PinPad(ui.Queue, $"Set {profile.Name}'s PIN.", subtitle, profile, null, done, cancelled));
    }

    public override bool Handle(NavCommand command)
    {
        switch (command)
        {
            case NavCommand.Alternate:
                Delete();
                return true;
            case NavCommand.Menu:
                Confirm();
                return true;
            default:
                return false;
        }
    }

    public override void GoBack()
    {
        if (_typed.Length > 0)
        {
            Delete();
            return;
        }

        Cancel();
    }

    public override void OnClosed()
    {
        if (!_finished)
        {
            _finished = true;
            _cancelled?.Invoke();
        }
    }

    /// <summary>A keyboard's digits, Backspace, Enter and Escape while the pad is on top.</summary>
    public override void _Input(InputEvent @event)
    {
        if (Layer?.Top != this || @event is not InputEventKey { Pressed: true } key)
        {
            return;
        }

        var viewport = GetViewport();
        switch (key.Keycode)
        {
            case >= Godot.Key.Key0 and <= Godot.Key.Key9:
                Type((char)('0' + (key.Keycode - Godot.Key.Key0)));
                break;
            case >= Godot.Key.Kp0 and <= Godot.Key.Kp9:
                Type((char)('0' + (key.Keycode - Godot.Key.Kp0)));
                break;
            case Godot.Key.Backspace or Godot.Key.Delete:
                Delete();
                break;
            case Godot.Key.Enter or Godot.Key.KpEnter:
                Confirm();
                break;
            case Godot.Key.Escape:
                Cancel();
                break;
            default:
                return;
        }

        viewport.SetInputAsHandled();
    }

    private void Type(char digit)
    {
        if (_busy || _typed.Length >= Pins.MaxLength)
        {
            return;
        }

        _typed += digit;
        ShowTyped();
    }

    private void Delete()
    {
        if (_busy || _typed.Length == 0)
        {
            return;
        }

        _typed = _typed[..^1];
        ShowTyped();
    }

    private void Confirm()
    {
        if (_busy || _finished)
        {
            return;
        }

        if (_hash is null)
        {
            ConfirmNew();
        }
        else
        {
            Check(_hash);
        }
    }

    /// <summary>Entering: checked on a worker (it takes tens of milliseconds), the pad waiting meanwhile.</summary>
    private void Check(string hash)
    {
        if (Tries.Remaining(_profile.Id) is { } wait)
        {
            ShowMessage($"Too many wrong tries. Try again in {Math.Ceiling(wait.TotalSeconds):0} s.");
            return;
        }

        var typed = _typed;
        _busy = true;
        _ = Task.Run(() =>
        {
            var right = Pins.Verify(typed, hash);
            _queue.Post(() => Checked(right));
        });
    }

    private void Checked(bool right)
    {
        _busy = false;
        if (!IsInstanceValid(this) || _finished)
        {
            return;
        }

        if (right)
        {
            Tries.Right(_profile.Id);
            GD.Print($"Profiles: the PIN of '{_profile.Id}' entered.");
            Finish(_hash!);
            return;
        }

        Tries.Wrong(_profile.Id);
        GD.Print($"Profiles: a wrong PIN for '{_profile.Id}'.");
        _typed = string.Empty;
        ShowTyped();
        ShowMessage(Tries.Remaining(_profile.Id) is { } wait
            ? $"That's not the PIN. Try again in {Math.Ceiling(wait.TotalSeconds):0} s."
            : "That's not the PIN.");
    }

    /// <summary>Setting: the PIN, then the same again; its hash is made on a worker.</summary>
    private void ConfirmNew()
    {
        if (!Pins.IsValid(_typed))
        {
            ShowMessage($"A PIN is {Pins.MinLength} to {Pins.MaxLength} digits.");
            return;
        }

        if (_first is null)
        {
            _first = _typed;
            _typed = string.Empty;
            Heading = "Type it again.";
            ShowTyped();
            ShowMessage(null);
            return;
        }

        if (_typed != _first)
        {
            _first = null;
            _typed = string.Empty;
            Heading = $"Set {_profile.Name}'s PIN.";
            ShowTyped();
            ShowMessage("They didn't match. Set it again.");
            return;
        }

        var pin = _typed;
        _busy = true;
        _ = Task.Run(() =>
        {
            var hash = Pins.Hash(pin);
            _queue.Post(() =>
            {
                _busy = false;
                if (IsInstanceValid(this) && !_finished)
                {
                    Finish(hash);
                }
            });
        });
    }

    private void Finish(string hash)
    {
        _finished = true;
        Close();
        _done(hash);
    }

    private void Cancel()
    {
        if (_finished)
        {
            return;
        }

        _finished = true;
        Close();
        _cancelled?.Invoke();
    }

    private void ShowTyped() => _dots.Text = _typed.Length == 0 ? "–" : new string('●', _typed.Length);

    private void ShowMessage(string? text) => _message.Text = text ?? string.Empty;
}
