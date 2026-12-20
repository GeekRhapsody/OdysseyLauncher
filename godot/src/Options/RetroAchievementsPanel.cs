using Launcher.App.Ui;

namespace Launcher.App.Options;

/// <summary>
/// A game's RetroAchievements tab: a placeholder (spike). Nothing talks to RetroAchievements yet; the tab holds the place
/// its achievements and the player's progress will have.
/// </summary>
public sealed partial class RetroAchievementsPanel : ListPanel
{
    public RetroAchievementsPanel(string title)
        : base(title)
    {
        AddNote("RetroAchievements isn't connected yet. This tab will show the game's achievements and your progress in them.");
        SetHints(CommonHints.Back);
    }
}
