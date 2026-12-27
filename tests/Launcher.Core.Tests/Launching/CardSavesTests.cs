using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>A Dreamcast game's own memory cards in RetroArch's Flycast, and a PS2 game's in PCSX2 (R12), against the real sigil.</summary>
public sealed class CardSavesTests : IDisposable
{
    private const string Id = "T-8111N";

    private readonly TempDir _dir = new();

    private string A => Directory.CreateDirectory(_dir.Combine("a", "dreamcast")).FullName;

    private string B => Directory.CreateDirectory(_dir.Combine("b", "dreamcast")).FullName;

    public void Dispose() => _dir.Dispose();

    private static SyncedSave Save(string id = Id) => SigilSaves.Save(SigilSaves.Game("dreamcast", "flycast", "Game (Europe).chd")! with { SaveId = id });

    private static byte[] Card(string name) => MadeUpSaves.Card(name + ".bin");

    [Fact]
    public void A_game_s_card_passes_to_another_computer_and_the_other_games_stay()
    {
        Put(A, Id + ".A1.bin", Card("dreamcast-1"));
        Put(A, Id + ".A2.bin", Card("dreamcast-empty"));
        Put(A, "T-0000.A1.bin", Card("dreamcast-second"));
        Put(B, "T-0000.A1.bin", Card("dreamcast-2"));

        var unit = SigilSaves.Read(A, Save())!;
        SigilSaves.Restore(B, Save(), unit.Bytes, unit.Name);

        Assert.Equal("vmu_A1.bin", unit.Name);
        Assert.Equal(["T-0000.A1.bin", Id + ".A1.bin"], Names(B));
        Assert.Equal(unit.Identity, SigilSaves.Read(B, Save())!.Identity);
        Assert.Equal(Card("dreamcast-2"), File.ReadAllBytes(Path.Combine(B, "T-0000.A1.bin")));
    }

    [Fact]
    public void Cards_with_nothing_on_them_are_no_save()
    {
        Put(A, Id + ".A1.bin", Card("dreamcast-empty"));
        Put(A, Id + ".B1.bin", Card("dreamcast-empty"));

        Assert.Null(SigilSaves.Read(A, Save()));
        Assert.Null(SaveFiles.Hash(A, Save()));
    }

    [Fact]
    public void The_second_player_s_card_travels_in_a_zip_and_goes_back_to_its_port()
    {
        Put(A, Id + ".B1.bin", Card("dreamcast-second"));
        Put(B, Id + ".A1.bin", Card("dreamcast-1"));

        var unit = SigilSaves.Read(A, Save())!;
        SigilSaves.Restore(B, Save(), unit.Bytes, unit.Name);

        Assert.Equal("Game (Europe).zip", unit.Name);
        Assert.Equal(["vmu_B1.bin"], MadeUpSaves.Unzip(unit.Bytes).Keys);
        Assert.Equal(unit.Identity, SigilSaves.Read(B, Save())!.Identity);
    }

    [Fact]
    public void A_kept_copy_of_another_client_s_second_card_goes_back_to_its_port()
    {
        Assert.Equal("vmu_B1.bin", SigilSaves.NameOfKept("x-server-0" + SigilSaves.KeptExtension("vmu_B1 [2026-12-27_10-00-00].bin")));
        Assert.Equal("vmu_A1.bin", SigilSaves.NameOfKept("x-here-0" + SigilSaves.KeptExtension("vmu_A1.bin")));
    }

    [Theory]
    [InlineData("T 12/34", "T_12_34.A1.bin")]
    [InlineData("MK-51035", "MK-51035.A1.bin")]
    public void The_card_is_found_by_the_name_Flycast_gives_it(string id, string file)
    {
        Put(A, file, Card("dreamcast-1"));

        Assert.NotNull(SigilSaves.Read(A, Save(id)));
        SigilSaves.Restore(B, Save(id), Card("dreamcast-2"), "vmu_A1.bin");
        Assert.Equal([file], Names(B));
    }

    [Fact]
    public void A_card_Flycast_named_after_the_file_is_still_read()
    {
        Put(A, "Game (Europe).A1.bin", Card("dreamcast-1"));

        Assert.Equal("vmu_A1.bin", SigilSaves.Read(A, Save())?.Name);
        Assert.Single(SyncedSaves.Of(ProfileSaves.RetroArch, A, "Game (Europe).chd", [], sigilGame: Save().Sigil));
    }

    [Fact]
    public void A_damaged_card_from_the_server_changes_nothing()
    {
        Put(A, Id + ".A1.bin", Card("dreamcast-1"));

        Assert.Throws<SaveFileException>(() => SigilSaves.Restore(A, Save(), new byte[131072], "vmu_A1.bin"));
        Assert.Throws<SaveFileException>(() => SigilSaves.Restore(A, Save(), Card("dreamcast-empty"), "vmu_A1.bin"));

        Assert.Equal(Card("dreamcast-1"), File.ReadAllBytes(Path.Combine(A, Id + ".A1.bin")));
    }

    [Fact]
    public void The_product_number_is_the_disc_s_or_what_Flycast_wrote()
    {
        File.WriteAllBytes(_dir.Combine("Game.cdi"), MadeUpSaves.DreamcastDisc(Id));
        File.WriteAllBytes(_dir.Combine("Other.cdi"), new byte[4096]);

        Assert.Equal(Id, SigilSaves.ReadProductNumber(SigilSaves.Game("dreamcast", "flycast", _dir.Combine("Game.cdi"))!));
        Assert.Null(SigilSaves.ReadProductNumber(SigilSaves.Game("dreamcast", "flycast", _dir.Combine("Other.cdi"))!));
        Assert.Null(SigilSaves.ReadProductNumber(SigilSaves.Game("dreamcast", "flycast", _dir.Combine("missing.cdi"))!));

        Put(A, Id + ".A1.bin", [1]);
        Put(A, Id + ".A2.bin", [1]);
        Put(A, "T-OLD.A1.bin", [1]);
        File.SetLastWriteTimeUtc(Path.Combine(A, "T-OLD.A1.bin"), new DateTime(2020, 1, 1, 0, 0, 0, DateTimeKind.Utc));
        Assert.Equal([Id + ".A1.bin"], SyncedSaves.Learn(ProfileSaves.RetroArch, A, DateTimeOffset.UtcNow.AddMinutes(-5)));
        Assert.Empty(SyncedSaves.Of(ProfileSaves.RetroArch, A, "Game (Europe).chd", [], sigilGame: Save().Sigil! with { SaveId = null }));
    }

    [Theory]
    [InlineData("ps2-1", false)]
    [InlineData("ps2-other-1", false)]
    [InlineData("ps2-empty", true)]
    [InlineData("ps2-system", true)]
    public void A_PS2_card_without_a_game_s_save_is_no_save(string card, bool blank)
    {
        Put(A, "Game.ps2", MadeUpSaves.Card(card + ".ps2"));
        var save = new SyncedSave(SyncedSaves.Autosave, "Game.ps2", ["Game.ps2"], Zipped: false);

        Assert.Equal((blank, blank), (SaveFiles.Hash(A, save) is null, SaveFiles.Read(A, save) is null));
    }

    [Fact]
    public void A_PS2_card_never_formatted_is_no_save_and_a_file_sigil_can_t_read_is_one()
    {
        Put(A, "New.ps2", MadeUpSaves.Fill(8650752, 0xFF));
        Put(A, "Odd.ps2", [1, 2, 3]);

        Assert.Equal((true, false), (SigilSaves.IsBlankPs2Card(Path.Combine(A, "New.ps2")), SigilSaves.IsBlankPs2Card(Path.Combine(A, "Odd.ps2"))));
    }

    private static void Put(string folder, string name, byte[] bytes) => File.WriteAllBytes(Path.Combine(folder, name), bytes);

    private static List<string> Names(string folder) => [.. Directory.GetFiles(folder).Select(f => Path.GetFileName(f)).Order(StringComparer.Ordinal)];
}
