using Launcher.Core.Romm;

namespace Launcher.Core.Config;

public sealed partial class ConfigLoader
{
    private sealed partial class Run
    {
        // ---- settings.toml [romm] (2026-12-08, A5 RomM) --------------------------------------------------

        /// <summary>
        /// <c>[romm]</c>: <c>url</c> and <c>certificate</c>. A bad address is an error and RomM stays off; a bad fingerprint
        /// is an error and only certificates the system trusts are accepted.
        /// </summary>
        private RommSettings ReadRomm(TomlTableNode tree)
        {
            if (SubTable(tree, "romm", "romm") is not { } table)
            {
                return RommSettings.Off;
            }

            WarnUnknownKeys(table, "romm", RommKeys);
            Uri? url = null;
            if (table.TryGet("url", out var urlNode) && StringValue(urlNode, "romm.url") is { } address)
            {
                url = RommAddress.ParseUrl(address);
                if (url is null)
                {
                    Error(urlNode, "romm.url", "expected the server's address, starting with http:// or https://, such as \"http://192.168.0.10:8080\". RomM stays off");
                }
            }

            string? certificate = null;
            if (table.TryGet("certificate", out var certificateNode) && StringValue(certificateNode, "romm.certificate") is { } fingerprint)
            {
                certificate = RommAddress.ParseFingerprint(fingerprint);
                if (certificate is null)
                {
                    Error(certificateNode, "romm.certificate", "expected a certificate's SHA-256 fingerprint: 64 hexadecimal digits, with or without ':'. It's ignored");
                }
            }

            return new RommSettings(url, certificate);
        }
    }
}
