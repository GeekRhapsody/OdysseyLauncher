"""Makes the README's captures (docs/readme/) from the made-up library, so that no real game's art is shown:

    python tools/made-up-games/readme_captures.py [--only=<name>,...] [--setup] [--check] [--jobs=3] [--keep-frames]

First it builds a capture library (artifacts/made-up-games/readme/library/, again with --setup, or when missing): a copy
of make_games.py's library (its ROMs, gamelists and media) with empty ROMs for 20 more systems, so that the systems
screen shows their cards (named after the made-up games, never real ones; no capture enters those systems); four
profiles (PROFILES), as the app needs one; a few favourites and some play history of the first one's, written to
userdata.db as L3 and playing would; and one game's saves and savestates with their RomM records, as syncs would have
left them (seed_saves). Then it's scanned and imported with odyssey-scrape (no network), and its textures and the
themes' logos are baked. The games in ON_ROMM have no file there: they're only on the made-up RomM server
(fake_romm.py, on this computer alone), which the captures with romm=True connect to. The folder is mapped to R: with
subst while the script runs, so that the screens show R:\\ROMs\\megadrive and not the folder's own path.

Then it records each capture (CAPTURES), --jobs at a time, each in a user folder of its own (users/<name>/: its
settings, copies of the databases, the baked textures hard-linked) over the library's ROMs, media and saves, driven by
--nav-script at --fixed-fps 60 and 1280 x 800. --boot-frames holds boot to the same number of frames on every run (it
otherwise lasts as long as its background work takes, and the items' idle bob counts from the engine's start), and
frames are counted from the nav script's first step, whose frame the log names. A still is the one frame --capture
saves, as a JPEG: a run whose script started on another frame than expected is made again, so the frame is always the
same. An animation is recorded in Godot's movie mode (--write-movie: a PNG for every frame, its frame n the one the log
calls frame n), and is every fourth frame from a step to a while after the last, at 720 x 450 and 15 fps, saved as an
animated WebP. The animations hide the clock, which shows the time of the run. --check records the animations twice and compares
their frames: only art streamed in on worker threads can arrive a frame apart. Last, a contact sheet of every image
(artifacts/made-up-games/readme/contact-sheet.jpg, and contact-sheet.html, which plays the animations).

Needs a built solution (dotnet build: the app and odyssey-scrape), Godot (GODOT, or godot.cmd on PATH) and Pillow.
Windowed: leave the machine alone while it runs (a still takes seconds, an animation a minute or two).
"""
import argparse
import hashlib
import os
import re
import shutil
import sqlite3
import subprocess
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import fake_romm
from make_games import releases

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO / "artifacts" / "made-up-games" / "library"
WORK = REPO / "artifacts" / "made-up-games" / "readme"
LIBRARY = WORK / "library"
FRAMES = WORK / "frames"
USERS = WORK / "users"
LOGOS = WORK / "logos"
LOGO_THEMES = ("slab", "classic-view")
OUT = REPO / "docs" / "readme"
DEFAULTS = REPO / "src" / "Launcher.Core" / "Defaults"
SCRAPE = REPO / "tools" / "scrape-cli" / "bin" / "Debug" / "net10.0" / "odyssey-scrape.exe"
DRIVE = "R:"
HOUR = 3_600_000    # in milliseconds, as the databases keep times
USER_DIR = DRIVE + "\\"
STEP = 30          # frames between nav script steps (DebugOptions.NavScriptStepFrames)
BOOT = 90          # --boot-frames: boot lasts this many frames on every run (a few dozen in movie mode otherwise)
FIRST_STEP = 132   # the frame the nav script's first step usually comes on, after boot and the warm-up
STILL = (1280, 800)
ANIMATION = (720, 450)
EVERY = 4          # 60 fps to 15

# The systems without made-up games, each with a few empty ROMs: a spread of makers and eras, each with its own
# console in the Console theme. Sorted by name after Favourites, Recently played and All games, five to a row, they
# and the made-up games' systems (MADE_UP) put the Mega Drive in the middle of the fourth row.
PLACEHOLDERS = {
    "3do": (".chd", 2), "amiga": (".adf", 3), "amstradcpc": (".dsk", 2), "atari2600": (".a26", 2),
    "atarilynx": (".lnx", 2), "c64": (".d64", 3), "gb": (".gb", 3), "gba": (".gba", 4),
    "gbc": (".gbc", 3), "gamegear": (".gg", 2), "gc": (".rvz", 3), "mastersystem": (".sms", 3), "neogeo": (".neo", 2),
    "nds": (".nds", 3), "nes": (".nes", 4), "pcengine": (".pce", 2),
    "saturn": (".chd", 3), "zxspectrum": (".tzx", 3), "switch": (".xci", 3), "wii": (".rvz", 3),
}
MADE_UP = ["megadrive", "snes", "n64", "arcade", "ps2", "psx", "dreamcast", "psp"]

# Who plays here: id, name, avatar and role. The first is the one in use, whose favourites, plays and saves these are.
PROFILES = [("robin", "Robin", "fox", "admin"), ("mika", "Mika", "octopus", "user"), ("nan", "Nan", "owl", "user"),
            ("the-cat", "The cat", "cat", "user")]
PLAYER = PROFILES[0][0]

# Favourites, and play history (plays, hours played, hours ago), by system and title.
FAVOURITES = [("megadrive", "Tidecaller Saga"), ("megadrive", "Redline Riviera"),
              ("snes", "Starhallow: The Sundered Crown"), ("n64", "Wyrmspire"), ("arcade", "Steel Lotus")]
PLAYED = [("megadrive", "Stormfist", 7, 4.2, 20), ("snes", "Mooncrest Chronicle", 3, 6.5, 50),
          ("n64", "Apex Circuit 64", 5, 2.1, 74), ("arcade", "Bubble Barrage", 12, 1.6, 97),
          ("megadrive", "Tidecaller Saga", 4, 9.3, 122), ("n64", "Whirligig Karts", 9, 3.4, 145),
          ("megadrive", "Professor Crumpet's Emergency Dentistry", 6, 2.8, 170)]

# Only on the RomM server: the library has no file of these.
ON_ROMM = [("ps2", "Kettle of Destiny"), ("ps2", "Operation Breadcrumb")]

# The game with saves on RomM (seed_saves): each file's suffix, its slot, the hours since its last sync, and the hours
# since each kept copy of it.
SAVED = ("snes", "Mooncrest Chronicle")
SAVES = [(".srm", "autosave", 50, [("here", 50), ("server", 75), ("here", 98)]), (".state.auto", "state:auto", 50, []),
         (".state", "state:0", 51, []), (".state1", "state:1", 75, [("server", 75)])]

# Made-up games only: none of this machine's Steam games (find_steam_games).
SETTINGS = {"paths": {"rom_root": f"{DRIVE}\\ROMs", "media": f"{DRIVE}\\media"}, "display": {"screen_mode": "windowed"},
            "scanning": {"find_steam_games": False},
            "variables": {"retroarch": f"{DRIVE}\\RetroArch", "emulators": f"{DRIVE}\\Emulators"},
            "profiles": {"current": PLAYER, "save_root": f"{DRIVE}\\saves"},
            **{f"profiles.{id}": {"name": name, "avatar": avatar, "role": role} for id, name, avatar, role in PROFILES}}
NO_CLOCK = {"ui": {"show_clock": False}}

# The systems screen starts on the first system, the 3DO, the fourth card of the first row (Favourites, Recently played
# and All games come first). These reach Recently played and All games (the grid stays at its top while the focus is
# on the first row), and the Mega Drive, in the middle of the fourth.
TO_RECENTLY_PLAYED = ["left", "left"]
TO_ALL_GAMES = ["left"]
TO_MEGADRIVE = ["down", "down", "down", "left"]
# Seconds enough for every box in view to have its art.
SETTLE = ["wait"] * 12


@dataclass
class Capture:
    """One image: a still (`after` frames after the nav script's last step) or an animation (from `lead` frames before
    step `start` to `after` frames after the last). `game` is the system and title it starts on, `romm` connects it to the
    made-up server, `first_start` leaves out the profiles, so the app opens on its setup, and `expect` is in the log's line for the last step."""
    name: str
    theme: str
    nav: list
    after: int
    args: list = field(default_factory=list)
    settings: dict = field(default_factory=dict)
    expect: str = ""
    animation: bool = False
    start: int = 0
    lead: int = 0
    buttons: str = "xbox"
    game: tuple = ()
    romm: bool = False
    first_start: bool = False

    def output(self):
        return OUT / (self.name + (".webp" if self.animation else ".jpg"))


CAPTURES = [
    Capture("navigation", "console", ["wait", "left", "left", "down", "down", "down", "right", "wait", "wait", "wait",
                                      "wait", "accept", "wait", "right", "right", "down", "left", "down"],
            after=45, settings=NO_CLOCK, expect="Moose Control Tower", animation=True, lead=15),
    # Three turns (the stick right and a little up) bring the back round; more would tumble the box onto its edge.
    Capture("inspect", "console", ["wait", "zoom", "wait", "turn", "turn", "turn", "wait", "wait", "wait", "zoom"],
            after=45, game=("megadrive", "Redline Riviera"), settings=NO_CLOCK,
            expect="Redline Riviera", animation=True, start=1, lead=15),
    Capture("themes", "console", [*TO_RECENTLY_PLAYED, "wait", "wait", "theme", "wait", "wait", "wait", "wait", "theme",
                                  "wait", "wait", "wait", "wait", "theme", "wait", "wait"],
            after=0, settings=NO_CLOCK, expect="theme console", animation=True, start=3),
    # The game's screen, tab by tab, and into its saves. It starts once the screen has opened, over the sync's card.
    Capture("game-screen", "console", ["wait", "x", "wait", "wait", "wait", "down", "wait", "wait", "down", "wait", "wait",
                                       "down", "wait", "right", "wait", "down", "down", "wait", "down", "wait", "wait"],
            after=0, game=SAVED, settings=NO_CLOCK, animation=True, start=1, lead=-12, romm=True),
    Capture("systems-console", "console", [*TO_RECENTLY_PLAYED, "wait", "wait"], after=19, expect="Recently played"),
    Capture("systems-slab", "slab", [*TO_ALL_GAMES, "wait"], after=60, expect="All games"),
    Capture("systems-classic-view", "classic-view", ["wait"], after=60),
    Capture("games-megadrive", "console", SETTLE, after=30, game=("megadrive", "Moose Control Tower")),
    Capture("games-snes", "console", SETTLE, after=30, game=("snes", "Gravel Kings")),
    Capture("games-arcade", "console", SETTLE, after=30, game=("arcade", "Crimson Kunai")),
    Capture("games-n64", "console", SETTLE, after=30, game=("n64", "Orderly Queue 64")),
    Capture("layout-carousel", "console", SETTLE, after=30, game=("snes", "Gravel Kings"),
            args=["--layout=grid/carousel"]),
    Capture("layout-list", "console", SETTLE, after=30, game=("megadrive", "Ghoulish Gus"),
            args=["--layout=grid/list"]),
    Capture("layout-coverflow", "console", SETTLE, after=30, game=("ps2", "Lanterns of Everdusk"),
            args=["--layout=grid/coverflow"], buttons="playstation"),
    Capture("layout-showcase", "console", SETTLE, after=30, game=("ps2", "Foxfire Kunoichi"),
            args=["--layout=grid/showcase"], buttons="playstation"),
    Capture("game-overview", "console", ["wait", "x", "wait"], after=30,
            game=("megadrive", "Professor Crumpet's Emergency Dentistry")),
    Capture("game-details", "console", ["wait", "x", "down", "right", "wait"], after=30, game=("megadrive", "Tidecaller Saga")),
    Capture("system-details", "console", [*TO_MEGADRIVE, "y"], after=60, expect="Mega Drive"),
    Capture("system-options", "console", [*TO_MEGADRIVE, "x", "down", "down", "right", "wait"], after=30),
    Capture("settings", "console", ["wait", "right", "wait"], after=30, args=["--open=settings"], romm=True),
    Capture("settings-appearance", "slab", ["wait", "down", "down", "down", "down", "right", "wait"], after=30,
            args=["--open=settings"]),
    Capture("profiles", "console", ["wait", "right", "wait"], after=30, args=["--open=profile-picker"], buttons="playstation"),
    # The server's games join the list once it has been synced, so the focus gets to one from a local game beside it; then
    # the sync's card goes.
    Capture("romm-games", "console", [*["wait"] * 4, "right", *["wait"] * 18], after=30,
            game=("ps2", "Groove Courier"), expect="Kettle of Destiny", romm=True),
    Capture("romm-download", "console", ["wait", "wait", "wait", "wait", "right", "wait", "accept", "wait"], after=30,
            game=("ps2", "Groove Courier"), romm=True),
    Capture("saves", "console", ["wait", "x", "wait", "down", "down", "down", "wait", "right", "wait"], after=30, game=SAVED,
            romm=True),
    Capture("save-conflict", "console", ["wait", "wait"], after=30, args=["--open=save-conflict"], game=SAVED, romm=True),
    Capture("setup", "slab", ["wait", "wait"], after=30, first_start=True),
]


def run(args, **kwargs):
    print(">", " ".join(str(a) for a in args), flush=True)
    return subprocess.run([str(a) for a in args], check=True, **kwargs)


def godot():
    found = os.environ.get("GODOT") or shutil.which("godot.cmd") or shutil.which("godot")
    if not found:
        raise SystemExit("No Godot: set GODOT, or put godot.cmd on PATH (CLAUDE.md).")
    return found


def map_drive():
    """Maps DRIVE to the capture library (subst: this logon session only, until unmap_drive)."""
    if Path(USER_DIR).exists():
        mapped = subprocess.run(["subst"], capture_output=True, text=True).stdout
        if f"{DRIVE}\\: => {LIBRARY}".lower() not in mapped.lower():
            raise SystemExit(f"{DRIVE} is in use by something else; change DRIVE in {Path(__file__).name}.")
        return
    run(["subst", DRIVE, LIBRARY])


def unmap_drive():
    subprocess.run(["subst", DRIVE, "/d"], capture_output=True)


def write_settings(folder, extra):
    """A user folder's settings.toml: SETTINGS with a capture's changes (tables of plain values only)."""
    tables = {name: dict(values) for name, values in SETTINGS.items()}
    for name, values in extra.items():
        tables.setdefault(name, {}).update(values)

    def value(v):
        return ("true" if v else "false") if isinstance(v, bool) else f"'{v}'" if isinstance(v, str) else str(v)

    text = "\n".join(f"[{name}]\n" + "".join(f"{k} = {value(v)}\n" for k, v in values.items())
                     for name, values in tables.items())
    (folder / "settings.toml").write_text(text, encoding="utf-8", newline="\n")


def setup():
    """Builds the capture library from make_games.py's: copies, placeholder ROMs, scan, import, favourites and plays."""
    if not (SOURCE / "ROMs").is_dir():
        raise SystemExit(f"No made-up library in {SOURCE}: run make_games.py and import it first (its README).")
    unmap_drive()
    # The baked textures are kept, as baking every image takes minutes: one whose image has changed is baked again.
    baked, kept = LIBRARY / "cache", WORK / "kept-cache"
    if baked.exists():
        shutil.move(baked, kept)
    if LIBRARY.exists():
        shutil.rmtree(LIBRARY)
    LIBRARY.mkdir(parents=True)
    if kept.exists():
        shutil.move(kept, baked)
    # Its made-up systems only: running the app there before it had find_steam_games off left this machine's Steam games.
    for system in MADE_UP:
        shutil.copytree(SOURCE / "ROMs" / system, LIBRARY / "ROMs" / system)
    shutil.copytree(SOURCE / "media", LIBRARY / "media")
    write_settings(LIBRARY, {})
    everything = made_up_releases()
    for release in everything:
        if (release["system"], release["title"]) in ON_ROMM:
            (LIBRARY / "ROMs" / release["system"] / release["file"]).unlink()

    titles = [g["title"] for g in tomllib.load(open(HERE / "games.toml", "rb"))["games"]]
    n = 0
    for system, (extension, count) in PLACEHOLDERS.items():
        folder = LIBRARY / "ROMs" / system
        folder.mkdir()
        for _ in range(count):
            (folder / (titles[n % len(titles)].replace(": ", " - ") + " (Europe)" + extension)).touch()
            n += 7  # a stride prime to the titles' count, so a system's games are different ones

    stand_in_emulators()

    map_drive()
    run([SCRAPE, f"--user-dir={USER_DIR}", "scan"])
    for system in MADE_UP:
        run([SCRAPE, f"--user-dir={USER_DIR}", "import-gamelist", system])

    run([SCRAPE, f"--user-dir={USER_DIR}", "bake"])

    library = sqlite3.connect(LIBRARY / "library.db")
    library.execute("ATTACH ? AS user", (str(LIBRARY / "userdata.db"),))
    now = int(time.time() * 1000)
    with library:
        for i, (system, title) in enumerate(FAVOURITES):
            library.execute("INSERT INTO user.favourites (profile, system_id, path_key, added_at) VALUES (?, ?, ?, ?)",
                            (PLAYER, system, path_key(library, system, title), now - (200 + i) * HOUR))
        for system, title, plays, hours, ago in PLAYED:
            library.execute("INSERT INTO user.play_stats (profile, system_id, path_key, play_count, total_seconds, last_played_at)"
                            " VALUES (?, ?, ?, ?, ?, ?)",
                            (PLAYER, system, path_key(library, system, title), plays, round(hours * 3600), now - ago * HOUR))
        seed_saves(library, everything, now)
    for schema in ("main", "user"):
        library.execute(f"PRAGMA {schema}.wal_checkpoint(TRUNCATE)")
    library.close()

    warm_up()


def warm_up():
    """Bakes each theme's system logos into LOGOS, by showing the theme for half a minute: the app keeps only the logos of
    the theme in use, so each capture gets its own theme's."""
    shutil.rmtree(LOGOS, ignore_errors=True)

    def bake(theme):
        capture = Capture(f"warm-up-{theme}", theme, ["wait"], after=0)
        user = user_folder(capture, capture.name)
        folder = FRAMES / capture.name
        play(capture, folder, user, [], still_at(folder, 1800))
        shutil.move(user / "cache" / "theme-logos", LOGOS / theme)
        shutil.rmtree(folder)
        shutil.rmtree(user)

    LOGOS.mkdir(parents=True)
    with ThreadPoolExecutor() as pool:
        list(pool.map(bake, LOGO_THEMES))


def stand_in_emulators():
    """An empty file for each system's own emulator and core, so that no screen says they're missing. Nothing is launched."""
    systems = tomllib.loads((DEFAULTS / "systems.toml").read_text(encoding="utf-8"))["systems"]
    emulators = tomllib.loads((DEFAULTS / "emulators.windows.toml").read_text(encoding="utf-8"))["emulators"]
    for system in [*PLACEHOLDERS, *MADE_UP]:
        emulator = emulators[systems[system]["emulator"]]
        for place in (emulator["executable"], emulator.get("core")):
            if place:
                file = Path(place.replace("{retroarch}", str(LIBRARY / "RetroArch")).replace("{emulators}", str(LIBRARY / "Emulators")))
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()


def made_up_releases():
    with open(HERE / "games.toml", "rb") as f:
        return releases(tomllib.load(f)["games"])


def ordered(library, system):
    """The system's local games as the grid lists them, A to Z: (title, path key)."""
    return library.execute(
        "SELECT COALESCE(o.title, g.title), g.path_key FROM games g LEFT JOIN user.game_overrides o"
        " ON o.system_id = g.system_id AND o.path_key = g.path_key WHERE g.system_id = ? AND g.remote = 0"
        " ORDER BY COALESCE(o.sort_title, g.sort_title), g.game_id", (system,)).fetchall()


def path_key(library, system, title):
    found = next((key for name, key in ordered(library, system) if name == title), None)
    if found is None:
        raise SystemExit(f"No {title} on {system} in the library.")
    return found


def seed_saves(library, everything, now):
    """SAVED's saves as syncs with RomM would have left them: the player's link, made-up files, their records and kept copies."""
    system, title = SAVED
    key = path_key(library, system, title)
    stem = next(Path(r["file"]).stem for r in everything if (r["system"], r["title"]) == SAVED)
    rom_id = everything.index(next(r for r in everything if (r["system"], r["title"]) == SAVED)) + 1    # fake_romm.py's
    library.execute("INSERT INTO user.romm_accounts (profile, server, user_id, username, linked_at) VALUES (?, ?, 1, ?, ?)",
                    (PLAYER, fake_romm.URL, PLAYER, now - 400 * HOUR))
    library.execute("INSERT INTO user.romm_links (system_id, path_key, server, rom_id) VALUES (?, ?, ?, ?)",
                    (system, key, fake_romm.URL, rom_id))
    folder = LIBRARY / "saves" / PLAYER / system
    folder.mkdir(parents=True)
    for suffix, slot, synced, copies in SAVES:
        name = stem + suffix
        data = f"A made-up save: {name}".encode()
        (folder / name).write_bytes(data)
        md5 = hashlib.md5(data).hexdigest()
        library.execute("INSERT INTO user.save_sync (profile, system_id, path_key, slot, rom_id, local_name, local_md5, server_md5,"
                        " seen_server_md5, synced_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (PLAYER, system, key, slot, rom_id, name, md5, md5, md5, now - synced * HOUR))
        kept = LIBRARY / "saves" / PLAYER / ".odyssey-backups" / system / name
        for whose, ago in copies:
            kept.mkdir(parents=True, exist_ok=True)
            old = f"{name}, {ago} hours ago".encode()
            at = time.strftime("%Y%m%d-%H%M%S-000", time.gmtime(now / 1000 - ago * 3600))
            (kept / f"{at}-{whose}-{hashlib.md5(old).hexdigest()}{Path(name).suffix}").write_bytes(old)


def user_folder(capture, name):
    """A user folder for one run: its own settings and databases, and the library's baked textures as hard links."""
    folder = USERS / name
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for database in ("library.db", "userdata.db"):
        shutil.copy2(LIBRARY / database, folder / database)
    shutil.copytree(LIBRARY / "cache", folder / "cache", copy_function=os.link)
    # The Console theme has no logos: the theme switch from it goes to Slab first.
    logos = LOGOS / (capture.theme if capture.theme in LOGO_THEMES else LOGO_THEMES[0])
    if logos.exists():
        shutil.copytree(logos, folder / "cache" / "theme-logos", copy_function=os.link)
    settings = dict(capture.settings)
    if capture.romm:
        settings["romm"] = {"url": fake_romm.URL}
        (folder / "secrets.toml").write_text(
            f"[romm]\ntoken = '{fake_romm.TOKEN}'\n\n[profiles.{PLAYER}]\nromm_token = '{fake_romm.TOKEN}'\n", encoding="utf-8")
    write_settings(folder, settings)
    if capture.first_start:
        text = (folder / "settings.toml").read_text(encoding="utf-8")
        (folder / "settings.toml").write_text(text[:text.index("[profiles]")], encoding="utf-8", newline="\n")
    return folder


def start_args(capture):
    """--start-system and --start-index for the capture's game."""
    if not capture.game:
        return []
    system, title = capture.game
    library = sqlite3.connect(f"file:{(LIBRARY / 'library.db').as_posix()}?mode=ro", uri=True)
    library.execute("ATTACH ? AS user", (f"file:{(LIBRARY / 'userdata.db').as_posix()}?mode=ro",))
    titles = [name for name, _ in ordered(library, system)]
    library.close()
    return [f"--start-system={system}", f"--start-index={titles.index(title)}"]


def record(capture, folder, user):
    """Runs the capture with a user folder: an animation's movie into folder, or a still's one frame (end.png). Returns the
    frames of its nav script's steps, from the log."""
    last = (len(capture.nav) - 1) * STEP + capture.after
    if capture.animation:
        # Ended by the engine: --capture's time limit is for runs at a normal speed, and a movie's is a fraction of it.
        return play(capture, folder, user, ["--write-movie", folder / "f.png", "--quit-after", BOOT + 100 + last], [])
    first = FIRST_STEP
    for _ in range(4):
        steps = play(capture, folder, user, [], still_at(folder, first + last))
        if steps[0] == first:
            return steps
        first = steps[0]
    raise SystemExit(f"{capture.name}: its nav script started on another frame on each of four runs (last {first}).")


def still_at(folder, frame):
    """The app's arguments that save one frame and end the run there."""
    return [f"--capture={folder / 'end.png'}", f"--capture-frame={frame}"]


def play(capture, folder, user, engine_args, app_args):
    """One run of the app. Returns the frames of its nav script's steps."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    result = subprocess.run(
        [str(a) for a in (
            godot(), "--path", REPO / "godot", "--resolution", f"{STILL[0]}x{STILL[1]}", "--fixed-fps", "60", *engine_args, "--",
            f"--user-dir={user}", f"--theme={capture.theme}", "--fake-status=96+/wifi3", f"--boot-frames={BOOT}",
            f"--button-icons={capture.buttons}",
            "--nav-script=" + ",".join(capture.nav), *start_args(capture), *capture.args, *app_args)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = result.stdout + result.stderr
    (folder / "log.txt").write_text(log, encoding="utf-8")
    steps = [(int(m.group(2)), m.group(1)) for m in re.finditer(r"^Nav script: (.*) \(frame (\d+)\)$", log, re.M)]
    if result.returncode != 0 or len(steps) != len(capture.nav):
        raise SystemExit(f"{capture.name}: the run failed (exit {result.returncode}, {len(steps)} of "
                         f"{len(capture.nav)} steps); see {folder / 'log.txt'}.")
    if capture.expect not in steps[-1][1]:
        raise SystemExit(f"{capture.name}: the last step ended on '{steps[-1][1]}', not '{capture.expect}'.")
    for (a, _), (b, _) in zip(steps, steps[1:]):
        if b - a != STEP:
            raise SystemExit(f"{capture.name}: steps {STEP} frames apart expected, got {b - a}.")
    return [frame for frame, _ in steps]


def frames_of(capture, steps):
    """The movie frames an animation is made of."""
    return list(range(steps[capture.start] - capture.lead, steps[-1] + capture.after + 1, EVERY))


def load(folder, n):
    return Image.open(folder / f"f{n:08d}.png").convert("RGB")


def save(capture, folder, steps):
    path = capture.output()
    if not capture.animation:
        Image.open(folder / "end.png").convert("RGB").save(path, quality=90, optimize=True, progressive=True)
    else:
        images = [load(folder, n).resize(ANIMATION, Image.LANCZOS) for n in frames_of(capture, steps)]
        images[0].save(path, save_all=True, append_images=images[1:], duration=round(1000 * EVERY / 60), loop=0,
                       quality=80, method=6)
    print(f"{path.relative_to(REPO)}: {path.stat().st_size / 1024:,.0f} KB", flush=True)


def compare(capture, first, second, steps_a, steps_b):
    """The animation's frames from two runs, as their largest difference (0 to 255) and how many frames differ."""
    worst, differing = 0, 0
    for a, b in zip(frames_of(capture, steps_a), frames_of(capture, steps_b)):
        diff = np.abs(np.asarray(load(first, a), np.int16) - np.asarray(load(second, b), np.int16))
        worst = max(worst, int(diff.max()))
        differing += int(diff.any())
    return worst, differing, len(frames_of(capture, steps_a))


def contact_sheet(captures):
    """Every image, small: an animation as eight of its frames in a row, then the stills, four to a row."""
    font = ImageFont.load_default(size=15)
    rows, stills = [], []
    for capture in captures:
        image = Image.open(capture.output())
        if not capture.animation:
            stills.append((capture.output().name, image.convert("RGB").resize((390, 244))))
            continue
        # The encoder merges a run of identical frames into one, so the length is the frames' durations added up.
        n = image.n_frames
        seconds = 0
        for i in range(n):
            image.seek(i)
            image.load()
            seconds += image.info.get("duration", 0) / 1000
        strip = Image.new("RGB", (8 * 198 - 4, 121), "#202020")
        for j in range(8):
            image.seek(round(j * (n - 1) / 7))
            strip.paste(image.convert("RGB").resize((194, 121)), (j * 198, 0))
        rows.append([(f"{capture.output().name}: {seconds:.1f} s", strip)])
    rows += [stills[i:i + 4] for i in range(0, len(stills), 4)]
    sheet = Image.new("RGB", (8 + 4 * 398, 8 + sum(24 + row[0][1].height + 8 for row in rows)), "#202020")
    draw = ImageDraw.Draw(sheet)
    y = 8
    for row in rows:
        for i, (label, image) in enumerate(row):
            draw.text((8 + i * 398, y + 4), label, fill="#E0E0E0", font=font)
            sheet.paste(image, (8 + i * 398, y + 24))
        y += 24 + row[0][1].height + 8
    sheet.save(WORK / "contact-sheet.jpg", quality=88)
    figures = "".join(f'<figure><img src="../../../docs/readme/{c.output().name}"><figcaption>{c.output().name}'
                      f"</figcaption></figure>\n" for c in captures)
    (WORK / "contact-sheet.html").write_text(
        "<!doctype html><meta charset=utf-8><title>README captures</title><style>body{background:#202020;color:#ddd;"
        "font:14px sans-serif;display:flex;flex-wrap:wrap;gap:12px}img{width:640px}</style>\n" + figures,
        encoding="utf-8")
    print(f"{(WORK / 'contact-sheet.jpg').relative_to(REPO)} and contact-sheet.html beside it", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--only", help="these captures only (names, comma-separated)")
    parser.add_argument("--setup", action="store_true", help="build the capture library again")
    parser.add_argument("--check", action="store_true", help="record each animation twice and compare the frames")
    parser.add_argument("--jobs", type=int, default=3, help="captures recorded at once")
    parser.add_argument("--keep-frames", action="store_true", help=f"keep each run's movie frames in {FRAMES}")
    args = parser.parse_args()
    captures = CAPTURES if not args.only else [c for c in CAPTURES if c.name in args.only.split(",")]
    server = None
    try:
        if args.setup or not (LIBRARY / "library.db").exists():
            setup()
        map_drive()
        OUT.mkdir(parents=True, exist_ok=True)
        server = fake_romm.Server(made_up_releases(), LIBRARY / "media")
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for failure in pool.map(lambda c: make(c, args), captures):
                if failure:
                    raise SystemExit(failure)
        contact_sheet([c for c in CAPTURES if c.output().exists()])
    finally:
        if server:
            server.close()
        unmap_drive()


def make(capture, args):
    """Records and saves one capture (and with --check compares an animation's second run). Returns what went wrong, or None."""
    folder, again = FRAMES / capture.name, FRAMES / (capture.name + "-again")
    try:
        steps = record(capture, folder, user_folder(capture, capture.name))
        save(capture, folder, steps)
        if args.check and capture.animation:
            steps_again = record(capture, again, user_folder(capture, again.name))
            worst, differing, total = compare(capture, folder, again, steps, steps_again)
            print(f"{capture.name}: {differing} of {total} frames differ between two runs (largest difference "
                  f"{worst} of 255; the nav script started on frames {steps[0]} and {steps_again[0]})", flush=True)
    except SystemExit as e:
        return str(e)
    if not args.keep_frames:
        for done in (folder, again, USERS / folder.name, USERS / again.name):
            shutil.rmtree(done, ignore_errors=True)
    return None


if __name__ == "__main__":
    main()
