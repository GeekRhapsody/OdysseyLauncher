using Launcher.Core.Launching.Saves;

namespace Launcher.Core.Launching;

/// <summary>
/// The launcher's own browser for games on web pages, <c>OdysseyBrowser.exe</c> (<c>src/Launcher.Browser</c>;
/// ARCHITECTURE.md A5 "Browser games"): what a launch adds to its arguments, and what its exit codes mean. A profile
/// whose <c>saves</c> is <see cref="ProfileSaves.OdysseyBrowser"/> runs it.
/// </summary>
public static class OdysseyBrowser
{
    /// <summary>Its exit codes, as <c>src/Launcher.Browser/ExitCode.cs</c> has them.</summary>
    internal const int BadArguments = 2;

    /// <inheritdoc cref="BadArguments"/>
    internal const int NoWebView2 = 3;

    /// <summary>
    /// A player's own browser folder (saves, cookies, cache), or the one every unmanaged player shares, and the log.
    /// In the data folder, not the save root: it's mostly cache, and Microsoft warns against a network drive for it.
    /// The browser makes the folder.
    /// </summary>
    /// <param name="profileId">The player, or null for a player whose saves aren't managed, or none.</param>
    /// <param name="options">How the game is played.</param>
    public static SaveSetup Prepare(string dataDir, string? profileId, BrowserGameOptions options)
    {
        ArgumentNullException.ThrowIfNull(dataDir);
        ArgumentNullException.ThrowIfNull(options);
        var root = Path.Combine(dataDir, "browser");
        var folder = profileId is null ? Path.Combine(root, "shared") : Path.Combine(root, "profiles", profileId);
        var arguments = new List<string> { $"--profile={folder}", $"--log={Path.Combine(dataDir, "logs", "browser.log")}" };
        if (options.WholePage)
        {
            arguments.Add("--whole-page");
        }

        if (options.CursorOn)
        {
            arguments.Add("--cursor");
        }

        return new SaveSetup(folder, arguments, []);
    }

    /// <summary>Why it couldn't start the game, for the user; null for a code that says no more than that it failed.</summary>
    public static string? Explain(int exitCode, string romPath) => exitCode switch
    {
        BadArguments => $"'{Path.GetFileName(romPath)}' has no web address (http or https) in it, so there's no page to open.",
        NoWebView2 => "Browser games need Microsoft's WebView2, which isn't on this computer. Install it from " +
            "developer.microsoft.com/microsoft-edge/webview2/consumer, then launch the game again.",
        _ => null,
    };
}
