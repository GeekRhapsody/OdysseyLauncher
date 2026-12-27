using System;
using System.Collections.Generic;
using Godot;
using Launcher.App.Boot;
using Launcher.Core.RetroAchievements;

namespace Launcher.App.Options;

/// <summary><c>--open=achievements</c>: a made-up set and progress, and badges drawn for it, so a capture fetches nothing and repeats.</summary>
internal static class MadeUpAchievements
{
    private static readonly (string Title, string Description, int Points, string? Type)[] First =
    [
        ("First Light", "Finish the first area", 5, "progression"),
        ("Lamplighter", "Light every lamp in the old town without leaving it, losing a life or using the map", 10, null),
        ("Clean Sweep", "Defeat the harbour's guardian without being hit", 25, "missable"),
        ("Sunrise", "Finish the game", 10, "win_condition"),
    ];

    /// <summary><paramref name="count"/> achievements, every third unlocked, half of those in hardcore mode.</summary>
    public static RaView View(int count)
    {
        var start = new DateTimeOffset(2026, 3, 1, 12, 0, 0, TimeSpan.Zero);
        var achievements = new List<RaAchievement>(count);
        for (var i = 0; i < count; i++)
        {
            var (title, description, points, type) = First[i % First.Length];
            var earned = i % 3 == 0 ? start.AddDays(i) : (DateTimeOffset?)null;
            achievements.Add(new RaAchievement(i + 1, i < First.Length ? title : $"{title} {(i / First.Length) + 1}", description, points, $"madeup{i}", type, i,
                Math.Max(3, 1800 - (i * 55)), earned, i % 6 == 0 ? earned : null));
        }

        return new RaView(RaStatus.Ready, new RaMatch(1, RaMatchMethod.Hash), new RaProgress(1, "Example Game", 2000, "beaten-softcore", achievements), start.AddDays(200));
    }

    /// <summary>Worker thread: a gradient of the achievement's own colour, grey while it's locked. Null once the app is quitting.</summary>
    public static ImageTexture? Badge(RaAchievement achievement, Vector2I size)
    {
        if (!GodotWork.TryEnter())
        {
            return null;
        }

        try
        {
            var image = Image.CreateEmpty(size.X, size.Y, false, Image.Format.Rgba8);
            for (var y = 0; y < size.Y; y++)
            {
                image.FillRect(new Rect2I(0, y, size.X, 1), Color.FromHsv(achievement.Id * 0.137f % 1, achievement.Earned is null ? 0 : 0.6f, 0.85f - (0.5f * y / size.Y)));
            }

            var texture = ImageTexture.CreateFromImage(image);
            image.Dispose();
            return texture;
        }
        finally
        {
            GodotWork.Exit();
        }
    }
}
