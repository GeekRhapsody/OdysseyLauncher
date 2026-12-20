#!/usr/bin/env bash
# Writes the test discs TitleIdPs2Tests reads into tests/Launcher.Core.Tests/Launching/Discs/ (R6): one made-up PS2 disc
# (no game's data: a SYSTEM.CNF naming SLUS_209.46, a boot file of seeded random bytes and a file of zeros, so the
# compressors leave some blocks whole and repeat others) in every format PCSX2 reads and the launcher reads the serial
# of: the ISO, gzip, CSO v1 and v2 and ZSO (maxcso), a MODE2/2352 BIN/CUE, DVD CHDs with each of chdman's codecs
# (lzma, zlib, huff, zstd, and its default list), CD CHDs (cdlz, cdzl, cdzs) and a DVD CHD that needs a parent.
# chdman is Ubuntu's mame-tools; maxcso is built from its tagged source (it isn't packaged), into the Linux tools'
# cache. They only make test data: nothing of theirs ships. The files are committed: run this only to change them.
#
#   wsl -d OdysseyLinux -u root --exec bash tools/linux/make-test-discs.sh
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=common.sh
source "$here/common.sh"
out="$(cd "$here/../.." && pwd)/tests/Launcher.Core.Tests/Launching/Discs"
MAXCSO_VERSION=1.13.0
maxcso="$TOOLS_DIR/maxcso-$MAXCSO_VERSION/maxcso"

sudo_if_needed() { if [ "$(id -u)" -eq 0 ]; then "$@"; else sudo "$@"; fi; }
if ! command -v chdman > /dev/null || ! command -v genisoimage > /dev/null || ! dpkg -s liblz4-dev libuv1-dev zlib1g-dev > /dev/null 2>&1; then
    sudo_if_needed env DEBIAN_FRONTEND=noninteractive apt-get update -qq
    sudo_if_needed env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mame-tools genisoimage build-essential pkg-config liblz4-dev libuv1-dev zlib1g-dev > /dev/null
fi

if [ ! -x "$maxcso" ]; then
    mkdir -p "$TOOLS_DIR"
    curl -fsSL "https://github.com/unknownbrackets/maxcso/archive/refs/tags/v$MAXCSO_VERSION.tar.gz" | tar -xz -C "$TOOLS_DIR"
    make -s -C "$TOOLS_DIR/maxcso-$MAXCSO_VERSION" > /dev/null 2>&1
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/disc" "$out"
printf 'BOOT2 = cdrom0:\\SLUS_209.46;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n' > "$work/disc/SYSTEM.CNF"
python3 -c 'import random,sys; random.seed(7); sys.stdout.buffer.write(bytes(random.getrandbits(8) for _ in range(32768)))' > "$work/disc/SLUS_209.46"
head -c 65536 /dev/zero > "$work/disc/ZEROS.BIN"
touch -d '2001-02-03 04:05:06 UTC' "$work/disc/"*
genisoimage -quiet -iso-level 1 -V ODYSSEY_TEST -sysid PLAYSTATION -o "$out/game.iso" "$work/disc"

gzip -9 -n -c "$out/game.iso" > "$out/game.iso.gz"
"$maxcso" --quiet --format=cso1 -o "$out/game.cso" "$out/game.iso"
# Version 2 with LZ4 only, so its blocks are LZ4 (the index's high bit) or whole.
"$maxcso" --quiet --format=cso2 --only-lz4 -o "$out/game-v2.cso" "$out/game.iso"
"$maxcso" --quiet --format=zso -o "$out/game.zso" "$out/game.iso"

# MODE2/2352: each 2048-byte sector after a sync pattern, its address (BCD minutes, seconds and frames from 00:02:00)
# and a Form 1 subheader; EDC and ECC left zero, which chdman stores as they are.
python3 - "$out/game.iso" "$out/game.bin" << 'EOF'
import sys
data = open(sys.argv[1], 'rb').read()
bcd = lambda v: (v // 10) * 16 + v % 10
with open(sys.argv[2], 'wb') as out:
    for lba in range(len(data) // 2048):
        m, rest = divmod(lba + 150, 75 * 60)
        s, f = divmod(rest, 75)
        out.write(b'\x00' + b'\xff' * 10 + b'\x00' + bytes([bcd(m), bcd(s), bcd(f), 2]) + b'\x00\x00\x08\x00' * 2)
        out.write(data[lba * 2048:(lba + 1) * 2048] + bytes(280))
EOF
printf 'FILE "game.bin" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n' > "$out/game.cue"

for codec in lzma zlib huff zstd; do
    chdman createdvd -f -i "$out/game.iso" -o "$out/dvd-$codec.chd" -c "$codec" > /dev/null
done
chdman createdvd -f -i "$out/game.iso" -o "$out/dvd-default.chd" > /dev/null
chdman createdvd -f -i "$out/game.iso" -o "$out/dvd-child.chd" -op "$out/dvd-lzma.chd" > /dev/null
for codec in cdlz cdzl cdzs; do
    chdman createcd -f -i "$out/game.cue" -o "$out/cd-$codec.chd" -c "$codec" > /dev/null
done

for file in "$out"/*.chd; do
    echo "$(basename "$file"): $(chdman info -i "$file" | grep -E 'Compression|Hunk Size' | tr -s ' ' | tr '\n' ' ')"
done
ls -l "$out"
