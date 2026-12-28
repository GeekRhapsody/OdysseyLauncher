# Browser Games prototype

`OdysseyBrowser.exe` opens a web page full screen, starts the game on it, shows only the game, and lets a gamepad quit it or move the mouse pointer. It answers whether a "Browser Games" system is worth building. The launcher doesn't use it, and it isn't in the solution. The design for the real one is in docs/ARCHITECTURE.md A5, "Browser games". Windows only: it uses WebView2, the engine of Edge, which Windows 11 includes.

## Running it

```powershell
dotnet build tools/browser-prototype
.\tools\browser-prototype\bin\Debug\net10.0-windows\win-x64\OdysseyBrowser.exe "https://one-screw-short.itch.io/paint-happens"
```

It takes an `http` or `https` address, or a `.url` file holding one.

| On the pad | Does |
|---|---|
| View + Menu, held for a second | Quits. |
| View + right stick press | Turns the cursor on or off. |
| View + left stick press, held for a second | Loads the page again. |
| With the cursor on: left stick, A, X, right stick | Moves the pointer, left click, right click, wheel. |

Alt+F4 quits too. While the cursor is on, the game sees the pad as connected with nothing pressed. A game never sees a hotkey's buttons, except View on its own.

Saves, cookies and the cache are in `%LOCALAPPDATA%\OdysseyBrowserPrototype\profile`, and the last run's log is `browser.log` beside it. The log leaves out the query part of addresses, which can hold passes.

### From the launcher

Put the `.url` files in `{rom_root}/webgames`, and add to the user folder's files (not `[systems.browser]`: RomM's Browser platform would go to it instead of Adobe Flash):

```toml
# systems.toml
[systems.webgames]
name = "Browser Games"
extensions = [".url"]
emulator = "odyssey-browser"

# emulators.toml
[emulators.odyssey-browser]
name = "Odyssey Browser (prototype)"
executable = "C:/path/to/OdysseyBrowser.exe"
args = ["{rom}"]
```

### Options

| Option | Does |
|---|---|
| `--whole-page` | Shows the page as it is, without looking for the game. |
| `--browser-autoplay` | Leaves sound to the browser's own rule (none until the player presses something), instead of the `autoplay-policy` flag. |
| `--profile=<folder>`, `--log=<file>` | Other places for the profile and the log. |
| `--offscreen=<W>x<H>` | Testing: runs out of sight and muted. The cursor moves inside the page only, and the real mouse and the focus aren't touched. |
| `--pad-script=<steps>` | Testing: a made-up pad, started once the game shows: `wait:2000;view+r3:200;right:600;a:100` (what's held, for how many milliseconds). Names: `view`, `menu`, `l3`, `r3`, `a`, `x`, `left`, `right`, `up`, `down`, `scrollup`, `scrolldown`. |
| `--debug-port=<n>` | Testing: opens the DevTools protocol on that port. |

Exit codes: 0 the player quit, 1 it failed, 2 bad arguments.

## How it finds the game

`game-page.js` runs in the page and in every frame on it, before their own scripts. In the page, twice a second, until it has the game:

1. A canvas that already fills the window is the game, and nothing is changed.
2. Otherwise a button reading "Run game", "Play now" and the like is pressed, up to three times: a page often ignores the first press while it's still starting. The press is a real mouse event, through the DevTools protocol.
3. Otherwise the biggest canvas or frame of at least 400×300 is the game. Video players and adverts are left out.
4. After ten seconds with nothing found, the page is shown as it is. A page that didn't load is shown at once.

A frame is stretched to fill the window. If the game in it stays the same size, and for a bare canvas, the game keeps its size and the whole page is zoomed instead, up to 5×, so the game's own idea of where the mouse is stays right.

## What it showed (2026-12-28, WebView2 159, 1920×1080, RTX 3060)

| Page | What happened |
|---|---|
| Ironbound (GitHub Pages) | Already fills the window. 60 fps on its title screen. |
| Paint Happens (itch.io) | "Run game" pressed; fills the window. |
| Meltaway (OpenGame) | "Play now" pressed; fills the window. Black for some seconds, then its own loading screen: its first load takes about a minute. |
| We Become What We Behold (itch.io) | 960×540, zoomed 2×. |
| QWOP (foddy.net) | A 640×400 canvas, zoomed 2.7×. It needs keys, so it starts but can't be played with a pad. |
| Subway Surfers (Poki) | Fills the window. |

These runs were out of sight with a scripted pad. **Not tested yet:** a real pad, the real pointer moving on screen, mouse look with the cursor, Alt+F4, and taking and giving back the foreground.

- **The launcher runs it as any emulator**, with no change: a headless `--launch` of a `.url` file started it, followed it until the pad quit it, and counted the play.
- **Native AOT doesn't work with Microsoft's package.** It compiles, then fails at start: the package uses the runtime's built-in COM support, which AOT hasn't got. A self-contained, compressed build with partial trimming works and is 11 MB, plus the 0.2 MB `WebView2Loader.dll` (full trimming crashes at start; no trimming is 36 MB):
  `dotnet publish tools/browser-prototype -c ExportRelease -p:SelfContained=true -p:PublishTrimmed=true -p:TrimMode=partial -p:PublishSingleFile=true -p:BuiltInComInteropSupport=true -p:EnableCompressionInSingleFile=true -p:TreatWarningsAsErrors=false`
- **Messages from the host to a frame (`CoreWebView2Frame.PostWebMessageAsJson`) didn't arrive** in itch.io's frame, so the page passes them on with `postMessage`.
- **Chromium slows a page nobody can see to about a frame a second** (seen in another Chromium browser), enough for Ironbound to decide it's stuck. The game's window has to stay in front.

## Not done

- Hotkeys and the cursor read pads through XInput, so Xbox-style pads only. Other pads still work in the games, through the browser.
- Keys from the pad (for games like QWOP), and typing text.
- A profile folder for each Odyssey profile.
- Google blocks signing in from embedded browsers, so a game that needs a Google account may not work.
