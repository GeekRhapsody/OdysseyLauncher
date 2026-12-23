# Made-up games

Art for the README's captures (`docs/readme/`), so that no real game's art is shown: invented games with their covers,
backs, spines, cartridge labels, logos and screenshots, in a portable user folder the app runs with. Every name,
company, character and picture is made up (docs/ARCHITECTURE.md, decisions log, 2026-10-25).

The paintings (each game's key art and its screens) come from Codex's image tool. Everything else is drawn by these
scripts from the paintings, the same on every run: the logos, each system's packaging, the HUDs and every word.

## What there is

78 game concepts and 100 releases: 24 Mega Drive, 15 SNES, 15 N64, 23 arcade, 20 PS2, and one each on the PlayStation,
the Dreamcast and the PSP (for the Console theme's All games card, tools/console-models/all_games_layout.py). A concept can come out on
several systems (Stormfist is on four), each release with its own box. The arcade spans its eras: five early-1980s 8-bit
games, sixteen of the 1990s, a late-1990s 3D fighter and a 2010s HD one. The PS2's are of 2001 to 2005: three
role-playing games, a first-person shooter, two ninja games and two samurai ones among them. Six are jokes, played straight on the box: Professor Crumpet's
Emergency Dentistry, Moose Control Tower, Flat-Pack Fury, Orderly Queue 64, Operation Breadcrumb and Kettle of Destiny.
To list them all:

```powershell
python -c "import tomllib; [print(g['id'], g['genre'], [v['system'] for v in g['versions']]) for g in tomllib.load(open('tools/made-up-games/games.toml','rb'))['games']]"
```

| System | Cover | Back | Spine | Label | Screenshot | The app's template |
|---|---|---|---|---|---|---|
| Mega Drive | 968 × 1360 | 962 × 1360 | 192 × 1360 | 1036 × 700 | 320 × 224 | `megadrive_clamshell` |
| SNES | 1360 × 994 | 1360 × 994 | 1360 × 194 (top) | 1120 × 700 | 256 × 224 | `snes_box_horizontal` |
| N64 | 1360 × 994 | 1360 × 994 | 1360 × 194 (top) | 1085 × 700 | 320 × 240 | `generic_box_top_spine` |
| PlayStation | 1360 × 1360 | 1530 × 1360 | 130 × 1360 | 1200 × 1200 (the disc) | 320 × 240 | `psx_jewel_case` |
| Dreamcast | 1360 × 1360 | 1568 × 1360 | 174 × 1360 | 1200 × 1200 (the disc) | 640 × 480 | `dreamcast_jewel_case` |
| PSP | 796 × 1360 | 796 × 1360 | 118 × 1360 | 1200 × 1200 (the disc) | 480 × 272 | `psp_clamshell` |
| Arcade | | | | | 320 × 224 (224 × 288 vertical); 8-bit 256 × 224 (224 × 288); 3D 640 × 480; HD 1280 × 720 | `arcade_cabinet` (the logo on the marquee) |
| PS2 | 972 × 1360 | 966 × 1360 | 110 × 1360 | 1200 × 1200 (the disc) | 640 × 448 | `ps2_clamshell` |

Every release also has a logo (a transparent PNG). The box sizes are twice ScreenScraper's scans, so the art fits the
templates' faces without cropping. Covers, backs, spines and labels are JPEGs, except a disc's label (the PS2's, the PlayStation's, the Dreamcast's, the PSP's), a round PNG
with its corners and hole transparent; logos and screenshots PNGs. Every release with key art also has a hero, a
1920 × 1080 JPEG cut from it (16:9, as ScreenScraper's fan art and LaunchBox's backgrounds are), which the Showcase
layout fills the screen with. Not made: videos and manuals.

## The process

1. **Describe the game** in [games.toml](games.toml): its details, its box copy, its logo, its releases and two kinds
   of prompt (below).
2. **Paint** what's missing: `python tools/made-up-games/codex_art.py` (`--dry-run` lists the runs first). The
   paintings go to `artifacts/made-up-games/paintings/<game>/`, each with its prompt beside it.
3. **Look at every painting** (below, "Rules"). Repaint any that fails.
4. **Make** every piece: `python tools/made-up-games/make_games.py` (about two and a half minutes for all 100). It writes the library and
   the review sheets.
5. **Review** `artifacts/made-up-games/sheets/<system>-<kind>.jpg` (every game's piece of one kind side by side).
6. **Bring them into the app**, once, from the repo root (the library's `README.txt` has the exact lines):
   ```powershell
   .\tools\scrape-cli\bin\Debug\net10.0\odyssey-scrape.exe --user-dir=$PWD\artifacts\made-up-games\library scan
   .\tools\scrape-cli\bin\Debug\net10.0\odyssey-scrape.exe --user-dir=$PWD\artifacts\made-up-games\library import-gamelist megadrive
   ```
   and `import-gamelist` for `snes`, `n64`, `arcade`, `ps2`, `psx`, `dreamcast` and `psp` too. Run `scan` again after making new pieces.
7. **Capture** the README's images: `python tools/made-up-games/readme_captures.py` (leave the machine alone while it
   runs: about a minute for the stills and six for the animations; `--setup` takes minutes more, most of them baking
   textures the first time). It copies the library into `artifacts/made-up-games/readme/library/` with empty ROMs for 20 more systems
   (named after these games, so the systems screen shows their cards; no capture enters them), four profiles with
   built-in avatars (`PROFILES`), a few favourites and plays, and one game's saves, savestates and kept copies with
   their RomM records (`SAVES`), so every screen has something to show without launching anything. It maps that folder
   to `R:` while it runs (the screens show `R:\ROMs\megadrive`, not a path with your user name), and records the
   captures three at a time (`--jobs`), each in a user folder of its own over the same ROMs, media and saves. Each runs
   at `--fixed-fps 60`, driven by `--nav-script`, with
   `--boot-frames=90` so that boot lasts the same number of frames on every run, and `--button-icons` so that the hints
   show Xbox or PlayStation buttons (`buttons` in `CAPTURES`), not the keyboard's keys the nav script's presses would.
   A still is the one frame `--capture` saves (a 1280 × 800 JPEG), counted from the nav script's first step, whose frame
   the log gives. An animation is recorded in Godot's movie mode (`--write-movie`, a PNG a frame) and cut to every fourth
   frame (a 720 × 450 WebP at 15 fps); it hides the clock, which shows the time of the run. The script writes
   `docs/readme/` and a contact sheet (`artifacts/made-up-games/readme/contact-sheet.jpg`, and `contact-sheet.html`,
   which plays the animations).

   The RomM captures (`romm=True`) connect to a made-up RomM server, `fake_romm.py`, which the script runs on this
   computer alone: it answers the launcher's checks and syncs from `games.toml` and serves the library's art. It has
   every game; those in `ON_ROMM` have no file in the capture library, so they show as "On RomM".

   `--only=<name>,...` makes only those; `--check` records each animation twice and compares the frames; `--setup`
   builds its library again (after `make_games.py`). What each capture shows is `CAPTURES` in the script, which names the
   game a capture starts on, so adding games doesn't move it. A single
   capture by hand (CLAUDE.md, "Debug facilities"), for example:
   ```powershell
   $lib = "$PWD\artifacts\made-up-games\library"
   godot --path godot --resolution 1280x800 --fixed-fps 60 -- "--user-dir=$lib" --start-system=megadrive "--capture=$PWD\artifacts\made-up-games\captures\megadrive.png" --capture-frame=240
   godot --path godot --resolution 1280x800 --fixed-fps 60 -- "--user-dir=$lib" --start-system=megadrive --start-index=3 --nav-script=zoom,wait,turn,turn,turn,turn,wait "--capture=$PWD\artifacts\made-up-games\captures\inspect.png" --capture-frame=215
   godot --path godot --resolution 1280x800 --fixed-fps 60 -- "--user-dir=$lib" --start-system=n64 --start-index=11 --open=details "--capture=$PWD\artifacts\made-up-games\captures\details.png" --capture-frame=150
   ```

`import-gamelist` never overwrites what's there, so after changing a game's details, delete
`artifacts/made-up-games/library/` and make, scan and import again. `make_games.py --games=<id>,...` makes only those
games' pieces again; a full run starts from a clean `media/` and `ROMs/`.

## Asking for more

**More games for a system.** Add `[[games]]` entries: look at the current mix first (the list above) and fill gaps in
genre, colour and publisher, so a grid of covers looks like a varied shelf. Check each title with a web search. Then
paint, look, make, scan, import, capture.

**An existing game on another system.** Add a release to its `versions`. If that system's screens look different
(an N64 version of a 16-bit game), add the look's prompt to its `[games.screens]`. A "64" version usually changes its
`title` ("Apex Circuit 64") and its `logo` (the same with `badge = "64"`).

**A new system.**
1. Find its id (ES-DE's folder name, `src/Launcher.Core/Defaults/systems.toml`) and its game template
   (`[systems.<id>] game_template` in `godot/themes/memory-card/theme.toml`), and the template's faces' proportions
   (`godot/src/Tools/BoxTemplateGenerator.cs`, or the model's script in `tools/console-models/`, sized from
   ScreenScraper's scans).
2. Study its real PAL boxes: contact sheets of `S:\[media]\<id>\covers`, `backcovers` and `spines` (the names with
   "Europe"). Note where the bands, the platform's logo, the seal and the publisher go. Copy the layout, never a mark.
3. `boxes.py`: its sizes in `FORMATS`, and a branch for it in `cover()`, `back()`, `spine()` and `label()`.
4. `screens.py`: its resolution in `NATIVE`, and its palette in `native()` (bits a channel, colours on screen).
5. `codex_art.py`: its place in `PRIORITY`, and, if its screens look like no other system's, a look in `LOOKS` (how the
   grid's panels are described) and in `look_of()`.
6. `make_games.py`: its ROM extension in `ROM_EXTENSIONS`, its place in `SYSTEMS`, and which pieces it gets (`make()`:
   an arcade game gets a logo and a screenshot only).
7. Add games, then the CLAUDE.md row and this file.

**A kind of art**: `make()` makes it, `FOLDERS` and `EXTENSIONS` name its folder (the app's names:
`MediaKinds.FolderOf` in `src/Launcher.Core/Media/MediaKinds.cs`) and its format, as for the hero
(`boxes.crop(art, 1920, 1080, focus)`).

## games.toml

A concept's keys:

| Key | What |
|---|---|
| `id` | The paintings' folder name. |
| `title`, `genre`, `developer`, `publisher`, `players`, `rating` (0 to 1), `age` | The details. The ROM's name is the title with `: ` as ` - ` and ` (Europe)`. |
| `description`, `features` | The back's copy and the details' description: about three sentences in UK English, and three short features. |
| `logo` | `{ style, title, subtitle, badge, ...the style's options }` (below). |
| `dialogue` | The dialogue window's text, for `hud = "dialogue"`. |
| `versions` | The releases (below). |
| `keyart` | The key art's prompt: every release's cover and label are cut from it. It says its shape: "Landscape, 3:2", with the subject in the middle third, so a Mega Drive cover can be cut from it too; or "Portrait, 2:3" for a game only on portrait boxes (every PS2 game so far). Arcade-only games have none. |
| `[games.screens]` | A screen prompt per look: `16bit` (Mega Drive, SNES, an arcade game ported from them), `n64`, `arcade` (an arcade-only game), `arcade_v` (a vertical one), `arcade8` and `arcade8_v` (an early-1980s 8-bit game, horizontal or vertical: 3-3-2 colour, 16 on screen, the painting cut to the 4:3 or 3:4 the monitor showed and squeezed into the board's pixels), `arcade3d` (a late-1990s 3D game at 640 × 480), `arcade_hd` (a 2010s one at 1280 × 720) `ps2` (an early-2000s 3D game at 640 × 448: 24-bit colour, softened down the screen as the console's flicker filter did), `psx` (a late-1990s 3D game at 320 × 240: a 16-bit frame buffer, dithered), `dreamcast` (a 1999-2001 one at 640 × 480, 24-bit and sharp) and `psp` (a mid-2000s handheld one at 480 × 272, 24-bit). These last three are painted one to a painting, not four. A release on the arcade picks its look with `screen`. |

A release's keys: `system` (`megadrive`, `snes`, `n64`, `arcade`, `ps2`, `psx`, `dreamcast`, `psp`), `released` (YYYY-MM-DD), `hud` and `hud_items`, and
what it changes: `title`, `logo`, `players`, `file` (an arcade game's ROM: a MAME-style name, `redlnriv.zip`), `screen`
(its look), `screen_fit = "pad"` (a screen painting widened by mirroring its edges, not cut: Kaleidrop's square one),
`crop` (a focus for cutting the key art or the screen: `{ cover = [x, y], label = [...], screen = [...], hero = [...] }`, fractions
of the spare width and height), `dress` (the Mega Drive's `classic` or `sidebar`) and `logo_place` (`top` or `bottom`).

**HUDs** (drawn at native resolution in a bitmap font; painted text comes out garbled): `text` draws `hud_items`, each
`[text, place]`, `[text, place, colour]` or `[text, place, colour, scale]`, the place `tl tc tr bl bc br` (`tl2 tc2
tr2 bl2 bc2 br2` a row further in), `"BAR 0.7"` a health bar 70% full; on a screen of 480 lines or more, everything is
drawn bigger. `versus` draws a 3D fighting game's HUD from the release's `versus = { names, health, timer, rounds,
combo, meters }`: chunky and bitmapped under 600 lines, slanted and smooth in a typeface on an HD screen. The rest are
drawn by `screens.py` for the screens they fit: `dialogue` (a role-playing game's window), `racer`, `shooter`, `puzzle`
(Kaleidrop's), `flower` (Budling's), `hearts` (Wyrmspire's); `none` draws nothing. A screen prompt leaves a plain band where its HUD will go.
On a PS2 screen, `text` and `dialogue` are drawn smooth, in a typeface, as its games drew theirs: the items in
Tw Cen Condensed with a dark edge, the bars rounded, and the dialogue a translucent navy window with the speaker's name
(the text before `: `) on a tab above it.

**Logos** (`logos.py`; every style takes `subtitle` and `badge`, a "64" or "'94" in red italics):

| Style | For | Options |
|---|---|---|
| `chrome_neon` | Racers, pinball | `font`, `script`, `outline`, `neon` (colours) |
| `gold_serif` | Fantasy, strategy, golf, westerns | `font`, `metal` (`gold`, `silver`, `bronze`, `jade`, `steel`), `emblem` (`crown`, `wave`, `moon`, `sword`, `star`, `cog`, `lotus`, `none`) |
| `steel_flare` | Science fiction | `font`, `steel` (`blue`, `teal`, `red`, `gold`) |
| `candy_gems` | Puzzles | `font`, `gem` (an O as a cut gem) |
| `cartoon_arch` | Mascots, karts | `font`, `face` (`green`, `orange`, `red`, `purple`, `blue`, `ice`), `ribbon` (`red`, `blue`, `purple`), `arch` |
| `sports_block` | Sports | `font`, `colours` (two) |
| `horror_drip` | Horror | `font` |
| `stencil_plate` | Military, rally | `plate` (`olive`, `sand`, `mud`, `steel`) |
| `fire_brush` | Action, fighting | `font`, `colours` (`fire`, `storm`, `graffiti`) |
| `arcade_pixel` | Early arcade games | `colours` (three) |
| `retro_flat` | Early-1980s marquees | `font`, `face`, `edge`, `depth` (colours: flat, no gradients) |
| `modern_edge` | 2010s fighting games | `font`, `accent` |
| `ink_brush` | Ninja and samurai games | `font` (Mistral; Haettenschweiler and Onyx work too), `ink`, `sun` (a colour, or `none`) |

Fonts are file names in `C:\Windows\Fonts` (Windows' and Office's). Publishers with a mark (`boxes.publisher_mark`):
Moonquill (role-playing and adventure), Arcwave (racing and arcade), Velvet Comet (puzzles), Quayside (sports),
Brightmoor (family), Zephyrix (action), Hanabira (ninja and samurai: a five-petalled blossom); a new one needs a branch
there. Developers are names only.

## The boxes

After the owner's PAL scans, with made-up marks: a "16-BIT" plate where the console's logo goes, a gold seal with no
words, an invented publisher, a made-up age badge, and a barcode whose digits don't check out.

- **Mega Drive:** `classic`, black bands across the top (a chrome plate) and the foot ("16-BIT CARTRIDGE", the
  publisher); or `sidebar`, a blue band down the left with "SIXTEEN BIT" up it. The back is black, a blue band down its
  right and a strip across its top (the players, the publisher). The spine is black (or blue), the logo down it.
- **SNES:** an L of black down the left (a red tag, a pad, the age) and along the foot (a red "16-BIT" over
  "PAL VERSION", the publisher, the seal). The back and the top spine are black.
- **N64:** a black band down the right (a cube badge, the accessories' icons, the seal, "PAL VERSION"). The back is
  the key art darkened, with a white warnings box; the top spine is black with a red edge.
- **PS2:** a black band across the top ("128-BIT" in light capitals on the left, a disc emblem on the right, a small
  "PAL" tag under it), the art full bleed below with the age badge and the publisher in its lower corners. The back is
  the key art darkened, with a black strip of what the game supports over a white foot (a disc mark, the small print,
  the barcode); the spine is black at the top (the disc, "128-BIT") and white below, the title in black down it, a
  made-up catalogue number at its foot.
- **PlayStation, Dreamcast and PSP** (`boxes_cd.py`; `make_games.py` picks it for these three):
  - **PlayStation:** the art over a black foot with "32-BIT" across it, a black emblem square (a disc mark) with a white
    "PAL" tag in the top left, the age badge and the publisher in the art's lower corners. The back is the key art
    darkened, a black strip down its right (the emblem, the small print, a disc mark, an orange "PLEASE NOTE" box, the
    barcode) and a white strip of what the game supports across its foot; the spine is black, the emblem and the tag at
    the top, the title in white capitals down it and the catalogue number at its foot.
  - **Dreamcast:** a pale blue band across the top ("128-BIT" in blue on the left, a blue emblem square on the right),
    the art under it. The back is the key art darkened over a blue foot (the age badge, the publisher, the notice, the
    barcode, the small print); the spine is blue, a disc mark and "128-BIT" at the top, the title in white capitals down
    it.
  - **PSP:** a thin black band across the top ("PORTABLE" in light grey spaced capitals, a disc mark), the art under
    it. The back is the key art darkened over a row of yellow icons and a white foot (a disc mark, the small print, the
    barcode); the spine is black at the top (a disc mark, "PORTABLE") and the foot (a pad, "DISC"), white between, the
    title in black down it.
- **Labels:** the key art under each system's band, with the logo; a disc (the PS2's, the PlayStation's, the
  Dreamcast's and the PSP's) is round, the logo across its top, the age
  badge and the publisher either side of a clear hub, and a band across its foot with the platform word (the
  Dreamcast's blue, the others black).
- **Backs:** the logo, one screenshot, the copy, and the foot: the age badge, the publisher, the barcode and small print
  saying the game is made up.

## Rules

- **Nothing real:** no real game's art, characters, cars or names, and no console maker's, rating board's or
  publisher's marks. Every word on a piece is drawn by the scripts; the prompts forbid painted text.
- **Look at every painting.** Codex drifts towards famous designs, and a painting that resembles one is painted again
  with a prompt that describes something specific and different. So far: Redline Riviera's first car (a Testarossa),
  Stormfist's first fighters (Chun-Li and Zangief), Wyrmspire's first hero (Link), Bubble Barrage's first dragons
  (Puzzle Bobble's), Steel Lotus's first fighter (Chun-Li's dress again: name what a fighter wears, and what not),
  Pitch Kings' first kit (a real club's hoops: invent a kit no club wears), Scrapheap Commandos' first commandos (a
  famous run-and-gun series' look: hide their faces), Flat-Pack Fury's first N64 fitters (a famous plumber's red cap and
  overalls) and Silverstream Heist's first pair (a 1960s spy film poster).
  Keep the art fit for the README too: Spike Fever's first players, Vesperline's first android and Foxfire Kunoichi's
  first outfit were too revealing (say what they wear: board shorts and vests, a long coat, loose trousers). To repaint, move the painting to `paintings/rejected/` (named for why), delete a key art's
  `keyart.prompt.txt` or a screen's `screen-<look>.source.txt`, change the prompt in games.toml, and paint again: only
  what's missing is painted.
- **Check every title** with a web search ("<title>" video game). None of the 78 is a game; four are near: Hoop
  Heroes (a 2014 mobile game, HoopHero), Stormfist (an armour set in The Elder Scrolls Online), Gloamdeep (a
  tabletop module, Escape from the Gloamingdeep) and Emberwild (an AI-made browser game and a game-jam entry). Rejected as taken: Shadow Sprint, Rust Raiders, Rooftop Rascal (small
  released games) and Seraph Engine (The Seraph Engine, 2025).
- **Copy:** UK English, a made-up year in the console's era, and nothing that claims to be real.

## Codex

- `codex_art.py` runs `codex exec -m gpt-6.1-sol --skip-git-repo-check --ephemeral -s workspace-write` in a work folder,
  the prompt on stdin, and moves the image the built-in tool saves into place. The owner's Codex config defaults to
  `gpt-5.5`, which a ChatGPT login refuses; `codex debug models` lists the models it offers. With no `codex` on PATH,
  the one in the OpenAI VS Code extension works (on 2026-11-05, `codex-cli 0.164`): put its `bin\windows-x86_64` folder
  on PATH for the run. A prompt is the preamble
  (save one PNG, no text, original designs only) and the game's prompt.
- **Grids:** screens are painted four to a 1536 × 1024 painting (two for vertical arcade screens, one for a 3D
  fighter's, which needs the whole painting for 640 × 480 or 1280 × 720) and cut apart, so most screens cost a
  quarter of a run. `split()` cuts at the thin plain lines near the middle and keeps wide plain
  bands (the HUDs' space) with their panels. The grids stay in `paintings/_grids/`; each screen names its grid in
  `screen-<look>.source.txt`, and `codex_art.py --resplit` cuts them all again after a change to `split()`.
- **Time and limits:** a run takes about two minutes, four at once: 34 runs took about 13 minutes. On 2026-10-25,
  61 runs on the owner's ChatGPT Pro account were all accepted. If Codex refuses (a usage limit), the script stops
  starting runs, lets the running ones finish and reports; run it again later. Mega Drive games are painted first.
- **Keep the paintings.** They can't be made again the same, and `artifacts/` is gitignored, so they exist only in
  `artifacts/made-up-games/paintings/` (about 160 MB). Back that folder up before cleaning `artifacts/`.

## Files

| File | What |
|---|---|
| `games.toml` | The catalogue. |
| `codex_art.py` | Paints what's missing (`--games`, `--jobs`, `--model`, `--dry-run`, `--resplit`). |
| `make_games.py` | Makes every release's pieces, the library and the sheets (`--games`, `--out`, `--jobs`). |
| `boxes.py` | Each system's cover, back, spine and label. |
| `logos.py` | The logo styles. |
| `screens.py` | Native resolution, palettes and HUDs. |
| `paint.py` | Drawing helpers: gradients, shapes from SVG-style paths, masks, layers, text. |
| `readme_captures.py` | The README's images, from the library (`--only`, `--setup`, `--check`, `--jobs`, `--keep-frames`). |
| `fake_romm.py` | The made-up RomM server the RomM captures connect to. |

Output, in `artifacts/made-up-games/`: `paintings/` (keep), `library/` (a portable user folder: `ROMs/` with empty files
and a `gamelist.xml` per system, `media/` in the app's layout), `sheets/`, `captures/`, and `readme/`
(`readme_captures.py`'s library, each run's movie frames while it lasts, and the contact sheet).

Needs Python 3.11 or later with Pillow, numpy and scipy, Windows' and Office's fonts, the Codex CLI logged in, and a
built `odyssey-scrape` (`dotnet build`).
