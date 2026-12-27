#!/usr/bin/env bash
# Writes the CHDs RaDiscHasherTests reads into tests/Launcher.Core.Tests/Launching/Discs/ (docs/ARCHITECTURE.md A5
# "RetroAchievements"), made up like make-test-discs.sh's, whose game.bin it uses, with Ubuntu's chdman (mame-tools).
# The files are committed: run this only to change them, then put the hashes it prints in the tests.
#
#   wsl -d OdysseyLinux -u root --exec bash tools/linux/make-test-tracks.sh
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="$(cd "$here/../.." && pwd)/tests/Launcher.Core.Tests/Launching/Discs"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
chd() { chdman "$1" -f "${@:2}" > /dev/null 2>&1 || { echo "error: chdman $*" >&2; exit 1; }; }

# The same track, said to be MODE1: some dumps' cue sheets are wrong (RaDiscHasherTests, A5 "RetroAchievements").
printf 'FILE "%s" BINARY\r\n  TRACK 01 MODE1/2352\r\n    INDEX 01 00:00:00\r\n' game.bin > "$work/mode1.cue"
cp "$out/game.bin" "$work/game.bin"
chd createcd -i "$work/mode1.cue" -o "$out/cd-mode1.chd"

# What the launcher hashes for RetroAchievements: sectors FLAC compresses (a slow wave with a little noise, silence and a
# ramp, in 16-bit samples of each byte order), a PC Engine CD whose data follows an audio track, and a GD-ROM. Their
# hashes, worked out here on their own, are printed: they're in RaDiscHasherTests.
python3 - "$work" << 'EOF'
import hashlib, math, random, struct, sys
work = sys.argv[1]
random.seed(11)

def raw(data, first, mode=1):
    bcd = lambda v: (v // 10) * 16 + v % 10
    out = bytearray()
    for i in range(len(data) // 2048):
        m, rest = divmod(first + i + 150, 75 * 60)
        s, f = divmod(rest, 75)
        out += b'\x00' + b'\xff' * 10 + b'\x00' + bytes([bcd(m), bcd(s), bcd(f), mode]) + data[i * 2048:(i + 1) * 2048] + bytes(288)
    return bytes(out)

def wave(count, order):
    samples = []
    for i in range(count):
        part = i * 6 // count
        left = int(9000 * math.sin(i / 40)) + random.randint(-6, 6)
        pair = [(left, left + random.randint(-3, 3)), (left, int(4000 * math.sin(i / 23))), (0, 0), (i % 30000 - 15000, 15000 - i % 30000),
                ((left // 16) * 16, (left // 8) * 8), (random.randint(-32768, 32767), 77)][part]
        samples += [max(-32768, min(32767, v)) for v in pair]
    return struct.pack(f'{order}{len(samples)}h', *samples)

little = wave(24576, '<')
open(f'{work}/wave.iso', 'wb').write(little)
print('wave', hashlib.md5(little).hexdigest())

program = bytes(random.getrandbits(8) & 0x3F for _ in range(3 * 2048))
header = bytearray(2048)
header[0:4] = bytes([0, 0, 2, 3])
header[32:55] = b'PC Engine CD-ROM SYSTEM'
header[106:128] = b'MADE UP GAME          '
data = bytes(2048) + bytes(header) + program + bytes(2048 * 3)
open(f'{work}/pce1.bin', 'wb').write(wave(588 * 10, '<'))
open(f'{work}/pce2.bin', 'wb').write(raw(data, 160))
open(f'{work}/pce.cue', 'w').write('FILE "pce1.bin" BINARY\n  TRACK 01 AUDIO\n    INDEX 01 00:00:00\nFILE "pce2.bin" BINARY\n  TRACK 02 MODE1/2352\n    INDEX 00 00:00:00\n    INDEX 01 00:00:01\n')
# The track starts a frame into its file, so the disc's first sector is the file's second.
shifted = bytes(2048) + data
open(f'{work}/pce2.bin', 'wb').write(raw(shifted, 160))
print('pce', hashlib.md5(bytes(header[106:128]) + program).hexdigest())

boot = bytes(random.getrandbits(8) & 0x1F for _ in range(5000))
ip = b'SEGA SEGAKATANA SEGA ENTERPRISES'.ljust(96) + b'1ST_READ.BIN    '.ljust(160)
image = bytearray(24 * 2048)
image[0:256] = ip
def record(name, sector, size, flags):
    r = bytearray(33 + len(name) + (1 - len(name) % 2))
    r[0], r[25], r[32] = len(r), flags, len(name)
    r[2:10] = struct.pack('<I', sector) + struct.pack('>I', sector)
    r[10:18] = struct.pack('<I', size) + struct.pack('>I', size)
    r[33:33 + len(name)] = name
    return bytes(r)
image[16 * 2048:16 * 2048 + 6] = b'\x01CD001'
image[16 * 2048 + 156:16 * 2048 + 190] = record(b'\x00', 45017, 2048, 2)
files = record(b'1ST_READ.BIN;1', 45018, len(boot), 0)
image[17 * 2048:17 * 2048 + len(files)] = files
image[18 * 2048:18 * 2048 + len(boot)] = boot
open(f'{work}/gd1.bin', 'wb').write(raw(bytes(2048 * 302), 0))
open(f'{work}/gd2.raw', 'wb').write(bytes(2352 * 301))
open(f'{work}/gd3.bin', 'wb').write(raw(bytes(image), 45000))
open(f'{work}/gd.gdi', 'w').write('3\n1 0 4 2352 gd1.bin 0\n2 452 0 2352 gd2.raw 0\n3 45000 4 2352 gd3.bin 0\n')
print('gd', hashlib.md5(ip + boot).hexdigest())
EOF
chd createdvd -i "$work/wave.iso" -o "$out/wave-dvd-flac.chd" -c flac
printf 'FILE "wave.iso" BINARY\n  TRACK 01 MODE1/2048\n    INDEX 01 00:00:00\n' > "$work/wave.cue"
cd "$work"
chd createcd -i wave.cue -o "$out/wave-cd-cdfl.chd" -c cdfl
chd createcd -i pce.cue -o "$out/pce.chd"
chd createcd -i gd.gdi -o "$out/gd.chd"
