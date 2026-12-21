using Launcher.Core.Config;

namespace Launcher.Core.Profiles;

/// <summary>
/// A profile's avatar (A5 Profiles, P1): one of the built-in set, which <c>tools/avatars/</c> draws into
/// <c>godot/avatars/&lt;id&gt;.svg</c>, or an image from disk made small into <c>DataDir/avatars/</c>
/// (<see cref="AvatarImages"/>). A profile's <c>avatar</c> is the built-in's id or that file's name.
/// </summary>
public static class Avatars
{
    /// <summary>The folder in DataDir an avatar from disk is kept in.</summary>
    public const string FolderName = "avatars";

    /// <summary>
    /// The built-in set, in the chooser's order: <c>person</c> first (P4, 2026-12-21), a new profile's default; then P1's,
    /// less the rabbit (P4: 24 fill the chooser's three rows). <c>AvatarsTests</c> checks each has its drawing.
    /// </summary>
    public static IReadOnlyList<string> BuiltIn { get; } =
    [
        "person", "fox", "cat", "owl", "frog", "penguin", "whale", "octopus",
        "bear", "rocket", "planet", "astronaut", "ufo", "comet", "pad", "joystick",
        "cartridge", "dice", "trophy", "robot", "doughnut", "pizza", "ice-cream", "watermelon",
    ];

    /// <summary>Whether <paramref name="avatar"/> names an image from disk rather than a built-in.</summary>
    public static bool IsImage(string avatar)
    {
        ArgumentNullException.ThrowIfNull(avatar);
        return avatar.EndsWith(".png", StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>An image's name in <see cref="FolderName"/>: a file name alone, so <c>avatar</c> can't point anywhere else.</summary>
    public static bool IsImageName(string avatar)
    {
        ArgumentNullException.ThrowIfNull(avatar);
        return IsImage(avatar) && avatar.Length > 4 && avatar.IndexOfAny(['/', '\\', ':']) < 0 && !avatar.StartsWith('.');
    }

    /// <summary>The profile's avatar: its own, else the built-in its id gives (<see cref="DefaultFor"/>).</summary>
    public static string Of(Profile profile)
    {
        ArgumentNullException.ThrowIfNull(profile);
        return profile.Avatar ?? DefaultFor(profile.Id);
    }

    /// <summary>
    /// The built-in a profile without an avatar has (one made before avatars, or with a bad one): picked by its id
    /// with FNV-1a, so it's the same at every start and on every computer. Never <c>person</c>, the setup's default.
    /// </summary>
    public static string DefaultFor(string profileId)
    {
        ArgumentNullException.ThrowIfNull(profileId);
        var hash = 2166136261u;
        foreach (var c in profileId)
        {
            hash = unchecked((hash ^ c) * 16777619u);
        }

        return BuiltIn[1 + (int)(hash % (uint)(BuiltIn.Count - 1))];
    }

    /// <summary>The avatar a new profile is given: the first built-in no profile has, else its id's.</summary>
    public static string NextFree(ProfileSettings profiles, string newId)
    {
        ArgumentNullException.ThrowIfNull(profiles);
        foreach (var avatar in BuiltIn)
        {
            if (!profiles.List.Any(p => Of(p) == avatar))
            {
                return avatar;
            }
        }

        return DefaultFor(newId);
    }
}
