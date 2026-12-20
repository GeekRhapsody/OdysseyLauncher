"""Writes the age rating marks a game's screen shows (godot/ratings/<board>/<rating>.png; docs/ARCHITECTURE.md A4,
"Age ratings") from Wikimedia Commons' SVGs of the boards' marks, only those Commons lists as public domain (the owner's
decision, 2026-12-20: the real marks, never one under another licence). Every rating has one (checked 2026-12-20); a
rating with no source in SOURCES stops the script.

Every board and rating is Core's (src/Launcher.Core/Library/AgeRatings.cs, BOARDS here: keep the two the same;
AgeRatingsTests checks every one has its mark). The launcher loads them as <board>/<rating>.png.

Godot rasterises SVGs with ThorVG, which may not draw an SVG's live text, so each mark is rendered here with
ImageMagick's librsvg, cropped to what it shows and scaled to HEIGHT pixels high: the screen shows it 56 high at the
UI's 1280x800, so this is enough for a 4K window at the large UI size. PNG, lossless; the .import files (mipmaps on,
lossless) are written for the ones missing, then `godot --headless --path godot --import` fills them in.

    python tools/age-ratings/prepare.py --download <folder>   # fetches the SVGs from Commons into <folder> (untracked)
    python tools/age-ratings/prepare.py <folder>              # writes godot/ratings/ and its README.md

Needs Pillow, and ImageMagick (magick) with its librsvg delegate. The same on every run.
"""

import hashlib
import io
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

TARGET = os.path.join('godot', 'ratings')
HEIGHT = 192
RENDER_DENSITY = 600    # dots per inch librsvg renders at, before the crop and scale (every mark is a few cm high)
ALPHA_THRESHOLD = 4     # alpha at or below this counts as empty when cropping
UPLOADS = 'https://upload.wikimedia.org/wikipedia/commons/'

# Each board's ratings, as Core's AgeRatings writes them.
BOARDS = {
    'pegi': ['3', '7', '12', '16', '18'],
    'esrb': ['EC', 'E', 'E10', 'T', 'M', 'AO'],
    'cero': ['A', 'B', 'C', 'D', 'Z'],
    'usk': ['0', '6', '12', '16', '18'],
    'acb': ['G', 'PG', 'M', 'MA15', 'R18', 'RC'],
    'classind': ['L', '10', '12', '14', '16', '18'],
    'grac': ['ALL', '12', '15', '18'],
}

# Commons' file for each mark, each listed there as public domain (checked 2026-12-20, its file page's licence).
SOURCES = {
    ('pegi', '3'): 'PEGI_3.svg',
    ('pegi', '7'): 'PEGI_7.svg',
    ('pegi', '12'): 'PEGI_12.svg',
    ('pegi', '16'): 'PEGI_16.svg',
    ('pegi', '18'): 'PEGI_18.svg',
    ('esrb', 'EC'): 'ESRB_2013_Early_Childhood.svg',
    ('esrb', 'E'): 'ESRB_2013_Everyone.svg',
    ('esrb', 'E10'): 'ESRB_2013_Everyone_10+.svg',
    ('esrb', 'T'): 'ESRB_2013_Teen.svg',
    ('esrb', 'M'): 'ESRB_2013_Mature.svg',
    ('esrb', 'AO'): 'ESRB_2013_Adults_Only_18+.svg',
    ('cero', 'A'): 'CERO_A.svg',
    ('cero', 'B'): 'CERO_B.svg',
    ('cero', 'C'): 'CERO_C.svg',
    ('cero', 'D'): 'CERO_D.svg',
    ('cero', 'Z'): 'CERO_Z.svg',
    ('usk', '0'): 'USK_0.svg',
    ('usk', '6'): 'USK_6.svg',
    ('usk', '12'): 'USK_12.svg',
    ('usk', '16'): 'USK_16.svg',
    ('usk', '18'): 'USK_18.svg',
    ('classind', 'L'): 'Classificação_Indicativa_Livre.svg',
    ('classind', '10'): 'Classificação_Indicativa_10_anos.svg',
    ('classind', '12'): 'Classificação_Indicativa_12_anos.svg',
    ('classind', '14'): 'Classificação_Indicativa_14_anos.svg',
    ('classind', '16'): 'Classificação_Indicativa_16_anos.svg',
    ('classind', '18'): 'Classificação_Indicativa_18_anos.svg',
    ('acb', 'G'): 'Australian_Classification_General_(G).svg',
    ('acb', 'PG'): 'Australian_Classification_Parental_Guidance_(PG).svg',
    ('acb', 'M'): 'Australian_Classification_Mature_(M).svg',
    ('acb', 'MA15'): 'Australian_Classification_Mature_Accompanied_(MA_15+).svg',
    ('acb', 'R18'): 'Australian_Classification_Restricted_18+_(R_18+).svg',
    ('acb', 'RC'): 'Australian_Classification_Refused_Classification_(RC).svg',
    ('grac', 'ALL'): 'GRAC_All_(전체이용가).svg',
    ('grac', '12'): 'GRAC_12_(12세이용가).svg',
    ('grac', '15'): 'GRAC_15_(15세이용가).svg',
    ('grac', '18'): 'GRAC_18_(18청소년이용불가).svg',
}

IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=0
mipmaps/generate=true
mipmaps/limit=-1
process/fix_alpha_border=true
"""


def download(folder):
    os.makedirs(folder, exist_ok=True)
    for name in SOURCES.values():
        path = os.path.join(folder, name)
        if os.path.exists(path):
            continue
        # Commons' own path for the file, from its name's MD5, so there's no redirect to follow.
        digest = hashlib.md5(name.encode('utf-8')).hexdigest()
        url = f'{UPLOADS}{digest[0]}/{digest[:2]}/{urllib.parse.quote(name)}'
        request = urllib.request.Request(url, headers={'User-Agent': 'age-ratings-prepare/1.0'})
        for wait in (60, 120, 300, None):
            try:
                with urllib.request.urlopen(request, timeout=60) as reply:
                    data = reply.read()
                break
            except urllib.error.HTTPError as e:
                # Commons answers 429 to a script that goes too fast: wait, then ask again.
                if e.code != 429 or wait is None:
                    raise
                time.sleep(wait)
        with open(path, 'wb') as out:
            out.write(data)
        print('downloaded', name)
        time.sleep(5)


def fit(image):
    """Cropped to what it shows, then HEIGHT high."""
    box = image.getchannel('A').point(lambda a: 255 if a > ALPHA_THRESHOLD else 0).getbbox() or (0, 0, *image.size)
    image = image.crop(box)
    return image.resize((max(1, round(image.width * HEIGHT / image.height)), HEIGHT), Image.LANCZOS)


def render(path):
    png = subprocess.run(['magick', '-background', 'none', '-density', str(RENDER_DENSITY), f'svg:{path}', 'png:-'],
                         check=True, capture_output=True).stdout
    return fit(Image.open(io.BytesIO(png)).convert('RGBA'))


def main(folder):
    missing = [f'{board}/{rating}' for board, ratings in BOARDS.items() for rating in ratings if (board, rating) not in SOURCES]
    if missing:
        sys.exit('no source for ' + ', '.join(missing))
    absent = [name for name in SOURCES.values() if not os.path.exists(os.path.join(folder, name))]
    if absent:
        sys.exit(f'not in {folder} (run --download first): ' + ', '.join(absent))
    lines = ['# Age rating marks', '',
             'Written by `tools/age-ratings/prepare.py`, not by hand: what a game\'s screen shows for its age ratings',
             '(docs/ARCHITECTURE.md A4, "Age ratings"). Each is its board\'s official mark, from Wikimedia Commons, listed there',
             'as public domain (checked 2026-12-20), rendered and cropped. The marks are their boards\' trademarks.', '',
             '| Mark | Source |', '|---|---|']
    for board, ratings in BOARDS.items():
        os.makedirs(os.path.join(TARGET, board), exist_ok=True)
        for rating in ratings:
            name = SOURCES[(board, rating)]
            out = os.path.join(TARGET, board, rating + '.png')
            render(os.path.join(folder, name)).save(out, 'PNG', optimize=True)
            page = 'https://commons.wikimedia.org/wiki/File:' + urllib.parse.quote(name)
            lines.append(f'| `{board}/{rating}.png` | [{name}]({page}), public domain |')
            if not os.path.exists(out + '.import'):
                with open(out + '.import', 'w', encoding='utf-8', newline='\n') as f:
                    f.write(IMPORT)
    with open(os.path.join(TARGET, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'{len(SOURCES)} marks written to {TARGET}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')   # GRAC's file names are Korean; Windows' console isn't UTF-8
    args = sys.argv[1:]
    if args[:1] == ['--download'] and len(args) == 2:
        download(args[1])
    elif len(args) == 1:
        main(args[0])
    else:
        sys.exit(__doc__)
