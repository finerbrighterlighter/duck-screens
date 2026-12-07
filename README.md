<p align="center">
  <img src="media/flying-duck.svg" width="160" alt="The flying duck from the duck mascot kit">
</p>

<h1 align="center">duck-screens</h1>

<p align="center">Wallpapers and a screensaver made from the duck mascot kit.</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/javascript-no%20libraries-F7DF1E?logo=javascript&logoColor=black" alt="JavaScript, no libraries">
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-00205b" alt="Code licence: MIT"></a>
  <a href="LICENSE-ART"><img src="https://img.shields.io/badge/art-CC%20BY%204.0-00205b" alt="Artwork licence: CC BY 4.0"></a>
  <a href="https://htunteza.com/animation"><img src="https://img.shields.io/badge/live-screensavers-ffdc00" alt="Live: screensavers"></a>
  <a href="https://github.com/finerbrighterlighter/duck-screens/commits"><img src="https://img.shields.io/github/last-commit/finerbrighterlighter/duck-screens" alt="Last commit"></a>
  <img src="https://img.shields.io/github/repo-size/finerbrighterlighter/duck-screens" alt="Repository size">
</p>

Wallpapers and a screensaver made from the [duck mascot kit](https://github.com/finerbrighterlighter/duck-mascot): a yellow low-poly isometric duck with more than 100 variants. One generator makes desktop, Mac, iPhone and iPhone Duo wallpapers; a browser preview plays 23 screensaver modes.

**Watch the screensavers: [htunteza.com/animation](https://htunteza.com/animation)**. All 23 modes run in your browser, with controls for set, previous, pause, next, speed and hold.

![Screensaver modes](media/saver-modes.jpg)

## Download

Open a folder, tap a wallpaper, then use the download button. No build needed.

| Screen | Size | Folder |
|---|---|---|
| Desktop | 3840 × 2160 | [wallpapers/desktop/png](wallpapers/desktop/png) |
| Mac | 2560 × 1600 | [wallpapers/mac/png](wallpapers/mac/png) |
| iPhone | 1290 × 2796 | [wallpapers/phone/png](wallpapers/phone/png) |
| iPhone Duo | open, closed, upright | [wallpapers/duo/png](wallpapers/duo/png) |

Every PNG has an SVG twin in the `svg/` folder next to it. The contact sheets (`wallpapers/sheet-*.png`) show each set at a glance.

## Quick start

Clone the kit next to this repo. Both parts find it as `../duck-mascot`, or through `$DUCK_KIT`. The kit already holds its built SVGs, so you do not need to rebuild it.

```bash
git clone https://github.com/finerbrighterlighter/duck-mascot
git clone https://github.com/finerbrighterlighter/duck-screens
cd duck-screens

cd wallpapers && python3 make.py && python3 sheet.py && cd ..   # every wallpaper + contact sheets
cd saver && python3 build_assets.py && cd ..                      # screensaver assets
# then open saver/preview/index.html in a browser
```

| Need | For |
|---|---|
| Python 3.10+ (standard library only) | Both parts |
| [`resvg`](https://github.com/linebender/resvg) | Wallpaper PNGs |
| Headless Chromium (optional) | `saver/shoot.sh` screenshots |
| Pillow (optional) | `tools/make_media.py`, the README images |

## How it works

```mermaid
flowchart LR
  K["duck-mascot kit<br/>out/svg, out/views, model + renderer"] --> W["wallpapers/make.py<br/>one function per style"]
  K --> A["saver/build_assets.py<br/>every duck, split into boxes"]
  W --> P["desktop/, mac/, phone/, duo/<br/>SVG + PNG"]
  A --> J["saver/preview/assets.js"]
  J --> S["saver/preview<br/>core.js + lib.js + modes/"]
```

1. Both parts read the kit and never change it. New duck art comes from the kit.
2. A wallpaper style is a Python function that takes the screen size and returns an SVG. `resvg` turns it into a PNG at each screen size.
3. `build_assets.py` packs every kit duck into one JavaScript file. It uses the kit renderer to split each duck into its boxes, in the kit's own depth order, so a mode can build a duck box by box.
4. A screensaver mode is a JavaScript object with `setup` and `draw(t)`. `draw(t)` depends only on the time, so any frame can be frozen for a screenshot (`?t=12.5`).
5. A duck that holds a flag never flips left-right, because a mirrored flag is wrong. Both parts enforce this rule.

## Outputs

| Path | Content |
|---|---|
| `wallpapers/desktop/png/<style>-desktop.png` | 34 desktop wallpapers, 3840 × 2160 (also fit 1920 × 1080) |
| `wallpapers/mac/png/<style>-mac.png` | The same 34 styles at 2560 × 1600, for 13-inch MacBooks |
| `wallpapers/phone/png/<style>-iphone.png` | 91 iPhone wallpapers, 1290 × 2796: 10 styles, a pair set and a story set |
| `wallpapers/duo/png/duo-<design>-<screen>.png` | 42 iPhone Duo wallpapers: open, closed and upright for each design |
| `wallpapers/sheet-*.png` | Contact sheets of each set |
| `saver/preview/index.html` | The screensaver: 23 modes in three sets |

Each PNG has an SVG twin in the matching `svg/` folder. The built wallpapers are in the repo, so you can download them without building: open a PNG on GitHub and use the download button. `make.py` rebuilds them all in about a minute.

![Desktop wallpapers](media/wallpapers-desktop.jpg)

## Wallpaper styles and use cases

**Desktop and Mac**

| Style | Look | Use case |
|---|---|---|
| `blueprint`, `drawing` | Drafting sheet: dimensioned isometric duck, numbered balloons, three views, parts list, title block. `drawing` is ink on paper | A desk that likes engineering drawings, dark or light |
| `exploded`, `exploded-blueprint` | The duck pulled apart, every part numbered, with a parts legend | "How it is made" screens, talks about parts and systems |
| `popgrid`, `hats`, `places`, `seasons` | Pop-art tiles: colour ducks, job ducks, place ducks, holiday ducks | A colourful, busy desktop |
| `journey-work`, `journey-places` | Ducks walk an isometric stepping-stone path, one stop per duck | A route: jobs, places, a timeline. Edit the stops in `make.py` |
| `solo`, `pair`, `macro` | One calm duck; two ducks on a split; an extreme close-up of the head | Minimal desktops, icons stay readable |
| `flock` | A lattice of ducks, colour changes row by row | Patterned backgrounds |
| `aurora`, `pond`, `sky` | Polar night; a duck in still water; a duck flying over water | Calm scenes |
| `weather` | Pop-art grid of the 11 weather ducks, one tile colour per weather | A colourful, busy desktop |
| `weather-<duck>` | One weather duck in a full-screen scene: rain, snow, hot, heat, cold, storm, haze, fog, sleet, windy, icy | A wallpaper for the season or the mood. The scenes do not follow the real weather |
| `aqua-duck`, `leopard-duck`, `galaxy-duck`, `dune-duck` | Homages to Mac OS X era wallpapers: blue glass arcs, a space aurora, a galaxy, dunes | Nostalgia |

**iPhone**

| Set | Content |
|---|---|
| Styles | `solo`, `blueprint`, `popgrid`, `macro`, `flock`, `aurora`, `exploded`, `pond`, `sky`, `pair`. The subject sits between 38 % and 86 % of the height, clear of the clock and the dock |
| Pair set | Two ducks per wallpaper: 9 layouts (mirror, floor, portal, stack, iso, talk, diagonal, and a lock + home pair) in 6 colour pairs |
| Story set | Mirror, floor and portal pairs that go from one duck to another: a new job, a new place |
| iPhone Duo set | Foldable layouts. The closed screen shows the right half of the open wallpaper, so the right half works alone; nothing important sits on the crease |

![Phone wallpapers](media/wallpapers-phone.jpg)

![iPhone Duo wallpapers: open, closed and upright](media/wallpapers-iphone-duo.jpg)

## Screensaver modes and use cases

| Set | Modes | Use case |
|---|---|---|
| Duck (default) | `assembly`, `parade`, `parade-night`, `blueprint`, `pond`, `bounce`, `voxel`, `day`, `flyover`, `clock`, `tour` | Everyday idle screen; `clock` for a desk, `day` and `parade` for a long watch |
| Classic (`?set=classic`) | `duck-maze`, `duck-text3d`, `duck-space`, `duck-mystify`, `duck-marquee`, `duck-xp`, `duck-bubbles`, `duck-ribbons`, `duck-flap` | Duck homages to classic Windows screensavers |
| Mac (`?set=mac`) | `duck-flurry`, `duck-name`, `duck-word` | Duck homages to classic Mac OS X screensavers |

`saver/README.md` describes every mode and the URL parameters. Native Mac and Linux savers are planned; web-view screensavers break on macOS since Sonoma, so the Mac saver will be native.

## Layout

```
duck-screens/
├── wallpapers/     make.py (all styles), mac_classic.py, weather.py, sheet.py
├── saver/          build_assets.py, preview/ (index.html, core.js, lib.js, modes/), shoot.sh, contact.py, push_mac.sh
├── tools/          make_media.py (README images)
└── media/          README images
```

## Credits

| Item | Use |
|---|---|
| [duck-mascot](https://github.com/finerbrighterlighter/duck-mascot) by Htun Teza, CC BY 4.0 | Every duck |
| Classic Windows and Mac OS X screensavers and wallpapers | Ideas and motion only. The homages use duck-kit art; no logos or artwork from Microsoft or Apple |
| JetBrains Mono, Karla | Named in the SVGs as the text fonts; not included. Other fonts take their place when they are missing |

## Licence

| Part | Licence |
|---|---|
| Code: `wallpapers/*.py`, `saver/` (scripts and `preview/` code), `tools/` | MIT, see `LICENSE` |
| Artwork: the wallpapers and screens that the code makes, and `media/` | CC BY 4.0, see `LICENSE-ART` |

You can reuse the wallpapers and screens. For the artwork, give credit: "Duck mascot by Htun Teza, CC BY 4.0", with a link to the kit repository.
