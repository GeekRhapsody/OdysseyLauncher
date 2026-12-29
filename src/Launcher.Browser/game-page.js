// Runs in the page, and in every frame on it, before their own scripts: GameView calls this function. In the page it
// finds the game, presses its start button and leaves only the game showing; in every frame it keeps the pad from the
// game while the pad is moving the cursor. The page can see and fake all of this, so the host trusts none of it.
(wholePage) => {
  'use strict';
  const host = window.chrome && window.chrome.webview;
  const isPage = window === window.top;
  if (isPage && !host) return;
  const tell = message => host.postMessage(message);
  const log = text => tell({ kind: 'log', text });

  // ---- The pad ----

  const View = 8, HotkeyButtons = [9, 10, 11]; // Menu, and the sticks' clicks: the hotkeys, with View
  let cursorOn = false;
  const inHotkey = []; // by pad, until every button of the hotkey is up: the game mustn't see half of one

  const isHotkey = pad => {
    const isDown = button => pad.buttons[button] && pad.buttons[button].pressed;
    const other = HotkeyButtons.some(isDown);
    if (isDown(View) && other) inHotkey[pad.index] = true;
    else if (!isDown(View) && !other) inHotkey[pad.index] = false;
    return inHotkey[pad.index];
  };

  const letGo = pad => ({
    id: pad.id, index: pad.index, connected: pad.connected, mapping: pad.mapping, timestamp: pad.timestamp,
    vibrationActuator: pad.vibrationActuator,
    axes: pad.axes.map(() => 0),
    buttons: pad.buttons.map(() => ({ pressed: false, touched: false, value: 0 })),
  });

  const getGamepads = Navigator.prototype.getGamepads;
  Navigator.prototype.getGamepads = function () {
    const pads = getGamepads.call(this);
    let seen = pads;
    for (let i = 0; i < pads.length; i++) {
      if (!pads[i] || !(isHotkey(pads[i]) || cursorOn)) continue;
      if (seen === pads) seen = Array.from(pads);
      seen[i] = letGo(pads[i]);
    }
    return seen;
  };

  // The host talks to the page, and each document passes the cursor's state to the frames in it, which ask as they start.
  const passDown = frame => frame.postMessage({ odysseyCursor: cursorOn }, '*');
  const setCursor = on => {
    cursorOn = on;
    for (let i = 0; i < window.frames.length; i++) passDown(window.frames[i]);
  };

  addEventListener('message', event => {
    const data = event.data;
    if (!data || typeof data !== 'object') return;
    if (data.odysseyFrame && event.source) passDown(event.source);
    else if ('odysseyCursor' in data && !isPage && event.source === window.parent) setCursor(Boolean(data.odysseyCursor));
    else return;
    event.stopImmediatePropagation(); // the page's own scripts never see ours
  }, true);

  if (isPage) {
    host.addEventListener('message', event => {
      if (event.data.kind === 'cursor') setCursor(event.data.on);
      if (event.data.kind === 'toast') toast(event.data.text, event.data.ms);
      if (event.data.kind === 'show') show('showing the page as it is');
    });
  } else {
    window.parent.postMessage({ odysseyFrame: true }, '*');
  }

  // ---- Finding the game ----

  const NotGames = /^https:\/\/([^/]+\.)?(youtube(-nocookie)?\.com|vimeo\.com|twitch\.tv|doubleclick\.net|googlesyndication\.com)\//;

  const biggest = (minWidth, minHeight) => {
    let found = null, area = 0;
    for (const item of document.querySelectorAll('canvas, iframe, embed, object')) {
      const box = item.getBoundingClientRect();
      if (box.width < minWidth || box.height < minHeight || box.width * box.height <= area) continue;
      if (NotGames.test(item.src || '') || getComputedStyle(item).pointerEvents === 'none') continue;
      if (!item.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
      found = item;
      area = box.width * box.height;
    }
    return found;
  };

  if (!isPage) {
    // The page can't look into another site's frame, so the frame says when it has something to show, a game or words
    // (a loading screen), and how much of itself its game fills. A frame too busy loading to answer says nothing.
    if (window.parent !== window.top) return;
    let reports = 0, looks = 0;
    const timer = setInterval(() => {
      const game = biggest(200, 160);
      const box = game && game.getBoundingClientRect();
      if (game) reports++;
      if (game || (document.body && document.body.innerText.trim())) {
        window.top.postMessage({ odysseyGame: game ? [box.width, box.height, innerWidth, innerHeight] : [] }, '*');
      }
      if (reports >= 60 || ++looks >= 180) clearInterval(timer);
    }, 1000);
    return;
  }

  // ---- What's drawn over the page: styles set by script, which a page's content security policy allows ----

  const whenRoot = action => {
    if (document.documentElement) return action();
    new MutationObserver((_, observer) => {
      if (!document.documentElement) return;
      observer.disconnect();
      action();
    }).observe(document, { childList: true });
  };

  const overlay = styles => {
    const box = document.createElement('div');
    const all = { position: 'fixed', 'z-index': '2147483647', 'pointer-events': 'none', margin: '0', color: '#fff',
      font: '400 2.4vh "Segoe UI", sans-serif', 'text-align': 'center', visibility: 'visible', ...styles };
    for (const [name, value] of Object.entries(all)) box.style.setProperty(name, value, 'important');
    whenRoot(() => document.documentElement.append(box));
    return box;
  };

  let shownToast = null;
  const toast = (text, ms) => {
    if (shownToast) shownToast.remove();
    const box = shownToast = overlay({ left: '50%', bottom: '5vh', transform: 'translateX(-50%)', padding: '1.2vh 2.4vh',
      'border-radius': '1vh', background: 'rgba(20, 20, 22, 0.88)', 'white-space': 'pre' });
    box.textContent = text;
    setTimeout(() => box.remove(), ms);
  };

  // ---- Showing only the game ----

  const Fills = 0.9, TickMs = 500, GiveUpMs = 10000, SlowPageMs = 6000, RetryClickMs = 3000, MaxClicks = 3, SilentGameMs = 30000;
  const StartText = /^(run|play|start|launch)( (the )?game)?( now)?!?$/i;
  const sheet = new CSSStyleSheet();
  const began = performance.now();
  let cover = null, isShown = false, isSettled = false;
  let game = null, taken = 0, itsSize = null, isFitted = false, sameReports = 0, lastReport = '';
  let clicks = 0, lastClick = -Infinity, lastFound = null, lastBox = '';

  const show = why => {
    if (isShown) return;
    isShown = true;
    if (cover) cover.remove();
    log(why);
    tell({ kind: 'shown' });
  };

  // The game is at its place and size for good, which scripted pads wait for.
  const settle = () => {
    if (!isSettled) tell({ kind: 'settled' });
    isSettled = true;
  };

  const place = rules => sheet.replaceSync(`
    html, body { overflow: hidden !important; background: #000 !important; }
    body *:not([data-odyssey=game], [data-odyssey=game] *) { visibility: hidden !important; }
    [data-odyssey=holder] { transform: none !important; translate: none !important; scale: none !important; rotate: none !important;
      filter: none !important; backdrop-filter: none !important; perspective: none !important; contain: none !important;
      container-type: normal !important; content-visibility: visible !important; will-change: auto !important;
      clip-path: none !important; mask: none !important; opacity: 1 !important; animation: none !important; transition: none !important; }
    [data-odyssey=game] { visibility: visible !important; position: fixed !important; z-index: 2147483646 !important; margin: 0 !important; border: 0 !important;
      max-width: none !important; max-height: none !important; transform: none !important; ${rules} }
    [data-odyssey=inside] { margin: 0 !important; }`);

  const fill = () => place('left: 0 !important; top: 0 !important; width: 100vw !important; height: 100vh !important;');

  // At its own size, with the whole page zoomed until it fills the screen: the game's idea of where the mouse is stays right.
  const fit = ([width, height]) => {
    isFitted = true;
    place(`left: calc(50vw - ${width / 2}px) !important; top: calc(50vh - ${height / 2}px) !important;
      width: ${width}px !important; height: ${height}px !important;`);
    const factor = Math.min(innerWidth / width, innerHeight / height);
    log(`fitted ${Math.round(width)}x${Math.round(height)}, zoom ${factor.toFixed(2)}`);
    tell({ kind: 'zoom', factor });
    settle();
  };

  const fillsWindow = box => box.width >= innerWidth * Fills && box.height >= innerHeight * Fills;

  // The box around a canvas that's just its size, if any: a game's own text and buttons are in it, over the canvas.
  const withItsBox = canvas => {
    let item = canvas;
    const size = canvas.getBoundingClientRect();
    for (let up = canvas.parentElement; up && up !== document.body; up = up.parentElement) {
      const box = up.getBoundingClientRect();
      if (Math.abs(box.width - size.width) > 8 || Math.abs(box.height - size.height) > 8) break;
      item = up;
    }
    return item;
  };

  const take = found => {
    const isCanvas = found.tagName === 'CANVAS';
    game = isCanvas ? withItsBox(found) : found;
    const box = game.getBoundingClientRect();
    itsSize = [box.width, box.height];
    log(`${found.tagName.toLowerCase()} ${Math.round(box.width)}x${Math.round(box.height)} in ${innerWidth}x${innerHeight}`);
    // A margin that ran out of the box, collapsed, would push the canvas down in it once it's fixed.
    for (let up = found; up !== game; up = up.parentElement) up.setAttribute('data-odyssey', 'inside');
    game.setAttribute('data-odyssey', 'game');
    for (let up = game.parentElement; up && up !== document.documentElement; up = up.parentElement) up.setAttribute('data-odyssey', 'holder');
    if (!document.adoptedStyleSheets.includes(sheet)) document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
    if (isCanvas) fit(itsSize); else fill();
    taken = performance.now();
    if (isCanvas) show('only the game is showing');
    else game.focus({ preventScroll: true }); // it shows once the frame says it has something to
  };

  const release = () => {
    log('the game has gone from the page');
    for (const item of document.querySelectorAll('[data-odyssey]')) item.removeAttribute('data-odyssey');
    document.adoptedStyleSheets = document.adoptedStyleSheets.filter(one => one !== sheet);
    if (isFitted) tell({ kind: 'zoom', factor: 1 });
    [game, isFitted, sameReports, lastReport] = [null, false, 0, ''];
  };

  // From the game's frame, filling the window: does its game fill it too? If not, it has one size, so it's zoomed instead.
  addEventListener('message', event => {
    const report = event.data && event.data.odysseyGame;
    if (!Array.isArray(report)) return;
    event.stopImmediatePropagation();
    if (!game || event.source !== game.contentWindow) return;
    show('only the game is showing');
    if (isFitted || !report.length) return;
    const [width, height, frameWidth, frameHeight] = report.map(Number);
    if (Math.abs(frameWidth - innerWidth) > 2) return;
    sameReports = lastReport === report.join() ? sameReports + 1 : 0;
    lastReport = report.join();
    if (sameReports !== 3) return;
    if (width >= frameWidth * Fills || height >= frameHeight * Fills) {
      log('the game fills the window by itself');
      return settle();
    }
    fit(fillsWindow({ width: itsSize[0], height: itsSize[1] }) ? [width, height] : itsSize);
  }, true);

  const startButton = () => {
    for (const button of document.querySelectorAll('button, [role=button], .load_iframe_btn')) {
      if (!StartText.test((button.innerText || button.getAttribute('aria-label') || '').trim())) continue;
      button.scrollIntoView({ block: 'center', behavior: 'instant' });
      const box = button.getBoundingClientRect();
      const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
      const hit = box.width && box.height && document.elementFromPoint(x, y);
      if (hit && (button.contains(hit) || hit.contains(button))) return { x, y, text: button.innerText.trim() };
    }
    return null;
  };

  const look = () => {
    const now = performance.now();
    if (game) {
      if (!game.isConnected) release();
      else if (now - taken > SilentGameMs) {
        show('the game has said nothing: showing it as it is');
        settle();
      }
      return;
    }
    const found = biggest(400, 300);
    const box = found && found.getBoundingClientRect();
    if (found && found.tagName === 'CANVAS' && fillsWindow(box)) {
      show('the page is the game');
      return settle();
    }

    const isLoaded = document.readyState === 'complete' || now - began > SlowPageMs;
    if (isLoaded && clicks < MaxClicks && now - lastClick > RetryClickMs) {
      const button = startButton();
      if (button) {
        clicks++;
        lastClick = now;
        log(`pressing "${button.text}"`);
        return tell({ kind: 'click', x: button.x, y: button.y });
      }
    }

    // Twice the same, as pages move things about while they load.
    const size = found && [box.x, box.y, box.width, box.height].map(Math.round).join();
    const isStill = found === lastFound && size === lastBox;
    [lastFound, lastBox] = [found, size];
    if (found && isLoaded && isStill && now - lastClick > 2 * TickMs) return take(found);
    if (now - Math.max(began, lastClick) > GiveUpMs) {
      show('no game found: showing the page');
      settle();
    }
  };

  if (wholePage) {
    addEventListener('load', () => {
      show('showing the whole page');
      settle();
    });
    return;
  }
  cover = overlay({ inset: '0', background: '#000', 'line-height': '100vh' });
  cover.textContent = 'Starting\u2026';
  setInterval(look, TickMs);
}
