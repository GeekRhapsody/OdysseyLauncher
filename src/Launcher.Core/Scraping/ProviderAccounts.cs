using Launcher.Core.Config;

namespace Launcher.Core.Scraping;

/// <summary>What <see cref="ProviderAccounts.Load"/> read, and any problems with the file (never quoting a value).</summary>
public sealed record AccountsLoadResult(ProviderAccounts Accounts, IReadOnlyList<Diagnostic> Diagnostics);

/// <summary>Where a credential's value comes from, for the settings screen (which never shows the value).</summary>
public enum CredentialSource
{
    None,

    /// <summary><c>secrets.toml</c>.</summary>
    File,

    /// <summary>An <c>ODYSSEY_*</c> variable, which overrides the file.</summary>
    Environment,

    /// <summary>This build's own (<see cref="ProviderAccounts.BuiltIn"/>), which the file and the environment can't override.</summary>
    BuiltIn,
}

/// <summary>
/// The scraping providers' credentials and the RomM server's token (ARCHITECTURE.md A5): <c>ConfigDir/secrets.toml</c>, overridden per value by
/// <c>ODYSSEY_*</c> environment variables. A release has ScreenScraper's developer credentials built in
/// (<see cref="BuiltIn"/>), and then uses only those. They exist nowhere else: never in the repo, logs, saved
/// responses or bench output. <see cref="ToString"/> never shows a value.
/// <code>
/// [screenscraper]      # ODYSSEY_SCREENSCRAPER_DEV_ID, _DEV_PASSWORD, _USERNAME, _PASSWORD
/// dev_id = "..."       # developer credentials, issued by ScreenScraper for this software (built into a release)
/// dev_password = "..."
/// username = "..."     # your ScreenScraper account (optional: without it, anonymous limits apply)
/// password = "..."
///
/// [steamgriddb]        # ODYSSEY_STEAMGRIDDB_API_KEY
/// api_key = "..."
///
/// [igdb]               # ODYSSEY_IGDB_CLIENT_ID, ODYSSEY_IGDB_CLIENT_SECRET (a Twitch application's)
/// client_id = "..."
/// client_secret = "..."
///
/// [romm]               # ODYSSEY_ROMM_TOKEN (2026-12-08, A5 RomM)
/// token = "rmm_..."    # a RomM client API token, typed or paired
///
/// [retroachievements]  # ODYSSEY_RETROACHIEVEMENTS_API_KEY (2026-12-27, A5 RetroAchievements)
/// api_key = "..."      # the web API key of any RetroAchievements account
///
/// [profiles.claudio]   # P2, A5 Profiles: an Admin's PIN, as a salted hash (Profiles.Pins); no variable
/// pin = "pbkdf2-sha256$100000$...$..."
/// romm_token = "rmm_..." # R2: the profile's own RomM token, for its saves (Romm.RommAccounts); no variable
/// </code>
/// </summary>
public sealed class ProviderAccounts
{
    public const string FileName = "secrets.toml";

    private static readonly (string Section, string Key, string Env)[] Entries =
    [
        ("screenscraper", "dev_id", "ODYSSEY_SCREENSCRAPER_DEV_ID"),
        ("screenscraper", "dev_password", "ODYSSEY_SCREENSCRAPER_DEV_PASSWORD"),
        ("screenscraper", "username", "ODYSSEY_SCREENSCRAPER_USERNAME"),
        ("screenscraper", "password", "ODYSSEY_SCREENSCRAPER_PASSWORD"),
        ("steamgriddb", "api_key", "ODYSSEY_STEAMGRIDDB_API_KEY"),
        ("igdb", "client_id", "ODYSSEY_IGDB_CLIENT_ID"),
        ("igdb", "client_secret", "ODYSSEY_IGDB_CLIENT_SECRET"),
        ("romm", "token", "ODYSSEY_ROMM_TOKEN"),
        ("retroachievements", "api_key", "ODYSSEY_RETROACHIEVEMENTS_API_KEY"),
    ];

    private readonly Dictionary<string, string> _values;
    private readonly Dictionary<string, CredentialSource> _sources;

    private ProviderAccounts(Dictionary<string, string> values, Dictionary<string, CredentialSource>? sources = null)
    {
        _values = values;
        _sources = sources ?? values.Keys.ToDictionary(k => k, _ => CredentialSource.File, StringComparer.Ordinal);
    }

    /// <summary>No credentials at all.</summary>
    public static ProviderAccounts None { get; } = new(new Dictionary<string, string>(StringComparer.Ordinal));

    /// <summary>
    /// The credentials this build carries, keyed "section.key": ScreenScraper's developer ID and password in a release,
    /// none in a build from source. <see cref="Load"/> and <see cref="Parse"/> use them only when asked, so tests never
    /// see a release's.
    /// </summary>
    public static IReadOnlyDictionary<string, string> BuiltIn => BuiltInAccounts.Values;

    public string? ScreenScraperDevId => Get("screenscraper.dev_id");

    public string? ScreenScraperDevPassword => Get("screenscraper.dev_password");

    public string? ScreenScraperUsername => Get("screenscraper.username");

    public string? ScreenScraperPassword => Get("screenscraper.password");

    public string? SteamGridDbApiKey => Get("steamgriddb.api_key");

    public string? IgdbClientId => Get("igdb.client_id");

    public string? IgdbClientSecret => Get("igdb.client_secret");

    /// <summary>The RomM server's client API token (2026-12-08, A5 RomM): <c>rmm_</c> and 64 hex digits.</summary>
    public string? RommToken => Get("romm.token");

    /// <summary>The launcher's RetroAchievements web API key (A5 "RetroAchievements"), for every profile's progress.</summary>
    public string? RetroAchievementsKey => Get("retroachievements.api_key");

    /// <summary>The section of each profile's PIN hash (P2, A5 Profiles).</summary>
    public const string ProfilesSection = "profiles";

    /// <summary>A profile's PIN hash (<c>[profiles.&lt;id&gt;] pin</c>, P2), or null: it has no PIN (P4).</summary>
    public string? PinHash(string profileId) => Get($"{ProfilesSection}.{profileId}.pin");

    /// <summary>The key of a profile's own RomM token in its <c>[profiles.&lt;id&gt;]</c> table (R2).</summary>
    public const string ProfileRommTokenKey = "romm_token";

    /// <summary>A profile's own RomM client token (<c>[profiles.&lt;id&gt;] romm_token</c>, R2), for its saves; null: it isn't linked.</summary>
    public string? ProfileRommToken(string profileId) => Get($"{ProfilesSection}.{profileId}.{ProfileRommTokenKey}");

    /// <summary>The key of a profile's RetroAchievements token in its <c>[profiles.&lt;id&gt;]</c> table.</summary>
    public const string ProfileRetroAchievementsTokenKey = "retroachievements_token";

    /// <summary>A profile's token for RetroAchievements in emulators (<c>[profiles.&lt;id&gt;] retroachievements_token</c>); null: it isn't signed in.</summary>
    public string? ProfileRetroAchievementsToken(string profileId) => Get($"{ProfilesSection}.{profileId}.{ProfileRetroAchievementsTokenKey}");

    /// <summary>Whether a profile is signed in to RetroAchievements.</summary>
    public bool HasRetroAchievementsToken(string profileId) => ProfileRetroAchievementsToken(profileId) is not null;

    /// <summary>Every value set, for redaction.</summary>
    public IReadOnlyCollection<string> Values => _values.Values;

    /// <summary>Where <c>section.key</c> (e.g. "igdb.client_id") is set, if anywhere.</summary>
    public CredentialSource SourceOf(string section, string key) =>
        _sources.TryGetValue(section + "." + key, out var source) ? source : CredentialSource.None;

    /// <summary>The environment variable that overrides <c>section.key</c> in secrets.toml, or null for an unknown key.</summary>
    public static string? EnvironmentVariable(string section, string key)
    {
        foreach (var entry in Entries)
        {
            if (entry.Section == section && entry.Key == key)
            {
                return entry.Env;
            }
        }

        return null;
    }

    /// <summary>For tests and tools: values from code, keyed "section.key" (e.g. "igdb.client_id").</summary>
    public static ProviderAccounts FromValues(IReadOnlyDictionary<string, string> values)
    {
        ArgumentNullException.ThrowIfNull(values);
        var copy = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var (key, value) in values)
        {
            if (!string.IsNullOrWhiteSpace(value))
            {
                copy[key] = value.Trim();
            }
        }

        return new ProviderAccounts(copy);
    }

    /// <summary>Reads <c>secrets.toml</c> from <paramref name="configDir"/> and the environment. Does file I/O: never on the main thread.</summary>
    /// <param name="builtIn">The app passes <see cref="BuiltIn"/>; see <see cref="Parse"/>.</param>
    public static AccountsLoadResult Load(string configDir, Func<string, string?>? environment = null, IReadOnlyDictionary<string, string>? builtIn = null)
    {
        ArgumentNullException.ThrowIfNull(configDir);
        var path = Path.Combine(configDir, FileName);
        var text = File.Exists(path) ? File.ReadAllText(path) : null;
        return Parse(text, path, environment ?? Environment.GetEnvironmentVariable, builtIn);
    }

    /// <param name="text">The file's text, or null when there's no file.</param>
    /// <param name="builtIn">
    /// Values keyed "section.key" (the app passes <see cref="BuiltIn"/>), which win: the file's and the environment's
    /// values for those keys are ignored, with an Info diagnostic each.
    /// </param>
    public static AccountsLoadResult Parse(string? text, string source, Func<string, string?> environment, IReadOnlyDictionary<string, string>? builtIn = null)
    {
        ArgumentNullException.ThrowIfNull(source);
        ArgumentNullException.ThrowIfNull(environment);
        builtIn ??= new Dictionary<string, string>(StringComparer.Ordinal);
        var diagnostics = new List<Diagnostic>();
        var values = new Dictionary<string, string>(StringComparer.Ordinal);
        var sources = new Dictionary<string, CredentialSource>(StringComparer.Ordinal);
        var tree = text is null ? null : TomlTree.Parse(text, source, diagnostics);

        // A parser message can quote the text it choked on, which here may be a credential: keep only the position.
        for (var i = 0; i < diagnostics.Count; i++)
        {
            var d = diagnostics[i];
            diagnostics[i] = d with { Message = "TOML syntax error, so the file is ignored (the parser's message isn't shown: it may quote a credential)" };
        }
        if (tree is not null)
        {
            foreach (var sectionName in tree.Keys)
            {
                tree.TryGet(sectionName, out var sectionNode);
                if (sectionName == "format")
                {
                    continue;
                }

                if (sectionName == ProfilesSection)
                {
                    ReadPins(sectionNode, values, sources, diagnostics);
                    continue;
                }

                if (!Array.Exists(Entries, e => e.Section == sectionName))
                {
                    diagnostics.Add(At(Severity.Warning, sectionNode, sectionName, "unknown section. It's ignored"));
                    continue;
                }

                if (sectionNode is not TomlTableNode section)
                {
                    diagnostics.Add(At(Severity.Error, sectionNode, sectionName, "expected a table"));
                    continue;
                }

                foreach (var key in section.Keys)
                {
                    section.TryGet(key, out var node);
                    var dotted = sectionName + "." + key;
                    if (!Array.Exists(Entries, e => e.Section == sectionName && e.Key == key))
                    {
                        diagnostics.Add(At(Severity.Warning, node, dotted, "unknown key. It's ignored"));
                    }
                    else if (builtIn.ContainsKey(dotted))
                    {
                        diagnostics.Add(At(Severity.Info, node, dotted, BuiltInWins));
                    }
                    else if (node is TomlScalar { Kind: TomlKind.String, Value: string value })
                    {
                        if (!string.IsNullOrWhiteSpace(value))
                        {
                            values[dotted] = value.Trim();
                            sources[dotted] = CredentialSource.File;
                        }
                    }
                    else
                    {
                        // Never echo the value: it may have been typed without quotes.
                        diagnostics.Add(At(Severity.Error, node, dotted, "expected a string in quotes. It's ignored"));
                    }
                }
            }
        }

        foreach (var (section, key, env) in Entries)
        {
            if (environment(env) is not { } value || string.IsNullOrWhiteSpace(value))
            {
                continue;
            }

            if (builtIn.ContainsKey(section + "." + key))
            {
                diagnostics.Add(new Diagnostic(Severity.Info, env, 0, 0, section + "." + key, BuiltInWins));
                continue;
            }

            values[section + "." + key] = value.Trim();
            sources[section + "." + key] = CredentialSource.Environment;
        }

        foreach (var (key, value) in builtIn)
        {
            if (!string.IsNullOrWhiteSpace(value))
            {
                values[key] = value.Trim();
                sources[key] = CredentialSource.BuiltIn;
            }
        }

        return new AccountsLoadResult(new ProviderAccounts(values, sources), diagnostics);
    }

    /// <summary><c>[profiles.&lt;id&gt;] pin</c>, <c>romm_token</c> and <c>retroachievements_token</c>: each profile's PIN hash and tokens, read as the other values are (and so redacted).</summary>
    private static void ReadPins(TomlNode node, Dictionary<string, string> values, Dictionary<string, CredentialSource> sources, List<Diagnostic> diagnostics)
    {
        if (node is not TomlTableNode profiles)
        {
            diagnostics.Add(At(Severity.Error, node, ProfilesSection, "expected a table"));
            return;
        }

        foreach (var id in profiles.Keys)
        {
            profiles.TryGet(id, out var entry);
            var prefix = $"{ProfilesSection}.{id}";
            if (entry is not TomlTableNode table)
            {
                diagnostics.Add(At(Severity.Error, entry, prefix, "expected a profile's table"));
                continue;
            }

            foreach (var key in table.Keys)
            {
                table.TryGet(key, out var value);
                if (key is not ("pin" or ProfileRommTokenKey or ProfileRetroAchievementsTokenKey))
                {
                    diagnostics.Add(At(Severity.Warning, value, prefix + "." + key, "unknown key. It's ignored"));
                }
                else if (value is TomlScalar { Kind: TomlKind.String, Value: string text } && !string.IsNullOrWhiteSpace(text))
                {
                    values[prefix + "." + key] = text.Trim();
                    sources[prefix + "." + key] = CredentialSource.File;
                }
                else
                {
                    // Never echo the value: it may have been typed without quotes.
                    diagnostics.Add(At(Severity.Error, value, prefix + "." + key, key switch
                    {
                        "pin" => "expected the PIN's hash in quotes. It's ignored, so the profile has no PIN until a new one is set",
                        ProfileRommTokenKey => "expected the token in quotes. It's ignored, so the profile's saves don't sync until it's linked again",
                        _ => "expected the token in quotes. It's ignored, so the profile isn't signed in to RetroAchievements until it signs in again",
                    }));
                }
            }
        }
    }

    private const string BuiltInWins = "this release has its own developer credentials, and uses only those. It's ignored";

    public override string ToString() => $"ProviderAccounts ({_values.Count} values set, redacted)";

    private string? Get(string key) => _values.TryGetValue(key, out var value) ? value : null;

    private static Diagnostic At(Severity severity, TomlNode node, string key, string message) =>
        new(severity, node.Pos.Source, node.Pos.Line, node.Pos.Column, key, message);
}
