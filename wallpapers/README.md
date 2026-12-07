# Duck wallpapers

This folder makes phone and desktop wallpapers from the duck mascot kit.
The generator reads the kit SVGs in the kit's `out/` folder and does not change them.
It finds the kit through `$DUCK_KIT`, or a `duck-mascot` checkout next to this repo.

## Build

1. Rebuild the kit if its ducks changed: `cd ../../duck-mascot && python -m duckgen build`.
2. Make all wallpapers: `python3 make.py`.
3. Make one style only: `python3 make.py aurora`.
4. Make the contact sheets: `python3 sheet.py`.
5. Make a draft of a desktop-only style: `python3 make.py --preview weather-rain`. Drafts go to `preview/` (not tracked).
6. Test the weather styles: `python3 -m unittest test_weather`.

The build uses only the Python standard library and `resvg`.

## Sizes

| Device | Pixels | Notes |
|---|---|---|
| iphone | 1290 × 2796 | iPhone Pro Max size; smaller iPhones scale it down. The subject stays between 38 % and 86 % of the height, clear of the clock and the dock. |
| desktop | 3840 × 2160 | 4K, 16:9. Also fits 1920 × 1080 screens. |
| mac | 2560 × 1600 | 16:10, for 13.3" MacBook Retina screens. Every desktop style is made at this size too. |

## Styles

| Style | Look | Ducks used |
|---|---|---|
| solo | Navy field, one duck, mono caption | station |
| blueprint | Drafting sheet: zoned border, dimensioned isometric drawing, numbered balloons, three views, parts list (desktop), title block | blueprint, views |
| popgrid | Pop-art tiles, one colour duck per tile | 12 (phone) or 16 (desktop) colour ducks |
| macro | Extreme close-up of the head | duck |
| flock | Isometric lattice of ducks; the colour changes by row | 11 colour ducks |
| aurora | Polar night with aurora and snow | norway-winter |
| exploded | Exploded view: assembly axes, numbered balloons, parts legend | exploded |
| pond | Duck sits in the water: waterline, isometric ripple rings, reflection | swimming |
| sky | Duck flies above the water: speed lines, soft shadow below | flying |
| pair | Diagonal yellow and navy split | navy, station |

## Desktop-only set

`python3 make.py` builds these with the rest. One style alone: `python3 make.py journey-work`. They are made at the desktop size and the mac size.

| Style | Look |
|---|---|
| journey-work | Ducks walk an isometric stepping-stone path. The stops are in `JOURNEY_WORK` (dentist, data engineer, data janitor, epidemiologist, PhD student); edit them for your own route. |
| journey-places | Myanmar → Thailand → Norway, with flags and stones in country colours |
| journey-places-oldflag | The same, with the former Myanmar flag |
| drawing | The blueprint as ink on drafting paper (light theme) |
| exploded-blueprint | The exploded duck drawn on blueprint paper, with balloons and the parts legend |
| hats | Pop-art grid of every Work duck in the kit (32 now) |
| places | Pop-art grid of every Places duck (19 now) |
| seasons | Pop-art grid of every Seasons duck (26 now) on yellow tiles (the kit gives them non-yellow palettes for this) |
| weather | Pop-art grid of the 11 weather ducks. Each tile has the colour of its weather. The order keeps touching tiles apart in colour |
| `weather-<duck>` | One weather duck on the right third of the screen. Its weather fills the screen: rain, snow, hot, heat, cold, storm, haze, fog, sleet, windy, icy. The effects never cover the face |

The grids read their ducks from the kit groups. `grid_shape()` picks the columns and rows from the duck count, so a new kit duck gets a tile at the next build.

## iPhone pair set

The word "duo" is kept for the Apple iPhone Duo foldable. "Pair" means two ducks on an ordinary iPhone.

`python3 make.py pair-set` makes 54 phone-only files: 9 layouts in 6 colour pairs.
`sheet.py` shows them in `sheet-pair-1.png` (first 3 pairs) and `sheet-pair-2.png` (last 3 pairs).

| Layout | Look |
|---|---|
| pair-diagonal | Steep split; two ducks face each other across the line |
| pair-iso | Split on the 30-degree isometric axis; both ducks walk parallel to the line |
| pair-mirror | Duck A stands on a horizontal line; duck B hangs upside down below it |
| pair-stack | A small duck A rides on the head of a big duck B |
| pair-talk | The diagonal layout with "QUACK?" and "QUACK!" speech bubbles |
| pair-floor | Isometric checkerboard floor; colour A in the back rows, colour B in the front rows |
| pair-portal | A round window of colour A in a field of colour B; duck B looks up at duck A |
| pair-lock + pair-home | Use as an iOS wallpaper pair. The home screen swaps the colours and turns the duck round. |

| Pair | Duck A on background | Duck B on background |
|---|---|---|
| classic | navy on yellow | station on navy |
| red-mint | red on mint | mint on deep red |
| purple-gold | purple on gold | gold on purple |
| pink-green | pink on pale green | green on deep pink |
| ink-white | ink on paper | white on charcoal |
| mallard-teal | mallard on cream | brown on deep teal |

## Story set (iPhone)

`python3 make.py story-set` makes 27 phone files named `story-<layout>-<pair>-iphone.png`. `sheet.py` shows them in `sheet-story.png`.
Each pair goes from one duck to another. The variant ducks keep the yellow plumage, so the backgrounds carry the job or the place.

| Pair | From (duck, background) | To (duck, background) |
|---|---|---|
| dentist-data-engineer | dentist, clinic mint | data-engineer, navy |
| epidemiologist-data-engineer | epidemiologist, pale blue | data-engineer, navy |
| phd-student-phd-defended | phd-student, paper | phd-defended, maroon |
| myanmar-norway | burmese-flag, thanaka cream | norway, fjord blue |
| myanmar-oldflag-norway | burmese-flag-old, thanaka cream | norway, fjord blue |
| myanmar-thailand | burmese-longyi, thanaka cream | thai, indigo |
| myanmar-thailand-flags | burmese-flag, thanaka cream | thai-flag, indigo |
| myanmar-oldflag-thailand-flags | burmese-flag-old, thanaka cream | thai-flag, indigo |
| thailand-norway | thai-flag, indigo | norway-winter, snow |

Country rule: if one duck holds a flag, the other duck holds one too. A duck that holds a flag never flips left-right, because a mirrored flag is wrong. `place()` enforces this. An upside-down reflection is allowed. The Norway ducks always hold a flag.
The Myanmar flag ducks come with the current flag and the former flag, so both versions are made.

| Layout | Where "from" goes | Where "to" goes |
|---|---|---|
| mirror | the reflection below the line | stands upright on the line |
| floor | back rows | front rows |
| portal | outside the window, looking up | inside the window |

In the mirror layout the feet (not the bounding box) touch the line. Each duck is clipped to its own half, so props below the feet do not cross the line.

## iPhone Duo set (foldable)

`python3 make.py duo-set` makes 42 files in `duo/png/`: 14 designs, each for 3 screens.
`sheet.py` shows them in `sheet-duo.png` (4 designs) and `sheet-duo-mirror-1.png` / `-2.png` (10 mirror pairs).
The sheets mark the crease with a red dashed line. The wallpapers do not have this line.

| Screen | Pixels | Crease | Source |
|---|---|---|---|
| open (inner, landscape) | 2670 × 1878 | vertical, at the centre | drawn |
| closed (outer) | 1398 × 2034 | none | the right half of the open file, scaled to fill |
| upright (inner, portrait) | 1878 × 2670 | horizontal, at the middle | drawn |

The outer screen shows the right half of the full wallpaper. For this reason the right half of every open design must work alone.
The closed file is not drawn separately: `closed_from_open()` frames the open SVG on its right half.
The right-half subject stays below the closed screen's clock (about the top 30 %).
The sizes come from Apple's wallpaper files, because Apple publishes no display spec. The right-half behaviour is not checked on a device.

| Design | Left half of open | Right half of open (= closed) | Upright |
|---|---|---|---|
| duo-exploded | FIG. 1 parts legend | exploded duck with balloons | legend above the crease, duck below |
| duo-blueprint | three views and parts list | iso drawing and title block | views above the crease, drawing below |
| duo-two | navy duck on yellow | yellow duck on navy | yellow above, navy below |
| duo-pond | open water with lily pads | swimming duck | lily pads above, duck below |
| duo-mirror-&lt;pair&gt; | old stage, the mirror image | new stage, facing the crease | new stage on top, old stage reflected below |

In duo-mirror the crease is the mirror. The new stage stands in the right half, so the closed phone shows where the duck is now.
Opening the phone shows the old stage as its reflection. The pairs are `classic` and every story pair (see the story set).

## Layout

```
duck_screens/wallpapers/
├── make.py              generator, one function per style
├── sheet.py             contact sheets
├── mac_classic.py       Mac OS X era homages (aqua, leopard, galaxy, dune)
├── phone/
│   ├── png/<style>-iphone.png     91 files (9 styles + 55 pair set + 27 story set)
│   └── svg/<style>-iphone.svg
├── mac/
│   ├── png/<style>-mac.png        22 files (16:10)
│   └── svg/<style>-mac.svg
├── desktop/
│   ├── png/<style>-desktop.png    22 files
│   └── svg/<style>-desktop.svg
├── duo/
│   ├── png/duo-<design>-<screen>.png  42 files (iPhone Duo)
│   └── svg/
└── sheet-*.png (desktop, mac, iphone, pair-1/2, story, duo, duo-mirror-1/2)
```

To add a style, write a function `name(w, h, phone)` that returns an SVG string, and add it to `STYLES`.
