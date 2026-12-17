using System.Globalization;
using System.Text;
using Launcher.Core.Platform;

namespace Launcher.Core.Tests.TestSupport;

/// <summary>A made-up Steam folder on disk: its library list and its libraries' app manifests, as Steam writes them.</summary>
public sealed class FakeSteamFolder(string root) : ISteamClient
{
    public string Root { get; } = root;

    public string? ClientPath => null;

    public string? SteamFolder => Root;

    public SteamAppState GetAppState(uint appId) => default;

    /// <summary>Writes <c>steamapps/libraryfolders.vdf</c>: Steam's own folder first, then each library, with the app ids each holds.</summary>
    public void Libraries(params (string Path, uint[] Apps)[] libraries)
    {
        var text = new StringBuilder("\"libraryfolders\"\n{\n");
        for (var i = 0; i < libraries.Length; i++)
        {
            text.Append(CultureInfo.InvariantCulture, $"\t\"{i}\"\n\t{{\n\t\t\"path\"\t\t\"{Escape(libraries[i].Path)}\"\n\t\t\"apps\"\n\t\t{{\n");
            foreach (var app in libraries[i].Apps)
            {
                text.Append(CultureInfo.InvariantCulture, $"\t\t\t\"{app}\"\t\t\"1000\"\n");
            }

            text.Append("\t\t}\n\t}\n");
        }

        Write(Path.Combine(Root, "steamapps", "libraryfolders.vdf"), text.Append("}\n").ToString());
    }

    /// <summary>Writes an app manifest in <paramref name="library"/> (Steam's own folder by default); flags 4 is fully installed.</summary>
    public void App(uint appId, string name, uint stateFlags = 4, string? library = null) =>
        Write(Path.Combine(library ?? Root, "steamapps", $"appmanifest_{appId}.acf"), string.Create(CultureInfo.InvariantCulture,
            $"\"AppState\"\n{{\n\t\"appid\"\t\t\"{appId}\"\n\t\"name\"\t\t\"{Escape(name)}\"\n\t\"StateFlags\"\t\t\"{stateFlags}\"\n\t\"installdir\"\t\t\"{Escape(name)}\"\n}}\n"));

    /// <summary>Deletes an app's manifest, as uninstalling it in Steam does.</summary>
    public void Uninstall(uint appId, string? library = null) =>
        File.Delete(Path.Combine(library ?? Root, "steamapps", $"appmanifest_{appId}.acf"));

    private static string Escape(string text) => text.Replace("\\", "\\\\", StringComparison.Ordinal).Replace("\"", "\\\"", StringComparison.Ordinal);

    private static void Write(string path, string text)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllText(path, text);
    }
}
