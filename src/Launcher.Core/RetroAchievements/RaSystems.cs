namespace Launcher.Core.RetroAchievements;

/// <summary>How RetroAchievements identifies a system's games (rcheevos' <c>rc_hash</c>).</summary>
internal enum RaHashKind
{
    /// <summary>A disc system the launcher doesn't hash yet, so its games match by title.</summary>
    None,

    /// <summary>The MD5 of the ROM as it is.</summary>
    WholeFile,

    /// <summary>The MD5 of the ROM without the header its dump may have.</summary>
    Atari7800,
    Lynx,
    Nes,
    PcEngine,
    Scv,
    Snes,

    /// <summary>The MD5 of the ROM in big-endian order, whichever it's stored in.</summary>
    N64,

    /// <summary>A DS ROM's header, its two programs and its icon.</summary>
    Nds,

    /// <summary>The MD5 of the hex file's lines.</summary>
    Arduboy,

    /// <summary>The MD5 of the ROM set's name.</summary>
    Arcade,

    /// <summary>A disc's, from the files or sectors <see cref="RaDiscHasher"/> reads in it.</summary>
    Psx,
    Ps2,
    Psp,
    SegaDisc,
    Dreamcast,
    PcEngineCd,
    PcFx,
    ThreeDo,
    NeoGeoCd,
}

/// <param name="ConsoleId">RetroAchievements' id of the console (rcheevos' <c>rc_consoles.h</c>).</param>
/// <param name="Playlists">A playlist (<c>.m3u</c>) is its first disk's game.</param>
internal sealed record RaSystem(int ConsoleId, RaHashKind Hash, bool Playlists = false);

/// <summary>The built-in systems RetroAchievements has a console for (A5 "RetroAchievements").</summary>
internal static class RaSystems
{
    private static readonly Dictionary<string, RaSystem> ById = new(StringComparer.Ordinal)
    {
        ["megadrive"] = new(1, RaHashKind.WholeFile, Playlists: true),
        ["n64"] = new(2, RaHashKind.N64),
        ["n64dd"] = new(2, RaHashKind.N64),
        ["snes"] = new(3, RaHashKind.Snes),
        ["satellaview"] = new(3, RaHashKind.Snes),
        ["sufami"] = new(3, RaHashKind.Snes),
        ["gb"] = new(4, RaHashKind.WholeFile),
        ["sgb"] = new(4, RaHashKind.WholeFile),
        ["gba"] = new(5, RaHashKind.WholeFile),
        ["gbc"] = new(6, RaHashKind.WholeFile),
        ["nes"] = new(7, RaHashKind.Nes),
        ["pcengine"] = new(8, RaHashKind.PcEngine),
        ["supergrafx"] = new(8, RaHashKind.PcEngine),
        ["megacd"] = new(9, RaHashKind.SegaDisc, Playlists: true),
        ["segacd"] = new(9, RaHashKind.SegaDisc, Playlists: true),
        ["sega32x"] = new(10, RaHashKind.WholeFile),
        ["mastersystem"] = new(11, RaHashKind.WholeFile),
        ["psx"] = new(12, RaHashKind.Psx, Playlists: true),
        ["atarilynx"] = new(13, RaHashKind.Lynx),
        ["ngp"] = new(14, RaHashKind.WholeFile),
        ["ngpc"] = new(14, RaHashKind.WholeFile),
        ["gamegear"] = new(15, RaHashKind.WholeFile),
        ["gc"] = new(16, RaHashKind.None),
        ["atarijaguar"] = new(17, RaHashKind.WholeFile),
        ["nds"] = new(18, RaHashKind.Nds),
        ["wii"] = new(19, RaHashKind.None),
        ["ps2"] = new(21, RaHashKind.Ps2, Playlists: true),
        ["odyssey2"] = new(23, RaHashKind.WholeFile),
        ["pokemini"] = new(24, RaHashKind.WholeFile),
        ["atari2600"] = new(25, RaHashKind.WholeFile),
        ["arcade"] = new(27, RaHashKind.Arcade),
        ["mame"] = new(27, RaHashKind.Arcade),
        ["fbneo"] = new(27, RaHashKind.Arcade),
        ["neogeo"] = new(27, RaHashKind.Arcade),
        ["cps"] = new(27, RaHashKind.Arcade),
        ["cps1"] = new(27, RaHashKind.Arcade),
        ["cps2"] = new(27, RaHashKind.Arcade),
        ["cps3"] = new(27, RaHashKind.Arcade),
        ["naomi"] = new(27, RaHashKind.Arcade),
        ["naomi2"] = new(27, RaHashKind.Arcade),
        ["naomigd"] = new(27, RaHashKind.Arcade),
        ["atomiswave"] = new(27, RaHashKind.Arcade),
        ["stv"] = new(27, RaHashKind.Arcade),
        ["virtualboy"] = new(28, RaHashKind.WholeFile),
        ["msx"] = new(29, RaHashKind.WholeFile, Playlists: true),
        ["msx1"] = new(29, RaHashKind.WholeFile, Playlists: true),
        ["msx2"] = new(29, RaHashKind.WholeFile, Playlists: true),
        ["msxturbor"] = new(29, RaHashKind.WholeFile, Playlists: true),
        ["c64"] = new(30, RaHashKind.WholeFile, Playlists: true),
        ["oric"] = new(32, RaHashKind.WholeFile),
        ["sg-1000"] = new(33, RaHashKind.WholeFile),
        ["amstradcpc"] = new(37, RaHashKind.WholeFile, Playlists: true),
        ["gx4000"] = new(37, RaHashKind.WholeFile, Playlists: true),
        ["apple2"] = new(38, RaHashKind.WholeFile, Playlists: true),
        ["saturn"] = new(39, RaHashKind.SegaDisc, Playlists: true),
        ["dreamcast"] = new(40, RaHashKind.Dreamcast, Playlists: true),
        ["psp"] = new(41, RaHashKind.Psp),
        ["3do"] = new(43, RaHashKind.ThreeDo, Playlists: true),
        ["colecovision"] = new(44, RaHashKind.WholeFile),
        ["intellivision"] = new(45, RaHashKind.WholeFile),
        ["vectrex"] = new(46, RaHashKind.WholeFile),
        ["pc88"] = new(47, RaHashKind.WholeFile, Playlists: true),
        ["pcfx"] = new(49, RaHashKind.PcFx, Playlists: true),
        ["atari7800"] = new(51, RaHashKind.Atari7800),
        ["wonderswan"] = new(53, RaHashKind.WholeFile),
        ["wonderswancolor"] = new(53, RaHashKind.WholeFile),
        ["scv"] = new(55, RaHashKind.Scv),
        ["neogeocd"] = new(56, RaHashKind.NeoGeoCd),
        ["channelf"] = new(57, RaHashKind.WholeFile),
        ["zxspectrum"] = new(59, RaHashKind.WholeFile),
        ["supervision"] = new(63, RaHashKind.WholeFile),
        ["tic80"] = new(65, RaHashKind.WholeFile),
        ["megaduck"] = new(69, RaHashKind.WholeFile),
        ["arduboy"] = new(71, RaHashKind.Arduboy),
        ["wasm4"] = new(72, RaHashKind.WholeFile),
        ["arcadia"] = new(73, RaHashKind.WholeFile),
        ["pcenginecd"] = new(76, RaHashKind.PcEngineCd, Playlists: true),
        ["atarijaguarcd"] = new(77, RaHashKind.None),
        ["uzebox"] = new(80, RaHashKind.WholeFile),
        ["fds"] = new(81, RaHashKind.Nes),
    };

    /// <summary>The systems above, for the test that each is a built-in one.</summary>
    public static IEnumerable<string> Ids => ById.Keys;

    /// <summary>The console of <paramref name="systemId"/>'s games; null for a system RetroAchievements hasn't.</summary>
    public static RaSystem? Find(string systemId) => ById.GetValueOrDefault(systemId);
}
