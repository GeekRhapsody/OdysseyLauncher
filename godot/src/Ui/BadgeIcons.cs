using Godot;
using Launcher.App.Boot;

namespace Launcher.App.Ui;

/// <summary>
/// The games' badges' icons (<c>icons/badges/</c>, Lucide's), white, and their colours. They're read on the thread pool
/// at boot (<see cref="Load"/>), before the grids are bound; null for one that's missing.
/// </summary>
public static class BadgeIcons
{
    /// <summary>The overlay's "Favourite" gold (<see cref="Screens.InfoOverlay"/>).</summary>
    public static readonly Color FavouriteColour = new("#FFD66B");
    public static readonly Color RemoteColour = new("#F2F6FF");
    public static readonly Color DiscColour = new("#0B0D14");

    public static Texture2D? Favourite { get; private set; }

    public static Texture2D? Remote { get; private set; }

    /// <summary>Any thread but the main one, once at boot.</summary>
    public static void Load()
    {
        if (!GodotWork.TryEnter())
        {
            return;
        }

        try
        {
            Favourite = ResourceLoader.Load<Texture2D>("res://icons/badges/star.svg");
            Remote = ResourceLoader.Load<Texture2D>("res://icons/badges/cloud.svg");
        }
        finally
        {
            GodotWork.Exit();
        }
    }
}
