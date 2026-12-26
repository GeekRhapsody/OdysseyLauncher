using System.Buffers.Binary;
using System.Globalization;
using Launcher.Core.Launching.Controllers;

namespace Launcher.Core.Launching.Saves;

/// <summary>
/// Eden's users in a profile's NAND (A5 RomM, "Save sync", <c>eden</c>): a game's save is
/// <c>user/save/0000000000000000/&lt;user&gt;/&lt;title id&gt;</c> in the NAND, and each computer's Eden user has a UUID of
/// its own, so a save from another computer goes into this one's current user's folder. The users are in the NAND's
/// <c>profiles.dat</c> (0x10 bytes, then 0xC8 a user, its UUID first, as two little-endian halves that Eden names the
/// folder with high half first); the current one is <c>qt-config.ini</c>'s <c>[System] current_user</c>, an index.
/// External input: a file that isn't there or isn't one means no user. Does file I/O.
/// </summary>
public static class EdenUsers
{
    /// <summary>Where the users' save folders are in a NAND, with '/': the user space's save data, of no particular title.</summary>
    public const string SaveFolders = "user/save/0000000000000000";

    /// <summary>The device's saves (a user of all zeros), which every user shares; a game's travel with its own.</summary>
    public const string Device = "00000000000000000000000000000000";

    private const string ProfilesFile = "system/save/8000000000000010/su/avators/profiles.dat";

    private const int UsersAt = 0x10;

    private const int UserSize = 0xC8;

    /// <summary>The most users a Switch has, and Eden's <c>profiles.dat</c> holds.</summary>
    private const int MaxUsers = 8;

    /// <summary>
    /// The save folder's name of <paramref name="nand"/>'s current user: the <paramref name="configFile"/>'s
    /// <c>current_user</c> (the first user without one) in its <c>profiles.dat</c>; else the NAND's one user save
    /// folder; else null.
    /// </summary>
    public static string? Current(string nand, string? configFile)
    {
        ArgumentNullException.ThrowIfNull(nand);
        try
        {
            return FromProfiles(nand, CurrentIndex(configFile)) ?? OnlyFolder(nand);
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // A NAND that can't be read has no user to put a save in; the sync says so.
            return null;
        }
    }

    /// <summary>Whether <paramref name="name"/> is a user's save folder's name: 32 hex digits, not the device's.</summary>
    public static bool IsUser(string name) =>
        name.Length == 32 && name != Device && name.All(char.IsAsciiHexDigit);

    private static int CurrentIndex(string? configFile)
    {
        var value = configFile is null ? null : IniText.Load(configFile).Get("System", "current_user");
        return int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out var index) && index < MaxUsers ? index : 0;
    }

    private static string? FromProfiles(string nand, int index)
    {
        var file = new FileInfo(Path.Combine(nand, ProfilesFile));
        if (!file.Exists || file.Length < UsersAt + ((index + 1) * UserSize) || file.Length > UsersAt + (MaxUsers * UserSize) + 0x1000)
        {
            return null;
        }

        var bytes = File.ReadAllBytes(file.FullName);
        var uuid = bytes.AsSpan(UsersAt + (index * UserSize), 16);
        var name = string.Create(CultureInfo.InvariantCulture,
            $"{BinaryPrimitives.ReadUInt64LittleEndian(uuid[8..]):X16}{BinaryPrimitives.ReadUInt64LittleEndian(uuid):X16}");
        return IsUser(name) ? name : null;
    }

    /// <summary>The NAND's user save folder when there's exactly one.</summary>
    private static string? OnlyFolder(string nand)
    {
        var root = Path.Combine(nand, SaveFolders);
        if (!Directory.Exists(root))
        {
            return null;
        }

        var users = Directory.EnumerateDirectories(root).Select(Path.GetFileName).OfType<string>().Where(IsUser).Take(2).ToList();
        return users.Count == 1 ? users[0] : null;
    }
}
