using System.Globalization;
using System.Net;
using System.Text;
using Launcher.Core.Config;
using Launcher.Core.Launching;
using Launcher.Core.Library;
using Launcher.Core.Platform;
using Launcher.Core.Romm;

/// <summary>
/// <c>core-bench &lt;work&gt; --launch-pull &lt;FakeEmulator.exe&gt;</c> (R2): a launch's own time to the emulator (from
/// <see cref="LaunchService.LaunchAsync(GameDetails, string?, CancellationToken)"/> to the process started, the log's "ms to prepare")
/// with the player's saves pulled from RomM first, against a RomM on this machine (an HttpListener answering as RomM
/// 5.5.2 did, at once or 5 s late) or a closed port. Medians of 11 launches of the fake emulator, on the export's runtime.
/// Then the same for a PC game (R3): a Windows game's batch file that starts the fake emulator, its saves swapped for
/// the profile and synced as one zip. Then savestates (R4, R5): the same launches of a RetroArch game and a standalone
/// PPSSPP game with states off (as before them) and on, up to date or with a newer state to bring; and a standalone PCSX2
/// game's (R6), a zip whose memory PCSX2 compresses with zstd, hashed by its contents as RomM hashes it. Then GameCube
/// and Wii games on standalone Dolphin (R7): their code read from the disc once, then kept, and their save one zip. Then
/// a 3DS game on standalone Azahar and on RetroArch's Azahar core (R8): its title id read from its compressed ROM once,
/// then kept, and its save and extdata one zip. Then the saves RomM's sigil translates (R12): a Game Boy Color game's
/// with its clock, an N64 game's, and a Mega-CD game's launch, which reads its disc's id and looks at the shared cart.
/// </summary>
internal static class LaunchPullBench
{
    private const string Token = "rmm_0000000000000000000000000000000000000000000000000000000000000000";
    private const int Runs = 11;
    private static readonly byte[] Save = [.. Enumerable.Repeat((byte)7, 8192)];
    // Two versions of the server's newer save and PC zip, which it moves between before each launch (FakeRomm.Version).
    private static readonly byte[][] Saves = [Save, [.. Enumerable.Repeat((byte)8, 8192)]];
    private static readonly string[] SaveMd5s = [.. Saves.Select(s => Convert.ToHexStringLower(System.Security.Cryptography.MD5.HashData(s)))];
    private static readonly byte[][] PcZips = [.. Saves.Select(s => ZipOf("Saves/slot1.sav", s))];
    private static readonly string[] PcZipHashes = [.. PcZips.Select(z => Launcher.Core.Launching.Saves.SaveFiles.HashOf(z, zipped: true))];

    public static async Task<int> RunAsync(string work, string fakeEmulator)
    {
        using var server = new FakeRomm();
        var closed = new Uri($"http://127.0.0.1:{FakeRomm.FreePort()}/");
        Console.WriteLine($"Launch with a pull from RomM: medians of {Runs} launches of the fake emulator, ms from LaunchAsync to the process started.");
        await MeasureAsync("no save sync (before R2)", work, fakeEmulator, server.Address, linked: false, sync: false, server);
        await MeasureAsync("save sync, profile not linked", work, fakeEmulator, server.Address, linked: false, sync: true, server);
        await MeasureAsync("online, saves up to date", work, fakeEmulator, server.Address, linked: true, sync: true, server);
        server.Mode = FakeRomm.Answer.NewerSave;
        await MeasureAsync("online, a newer 8 KB save to bring", work, fakeEmulator, server.Address, linked: true, sync: true, server);
        server.Mode = FakeRomm.Answer.UpToDate;
        await MeasureAsync("offline (the port refuses)", work, fakeEmulator, closed, linked: true, sync: true, server);
        await MeasureAsync("offline, known from the last check", work, fakeEmulator, closed, linked: true, sync: true, server, RommState.Offline);
        server.Delay = TimeSpan.FromSeconds(5);
        await MeasureAsync("slow server (answers after 5 s)", work, fakeEmulator, server.Address, linked: true, sync: true, server);

        server.Delay = TimeSpan.Zero;
        Console.WriteLine("A PC game (R3), its saves swapped for the profile and synced as one zip:");
        await MeasurePcAsync("PC, no save sync", work, fakeEmulator, server, server.Address, sync: false);
        await MeasurePcAsync("PC, online, saves up to date", work, fakeEmulator, server, server.Address, sync: true);
        server.Mode = FakeRomm.Answer.NewerPcZip;
        await MeasurePcAsync("PC, online, a newer zip to bring", work, fakeEmulator, server, server.Address, sync: true);
        server.Mode = FakeRomm.Answer.UpToDate;
        await MeasurePcAsync("PC, offline (the port refuses)", work, fakeEmulator, server, closed, sync: true);
        await MeasurePcAsync("PC, offline, known from the last check", work, fakeEmulator, server, closed, sync: true, RommState.Offline);
        server.Delay = TimeSpan.FromSeconds(5);
        await MeasurePcAsync("PC, slow server (answers after 5 s)", work, fakeEmulator, server, server.Address, sync: true);

        server.Delay = TimeSpan.Zero;
        Console.WriteLine("Savestates (R4, R5, R6), online, saves up to date: states off (before them), then on:");
        foreach (var game in (StatesGame[])[RetroArchGame, PpssppGame, Pcsx2Game])
        {
            var megabytes = game.State.Length / 1024 / 1024;
            await MeasureStatesAsync($"{game.Name}, states off (before)", work, fakeEmulator, server, game, states: false, newer: false);
            await MeasureStatesAsync($"{game.Name}, states on, the same {megabytes} MB state on both sides", work, fakeEmulator, server, game, states: true, newer: false);
            await MeasureStatesAsync($"{game.Name}, states on, a newer {megabytes} MB state to bring", work, fakeEmulator, server, game, states: true, newer: true);
        }

        Console.WriteLine("GameCube and Wii (R7), standalone Dolphin, online: no save sync, then sync:");
        await MeasureZipGamesAsync(work, fakeEmulator, server, [GameCubeGame, WiiGame]);
        Console.WriteLine("3DS (R8), online: no save sync, then sync:");
        await MeasureZipGamesAsync(work, fakeEmulator, server, [N3dsGame, N3dsCoreGame]);
        Console.WriteLine("Wii U and Vita (R11), online: no save sync, then sync:");
        await MeasureZipGamesAsync(work, fakeEmulator, server, [WiiUGame, VitaGame]);
        Console.WriteLine("Saves sigil translates (R12), RetroArch, online: no save sync, then sync:");
        await MeasureZipGamesAsync(work, fakeEmulator, server, [ClockGame, N64Game]);
        await MeasureZipGameAsync("Mega-CD, no save sync", work, fakeEmulator, server, MegaCdGame, sync: false, newer: false);
        await MeasureZipGameAsync("Mega-CD, saves up to date", work, fakeEmulator, server, MegaCdGame, sync: true, newer: false);

        return 0;
    }

    /// <summary>
    /// A game whose states a launch pulls: its system, file, emulator, where its state is, RomM's bank and name for it,
    /// and another version of it (by default every byte one more).
    /// </summary>
    private sealed record StatesGame(string Name, string System, string Rom, string Saves, string? Core, string StatePath, string Bank, string ServerName, byte[] State, byte[]? Newer = null)
    {
        /// <summary>RomM's hash of the state (a zip's by its contents), worked out once: the fake server answers with it at every launch, which isn't the launcher's time.</summary>
        public string Md5 { get; } = Launcher.Core.Launching.Saves.SaveFiles.HashOf(State, zipped: false);

        public byte[] Other => Newer ?? [.. State.Select(b => (byte)(b + 1))];
    }

    private static readonly StatesGame RetroArchGame = new(
        "RetroArch", "snes", "Game (World).sfc", "retroarch", "snes9x_libretro.dll", "snes/Game (World).state", "snes9x",
        "Game (World) [2026-12-16_16-37-36-616].state", [.. Enumerable.Repeat((byte)3, 1024 * 1024)]);

    // A PSP state is tens of MB before PPSSPP compresses it; 16 MB stands for a large one.
    private static readonly StatesGame PpssppGame = new(
        "standalone PPSSPP", "psp", "Game [ULUS10041].iso", "ppsspp", null, "psp/PPSSPP_STATE/ULUS10041_1.00_0.ppst", "ppsspp-standalone",
        "ULUS10041_1.00_0 [2026-12-16_16-37-36-616].ppst", [.. Enumerable.Repeat((byte)5, 16 * 1024 * 1024)]);

    // A PCSX2 state: 32 MB of the PS2's memory, a quarter of it random, zstd-compressed (its default) to about 8 MB, and a
    // screenshot; its game's disc can't be read here, so it's found by the server's name for it, as on a first launch.
    private static readonly StatesGame Pcsx2Game = new(
        "standalone PCSX2", "ps2", "Game (USA).iso", "pcsx2", null, "ps2/states/SLUS-20946 (1A2B3C4D).00.p2s", "pcsx2-standalone",
        "SLUS-20946 (1A2B3C4D).00 [2026-12-20_13-34-27-245].p2s", Pcsx2State(1), Pcsx2State(2));

    /// <summary>
    /// A game whose save is one zip: a GameCube or Wii game on Dolphin (R7), a 3DS game on Azahar (R8), a Wii U or Vita game (R11). Its ROM (made up:
    /// a disc's id and a Wii disc's ticket, a 3DS ROM's header), its emulator's saves kind and core, its save's emulator
    /// on RomM, where its save is, RomM's name for its zip, and two versions of the zip (its files random, so they don't
    /// compress), which the server moves between to bring a newer one at each launch.
    /// </summary>
    private sealed record ZipGame(
        string Name, string System, string Rom, byte[] Disc, string Saves, string? Core, string Emulator, string SaveFolder, string ServerName, byte[][] Versions)
    {
        public string[] Hashes { get; } = [.. Versions.Select(v => Launcher.Core.Launching.Saves.SaveFiles.HashOf(v, zipped: true))];
    }

    // A GameCube game's two saves of 16 blocks each (a block is 8 KB), and a Wii game's data/ folder of about 1 MB.
    private static readonly ZipGame GameCubeGame = new(
        "GameCube", "gc", "Game (USA).iso", Disc("GILE51", wii: false), "dolphin", null, "dolphin", "gc/Card A", "GILE [2026-12-20_13-34-27-245].zip",
        [.. Enumerable.Range(1, 2).Select(seed => Zip(("51-GILE-save one.gci", Gci("GILE", seed)), ("51-GILE-save two.gci", Gci("GILE", seed + 10))))]);

    private static readonly ZipGame WiiGame = new(
        "Wii", "wii", "Game (USA).iso", Disc("SM2E01", wii: true), "dolphin", null, "dolphin", "wii/nand/title/00010000/534d3245", "SM2E [2026-12-20_13-34-27-245].zip",
        [.. Enumerable.Range(1, 2).Select(seed => Zip(("534d3245/data/banner.bin", Random(seed, 0x60A0)), ("534d3245/data/save.bin", Random(seed + 10, 1024 * 1024))))]);

    // A 3DS game's title save of 512 KB and its extdata of 1 MB, on standalone Azahar's SD card, then the core's.
    private static readonly ZipGame N3dsGame = new(
        "standalone Azahar", "n3ds", "Game (Europe).zcci", N3dsRom(0x000400000008B600), "azahar", null, "azahar", "n3ds/sdmc",
        "000400000008B600 [2026-12-20_13-34-27-245].zip",
        [.. Enumerable.Range(1, 2).Select(seed => Zip(
            ("00040000/0008b600/data/00000001/main.dat", Random(seed, 512 * 1024)),
            ("00040000/0008b600/data/00000001.metadata", Random(seed + 20, 64)),
            ("00040000/0008b600/extdata/user/extra.dat", Random(seed + 10, 1024 * 1024))))]);

    // Game Boy Color: a ROM's header (MBC3 with a clock), 32 KB of RAM and mGBA's 48-byte clock. N64: EEPROM and SRAM.
    private static readonly ZipGame ClockGame = new(
        "Game Boy Color with a clock", "gbc", "Game (USA).gbc", ClockRom(), "retroarch", "mgba_libretro.dll", "retroarch", "gbc", "Game (USA) [2026-12-26_13-34-27-245].zip",
        [.. Enumerable.Range(1, 2).Select(seed => Zip(("save.sram", Random(seed, 32 * 1024)), ("clock.rtc", new byte[48])))]);

    private static readonly ZipGame N64Game = new(
        "N64", "n64", "Game (USA).z64", new byte[4096], "retroarch", "mupen64plus_next_libretro.dll", "retroarch", "n64", "Game (USA) [2026-12-26_13-34-27-245].zip",
        [.. Enumerable.Range(1, 2).Select(seed => Zip(("eeprom", Random(seed, 0x200)), ("sram", Random(seed + 10, 32 * 1024))))]);

    // Only launched with nothing on RomM: a made-up card needs more than random bytes.
    private static readonly ZipGame MegaCdGame = new(
        "Mega-CD", "megacd", "Game (USA).iso", MegaCdDisc(), "retroarch", "genesis_plus_gx_libretro.dll", "retroarch", "megacd", "Game (USA) [2026-12-26_13-34-27-245].zip", ClockGame.Versions);

    private static byte[] ClockRom()
    {
        var rom = new byte[32 * 1024];
        rom[0x147] = 0x10;
        rom[0x14D] = unchecked((byte)(0 - 0x10 - (0x14C - 0x134 + 1)));
        return rom;
    }

    private static byte[] MegaCdDisc()
    {
        var disc = new byte[16 * 2048];
        Encoding.ASCII.GetBytes("SEGADISCSYSTEM  ").CopyTo(disc, 0);
        Encoding.ASCII.GetBytes("GM T-99999     ").CopyTo(disc, 0x180);
        return disc;
    }

    private static readonly ZipGame N3dsCoreGame = N3dsGame with { Name = "RetroArch's Azahar core", Saves = "retroarch", Core = "azahar_libretro.dll", SaveFolder = "n3ds/Azahar" };

    // A Wii U game's account and common saves of 2 MB in all, its id in its name; a Vita game's 1 MB, its package's param.sfo read.
    private static readonly ZipGame WiiUGame = new(
        "Wii U", "wiiu", "Game [00050000101F2800].wux", [1, 2, 3, 4], "cemu", null, "cemu", "wiiu/mlc01", "00050000101F2800 [2026-12-20_13-34-27-245].zip",
        [.. Enumerable.Range(1, 2).Select(seed => Zip(("101f2800/user/account/save.bin", Random(seed, 1024 * 1024)), ("101f2800/user/common/shared.bin", Random(seed + 10, 1024 * 1024))))]);

    private static readonly ZipGame VitaGame = new(
        "Vita", "psvita", "Game [PCSF00024].vpk", Zip(("sce_sys/param.sfo", ParamSfo("PCSF00024")), ("eboot.bin", Random(1, 64 * 1024))), "vita3k", null, "vita3k", "psvita/ux0",
        "PCSF00024 [2026-12-20_13-34-27-245].zip",
        [.. Enumerable.Range(1, 2).Select(seed => Zip(("PCSF00024/data.bin", Random(seed, 1024 * 1024)), ("PCSF00024/sce_sys/safemem.dat", Random(seed + 10, 64))))]);

    /// <summary>A <c>param.sfo</c> with a <c>TITLE_ID</c> alone: its header, one entry, the key and the value, each padded to 12 bytes.</summary>
    private static byte[] ParamSfo(string titleId)
    {
        var sfo = new byte[60];
        "\0PSF"u8.CopyTo(sfo);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(sfo.AsSpan(8), 36);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(sfo.AsSpan(12), 48);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(sfo.AsSpan(16), 1);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(sfo.AsSpan(24), (uint)titleId.Length + 1);
        "TITLE_ID"u8.CopyTo(sfo.AsSpan(36));
        Encoding.ASCII.GetBytes(titleId).CopyTo(sfo, 48);
        return sfo;
    }

    /// <summary>
    /// A 3DS ROM as Azahar compresses it (<c>.zcci</c>: common/file_derived.h): a Z3DS header, then an NCSD whose
    /// partition 0, at 0x4000, is an NCCH with the program id, as zstd.
    /// </summary>
    private static byte[] N3dsRom(ulong programId)
    {
        var cci = new byte[0x5000];
        "NCSD"u8.CopyTo(cci.AsSpan(0x100));
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(cci.AsSpan(0x120), 0x4000 / 0x200);
        "NCCH"u8.CopyTo(cci.AsSpan(0x4100));
        System.Buffers.Binary.BinaryPrimitives.WriteUInt64LittleEndian(cci.AsSpan(0x4118), programId);
        using var zstd = new ZstdSharp.Compressor();
        var header = new byte[0x20];
        "Z3DSNCSD"u8.CopyTo(header);
        header[8] = 1;
        System.Buffers.Binary.BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(0x0A), (ushort)header.Length);
        return [.. header, .. zstd.Wrap(cci).ToArray()];
    }

    /// <summary>A disc's first 0x60000 bytes as Dolphin reads them (DiscIO): the id and magic word, and a Wii disc's partition table and ticket.</summary>
    private static byte[] Disc(string id, bool wii)
    {
        var disc = new byte[0x60000];
        Encoding.ASCII.GetBytes(id).CopyTo(disc, 0);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(wii ? 0x18 : 0x1C), wii ? 0x5D1C9EA3 : 0xC2339F3D);
        if (wii)
        {
            System.Buffers.Binary.BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x40000), 1);
            System.Buffers.Binary.BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x40004), 0x40020 >> 2);
            System.Buffers.Binary.BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x40020), 0x50000 >> 2);
            System.Buffers.Binary.BinaryPrimitives.WriteUInt32BigEndian(disc.AsSpan(0x50000 + 0x1DC), 0x00010000);
            Encoding.ASCII.GetBytes(id[..4]).CopyTo(disc, 0x50000 + 0x1E0);
        }

        return disc;
    }

    /// <summary>A <c>.gci</c> of 16 blocks: its header (the game code first), then random blocks.</summary>
    private static byte[] Gci(string code, int seed)
    {
        var gci = Random(seed, 0x40 + (16 * 0x2000));
        Encoding.ASCII.GetBytes(code + "51").CopyTo(gci, 0);
        return gci;
    }

    private static byte[] Random(int seed, int length)
    {
        var bytes = new byte[length];
        new Random(seed).NextBytes(bytes);
        return bytes;
    }

    private static byte[] Zip(params (string Name, byte[] Content)[] files)
    {
        using var bytes = new MemoryStream();
        using (var zip = new System.IO.Compression.ZipArchive(bytes, System.IO.Compression.ZipArchiveMode.Create, leaveOpen: true))
        {
            foreach (var (name, content) in files)
            {
                using var entry = zip.CreateEntry(name).Open();
                entry.Write(content);
            }
        }

        return bytes.ToArray();
    }

    /// <summary>Each game's launches with no save sync, then with its saves up to date, then with a newer zip to bring.</summary>
    private static async Task MeasureZipGamesAsync(string work, string fakeEmulator, FakeRomm server, ZipGame[] games)
    {
        foreach (var game in games)
        {
            var kilobytes = game.Versions[0].Length / 1024;
            await MeasureZipGameAsync($"{game.Name}, no save sync", work, fakeEmulator, server, game, sync: false, newer: false);
            await MeasureZipGameAsync($"{game.Name}, saves up to date", work, fakeEmulator, server, game, sync: true, newer: false);
            await MeasureZipGameAsync($"{game.Name}, a newer {kilobytes} KB zip to bring", work, fakeEmulator, server, game, sync: true, newer: true);
        }
    }

    /// <summary>
    /// A game's launches whose save is one zip: no sync; nothing on either side (the negotiation, and the ROM's id, read
    /// at the first launch, then kept); or a newer zip on the server at each launch, brought each time.
    /// </summary>
    private static async Task MeasureZipGameAsync(string label, string work, string fakeEmulator, FakeRomm server, ZipGame game, bool sync, bool newer)
    {
        var folder = Path.Combine(work, "launch-pull", label.Replace(' ', '-').Replace(',', '-').Replace('\'', '-'));
        Directory.CreateDirectory(Path.Combine(folder, "ROMs", game.System));
        await File.WriteAllBytesAsync(Path.Combine(folder, "ROMs", game.System, game.Rom), game.Disc);
        var core = game.Core is { } name ? Path.Combine(folder, "cores", name) : null;
        if (core is not null)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(core)!);
            await File.WriteAllTextAsync(core, "core");
        }

        var config = Config(folder, server.Address, $"[systems.{game.System}]\nemulator = \"fake\"\n", $"""
            [emulators.fake]
            name = "Fake Emu"
            executable = '{fakeEmulator}'
            {(core is null ? string.Empty : $"core = '{core}'")}
            args = ["--fake-sleep=0", "{"{rom}"}"]
            saves = "{game.Saves}"
            """);
        using var library = await LibraryService.OpenAsync(config, Path.Combine(folder, "data"), null, default);
        await library.RescanAsync(game.System, null, default);
        var key = new GameKey(game.System, game.Rom.ToLowerInvariant());
        await library.SetRommLinkAsync(key, server.Address, 1, default);
        await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", server.Address.AbsoluteUri, 1, "ana", 1, "device-1"), Token), default);

        server.Mode = newer ? FakeRomm.Answer.NewerZip : FakeRomm.Answer.UpToDate;
        server.Zip = game;
        using var saves = new RommSaveSync(library, id => id == "ana" ? Token : null)
        {
            ServerState = () => RommState.Unknown, ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder,
        };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), library)
        {
            DataDir = Path.Combine(folder, "data"), ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder, SaveSync = sync ? saves : null,
        };
        var here = Path.Combine(folder, "data", "saves", "ana", game.SaveFolder);
        await TimeLaunchesAsync(label, launcher, (await library.GetGameAsync(key, default))!, () =>
        {
            if (newer)
            {
                server.Version++;
            }
            else if (Directory.Exists(here))
            {
                Directory.Delete(here, recursive: true);
            }
        });
        server.Mode = FakeRomm.Answer.UpToDate;
        server.Zip = null;
    }

    /// <summary>
    /// A game's launches with its states: the same state on both sides (the channel read, the state hashed); a newer one
    /// on the server at each launch, brought each time; or states off, as before R4 and R5.
    /// </summary>
    private static async Task MeasureStatesAsync(string label, string work, string fakeEmulator, FakeRomm server, StatesGame game, bool states, bool newer)
    {
        var folder = Path.Combine(work, "launch-pull", label.Replace(' ', '-').Replace(',', '-'));
        Directory.CreateDirectory(Path.Combine(folder, "ROMs", game.System));
        await File.WriteAllTextAsync(Path.Combine(folder, "ROMs", game.System, game.Rom), "rom");

        // Each case runs its own copy of the fake emulator, as PCSX2's launch writes beside it (below).
        var emulator = Path.Combine(folder, "emu", Path.GetFileName(fakeEmulator));
        Directory.CreateDirectory(Path.GetDirectoryName(emulator)!);
        foreach (var file in Directory.EnumerateFiles(Path.GetDirectoryName(fakeEmulator)!))
        {
            File.Copy(file, Path.Combine(folder, "emu", Path.GetFileName(file)), overwrite: true);
        }

        // PCSX2's launch rewrites PCSX2.ini in its data folder: portable, so that's the copy's, never Documents' PCSX2.
        await File.WriteAllTextAsync(Path.Combine(folder, "emu", "portable.txt"), string.Empty);

        var core = game.Core is { } name ? Path.Combine(folder, "cores", name) : null;
        if (core is not null)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(core)!);
            await File.WriteAllTextAsync(core, "core");
        }

        var config = Config(folder, server.Address, $"[systems.{game.System}]\nemulator = \"fake\"\nmemory_card = \"file\"\n", $"""
            [emulators.fake]
            name = "Fake Emu"
            executable = '{emulator}'
            {(core is null ? string.Empty : $"core = '{core}'")}
            args = ["--fake-sleep=0", "{"{rom}"}"]
            saves = "{game.Saves}"
            """);
        using var library = await LibraryService.OpenAsync(config, Path.Combine(folder, "data"), null, default);
        await library.RescanAsync(game.System, null, default);
        var key = new GameKey(game.System, game.Rom.ToLowerInvariant());
        await library.SetRommLinkAsync(key, server.Address, 1, default);
        await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", server.Address.AbsoluteUri, 1, "ana", 1, "device-1"), Token), default);

        server.Mode = FakeRomm.Answer.UpToDate;
        server.States = states ? game : null;
        var state = Path.Combine(folder, "data", "saves", "ana", game.StatePath);
        Directory.CreateDirectory(Path.GetDirectoryName(state)!);
        using var saves = new RommSaveSync(library, id => id == "ana" ? Token : null)
        {
            ServerState = () => RommState.Unknown,
            SyncFile = states ? (_, _) => Task.FromResult<int?>(1) : null,
        };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), library)
        {
            DataDir = Path.Combine(folder, "data"), ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder, SaveSync = saves,
        };

        // Newer: the server's state changes before each launch (two versions in turn), so each launch brings it; a state
        // deleted here instead would be brought only once, as a sync never brings back what one side deleted.
        StatesGame[] versions = [game, new(game.Name, game.System, game.Rom, game.Saves, game.Core, game.StatePath, game.Bank, game.ServerName, game.Other)];
        var launch = 0;
        await TimeLaunchesAsync(label, launcher, (await library.GetGameAsync(key, default))!, () =>
        {
            if (newer)
            {
                server.States = versions[launch++ % 2];
            }
            else if (!File.Exists(state))
            {
                File.WriteAllBytes(state, game.State);
            }
        });
        server.States = null;
    }

    /// <summary>The game's launch <see cref="Runs"/> times, <paramref name="reset"/> before each, then the median of its time to the emulator.</summary>
    private static async Task TimeLaunchesAsync(string label, LaunchService launcher, GameDetails game, Action reset)
    {
        var prepared = new List<double>();
        launcher.Running += (_, e) => prepared.Add(e.Prepared.TotalMilliseconds);
        for (var run = 0; run < Runs; run++)
        {
            reset();
            var outcome = await launcher.LaunchAsync(game, null, default);
            if (outcome.Status != LaunchStatus.Exited)
            {
                Console.WriteLine($"  {label}: the launch failed: {outcome.Reason}");
                return;
            }

            if (launcher.LastPush is { } push)
            {
                await push;
            }
        }

        prepared.Sort();
        Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"  {label}: {prepared[prepared.Count / 2]:F0} (min {prepared[0]:F0}, max {prepared[^1]:F0})"));
    }

    private static async Task MeasurePcAsync(string label, string work, string fakeEmulator, FakeRomm server, Uri romm, bool sync, RommState state = RommState.Unknown)
    {
        var folder = Path.Combine(work, "launch-pull", label.Replace(' ', '-').Replace(',', '-').Replace('(', '-').Replace(')', '-'));
        Directory.CreateDirectory(Path.Combine(folder, "ROMs", "windows"));
        await File.WriteAllTextAsync(Path.Combine(folder, "ROMs", "windows", "Game.bat"), $"@\"{fakeEmulator}\" --fake-sleep=0\r\n");
        var config = Config(folder, fakeEmulator, romm);
        using var library = await LibraryService.OpenAsync(config, Path.Combine(folder, "data"), null, default);
        await library.RescanAsync("windows", null, default);
        var key = new GameKey("windows", "game.bat");
        await library.SetRommLinkAsync(key, romm, 1, default);
        await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", romm.AbsoluteUri, 1, "ana", 1, "device-1"), Token), default);

        var home = Path.Combine(folder, "home");
        var roots = new Launcher.Core.Launching.Saves.SaveRoots(home, Path.Combine(home, "AppData", "Roaming"), Path.Combine(home, "AppData", "Local"),
            Path.Combine(home, "Documents"), string.Empty, string.Empty, string.Empty, Path.Combine(home, ".local", "share"), Path.Combine(home, ".config"), "ana");
        var live = Path.Combine(roots.AppData, "Game", "Saves");
        Directory.CreateDirectory(live);
        await File.WriteAllBytesAsync(Path.Combine(live, "slot1.sav"), Save);
        var pcSaves = new Launcher.Core.Launching.Saves.PcSaves(library, new Launcher.Core.Launching.Saves.SaveLocations(null, null, roots));
        await pcSaves.SetSettingsAsync(key, new Launcher.Core.Launching.Saves.GameSaveSettings(
            [Launcher.Core.Launching.Saves.SavePaths.Placeholderise(live, folder: true, roots)], null, false), default);

        using var saves = new RommSaveSync(library, id => id == "ana" ? Token : null) { ServerState = () => state, PcSaves = pcSaves };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), library)
        {
            DataDir = Path.Combine(folder, "data"), ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder, SaveSync = sync ? saves : null,
            PcSaves = pcSaves,
        };
        // A newer zip: the server's moves on before each launch, so each launch brings one (the copy taken back to none
        // instead would bring it once, as a sync never brings back what one side deleted). Else the copy goes back to none.
        var copy = Path.Combine(folder, "data", "saves", "ana", "windows", "Game");
        await TimeLaunchesAsync(label, launcher, (await library.GetGameAsync(key, default))!, () =>
        {
            if (server.Mode == FakeRomm.Answer.NewerPcZip)
            {
                server.Version++;
            }
            else if (Directory.Exists(copy))
            {
                Directory.Delete(copy, recursive: true);
            }
        });
    }

    /// <summary>
    /// A PCSX2 state, a zip as PCSX2 writes one: its memory zstd-compressed at PCSX2's default level (3), its screenshot
    /// stored. .NET's zip writer has no zstd, so the zip is written here (its CRCs left zero: the launcher doesn't read them).
    /// </summary>
    private static byte[] Pcsx2State(int seed)
    {
        var memory = new byte[32 * 1024 * 1024];
        new Random(seed).NextBytes(memory.AsSpan(0, memory.Length / 4));
        using var compressor = new ZstdSharp.Compressor(3);
        (string Name, byte[] Data, ushort Method, int Size)[] entries =
        [
            ("eeMemory.bin", compressor.Wrap(memory).ToArray(), 93, memory.Length),
            ("Screenshot.png", [.. Enumerable.Repeat((byte)0x7F, 300 * 1024)], 0, 300 * 1024),
        ];
        using var zip = new MemoryStream();
        using var directory = new MemoryStream();
        foreach (var (name, data, method, size) in entries)
        {
            var offset = (uint)zip.Position;
            zip.Write(ZipHeader(local: true, name, method, data.Length, size, 0));
            zip.Write(data);
            directory.Write(ZipHeader(local: false, name, method, data.Length, size, offset));
        }

        var end = new byte[22];
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(end, 0x06054B50);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt16LittleEndian(end.AsSpan(8), (ushort)entries.Length);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt16LittleEndian(end.AsSpan(10), (ushort)entries.Length);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(end.AsSpan(12), (uint)directory.Length);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(end.AsSpan(16), (uint)zip.Position);
        directory.WriteTo(zip);
        zip.Write(end);
        return zip.ToArray();
    }

    /// <summary>A zip's local or central header for an entry, its name after it.</summary>
    private static byte[] ZipHeader(bool local, string name, ushort method, int packed, int size, uint offset)
    {
        var nameBytes = Encoding.UTF8.GetBytes(name);
        var header = new byte[(local ? 30 : 46) + nameBytes.Length];
        var at = local ? 0 : 2;
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(header, local ? 0x04034B50u : 0x02014B50u);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(at + 8), method);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(at + 18), (uint)packed);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(at + 22), (uint)size);
        System.Buffers.Binary.BinaryPrimitives.WriteUInt16LittleEndian(header.AsSpan(at + 26), (ushort)nameBytes.Length);
        if (!local)
        {
            System.Buffers.Binary.BinaryPrimitives.WriteUInt32LittleEndian(header.AsSpan(42), offset);
        }

        nameBytes.CopyTo(header.AsSpan(header.Length - nameBytes.Length));
        return header;
    }

    private static byte[] ZipOf(string name, byte[] content)
    {
        using var bytes = new MemoryStream();
        using (var zip = new System.IO.Compression.ZipArchive(bytes, System.IO.Compression.ZipArchiveMode.Create, leaveOpen: true))
        {
            using var entry = zip.CreateEntry(name).Open();
            entry.Write(content);
        }

        return bytes.ToArray();
    }

    private static async Task MeasureAsync(
        string label, string work, string fakeEmulator, Uri romm, bool linked, bool sync, FakeRomm server, RommState state = RommState.Unknown)
    {
        var folder = Path.Combine(work, "launch-pull", label.Replace(' ', '-').Replace(',', '-').Replace('(', '-').Replace(')', '-'));
        Directory.CreateDirectory(Path.Combine(folder, "ROMs", "snes"));
        await File.WriteAllTextAsync(Path.Combine(folder, "ROMs", "snes", "Game (World).sfc"), "rom");
        var config = Config(folder, fakeEmulator, romm);
        using var library = await LibraryService.OpenAsync(config, Path.Combine(folder, "data"), null, default);
        await library.RescanAsync("snes", null, default);
        var key = new GameKey("snes", "game (world).sfc");
        await library.SetRommLinkAsync(key, romm, 1, default);
        if (linked)
        {
            await new RommAccounts(library, _ => null).SaveAsync(new RommLinkResult(new RommAccount("ana", romm.AbsoluteUri, 1, "ana", 1, "device-1"), Token), default);
        }

        using var saves = new RommSaveSync(library, id => linked && id == "ana" ? Token : null) { ServerState = () => state };
        var launcher = new LaunchService(config, PlatformServices.CreateProcessRunner(), library)
        {
            DataDir = Path.Combine(folder, "data"), ApplicationData = Path.Combine(folder, "roaming"), HomeDir = folder, SaveSync = sync ? saves : null,
        };
        // A newer save: the server's moves on before each launch, so each launch brings one (the save deleted instead
        // would bring it once, as a sync never brings back what one side deleted). Else the save goes back to none.
        var save = Path.Combine(folder, "data", "saves", "ana", "snes", "Game (World).srm");
        await TimeLaunchesAsync(label, launcher, (await library.GetGameAsync(key, default))!, () =>
        {
            if (server.Mode == FakeRomm.Answer.NewerSave)
            {
                server.Version++;
            }
            else if (File.Exists(save))
            {
                File.Delete(save);
            }
        });
    }

    private static AppConfig Config(string folder, string fakeEmulator, Uri romm) => Config(folder, romm, "[systems.snes]\nemulator = \"fake\"\n", $"""
        [emulators.fake]
        name = "Fake Emu"
        executable = '{fakeEmulator}'
        args = ["--fake-sleep=0", "{"{rom}"}"]
        saves = "retroarch"
        """);

    private static AppConfig Config(string folder, Uri romm, string systems, string emulators)
    {
        var result = new ConfigLoader().Load(new ConfigSources
        {
            HomeDir = folder,
            ConfigDir = Path.Combine(folder, "config"),
            Settings = new ConfigFile("settings.toml", $"""
                [paths]
                rom_root = '{Path.Combine(folder, "ROMs")}'

                [romm]
                url = '{romm}'

                [profiles]
                current = "ana"

                [profiles.ana]
                name = "Ana"
                role = "admin"
                """),
            Systems = new ConfigFile("systems.toml", systems),
            Emulators = new ConfigFile("emulators.toml", emulators),
            FileExists = null,
        });
        return result.Config;
    }

    /// <summary>RomM's save-sync routes on this machine, answering as RomM 5.5.2 did (docs/romm-api.md, "Save sync").</summary>
    private sealed class FakeRomm : IDisposable
    {
        private readonly HttpListener _listener = new();
        private readonly CancellationTokenSource _stop = new();

        public FakeRomm()
        {
            Address = new Uri($"http://localhost:{FreePort()}/");
            _listener.Prefixes.Add(Address.AbsoluteUri);
            _listener.Start();
            _ = Task.Run(ServeAsync);
        }

        public enum Answer
        {
            /// <summary>The server has no save of the game: the negotiation alone.</summary>
            UpToDate,

            /// <summary>The server has a save the device lacks: the negotiation, then its download.</summary>
            NewerSave,

            /// <summary>The server has a PC game's zip the device lacks: the negotiation, then its download.</summary>
            NewerPcZip,

            /// <summary>The server has a GameCube or Wii game's zip (R7), or a 3DS game's (R8), the device lacks: the negotiation, then its download.</summary>
            NewerZip,
        }

        public Uri Address { get; }

        public Answer Mode { get; set; }

        public TimeSpan Delay { get; set; }

        /// <summary>Which of the two versions of the newer save or PC zip the server has: moved on before each launch.</summary>
        public int Version { get; set; }

        /// <summary>The game whose state the channel's bank holds (R4, R5); null for no channel.</summary>
        public StatesGame? States { get; set; }

        /// <summary>The game whose zip <see cref="Answer.NewerZip"/> brings (R7, R8).</summary>
        public ZipGame? Zip { get; set; }

        public static int FreePort()
        {
            var probe = new System.Net.Sockets.TcpListener(IPAddress.Loopback, 0);
            probe.Start();
            var port = ((IPEndPoint)probe.LocalEndpoint).Port;
            probe.Stop();
            return port;
        }

        public void Dispose()
        {
            _stop.Cancel();
            _listener.Close();
        }

        private async Task ServeAsync()
        {
            while (!_stop.IsCancellationRequested)
            {
                HttpListenerContext context;
                try
                {
                    context = await _listener.GetContextAsync();
                }
                catch (Exception e) when (e is HttpListenerException or ObjectDisposedException)
                {
                    return;
                }

                _ = Task.Run(() => RespondAsync(context));
            }
        }

        private async Task RespondAsync(HttpListenerContext context)
        {
            try
            {
                if (Delay > TimeSpan.Zero)
                {
                    await Task.Delay(Delay, _stop.Token);
                }

                var path = context.Request.Url!.AbsolutePath;
                var (status, type, body) = path switch
                {
                    "/api/sync/negotiate" => (200, "application/json", Encoding.UTF8.GetBytes(Negotiation())),
                    "/api/saves" => (200, "application/json", "[]"u8.ToArray()),
                    "/api/saves/9/content" => (200, "application/octet-stream", Mode switch
                    {
                        Answer.NewerPcZip => PcZips[Version % 2],
                        Answer.NewerZip => Zip!.Versions[Version % 2],
                        _ => Saves[Version % 2],
                    }),
                    "/api/devices" => (200, "application/json", Encoding.UTF8.GetBytes("""{"device_id": "device-1", "name": "x"}""")),
                    _ when path.StartsWith("/api/sync/sessions/", StringComparison.Ordinal) => (200, "application/json", Encoding.UTF8.GetBytes("""{"session": {"id": 1}}""")),
                    "/api/play-sessions" => (200, "application/json", Encoding.UTF8.GetBytes("""{"created_count": 0, "skipped_count": 0}""")),
                    "/api/channels" => (200, "application/json", Encoding.UTF8.GetBytes(Channels())),
                    "/api/states/5/content" => (200, "application/octet-stream", States?.State ?? []),
                    _ => (404, "application/json", Encoding.UTF8.GetBytes("""{"detail": "not found"}""")),
                };
                context.Response.StatusCode = status;
                context.Response.ContentType = type;
                await context.Response.OutputStream.WriteAsync(body);
                context.Response.Close();
            }
            catch (Exception e) when (e is HttpListenerException or OperationCanceledException or ObjectDisposedException)
            {
                // The client gave up (a slow answer past its limit), or the bench is over.
            }
        }

        /// <summary>The game's default channel, its bank holding the state in slot 0 (docs/romm-api.md, "Savestates"); none without one.</summary>
        private string Channels()
        {
            if (States is not { } game)
            {
                return "[]";
            }

            var state = new System.Text.Json.Nodes.JsonObject
            {
                ["id"] = 5, ["file_name"] = game.ServerName, ["file_size_bytes"] = game.State.Length,
                ["content_hash"] = game.Md5,
            };
            var bank = new System.Text.Json.Nodes.JsonObject { [game.Bank] = new System.Text.Json.Nodes.JsonObject { ["0"] = state } };
            var channel = new System.Text.Json.Nodes.JsonObject
            {
                ["id"] = "channel-1", ["label"] = "default", ["is_own"] = true, ["current_snapshot_id"] = 7,
                ["current"] = new System.Text.Json.Nodes.JsonObject { ["id"] = 7, ["states"] = bank },
            };
            return new System.Text.Json.Nodes.JsonArray(channel).ToJsonString();
        }

        private string Negotiation() => Mode switch
        {
            Answer.UpToDate => """{"session_id": 1, "operations": []}""",
            Answer.NewerPcZip => $$"""{"session_id": 1, "operations": [{"action": "download", "rom_id": 1, "save_id": 9, "file_name": "Game [2026-12-13_22-08-14-872].zip", "slot": "autosave", "emulator": "pc", "reason": "x", "server_content_hash": "{{PcZipHashes[Version % 2]}}"}]}""",
            Answer.NewerZip => $$"""{"session_id": 1, "operations": [{"action": "download", "rom_id": 1, "save_id": 9, "file_name": "{{Zip!.ServerName}}", "slot": "autosave", "emulator": "{{Zip.Emulator}}", "reason": "x", "server_content_hash": "{{Zip.Hashes[Version % 2]}}"}]}""",
            _ => $$"""{"session_id": 1, "operations": [{"action": "download", "rom_id": 1, "save_id": 9, "file_name": "Game (World) [2026-12-13_22-08-14-872].srm", "slot": "autosave", "emulator": "retroarch", "reason": "x", "server_content_hash": "{{SaveMd5s[Version % 2]}}"}]}""",
        };
    }
}
