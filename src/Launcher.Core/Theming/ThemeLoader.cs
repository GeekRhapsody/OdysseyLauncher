using System.Globalization;
using Launcher.Core.Config;
using Launcher.Core.Media;
using Launcher.Core.Models;
using Launcher.Core.Scraping;

namespace Launcher.Core.Theming;

/// <summary>The files a theme's manifest names, by their paths relative to the theme's folder.</summary>
public interface IThemeFiles
{
    bool Exists(string relativePath);

    /// <summary>
    /// The <c>.glb</c>'s material names, or null when this theme's models aren't inspected before loading (a built-in
    /// theme's, which Core's tests check instead). A read failure gives null with <paramref name="error"/> set.
    /// </summary>
    IReadOnlyList<string>? MaterialsOf(string relativePath, out string? error);

    /// <summary>The names of the files directly in a folder of the theme (<c>logos</c>); empty if it has none.</summary>
    IReadOnlyList<string> FilesIn(string relativeFolder);

    /// <summary>A file's size in bytes (a menu font's, checked against its budget); -1 when it can't be read.</summary>
    long SizeOf(string relativePath);
}

/// <summary>A theme folder on disk. Does file I/O: never on the main thread.</summary>
/// <param name="inspect">
/// Whether its models' materials are read when the manifest loads: false for a built-in theme, whose models Core's
/// tests check instead.
/// </param>
public sealed class FolderThemeFiles(string folder, bool inspect = true) : IThemeFiles
{
    public string Folder { get; } = folder;

    public bool Exists(string relativePath) => File.Exists(PathOf(relativePath));

    public IReadOnlyList<string>? MaterialsOf(string relativePath, out string? error)
    {
        error = null;
        return inspect && GlbInfo.TryReadMaterials(PathOf(relativePath), out var materials, out error) ? materials : null;
    }

    public IReadOnlyList<string> FilesIn(string relativeFolder)
    {
        var folder = PathOf(relativeFolder);
        if (!Directory.Exists(folder))
        {
            return [];
        }

        try
        {
            return Directory.EnumerateFiles(folder).Select(Path.GetFileName).OfType<string>().Order(StringComparer.Ordinal).ToList();
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            // An unreadable folder has no files.
            return [];
        }
    }

    public long SizeOf(string relativePath)
    {
        try
        {
            var file = new FileInfo(PathOf(relativePath));
            return file.Exists ? file.Length : -1;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException)
        {
            return -1;
        }
    }

    private string PathOf(string relativePath) => Path.Combine(Folder, relativePath.Replace('/', Path.DirectorySeparatorChar));
}

/// <summary>One theme to load: its manifest's text and where its files are.</summary>
/// <param name="Folder">For <see cref="Theme.Folder"/>: an absolute path.</param>
public sealed record ThemeSource(string Id, ConfigFile Manifest, ThemeOrigin Origin, string Folder, IThemeFiles Files);

/// <param name="Theme">Null when the manifest can't be used at all (a syntax error, an unsupported format, or no usable look).</param>
public sealed record ThemeLoadResult(Theme? Theme, IReadOnlyList<Diagnostic> Diagnostics);

/// <summary>
/// Loads and validates a theme manifest (<c>themes/&lt;id&gt;/theme.toml</c>, A6). Like config, it never throws for a
/// user mistake: every problem is a diagnostic naming the file, line, column and key, and a bad entry is left out
/// (a template, a system's model) or falls back (a look block to the base theme's).
/// <para>
/// Every theme builds on the base theme (memory-card, <see cref="ThemeCatalog.BaseId"/>): what it leaves out is the
/// base's. Its look blocks and <c>look_transition_ms</c> default to the base's; <c>game_template</c> may name one of
/// the base's templates; and a <c>[templates.&lt;id&gt;]</c> with a base template's id extends it, each key it leaves
/// out (the model, the shape, a slot's chain or fit, the video and its delay) being the base's.
/// </para>
/// </summary>
public static class ThemeLoader
{
    public const string ManifestFileName = "theme.toml";
    public const string FolderName = "themes";
    public const int SupportedFormat = 1;
    public const int DefaultLookTransitionMs = 300;

    private static readonly string[] RootKeys = ["format", "name", "author", "look_transition_ms", "look", "defaults", "templates", "systems", "ui", "motion"];
    private static readonly string[] LookKeys = ["background", "ambient", "lights"];
    private static readonly string[] BackgroundKeys = ["top_left", "top_right", "bottom_left", "bottom_right", "wallpaper", "fit"];
    private static readonly string[] Corners = ["top_left", "top_right", "bottom_left", "bottom_right"];
    private static readonly string[] WallpaperFits = ["cover", "stretch"];
    private static readonly string[] AmbientKeys = ["colour", "energy"];
    private static readonly string[] LightKeys = ["direction", "colour", "energy"];
    private static readonly string[] DefaultsKeys = ["system_model", "tint_system_model", "game_template", "system_slots"];
    private static readonly string[] TemplateKeys = ["model", "slots", "shape", "fit", "video", "video_delay_ms"];
    private static readonly string[] Shapes = ["model", "media"];
    private static readonly string[] Fits = ["crop", "whole"];
    private static readonly string[] SystemKeys = ["model", "tint", "game_template", "region_templates", "colour", "look", "logo", "slots", "video"];
    private static readonly string[] SourceKeywords = ["generated", "authored"];
    private static readonly string[] UiKeys = ["menu"];
    private static readonly string[] MenuKeys = ["background", "text", "accent", "font"];
    private static readonly string[] MotionKeys = ["focus_sway", "idle_bob"];

    /// <summary>What a card's chain can name: systems have no art but their logo.</summary>
    private static readonly string[] CardSources = [MediaKinds.Logo, "generated", "authored"];

    /// <param name="baseTheme">
    /// The base theme, for whatever the theme leaves out or gets wrong. Null when loading the base theme itself, whose
    /// look must be complete.
    /// </param>
    public static ThemeLoadResult Load(ThemeSource source, Theme? baseTheme)
    {
        ArgumentNullException.ThrowIfNull(source);
        var diagnostics = new List<Diagnostic>();
        var root = source.Origin == ThemeOrigin.BuiltIn
            ? TomlTree.ParseBuiltIn(source.Manifest.Text, source.Manifest.Source, diagnostics)
            : TomlTree.Parse(source.Manifest.Text, source.Manifest.Source, diagnostics);
        if (root is null)
        {
            return new ThemeLoadResult(null, diagnostics);
        }

        var run = new Run(source, baseTheme, new TomlValidator(diagnostics));
        return new ThemeLoadResult(run.Read(root), diagnostics);
    }

    private sealed class Run(ThemeSource source, Theme? baseTheme, TomlValidator v)
    {
        private static readonly Dictionary<string, GameTemplate> NoTemplates = new(StringComparer.Ordinal);

        private IReadOnlyDictionary<string, GameTemplate> BaseTemplates => baseTheme?.Templates ?? NoTemplates;

        public Theme? Read(TomlTableNode root)
        {
            var fallback = baseTheme?.Look;
            v.WarnUnknownKeys(root, string.Empty, RootKeys);
            var errors = v.ErrorCount;
            v.CheckFormat(root, SupportedFormat);
            if (v.ErrorCount > errors)
            {
                return null;
            }

            var name = v.NonEmptyString(root, string.Empty, "name");
            if (name is null && !root.Contains("name"))
            {
                v.Error(root, "name", "a theme needs a name, e.g. name = \"Memory Card\"");
            }

            var author = v.String(root, string.Empty, "author");
            var transition = (int?)v.Integer(root, string.Empty, "look_transition_ms", 0, 5000) ?? baseTheme?.LookTransitionMs ?? DefaultLookTransitionMs;

            var lookTable = v.Table(root, string.Empty, "look");
            if (lookTable is null && fallback is null)
            {
                v.Error(root, "look", "the base theme needs a [look] with a background, an ambient colour and lights");
                return null;
            }

            var look = ReadLook(lookTable, "look", fallback, root);
            if (look is null)
            {
                return null;
            }

            var templates = ReadTemplates(v.Table(root, string.Empty, "templates"));
            var defaults = ReadDefaults(v.Table(root, string.Empty, "defaults"), templates);
            var systems = ReadSystems(v.Table(root, string.Empty, "systems"), templates, look);
            var menu = ReadMenu(v.Table(root, string.Empty, "ui"));
            var motion = ReadMotion(v.Table(root, string.Empty, "motion"));
            return new Theme(source.Id, name ?? source.Id, author, source.Origin, source.Folder, transition, look, defaults, templates, systems, Logos(systems))
            {
                Menu = menu,
                Motion = motion,
            };
        }

        // ---- Motion --------------------------------------------------------------------------------

        /// <summary>
        /// <c>[motion]</c> (A6 Motion): each key the theme sets replaces the base's; a bad one is an error and keeps the
        /// base's.
        /// </summary>
        private ThemeMotion ReadMotion(TomlTableNode? table)
        {
            var inherited = baseTheme?.Motion ?? ThemeMotion.Default;
            if (table is null)
            {
                return inherited;
            }

            const string prefix = "motion";
            v.WarnUnknownKeys(table, prefix, MotionKeys);
            return new ThemeMotion(
                (float?)v.Number(table, prefix, "focus_sway", 0, ThemeMotion.Max) ?? inherited.FocusSway,
                (float?)v.Number(table, prefix, "idle_bob", 0, ThemeMotion.Max) ?? inherited.IdleBob);
        }

        // ---- Menus ---------------------------------------------------------------------------------

        /// <summary>
        /// <c>[ui.menu]</c> (A6 Menus): each key the theme sets replaces the base's, one by one; a bad one is an error and
        /// keeps the base's.
        /// </summary>
        private ThemeMenu ReadMenu(TomlTableNode? ui)
        {
            var inherited = baseTheme?.Menu ?? ThemeMenu.None;
            if (ui is null)
            {
                return inherited;
            }

            v.WarnUnknownKeys(ui, "ui", UiKeys);
            if (v.Table(ui, "ui", "menu") is not { } table)
            {
                return inherited;
            }

            const string prefix = "ui.menu";
            v.WarnUnknownKeys(table, prefix, MenuKeys);
            return new ThemeMenu(
                Colour(table, prefix, "background", required: false) ?? inherited.Background,
                Colour(table, prefix, "text", required: false) ?? inherited.Text,
                Colour(table, prefix, "accent", required: false) ?? inherited.Accent,
                FontPath(table, prefix, "font") is { } font ? FullPath(font) : inherited.Font);
        }

        /// <summary>A TTF, OTF, WOFF or WOFF2 inside the theme's folder that exists and is within its budget.</summary>
        private string? FontPath(TomlTableNode table, string prefix, string key)
        {
            var path = TomlValidator.Join(prefix, key);
            if (!table.TryGet(key, out var node) || v.String(table, prefix, key) is not { } raw)
            {
                return null;
            }

            if (Inside(raw) is not { } relative)
            {
                v.Error(node, path, $"'{raw}' must be a path inside the theme's folder, e.g. \"fonts/menu.ttf\"");
                return null;
            }

            if (!ThemeMenu.FontExtensions.Any(extension => relative.EndsWith(extension, StringComparison.OrdinalIgnoreCase)))
            {
                v.Error(node, path, $"'{raw}' isn't a font ({string.Join(", ", ThemeMenu.FontExtensions)})");
                return null;
            }

            if (!source.Files.Exists(relative))
            {
                v.Error(node, path, $"'{raw}' doesn't exist in the theme's folder");
                return null;
            }

            var size = source.Files.SizeOf(relative);
            if (size > ThemeMenu.MaxFontBytes)
            {
                v.Error(node, path, string.Create(
                    CultureInfo.InvariantCulture,
                    $"'{raw}' is {size / (1024.0 * 1024):0.0} MB; a menu font can be at most {ThemeMenu.MaxFontBytes / (1024 * 1024)} MB (A6 Menus)"));
                return null;
            }

            return relative;
        }

        private string FullPath(string relative) =>
            Path.GetFullPath(Path.Combine(source.Folder, relative.Replace('/', Path.DirectorySeparatorChar)));

        // ---- Looks ---------------------------------------------------------------------------------

        /// <summary>Each block the table has replaces the base's whole (A6); a missing or bad block keeps the base's.</summary>
        private Look? ReadLook(TomlTableNode? table, string prefix, Look? baseLook, TomlNode at)
        {
            if (table is not null)
            {
                v.WarnUnknownKeys(table, prefix, LookKeys);
            }

            LookBackground? background = null;
            if (table is not null && v.Table(table, prefix, "background") is { } backgroundTable)
            {
                background = ReadBackground(backgroundTable, prefix + ".background");
            }

            LookAmbient? ambient = null;
            if (table is not null && v.Table(table, prefix, "ambient") is { } ambientTable)
            {
                ambient = ReadAmbient(ambientTable, prefix + ".ambient");
            }

            IReadOnlyList<LookLight>? lights = null;
            if (table is not null && table.TryGet("lights", out var lightsNode))
            {
                lights = ReadLights(lightsNode, prefix + ".lights");
            }

            background ??= baseLook?.Background;
            ambient ??= baseLook?.Ambient;
            lights ??= baseLook?.Lights;
            if (background is null || ambient is null || lights is null)
            {
                var missing = new List<string>(3);
                if (background is null)
                {
                    missing.Add("background");
                }

                if (ambient is null)
                {
                    missing.Add("ambient");
                }

                if (lights is null)
                {
                    missing.Add("lights");
                }

                v.Error(table ?? at, prefix, $"the look is incomplete: it needs a valid {string.Join(", ", missing)}");
                return null;
            }

            return new Look(background, ambient, lights);
        }

        private LookBackground? ReadBackground(TomlTableNode table, string prefix)
        {
            v.WarnUnknownKeys(table, prefix, BackgroundKeys);
            var corners = new Rgb[4];
            var ok = true;
            for (var i = 0; i < Corners.Length; i++)
            {
                if (Colour(table, prefix, Corners[i], required: true) is { } colour)
                {
                    corners[i] = colour;
                }
                else
                {
                    ok = false;
                }
            }

            // A bad wallpaper is an error at its key and the gradient alone is kept, not the base's block.
            var wallpaper = WallpaperPath(table, prefix, "wallpaper");
            var fit = ReadWallpaperFit(table, prefix, wallpaper is not null);
            return ok ? new LookBackground(corners[0], corners[1], corners[2], corners[3], wallpaper is null ? null : FullPath(wallpaper), fit) : null;
        }

        /// <summary>A background's <c>wallpaper</c>: an image inside the theme's folder that exists and is within its budget.</summary>
        private string? WallpaperPath(TomlTableNode table, string prefix, string key)
        {
            if (ImagePath(table, prefix, key) is not { } relative)
            {
                return null;
            }

            var size = source.Files.SizeOf(relative);
            if (size > LookBackground.MaxWallpaperBytes)
            {
                table.TryGet(key, out var node);
                v.Error(node!, TomlValidator.Join(prefix, key), string.Create(
                    CultureInfo.InvariantCulture,
                    $"'{relative}' is {size / (1024.0 * 1024):0.0} MB; a wallpaper can be at most {LookBackground.MaxWallpaperBytes / (1024 * 1024)} MB (it's shown at no more than 1080p)"));
                return null;
            }

            return relative;
        }

        /// <summary>A background's <c>fit</c>: cover (the default) or stretch.</summary>
        private WallpaperFit ReadWallpaperFit(TomlTableNode table, string prefix, bool hasWallpaper)
        {
            var fit = v.String(table, prefix, "fit");
            table.TryGet("fit", out var node);
            if (fit is not null && !hasWallpaper && !table.Contains("wallpaper"))
            {
                v.Warning(node!, prefix + ".fit", "the background has no wallpaper (add wallpaper = \"<image>\"), so this is never used");
            }

            switch (fit)
            {
                case null or "cover":
                    return WallpaperFit.Cover;
                case "stretch":
                    return WallpaperFit.Stretch;
                default:
                    v.Error(node!, prefix + ".fit", $"unknown fit '{fit}'{TomlValidator.Suggest(fit, WallpaperFits)}: use \"cover\" (fill the screen, cropped) or \"stretch\" (the screen's proportions)");
                    return WallpaperFit.Cover;
            }
        }

        private LookAmbient? ReadAmbient(TomlTableNode table, string prefix)
        {
            v.WarnUnknownKeys(table, prefix, AmbientKeys);
            var colour = Colour(table, prefix, "colour", required: true);
            var energy = v.Number(table, prefix, "energy", 0, 16) ?? 1.0;
            return colour is { } c ? new LookAmbient(c, (float)energy) : null;
        }

        private List<LookLight>? ReadLights(TomlNode node, string prefix)
        {
            if (node is not TomlArrayNode array)
            {
                v.Error(node, prefix, $"expected [[{prefix}]] tables, found {TomlNode.KindName(node.Kind)}");
                return null;
            }

            if (array.Items.Count is < 1 or > 3)
            {
                v.Error(node, prefix, $"a look has 1 to 3 directional lights, as icon.sys does; this has {array.Items.Count}");
                return null;
            }

            var lights = new List<LookLight>(array.Items.Count);
            for (var i = 0; i < array.Items.Count; i++)
            {
                var key = $"{prefix}[{i}]";
                if (array.Items[i] is not TomlTableNode light)
                {
                    v.Error(array.Items[i], key, $"expected a table, found {TomlNode.KindName(array.Items[i].Kind)}");
                    return null;
                }

                v.WarnUnknownKeys(light, key, LightKeys);
                var direction = Direction(light, key);
                var colour = Colour(light, key, "colour", required: false) ?? new Rgb(255, 255, 255);
                var energy = v.Number(light, key, "energy", 0, 16) ?? 1.0;
                if (direction is null)
                {
                    return null;
                }

                lights.Add(new LookLight(direction.Value, colour, (float)energy));
            }

            return lights;
        }

        private LightDirection? Direction(TomlTableNode light, string prefix)
        {
            var key = prefix + ".direction";
            if (!light.TryGet("direction", out var node))
            {
                v.Error(light, key, "a light needs a direction, e.g. direction = [-0.5, -0.4, -0.75]");
                return null;
            }

            if (node is not TomlArrayNode { Items.Count: 3 } array)
            {
                v.Error(node, key, "expected three numbers: [x, y, z] in view space (+X right, +Y up, +Z towards the viewer)");
                return null;
            }

            var xyz = new double[3];
            for (var i = 0; i < 3; i++)
            {
                if (!TomlValidator.TryNumber(array.Items[i], out xyz[i]))
                {
                    v.Error(array.Items[i], key, $"expected a number, found {TomlNode.KindName(array.Items[i].Kind)}");
                    return null;
                }
            }

            if (xyz[0] == 0 && xyz[1] == 0 && xyz[2] == 0)
            {
                v.Error(node, key, "the direction can't be zero");
                return null;
            }

            return new LightDirection((float)xyz[0], (float)xyz[1], (float)xyz[2]);
        }

        private Rgb? Colour(TomlTableNode table, string prefix, string key, bool required)
        {
            var path = TomlValidator.Join(prefix, key);
            if (!table.TryGet(key, out var node))
            {
                if (required)
                {
                    v.Error(table, path, "missing: write it as \"#RRGGBB\"");
                }

                return null;
            }

            if (node is TomlScalar { Kind: TomlKind.String, Value: string text } && Rgb.TryParse(text, out var colour))
            {
                return colour;
            }

            v.Error(node, path, node is TomlScalar { Kind: TomlKind.String, Value: string bad }
                ? $"'{bad}' isn't a colour: write it as \"#RRGGBB\" (sRGB)"
                : $"expected a colour string like \"#1B1F4A\", found {TomlNode.KindName(node.Kind)}");
            return null;
        }

        // ---- Templates -----------------------------------------------------------------------------

        private Dictionary<string, GameTemplate> ReadTemplates(TomlTableNode? table)
        {
            var templates = new Dictionary<string, GameTemplate>(StringComparer.Ordinal);
            if (table is null)
            {
                return templates;
            }

            foreach (var id in table.Keys)
            {
                table.TryGet(id, out var node);
                var prefix = "templates." + id;
                if (node is not TomlTableNode entry)
                {
                    v.Error(node, prefix, $"expected a table, found {TomlNode.KindName(node.Kind)}");
                    continue;
                }

                var errors = v.ErrorCount;
                if (!TomlValidator.IsValidId(id))
                {
                    v.Error(entry, prefix, "template ids can only use lower-case letters, digits, '_' and '-'");
                }

                v.WarnUnknownKeys(entry, prefix, TemplateKeys);

                // A base template's id extends it: every key left out is the base's, the model included.
                BaseTemplates.TryGetValue(id, out var extended);
                var model = ModelPath(entry, prefix, "model", required: extended is null);
                var modelFromBase = false;
                if (model is null && extended is not null && !entry.Contains("model"))
                {
                    model = extended.Model;
                    modelFromBase = true;
                }

                // A bad chain falls back to the slot's default chain (or the base's); only a bad model leaves the template out.
                var slots = extended is null ? new Dictionary<int, SlotChain>() : new Dictionary<int, SlotChain>(extended.Slots);
                var beforeSlots = v.ErrorCount;
                if (v.Table(entry, prefix, "slots") is { } slotsTable)
                {
                    ReadSlots(slotsTable, prefix + ".slots", slots, card: false);
                }

                // A bad fit leaves its slot as it was (cropped, or the base's), as a bad chain does.
                var whole = extended?.WholeSlots is { } baseWhole ? new HashSet<int>(baseWhole) : new HashSet<int>();
                if (v.Table(entry, prefix, "fit") is { } fitTable)
                {
                    ReadFit(fitTable, prefix + ".fit", whole);
                }

                var slotErrors = v.ErrorCount - beforeSlots;

                // A bad shape falls back to the model's own (or the base's), as a bad chain does.
                var beforeShape = v.ErrorCount;
                var shapeFromMedia = extended is null || entry.Contains("shape") ? ReadShape(entry, prefix) : extended.ShapeFromMedia;
                var shapeErrors = v.ErrorCount - beforeShape;

                // A bad video or delay leaves it as it was (none, or the base's), as a bad chain does.
                var beforeVideo = v.ErrorCount;
                var (videoSlot, videoDelayMs) = ReadVideo(entry, prefix, extended);
                var videoErrors = v.ErrorCount - beforeVideo;

                // The base's model is checked by Core's tests, not here.
                if (model is not null && !modelFromBase && CheckMaterials(entry, prefix, model, slots) is { } present)
                {
                    // The front is the cover, else (a flat screenshot card) the screenshot.
                    if (shapeFromMedia && !present[MediaSlots.Cover] && !present[MediaSlots.Screenshot])
                    {
                        entry.TryGet("shape", out var shapeNode);
                        v.Warning(shapeNode, prefix + ".shape", $"'{model}' has no 'cover' or 'screenshot' material, so its shape can't follow either; it keeps its own");
                        shapeFromMedia = false;
                    }

                    foreach (var slot in whole)
                    {
                        if (!present[slot])
                        {
                            entry.TryGet("fit", out var fitNode);
                            v.Warning(fitNode, $"{prefix}.fit.{MediaSlots.Names[slot]}", $"'{model}' has no '{MediaSlots.Names[slot]}' material, so this is never used");
                        }
                    }

                    if (videoSlot >= 0 && !present[videoSlot])
                    {
                        // The key may be the base template's, which this one extends with a model of its own.
                        var at = entry.TryGet("video", out var videoNode) ? videoNode : entry;
                        v.Warning(at, prefix + ".video",$"'{model}' has no '{MediaSlots.Names[videoSlot]}' material, so games' videos never play on it");
                    }
                }

                if (v.ErrorCount - slotErrors - shapeErrors - videoErrors > errors || model is null)
                {
                    v.Info(entry, prefix, "this template is left out until its errors are fixed; systems that use it fall back to the next model in line");
                    continue;
                }

                templates[id] = new GameTemplate(id, model, slots, shapeFromMedia, whole.Count > 0 ? whole : null, source.Id, modelFromBase, videoSlot, videoDelayMs);
            }

            return templates;
        }

        /// <param name="card">
        /// A system card's chains (<c>[defaults.system_slots]</c>, <c>[systems.&lt;id&gt;.slots]</c>): the only art a system
        /// has is its logo, so no other media kind may be named.
        /// </param>
        private void ReadSlots(TomlTableNode table, string prefix, Dictionary<int, SlotChain> slots, bool card)
        {
            foreach (var name in table.Keys)
            {
                table.TryGet(name, out var node);
                var key = $"{prefix}.{name}";
                var slot = MediaSlots.IndexOf(name);
                if (slot < 0)
                {
                    v.Error(node, key, $"'{name}' isn't a media slot{TomlValidator.Suggest(name, MediaSlots.Names)}. The slots are {string.Join(", ", MediaSlots.Names)}");
                    continue;
                }

                if (v.StringArray(node, key) is not { } entries)
                {
                    continue;
                }

                var sources = new List<SlotSource>(entries.Count);
                var ended = false;
                var ok = true;
                foreach (var entry in entries)
                {
                    SlotSource source;
                    if (entry == "generated")
                    {
                        if (!MediaSlots.HasGenerator(slot))
                        {
                            v.Error(node, key, $"the launcher can't draw a {name}: 'generated' is only for cover, back, spine and label");
                            ok = false;
                            continue;
                        }

                        source = SlotSource.Generated;
                    }
                    else if (entry == "authored")
                    {
                        source = SlotSource.Authored;
                    }
                    else if (MediaSlots.IndexOf(entry) is var kind and >= 0)
                    {
                        if (card && kind != MediaSlots.Logo)
                        {
                            v.Error(node, key, $"a system has no {entry}: its only art is its logo. Use \"logo\", \"generated\" or \"authored\"");
                            ok = false;
                            continue;
                        }

                        source = SlotSource.Media(kind);
                    }
                    else if (card)
                    {
                        v.Error(node, key, $"unknown source '{entry}'{TomlValidator.Suggest(entry, CardSources)}. Use \"logo\", \"generated\" or \"authored\"");
                        ok = false;
                        continue;
                    }
                    else
                    {
                        v.Error(node, key, $"unknown source '{entry}'{TomlValidator.Suggest(entry, [.. MediaSlots.Names, .. SourceKeywords])}. Use media kinds ({string.Join(", ", MediaSlots.Names)}), \"generated\" or \"authored\"");
                        ok = false;
                        continue;
                    }

                    if (ended)
                    {
                        v.Warning(node, key, $"'{entry}' comes after '{sources[^1]}', which always shows, so it's never used");
                        continue;
                    }

                    if (sources.Contains(source))
                    {
                        v.Warning(node, key, $"'{entry}' is listed twice");
                        continue;
                    }

                    sources.Add(source);
                    ended = source.Kind != SlotSourceKind.Media;
                }

                if (ok)
                {
                    slots[slot] = new SlotChain(slot, sources);
                }
            }
        }

        /// <summary>
        /// <c>[templates.&lt;id&gt;.fit]</c>: per slot, <c>"crop"</c> (fill the face, the default) or <c>"whole"</c>
        /// (fitted inside it, over the slot's fallback).
        /// </summary>
        private void ReadFit(TomlTableNode table, string prefix, HashSet<int> whole)
        {
            foreach (var name in table.Keys)
            {
                table.TryGet(name, out var node);
                var key = $"{prefix}.{name}";
                var slot = MediaSlots.IndexOf(name);
                if (slot < 0)
                {
                    v.Error(node, key, $"'{name}' isn't a media slot{TomlValidator.Suggest(name, MediaSlots.Names)}. The slots are {string.Join(", ", MediaSlots.Names)}");
                    continue;
                }

                var fit = v.String(table, prefix, name);
                if (fit == "whole")
                {
                    whole.Add(slot);
                }
                else if (fit == "crop")
                {
                    whole.Remove(slot);
                }
                else if (fit is not null)
                {
                    v.Error(node, key, $"unknown fit '{fit}'{TomlValidator.Suggest(fit, Fits)}: use \"crop\" (fill the face) or \"whole\" (fitted inside it)");
                }
            }
        }

        /// <summary>
        /// <c>video</c> (the slot whose face plays the game's video while it's focused, A6 Game videos) and
        /// <c>video_delay_ms</c>; what an extension leaves out is the base template's.
        /// </summary>
        private (int Slot, int DelayMs) ReadVideo(TomlTableNode entry, string prefix, GameTemplate? extended)
        {
            var slot = extended?.VideoSlot ?? -1;
            if (entry.TryGet("video", out var node) && v.String(entry, prefix, "video") is { } name)
            {
                if (MediaSlots.IndexOf(name) is var named and >= 0)
                {
                    slot = named;
                }
                else
                {
                    v.Error(node, prefix + ".video", $"'{name}' isn't a media slot{TomlValidator.Suggest(name, MediaSlots.Names)}: name the slot whose face plays the game's video, e.g. \"screenshot\"");
                }
            }

            var delay = (int?)v.Integer(entry, prefix, "video_delay_ms", 0, GameTemplate.MaxVideoDelayMs)
                ?? extended?.VideoDelayMs ?? GameTemplate.DefaultVideoDelayMs;
            if (slot < 0 && !entry.Contains("video") && entry.TryGet("video_delay_ms", out var delayNode))
            {
                v.Warning(delayNode, prefix + ".video_delay_ms", "the template plays no video (add video = \"<slot>\"), so this is never used");
            }

            return (slot, delay);
        }

        /// <summary><c>shape</c>: true for <c>"media"</c>; false for <c>"model"</c> (the default) or a bad value.</summary>
        private bool ReadShape(TomlTableNode entry, string prefix)
        {
            var shape = v.String(entry, prefix, "shape");
            if (shape is null || shape == "model")
            {
                return false;
            }

            if (shape == "media")
            {
                return true;
            }

            entry.TryGet("shape", out var node);
            v.Error(node, prefix + ".shape", $"unknown shape '{shape}'{TomlValidator.Suggest(shape, Shapes)}: use \"model\" (the model's own) or \"media\" (from each game's cover and spine)");
            return false;
        }

        /// <summary>Which slots the model has, read from its file; null when it can't be read (a built-in theme's model).</summary>
        private bool[]? CheckMaterials(TomlTableNode entry, string prefix, string model, Dictionary<int, SlotChain> slots)
        {
            var materials = source.Files.MaterialsOf(model, out var error);
            entry.TryGet("model", out var modelNode);
            if (materials is null)
            {
                if (error is not null)
                {
                    v.Error(modelNode, prefix + ".model", $"'{model}' {error}");
                }

                return null;
            }

            var present = new bool[MediaSlots.Count];
            foreach (var material in materials)
            {
                if (MediaSlots.OfMaterial(material) is var slot and >= 0)
                {
                    present[slot] = true;
                }
            }

            foreach (var slot in slots.Keys)
            {
                if (!present[slot])
                {
                    entry.TryGet("slots", out var slotsNode);
                    v.Warning(slotsNode, $"{prefix}.slots.{MediaSlots.Names[slot]}", $"'{model}' has no '{MediaSlots.Names[slot]}' material, so this chain is never used");
                }
            }

            return present;
        }

        /// <summary>A <c>.glb</c> inside the theme's folder that exists.</summary>
        private string? ModelPath(TomlTableNode table, string prefix, string key, bool required)
        {
            var path = TomlValidator.Join(prefix, key);
            if (!table.TryGet(key, out var node))
            {
                if (required)
                {
                    v.Error(table, path, "missing: the model's .glb, relative to the theme's folder, e.g. \"models/templates/dvd_case.glb\"");
                }

                return null;
            }

            if (v.String(table, prefix, key) is not { } raw)
            {
                return null;
            }

            if (Inside(raw) is not { } relative)
            {
                v.Error(node, path, $"'{raw}' must be a path inside the theme's folder, e.g. \"models/systems/ps2.glb\"");
                return null;
            }

            if (!relative.EndsWith(".glb", StringComparison.OrdinalIgnoreCase))
            {
                v.Error(node, path, $"'{raw}' isn't a .glb: models are glTF 2.0 binaries (A7)");
                return null;
            }

            if (!source.Files.Exists(relative))
            {
                v.Error(node, path, $"'{raw}' doesn't exist in the theme's folder");
                return null;
            }

            return relative;
        }

        /// <summary>An MP4 inside the theme's folder that exists: a card's <c>video</c>.</summary>
        private string? VideoPath(TomlTableNode table, string prefix, string key)
        {
            var path = TomlValidator.Join(prefix, key);
            if (!table.TryGet(key, out var node) || v.String(table, prefix, key) is not { } raw)
            {
                return null;
            }

            if (Inside(raw) is not { } relative)
            {
                v.Error(node, path, $"'{raw}' must be a path inside the theme's folder, e.g. \"videos/amstradcpc.mp4\"");
                return null;
            }

            if (!MediaKinds.VideoExtensions.Any(extension => relative.EndsWith(extension, StringComparison.OrdinalIgnoreCase)))
            {
                v.Error(node, path, $"'{raw}' isn't an MP4 video ({string.Join(", ", MediaKinds.VideoExtensions)})");
                return null;
            }

            if (!source.Files.Exists(relative))
            {
                v.Error(node, path, $"'{raw}' doesn't exist in the theme's folder");
                return null;
            }

            return relative;
        }

        /// <summary>A PNG, JPEG or WebP inside the theme's folder that exists: a card's <c>logo</c>.</summary>
        private string? ImagePath(TomlTableNode table, string prefix, string key)
        {
            var path = TomlValidator.Join(prefix, key);
            if (!table.TryGet(key, out var node) || v.String(table, prefix, key) is not { } raw)
            {
                return null;
            }

            if (Inside(raw) is not { } relative)
            {
                v.Error(node, path, $"'{raw}' must be a path inside the theme's folder, e.g. \"logos/ps2.png\"");
                return null;
            }

            if (!IsImage(relative))
            {
                v.Error(node, path, $"'{raw}' isn't a PNG, JPEG or WebP image ({string.Join(", ", MediaKinds.ImageExtensions)})");
                return null;
            }

            if (!source.Files.Exists(relative))
            {
                v.Error(node, path, $"'{raw}' doesn't exist in the theme's folder");
                return null;
            }

            return relative;
        }

        /// <summary>A path relative to the theme's folder, '/'-separated; null for one that could leave it.</summary>
        private static string? Inside(string raw)
        {
            var relative = raw.Replace('\\', '/');
            while (relative.StartsWith("./", StringComparison.Ordinal))
            {
                relative = relative[2..];
            }

            return relative.Length == 0 || relative.StartsWith('/') || relative.Contains(':', StringComparison.Ordinal)
                || relative.Split('/').Contains("..")
                ? null
                : relative;
        }

        private static bool IsImage(string path) =>
            MediaKinds.ImageExtensions.Any(extension => path.EndsWith(extension, StringComparison.OrdinalIgnoreCase));

        // ---- Logos ---------------------------------------------------------------------------------

        /// <summary>
        /// Each card's image: a system's <c>logo</c>, else <c>logos/&lt;id&gt;.&lt;ext&gt;</c> (PNG before JPEG before WebP,
        /// when the folder has several for one id).
        /// </summary>
        private Dictionary<string, string> Logos(Dictionary<string, ThemeSystem> systems)
        {
            var logos = new Dictionary<string, string>(StringComparer.Ordinal);
            var files = source.Files.FilesIn(Theme.LogosFolder);
            foreach (var extension in MediaKinds.ImageExtensions)
            {
                foreach (var file in files)
                {
                    if (file.EndsWith(extension, StringComparison.OrdinalIgnoreCase)
                        && file[..^extension.Length].ToLowerInvariant() is var id && TomlValidator.IsValidId(id))
                    {
                        logos.TryAdd(id, $"{Theme.LogosFolder}/{file}");
                    }
                }
            }

            foreach (var system in systems.Values)
            {
                if (system.Logo is { } logo)
                {
                    logos[system.Id] = logo;
                }
            }

            return logos;
        }

        // ---- Defaults and systems ------------------------------------------------------------------

        private ThemeDefaults ReadDefaults(TomlTableNode? table, Dictionary<string, GameTemplate> templates)
        {
            var systemSlots = new Dictionary<int, SlotChain>();
            if (table is null)
            {
                return new ThemeDefaults(null, false, null, systemSlots);
            }

            v.WarnUnknownKeys(table, "defaults", DefaultsKeys);
            var model = ModelPath(table, "defaults", "system_model", required: false);
            var tint = v.Bool(table, "defaults", "tint_system_model") ?? false;
            var template = TemplateId(table, "defaults", "game_template", templates);
            if (v.Table(table, "defaults", "system_slots") is { } slotsTable)
            {
                ReadSlots(slotsTable, "defaults.system_slots", systemSlots, card: true);
            }

            return new ThemeDefaults(model, tint, template, systemSlots);
        }

        private Dictionary<string, ThemeSystem> ReadSystems(TomlTableNode? table, Dictionary<string, GameTemplate> templates, Look look)
        {
            var systems = new Dictionary<string, ThemeSystem>(StringComparer.Ordinal);
            if (table is null)
            {
                return systems;
            }

            foreach (var id in table.Keys)
            {
                table.TryGet(id, out var node);
                var prefix = "systems." + id;
                if (node is not TomlTableNode entry)
                {
                    v.Error(node, prefix, $"expected a table, found {TomlNode.KindName(node.Kind)}");
                    continue;
                }

                if (!TomlValidator.IsValidId(id))
                {
                    v.Error(entry, prefix, "system ids can only use lower-case letters, digits, '_' and '-'");
                    continue;
                }

                v.WarnUnknownKeys(entry, prefix, SystemKeys);
                var model = ModelPath(entry, prefix, "model", required: false);
                var tint = v.Bool(entry, prefix, "tint");
                var template = TemplateId(entry, prefix, "game_template", templates);
                var regions = v.Table(entry, prefix, "region_templates") is { } regionTable
                    ? ReadRegionTemplates(regionTable, prefix + ".region_templates", templates)
                    : null;
                var colour = Colour(entry, prefix, "colour", required: false);
                var systemLook = v.Table(entry, prefix, "look") is { } lookTable ? ReadLook(lookTable, prefix + ".look", look, entry) ?? look : look;
                var logo = ImagePath(entry, prefix, "logo");
                var slots = new Dictionary<int, SlotChain>();
                if (v.Table(entry, prefix, "slots") is { } slotsTable)
                {
                    ReadSlots(slotsTable, prefix + ".slots", slots, card: true);
                }

                var video = VideoPath(entry, prefix, "video");
                if (video is not null && model is null)
                {
                    entry.TryGet("video", out var videoNode);
                    v.Warning(videoNode!, prefix + ".video",
                        "a video plays on this entry's own model, and it has none: add model = \"...\" beside it; the video is ignored");
                    video = null;
                }

                systems[id] = new ThemeSystem(id, model, tint, template, colour, systemLook, logo, slots.Count > 0 ? slots : null, video, regions);
            }

            return systems;
        }

        /// <summary><c>[systems.&lt;id&gt;.region_templates]</c>: region code to template id; a code ScreenScraper doesn't have, or a template neither theme has, is left out.</summary>
        private Dictionary<string, string>? ReadRegionTemplates(TomlTableNode table, string prefix, Dictionary<string, GameTemplate> templates)
        {
            var regions = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (var code in table.Keys)
            {
                if (!RegionCodes.IsCode(code) || code != code.ToLowerInvariant())
                {
                    table.TryGet(code, out var node);
                    var known = string.Join(", ", ScreenScraperScraper.KnownRegions.Select(r => r.Code));
                    v.Warning(node!, $"{prefix}.{code}", $"'{code}' isn't a region code (they're ScreenScraper's, in lower case: {known}); it's ignored");
                    continue;
                }

                if (TemplateId(table, prefix, code, templates) is { } id)
                {
                    regions[code] = id;
                }
            }

            return regions.Count > 0 ? regions : null;
        }

        /// <summary>A template id at <paramref name="key"/> (<c>game_template</c>, or a region's): this theme's or the base's; null, with why, for neither.</summary>
        private string? TemplateId(TomlTableNode table, string prefix, string key, Dictionary<string, GameTemplate> templates)
        {
            if (v.String(table, prefix, key) is not { } id)
            {
                return null;
            }

            if (templates.ContainsKey(id) || BaseTemplates.ContainsKey(id))
            {
                return id;
            }

            table.TryGet(key, out var node);

            // A model's path where its template's id belongs: say how a .glb becomes a template.
            if (id.EndsWith(".glb", StringComparison.OrdinalIgnoreCase) || id.Contains('/', StringComparison.Ordinal))
            {
                var name = Path.GetFileNameWithoutExtension(id).ToLowerInvariant();
                v.Error(node, $"{prefix}.{key}",
                    $"'{id}' is a model, but {key} names a template: declare it with [templates.{name}] and model = \"{id}\" " +
                    $"(and shape = \"media\" for a box shaped by each game's art), then write {key} = \"{name}\"; the next model in line is used");
                return null;
            }

            var known = templates.Keys.Concat(BaseTemplates.Keys).Distinct(StringComparer.Ordinal).Order(StringComparer.Ordinal).ToList();
            v.Error(node, $"{prefix}.{key}",
                $"no template '{id}' in this theme or the base theme{TomlValidator.Suggest(id, known)}; the next model in line is used");
            return null;
        }
    }
}
