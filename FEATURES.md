# Feature map: duck_screens

As of 2026-12-19. Live at: https://htunteza.com/animation (screensaver) and https://github.com/finerbrighterlighter/duck-screens (wallpaper downloads). Runs on: Cloudflare (static files). The htunteza.com site copies `saver/web/` with `ops/sync_screens.py` in the site repo.

## How to check

No login is necessary. All pages are public.

| Check | Command | Expected result |
|---|---|---|
| Saver page is live | `curl -s -o /dev/null -w '%{http_code}' https://htunteza.com/animation` | `200` |
| Saver data is live | `curl -s -o /dev/null -w '%{http_code}' https://htunteza.com/animation/assets.js` | `200` |
| Screenshot of one mode | `chromium --headless=new --window-size=1280,800 --virtual-time-budget=6000 --screenshot=/tmp/saver.png 'https://htunteza.com/animation?mode=parade&t=6'` | Ducks on a stepping-stone path, label "PARADE" |
| Saver build is fresh | `python3 tools/stamp.py check saver/web/animation/stamp.json` | `built from current inputs` |
| Wallpapers are fresh | `python3 tools/stamp.py check wallpapers/stamp.json` | `built from current inputs` |
| Wallpaper downloads | `curl -s -o /dev/null -w '%{http_code}' https://github.com/finerbrighterlighter/duck-screens/tree/main/wallpapers/desktop/png` | `200` |

## Features

### Screensaver on the web (htunteza.com/animation)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F01 | Watch the duck screensaver in a browser | `/animation` | HTTP 200; a mode plays and the mode name shows at the bottom left | `saver/build_web.py`, `saver/preview/index.html`, `saver/preview/core.js` |
| F02 | Watch the Duck set: assembly, parade, parade-night, blueprint, pond, bounce, voxel, day, flyover, clock, tour | `/animation` (default set) | Each mode plays and then the next mode starts | `saver/preview/modes/*.js` (no prefix), `saver/preview/lib.js` |
| F03 | Watch the Windows set: duck homages to classic Windows screensavers (maze, 3D text, space, mystify, marquee, XP, bubbles, ribbons, flap) | `/animation?set=windows` (or `?set=classic`) | The set plays; `?mode=duck-maze` shows a duck in an isometric maze | `saver/preview/modes/classic-*.js` |
| F04 | Watch the Mac set: flurry, computer name, word of the day | `/animation?set=mac` | The set plays | `saver/preview/modes/mac-*.js` |
| F05 | Use the control bar: set, previous, pause, next, speed (1x, 2x, 4x), hold | Bottom bar | The bar shows on mouse move or tap and hides after 3 s; each button acts | `saver/preview/core.js` |
| F06 | Use the keys: left and right arrow (mode), space (pause), F (speed), L (hold), 1 2 3 (set) | Keyboard | Each key acts as the matching button | `saver/preview/core.js` |
| F07 | Change the page with the URL: `mode`, `order`, `hold`, `t` (frozen frame), `clean` (no label, no bar), `name` | Query string | The page follows each parameter | `saver/preview/core.js` |
| F08 | Watch on a phone: wide modes get a 5:4 stage, so nothing is cut off | Phone, portrait | The bar centres; the wide modes fit the screen | `saver/preview/core.js` |
| F09 | The page loads fast: voxel and blueprint data load only when their mode starts | `/animation` | First load is below 300 KB gzip; `assets-boxes.js` and `assets-bp.js` load later | `saver/build_web.py`, `saver/preview/core.js` |
| F10 | The site sees when the saver build is older than the duck kit | `saver/web/animation/stamp.json` | `tools/stamp.py check` says fresh or stale | `saver/build_web.py`, `tools/stamp.py` |

### Wallpapers (download from GitHub)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F11 | Download a desktop wallpaper (34 styles, 3840 x 2160) | `wallpapers/desktop/png/` | 34 PNG files, each with an SVG twin in `svg/` | `wallpapers/make.py` |
| F12 | Download a Mac wallpaper (the same 34 styles, 2560 x 1600) | `wallpapers/mac/png/` | 34 PNG files | `wallpapers/make.py`, `wallpapers/mac_classic.py` |
| F13 | Download an iPhone wallpaper (91: styles, pair set, story set) | `wallpapers/phone/png/` | 91 PNG files, 1290 x 2796 | `wallpapers/make.py` |
| F14 | Download an iPhone Duo wallpaper (open, closed, upright) | `wallpapers/duo/png/` | 42 PNG files | `wallpapers/make.py` |
| F15 | Get a weather duck wallpaper: a grid of 11 weather ducks, or one scene per weather | `wallpapers/desktop/png/weather*.png` | 12 files: `weather` and 11 `weather-<duck>` | `wallpapers/weather.py` |
| F16 | See all wallpapers of a set at a glance | `wallpapers/sheet-*.png` | 9 contact sheets | `wallpapers/sheet.py` |
| F17 | Know when the wallpapers are older than the duck kit | `wallpapers/stamp.json` | `tools/stamp.py check` says fresh or stale | `wallpapers/make.py`, `wallpapers/sheet.py`, `tools/stamp.py` |

### Local tools

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F18 | Play the screensaver from a clone | `saver/preview/index.html` after `python3 saver/build_assets.py` | The page plays all modes | `saver/build_assets.py` |
| F19 | Save one frozen frame of a mode | `saver/shoot.sh MODE T [W,H]` | A PNG appears in `saver/shots/` | `saver/shoot.sh` |
| F20 | Tile screenshots into one review image | `python3 saver/contact.py out.png a.png b.png` | One PNG with all tiles | `saver/contact.py` |
| F21 | Open the preview on a Mac over ssh | `saver/push_mac.sh HOST [query]` | Safari on the Mac opens the preview | `saver/push_mac.sh` |
| F22 | Make the README images | `python3 tools/make_media.py` | The images in `media/` are written again | `tools/make_media.py` |

### Mac video saver (work in progress)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F23 | Pick a native Mac screensaver: Duck, Duck Windows, Duck Mac or Duck All | macOS System Settings | The saver plays recorded mode clips in shuffled order with a crossfade | `saver/mac/` |
| F24 | Record frame-exact clips of the browser modes | `node saver/record/record.mjs --res 1920x1080` | One HEVC clip per mode in `saver/record/out/` | `saver/record/` |

### Rows not checked on 2026-12-19

| ID | Why |
|---|---|
| F05, F06, F08 | Controls, keys and the phone layout need a person or an input script. The live page and two modes were confirmed by screenshots |
| F21 | Needs a Mac on the network |
| F23, F24 | The Mac saver and the recorder are not committed yet, and need a Mac |

All other rows: confirmed by curl, a live screenshot, a file count or a stamp check.

## Not in scope

| Item | Note |
|---|---|
| Linux screensaver | Planned, not started |
| Weather wallpapers that follow the real weather | The weather scenes are fixed art, not a forecast |
| Forecast board wallpaper | Set aside |
| New phone wallpapers | Phone work is paused; the current phone files stay |
| New duck art | New ducks come from the duck mascot kit, not from this repo |
| Tracking or cookies on the saver page | The page is static files only |
