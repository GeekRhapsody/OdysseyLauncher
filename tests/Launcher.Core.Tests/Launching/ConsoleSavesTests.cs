using System.Buffers.Binary;
using System.Text;
using Launcher.Core.Launching.Saves;
using Launcher.Core.Tests.TestSupport;

namespace Launcher.Core.Tests.Launching;

/// <summary>
/// PS3 saves on RPCS3 and Xbox 360 saves on Xenia (R12), against the real sigil: the game's folders alone, under each
/// computer's own user, with the header each Xenia reads.
/// </summary>
public sealed class ConsoleSavesTests : IDisposable
{
    private const string Id = "BLUS31426";
    private const string Title = "4D5307DC";
    private const string Ana = "E030000043414231";
    private const string Ben = "E0300000AAAABBBB";
    private const string Nobody = "0000000000000000";

    private readonly TempDir _dir = new();

    public void Dispose() => _dir.Dispose();

    private static SyncedSave Ps3(string user) => SigilSaves.Save(SigilSaves.Ps3Game("Game.iso", Id, user));

    private static SyncedSave Xbox(string user, bool edge) => SigilSaves.Save(SigilSaves.Xbox360Game("Game.iso", Title, user, edge));

    /// <summary>The header Xenia Edge writes beside a save (<c>XCONTENT_AGGREGATE_DATA</c>).</summary>
    internal static byte[] EdgeHeader(string file, string title = Title)
    {
        var header = new byte[0x148];
        BinaryPrimitives.WriteUInt32BigEndian(header, 1);
        BinaryPrimitives.WriteUInt32BigEndian(header.AsSpan(4), 1);
        Encoding.BigEndianUnicode.GetBytes("Chapter one").CopyTo(header, 8);
        Encoding.ASCII.GetBytes(file).CopyTo(header, 0x108);
        BinaryPrimitives.WriteUInt32BigEndian(header.AsSpan(0x140), Convert.ToUInt32(title, 16));
        return header;
    }

    [Fact]
    public void A_PS3_game_s_folders_go_under_the_other_computer_s_user_and_another_game_s_stay()
    {
        var (a, b) = (_dir.Combine("a"), _dir.Combine("b"));
        Put(a, $"dev_hdd0/home/00000001/savedata/{Id}-SAVE1/DATA.BIN", 1);
        Put(a, $"dev_hdd0/home/00000001/savedata/{Id}-SAVE1/PARAM.SFO", 2);
        Put(a, $"dev_hdd0/home/00000001/savedata/{Id}GAMEDATA/sub/DEEP.BIN", 3);
        Put(a, "dev_hdd0/home/00000001/savedata/BCUS98174-OTHER/DATA.BIN", 4);
        Put(a, "dev_hdd0/home/00000002/savedata/" + Id + "-SAVE1/DATA.BIN", 5);
        Put(b, "dev_hdd0/home/00000002/savedata/BCUS98174-OTHER/DATA.BIN", 6);
        Put(b, $"dev_hdd0/home/00000002/savedata/{Id}-DELETED/DATA.BIN", 7);

        var unit = SigilSaves.Read(a, Ps3("00000001"))!;
        SigilSaves.Restore(b, Ps3("00000002"), unit.Bytes, unit.Name);

        Assert.Equal(Id + ".zip", unit.Name);
        Assert.Equal([$"{Id}-SAVE1/DATA.BIN", $"{Id}-SAVE1/PARAM.SFO", $"{Id}GAMEDATA/sub/DEEP.BIN"], MadeUpSaves.Unzip(unit.Bytes).Keys.Order(StringComparer.Ordinal));
        Assert.Equal(
            ["BCUS98174-OTHER/DATA.BIN", $"{Id}-SAVE1/DATA.BIN", $"{Id}-SAVE1/PARAM.SFO", $"{Id}GAMEDATA/sub/DEEP.BIN"],
            Tree(Path.Combine(b, "dev_hdd0", "home", "00000002", "savedata")));
        Assert.Equal(unit.Identity, SigilSaves.Read(b, Ps3("00000002"))!.Identity);
        Assert.Equal([6], File.ReadAllBytes(Path.Combine(b, "dev_hdd0/home/00000002/savedata/BCUS98174-OTHER/DATA.BIN")));
    }

    [Fact]
    public void An_Xbox_360_save_goes_from_Edge_to_Canary_with_the_header_Canary_reads_and_back()
    {
        var (edge, canary, again) = (_dir.Combine("edge"), _dir.Combine("canary"), _dir.Combine("again"));
        Put(edge, $"content/{Ana}/{Title}/00000001/SAVE01/data.bin", 1);
        PutBytes(edge, $"content/{Ana}/{Title}/Headers/00000001/SAVE01.header", EdgeHeader("SAVE01"));
        Put(edge, $"content/{Ana}/FFFE07D1/00010000/{Ana}/Account", 9);
        Put(edge, $"content/{Ana}/58410A2B/00000001/OTHER/data.bin", 8);

        var first = SigilSaves.Read(edge, Xbox(Ana, edge: true))!;
        SigilSaves.Restore(canary, Xbox(Ben, edge: false), first.Bytes, first.Name);
        var second = SigilSaves.Read(canary, Xbox(Ben, edge: false))!;
        SigilSaves.Restore(again, Xbox(Ana, edge: true), second.Bytes, second.Name);

        Assert.Equal((Title + ".zip", Title + ".zip"), (first.Name, second.Name));
        Assert.Equal([$"{Title}/00000001/SAVE01/data.bin", $"{Title}/Headers/00000001/SAVE01.header"], MadeUpSaves.Unzip(first.Bytes).Keys.Order(StringComparer.Ordinal));
        Assert.Equal([$"content/{Ben}/{Title}/00000001/SAVE01/data.bin", $"content/{Ben}/{Title}/Headers/00000001/SAVE01.header"], Tree(canary));
        var header = File.ReadAllBytes(Path.Combine(canary, $"content/{Ben}/{Title}/Headers/00000001/SAVE01.header"));
        Assert.Equal((0xA000, "CON "), (header.Length, Encoding.ASCII.GetString(header, 0, 4)));
        Assert.Equal([first.Identity, first.Identity], [second.Identity, SigilSaves.Read(again, Xbox(Ana, edge: true))!.Identity]);
    }

    [Fact]
    public void An_Xbox_360_save_the_profiles_share_travels_too()
    {
        var (a, b) = (_dir.Combine("a"), _dir.Combine("b"));
        Put(a, $"content/{Nobody}/{Title}/00000001/SHARED/data.bin", 1);

        var unit = SigilSaves.Read(a, Xbox(Ana, edge: false))!;
        SigilSaves.Restore(b, Xbox(Ben, edge: false), unit.Bytes, unit.Name);

        Assert.Equal([$"device/{Title}/00000001/SHARED/data.bin"], MadeUpSaves.Unzip(unit.Bytes).Keys);
        Assert.Equal([$"content/{Nobody}/{Title}/00000001/SHARED/data.bin"], Tree(b));
    }

    [Theory]
    [InlineData("content")]
    [InlineData("dev_hdd0")]
    public void A_save_root_named_like_the_emulator_s_own_folder_isn_t_taken_for_it(string name)
    {
        var folder = Path.Combine(_dir.Combine(name), "saves", "ana", "x");
        Put(folder, $"content/{Ana}/{Title}/00000001/SAVE01/data.bin", 1);
        Put(folder, $"dev_hdd0/home/00000001/savedata/{Id}/DATA.BIN", 1);

        Assert.NotNull(SigilSaves.Read(folder, Xbox(Ana, edge: false)));
        Assert.NotNull(SigilSaves.Read(folder, Ps3("00000001")));
    }

    [Theory]
    [InlineData("BCUS98174-OTHER/DATA.BIN")]
    [InlineData("../../evil.bin")]
    [InlineData("loose.bin")]
    public void A_PS3_zip_with_anything_but_the_game_s_folders_changes_nothing(string name)
    {
        var folder = _dir.Combine("a");
        Put(folder, $"dev_hdd0/home/00000001/savedata/{Id}-SAVE1/DATA.BIN", 1);
        var before = Tree(folder);

        Assert.Throws<SaveFileException>(() => SigilSaves.Restore(folder, Ps3("00000001"), MadeUpSaves.Zip(($"{Id}-SAVE1/DATA.BIN", [2]), (name, [3])), Id + ".zip"));

        Assert.Equal(before, Tree(folder));
        Assert.Equal([1], File.ReadAllBytes(Path.Combine(folder, $"dev_hdd0/home/00000001/savedata/{Id}-SAVE1/DATA.BIN")));
    }

    [Fact]
    public void A_kept_copy_is_put_back()
    {
        var (folder, backups) = (_dir.Combine("a"), _dir.Combine("backups"));
        var file = $"dev_hdd0/home/00000001/savedata/{Id}-SAVE1/DATA.BIN";
        Put(folder, file, 1);
        SaveBackups.KeepHere(backups, "ps3", folder, Ps3("00000001"), DateTimeOffset.UnixEpoch);
        Put(folder, file, 2);

        SaveBackups.Restore(backups, "ps3", folder, Ps3("00000001"), Assert.Single(SaveBackups.List(backups, "ps3", Id + ".zip")), DateTimeOffset.UnixEpoch.AddDays(1));

        Assert.Equal([1], File.ReadAllBytes(Path.Combine(folder, file)));
        Assert.Equal(2, SaveBackups.List(backups, "ps3", Id + ".zip").Count);
    }

    [Fact]
    public void RPCS3_s_user_is_the_one_last_chosen_else_its_first()
    {
        var context = Context("rpcs3", "rpcs3.exe");
        var home = OperatingSystem.IsWindows() ? "rpcs3" : "roaming/rpcs3";
        Assert.Equal("00000001", ProfileSaves.Rpcs3User(context));

        _dir.File(home + "/GuiConfigs/persistent_settings.dat", "[Users]\nactive_user=00000004\n");
        Assert.Equal("00000004", ProfileSaves.Rpcs3User(context));
        _dir.File(home + "/GuiConfigs/persistent_settings.dat", "[Users]\nactive_user=../../x\n");
        Assert.Equal("00000001", ProfileSaves.Rpcs3User(context));
    }

    [Fact]
    public void Xenia_s_profile_is_the_one_it_signs_in_when_it_s_here_else_the_only_one()
    {
        var canary = Context("xenia", "xenia_canary.exe");
        var edge = Context("xenia", "xenia_edge.exe");
        Assert.Equal((false, true), (ProfileSaves.IsXeniaEdge(canary), ProfileSaves.IsXeniaEdge(edge)));
        Assert.Null(ProfileSaves.XeniaUser(canary));

        Put(canary.Folder, $"content/{Ana}/FFFE07D1/00010000/{Ana}/Account", 1);
        Put(canary.Folder, $"content/{Nobody}/{Title}/00000001/S/data.bin", 1);
        Put(canary.Folder, $"content/{Ben}/{Title}/00000001/S/data.bin", 1);
        Assert.Equal(Ana, ProfileSaves.XeniaUser(canary));

        Put(canary.Folder, $"content/{Ben}/FFFE07D1/00010000/{Ben}/Account", 1);
        Assert.Null(ProfileSaves.XeniaUser(canary));
        _dir.File("xenia/xenia-canary.config.toml", $"[Profiles]\nlogged_profile_slot_0_xuid = \"{Ben}\"\t# XUID of the profile\n");
        _dir.File("xenia/xenia-edge.config.toml", $"[Profiles]\nlogged_profile_slot_0_xuid = \"{Ana.ToLowerInvariant()}\"\n");
        Assert.Equal((Ben, Ana), (ProfileSaves.XeniaUser(canary), ProfileSaves.XeniaUser(edge)));
    }

    [Theory]
    [InlineData("dev_hdd0/home/00000001/savedata/BLUS31426-SAVE1", "BLUS31426")]
    [InlineData("dev_hdd0/home/00000001/savedata/.working_BLUS31426", null)]
    [InlineData("content/E030000043414231/4D5307DC", "4D5307DC")]
    [InlineData("content/E030000043414231/FFFE07D1", null)]
    [InlineData("content/4D5307DC", null)]
    public void A_folder_written_in_a_session_says_the_game_s_id(string path, string? id) => Assert.Equal(id, SigilSaves.ConsoleIdOf(path));

    [Fact]
    public void A_PS3_game_s_id_is_read_from_its_folder_or_its_name()
    {
        Directory.CreateDirectory(_dir.Combine("Game.ps3", "PS3_GAME"));
        File.WriteAllBytes(_dir.Combine("Game.ps3", "PS3_GAME", "PARAM.SFO"), Sfo("TITLE_ID", Id));

        Assert.Equal(Id, SigilSaves.ReadConsoleId(SigilSaves.Ps3Game(_dir.Combine("Game.ps3"), null, "00000001")));
        Assert.Equal("NPUA80083", SigilSaves.ReadConsoleId(SigilSaves.Ps3Game(_dir.File("Flower [NPUA80083].iso", "x"), null, "00000001")));
        Assert.Null(SigilSaves.ReadConsoleId(SigilSaves.Ps3Game(_dir.File("Unknown.iso", "x"), null, "00000001")));
        Assert.Null(SigilSaves.ReadConsoleId(SigilSaves.Xbox360Game(_dir.Combine("missing.iso"), null, null, edge: false)));
    }

    /// <summary>A PARAM.SFO of one value.</summary>
    private static byte[] Sfo(string key, string value)
    {
        var data = Encoding.ASCII.GetBytes(value + "\0");
        var sfo = new byte[0x14 + 0x10 + 0x10 + data.Length];
        new byte[] { 0, (byte)'P', (byte)'S', (byte)'F', 1, 1 }.CopyTo(sfo, 0);
        BitConverter.TryWriteBytes(sfo.AsSpan(8), 0x24);
        BitConverter.TryWriteBytes(sfo.AsSpan(12), 0x34);
        BitConverter.TryWriteBytes(sfo.AsSpan(16), 1);
        BitConverter.TryWriteBytes(sfo.AsSpan(0x16), (ushort)0x0204);
        BitConverter.TryWriteBytes(sfo.AsSpan(0x18), data.Length);
        BitConverter.TryWriteBytes(sfo.AsSpan(0x1C), data.Length);
        Encoding.ASCII.GetBytes(key).CopyTo(sfo, 0x24);
        data.CopyTo(sfo, 0x34);
        return sfo;
    }

    private SaveContext Context(string folder, string program) =>
        new(_dir.Combine("data", "saves", "ana", folder), _dir.Combine(folder, program), _dir.Combine("data"), _dir.Combine("roaming"), _dir.Path) { LocalApplicationData = _dir.Combine("local") };

    private static void Put(string folder, string relative, byte value) => PutBytes(folder, relative, [value]);

    private static void PutBytes(string folder, string relative, byte[] bytes)
    {
        var path = Path.Combine(folder, relative);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, bytes);
    }

    private static List<string> Tree(string folder) =>
        [.. Directory.GetFiles(folder, "*", SearchOption.AllDirectories).Select(f => Path.GetRelativePath(folder, f).Replace('\\', '/')).Order(StringComparer.Ordinal)];
}
