using Launcher.Core.Launching.Saves;

namespace Launcher.Core.Launching;

/// <summary>A preset the picker offers by name.</summary>
/// <param name="Value">What's stored for it: its path in RetroArch's shader folder, with <c>/</c>.</param>
public sealed record ShaderPreset(string Name, string Description, string Value);

/// <summary>Where a RetroArch keeps its shaders, and the presets its video driver takes.</summary>
/// <param name="Folder">Its shader folder (<c>video_shader_dir</c>), absolute; it may not exist.</param>
/// <param name="Driver">Its <c>video_driver</c>.</param>
/// <param name="Extension"><c>.slangp</c> or <c>.glslp</c>; null for a driver that takes neither.</param>
public sealed record ShaderSource(string Folder, string Driver, string? Extension);

/// <summary>What a launch adds for its shader (<see cref="RetroArchShaders.Prepare"/>).</summary>
/// <param name="Preset">The preset, absolute; empty turns RetroArch's own presets off.</param>
/// <param name="AppendFile">The config RetroArch appends, which turns shaders on; null when there's no preset.</param>
/// <param name="Guard">The key of RetroArch's config the launch changes, to be put back after the game.</param>
public sealed record ShaderSetup(string Preset, string? AppendFile, ConfigGuard? Guard)
{
    private const string AppendArgument = "--appendconfig=";

    /// <summary>
    /// <paramref name="arguments"/> with the shader's before them. RetroArch reads only its last <c>--appendconfig</c>,
    /// which can name several files with <c>|</c> between them, so the shader's file joins one that's there (the saves').
    /// </summary>
    public IReadOnlyList<string> AddTo(IReadOnlyList<string> arguments)
    {
        ArgumentNullException.ThrowIfNull(arguments);
        List<string> result = [$"--set-shader={Preset}", .. arguments];
        if (AppendFile is null)
        {
            return result;
        }

        var appended = result.FindLastIndex(a => a.StartsWith(AppendArgument, StringComparison.Ordinal));
        if (appended < 0)
        {
            result.Insert(0, AppendArgument + AppendFile);
        }
        else
        {
            result[appended] += "|" + AppendFile;
        }

        return result;
    }

    /// <summary>Puts RetroArch's own setting back. Returns why it couldn't be, for the user, or null.</summary>
    public string? Restore()
    {
        try
        {
            Guard?.Restore();
            return null;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return $"{Guard!.File}'s shader setting couldn't be put back as it was ({e.Message})";
        }
    }
}

/// <summary>
/// The shader RetroArch uses for a system or a game (docs/ARCHITECTURE.md A5, "RetroArch shaders"): the ones the user's
/// own RetroArch has, and the launch's options for the one chosen. None ship with the launcher. Reads files: never on
/// the main thread, but for <see cref="NameOf"/> and <see cref="Normalise"/>.
/// </summary>
public static class RetroArchShaders
{
    /// <summary>The choice of no shader at all, whatever RetroArch has saved.</summary>
    public const string None = "none";

    /// <summary>A game's choice of RetroArch's own settings, whatever its system uses. A system's is no choice.</summary>
    public const string Own = "retroarch";

    /// <summary>The file the launcher writes for <c>--appendconfig</c>, in <c>DataDir/profiles/</c>.</summary>
    public const string AppendFile = "retroarch-shader.cfg";

    private const string EnableKey = "video_shader_enable";
    private const string Slang = ".slangp";
    private const string Glsl = ".glslp";

    /// <summary>The drivers that take Slang presets: each one's flags in RetroArch's <c>gfx/drivers</c>.</summary>
    private static readonly string[] SlangDrivers = ["glcore", "vulkan", "d3d10", "d3d11", "d3d12", "metal"];

    /// <summary>The presets offered by name, by their path in each format's folder without its extension; null: that format has none.</summary>
    private static readonly (string Name, string Description, string? Slang, string? Glsl)[] Known =
    [
        ("CRT Geom", "A curved TV with scanlines", "crt/crt-geom", "crt/crt-geom"),
        ("CRT Easymode", "A flat, sharp TV with scanlines", "crt/crt-easymode", "crt/crt-easymode"),
        ("CRT Lottes", "A bright arcade monitor", "crt/crt-lottes", "crt/crt-lottes"),
        ("CRT Royale", "A detailed TV; needs a fast graphics card", "crt/crt-royale", "crt/crt-royale"),
        ("CRT Guest Advanced", "A detailed TV with glow; needs a fast graphics card", "crt/crt-guest-advanced", null),
        ("zfast CRT", "Light scanlines for slower computers", "crt/zfast-crt", "crt/zfast-crt"),
        ("Scanlines", "Scanlines only", "scanlines/scanline", "scanlines/scanline"),
        ("NTSC", "The colour bleed of a composite cable", "ntsc/ntsc-adaptive", "ntsc/ntsc-adaptive"),
        ("LCD Grid", "A handheld's screen", "handheld/lcd-grid-v2", "handheld/lcd-grid-v2"),
        ("Game Boy", "The Game Boy's green screen", "handheld/gameboy", "handheld/gameboy"),
        ("Game Boy Advance", "The Game Boy Advance's screen", "handheld/gameboy-advance-dot-matrix", null),
        ("Sharp Bilinear", "Clean, even pixels", "pixel-art-scaling/sharp-bilinear", "interpolation/sharp-bilinear"),
        ("ScaleFX", "Smoothed pixel art", "edge-smoothing/scalefx/scalefx", "scalefx/scalefx"),
        ("xBR", "Rounded pixel art", "edge-smoothing/xbr/xbr-lv2", "xbr/xbr-lv2"),
    ];

    /// <summary>Whether <paramref name="saves"/>, an emulator's <c>saves</c> kind, is RetroArch's: every built-in RetroArch profile's is, and no other's.</summary>
    public static bool Supports(string? saves) => saves == ProfileSaves.RetroArch;

    /// <summary>Where the RetroArch of <paramref name="context"/> has its shaders. Its <see cref="SaveContext.Folder"/> isn't used.</summary>
    public static ShaderSource Find(SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        var keys = ExistingSaves.ReadKeys(ProfileSaves.RetroArchConfig(context), '=');

        // RetroArch's defaults for a config without the key: Direct3D 11 on Windows, OpenGL on a Linux desktop.
        var driver = keys.GetValueOrDefault("video_driver") is { Length: > 0 } set ? set : OperatingSystem.IsWindows() ? "d3d11" : "gl";
        var extension = SlangDrivers.Contains(driver) ? Slang : driver == "gl" ? Glsl : null;
        return new ShaderSource(Path.GetFullPath(ProfileSaves.RetroArchFolder(context, "video_shader_dir", "shaders")), driver, extension);
    }

    /// <summary>The folder of <paramref name="source"/>'s format, where browsing starts; the shader folder without one.</summary>
    public static string BrowseFolder(ShaderSource source)
    {
        ArgumentNullException.ThrowIfNull(source);
        var folder = Path.Combine(source.Folder, FormatFolder(source.Extension));
        return Directory.Exists(folder) ? folder : source.Folder;
    }

    /// <summary>The presets offered by name that <paramref name="source"/> has.</summary>
    public static IReadOnlyList<ShaderPreset> Recommended(ShaderSource source)
    {
        ArgumentNullException.ThrowIfNull(source);
        var presets = new List<ShaderPreset>();
        foreach (var known in Known)
        {
            if (ValueOf(known.Slang, known.Glsl, source.Extension) is { } value && File.Exists(PathOf(source, value)))
            {
                presets.Add(new ShaderPreset(known.Name, known.Description, value));
            }
        }

        return presets;
    }

    /// <summary>A choice's name, for the user: its own when it's one offered by name, else its file's.</summary>
    public static string NameOf(string? value)
    {
        switch (value)
        {
            case null or Own:
                return "RetroArch's own settings";
            case None:
                return "No shader";
        }

        foreach (var known in Known)
        {
            if (value == ValueOf(known.Slang, known.Glsl, Path.GetExtension(value)))
            {
                return known.Name;
            }
        }

        return Path.GetFileNameWithoutExtension(value);
    }

    /// <summary>A chosen preset file as it's stored, or null when it isn't in <paramref name="source"/>'s folder.</summary>
    public static string? ToValue(ShaderSource source, string file)
    {
        ArgumentNullException.ThrowIfNull(source);
        ArgumentNullException.ThrowIfNull(file);
        return Normalise(Path.GetRelativePath(source.Folder, file));
    }

    /// <summary>
    /// A stored choice, checked: <see cref="None"/>, or a preset's path in the shader folder, with <c>/</c>. Null when
    /// it's anything else: an absolute path, one that leaves the folder, or a file that isn't a preset.
    /// </summary>
    public static string? Normalise(string value)
    {
        ArgumentNullException.ThrowIfNull(value);
        if (value == None)
        {
            return value;
        }

        var path = value.Replace('\\', '/');
        var isPreset = path.EndsWith(Slang, StringComparison.OrdinalIgnoreCase) || path.EndsWith(Glsl, StringComparison.OrdinalIgnoreCase);
        return !isPreset || path.StartsWith('/') || path.Contains(':', StringComparison.Ordinal) || path.Split('/').Contains("..") ? null : path;
    }

    /// <summary>
    /// What a launch with <paramref name="value"/> adds, or why it goes without its shader; neither for RetroArch's own
    /// settings. RetroArch ignores <c>--set-shader</c> while its <c>video_shader_enable</c> is off, so a preset turns
    /// that on through an appended config; RetroArch may save it on exit, so its own is guarded.
    /// </summary>
    /// <exception cref="IOException">The appended config couldn't be written, or RetroArch's read.</exception>
    public static (ShaderSetup? Setup, string? Problem) Prepare(string? value, SaveContext context)
    {
        ArgumentNullException.ThrowIfNull(context);
        if (value is null or Own)
        {
            return (null, null);
        }

        if (Normalise(value) is not { } preset)
        {
            return (null, $"'{value}' isn't a shader preset in RetroArch's shader folder, so the game starts without it");
        }

        if (preset == None)
        {
            return (new ShaderSetup(string.Empty, null, null), null);
        }

        var source = Find(context);
        var file = PathOf(source, preset);
        if (!File.Exists(file))
        {
            return (null, $"The shader '{file}' doesn't exist, so the game starts without it");
        }

        if (!Path.GetExtension(preset).Equals(source.Extension, StringComparison.OrdinalIgnoreCase))
        {
            return (null, $"RetroArch's video driver ({source.Driver}) can't use the shader '{preset}', so the game starts without it");
        }

        var guard = ConfigGuard.Record(ProfileSaves.RetroArchConfig(context), [EnableKey]);
        var folder = Path.Combine(context.DataDir, "profiles");
        Directory.CreateDirectory(folder);
        var append = Path.Combine(folder, AppendFile);
        File.WriteAllText(append, $"{EnableKey} = \"true\"\n");
        return (new ShaderSetup(file, append, guard), null);
    }

    private static string PathOf(ShaderSource source, string value) => Path.GetFullPath(Path.Combine(source.Folder, value));

    private static string FormatFolder(string? extension) => extension == Glsl ? "shaders_glsl" : "shaders_slang";

    /// <summary>What's stored for a preset offered by name, in the format of <paramref name="extension"/>; null when that format has none.</summary>
    private static string? ValueOf(string? slang, string? glsl, string? extension) =>
        (extension switch { Slang => slang, Glsl => glsl, _ => null }) is { } path ? $"{FormatFolder(extension)}/{path}{extension}" : null;
}
