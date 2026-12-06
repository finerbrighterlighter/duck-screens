# Duck saver

This folder holds a screensaver for the duck mascot, as a browser preview: SVG and plain JavaScript, with no libraries.
It has 23 modes in three sets. Native Mac and Linux savers are planned.

## Run the preview

1. Build the duck assets from the kit: `python3 build_assets.py`. This writes `preview/assets.js`.
2. Open `preview/index.html` in a browser.
3. Press the right or left arrow key to change the mode. Press space to pause.

| URL parameter | Effect |
|---|---|
| `?set=windows` | Play the Windows homage set (see below; `?set=classic` also works). Without `set`, the duck set plays. |
| `?set=mac` | Play the Mac set |
| `?mode=parade` | Loop one mode only (any set) |
| `?hold=1` | Start in hold: stay on the current mode until you move on |
| `?t=12.5` | Freeze one frame at 12.5 s, for screenshots |
| `?clean=1` | Hide the mode label and the control bar (for a real screensaver) |
| `?order=voxel,clock` | Play only these modes, in this order |
| `?name=…` | The name that the `duck-name` mode shows |

| Tool | Use |
|---|---|
| `./shoot.sh MODE T [W,H]` | Save a frozen frame to `shots/` with headless Chromium |
| `python3 contact.py out.png a.png b.png …` | Tile screenshots into one review image |
| `./push_mac.sh HOST [query]` | Copy the preview to `~/Screensaver/duck_saver` on a Mac over ssh and open it in Safari |

## Web showcase

**Live: [htunteza.com/animation](https://htunteza.com/animation)**

`python3 build_web.py` writes a static page for a website: `web/animation.html` plus the folder `web/animation/`.
Copy both into the folder that holds the site's pages, with every file in `web/animation/`, so the page answers at `/animation.html`. The paths are relative, so any folder works.

| Item | Value |
|---|---|
| Size | With 156 kit ducks: about 200 KB gzip at first load (the page, the scripts and `assets.js`, the filled kit ducks). Two chunks load only when a mode needs them: `assets-boxes.js` (voxel, about 10 KB) and `assets-bp.js` (blueprint, about 84 KB). Each new duck adds about 1 KB to the first load |
| Controls | Set (Duck, Windows, Mac), previous, pause, next, speed (1x, 2x, 4x), hold (stay on this mode: it keeps animating, only the switch to the next mode stops). Plain line icons; the bar shows on mouse move or tap and hides after 3 s |
| Keys | left/right arrow mode, space pause, F speed, L hold, 1 2 3 set |
| Phones | The bar centres and drops the mode name. Landscape-built modes (`portrait: "fit"`) get a 5:4 stage in the middle of a portrait screen, so nothing is cut off |
| Server needs | Static files only; no server code, no cookies, no tracking |

### Change stamp

`build_web.py` writes `web/animation/stamp.json` (format `stamp/1`, see [tools/STAMP.md](../tools/STAMP.md)).
It holds one hash per file a site copies (`animation.html` and `animation/`) and records the duck kit's hash as an input.

| Command | Result |
|---|---|
| `python3 ../tools/stamp.py check web/animation/stamp.json` | Says if the build is stale: the kit changed since the build |
| `python3 tools/stamp.py sync <saver>/web/animation/stamp.json stamps/` | A site keeps a lock after it copies the files |
| `python3 tools/stamp.py check stamps/` | A site sees if its copy is behind the saver (code or ducks) or the kit |

The older kit-only stamp `animation/kit.json` and `build_assets.py --check` stay until the site uses `stamp.json`.

## Modes

**Duck set** (default)

| Mode | Idea |
|---|---|
| assembly | Exploded parts fly in and click into a duck, props land last. It quacks, then explodes. A new kit duck each cycle. |
| parade, parade-night | A different kit duck hops along a stepping-stone path every few seconds. The night twin has a walking light, so dark ducks stay readable. |
| blueprint | A line drawing draws itself on, balloons pop in, the title block types, then the next duck. |
| pond | The swimming duck drifts, ripples spread, and now and then it dives. |
| bounce | The duck bounces off the edges, changes colour at each wall and quacks in a corner. |
| voxel | The duck builds itself box by box, holds, then crumbles. The next variant follows. |
| day | A storytelling day: coffee, laptop, deadline, reviewer 2, … sleep. |
| flyover | Flying ducks cross a dusk sky in three depth layers. |
| clock | The time in isometric cubes, with the duck on the minutes. |
| tour | The camera pans slowly over one large duck world. |

**Classic set** (`?set=classic`): duck homages to the motion of classic Windows screensavers. They use only duck-kit art.

| Mode | Homage to |
|---|---|
| duck-maze | 3D Maze, seen from above; a new kit duck and landscape each round |
| duck-text3d | 3D Text: QUACK, DUCK and WADDLE in spinning cubes |
| duck-space | Flying Through Space |
| duck-mystify | Mystify |
| duck-marquee | Scrolling Marquee |
| duck-xp | The XP logo saver, with the duck as the logo |
| duck-bubbles | Vista Bubbles |
| duck-ribbons | Vista Ribbons |
| duck-flap | An auto-playing side-scroller: the flying duck flaps through gaps between block columns |

**Mac set** (`?set=mac`): duck homages to classic Mac OS X screensavers.

| Mode | Homage to |
|---|---|
| duck-flurry | Flurry: glowing streams in the colours of kit ducks, each duck riding its own stream |
| duck-name | Computer Name: a faint duck and the computer's name, moving now and then |
| duck-word | Word of the Day: a duck word card with a matching duck |

## How it works

```mermaid
flowchart LR
  kit["duck-mascot kit (read only)"] --> build["build_assets.py"]
  build --> assets["preview/assets.js"]
  assets --> lib["lib.js (place, diamond, rng, boxes)"]
  lib --> modes["modes/*.js"]
  core["core.js (runner, sets)"] --> modes
```

- `build_assets.py` finds the kit through `$DUCK_KIT`, or a `duck-mascot` checkout next to this repo.
- It uses the kit renderer to split each duck into its boxes, in the kit's depth order (the voxel mode needs this).
- Each mode draws a frame as a pure function of time. For this reason `?t=` can freeze any frame.
- A duck that holds a flag never flips left-right. `lib.js` enforces this rule.
- Modes avoid live SVG filters, which stutter in Safari on older Macs. Heavy drawing can use a canvas layer (`.mode-layer`).

## Native savers (planned)

Web-view screensavers break on macOS since Sonoma. For this reason the Mac saver will be native (Objective-C) and draw the same modes.
The Linux saver will be a small C program for xfce4-screensaver.
