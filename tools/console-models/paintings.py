"""Commissions the console theme's paintings from Codex (its built-in image tool), from the prompts below, into
artifacts/console-paintings/<name>.png, each with its prompt beside it (<name>.prompt.txt). Only missing paintings are
made, so delete one to have it painted again. The cards' print scripts read them (made_up_game.painting, ...).

    python tools/console-models/paintings.py [--only=<name>,...] [--jobs=4] [--model=gpt-6.1-sol] [--dry-run]

Every painting is made up: no real game, character, company or artwork. Needs the Codex CLI, logged in (a ChatGPT
account will do); a run takes about a minute. The paintings aren't reproducible, so keep them: everything the print
scripts make from them is. Codex works in artifacts/console-paintings/.codex/, made with a plain mkdir so the files its
sandbox writes inherit the user's rights (a folder made by tempfile.mkdtemp gets an owner-only ACL, and they couldn't
be read back).
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "artifacts" / "console-paintings"
REFUSED = re.compile(r"usage limit|rate limit|quota|too many requests|\b429\b|limit reached|try again later", re.I)

PREAMBLE = """Use your built-in image generation tool to create exactly one image, and save it as a PNG file named \
painting.png in the current working directory. Do nothing else: don't create or edit any other files.

No text, letters, numbers, logos, signatures, borders or watermarks anywhere in the image. Original designs only: \
don't imitate any existing game, character, film, artwork, company or franchise.

The image: """

LASERDISC = ("A single frame from a fictional 1983 laserdisc arcade game, exactly like hand-drawn, hand-painted 1980s "
             "feature animation shown on a 4:3 arcade monitor: ")
SIDE_ART = ("Side art for the side panel of a fictional early-1980s American arcade cabinet, exactly like the "
            "silk-screened cabinet art of the time: bold flat colours, thick black outlines, a little halftone "
            "shading, one big illustration standing tall in a portrait panel on a plain ")
PORTRAIT = " Tall portrait, the figures filling the frame, a plain margin of the background all round."
HD_FIGHTER = ("A screenshot from a fictional 2010s high-definition 3D fighting game, exactly as it ran: detailed "
              "modern 3D rendering, dynamic neon lighting, and no interface at all (no health bars, no timer, no "
              "names): ")
HD_POSES = ("Four poses of one original character from a fictional 2010s high-definition 3D fighting game, in a 2x2 "
            "grid of four equal square panels, each pose whole from head to feet with a margin round it, seen from "
            "the side as the game's camera sees the fighters, detailed modern 3D rendering lit by cyan and red neon. "
            "Every panel's background is the same plain flat pure green (#00FF00), with no floor, shadow, scenery or "
            "lines between the panels, so the figures can be cut out. The character: ")
VGA_GAME = ("From a fictional 1992 DOS side-scrolling helicopter action game for VGA PCs, painted in the style of the "
            "256-colour VGA game art of the time (rich painted pixels, a slightly limited palette, crisp edges): ")
ON_GREEN = (" Every panel's background is the same plain flat pure green (#00FF00), with no floor, shadow, scenery or "
            "lines between the panels, so they can be cut out.")
RACER_98 = "From a fictional 1998 3D open-wheel racing game for Windows PCs, in the pre-rendered 3D style of the time: "
GULCH_GAME = ("a fictional 2020s high-definition remake of an arcade light-gun western shooting game, as bright and "
              "glossy as modern cartoon-styled 3D games (stylised characters, warm sunset light, clean detailed "
              "rendering)")
HD_GULCH = "From " + GULCH_GAME + ": "
HD_GULCH_GRID = (" in a 2x2 grid of four equal square panels, each whole with a margin round it, facing the viewer, "
                 "stylised modern 3D rendering in warm sunset light." + ON_GREEN)
HD_KARTS = ("fictional 2012 high-definition kart racing game set among giant toys, as bright and glossy as modern "
            "cartoon-styled 3D games")
POCKET_2007 = ("fictional 2007 2D platform game for a pocket console with two screens, in the bright painted, softly shaded "
               "sprite art of the time, cheerful and clean")
POCKET_2011 = ("fictional 2011 snowboarding game for a pocket console, in the bright, smooth, simple 3D rendering of the "
               "time, sunny and clean")
CANOPY_GAME = ("fictional 2010s high-definition side-scrolling platform game set high in a rainforest, hand-painted like a modern "
               "animated film: clean shapes, lush emerald greens, warm golden sunlight")
TITAN_GAME = ("fictional 2020s high-definition third-person giant robot action game set on Mars, as detailed and glossy as modern 3D "
              "games: hard-edged machinery, warm low sunlight, rust-red rock, a salmon sky")
ON_MAGENTA = (" Every panel's background is the same plain flat pure magenta (#FF00FF), with no floor, shadow, scenery or "
              "lines between the panels, so they can be cut out.")
STORM_GAME = "fictional 1992 2D one-on-one fighting game for arcade machines"
KNUCKLES_GAME = "fictional 1994 2D side-scrolling street brawling game for arcade machines"
SPRITES_16 = (" Painted like the best hand-drawn 2D arcade sprite art of the early 1990s: bold clean shapes, strong dark outlines, a limited bright "
              "palette, three or four flat tones to a colour, no blur and no soft gradients.")
KUNAI_GAME = "fictional 1990 2D side-scrolling ninja action game for arcade machines"
PETAL_GAME = "fictional 1997 2D one-on-one sword fighting game for arcade machines"
SPRITES_32 = (" Painted like the finest hand-drawn 2D arcade sprite art of the late 1990s: fluid, confident line, rich clear colours, four or five flat "
              "tones to a colour, strong dark outlines, no blur and no soft gradients.")
SCRAP_GAME = "fictional 2005 2D side-scrolling run-and-gun game for arcade machines"
SPRITES_640 = (" Painted like the finest high-resolution 2D arcade sprite art of the mid-2000s: crisp, chunky, full of small mechanical detail, strong dark "
               "outlines, rich saturated colours lit by a warm low sun from the left, no blur and no soft gradients.")
STENCILLED = ("exactly like the stencilled cabinet art of 1980: only flat, unshaded areas of ink with thick, even black outlines, no gradients, no halftone "
              "dots, no highlights and no texture. ")
CARTOON_1981 = (" Drawn exactly like the printed cartoon stickers on a 1981 arcade cabinet: flat, unshaded, cheerful colours with clean, even black outlines, "
                "no gradients, no halftone dots and no texture.")
POSES_9 = "Nine poses of one original character from a "
POSES_16 = "Sixteen animation frames of one original character from a "
FRAMES_LAID = (", in a 4x4 grid of sixteen equal square panels, each frame whole from head to feet with a margin round it, sword and clothes included, all at "
               "exactly the same scale with the feet at the same height in their panels. ")
ON_MAGENTA = (" Everything behind and above it is plain flat pure magenta (#FF00FF), with no sky, glow or shadow, so that it can be cut out; nothing in it "
              "is pink or purple.")
HOOP_GAME = "fictional 1995 2D street basketball game for arcade machines, with very big sprites"
HOOP_LAID = (", in a 4x4 grid of sixteen equal square panels, each frame whole from head to feet with a margin round it, all at exactly the same scale with the "
             "feet at the same height in their panels but for the leaps. No ball anywhere: it is added later. ")
SPIRE_CEL = ("Drawn and painted exactly like the cels of a lavish early-1980s animated fantasy film: clean, lively, hand-inked brown-black outlines, flat cel "
             "colours with one hard-edged shadow tone, rubbery expressive cartoon acting. ")
WICK = ("The character, the same in every panel: a gangly young lamplighter with a big nose, a mop of ginger hair, a very long mustard-yellow scarf flying "
        "behind him, a short dark blue tailcoat with brass buttons, purple and white striped trousers, big brown boots and a slim silver sword in his belt; "
        "nothing on him is green. ")
ON_MAGENTA_ALL = (" Every panel's background is the same plain flat pure magenta (#FF00FF), with no floor, shadow, scenery or lines between the panels, so the "
                  "drawings can be cut out; nothing in them is pink or purple.")
POSES_LAID = (", in a 3x3 grid of nine equal square panels, each pose whole from head to feet with a margin round it, all at the same scale with "
              "the feet at the same height in their panels. ")
VOLT_GAME = "fictional 2009 high-definition one-on-one fighting game for widescreen arcade machines"
VOLT_LOOK = (" Like the finest high-definition arcade fighting games of 2009: fluid, powerful, anatomically sound poses, cel-shaded 3D look with crisp ink lines at the "
             "edges, two hard-edged shadow tones, rich saturated colours and a thin rim of warm orange light down one side; no blur.")
JUNO = ("The character, the same in every panel, facing right and seen exactly side-on: a lanky, athletic young man with a shaved head, glowing bright cyan circuit "
        "tattoos down his bare forearms, a cropped black jacket with cyan piping, a white vest, baggy black cargo trousers with cyan straps and white high-topped "
        "boots; nothing on him is green. ")
COURIER_GAME = "fictional 2010 high-definition music game for widescreen arcade machines"
COURIER_LOOK = (" Cel-shaded pop art: bold, even black outlines, completely flat colours with one hard-edged shadow tone, hot pink, cyan, lemon yellow and white, bouncy "
                "cartoon energy; no gradients, no halftone dots and no blur.")
PIP = ("The character, the same in every panel: a cheerful teenage courier girl with short, wild hot-pink hair, a yellow baseball cap worn backwards, big cyan "
       "headphones, a white sleeveless top, a pink messenger bag on a strap across her, cyan shorts, white knee socks and chunky pink roller skates with yellow "
       "wheels; nothing on her is green. ")
PAINTINGS = {
    # The DOS card's game, Rotorstorm: its layers and sprites (dos_screens.py).
    "dos_rotor_sky": VGA_GAME + "the far background layer: a stormy dusk sky over a jungle river valley, dark purple "
    "and teal clouds lit orange along the horizon, one distant fork of lightning, jungle-covered mountains far away "
    "and a small island fortress with searchlights on a crag in the far distance; the lowest fifth is the river's far "
    "bank and a band of distant jungle. Seen side-on, nothing near. Landscape, three times as wide as it is tall.",
    "dos_rotor_ground": VGA_GAME + "the near layer, seen side-on: a strip of dense jungle along a muddy riverbank "
    "across the bottom third only, palm trees and broad-leaved bushes, a wooden hut on stilts, a sandbagged gun "
    "emplacement and a red oil drum standing along it; everything above the jungle is plain flat pure green "
    "(#00FF00), no other colour, so it can be cut out. Landscape, four times as wide as it is tall.",
    "dos_rotor_sprites": "Four sprites " + VGA_GAME.lower() + "in a 2x2 grid of four equal square panels, each whole "
    "with a margin round it, seen exactly side-on. Top left: the player's grey attack helicopter of an original "
    "design flying to the right, rocket pods under its stub wings, its main rotor a thin blurred disc seen edge-on. "
    "Top right: an enemy olive-green helicopter flying to the left. Bottom left: a small olive military jeep with a "
    "mounted gun, facing left. Bottom right: a fiery orange explosion with black smoke." + ON_GREEN,
    # The Windows 3.x card's game, Spellbrick (windows3x_screens.py).
    "w3x_spell_title": "The title painting of a fictional 1993 brick-breaking game for Windows 3.1, in the style of "
    "the dithered 256-colour VGA art of the time: a little wizard in a starry purple robe and a pointed hat stands on "
    "a floating grey stone slab, a glowing white orb bouncing above him towards a wall of glowing coloured enchanted "
    "bricks built into the shape of a castle with two towers, a purple night sky with sparkles. Keep the top third "
    "plain night sky: a title will be written there later. Landscape 4:3.",
    "w3x_spell_sprites": "Four sprites from a fictional 1993 brick-breaking game for Windows 3.1, in the style of the "
    "256-colour VGA art of the time, in a 2x2 grid of four equal square panels, each whole with a margin round it, "
    "seen side-on. Top left: a little wizard in a starry purple robe and a pointed hat standing on a long, flat, "
    "floating grey stone slab, as wide as four of him, his arms raised. Top right: a glowing white orb with a pale "
    "blue halo. Bottom left: a small round potion bottle of glowing green liquid with a cork. Bottom right: a small "
    "round potion bottle of glowing red liquid with a cork." + ON_GREEN,
    # The Windows 9x card's game, Apex Circuit (windows9x_screens.py).
    "w9x_apex_horizon": RACER_98 + "the distant backdrop the track is drawn against: a sunny Mediterranean coast, a "
    "blue sea with a few white sailing boats at the left, a hillside town of pastel houses with terracotta roofs and "
    "a church tower in the middle, green hills and grey mountains behind, a bright blue sky with a few white clouds; "
    "the lowest tenth a band of distant green trees. Flat and side-on, no road, no cars, no people. Landscape, four "
    "times as wide as it is tall, its left and right edges matching so that it wraps round.",
    "w9x_apex_cars": "Four sprites " + RACER_98.lower() + "in a 2x2 grid of four equal square panels, each car whole "
    "with a margin round it, no sponsors' names, badges or numbers. Top left: a red-and-white open-wheel racing car "
    "of an original design seen exactly from behind, a little from above, as the player's car is seen in the game: "
    "its rear wing, its fat rear tyres. Top right: the same car from behind and above, steering left. Bottom left: a "
    "blue-and-white rival car from behind and above. Bottom right: a yellow-and-black rival car from behind and "
    "above." + ON_GREEN,
    "w9x_apex_props": "Four roadside objects " + RACER_98.lower() + "in a 2x2 grid of four equal square panels, each "
    "whole with a margin round it, seen from the front at eye level, no lettering. Top left: a tall palm tree. Top "
    "right: a dark green cypress tree. Bottom left: a stack of black tyres, a crash barrier. Bottom right: a small "
    "white-and-blue spectators' grandstand with a canopy." + ON_GREEN,
    # The Daphne card's laserdisc game, Cinderspire: its title picture (daphne_screens.py); the rest of it is with the daphne_spire_* ones below.
    "daphne_attract": LASERDISC + "the title scene: a towering dark castle on a crag at dusk, lightning behind its "
    "spires, a winding road up to its gate, painted clouds lit purple and orange; dramatic and inviting, nothing "
    "written anywhere. Landscape 4:3.",
    # The MAME card's cabinet carries its made-up game's side art (tools/made-up-games's Museum Mayhem).
    "side_musemyhm": SIDE_ART + "deep red background: a cheeky cartoon cat burglar in a striped jumper and a black "
    "eye mask tiptoes along with a bulging sack over his shoulder, a towering dinosaur skeleton and a golden "
    "sarcophagus looming behind him in a museum at night, a guard's torch beam sweeping past." + PORTRAIT,
    # OpenBOR's card: its oil drum, as beat 'em ups have them, its dragon spray-painted on.
    "openbor_drum": "The unrolled side of a battered steel oil drum, seen flat and front-on with no perspective, to "
    "wrap round a 3D model: slate-blue paint worn through to bare metal and rust along streaks, scratches and dents, two "
    "darker horizontal bands where its rolling hoops are, a third of the way down and a third of the way up; across "
    "its middle a big original blue dragon, side-on, roaring, wings swept back, spray-painted on in a rough graffiti "
    "stencil style with overspray. It must wrap seamlessly: its left and right edges meet. Landscape, three times as "
    "wide as it is tall.",
    # Future Pinball's card: a pinball machine's playfield and backglass.
    "fpinball_playfield": "The playfield of a fictional 1990s pinball machine, seen from directly above, flat and "
    "front-on with no perspective, as printed art with none of its parts fitted (no flippers, bumpers, ramps or "
    "ball): a deep-space theme in purples, blues and glowing greens, painted lanes with round and arrow-shaped lamp "
    "inserts along them, a big ringed planet and a rocket in the upper half, curving orbit lanes, two inlanes and "
    "outlanes at the bottom. Portrait, exactly twice as tall as it is wide.",
    "fpinball_backglass": "The backglass of a fictional 1990s pinball machine: a sleek silver rocket blasting off "
    "past a giant ringed green planet, little round alien saucers with glowing green lights, stars and a nebula "
    "behind, in the airbrushed style of the pinball backglasses of the time, a dark band left clear across the top "
    "for a title. Square.",
    # The PS Vita card: its screen plays Voltcrown (tools/made-up-games), its fighters cut out of the poses (on green)
    # and moved over the empty arena, as a 2.5D fighting game draws them; the key art is its LiveArea and its bubble.
    "vita_arena": HD_FIGHTER + "the empty arena, with no fighters in it: a rain-soaked rooftop in a neon megacity at "
    "night, seen from the side at a fighter's height, the flat roof running the whole width of the picture with a low "
    "railing along its far edge, skyscrapers behind with holographic billboards of abstract shapes (a cyan triangle, "
    "a red crescent) and no lettering, rain falling, puddles on the concrete reflecting the cyan and red lights. Leave "
    "the middle of the roof clear: the fighters will be drawn over it later. Landscape 3:2.",
    "vita_juno": HD_POSES + "a lanky young man with a shaved head, glowing cyan circuit tattoos down his bare forearms, "
    "a cropped black jacket, black cargo trousers and black boots, facing right. Top left: his fighting stance, fists "
    "up, weight on his back foot. Top right: a straight punch, his right arm out at full stretch. Bottom left: a high "
    "kick, his leading leg out straight at head height. Bottom right: his finisher, both fists thrust forward, cyan "
    "lightning crackling along his arms and bursting from his fists.",
    "vita_sable": HD_POSES + "a tall woman in sleek white armour plating over a black bodysuit, a red visor across her "
    "eyes, long black hair, short glowing red energy blades on her forearms, facing left. Top left: her fighting "
    "stance, her blades raised. Top right: a slash with her right blade. Bottom left: reeling backwards from a blow, "
    "her head thrown back. Bottom right: knocked down, lying on her side on the ground, beaten.",
    "vita_keyart": "Key art for a fictional 2014 high-definition 3D fighting game, as glossy as the game box and poster "
    "art of the time: two original fighters face off on a rain-soaked rooftop in a neon megacity at night. On the left "
    "a lanky young man with a shaved head, glowing cyan circuit tattoos down his forearms and a cropped black jacket, "
    "cyan electricity crackling round his fists; on the right a tall woman in sleek white armour with a red visor and "
    "short red energy blades on her forearms. Holographic billboards of abstract shapes behind them, rain and neon "
    "reflections. Keep the fighters in the lower two thirds and the top third dark and open: a title will be printed "
    "there later. Landscape 3:2.",
    # The Windows card's game, Wyrmspire, remastered (windows_pc_print.py).
    "win_title": "Key art for the title screen of a fictional 2020s high-definition remaster of a 3D fantasy action "
    "adventure, as glossy and detailed as modern game key art: an impossibly tall stone spire rising out of a misty "
    "forested valley at dawn, a huge emerald dragon asleep coiled round it, waterfalls, a griffin far off, golden "
    "light breaking through the clouds. No people. Keep the spire and the dragon in the right half and the left third "
    "darker and calm: a title and a menu will be printed there later. Landscape 3:2.",
    "win_vale": "A screenshot from a fictional 2020s high-definition remaster of a 3D fantasy action adventure, "
    "exactly as it runs on a modern PC: detailed modern 3D rendering, soft volumetric morning light, and no interface "
    "and no people at all: the camera low behind a winding grassy path that runs from the bottom middle of the "
    "picture into a vast green valley of forests, waterfalls and ruined stone temples, an impossibly tall stone spire "
    "far off in the middle with a huge emerald dragon asleep coiled round it, blue mountains and soft clouds behind. "
    "Keep the bottom middle clear: the hero will be drawn there later. Landscape 3:2.",
    "win_hero": "Four poses of one original character from a fictional 2020s high-definition 3D fantasy action "
    "adventure, in a 2x2 grid of four equal square panels, each pose whole from head to feet with a margin round it, "
    "seen from behind and a little above as the game's camera follows her, detailed modern 3D rendering in warm "
    "morning light. Every panel's background is the same plain flat pure green (#00FF00), with no floor, shadow, "
    "scenery or lines between the panels, so the figures can be cut out. The character: a young woman with a long "
    "brown braid in a dark blue travelling cloak, a leather satchel and boots, carrying a long spear. Top left: "
    "running away from the camera, her left foot forward. Top right: running away from the camera, her right foot "
    "forward. Bottom left: standing ready, her back to the camera, her spear held across her body. Bottom right: "
    "lunging away from the camera into a spear thrust, the spear driving forward past her right shoulder.",
    "win_beast": "Four poses of one original creature from a fictional 2020s high-definition 3D fantasy action "
    "adventure, in a 2x2 grid of four equal square panels, each pose whole with a margin round it, facing the camera, "
    "detailed modern 3D rendering in warm morning light. Every panel's background is the same plain flat pure green "
    "(#00FF00), with no floor, shadow, scenery or lines between the panels, so the figures can be cut out. The "
    "creature: a hulking wolf-like beast as big as a horse, its back covered in moss and plates of grey stone, "
    "glowing amber eyes. Top left: prowling towards the camera, its head low. Top right: rearing up with a roar, its "
    "front paws raised. Bottom left: reeling back from a blow, its head thrown aside, a burst of light where it was "
    "struck. Bottom right: collapsed on its side on the ground, beaten.",
    # The Switch 2 card's game, Dusty Gulch (tools/made-up-games) remade in HD and aimed with a Joy-Con 2 used as a
    # mouse (switch2_print.py): the empty street, its outlaws and props cut out of their green, and its key art.
    "sw2_gulch_street": HD_GULCH + "the first-person view straight down the middle of the dusty main street of a small "
    "Wild West town at sunset, at eye level, with no people at all: a two-storey wooden saloon with a balcony and an "
    "open upstairs window on the left, a general store with a porch on the right, barrels and crates along both sides, "
    "a wooden water tower further down, red rock mesas and a big low orange sun far away at the end of the street, an "
    "empty wooden fence rail in the right foreground and a barrel in the left foreground. Leave the top tenth as plain "
    "warm sky: the score will be drawn over it later. Landscape 3:2.",
    "sw2_gulch_outlaws": "Four poses of two original cartoonish outlaws from " + GULCH_GAME + ", each from the waist "
    "up," + HD_GULCH_GRID + " Top left: a burly outlaw with a bushy black beard, a black hat, a red bandana round his "
    "neck and a brown leather waistcoat, aiming a revolver straight at the viewer. Top right: the same burly outlaw "
    "hit, thrown backwards with his eyes squeezed shut and his hat flying off. Bottom left: a skinny outlaw with a long "
    "ginger moustache, a battered brown hat and a blue shirt, aiming a revolver at the viewer. Bottom right: the same "
    "skinny outlaw hit, reeling backwards with his eyes squeezed shut and his hat flying off.",
    "sw2_gulch_props": "Four objects from " + GULCH_GAME + "," + HD_GULCH_GRID + " Nothing green "
    "anywhere. Top left: a dark brown glass bottle standing upright. Top right: a pale blue glass bottle standing "
    "upright. Bottom left: a brown glass bottle bursting apart into flying shards. Bottom right: a battered brown "
    "cowboy hat tumbling through the air.",
    "sw2_gulch_keyart": "Key art for the title screen of a fictional 2020s high-definition remake of an arcade "
    "light-gun western shooting game, as glossy and detailed as modern cartoon-styled game key art: a brave young "
    "sheriff of an original design, in a wide tan hat and a waistcoat with a star on it, her revolver raised, standing "
    "in the dusty main street of a Wild West town at sunset, two cartoonish outlaws peeking out from behind a barrel "
    "and a saloon window, a big low orange sun and red rock mesas behind. Keep the top third calm warm sky: a title "
    "will be printed there later. Landscape 3:2.",
    "ws_verm_ground": "The scrolling ground of a fictional 1994 vertical-scrolling arcade shooting game, seen from "
    "straight above, in crisp 16-bit pixel art with big clear shapes: green woods, a winding blue river, yellow and "
    "green fields, two tiny villages with red roofs, a few small white clouds. Nothing flying: no aircraft, bullets, "
    "ships, people or interface at all. Tall portrait 1:2, the picture's top and bottom edges plain green woods.",
    "ws_verm_sprites": "Four sprites from a fictional 1994 vertical-scrolling arcade shooting game, in crisp 16-bit "
    "pixel art with dark outlines and big clear shapes, seen from straight above, in a 2x2 grid of four equal square "
    "panels, each centred with a margin round it. Every panel's background is the same plain flat pure magenta "
    "(#FF00FF), with no shadow, scenery or lines between the panels, so they can be cut out. Nothing pink or magenta "
    "anywhere else. Top left: the hero's bright red biplane, its nose pointing straight up. Top right: an enemy olive "
    "green biplane, its nose pointing straight down. Bottom left: a round orange and yellow explosion fireball. "
    "Bottom right: a wide brass and steel flying battleship with four propellers and gun turrets, its nose pointing "
    "straight down.",
    # The Pokémon mini card's game, Odyssey: its cartridge's label and its title screen (pokemini_print.py).
    "pokemini_label": "The sticker of a tiny 2001 handheld game's cartridge, drawn as cheerful flat cartoon art with "
    "clean black outlines: on a plain bright golden yellow background, a cute round little red and white rocket of an "
    "original design, with a smiling face on its round window, flies up and to the right, a small orange flame behind "
    "it, in the right third of the picture only. The left two thirds are plain bright golden yellow with a few very "
    "pale little stars near the edges: a title will be printed there later. Landscape 2:1.",
    "pokemini_title": "A title picture for a tiny black and white 2001 handheld game, in pure black on pure white, two "
    "colours only, no greys, with big bold simple shapes that would still read at 96 by 64 pixels: a chubby little "
    "rocket of an original design with one round window and three fins, seen from the side, flying up and to the right "
    "over the curve of a big cratered moon in the bottom left corner, a small ringed planet at the far right. The top "
    "third is plain white: a title will be written there later. Landscape 3:2.",
    # The Xbox 360 card's disc, the made-up game Odyssey (xbox360_print.py).
    "xbox360_disc": "The printed art of a 2006 high-definition console game's disc, a science fiction adventure, as a dramatic "
    "digital matte painting: a lone astronaut in a white and orange suit of an original design, seen from behind, stands on a "
    "dark ridge in the lower middle and looks up at an enormous ringed planet, glowing amber and teal, that fills the upper "
    "right, with a small sleek ship's engine trail crossing the sky. Strong simple shapes and high contrast, so that it reads "
    "when it is very small. Square, the picture filling the whole frame to its edges.",
    # The Atari Lynx card's game, Redline Riviera, its cars and its palm (lynx_video.py).
    "lynx_riviera_sprites": "Four sprites from a fictional 1991 handheld console road racing game in the sprite-scaling "
    "style of the time, drawn as crisp 16-colour pixel art with dark outlines, in a 2x2 grid of four equal square panels, "
    "each whole with a margin round it. Top left: a low, wide red 1980s sports car seen exactly from behind and slightly "
    "above, driving straight ahead, a black rear spoiler, wide tail lights, no number plate. Top right: the same red car "
    "from behind, steering into a left bend, its body turned so that a little of its right-hand side shows. Bottom left: "
    "a rounded blue 1980s coupe seen exactly from behind and slightly above. Bottom right: one tall palm tree with a slim "
    "curved trunk and a full crown of fronds, a tuft of grass at its foot." + ON_GREEN,
    # The Wii U card's game, Whirligig Karts in high definition (wiiu_screens.py): what lies past its track, and its sprites.
    "wiiu_karts_horizon": "The far background of a " + HD_KARTS + ", as one very wide panorama seen straight on from the "
    "height of a tiny kart: a giant bright toy shop, with towers and arches of colourful building blocks, a red and white "
    "helter-skelter, a big wheel of toy gears, shelves of wooden toys and big round windows with warm daylight behind them, "
    "balloons high up. The skyline fills the lower half and stands on a perfectly straight horizontal line along the bottom "
    "edge of the picture; the upper half is a pale blue painted ceiling with soft white clouds. No ground, no road, no "
    "karts, no characters. Wide landscape, 3:2.",
    "wiiu_karts_cat": "Four sprites from a " + HD_KARTS + ", in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it, glossy modern cartoon 3D rendering in soft daylight. All are the same tiny orange go-kart with fat "
    "black tyres and two chrome exhaust pipes, driven by the same round orange tabby cat in a blue racing helmet with its "
    "ears poking out. Top left: seen exactly from behind and slightly above, driving straight ahead. Top right: from "
    "behind, steering into a left bend, kart and cat turned and leaning to the left. Bottom left: from behind, steering "
    "into a right bend, kart and cat turned and leaning to the right. Bottom right: from behind, straight ahead, the cat "
    "throwing one paw up in the air for joy." + ON_GREEN,
    "wiiu_karts_props": "Four sprites from a " + HD_KARTS + ", in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it, glossy modern cartoon 3D rendering in soft daylight, none of them green. Top left: a tiny purple "
    "go-kart driven by a lanky purple frog with yellow goggles, seen exactly from behind and slightly above. Top right: a "
    "tiny silver and red go-kart driven by a little round robot with a propeller on its hat, seen exactly from behind and "
    "slightly above. Bottom left: a floating item: a spinning toy windmill of four bright petals in red, yellow, blue and "
    "pink inside a clear shining bubble. Bottom right: a tall roadside tower of five big colourful toy building blocks "
    "with a bunch of balloons tied to its top." + ON_GREEN,
    # The Nintendo DS card's game, Budling on two screens (ds_lite_screens.py): the sky behind both, and its sprites.
    "nds_budling_sky": "The far background of a " + POCKET_2007 + ", for two screens one above the other: a bright blue sky "
    "with soft white clouds, paler towards the bottom, with small grassy floating islands and thin waterfalls hazy in the far "
    "distance, two of them in the upper half and two in the lower half, near the left and right edges. The middle is open "
    "sky. Nothing near, no characters. Tall portrait, 2:3.",
    "nds_budling_hero": "Four sprites from a " + POCKET_2007 + ", in a 2x2 grid of four equal square panels, each whole with "
    "a margin round it. All are the same character: a little round green sprout creature with big friendly eyes, a two-leaf "
    "sprout on its head, stubby arms and orange shoes. Top left: running to the right, seen side-on, one shoe forward. Top "
    "right: running to the right, seen side-on, the other shoe forward. Bottom left: leaping up to the right, arms up. Bottom "
    "right: facing the viewer, cheering, holding a golden seed over its head." + ON_MAGENTA,
    "nds_budling_props": "Four sprites from a " + POCKET_2007 + ", in a 2x2 grid of four equal square panels, each whole with "
    "a margin round it, seen exactly side-on. Top left: a wide floating island, its flat grassy top level and straight, brown "
    "rock tapering underneath. Top right: one big open flower with orange-red petals and a yellow middle, facing the viewer, "
    "with no stem. Bottom left: one shining golden seed, a pointed teardrop. Bottom right: one broad green heart-shaped leaf "
    "on a very short stalk." + ON_MAGENTA,
    # The Nintendo 3DS card's game, Powder Peak on two screens (n3ds_screens.py): what lies past its slope, its sprites, its map.
    "n3ds_peak_horizon": "The far background of a " + POCKET_2011 + ", as one very wide panorama seen straight on from high up a "
    "mountain: a range of jagged snowy peaks in the sun with blue shadows, a deep blue sky above them, paler towards the "
    "peaks, and a thin band of far, dark pine forest along the bottom edge, which is perfectly straight and horizontal. The "
    "peaks fill the lower half. No slope near, no characters. Wide landscape, 3:2.",
    "n3ds_peak_rider": "Four sprites from a " + POCKET_2011 + ", in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it. All are the same snowboarder, seen from behind and slightly above, riding away from the viewer: an "
    "orange jacket, dark olive trousers, a grey woolly hat, black gloves, a black and orange snowboard. Top left: "
    "riding straight down, knees bent, arms out a little. Top right: carving hard to the left, body leaning to the left, one "
    "hand near the snow, the board on its edge. Bottom left: carving hard to the right, body leaning to the right, the board "
    "on its edge. Bottom right: high in a jump, knees tucked up, one hand holding the board's edge, the other arm up." + ON_MAGENTA,
    "n3ds_peak_props": "Four sprites from a " + POCKET_2011 + ", in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it, seen exactly side-on. Top left: a tall narrow pine tree heavy with snow. Top right: a slalom gate's "
    "flag: two thin upright poles close together with a red cloth panel between them. Bottom left: the same gate with a "
    "blue cloth panel. Bottom right: a wide, low ramp of packed snow seen from straight in front, its smooth face "
    "towards the viewer, two orange stripes painted across its lip." + ON_MAGENTA,
    "n3ds_peak_map": "A ski resort's piste map without any lettering, hand painted in the classic way for a " + POCKET_2011 +
    ": one whole snowy mountain seen from the front and slightly above, its rocky summit near the top edge, wide open white "
    "slopes winding down through dark pine woods to a tiny village of wooden chalets at the bottom edge, a pale blue sky "
    "round the summit. No lines, arrows, symbols or people. Landscape 4:3.",
    # The Switch card's game, Canopy Runners remade in HD: its forest and sprites (switch_screens.py).
    "switch_canopy_forest": "The far background of a " + CANOPY_GAME + ", as one very wide panorama seen straight on from high in the "
    "treetops: huge misty tree trunks and hanging vines in pale green haze, broad golden shafts of sunlight slanting down from the "
    "upper left, soft leaf masses along the top edge, the forest floor lost in bright mist far below. Soft and pale all over, with no "
    "strong contrast, so that sprites stand out in front of it. No branches or platforms near, no characters, no machines. Wide "
    "landscape, 3:2.",
    "switch_canopy_tala": "Four sprites from a " + CANOPY_GAME + ", in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it. All are the same character, an original young explorer aged about ten, seen exactly side-on and facing right: a "
    "bright yellow rain poncho with its hood down, brown hair in two short plaits, blue shorts over leggings, yellow rubber boots. "
    "Top left: running to the right, one boot far forward, arms pumping. Top right: running to the right, the other boot forward, "
    "knees passing. Bottom left: leaping up and to the right, one arm stretched up, poncho flying. Bottom right: hanging from both "
    "hands held together straight above the head, as from a rope (no rope drawn), legs swinging forward to the right." + ON_MAGENTA,
    "switch_canopy_props": "Four sprites from a " + CANOPY_GAME + ", in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it, seen exactly side-on. Top left: a thick, long, level tree branch used as a platform, its top flat and covered in "
    "bright green moss, short vines hanging under it, both ends cut off round. Top right: one shining bronze bell hanging from a short "
    "loop of vine. Bottom left: a small rusty flying machine facing left, with a propeller on top, one round lamp for an eye and a "
    "round saw blade in front. Bottom right: one giant round green leaf like a springy trampoline, seen side-on, on a short curled "
    "stalk." + ON_MAGENTA,
    # The Steam Deck card's game, Titan Frame remade in HD (steam_deck_screens.py): the canyon behind, its ground and its sprites.
    "steam_titan_canyon": "The far background of a " + TITAN_GAME + ", as one very wide panorama seen straight on from the height of a "
    "giant robot's head: rust-red mesas and canyon walls hazy in the distance, a glass-domed colony with slim towers and pipework right "
    "of the middle, two small pale moons high up, thin dust clouds. The land stands on a perfectly straight horizontal line along the "
    "bottom edge of the picture and fills the lower third; the rest is a smooth salmon and peach sky, brighter near the horizon. No "
    "ground, no robots, no vehicles, no characters. Wide landscape, 3:2.",
    "steam_titan_ground": "A ground texture from a " + TITAN_GAME + ", seen exactly from straight above, filling the whole picture evenly "
    "to every edge: rust-red dusty Martian soil with low flat slabs of cracked darker rock, a few scattered stones and faint broad tyre "
    "tracks. Flat, soft, even light with no long shadows, no horizon, no objects, nothing that stands out. Square.",
    "steam_titan_frame": "Four sprites from a " + TITAN_GAME + ", in a 2x2 grid of four equal square panels, each whole with a margin "
    "round it. All are the same original giant walking war machine, battered plates painted grey and bright orange, a square missile pod "
    "on each shoulder, a long heavy cannon for a right arm and a three-fingered left hand, seen exactly from behind and slightly above, "
    "as the player sees it, facing away into the picture. Top left: standing upright, whole from head to feet, both arms raised level "
    "and pointing straight ahead, away from the viewer. Top right: the same pose and size, striding, its left foot forward. Bottom left: "
    "the same pose and size, striding, its right foot forward. Bottom right: the same pose and size, standing, the lids of both "
    "shoulder pods open." + ON_MAGENTA,
    "steam_titan_foes": "Four sprites from a " + TITAN_GAME + ", in a 2x2 grid of four equal square panels, each whole with a margin "
    "round it. Top left: an enemy battle tank in dark olive green with one glowing red lamp, seen exactly from the front, its gun "
    "pointing at the viewer a little to one side. Top right: the same tank from the front, wrecked, blackened and broken, its gun "
    "drooping, no flames. Bottom left: a huge enemy walking machine like a crab, dark olive green and gunmetal, six thick jointed legs "
    "spread wide, one big glowing red eye in the middle of its body and two gun barrels under it, seen exactly from the front. Bottom "
    "right: one big round explosion, a bright yellow-white heart in billowing orange fire with a dark smoky rim and flying sparks." + ON_MAGENTA,
    # The CPS-1 card's game, Stormfist (cps1_screens.py): its stage, its two fighters' poses, and the fighters' faces round the screen's glass.
    "cps1_storm_stage": "The empty stage of a " + STORM_GAME + ", seen exactly side-on as the game's camera sees it: a stone temple courtyard "
    "on a stormy island at night, its wet flagged floor a level band across the bottom quarter of the picture, seen from a little above; "
    "behind it a low stone balustrade, two carved pillars with lit orange lanterns, a big bronze gong on a red wooden frame, and a few "
    "small bald monks sitting cross-legged far back; beyond, dark sea stacks with a pagoda and the sea under blue-violet storm clouds "
    "with one distant fork of lightning. No fighters and nobody standing. Wide landscape, 3:2." + SPRITES_16,
    "cps1_storm_kira": POSES_9 + STORM_GAME + POSES_LAID + "The character, the same in every panel, facing right and seen exactly side-on: a young "
    "woman with short silver hair, a short white jacket trimmed with gold, a black top, black shorts, bare legs, white boots with gold "
    "edges and bright blue gloves. Top row: in her fighting stance, fists up, knees bent; the same stance a moment later, a little lower, "
    "her fists moved; stepping forward to the right in her guard. Middle row: a straight punch, her front arm stretched out level; a high "
    "kick, her leg stretched out level at head height; a leaping uppercut, off the ground, one fist straight up over her head. Bottom "
    "row: lunging low with both palms thrust forward together; guarding, her forearms crossed in front of her face, leaning back; "
    "standing tall in triumph, one fist raised to the sky." + SPRITES_16 + ON_GREEN,
    "cps1_storm_osho": POSES_9 + STORM_GAME + POSES_LAID + "The character, the same in every panel, facing left and seen exactly side-on: a stocky "
    "old bald monk with a long white beard, saffron orange robes with a dark red sash, big wooden prayer beads round his neck, bound "
    "shins and sandals. Top row: in his fighting stance, one palm forward, knees bent; the same stance a moment later, a little lower, "
    "his palms moved; stepping forward to the left with his palms up. Middle row: a palm strike, his front arm stretched out level to the "
    "left; guarding, both forearms up in front of his face; struck in the face, his head thrown back, bending backwards to the right. "
    "Bottom row: doubled over, struck in the stomach; flying backwards through the air to the right, his feet off the ground; lying flat "
    "on his back on the ground." + SPRITES_16 + ON_GREEN,
    "cps1_storm_faces": "Twelve small portraits in a 4x3 grid of twelve equal square panels, edge to edge with a thin black line between "
    "them: the heads and shoulders of twelve different original fighters from a " + STORM_GAME + ", men and women of every build, age and "
    "country, each with a strong expression, drawn as early-1990s comic book art with bold ink lines and flat bright colours, on a flat "
    "turquoise background. The first is a young woman with short silver hair and a white jacket, the second a bald old monk with a long "
    "white beard and orange robes.",
    # The CPS-2 card's game, Concrete Knuckles (cps2_screens.py): two stretches of its street, its heroine, and the gang's two kinds.
    "cps2_conk_street1": "A stretch of the scrolling background of a " + KNUCKLES_GAME + ", seen exactly side-on and flat, as a long frontage with "
    "no perspective: a rain-slick city street at night, shop fronts with steel shutters and glowing neon shapes in pink and cyan, a red "
    "telephone box, a lit doorway with steps, an iron fire escape above, dustbins; in front of them a kerb and a wide band of wet tarmac "
    "filling the bottom third, reflecting the neon. Nobody in it. No lettering on any sign. Wide landscape, 3:2." + SPRITES_16,
    "cps2_conk_street2": "A stretch of the scrolling background of a " + KNUCKLES_GAME + ", seen exactly side-on and flat, as a long frontage with "
    "no perspective: a rain-slick city street at night, the green iron railings and round lamps of a subway entrance, a high chain-link "
    "fence with a purple night skyline of lit towers behind it, a parked battered yellow van, a brick wall with a big painted mural of "
    "abstract shapes; in front of them a kerb and a wide band of wet tarmac filling the bottom third, reflecting the lights. Nobody in "
    "it. No lettering on any sign. Wide landscape, 3:2." + SPRITES_16,
    "cps2_conk_cass": POSES_9 + KNUCKLES_GAME + POSES_LAID + "The character, the same in every panel, facing right and seen exactly side-on: an "
    "athletic young woman with long brown hair in a ponytail, a short red leather jacket over a white vest, dark blue jeans, red boots "
    "and fingerless black gloves. Top row: in her fighting stance, fists up; walking to the right, her left leg forward; walking to the "
    "right, her legs passing each other. Middle row: walking to the right, her right leg forward; a straight punch, her front arm stretched "
    "out level; a swinging hook with her other fist, her body turned into it. Bottom row: a high side kick, her leg stretched out level at "
    "chest height; a flying kick in the air to the right, one leg stretched out, the other tucked under; a leaping uppercut, one fist "
    "straight up over her head." + SPRITES_16 + ON_GREEN,
    "cps2_conk_thug": POSES_9 + KNUCKLES_GAME + POSES_LAID + "The character, the same in every panel, facing left and seen exactly side-on: a street "
    "thug with a purple bandana and dark glasses, a sleeveless purple leather waistcoat, bare tattooed arms, purple trousers and black "
    "boots. Top row: standing with his fists up; walking to the left, one leg forward; walking to the left, his legs passing each other. "
    "Middle row: a swinging punch to the left; raising a lead pipe over his head in both hands; struck in the face, his head thrown back. "
    "Bottom row: doubled over, struck in the stomach; flying backwards through the air to the right, his feet off the ground; lying flat "
    "on his back on the ground." + SPRITES_16 + ON_GREEN,
    "cps2_conk_brute": POSES_9 + KNUCKLES_GAME + POSES_LAID + "The character, the same in every panel, facing left and seen exactly side-on: a huge, "
    "fat, enormously strong gang boss, twice as broad as other men, a tall orange mohican, a spiked shoulder pad, a torn green vest, "
    "striped trousers and heavy boots. Top row: standing with his big fists up; walking to the left, one leg forward; walking to the left, "
    "his legs passing each other. Middle row: both fists raised together high over his head; slamming both fists down in front of him; "
    "struck in the face, his head thrown back. Bottom row: doubled over, struck in the stomach; flying backwards through the air to the "
    "right, his feet off the ground; lying flat on his back on the ground." + SPRITES_16 + ON_GREEN,
    # The CPS card's game, Crimson Kunai (cps_screens.py): its sky, two stretches of its path, its ninja, his foes and the iron spider.
    "cps_kunai_far": "The far background of a " + KUNAI_GAME + ", seen exactly side-on: a deep blue night sky with an enormous red full moon a little "
    "right of the middle, thin dark clouds crossing it, a tall black castle on a crag against the moon with a few lit windows, and below, layers "
    "of blue misty pine ridges down to the foot of the picture. Nobody in it. Wide landscape, 3:2." + SPRITES_16,
    "cps_kunai_near1": "A stretch of the scrolling foreground of a " + KUNAI_GAME + ", seen exactly side-on and flat, with no perspective: a level path "
    "along the top of a mossy rock face, whose flat top edge runs dead straight and unbroken across the whole picture at three quarters of the way "
    "down, the rock face filling everything under it; on the path, growing up out of the top of the picture, a few thick bamboo stems on the left and "
    "right, a stone lantern with an orange light, ferns, and a low wooden fence. Nobody in it. Wide landscape, 3:2." + SPRITES_16 + ON_MAGENTA,
    "cps_kunai_near2": "A stretch of the scrolling foreground of a " + KUNAI_GAME + ", seen exactly side-on and flat, with no perspective: the long tiled "
    "roof of a Japanese castle wall, whose flat top edge runs dead straight and unbroken across the whole picture at three quarters of the way down, "
    "with white plaster and dark beams filling everything under it; standing on the roof, two golden fish ornaments, a wooden watchtower's legs on the "
    "right going up out of the picture, and a tattered red banner on a pole. Nobody in it. Wide landscape, 3:2." + SPRITES_16 + ON_MAGENTA,
    "cps_kunai_ninja": POSES_16 + KUNAI_GAME + FRAMES_LAID + "The character, the same in every panel, facing right and seen exactly side-on: a lean ninja "
    "in black with a hood and mask, black armoured forearms and shins, a red sash and a very long crimson scarf streaming behind him to the left, a "
    "straight sword on his back. Top row: four consecutive frames of a fast run to the right, leaning forward: left foot landing; legs passing; right "
    "foot pushing off in a long stride; legs passing the other way. Second row: two more frames of the same run, a long stride and both feet off the "
    "ground; standing ready with his knees bent; crouching low on landing. Third row: his front arm drawn back with a throwing knife; that arm flung "
    "out level, the knife just gone; his sword drawn back over his shoulder; his sword swung right round in front of him at full stretch. Bottom row: "
    "leaping up with one knee raised; curled tight in a somersault; falling with his sword held over his head in both hands; clinging to an unseen wall "
    "on his right with both hands and feet." + SPRITES_16 + ON_GREEN,
    "cps_kunai_foe": POSES_9 + KUNAI_GAME + POSES_LAID + "The character, the same in every panel, facing left and seen exactly side-on: an enemy ninja in "
    "pale grey with a steel mask, a dark blue sash and two short curved swords. Top row: three consecutive frames of a run to the left. Middle row: "
    "standing with both swords up; slashing to the left with one sword at full stretch; throwing a steel star to the left. Bottom row: struck in the "
    "chest, arched backwards to the right; flying backwards through the air to the right, his feet off the ground; down on his knees, falling." +
    SPRITES_16 + ON_GREEN,
    "cps_kunai_spider": "Four poses of one original machine from a " + KUNAI_GAME + ", in a 2x2 grid of four equal square panels, each whole with a margin "
    "round it, all at the same scale with its feet at the same height in their panels: a giant mechanical spider of black iron plates, brass rivets and "
    "red lacquered wood, as big as a cart, a demon mask with glowing yellow eyes on its front, eight jointed iron legs with blade tips, facing left and "
    "seen exactly side-on. First: standing. Second: walking, its legs the other way. Third: rearing up, its two front legs raised high to strike. "
    "Fourth: broken, leaning over, its plates split open with fire inside." + SPRITES_16 + ON_GREEN,
    # The CPS-3 card's game, Ironpetal (cps3_screens.py): its stage, its swordswoman at rest and at her strokes, and the giant she fights.
    "cps3_petal_stage": "The empty stage of a " + PETAL_GAME + ", seen exactly side-on as the game's camera sees it: a castle town's square on a bright "
    "spring day, its pale paved ground a level band across the bottom quarter of the picture, seen from a little above; behind it a low wooden fence "
    "with a small crowd of townspeople in kimonos looking over it, wooden houses with blue tiled roofs, two great cherry trees in full pink blossom at "
    "either side reaching over the top, a white castle on a green hill far off in the middle, and a clear blue sky with a few white clouds. No "
    "fighters and nobody on the paving. Wide landscape, 3:2." + SPRITES_32,
    "cps3_petal_keyart": "The title picture of a " + PETAL_GAME + ": on the right half, close up from the waist, a young swordswoman with long black hair tied "
    "high with a white ribbon and a pink kimono with white flowers, a slender silver sword held level before her eyes, calm and fierce; behind her on the "
    "left, huge and dark, the head and shoulders of a giant samurai in black, red and gold armour with a white horned demon mask and a great mane of white "
    "hair; cherry petals streaming across everything on the wind, a deep red sun behind them both. Keep the bottom third simple and dark: a title will be "
    "printed there later. Wide landscape, 3:2." + SPRITES_32,
    "cps3_petal_sayo1": POSES_16 + PETAL_GAME + FRAMES_LAID + "The character, the same in every panel, facing right and seen exactly side-on: a young "
    "swordswoman with long black hair tied high with a white ribbon, a short pink kimono with white flowers and long hanging sleeves, a dark red sash, "
    "bare legs, white socks and sandals, and a slender silver sword. Top row: four consecutive frames of her standing ready, the sword held forward in "
    "both hands, breathing, her hair and sleeves swaying. Second row: four consecutive frames of her walking forward to the right in the same guard. "
    "Third row: blocking, her sword held upright across her body; springing straight up, knees bent; diving down through the air with the sword raised "
    "over her head; landing in a deep crouch. Bottom row: struck, bent backwards; sliding back on her heels, leaning forward; putting her sword back in "
    "its sheath; standing calm with her eyes closed, the sword sheathed at her side." + SPRITES_32 + ON_GREEN,
    "cps3_petal_sayo2": POSES_16 + PETAL_GAME + FRAMES_LAID + "The character, the same in every panel, facing right and seen exactly side-on: a young "
    "swordswoman with long black hair tied high with a white ribbon, a short pink kimono with white flowers and long hanging sleeves, a dark red sash, "
    "bare legs, white socks and sandals, and a slender silver sword. Each row is one sword stroke in four consecutive frames, with no trail or light "
    "drawn after the blade. Top row: a level slash to the right: drawing back; stepping in; the blade level at full stretch; following through. Second "
    "row: a rising slash: crouching with the blade low behind her; coming up; the blade straight out and up; the blade high over her head. Third row: a "
    "spinning slash: turning her back; her back to us, hair flying; the blade sweeping round level; the end of the turn, low. Bottom row: a downward "
    "slash from the air: both hands over her head; the blade coming down; the blade down in front; kneeling with the blade on the ground." + SPRITES_32 + ON_GREEN,
    "cps3_petal_ogre": POSES_9 + PETAL_GAME + POSES_LAID + "The character, the same in every panel, facing left and seen exactly side-on: a giant of a "
    "samurai, as broad as a door, in heavy blackened armour laced in red and gold, a white horned demon mask, a huge mane of white hair and a very long "
    "curved sword held in both hands. Top row: standing ready, the sword upright before him; the same a moment later, his shoulders risen and his mane "
    "swaying; stepping forward to the left. Middle row: the sword raised high behind his head; the sword halfway down, swinging forward; the blow "
    "finished, the blade struck into the ground in front of him to the left. Bottom row: struck, his upper body thrown back; down on one knee, leaning on "
    "his sword; fallen forward on his hands, his head hanging, his mask broken." + SPRITES_32 + ON_GREEN,
    # The Atomiswave card's game, Scrapheap Commandos (atomiswave_screens.py): its sky, two stretches of its junkyard, its commando, his foes, the walking
    # crane and the title's picture.
    "atomiswave_scrap_far": "The far background of a " + SCRAP_GAME + ", seen exactly side-on: a bright late afternoon, a clear turquoise sky turning "
    "golden at the horizon with a few big cream-coloured clouds, a low yellow sun; below, hazy in the distance, mountains of stacked crushed cars, two "
    "huge harbour cranes with hooks, factory chimneys and a far-off city of towers, all in pale blue-violet and gold haze. Nothing near. Nobody in it. Wide "
    "landscape, 3:2." + SPRITES_640,
    "atomiswave_scrap_near1": "A stretch of the scrolling foreground of a " + SCRAP_GAME + ", seen exactly side-on and flat, with no perspective: a level "
    "road of packed sand and rusty steel plates, whose flat top edge runs dead straight and unbroken across the whole picture at three quarters of the "
    "way down, with buried gears, pipes and tyres in the earth filling everything under it; standing on the road along its far side, a wall of stacked "
    "crushed cars in faded red, blue and cream reaching a third of the picture's height, a leaning road sign with no words on it, a heap of tyres, oil "
    "drums. Nobody in it. Wide landscape, 3:2." + SPRITES_640 + ON_MAGENTA,
    "atomiswave_scrap_near2": "A stretch of the scrolling foreground of a " + SCRAP_GAME + ", seen exactly side-on and flat, with no perspective: a level "
    "road of packed sand and rusty steel plates, whose flat top edge runs dead straight and unbroken across the whole picture at three quarters of the "
    "way down, with buried gears, pipes and tyres in the earth filling everything under it; standing on the road along its far side, a scrapyard's "
    "broken corrugated iron fence, an old yellow school bus half crushed on its side, a stack of washing machines and a low workshop with a tin "
    "roof. Nobody in it. Wide landscape, 3:2." + SPRITES_640 + ON_MAGENTA,
    "atomiswave_scrap_hero": POSES_16 + SCRAP_GAME + ", in a 4x4 grid of sixteen equal square panels, each frame whole from head to feet with a margin round "
    "it, gun included, all at exactly the same scale with the feet at the same height in their panels. The character, the same in every panel, facing right "
    "and seen exactly side-on: a stocky commando whose face is hidden behind a dark welding mask, in bulky home-made armour of red oil-drum plates, "
    "hubcap shoulder pads and a yellow diamond road sign with no words on his back, blue work trousers, heavy brown boots, and a big home-made gun "
    "built from chromed exhaust pipes, held in both hands. Realistic proportions, no bandana, no military uniform. Top row: standing ready with the "
    "gun level; the same a moment later, his shoulders risen; standing and firing level, no flash drawn; the same with the gun kicked back. Second "
    "row: four consecutive frames of a run to the right with the gun held level: left foot landing; legs passing; right foot pushing off in a long "
    "stride; legs passing the other way. Third row: two more frames of the same run; crouching low on one knee and firing level; standing and aiming "
    "the gun up and forward at forty-five degrees. Bottom row: leaping up with both knees bent, the gun level; falling with his legs apart, the gun "
    "aimed down and forward; throwing something overarm with one hand, the gun in the other; standing with the gun raised over his head in one "
    "fist, cheering." + SPRITES_640 + ON_GREEN,
    "atomiswave_scrap_foes": POSES_9 + SCRAP_GAME + ", in a 3x3 grid of nine equal square panels, each whole with a margin round it, its feet at the same "
    "height in its panel. Facing left and seen exactly side-on. The top two rows are one clanking robot made of a white washing machine with a round glass "
    "door for its face, thin steel legs, and claw arms, one of them a drainpipe gun: three consecutive frames of it walking to the left; firing its "
    "drainpipe to the left, no flash drawn; struck, bent backwards to the right with its door cracked; flying apart, its panels, springs and legs coming "
    "off. The bottom row is one small flying robot made of a toaster hanging under a desk fan, with one red eye: hovering; tilted forward to the left, "
    "diving; broken in two." + SPRITES_640 + ON_GREEN,
    "atomiswave_scrap_crane": "Four poses of one original machine from a " + SCRAP_GAME + ", in a 2x2 grid of four equal square panels, each whole with a margin "
    "round it, all at the same scale with its feet at the same height in their panels: an enormous walking tank made of an old yellow dockside crane: two "
    "huge jointed steel legs with flat feet, a rusty yellow cab with black warning stripes and two round headlamps for eyes, a cannon made of a "
    "boiler, and a short crane arm over its head with a wrecking ball hanging on a chain. Facing left and seen exactly side-on. First: standing. "
    "Second: stepping forward to the left, one foot raised. Third: leaning back with its arm drawn up, the wrecking ball swung high behind it. "
    "Fourth: broken, leaning over, its plates burst open with fire inside and one headlamp out." + SPRITES_640 + ON_GREEN,
    "atomiswave_scrap_keyart": "The title picture of a " + SCRAP_GAME + ": two stocky commandos whose faces are hidden behind dark welding masks, one in red "
    "oil-drum armour and one in blue, hubcap shoulder pads, back to back on a heap of crushed cars, firing big home-made guns built from chromed "
    "exhaust pipes to the left and right; behind them, towering, a walking tank made of a yellow dockside crane with round headlamp eyes and a wrecking "
    "ball; robots made of washing machines climbing up; sparks, flying bolts, a bright turquoise and gold evening sky. Keep the top third simpler, mostly "
    "sky and smoke: a title will be printed there later. Landscape, 4:3." + SPRITES_640,
    # The Arcade card's game, Hive Hustle, and the MAME card's, Museum Mayhem: their cabinets' artwork (arcade_midway_print.py, mame_print.py).
    "arcade_hive_side": "Side art for a fictional 1980 arcade cabinet, " + STENCILLED + "Exactly five colours: a plain flat bright yellow background (#F8D80C), black, "
    "sky blue (#1E9AD6), tomato red (#E8443C) and white only in the eyes. In the middle, one above the other and overlapping: an enormous, startled "
    "sky-blue hornet with a pointed stinger, short blue wings, crossed feelers and a wide open red mouth, rearing up and looking down; below it a small, "
    "plump, calm honeybee in the same bright yellow as the background with two black stripes, black outlines and round red eyes, striding away on its "
    "little legs with a sly smile. Behind them, joining the two, a broad black sweep like a trail of speed, streaked with thin sky-blue lines, curving "
    "down from the top left to the bottom right, where it ends in ragged brush strokes; to the left and right of the bee stand chunky black pieces of a "
    "honeycomb maze, each edged with a sky-blue line and with a dark red bar inside it. The top quarter and a margin all round are plain yellow. "
    "Portrait, two thirds as wide as it is tall.",
    "arcade_hive_cast": "Four drawings of the two original characters of a fictional 1980 maze game, in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it, " + STENCILLED + "The hero is a small, plump, bright yellow honeybee with two black stripes, round red eyes, little white wings "
    "and a sly smile; the chaser is a big sky-blue hornet with a pointed stinger, short pale blue wings and a wide open red mouth. Top left: the hero "
    "striding to the left, seen from the side. Top right: the chaser flying to the left, seen from the side, its mouth open. Bottom left: the hero's "
    "head and shoulders, looking to the left. Bottom right: the chaser's head and shoulders, looking to the right, startled." + ON_GREEN,
    "mame_museum_cast": "Four drawings of the original characters of a fictional 1981 platform game set in a museum at night, in a 2x2 grid of four equal square "
    "panels, each whole with a margin round it. The hero is an old night watchman: round and short, a bushy white walrus beard, a dark blue uniform with "
    "brass buttons, a peaked cap and a big yellow torch. The thief is a black and white cat in a black eye mask, a knitted cap and a black and white "
    "striped jumper, with a sack. Top left: the watchman running to the right with his torch held out, whole from head to feet. Top right: the thief "
    "running to the left with the full sack over its shoulder, whole from head to feet. Bottom left: the watchman's head and shoulders, smiling at the "
    "viewer. Bottom right: the thief's head and shoulders, grinning at the viewer." + CARTOON_1981 + ON_GREEN,
    "mame_museum_guards": "Four drawings of the exhibits of a fictional 1981 platform game set in a museum at night, in a 2x2 grid of four equal square panels, each "
    "whole with a margin round it. Top left: the skull of a tyrannosaurus, ivory, seen from the side, looking to the right, its jaws open. Top right: a "
    "mummy's head and shoulders wrapped in pale bandages, two round surprised eyes looking out. Bottom left: a whole tyrannosaurus skeleton, ivory, "
    "walking to the right on its base. Bottom right: a big sparkling blue diamond." + CARTOON_1981 + ON_GREEN,
    # The FinalBurn Neo card's game, Hoop Heroes (fbneo_screens.py): its court, its basket, its dunker, his rival and the title's picture.
    "fbneo_hoop_court": "The empty stage of a " + HOOP_GAME + ", seen side-on as the game's camera sees it, from a little above: an indoor street-ball arena at "
    "night. The bottom two fifths of the picture are a polished golden wooden floor in perspective with a painted white sideline, a red key and a big blue "
    "circle; behind it a low wall of blank coloured boards, then a dense, lively crowd in bright clothes, then dark steel rafters with rows of white and amber "
    "spotlights. No players, no ball, no basket and no hoop anywhere. Nothing written on the boards or the floor. Wide landscape, 3:2." + SPRITES_32,
    "fbneo_hoop_props": "Four drawings for a " + HOOP_GAME + ", in a 2x2 grid of four equal square panels, each whole with a margin round it. Top left: a basketball "
    "stand seen exactly side-on, the court to its left: a padded blue pole on the right, a steel arm reaching left, the edge of a clear backboard, and at its left "
    "a level orange-red rim with a white rope net hanging still. Top right: exactly the same stand at the same scale and place, the rim bent down a little and the net "
    "flying upwards as a ball drops through it. Bottom left: an orange basketball. Bottom right: the same basketball wrapped in roaring yellow and "
    "orange flames that trail off to the left." + SPRITES_32 + ON_GREEN,
    "fbneo_hoop_ace": POSES_16 + HOOP_GAME + HOOP_LAID + "The character, the same in every panel, facing right and seen exactly side-on: a very tall, muscular Black "
    "player with a high flat-top haircut and a big grin, an orange sleeveless vest and long orange shorts with white stripes, a white headband, one long white "
    "sock and huge white and orange trainers; nothing on him is green. Top row: four consecutive frames of him running to the right as he dribbles, one hand "
    "pushing down at his side. Second row: standing low and ready, one hand out to dribble; spinning round with his back to us; pulling up, both hands at his "
    "chest; taking off from one foot, one arm swinging up. Third row: in the air, legs tucked, one arm stretched high above his head with an open hand; in the "
    "air, legs split wide, the arm cocked far back behind his head; in the air, slamming the arm down in front of him; hanging by one hand from something "
    "above, knees up, shouting. Bottom row: landing in a deep crouch; a jump shot, both arms up, the wrist bent; punching the air with a roar; standing with "
    "his arms folded, grinning at us." + SPRITES_32 + ON_GREEN,
    "fbneo_hoop_rival": POSES_9 + HOOP_GAME + POSES_LAID + "No ball anywhere. The character, the same in every panel, facing left and seen exactly side-on: a broad, "
    "heavy-set white player with a blond crew cut and a moustache, a royal blue sleeveless vest and long blue shorts with yellow stripes, black knee pads "
    "and black trainers; nothing on him is green. Top row: crouched in defence, arms spread wide; the same a moment later, shuffled sideways; lunging forward to "
    "the left, one arm stretched out to steal the ball. Middle row: leaping to block, both arms straight up; stumbling backwards off balance, arms windmilling; "
    "sitting on the floor, dazed. Bottom row: running to the left; running to the left, the other leg forward; standing with both hands on his head in "
    "despair." + SPRITES_32 + ON_GREEN,
    "fbneo_hoop_keyart": "The title picture of a " + HOOP_GAME + ": seen from under the basket, a very tall, muscular Black player with a high flat-top haircut, a white "
    "headband and an orange vest and shorts flies straight at us, one arm swinging a burning basketball down with a trail of yellow and orange fire, roaring "
    "with joy; behind him an arena full of spotlights and crowd in deep blue and purple, and a broad blond rival in blue knocked aside below. Keep the lower "
    "third simpler and dark: a title will be printed there later. Landscape, 4:3." + SPRITES_32,
    # The Daphne card's laserdisc game, Cinderspire, as its cabinet has it: three painted scenes, its hero's frames, the thing in the spire, and the side art.
    "daphne_spire_hall": LASERDISC + "an empty scene with nobody in it, seen side-on like a stage: a tall hall inside a burnt-out tower, a stone walkway running "
    "level across the lower third from the left edge, broken off in the middle over a deep glowing orange pit, and going on again on the right up to a small "
    "arched doorway; thick dark roots and thorns creeping over the walls, cold blue moonlight from high windows, warm firelight from below. Rich painted "
    "background, no characters and no creatures. Landscape 4:3.",
    "daphne_spire_well": LASERDISC + "an empty scene with nobody in it, seen side-on like a stage: a round chamber of purple-blue stone with a wide, level, cracked "
    "floor across the lower quarter, a huge jagged hole in the wall on the right with darkness and glowing embers behind it, broken lamps on chains, a tall "
    "stained glass window on the left letting in moonlight. Rich painted background, no characters and no creatures. Landscape 4:3.",
    "daphne_spire_door": LASERDISC + "an empty scene with nobody in it, seen side-on like a stage: the foot of a spiral stair in a crumbling tower, a level floor of "
    "flagstones across the lower quarter, on the left a low round-topped wooden door standing open with warm golden light beyond it, on the right the stair "
    "falling to pieces in smoke and fire. Rich painted background, no characters and no creatures. Landscape 4:3.",
    "daphne_spire_wick1": POSES_16 + "fictional 1983 laserdisc arcade game, all seen exactly side-on and facing right" + FRAMES_LAID + SPIRE_CEL + WICK + "The first two rows: "
    "eight consecutive frames of one complete running cycle to the right, knees high, arms pumping, scarf and coat tails streaming to the left. Third row: skidding "
    "to a stop, leaning far back, arms windmilling; peering down over an edge in alarm; crouching low, about to leap; leaping through the air in a great "
    "stride, arms and legs stretched out. Bottom row: landing on one knee; looking up, mouth wide open in fright, hair on end; pulling the sword out of his belt; "
    "holding the sword up high over his shoulder in both hands, teeth gritted." + ON_GREEN,
    "daphne_spire_wick2": POSES_9 + "fictional 1983 laserdisc arcade game, all seen exactly side-on" + POSES_LAID + SPIRE_CEL + WICK + "Top row, facing right: starting a great swing of the "
    "sword, blade behind his head; the blade level in front of him at full stretch; the swing finished, twisted right round, one foot off the floor. Middle row: "
    "facing right, leaning back and panting, the sword hanging down; running flat out to the left, looking back over his shoulder; diving headlong to the left through "
    "the air, arms stretched out in front. Bottom row: sitting on the floor against nothing, legs out, scarf over one eye; standing and wiping his brow with a "
    "shy smile; bowing low to us with one arm spread wide." + ON_GREEN,
    "daphne_spire_vine": "Four drawings of one original creature from a fictional 1983 laserdisc arcade game, in a 2x2 grid of four equal square panels, each whole with a "
    "margin round it, all at the same scale, facing left and seen exactly side-on. " + SPIRE_CEL + "The creature: the head of an enormous carnivorous plant, a fat emerald-green pod "
    "like a long muzzle with two halves, rows of crooked ivory thorns along their edges like teeth, a glowing orange and yellow furnace inside, a ragged collar of "
    "lime-green leaves behind it and a short, thick, thorny green stem cut off flat at the right. It has no eyes. Top left: shut, thorns interlocked, a little smoke "
    "curling out. Top right: half open, fire glowing inside. Bottom left: gaping as wide as it can, roaring fire inside. Bottom right: struck, thrown back and "
    "upwards, crumpled, its leaves flying, sparks bursting out." + ON_MAGENTA_ALL,
    "daphne_spire_side": "Side art for the side of a fictional 1983 laserdisc arcade game's cabinet, one cut-out sticker on a plain flat pure black background. " + SPIRE_CEL + "A "
    "colossal thorny vine climbs the whole height of the picture on the right in one great S, emerald green with lime-green leaves and ivory thorns, and at the top "
    "bends over to the left, where its eyeless flower head, a pod like a muzzle full of crooked thorn teeth, breathes a jet of fire down into the middle. The whole "
    "middle of the picture, from side to side, is one big ragged burst of flame, flat golden orange with a lemon-yellow edge and nothing on it at all: a title "
    "will be printed there later. Below it, at the bottom right among the vine's coils, stands a gangly young lamplighter with ginger hair, a long mustard-yellow "
    "scarf, a dark blue tailcoat and purple and white striped trousers, a slim silver sword held high in both hands; under his feet a low heap of glowing "
    "orange cinders. Tall portrait, two thirds as wide as it is tall, everything inside a plain black margin.",
    "daphne_spire_marquee": "A very wide banner painting for the lit sign of a fictional 1983 laserdisc arcade game. " + SPIRE_CEL + "A burning red and orange sunset sky fills "
    "the middle with nothing on it at all, where a title will be printed later; at the far left the dark blue ruins of a castle and the small figure of a gangly young "
    "lamplighter with ginger hair, a long yellow scarf and a dark blue tailcoat running to the right with a slim silver sword; at the far right a tangle of emerald-green "
    "thorny vines with an eyeless, fire-breathing pod full of thorn teeth reaching in to the left over deep blue rocks. All the figures in the middle third of the "
    "height. Wide landscape, 3:2.",
    # The Type X card's game, Voltcrown (typex_screens.py): its stage, its two fighters and the title's picture.
    "typex_volt_stage": "The empty stage of a " + VOLT_GAME + ", seen exactly side-on as the game's camera sees it: the flat roof of a skyscraper at sunset, its pale "
    "stone floor with a big inlaid bronze ring a level band across the bottom quarter of the picture, seen from a little above; behind it a low glass wall with a "
    "cheering crowd of small figures leaning over it, tall steel floodlight masts and humming electric coils with blue sparks at either side; beyond, a huge city of "
    "glass towers glowing gold and rose, their signs plain coloured shapes, and over the middle of them a colossal floating ring of light in the shape of a simple "
    "crown; a blazing orange, magenta and violet sky with long thin clouds. No fighters and nobody on the floor. Wide landscape, 3:2." + VOLT_LOOK,
    "typex_volt_juno1": POSES_9 + VOLT_GAME + POSES_LAID + JUNO + "Top row: his fighting stance, fists up, knees bent, weight on his back foot; the same a moment later, "
    "lower and his fists drawn in; dashing forward to the right, leaning low. Middle row: a fast straight punch with his front arm at full stretch; a heavy punch with "
    "his back arm at full stretch, his whole body turned into it; drawing that arm back after the blow. Bottom row: guarding, both forearms crossed before his face, "
    "pushed back on his heels; struck, his head and shoulders thrown back; victory, standing tall with one fist raised to the sky, cyan lightning round the fist."
    + VOLT_LOOK + ON_GREEN,
    "typex_volt_juno2": POSES_9 + VOLT_GAME + POSES_LAID + JUNO + "Top row: lifting his front knee for a kick; a high roundhouse kick, his leg straight out to the right "
    "at head height; spinning round after it, his back to us, one leg still swinging. Middle row: leaping up, both knees tucked; a flying kick in mid-air, one leg "
    "straight out to the right; landing in a deep crouch, one hand on the ground. Bottom row: crouching with his right fist drawn back low, cyan lightning gathering "
    "round it; a rising uppercut, both feet off the ground, his fist straight up over his head, cyan lightning trailing down his arm; his finisher, both open palms "
    "thrust straight out to the right, cyan lightning crackling round his hands." + VOLT_LOOK + ON_GREEN,
    "typex_volt_sable": POSES_9 + VOLT_GAME + POSES_LAID + "The character, the same in every panel, facing left and seen exactly side-on: a tall, strong woman in sleek white "
    "and gold armour plating over a dark red suit, a glowing red visor across her eyes, a long black ponytail and a short red energy blade on each forearm; nothing on "
    "her is green. Top row: her fighting stance, blades crossed low before her; the same a moment later, lower, her ponytail swaying; striding forward to the left. "
    "Middle row: one blade drawn far back over her shoulder; that blade slashed out to the left at full stretch; guarding, both blades upright before her face. Bottom "
    "row: struck, her head thrown back to the right; doubled over by a blow to the body; knocked off her feet, flying backwards to the right, face up, limbs trailing."
    + VOLT_LOOK + ON_GREEN,
    "typex_volt_keyart": "The title picture of a " + VOLT_GAME + ": two fighters lunging at each other from either side, seen from the waist up and huge, their blows meeting "
    "in the middle in a burst of white light: on the left a lanky young man with a shaved head, glowing bright cyan circuit tattoos down his bare forearms and a cropped "
    "black jacket, blue lightning round his fist; on the right a tall woman in sleek white and gold armour with a glowing red visor, a long black ponytail and a red "
    "energy blade on her forearm; behind them a city of glass towers at sunset under a blazing orange and violet sky. Keep the middle of the lower half simple: a title "
    "will be printed there later. Wide landscape, 3:2." + VOLT_LOOK,
    # The PC Arcade Systems card's game, Groove Courier (pcarcade_screens.py): its street, its skater, the people dancing along and the billboard's picture.
    "pcarcade_groove_street": "The empty background of a " + COURIER_GAME + ": a wide cartoon city street seen straight down its middle, perfectly symmetrical about the "
    "centre, the road running away to a low horizon at the middle of the picture; leaning, bouncy pastel buildings with round balconies and striped awnings on both "
    "sides, giant round loudspeakers stacked on the pavements, strings of coloured bunting across the street, a big yellow sun with simple rays behind a clock tower at "
    "the far end, and a cyan sky. The road itself is plain and dark violet. No people, no vehicles. Wide landscape, 3:2." + COURIER_LOOK,
    "pcarcade_groove_pip1": POSES_9 + COURIER_GAME + POSES_LAID + PIP + "She is dancing on her skates, facing us. Top row: grooving, knees bent, leaning on her left leg, "
    "elbows out; the same leaning on her right leg; both arms straight up, clapping over her head. Middle row: skating towards the left, one leg out behind her, arms "
    "spread; skating towards the right, one leg out behind her, arms spread; crouching low on both skates, hands on her knees, ready to leap. Bottom row: leaping high, "
    "arms and legs flung out like a star; spinning, seen from behind, her bag flying out; the last pose, one knee bent, pointing straight up at the sky and winking."
    + COURIER_LOOK + ON_GREEN,
    "pcarcade_groove_pip2": POSES_9 + COURIER_GAME + POSES_LAID + PIP + "She is dancing on her skates, facing us. Top row: one hand on a headphone, the other punching up to the "
    "left; one hand on a headphone, the other punching up to the right; hips swung far to the left, arms swung to the right. Middle row: hips swung far to the right, "
    "arms swung to the left; balancing on one skate, the other leg kicked out forwards, arms wide; the same on the other skate. Bottom row: holding a brown paper parcel "
    "up over her head in both hands; throwing the parcel away to the right with one arm; throwing the parcel away to the left with one arm." + COURIER_LOOK + ON_GREEN,
    "pcarcade_groove_crowd": "Nine different people of a cartoon city, each dancing on the spot, from a " + COURIER_GAME + POSES_LAID + "All face us, arms in the air or swinging: "
    "a baker in a tall white hat; an old lady with a handbag; a postman with a moustache; a girl in a raincoat; a tall thin man in a bowler hat; a boy with a scarf; a "
    "nurse; a builder in a yellow hard hat; a big man in a striped apron. Nothing on them is green." + COURIER_LOOK + ON_GREEN,
    "pcarcade_groove_keyart": "The title picture of a " + COURIER_GAME + ": on the right, leaping towards us on roller skates with one arm flung out and one knee up, a cheerful "
    "teenage courier girl with short, wild hot-pink hair, a yellow baseball cap worn backwards, big cyan headphones, a white sleeveless top, a pink messenger bag "
    "bursting with brown paper parcels, cyan shorts, white knee socks and chunky pink roller skates with yellow wheels; on the left and behind her a leaning cartoon city "
    "with giant loudspeakers, a swirling road of pink and yellow stripes and big floating musical notes under a cyan sky with a yellow sunburst. Her whole figure is "
    "within the middle two thirds of the picture's height. Keep the left half simple: a title will be printed there later. Wide landscape, 3:2." + COURIER_LOOK,
    # Triforce's Novalane, a race of hovering machines (triforce_screens.py, triforce_game.py)
    "triforce_nova_keyart": "Title picture for an original futuristic racing game of 2003, painted like a glossy computer-rendered game intro of that year. A sleek cobalt-blue hovering "
    "racing machine with orange stripes, two long wing pods and blazing white-blue engine flames races towards the viewer's left along a dark glassy track with glowing magenta edges, "
    "high above a sea of sunlit clouds; behind it two rival machines, one crimson and one yellow, and slender white and teal towers of a city in the sky. Bright cyan sky, strong light, "
    "motion blur at the sides. The machine fills the lower right half of the picture; the upper third is open sky and far towers, kept simple: a title will be printed there later. "
    "No people. Landscape, 4:3.",
    "triforce_nova_horizon": "A wide, distant panorama for the sky of an original futuristic racing game of 2003, like a computer-rendered skybox: a level, dead straight horizon two thirds of the way down the "
    "picture; below it a sea of soft white clouds lit by the sun, reaching the bottom edge; above it a clear sky going from pale warm cream at the horizon through bright cyan to deep blue at the "
    "top; far away on the horizon small slender white and teal towers and two thin suspended roads between them, and a few thin high clouds. Nothing near the viewer, no vehicles, no people, "
    "nothing touching the left and right edges but sky and cloud. Wide landscape, 3:2.",
    # Console Arcade Systems' Springheel Sam, in the console's own few colours once it's shrunk (consolearcade_screens.py)
    "consolearcade_sam_poses": "A sprite sheet for an original 8-bit platform game of 1987: exactly six figures on a perfectly flat, pure magenta background (#FF00FF), three across and two down, each in the "
    "middle of its own equal cell, none touching another or a cell's edge, no shadows, no ground. Chunky pixel-art look: flat areas of a few strong colours, thick dark outlines, no gradients, simple shapes "
    "that stay clear when shrunk to 40 pixels high. All seen exactly side-on, facing right. Top row, the same small freckled boy each time, cheerful, with a mop of bright orange hair sticking out of a red cap worn back to front, a T-shirt in broad yellow and "
    "white stripes, short brown trousers, bare knees and big white trainers (no dungarees, no moustache), on a teal pogo stick with a steel spring: first stretched tall, the spring long, legs nearly straight, grinning; second crouched low, knees bent, the spring squashed flat; third tall again but leaning well forward, one arm thrown up in "
    "joy. Bottom row, a clockwork tin soldier, tall black bearskin hat, red coat, white trousers, a big golden wind-up key on its back: first in mid stride, its legs wide apart; second standing straight, its legs "
    "together; third squashed flat and wide like an accordion, dizzy.",
}


def paint(codex, model, name, stop):
    if stop.is_set():
        return None
    work = OUT / ".codex" / ("run_" + uuid.uuid4().hex[:8])
    work.mkdir(parents=True)                      # a plain mkdir: see the docstring
    text = PREAMBLE + PAINTINGS[name]
    with open(work / "codex.log", "w", encoding="utf-8") as log:
        result = subprocess.run([codex, "exec", "-m", model, "--skip-git-repo-check", "--ephemeral", "-s",
                                 "workspace-write", "-C", str(work), "-"], input=text, text=True, encoding="utf-8",
                                stdout=log, stderr=subprocess.STDOUT)
    made = work / "painting.png"
    if result.returncode != 0 or not made.exists():
        log = (work / "codex.log").read_text(encoding="utf-8", errors="replace")
        refused = bool(REFUSED.search(log))
        if refused:
            stop.set()
        tail = " ".join(log.strip().splitlines()[-3:])[-300:]
        return f"FAILED {name}{' (refused: stopping)' if refused else ''}: {tail}"
    for _ in range(30):                           # the file can stay locked a moment after Codex exits
        try:
            shutil.copyfile(made, OUT / f"{name}.png")
            break
        except PermissionError:
            time.sleep(1)
    else:
        return f"FAILED {name}: couldn't copy {made}"
    (OUT / f"{name}.prompt.txt").write_text(text, encoding="utf-8", newline="\n")
    shutil.rmtree(work, ignore_errors=True)
    return f"{name}: done"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="only these paintings, comma-separated")
    parser.add_argument("--jobs", type=int, default=4, help="Codex runs at once")
    parser.add_argument("--model", default="gpt-6.1-sol", help="the Codex model that calls the image tool")
    parser.add_argument("--dry-run", action="store_true", help="list the paintings missing without painting")
    args = parser.parse_args()
    names = [n for n in PAINTINGS if (not args.only or n in args.only.split(",")) and not (OUT / f"{n}.png").exists()]
    if not names:
        print("Every painting is there already.")
        return
    print(f"{len(names)} to paint: {', '.join(names)}", flush=True)
    if args.dry_run:
        return
    codex = shutil.which("codex")
    if not codex:
        sys.exit("The Codex CLI isn't on PATH.")
    OUT.mkdir(parents=True, exist_ok=True)
    import threading
    stop = threading.Event()
    with ThreadPoolExecutor(args.jobs) as pool:
        for line in pool.map(lambda n: paint(codex, args.model, n, stop), names):
            if line:
                print(line, flush=True)


if __name__ == "__main__":
    main()
