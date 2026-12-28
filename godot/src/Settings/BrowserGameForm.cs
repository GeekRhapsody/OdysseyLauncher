using System;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Scanning;
using Launcher.Core.Scraping;

namespace Launcher.App.Settings;

/// <summary>
/// Adding a game on a web page (docs/ARCHITECTURE.md A5 "Browser games"): its address on the on-screen keyboard, then its
/// name, the page's own offered; its shortcut goes in the system's folder, which is rescanned, and the game is scraped from
/// its page. Everything is said on the page it was opened from.
/// </summary>
public sealed class BrowserGameForm(SettingsController settings, ListPanel from)
{
    private bool _reading;

    public void Open(string typed)
    {
        if (_reading)
        {
            return;
        }

        if (settings.Services.Config.FindSystem(BrowserGames.SystemId) is null)
        {
            from.ShowStatus("The Browser Games system is turned off: turn it on in Settings > Systems.", UiStyle.Warning);
            return;
        }

        if (settings.Jobs.Scanning)
        {
            from.ShowStatus("A scan is running: add the game once it's done.", UiStyle.Dim, 4);
            return;
        }

        OnScreenKeyboard.Open(from.Layer, new KeyboardRequest(
            "Add a browser game",
            typed,
            text => ReadPage(BrowserGames.ParseAddress(text)!),
            Placeholder: "https://…",
            Subtitle: "The address of the page you play it on. Copy it in your browser, then choose Paste here.",
            Validate: text => BrowserGames.ParseAddress(text) is null ? "Type a web page's address, such as https://example.com/game." : null));
    }

    /// <summary>Asks the page for the game's name on the thread pool, a few seconds at most, then asks the user for it.</summary>
    private void ReadPage(Uri address)
    {
        _reading = true;
        from.ShowStatus($"Reading {address.Host}…", UiStyle.Dim);
        _ = Task.Run(async () =>
        {
            WebPage? page = null;
            try
            {
                page = await settings.Jobs.ReadWebPageAsync(address, CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                GD.PushWarning($"Browser games: {address.Host} couldn't be read: {e.Message}");
            }

            settings.Ui.Queue.Post(() =>
            {
                _reading = false;
                if (GodotObject.IsInstanceValid(from) && from.IsInsideTree())
                {
                    from.ShowStatus(string.Empty, UiStyle.Dim, 0);
                    AskName(address, page);
                }
            });
        });
    }

    private void AskName(Uri address, WebPage? page) =>
        OnScreenKeyboard.Open(from.Layer, new KeyboardRequest(
            "The game's name",
            page?.Name ?? BrowserGames.NameFrom(address),
            name => Add(address, name.Trim()),
            Subtitle: page is null ? $"{address.Host} couldn't be read, so check the address. You can still add it." : $"From {address.Host}",
            Validate: name => BrowserGames.FileName(name).Length == 0 ? "Type a name with letters or digits in it." : null));

    /// <summary>Writes the shortcut on the thread pool, then rescans the system, and scrapes the game once it's in the library.</summary>
    private void Add(Uri address, string name)
    {
        if (settings.Services.Config.FindSystem(BrowserGames.SystemId) is not { } system)
        {
            return;
        }

        _ = Task.Run(() =>
        {
            AddedBrowserGame? added = null;
            string? failure = null;
            try
            {
                added = BrowserGames.Add(system, name, address);
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException)
            {
                failure = e.Message;
            }

            settings.Ui.Queue.Post(() => Added(name, added, failure));
        });
    }

    private void Added(string name, AddedBrowserGame? added, string? failure)
    {
        var shown = GodotObject.IsInstanceValid(from) && from.IsInsideTree();
        if (added is null || added.AlreadyThere)
        {
            var why = failure is not null ? $"{name} wasn't added: {failure}" : $"That page is there already, as {Path.GetFileNameWithoutExtension(added!.Path)}.";
            GD.Print($"Browser games: {why}");
            if (shown)
            {
                from.ShowStatus(why, failure is null ? UiStyle.Dim : UiStyle.Bad, 8);
            }

            return;
        }

        var file = Path.GetFileName(added.Path);
        GD.Print($"Browser games: added {file}");
        if (shown)
        {
            from.ShowStatus($"{name} is in Browser Games. Getting its picture and details from its page…", UiStyle.Good, 8);
        }

        settings.Jobs.ScrapeOnceScanned(new GameKey(BrowserGames.SystemId, PathKeys.ToPathKey(file)), name);
        settings.Rescan?.Invoke([BrowserGames.SystemId], RescanMedia.SystemsWithNewGames);
    }
}
