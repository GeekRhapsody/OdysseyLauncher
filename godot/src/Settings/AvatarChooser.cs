using System.Collections.Generic;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Navigation;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Files;
using Launcher.Core.Profiles;

namespace Launcher.App.Settings;

/// <summary>
/// A profile's avatar (P1, A5 Profiles): the built-in set, eight to a row, the one it has focused, then "Choose an
/// image…", which opens the image picker and makes the image's middle square the avatar (<see cref="AvatarImages"/>,
/// on a worker). A choice is saved at once, and the chooser closes.
/// </summary>
public sealed partial class AvatarChooser : UiPanel
{
    private const float Side = 104;

    private static readonly Hint[] Hints = [new("Choose", Prompt.Accept), new("Back", Prompt.Back)];

    private readonly SettingsController _settings;
    private readonly Profile _profile;
    private readonly Control? _focus;
    private readonly System.Action<string>? _picked;
    private int _generation;

    /// <param name="picked">
    /// The setup's (P4), for a profile not made yet: gets the choice instead of saving it, and the chooser closes.
    /// An image from disk is still made small into DataDir/avatars, named by <paramref name="profile"/>'s id.
    /// </param>
    public AvatarChooser(SettingsController settings, Profile profile, System.Action<string>? picked = null)
        : base("Choose an avatar", new Vector2(1060, 0))
    {
        _settings = settings;
        _profile = profile;
        _picked = picked;
        Subtitle = $"For {profile.Name}";

        var grid = new GridContainer { Columns = 8, MouseFilter = MouseFilterEnum.Ignore };
        grid.AddThemeConstantOverride("h_separation", 6);
        grid.AddThemeConstantOverride("v_separation", 6);
        var margins = new MarginContainer { MouseFilter = MouseFilterEnum.Ignore };
        margins.AddThemeConstantOverride("margin_top", 4);
        margins.AddChild(grid);
        Body.AddChild(margins);

        var current = Avatars.Of(profile);
        var tiles = new List<(string Id, AvatarTile Tile)>();
        foreach (var id in Avatars.BuiltIn)
        {
            var tile = new AvatarTile(Side, null);
            tile.Pressed += () => Use(id);
            grid.AddChild(tile);
            tiles.Add((id, tile));
            if (id == current)
            {
                _focus = tile;
            }
        }

        var image = new SettingRow("Choose an image…",
            Avatars.IsImage(current) ? "Their avatar is an image now. Choose another, or one of the above" : "A PNG, JPEG or WebP: its middle square is used",
            null, ChooseImage);
        Body.AddChild(image);
        _focus ??= image;
        SetHints(Hints);
        LoadAvatars(tiles);
    }

    public override Control? DefaultFocus => _focus ?? base.DefaultFocus;

    public override void OnClosed() => _generation++;

    private void Use(string avatar)
    {
        if (_picked is { } picked)
        {
            Close();
            picked(avatar);
            return;
        }

        _settings.SetAvatar(this, _profile, avatar, Close);
    }

    private void ChooseImage() =>
        FilePicker.Open(_settings.Ui, new PickerRequest(
            $"An image for {_profile.Name}",
            PickerMode.File,
            PickerUses.Image,
            Import,
            Filter: FileFilter.Images,
            Subtitle: "Its middle square becomes the avatar",
            Thumbnails: true));

    /// <summary>The image made small into the data folder on a worker, then saved as the avatar.</summary>
    private void Import(string file)
    {
        ShowStatus("Making the avatar…", UiStyle.Dim);
        var (dataDir, id, queue) = (_settings.Services.Paths.DataDir, _profile.Id, _settings.Ui.Queue);
        var decoder = _settings.Ui.Decoder ?? Boot.AppServices.CreateImageDecoder();
        _ = Task.Run(() =>
        {
            var name = AvatarImages.TryImport(file, dataDir, id, decoder, out var problem);
            queue.Post(() => Imported(file, name, problem));
        });
    }

    private void Imported(string file, string? name, string? problem)
    {
        if (name is not null)
        {
            Use(name);
            return;
        }

        GD.PushWarning($"Profiles: {file} couldn't be made {_profile.Id}'s avatar: {problem}");
        ShowStatus(null);
        ConfirmDialog.Tell(Layer, "That image can't be used", problem ?? string.Empty);
    }

    /// <summary>Main thread: the built-in avatars, loaded on a worker (shared textures: never disposed).</summary>
    private void LoadAvatars(List<(string Id, AvatarTile Tile)> tiles)
    {
        var generation = ++_generation;
        var queue = _settings.Ui.Queue;
        _ = Task.Run(() =>
        {
            foreach (var (id, tile) in tiles)
            {
                var texture = AvatarTextures.LoadBuiltIn(id);
                queue.Post(() =>
                {
                    if (generation == _generation && IsInstanceValid(tile))
                    {
                        tile.SetTexture(texture);
                    }
                });
            }
        });
    }
}
