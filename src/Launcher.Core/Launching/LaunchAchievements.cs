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
/// profile's for one launch, and the emulator's own put back after. RetroArch gets it in an appended config, PCSX2,
/// Dolphin and PPSSPP in their own, as they have no option for it but the command line, which any program can read
/// (PPSSPP's switches achievements and hardcore mode, which it then doesn't save). What was there is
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

    /// <summary>PPSSPP's token, a file of nothing else, beside <c>ppsspp.ini</c>.</summary>
    public const string PpssppTokenFile = "ppsspp_retroachievements.dat";

    private const string Section = "Achievements";

    private readonly string _folder;
    private readonly IReadOnlyList<Kept> _kept;

    private LaunchAchievements(string folder, IReadOnlyList<Kept> kept)
    {
        _folder = folder;
        _kept = kept;
    }

    /// <summary>Whether RetroArch's appended config was written.</summary>
    private bool Appends { get; init; }

    /// <summary>PPSSPP's options for the launch.</summary>
    private IReadOnlyList<string> Options { get; init; } = [];

    /// <summary>An emulator's keys, in its file and section, for the account and hardcore mode.</summary>
    /// <param name="Moved">Another file and the keys the emulator may write there itself.</param>
    private sealed record Settings(string File, string? Section, string Enabled, string Username, string Token, string Hardcore, string On, string Off, (string File, string[] Keys)? Moved)
    {
        /// <summary>A password RetroArch would sign in with instead.</summary>
        public string? Password { get; init; }
    }

    /// <summary>Whether the launcher signs players in to an emulator with these <c>saves</c>.</summary>
    public static bool Supports(string? saves) => saves is ProfileSaves.RetroArch or ProfileSaves.Pcsx2 or ProfileSaves.Dolphin or ProfileSaves.Ppsspp;

    /// <summary>Makes <paramref name="change"/> for one launch.</summary>
    /// <param name="kind">The emulator's <c>saves</c>, one that <see cref="Supports"/> takes.</param>
    /// <param name="context">Its folder is the profile's when the launch uses it, already made; else empty.</param>
    /// <exception cref="IOException">The emulator's config couldn't be read or written.</exception>
    public static LaunchAchievements Prepare(string kind, AchievementChange change, SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(change);
        ArgumentNullException.ThrowIfNull(context);
        var folder = Folder(context.DataDir);
        Directory.CreateDirectory(folder);
        if (kind == ProfileSaves.Ppsspp)
        {
            return PreparePpsspp(change, context, folder);
        }

        var settings = SettingsOf(kind, context);
        var values = Values(settings, change);
        var made = new LaunchAchievements(folder, Guard(settings, values)) { Appends = kind == ProfileSaves.RetroArch };
        made.Change(() =>
        {
            if (made.Appends)
            {
                File.WriteAllText(Path.Combine(folder, AppendFile), string.Concat(values.Select(v => $"{v.Key} = \"{v.Value}\"\n")));
                return;
            }

            SetIni(settings.File, values);
        });
        return made;
    }

    /// <summary>
    /// PPSSPP's options win over a game's own settings too, and it doesn't save them, so only the account is in its files:
    /// those of the profile's memory stick, or of its own when the player's saves aren't managed.
    /// </summary>
    private static LaunchAchievements PreparePpsspp(AchievementChange change, SaveContext context, string folder)
    {
        List<string> options = [];
        if (change.SetAccount)
        {
            options.Add($"--{(change.Account is null ? "disable" : "enable")}-config-bool=AchievementsEnable");
        }

        if (change.HardcoreOff)
        {
            options.Add("--disable-config-bool=AchievementsChallengeMode");
        }

        if (change is not { SetAccount: true, Account: { } account })
        {
            return new LaunchAchievements(folder, []) { Options = options };
        }

        const string Username = "AchievementsUserName";
        var system = Path.Combine(ProfileSaves.PpssppPspFolder(context.Folder.Length > 0 ? context.Folder : ProfileSaves.PpssppMemstick(context)), "SYSTEM");
        Directory.CreateDirectory(system);
        var ini = Path.Combine(system, "ppsspp.ini");
        var token = Path.Combine(system, PpssppTokenFile);
        var made = new LaunchAchievements(folder, [Kept.Of(ConfigGuard.Record(ini, [Username], section: Section)), Kept.Whole(token)]) { Options = options };
        made.Change(() =>
        {
            SetIni(ini, [(Username, account.Username)]);
            File.WriteAllText(token, account.Token);
        });
        return made;
    }

    /// <summary>Makes the launch's changes once what they replace is on disk; one that fails leaves none of them.</summary>
    private void Change(Action write)
    {
        File.WriteAllBytes(Path.Combine(_folder, OriginalFile), JsonSerializer.SerializeToUtf8Bytes([.. _kept], LaunchAchievementsJson.Default.KeptArray));
        try
        {
            write();
        }
        catch
        {
            PutBack();
            throw;
        }
    }

    private static void SetIni(string file, List<(string Key, string Value)> values)
    {
        var ini = IniText.Load(file);
        values.ForEach(v => ini.Set(Section, v.Key, v.Value));
        ini.Save(file, keepBackup: false);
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

        new LaunchAchievements(folder, original ?? []).PutBack();
    }

    /// <summary>
    /// <paramref name="arguments"/> with RetroArch's appended config joining any other (<see cref="ProfileSaves.WithAppended"/>),
    /// or PPSSPP's options after its memory stick's, which <c>flatpak run</c> and its own options may come before; as they
    /// are for the others.
    /// </summary>
    public IReadOnlyList<string> AddTo(IReadOnlyList<string> arguments)
    {
        ArgumentNullException.ThrowIfNull(arguments);
        if (Appends)
        {
            return ProfileSaves.WithAppended(arguments, Path.Combine(_folder, AppendFile));
        }

        var result = arguments.ToList();
        result.InsertRange(result.FindIndex(a => a.StartsWith("--memstick=", StringComparison.Ordinal)) + 1, Options);
        return result;
    }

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
        foreach (var kept in _kept)
        {
            kept.PutBack();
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
    private static Kept[] Guard(Settings settings, List<(string Key, string Value)> values)
    {
        var own = Kept.Of(ConfigGuard.Record(settings.File, [.. values.Select(v => v.Key)], section: settings.Section));
        return settings.Moved is { } moved && values.Exists(v => v.Key == settings.Token)
            ? [own, Kept.Of(ConfigGuard.Record(moved.File, moved.Keys, section: settings.Section))]
            : [own];
    }

    private static string Folder(string dataDir) => Path.Combine(dataDir, "profiles");

    /// <summary>What an emulator's file said before the launch.</summary>
    /// <param name="Lines">Its lines, null for a key that wasn't there; null itself for a file kept whole.</param>
    /// <param name="Content">A file kept whole, in base64 (as bytes, the generated JSON would write none as an empty file); null when there was none.</param>
    internal sealed record Kept(string File, string? Section, IReadOnlyDictionary<string, string?>? Lines, string? Content = null)
    {
        public static Kept Of(ConfigGuard guard) => new(guard.File, guard.Section, guard.Original);

        public static Kept Whole(string file) => new(file, null, null, System.IO.File.Exists(file) ? Convert.ToBase64String(System.IO.File.ReadAllBytes(file)) : null);

        public void PutBack()
        {
            if (Lines is not null)
            {
                ConfigGuard.Of(File, Section, Lines).Restore();
            }
            else if (!Directory.Exists(Path.GetDirectoryName(File)))
            {
                // Its folder went with the profile, and the token with it.
            }
            else if (Content is not null)
            {
                System.IO.File.WriteAllBytes(File, Convert.FromBase64String(Content));
            }
            else if (System.IO.File.Exists(File))
            {
                System.IO.File.Delete(File);
            }
        }
    }
}

[JsonSerializable(typeof(LaunchAchievements.Kept[]))]
internal sealed partial class LaunchAchievementsJson : JsonSerializerContext;
