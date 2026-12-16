using Launcher.Core.Config;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Library;
using Launcher.Core.Tests.TestSupport;
using Microsoft.Data.Sqlite;

namespace Launcher.Core.Tests.Launching;

/// <summary>The memory cards a PS2 game uses with profiles (A5 Profiles, PCSX2): its system's choice, or its own.</summary>
public sealed class MemoryCardsTests : IAsyncLifetime
{
    private readonly TempDir _dir = new();
    private readonly ManualClock _clock = new(new DateTimeOffset(2026, 12, 7, 10, 0, 0, TimeSpan.Zero));
    private LibraryService _library = null!;
    private MemoryCards _cards = null!;

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    public async ValueTask InitializeAsync()
    {
        _dir.File("ROMs/ps2/Bloody Roar 4 (Europe) (En,Fr,De,Es,It).chd", "disc");
        _dir.File("ROMs/ps2/Tidal Run (Europe) (Disc 1).chd", "disc");
        _dir.File("ROMs/ps2/Tidal Run (Europe) (Disc 2 of 2).chd", "disc");
        _library = await LibraryService.OpenAsync(Load().Config, _dir.Combine("data"), _clock, Ct);
        await _library.RescanAsync("ps2", null, Ct);
        _cards = new MemoryCards(_library);
    }

    public ValueTask DisposeAsync()
    {
        _library.Dispose();
        SqliteConnection.ClearAllPools();
        _dir.Dispose();
        return ValueTask.CompletedTask;
    }

    private ConfigLoadResult Load(string systems = "") => new ConfigLoader().Load(new ConfigSources
    {
        HomeDir = _dir.Path,
        ConfigDir = _dir.Combine("config"),
        Settings = new ConfigFile("settings.toml", $"[paths]\nrom_root = '{_dir.Combine("ROMs")}'\n"),
        Systems = new ConfigFile("systems.toml", systems),
    });

    private async Task<GameDetails> Game(string file) =>
        (await _library.GetGameAsync(new GameKey("ps2", file.ToLowerInvariant()), Ct))!;

    [Fact]
    public void The_PS2_uses_file_cards_unless_it_says_folder_and_anything_else_is_a_warning()
    {
        Assert.Equal(MemoryCardMode.File, Load().Config.FindSystem("ps2")!.MemoryCard);

        var folder = Load("[systems.ps2]\nmemory_card = \"folder\"\n");
        Assert.DoesNotContain(folder.Diagnostics, d => d.Key.EndsWith(".memory_card", StringComparison.Ordinal));
        Assert.Equal(MemoryCardMode.Folder, folder.Config.FindSystem("ps2")!.MemoryCard);

        var unknown = Load("[systems.ps2]\nmemory_card = \"floppy\"\n");
        Assert.Contains(unknown.Diagnostics, d => d.Severity == Severity.Warning && d.Key.EndsWith("ps2.memory_card", StringComparison.Ordinal));
        Assert.Equal(MemoryCardMode.Folder, unknown.Config.FindSystem("ps2")!.MemoryCard);
    }

    [Fact]
    public async Task A_game_uses_its_system_s_cards_until_it_chooses_its_own()
    {
        var game = await Game("Bloody Roar 4 (Europe) (En,Fr,De,Es,It).chd");

        Assert.Equal(new MemoryCardChoice(MemoryCardMode.Folder, null), await _cards.ChooseAsync(game, MemoryCardMode.Folder, Ct));

        await _cards.SetAsync(game.Key, MemoryCardMode.File, Ct);
        Assert.Equal(MemoryCardMode.File, await _cards.GetAsync(game.Key, Ct));
        Assert.Equal(new MemoryCardChoice(MemoryCardMode.File, "Bloody Roar 4 (Europe) (En,Fr,De,Es,It).ps2"),
            await _cards.ChooseAsync(game, MemoryCardMode.Folder, Ct));

        await _cards.SetAsync(game.Key, null, Ct);
        Assert.Null(await _cards.GetAsync(game.Key, Ct));
        Assert.Equal(MemoryCardMode.Folder, (await _cards.ChooseAsync(game, MemoryCardMode.Folder, Ct)).Mode);
    }

    [Fact]
    public async Task A_file_card_is_named_after_the_game_s_file_whatever_its_title()
    {
        var game = await Game("Bloody Roar 4 (Europe) (En,Fr,De,Es,It).chd");
        await _library.SetTitleOverrideAsync(game.Key, "Bloody Roar 4: Director's Cut", Ct);

        var renamed = await Game("Bloody Roar 4 (Europe) (En,Fr,De,Es,It).chd");

        Assert.Equal("Bloody Roar 4: Director's Cut", renamed.Title);
        Assert.Equal("Bloody Roar 4 (Europe) (En,Fr,De,Es,It).ps2", (await _cards.ChooseAsync(renamed, MemoryCardMode.File, Ct)).FileName);
    }

    [Fact]
    public async Task A_game_s_discs_share_one_card_named_without_the_disc()
    {
        var first = await _cards.ChooseAsync(await Game("Tidal Run (Europe) (Disc 1).chd"), MemoryCardMode.File, Ct);
        var second = await _cards.ChooseAsync(await Game("Tidal Run (Europe) (Disc 2 of 2).chd"), MemoryCardMode.File, Ct);

        Assert.Equal("Tidal Run (Europe).ps2", first.FileName);
        Assert.Equal(first, second);
        Assert.Equal("(Disc 1).ps2", MemoryCards.FileName("(Disc 1).chd"));
    }
}
