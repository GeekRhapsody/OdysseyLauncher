using Launcher.Core.Profiles;

namespace Launcher.Core.Config;

public sealed partial class ConfigLoader
{
    private sealed partial class Run
    {
        // ---- settings.toml [profiles] (2026-12-03, A5 Profiles) ----------------------------------------

        /// <summary>
        /// <c>[profiles]</c>: <c>save_root</c>, <c>current</c> and <c>start_picker</c>, and a table for each profile. A bad
        /// profile is an error and left out; a <c>current</c> naming none is a warning, and the first profile is used.
        /// </summary>
        private ProfileSettings ReadProfiles(TomlTableNode tree)
        {
            if (SubTable(tree, "profiles", "profiles") is not { } table)
            {
                return ProfileSettings.None;
            }

            string? saveRoot = null;
            TomlNode? currentNode = null;
            string? currentId = null;
            var startPicker = StartPicker.Pin;
            var list = new List<Profile>();
            foreach (var key in table.Keys)
            {
                table.TryGet(key, out var node);
                switch (key)
                {
                    case "save_root":
                        saveRoot = StringValue(node, "profiles.save_root") is { } raw
                            ? ExpandPath(raw, node, "profiles.save_root", allowRomRoot: false)
                            : null;
                        break;
                    case "current":
                        currentNode = node;
                        currentId = StringValue(node, "profiles.current");
                        break;
                    case "start_picker":
                        startPicker = ReadStartPicker(node);
                        break;
                    default:
                        if (ReadProfile(key, node) is { } profile)
                        {
                            list.Add(profile);
                        }

                        break;
                }
            }

            EnsureAnAdmin(list, table);
            var current = list.Find(p => p.Id == currentId);
            if (current is null && currentId is not null && currentNode is not null)
            {
                Warning(currentNode, "profiles.current", $"there's no profile '{currentId}'{Suggest(currentId, list.ConvertAll(p => p.Id))}. Using the first");
            }

            return new ProfileSettings(list, current ?? (list.Count > 0 ? list[0] : null), saveRoot) { StartPicker = startPicker };
        }

        /// <summary>
        /// <c>start_picker</c> (2026-12-14): <c>"pin"</c>, the default, <c>"never"</c> or <c>"always"</c>; anything else is an
        /// error, and the default. <c>"admin"</c>, its name until PINs were every profile's (P4), is read as <c>"pin"</c>:
        /// every Admin had one then.
        /// </summary>
        private StartPicker ReadStartPicker(TomlNode node)
        {
            if (StringValue(node, "profiles.start_picker") is not { } value)
            {
                return StartPicker.Pin;
            }

            if (value == "admin")
            {
                return StartPicker.Pin;
            }

            var names = DisplayNames.StartPickers;
            var index = Layouts.IndexOf(names, value);
            if (index >= 0)
            {
                return (StartPicker)index;
            }

            Error(node, "profiles.start_picker", $"expected {string.Join(", ", names)}, found '{value}'{Suggest(value, names)}. Using \"pin\"");
            return StartPicker.Pin;
        }

        private Profile? ReadProfile(string id, TomlNode node)
        {
            var prefix = $"profiles.{id}";
            if (node is not TomlTableNode entry)
            {
                Error(node, prefix, $"expected a profile's table (or save_root, current or start_picker), found {TomlNode.KindName(node.Kind)}");
                return null;
            }

            if (!IsValidId(id))
            {
                Error(entry, prefix, "ids can only use lower-case letters, digits, '_' and '-'");
                return null;
            }

            WarnUnknownKeys(entry, prefix, ProfileKeys);
            var name = entry.TryGet("name", out var nameNode) ? StringValue(nameNode, prefix + ".name") : null;
            return new Profile(id, string.IsNullOrWhiteSpace(name) ? id : name.Trim(), ReadAvatar(entry), ReadRole(entry, prefix), HasPin(id, entry, prefix))
            {
                ManageSaves = Bool(entry, prefix, "manage_saves") ?? true,
                RetroAchievements = ReadRaAccount(id, entry, prefix),
            };
        }

        /// <summary>A profile's RetroAchievements account: its name, its permanent id if the launcher linked it, and whether it's signed in.</summary>
        private RaAccount? ReadRaAccount(string id, TomlTableNode entry, string prefix)
        {
            string? Text(string key) => entry.TryGet(key, out var node) && StringValue(node, $"{prefix}.{key}") is { } text && !string.IsNullOrWhiteSpace(text) ? text.Trim() : null;
            return Text("retroachievements") is { } name ? new RaAccount(name, Text("retroachievements_id")) { SignedIn = sources.SignedIn?.Invoke(id) == true } : null;
        }

        /// <summary>
        /// Whether secrets.toml has the profile's PIN (P4). A value that isn't a hash the launcher wrote (edited by hand)
        /// warns, and the profile has no PIN until one is set again.
        /// </summary>
        private bool HasPin(string id, TomlTableNode entry, string prefix)
        {
            var hash = sources.PinHash?.Invoke(id);
            if (Pins.IsHash(hash))
            {
                return true;
            }

            if (hash is not null)
            {
                Warning(entry, prefix, "its PIN in secrets.toml isn't one the launcher wrote, so it has no PIN until a new one is set");
            }

            return false;
        }

        /// <summary>A profile's <c>role</c> (P2): <c>"admin"</c> or <c>"user"</c>, the default; anything else is an error, and a User.</summary>
        private ProfileRole ReadRole(TomlTableNode entry, string prefix)
        {
            if (!entry.TryGet("role", out var node) || StringValue(node, prefix + ".role") is not { } role)
            {
                return ProfileRole.User;
            }

            switch (role)
            {
                case "admin":
                    return ProfileRole.Admin;
                case "user":
                    return ProfileRole.User;
                default:
                    Error(node, prefix + ".role", $"expected \"admin\" or \"user\", found '{role}'{Suggest(role, ["admin", "user"])}. The profile is a User");
                    return ProfileRole.User;
            }
        }

        /// <summary>
        /// With profiles but no Admin, the first listed is the Admin (P2): an upgrade from before roles, silently, as
        /// none has a <c>role</c>; a warning when the first was made a User by hand.
        /// </summary>
        private void EnsureAnAdmin(List<Profile> list, TomlTableNode table)
        {
            if (list.Count == 0 || list.Exists(p => p.Role == ProfileRole.Admin))
            {
                return;
            }

            var first = list[0];
            list[0] = first with { Role = ProfileRole.Admin };
            if (table.TryGet(first.Id, out var node) && node is TomlTableNode entry && entry.TryGet("role", out var role))
            {
                Warning(role, $"profiles.{first.Id}.role", "no profile is an Admin, so the first one is");
            }
        }

        /// <summary>
        /// A profile's <c>avatar</c>: a built-in's id or an image's file name. Anything else is the default, silently
        /// (the owner's decision, P4): a built-in that's gone, such as the rabbit, mustn't warn at every start.
        /// </summary>
        private static string? ReadAvatar(TomlTableNode entry)
        {
            if (!entry.TryGet("avatar", out var node) || node is not TomlScalar { Kind: TomlKind.String, Value: string avatar })
            {
                return null;
            }

            return (Avatars.IsImage(avatar) ? Avatars.IsImageName(avatar) : Avatars.BuiltIn.Contains(avatar)) ? avatar : null;
        }

        private string? StringValue(TomlNode node, string key)
        {
            if (node is TomlScalar { Kind: TomlKind.String, Value: string value })
            {
                return value;
            }

            Error(node, key, $"expected a string, found {TomlNode.KindName(node.Kind)}");
            return null;
        }
    }
}
