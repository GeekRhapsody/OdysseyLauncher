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
            var startPicker = StartPicker.Admin;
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

        /// <summary><c>start_picker</c> (2026-12-14): <c>"admin"</c>, the default, <c>"never"</c> or <c>"always"</c>; anything else is an error, and the default.</summary>
        private StartPicker ReadStartPicker(TomlNode node)
        {
            if (StringValue(node, "profiles.start_picker") is not { } value)
            {
                return StartPicker.Admin;
            }

            var names = DisplayNames.StartPickers;
            var index = Layouts.IndexOf(names, value);
            if (index >= 0)
            {
                return (StartPicker)index;
            }

            Error(node, "profiles.start_picker", $"expected {string.Join(", ", names)}, found '{value}'{Suggest(value, names)}. Using \"admin\"");
            return StartPicker.Admin;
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
            return new Profile(id, string.IsNullOrWhiteSpace(name) ? id : name.Trim(), ReadAvatar(entry, prefix), ReadRole(entry, prefix));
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
        /// none has a <c>role</c>; a warning when the first was made a User by hand. Its PIN is set when it's next chosen.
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
                Warning(role, $"profiles.{first.Id}.role", "no profile is an Admin, so the first one is: it sets its PIN when it's next chosen");
            }
        }

        /// <summary>A profile's <c>avatar</c>: a built-in's id or an image's file name; anything else warns, and the default is used.</summary>
        private string? ReadAvatar(TomlTableNode entry, string prefix)
        {
            if (!entry.TryGet("avatar", out var node) || StringValue(node, prefix + ".avatar") is not { } avatar)
            {
                return null;
            }

            if (Avatars.IsImage(avatar) ? Avatars.IsImageName(avatar) : Avatars.BuiltIn.Contains(avatar))
            {
                return avatar;
            }

            Warning(node, prefix + ".avatar", Avatars.IsImage(avatar)
                ? $"'{avatar}' isn't a file name in the data folder's {Avatars.FolderName} folder, so the profile has its default avatar"
                : $"there's no built-in avatar '{avatar}'{Suggest(avatar, Avatars.BuiltIn)}, so the profile has its default avatar");
            return null;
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
