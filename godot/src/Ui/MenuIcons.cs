using Godot;

namespace Launcher.App.Ui;

/// <summary>The tabbed screens' icons (<c>icons/menu/</c>, Lucide's, as the status indicators' are).</summary>
public enum MenuIcon
{
    Settings,
    Library,
    Systems,
    Emulators,
    Scraping,
    Appearance,
    Interface,
    Graphics,
    About,
    Profiles,
    Chevron,
    Folder,
    GamesView,
    Model,
    Media,
    Launching,
    Saves,
    Metadata,
    Delete,
    Check,
    Achievements,
    Options,
}

/// <summary>
/// The tabbed screens' icons, white, for tinting with <c>Modulate</c>. They're read on the thread pool at boot
/// (<see cref="Load"/>), never on the main thread; until then, and for one that's missing, <see cref="Get"/> is null and
/// nothing shows in its place.
/// </summary>
public static class MenuIcons
{
    private const string Folder = "res://icons/menu/";

    /// <summary>The files, in <see cref="MenuIcon"/>'s order.</summary>
    private static readonly string[] Files =
        ["settings", "library-big", "gamepad-2", "cpu", "image-down", "palette", "panels-top-left", "monitor", "info", "users", "chevron-right",
            "folder", "layout-grid", "box", "images", "play", "save", "file-text", "trash-2", "check", "trophy", "sliders-horizontal"];

    private static volatile Texture2D?[]? _icons;

    /// <summary>Any thread but the main one, once at boot.</summary>
    public static void Load()
    {
        var icons = new Texture2D?[Files.Length];
        for (var i = 0; i < icons.Length; i++)
        {
            icons[i] = ResourceLoader.Load<Texture2D>(Folder + Files[i] + ".svg");
        }

        _icons = icons;
    }

    public static Texture2D? Get(MenuIcon icon) => _icons is { } icons ? icons[(int)icon] : null;
}
