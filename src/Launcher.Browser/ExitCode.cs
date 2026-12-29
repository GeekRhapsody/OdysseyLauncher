namespace Launcher.Browser;

/// <summary>What the launcher is told. It words the last two for the user (Launcher.Core's <c>OdysseyBrowser.Explain</c>): keep them in step.</summary>
internal static class ExitCode
{
    /// <summary>The player quit.</summary>
    public const int Quit = 0;

    /// <summary>It failed; the log says how.</summary>
    public const int Failed = 1;

    /// <summary>The arguments are wrong, or the shortcut has no web address.</summary>
    public const int BadArguments = 2;

    /// <summary>WebView2 isn't on this computer.</summary>
    public const int NoWebView2 = 3;
}
