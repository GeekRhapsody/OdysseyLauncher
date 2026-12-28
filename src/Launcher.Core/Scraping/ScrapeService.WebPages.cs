using Launcher.Core.Config;
using Launcher.Core.Diagnostics;

namespace Launcher.Core.Scraping;

/// <summary>Games on web pages, looked up on their own pages instead of with the configured providers (A5 "Browser games").</summary>
public sealed partial class ScrapeService
{
    /// <summary>How long adding a browser game waits for its page.</summary>
    private static readonly TimeSpan WebPageTimeout = TimeSpan.FromSeconds(12);

    /// <summary>
    /// What a web page says of its game, for adding it to the library (A5 "Browser games"); null when it couldn't be read
    /// in time, whatever the reason: the game can be added without it. Never throws for the page.
    /// </summary>
    public async Task<WebPage?> ReadWebPageAsync(Uri address, CancellationToken cancellationToken)
    {
        if (_scrapers.GetValueOrDefault(ScraperIds.WebPage) is not WebPageScraper pages)
        {
            return null;
        }

        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, _lifetime.Token);
        timeout.CancelAfter(WebPageTimeout);
        try
        {
            return await pages.ReadAsync(address, timeout.Token).ConfigureAwait(false);
        }
        catch (Exception e) when (e is ProviderException || (e is OperationCanceledException && !cancellationToken.IsCancellationRequested))
        {
            _log.Write(LogLevel.Warning, $"{ScraperIds.WebPage}: {address.Host}: {(e is ProviderException ? e.Message : "the page didn't answer in time")}");
            return null;
        }
    }

    /// <summary>The providers a system's games are looked up with, in order: the configured ones, or its games' own pages alone (<c>web_page</c>).</summary>
    private IReadOnlyList<string> OrderOf(SystemConfig? system) =>
        system is { WebPage: true } ? [ScraperIds.WebPage] : _library.Config.Settings.Scraping.ProviderOrder;

    /// <summary>Whether a batch is for a browser game, or their system: only their own pages are asked (A5 "Browser games").</summary>
    private bool AsksWebPages(string? target) =>
        target is not null && _library.Config.FindSystem(target.Split('/')[0]) is { WebPage: true };
}
