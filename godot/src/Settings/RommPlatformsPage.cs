using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Launcher.App.Ui;
using Launcher.Core.Config;
using Launcher.Core.Romm;

namespace Launcher.App.Settings;

/// <summary>
/// Settings, Library, RomM, Platforms (2026-12-09, A5 RomM): each of the server's platforms, as the last sync left them,
/// with the system its games go in, or "Not shown". A chooses: Automatic (by its name and ids,
/// <see cref="RommPlatformMap"/>), Not shown, or a system, saved as <c>[romm.platforms] &lt;slug&gt;</c>, which the
/// library applies at once without the network (<see cref="RommLink.OnConfigApplied"/>).
/// </summary>
public sealed partial class RommPlatformsPage : ListPanel
{
    private const string Automatic = "\u0001automatic";

    private readonly SettingsController _settings;
    private IReadOnlyList<RommPlatform> _platforms = [];

    public RommPlatformsPage(SettingsController settings)
        : base("RomM platforms")
    {
        _settings = settings;
        Subtitle = "The system each of the server's platforms' games go in";
        AddNote("Reading the server's platforms…");
        SetHints(CommonHints.ChooseBack);
        _settings.ConfigApplied += OnConfigApplied;
        Load();
    }

    public override void OnClosed() => _settings.ConfigApplied -= OnConfigApplied;

    private void OnConfigApplied(AppConfig config) => Rebuild();

    /// <summary>Reads the catalogue's platforms off the main thread (no network), then lists them.</summary>
    private void Load()
    {
        var service = _settings.Romm!.Service;
        _ = Task.Run(async () =>
        {
            IReadOnlyList<RommPlatform> platforms = [];
            string? failure = null;
            try
            {
                platforms = await service.ReadPlatformsAsync(CancellationToken.None).ConfigureAwait(false);
            }
            catch (Exception e)
            {
                failure = e.Message;
                GD.PushError($"RomM: the platforms couldn't be read: {failure}");
            }

            _settings.Ui.Queue.Post(() =>
            {
                if (!IsInstanceValid(this))
                {
                    return;
                }

                _platforms = platforms;
                Rebuild();
                if (failure is not null)
                {
                    ShowStatus($"The platforms couldn't be read: {failure}", UiStyle.Bad, 0);
                }
            });
        });
    }

    private void Rebuild()
    {
        ClearRows(out var focused);
        if (_platforms.Count == 0)
        {
            AddNote("No platforms yet: they're listed once the launcher has synced with the server (Sync now, on the RomM page).");
            return;
        }

        var config = _settings.Services.Config;
        var mapping = RommPlatformMap.Map(_platforms, config);
        var overrides = config.Settings.Romm.Platforms;
        foreach (var platform in _platforms.OrderBy(p => p.Name ?? p.Slug, StringComparer.OrdinalIgnoreCase))
        {
            var system = mapping.Systems.TryGetValue(platform.Id, out var found) ? found : null;
            var chosen = platform.Slug is { } slug && overrides.ContainsKey(slug);
            var games = string.Create(CultureInfo.InvariantCulture, $"{platform.RomCount:N0} game{(platform.RomCount == 1 ? string.Empty : "s")}");
            var row = AddRow(platform.Name ?? platform.Slug ?? "?", $"{platform.Slug} · {games}{(chosen ? " · your choice" : string.Empty)}",
                system?.Name ?? "Not shown", () => Choose(platform, system));
            row.ValueColour = system is null ? UiStyle.Warning : chosen ? UiStyle.Accent : UiStyle.Text;
        }

        AddNote("A platform no system's name or ids match isn't shown until you choose one. Only enabled systems are listed.");
        FocusRow(focused);
    }

    private void Choose(RommPlatform platform, SystemConfig? current)
    {
        if (platform.Slug is not { } slug)
        {
            ShowStatus("RomM gives this platform no slug, so it can't be given a system.", UiStyle.Warning, 4);
            return;
        }

        var config = _settings.Services.Config;
        var choices = new List<Choice>
        {
            new(Automatic, "Automatic", "The system its name or ids match"),
            new(string.Empty, "Not shown", "Its games stay on the server"),
        };
        choices.AddRange(config.Systems.Select(s => new Choice(s.Id, s.Name, s.Id)));
        var chosen = config.Settings.Romm.Platforms.TryGetValue(slug, out var id) ? id : Automatic;
        Layer.Push(new ChoicePanel(platform.Name ?? slug, current is null ? "Not shown now" : $"In {current.Name} now", choices, chosen, choice =>
            _settings.Save(this,
                [new ConfigEdit(ConfigFileKind.Settings, ["romm", "platforms", slug], choice.Id == Automatic ? null : choice.Id)],
                choice.Id == Automatic ? $"{platform.Name ?? slug}: automatic." : choice.Id.Length == 0 ? $"{platform.Name ?? slug}'s games aren't shown." : $"{platform.Name ?? slug}'s games go in {choice.Title}.")));
    }
}
