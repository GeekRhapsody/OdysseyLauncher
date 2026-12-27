using System.Globalization;
using System.Text.RegularExpressions;

namespace Launcher.Core.Launching.Saves;

// Whose saves an emulator will use in a profile's storage (R11): Cemu's account, Vita3K's and RPCS3's user and Xenia's profile, each a folder in a
// game's save path. Before the profile's first launch of the system, its storage is still empty and the emulator's own
// is what will be copied into it (Seed), accounts and all, so that's where they're looked for.
public static partial class ProfileSaves
{
    /// <summary>The first account Cemu makes, when its storage has none (<c>kMinPersistendId</c>, Account.h).</summary>
    private const uint CemuFirstAccount = 0x80000001;

    /// <summary>The first user Vita3K makes, when its memory card has none (<c>next_free_id</c>, user.cpp).</summary>
    private const string Vita3KFirstUser = "00";

    /// <summary>
    /// The account Cemu will play as, 8 lower-case hex digits, as it names its save folders: <c>settings.xml</c>'s when
    /// the storage has it, else the first there (<c>Account::GetAccount</c>). Reads the folder and the settings.
    /// </summary>
    internal static string CemuAccount(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var folder = Path.Combine(StorageAtLaunch(Cemu, context), "usr", "save", "system", "act");
        var accounts = !Directory.Exists(folder) ? [] : Directory.EnumerateDirectories(folder)
            .Where(a => File.Exists(Path.Combine(a, "account.dat")))
            .Select(a => Path.GetFileName(a).ToLowerInvariant())
            .Where(a => a.Length == 8 && uint.TryParse(a, NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out var id) && id >= CemuFirstAccount)
            .Order(StringComparer.Ordinal)
            .ToList();
        var settings = CemuSettings(context);
        var set = File.Exists(settings) && CemuPersistentId().Match(File.ReadAllText(settings)) is { Success: true } match
            && uint.TryParse(match.Groups[1].Value, NumberStyles.None, CultureInfo.InvariantCulture, out var chosen)
            ? Hex(chosen)
            : null;
        return set is not null && accounts.Contains(set) ? set : accounts.FirstOrDefault() ?? Hex(CemuFirstAccount);

        static string Hex(uint id) => id.ToString("x8", CultureInfo.InvariantCulture);
    }

    /// <summary>
    /// The user Vita3K will play as, as it names their folder in <c>ux0/user</c>: <c>config.yml</c>'s <c>user-id</c> when
    /// the memory card has it, else the first there (<c>ensure_current_user</c>, app.cpp). Reads the folder and the config.
    /// </summary>
    internal static string Vita3KUser(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var folder = Path.Combine(StorageAtLaunch(Vita3K, context), "ux0", "user");
        var users = !Directory.Exists(folder) ? [] : Directory.EnumerateDirectories(folder)
            .Where(u => File.Exists(Path.Combine(u, "user.xml")))
            .Select(u => Path.GetFileName(u))
            .Order(StringComparer.Ordinal)
            .ToList();
        var config = Vita3KConfig(context);
        var set = File.Exists(config) ? Vita3KUserId().Match(File.ReadAllText(config)).Groups[1].Value : string.Empty;
        return users.Contains(set) ? set : users.FirstOrDefault() ?? Vita3KFirstUser;
    }

    /// <summary>
    /// The user RPCS3 will play as, 8 digits, as it names their folder in <c>dev_hdd0/home</c>: the one its window last
    /// chose (<c>persistent_settings.dat</c>'s <c>active_user</c>), else its first, which it makes itself. Reads the settings.
    /// </summary>
    internal static string Rpcs3User(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        const string First = "00000001";
        var home = Rpcs3Home(context);
        var set = new[] { home, Path.Combine(home, "config") }.Select(f => Path.Combine(f, "GuiConfigs", "persistent_settings.dat")).Where(File.Exists)
            .Select(f => Controllers.IniText.Load(f).Get("Users", "active_user")).FirstOrDefault();
        return set is { Length: 8 } && set.All(char.IsAsciiDigit) && set != "00000000" ? set : First;
    }

    /// <summary>Whether the program is Xenia Edge, whose saves' headers aren't Canary's.</summary>
    internal static bool IsXeniaEdge(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        return Path.GetFileName(context.Executable).Contains("edge", StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>
    /// The XUID of the Xenia profile that will play, 16 upper-case hex digits, as it names their folder in
    /// <c>content</c>: the one its settings sign in first (<c>logged_profile_slot_0_xuid</c>) when the profile's storage
    /// has it, else the only one there; null when there's none, as before its first start, or it isn't known which.
    /// </summary>
    internal static string? XeniaUser(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var content = Path.Combine(context.Folder, "content");
        var profiles = !Directory.Exists(content) ? [] : Directory.EnumerateDirectories(content).Select(d => Path.GetFileName(d)!)
            .Where(x => Xuid().IsMatch(x) && Path.Exists(Path.Combine(content, x, "FFFE07D1", "00010000", x))).ToList();
        var name = $"xenia-{(IsXeniaEdge(context) ? "edge" : "canary")}.config.toml";

        // Canary keeps its settings beside itself on Windows, Edge only when it's portable (each's xenia_main.cc).
        var set = new[]
            {
                Path.GetDirectoryName(context.Executable) ?? string.Empty,
                Path.Combine(OperatingSystem.IsWindows() ? Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments) : context.LocalApplicationData, "Xenia"),
            }
            .Select(f => Path.Combine(f, name)).Where(File.Exists).Select(f => XeniaSlot().Match(File.ReadAllText(f)).Groups[1].Value.ToUpperInvariant()).FirstOrDefault();
        return set is not null && profiles.Contains(set) ? set : profiles is [var only] ? only : null;
    }

    /// <summary>
    /// The folder whose accounts, users and installed games <paramref name="kind"/>'s next launch in the profile will
    /// have: the profile's storage once the emulator's has been copied into it, else the emulator's own (never another
    /// profile's, as <see cref="Seed"/> copies none).
    /// </summary>
    internal static string StorageAtLaunch(string kind, SaveContext context)
    {
        var storage = Storages(kind, context) is [var first, ..] ? first : null;
        var root = Path.GetFullPath(SaveRootOf(context)) + Path.DirectorySeparatorChar;
        return storage is null ? context.Folder
            : File.Exists(Path.Combine(context.Folder, SeededMarker)) || storage.Current.Length == 0 || !Directory.Exists(storage.Current)
                || Path.GetFullPath(storage.Current).StartsWith(root, StringComparison.OrdinalIgnoreCase)
            ? storage.Profile
            : storage.Current;
    }

    [GeneratedRegex(@"<Account>.*?<PersistentId>\s*(\d+)\s*</PersistentId>", RegexOptions.CultureInvariant | RegexOptions.Singleline)]
    private static partial Regex CemuPersistentId();

    [GeneratedRegex("^(?!0{16})[0-9A-F]{16}$", RegexOptions.CultureInvariant)]
    private static partial Regex Xuid();

    [GeneratedRegex("""^\s*logged_profile_slot_0_xuid\s*=\s*["'](?:0x)?([0-9a-fA-F]{16})["']""", RegexOptions.CultureInvariant | RegexOptions.Multiline)]
    private static partial Regex XeniaSlot();

    [GeneratedRegex("""^user-id:[ \t]*["']?([^"'\s#]+)""", RegexOptions.CultureInvariant | RegexOptions.Multiline)]
    private static partial Regex Vita3KUserId();
}
