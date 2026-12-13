"""Writes src/Launcher.Core/Defaults/firmware.retroarch.toml: the firmware each RetroArch core a built-in emulator
profile uses expects (F1; docs/ARCHITECTURE.md A5, "Firmware").

Its only sources are MIT-licensed (the owner's decision, 2026-12-13): libretro's core info files (each core's
firmware: its path in RetroArch's system folder, its description, whether it's optional, and MD5s in its notes) and
libretro's docs (each core's page's BIOS table, for MD5s the notes lack). Batocera's, RetroBat's, RomM's and other
lists aren't read: their licences would bind the data.

    python tools/firmware-list/make_firmware_list.py <libretro-core-info clone> <libretro docs clone>

Standard library only; deterministic (the same clones give the same file). Prints what it found and what it didn't.
"""

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULTS = os.path.join(ROOT, "src", "Launcher.Core", "Defaults")
PROFILES = [os.path.join(DEFAULTS, "emulators.windows.toml"), os.path.join(DEFAULTS, "emulators.linux.toml")]
OUT = os.path.join(DEFAULTS, "firmware.retroarch.toml")

CORE = re.compile(r'^\s*core\s*=\s*"[^"]*/([^/"]+)_libretro\.(?:dll|so|dylib)"', re.MULTILINE)
INFO_LINE = re.compile(r'^\s*([A-Za-z0-9_]+)\s*=\s*(?:"(.*)"|(\S+))\s*$')
NOTE_MD5 = re.compile(r"\(!\)\s*([^|]+?)\s*\(md5\):\s*([0-9a-fA-F]{32})")
TITLE = re.compile(r"^# .*\(([^()]+)\)\s*$", re.MULTILINE)
TABLE_ROW = re.compile(r"^\|\s*`?([^|`]+?)`?\s*\|[^|]*\|\s*`?([0-9a-fA-F]{32})`?\s*\|", re.MULTILINE)
BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


def cores_used():
    """The core of every built-in profile, by its file's stem (mednafen_psx_hw), on Windows and Linux."""
    stems = set()
    for path in PROFILES:
        with open(path, encoding="utf-8") as f:
            stems.update(CORE.findall(f.read()))
    return sorted(stems)


def read_info(path):
    values = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = INFO_LINE.match(line)
            if m:
                values[m.group(1)] = m.group(2) if m.group(2) is not None else m.group(3)
    return values


def docs_md5s(docs):
    """libretro's docs: each page's BIOS table's MD5s by file name (lower case), keyed by the core's name in its title."""
    by_core = {}
    library = os.path.join(docs, "docs", "library")
    for name in sorted(os.listdir(library)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(library, name), encoding="utf-8", errors="replace") as f:
            text = f.read()
        title = TITLE.search(text)
        if not title:
            continue
        md5s = by_core.setdefault(title.group(1).strip(), {})
        for file_name, md5 in TABLE_ROW.findall(text):
            md5s.setdefault(os.path.basename(file_name.strip()).lower(), set()).add(md5.lower())
    return by_core


def files_of(info, docs):
    """A core's firmware entries, in the info file's order, each with the MD5s its notes or docs give."""
    count = int(info.get("firmware_count", "0") or 0)
    md5s = {}
    for file_name, md5 in NOTE_MD5.findall(info.get("notes", "")):
        md5s.setdefault(os.path.basename(file_name.strip()).lower(), set()).add(md5.lower())
    for file_name, found in docs.get(info.get("corename", ""), {}).items():
        md5s.setdefault(file_name, set()).update(found)
    files = []
    for i in range(count):
        path = info.get(f"firmware{i}_path", "").strip().replace("\\", "/")
        if not path:
            continue
        base = os.path.basename(path).lower()
        files.append({
            "path": path,
            "desc": info.get(f"firmware{i}_desc", "").strip(),
            "required": info.get(f"firmware{i}_opt", "true").strip().lower() == "false",
            # A path with no extension is a folder the core reads (PCSX2's "pcsx2/bios"): any file in it counts.
            "folder": "." not in base,
            "md5": sorted(md5s.get(base, ())),
        })
    return files


def toml_string(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def notice(repo):
    """The repository's licence, as comment lines: MIT asks for it in every copy, and this file is embedded in the app."""
    name = "COPYING" if os.path.exists(os.path.join(repo, "COPYING")) else "LICENSE"
    with open(os.path.join(repo, name), encoding="utf-8") as f:
        text = f.read().strip()
    if not text.startswith("MIT License"):
        raise SystemExit(f"{repo}: {name} isn't the MIT licence any more: check it before using the data")
    return [("# " + line).rstrip() for line in text.splitlines()]


def commit(repo):
    return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    core_info, docs_repo = argv[1], argv[2]
    docs = docs_md5s(docs_repo)
    lines = [
        "# The firmware each RetroArch core a built-in emulator profile uses expects (F1; docs/ARCHITECTURE.md A5,",
        "# \"Firmware\"), by the core's file's stem: its path in RetroArch's system folder, whether it's required, and the",
        "# MD5s libretro gives (none: any file of that name counts). Written by tools/firmware-list/make_firmware_list.py",
        "# from libretro's core info files and docs, whose licences follow; don't edit it by hand: run the tool. The",
        "# standalone emulators' firmware is in firmware.toml.",
        "#",
        f"# libretro-core-info {commit(core_info)}:",
    ]
    lines += notice(core_info)
    lines += ["#", f"# libretro/docs {commit(docs_repo)}:"]
    lines += notice(docs_repo)
    lines.append("")
    used = cores_used()
    without_info, with_files, entries, with_md5 = [], 0, 0, 0
    for stem in used:
        path = os.path.join(core_info, f"{stem}_libretro.info")
        if not os.path.exists(path):
            without_info.append(stem)
            continue
        files = files_of(read_info(path), docs)
        if not files:
            continue
        if not BARE_KEY.match(stem):
            raise SystemExit(f"{stem}: not a bare TOML key")
        with_files += 1
        for f in files:
            entries += 1
            with_md5 += 1 if f["md5"] else 0
            lines.append(f"[[cores.{stem}.files]]")
            lines.append(f"path = {toml_string(f['path'])}")
            if f["desc"]:
                lines.append(f"desc = {toml_string(f['desc'])}")
            lines.append(f"required = {'true' if f['required'] else 'false'}")
            if f["folder"]:
                lines.append("folder = true")
            if f["md5"]:
                lines.append("md5 = [" + ", ".join(toml_string(m) for m in f["md5"]) + "]")
            lines.append("")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines).rstrip("\n") + "\n")
    print(f"{len(used)} cores used; {with_files} with firmware: {entries} files, {with_md5} with an MD5.")
    if without_info:
        print("No core info file: " + ", ".join(without_info))
    print(f"Wrote {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
