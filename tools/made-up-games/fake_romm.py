"""A made-up RomM server for the README's captures: enough of RomM's API (docs/romm-api.md) for the launcher to find it
online, sync its games and show their art. Its games are the made-up library's (games.toml), all of them; the launcher
shows as "On RomM" the ones the capture library has no file of (readme_captures.py, ON_ROMM). It listens on this
computer alone, takes any token, changes nothing and downloads nothing. readme_captures.py starts it.
"""
import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

PORT = 18080
URL = f"http://127.0.0.1:{PORT}/"
TOKEN = "rmm_" + "0" * 64          # any will do: the launcher only needs one of the right shape
ASSETS = "/assets/romm/resources/"
UPDATED = "2026-12-01T12:00:00+00:00"
# What a release's file would weigh, by system, in megabytes; a disc's differs a little by game (rom()).
MEGABYTES = {"megadrive": 2, "snes": 3, "n64": 16, "arcade": 5, "ps2": 2300, "psx": 410, "dreamcast": 890, "psp": 760}
# RomM's fields for the art, in its ScreenScraper blob, and the library's folder of each.
BLOB = {"box2d_path": "covers", "box2d_back_path": "backcovers", "box2d_side_path": "spines", "physical_path": "labels",
        "logo_path": "logos", "fanart_path": "heroes"}


def art_of(media, release, folder):
    """The release's file in one of the library's media folders, as RomM names it: relative to its resources."""
    found = next((media / release["system"] / folder).glob(glob_name(Path(release["file"]).stem)), None)
    return found.relative_to(media).as_posix() if found else None


def glob_name(stem):
    return stem.replace("[", "[[]") + ".*"


def rom(number, release, platform, media):
    system, name = release["system"], release["file"]
    released = datetime.fromisoformat(release["released"]).replace(tzinfo=timezone.utc)
    screenshot = art_of(media, release, "screenshots")
    return {
        "id": number, "platform_id": platform, "fs_name": name, "full_path": f"roms/{system}/{name}",
        "fs_size_bytes": int(MEGABYTES[system] * 1_000_000 * (0.7 + (number * 37 % 60) / 100)),
        "has_simple_single_file": True, "has_nested_single_file": False, "has_multiple_files": False,
        "missing_from_fs": False, "name": release["title"], "summary": release["description"], "updated_at": UPDATED,
        "regions": ["Europe"],
        "metadatum": {"genres": [release["genre"]], "developers": [release["developer"]], "publishers": [release["publisher"]],
                      "companies": [release["developer"], release["publisher"]], "player_count": release["players"],
                      "first_release_date": int(released.timestamp() * 1000), "average_rating": release["rating"] * 100},
        "merged_screenshots": [ASSETS + screenshot] if screenshot else [],
        "ss_metadata": {field: art_of(media, release, folder) for field, folder in BLOB.items()},
    }


class Server:
    """Serves `releases` (make_games.releases) with their art from `media`, until close()."""

    def __init__(self, releases, media):
        systems = sorted({r["system"] for r in releases})
        self.platforms = [{"id": i + 1, "slug": s, "fs_slug": s, "name": s, "updated_at": UPDATED,
                           "rom_count": sum(r["system"] == s for r in releases)} for i, s in enumerate(systems)]
        self.roms = [rom(i + 1, r, systems.index(r["system"]) + 1, media) for i, r in enumerate(releases)]
        self.media = media.resolve()
        self.http = ThreadingHTTPServer(("127.0.0.1", PORT), self.handler())
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()

    def answer(self, path, query):
        """The JSON for an API path, or None when this server hasn't got it."""
        if path == "/api/heartbeat":
            return {"SYSTEM": {"VERSION": "5.5.2"}}
        if path == "/api/platforms":
            return self.platforms
        if path == "/api/firmware":
            return []
        if path == "/api/roms":
            wanted = {int(i) for i in query.get("rom_ids", [])}
            items = [] if "updated_after" in query else [r for r in self.roms if not wanted or r["id"] in wanted]
            offset, limit = int(query.get("offset", ["0"])[0]), int(query.get("limit", ["1000"])[0])
            return {"items": items[offset:offset + limit], "total": len(items), "rom_id_index": [r["id"] for r in self.roms]}
        return None

    def asset(self, path):
        """A media file's bytes, or None: never a file outside the media folder."""
        file = (self.media / unquote(path[len(ASSETS):])).resolve()
        return file.read_bytes() if file.is_relative_to(self.media) and file.is_file() else None

    def handler(self):
        server = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):
                url = urlparse(self.path)
                if url.path.startswith(ASSETS):
                    body, kind = server.asset(url.path), "application/octet-stream"
                else:
                    found, kind = server.answer(url.path, parse_qs(url.query)), "application/json"
                    body = None if found is None else json.dumps(found).encode("utf-8")
                self.send_response(200 if body is not None else 404)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body or b"")))
                self.end_headers()
                self.wfile.write(body or b"")

            def log_message(self, *args):
                pass

        return Handler
