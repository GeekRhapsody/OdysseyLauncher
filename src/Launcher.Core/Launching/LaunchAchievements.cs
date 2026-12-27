using System.Text.Json;
using System.Text.Json.Serialization;
using Launcher.Core.Launching.Controllers;
using Launcher.Core.Launching.Saves;

namespace Launcher.Core.Launching;

/// <summary>A profile's sign-in to RetroAchievements, as emulators take it.</summary>
/// <param name="Token">The emulators' token (never the password, nor the web API key).</param>
public sealed record RaSignIn(string Username, string Token)
{
    public override string ToString() => $"RaSignIn ({Username}, token redacted)";
}

/// <summary>What a launch changes of an emulator's RetroAchievements settings.</summary>
/// <param name="SetAccount">False leaves the emulator's own account.</param>
/// <param name="Account">The player's; null, with <paramref name="SetAccount"/>, turns achievements off, so a player with no account earns nothing in another's.</param>
/// <param name="HardcoreOff">The game starts from a savestate, which no emulator loads in hardcore mode.</param>
public sealed record AchievementChange(bool SetAccount, RaSignIn? Account, bool HardcoreOff);

/// <summary>
/// The RetroAchievements account an emulator plays with (docs/ARCHITECTURE.md A5, "RetroAchievements"): the playing
/// profile's for one launch, and the emulator's own put back after. RetroArch gets it in an appended config, PCSX2 and
/// Dolphin in their own, as they have no option for it but the command line, which any program can read. What was there is
/// kept on disk while the game runs, so a launcher that closed meanwhile puts it back at the next launch: the account
/// left can't be told from the emulator's own, a player's token being the same everywhere. Reads and writes files: never
/// on the main thread.
/// </summary>
public sealed class LaunchAchievements
{
    /// <summary>The file the launcher writes for RetroArch's <c>--appendconfig</c>, in <c>DataDir/profiles/</c>: deleted after the game, as it holds the token.</summary>
    public const string AppendFile = "retroarch-account.cfg";

    /// <summary>What the emulator's own files said before the launch, in <c>DataDir/profiles/</c> while the game runs.</summary>
    public const string OriginalFile = "achievements.original.json";

    /// <summary>Where the RetroArch after 1.22 keeps its credentials, beside its main config; its values are encrypted, its keys aren't.</summary>
    public const string KeychainFile = "retroarch-keychain.cfg";

    /// <summary>Where PCSX2 keeps its token, beside <c>PCSX2.ini</c>: it moves one it finds there into this file.</summary>
    public const string Pcsx2SecretsFile = "secrets.ini";

    private const string Section = "Achievements";

    private readonly string _folder;
    private readonly IReadOnlyList<ConfigGuard> _guards;
    private readonly bool _appends;

    private LaunchAchievements(string folder, IReadOnlyList<ConfigGuard> guards, bool appends)
    {
        _folder = folder;
        _guards = guards;
        _appends = appends;
    }

    /// <summary>An emulator's keys, in its file and section, for the account and hardcore mode.</summary>
    /// <param name="Moved">Another file and the keys the emulator may write there itself.</param>
    private sealed record Settings(string File, string? Section, string Enabled, string Username, string Token, string Hardcore, string On, string Off, (string File, string[] Keys)? Moved)
    {
        /// <summary>A password RetroArch would sign in with instead.</summary>
        public string? Password { get; init; }
    }

    /// <summary>Whether the launcher signs players in to an emulator with these <c>saves</c>.</summary>
    public static bool Supports(string? saves) => saves is ProfileSaves.RetroArch or ProfileSaves.Pcsx2 or ProfileSaves.Dolphin;

    /// <summary>Makes <paramref name="change"/> for one launch.</summary>
    /// <param name="kind">The emulator's <c>saves</c>, one that <see cref="Supports"/> takes.</param>
    /// <exception cref="IOException">The emulator's config couldn't be read or written.</exception>
    public static LaunchAchievements Prepare(string kind, AchievementChange change, SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(change);
        ArgumentNullException.ThrowIfNull(context);
        var folder = Folder(context.DataDir);
        Directory.CreateDirectory(folder);
        var settings = SettingsOf(kind, context);
        var values = Values(settings, change);
        var guards = Guard(settings, values);
        Kept[] original = [.. guards.Select(g => new Kept(g.File, g.Section, g.Original))];
        File.WriteAllBytes(Path.Combine(folder, OriginalFile), JsonSerializer.SerializeToUtf8Bytes(original, LaunchAchievementsJson.Default.KeptArray));

        var made = new LaunchAchievements(folder, guards, appends: kind == ProfileSaves.RetroArch);
        if (made._appends)
        {
            File.WriteAllText(Path.Combine(folder, AppendFile), string.Concat(values.Select(v => $"{v.Key} = \"{v.Value}\"\n")));
            return made;
        }

        try
        {
            var ini = IniText.Load(settings.File);
            values.ForEach(v => ini.Set(Section, v.Key, v.Value));
            ini.Save(settings.File, keepBackup: false);
            return made;
        }
        catch
        {
            // Nothing was changed, so there's nothing for the next launch to put back.
            File.Delete(Path.Combine(folder, OriginalFile));
            throw;
        }
    }

    /// <summary>
    /// Puts back what a launch never did, the launcher having closed during its game. Nothing when every launch ended.
    /// </summary>
    /// <exception cref="IOException">A config couldn't be read or written.</exception>
    public static void PutBackLeft(string dataDir)
    {
        var folder = Folder(dataDir);
        var file = Path.Combine(folder, OriginalFile);
        if (!File.Exists(file))
        {
            return;
        }

        Kept[]? original = null;
        try
        {
            original = JsonSerializer.Deserialize(File.ReadAllBytes(file), LaunchAchievementsJson.Default.KeptArray);
        }
        catch (JsonException)
        {
            // Cut short as it was written, so the game never started: there's nothing to put back.
        }

        new LaunchAchievements(folder, [.. (original ?? []).Select(k => ConfigGuard.Of(k.File, k.Section, k.Lines))], appends: true).PutBack();
    }

    /// <summary><paramref name="arguments"/> with RetroArch's appended config joining any other (<see cref="ProfileSaves.WithAppended"/>); as they are for the others.</summary>
    public IReadOnlyList<string> AddTo(IReadOnlyList<string> arguments) =>
        _appends ? ProfileSaves.WithAppended(arguments, Path.Combine(_folder, AppendFile)) : arguments;

    /// <summary>Puts the emulator's own settings back and deletes the launch's. Returns why it couldn't, for the user, or null: the next launch tries again.</summary>
    public string? Restore()
    {
        try
        {
            PutBack();
            return null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return $"The emulator's own RetroAchievements settings couldn't be put back ({e.Message}). The next launch tries again";
        }
    }

    private void PutBack()
    {
        // The launch's token first: it goes even when the emulator's files can't be written.
        File.Delete(Path.Combine(_folder, AppendFile));
        foreach (var guard in _guards)
        {
            guard.Restore();
        }

        File.Delete(Path.Combine(_folder, OriginalFile));
    }

    private static Settings SettingsOf(string kind, SaveContext context)
    {
        switch (kind)
        {
            case ProfileSaves.RetroArch:
                var main = ProfileSaves.RetroArchConfig(context);
                return new Settings(main, null, "cheevos_enable", "cheevos_username", "cheevos_token", "cheevos_hardcore_mode_enable", "true", "false",
                    (Path.Combine(Path.GetDirectoryName(main)!, KeychainFile), ["cheevos_username", "cheevos_password", "cheevos_token"])) { Password = "cheevos_password" };
            case ProfileSaves.Pcsx2:
                var inis = Path.Combine(ProfileSaves.Pcsx2Root(context), "inis");
                return new Settings(Path.Combine(inis, "PCSX2.ini"), Section, "Enabled", "Username", "Token", "ChallengeMode", "true", "false", (Path.Combine(inis, Pcsx2SecretsFile), ["Token"]));
            case ProfileSaves.Dolphin:
                return new Settings(Path.Combine(ProfileSaves.DolphinConfigFolder(context), "RetroAchievements.ini"), Section, "Enabled", "Username", "ApiToken", "HardcoreEnabled", "True", "False", null);
            default:
                throw new ArgumentException($"The launcher doesn't sign players in to '{kind}'.", nameof(kind));
        }
    }

    private static List<(string Key, string Value)> Values(Settings settings, AchievementChange change)
    {
        var values = new List<(string, string)>();
        if (change.SetAccount)
        {
            values.Add((settings.Enabled, change.Account is null ? settings.Off : settings.On));
        }

        if (change is { SetAccount: true, Account: { } account })
        {
            values.Add((settings.Username, account.Username));
            if (settings.Password is { } password)
            {
                values.Add((password, string.Empty));
            }

            values.Add((settings.Token, account.Token));
        }

        if (change.HardcoreOff)
        {
            values.Add((settings.Hardcore, settings.Off));
        }

        return values;
    }

    /// <summary>The keys the launch sets, and those the emulator may write elsewhere for them.</summary>
    private static ConfigGuard[] Guard(Settings settings, List<(string Key, string Value)> values)
    {
        var own = ConfigGuard.Record(settings.File, [.. values.Select(v => v.Key)], section: settings.Section);
        return settings.Moved is { } moved && values.Exists(v => v.Key == settings.Token)
            ? [own, ConfigGuard.Record(moved.File, moved.Keys, section: settings.Section)]
            : [own];
    }

    private static string Folder(string dataDir) => Path.Combine(dataDir, "profiles");

    /// <summary>A file's lines as they were, null for a key that wasn't there.</summary>
    internal sealed record Kept(string File, string? Section, IReadOnlyDictionary<string, string?> Lines);
}

[JsonSerializable(typeof(LaunchAchievements.Kept[]))]
internal sealed partial class LaunchAchievementsJson : JsonSerializerContext;
