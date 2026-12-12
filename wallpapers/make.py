"""Duck wallpapers: compose kit ducks into phone and desktop wallpapers.

Reads SVGs from the duck kit's out/ folder (read only; see find_kit). Writes <device>/svg and <device>/png here.
Usage: python3 make.py [--preview] [style ...]
"""
import math
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZES = {"iphone": (1290, 2796), "desktop": (3840, 2160),
         "mac": (2560, 1600)}   # 13.3" MacBook Retina, 16:10

YELLOW, NAVY, INK, PAPER = "#ffdc00", "#00205b", "#0d1117", "#f4f1ea"
SANS, MONO = "Karla", "JetBrains Mono"



def find_kit():
    """The duck kit checkout: $DUCK_KIT, else a sibling duck-mascot (or duck_mascot) folder."""
    import os
    here = Path(__file__).resolve().parent
    for c in [os.environ.get("DUCK_KIT"), here.parent.parent / "duck-mascot", here.parent.parent / "duck_mascot"]:
        if c and (Path(c) / "duckgen").is_dir():
            return Path(c)
    raise SystemExit("duck kit not found: set DUCK_KIT to a duck-mascot checkout")


KIT = find_kit() / "out"

# ---------- duck loading ----------

def load(rel, shadow="keep", drop=()):
    """Return (inner_svg, bbox) of a kit SVG. shadow: keep | drop | <colour>. drop: group id prefixes."""
    s = (KIT / rel).read_text()
    for g in drop:
        s = re.sub(rf'<g id="{g}[^"]*">.*?</g>', "", s)
    if shadow == "drop":
        s = re.sub(r'<g id="shadow">.*?</g>', "", s)
    elif shadow != "keep":
        s = re.sub(r'(<g id="shadow">.*?</g>)',
                   lambda m: re.sub(r'(fill|stroke)="#[0-9a-f]+"', rf'\1="{shadow}"', m.group(1)), s)
    head = re.match(r"<svg[^>]*>", s).group(0)
    inner = s[len(head):s.rindex("</svg>")]
    flag = "_flag" in inner              # group ids such as norway_flag, myanmar_flag_old
    inner = re.sub(r' id="[^"]*"', "", inner)
    if flag:
        inner = FLAG_MARK + inner
    attrs = " ".join(f'{k}="{v}"' for k, v in re.findall(r'(fill|stroke|stroke-width|stroke-linejoin)="([^"]*)"', head))
    nums = []
    for blob in re.findall(r'(?:points|d)="([^"]+)"', s):
        nums += [float(x) for x in re.findall(r"-?\d+\.?\d*", blob)]
    xs, ys = nums[0::2], nums[1::2]
    return f"<g {attrs}>{inner}</g>", (min(xs), min(ys), max(xs), max(ys))


def recolour_lines(inner, colour, width_scale=1.0):
    """Turn a filled duck into a line drawing in one colour."""
    inner = re.sub(r'fill="#[0-9a-f]+"', 'fill="none"', inner)
    inner = re.sub(r'stroke="#[0-9a-f]+"', f'stroke="{colour}"', inner)
    return inner.replace('stroke-width="0.75"', f'stroke-width="{1.6 * width_scale}"')


FLAG_MARK = "<!--flag-->"


def place(duck, cx, cy, h, flip=False, extra=""):
    """Place a duck so its bbox height = h, centred on (cx, cy).
    Rule: a duck that holds a flag never flips left-right, because a mirrored flag is wrong."""
    inner, (x0, y0, x1, y1) = duck
    if FLAG_MARK in inner:
        flip = False
    k = h / (y1 - y0)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    sx = -k if flip else k
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sx:.4f},{k:.4f}) '
            f'translate({-mx:.1f},{-my:.1f})" {extra}>{inner}</g>')


def mapper(duck, cx, cy, h):
    """Return f(x, y) that maps kit coordinates to canvas coordinates, matching place()."""
    _, (x0, y0, x1, y1) = duck
    k = h / (y1 - y0)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    return lambda x, y: (cx + (x - mx) * k, cy + (y - my) * k)


def parts(rel):
    """Centre of each named group in a kit SVG, in kit coordinates."""
    s = (KIT / rel).read_text()
    out = {}
    for name, blob in re.findall(r'<g id="([^"]+)">(.*?)</g>', s):
        n = [float(x) for x in re.findall(r"-?\d+\.?\d*", " ".join(re.findall(r'(?:points|d)="([^"]+)"', blob)))]
        if n:
            xs, ys = n[0::2], n[1::2]
            out[name] = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    return out


def ground(rel):
    """Lowest y of the shadow group (where the feet meet the ground), in kit coordinates."""
    s = (KIT / rel).read_text()
    m = re.search(r'<g id="shadow">(.*?)</g>', s)
    if not m:
        return load(rel)[1][3]
    n = [float(x) for x in re.findall(r"-?\d+\.?\d*", " ".join(re.findall(r'points="([^"]+)"', m.group(1))))]
    return max(n[1::2])


def diamond(cx, cy, a, **attrs):
    """Isometric rhombus (2:1.15) centred on (cx, cy), half-width a."""
    b = a * 0.577
    extra = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    return f'<path d="M{cx-a:.1f} {cy:.1f}L{cx:.1f} {cy-b:.1f}L{cx+a:.1f} {cy:.1f}L{cx:.1f} {cy+b:.1f}Z" {extra}/>'


def balloon(n, px, py, bx, by, r, col, fill, fs):
    """Numbered drawing balloon at (bx, by) with a leader to (px, py)."""
    d = math.hypot(bx - px, by - py) or 1
    ex, ey = bx - (bx - px) / d * r, by - (by - py) / d * r
    return (f'<path d="M{px:.1f} {py:.1f}L{ex:.1f} {ey:.1f}" stroke="{col}" stroke-width="{r*0.07:.1f}"/>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r*0.14:.1f}" fill="{col}"/>'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r:.1f}" fill="{fill}" stroke="{col}" stroke-width="{r*0.08:.1f}"/>'
            + text(bx, by + fs * 0.36, f"{n}", fs, col, MONO, 600, "middle"))


def doc(w, h, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f"<defs>{defs}</defs>{body}</svg>")


def text(x, y, s, size, fill, family=SANS, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')


# ---------- styles ----------
# Phone layout rule: the lock-screen clock covers about 12-30 % of the height,
# and the dock covers the bottom 10 %. Keep the subject between 38 % and 86 %.

def solo(w, h, phone):
    """Navy field, one station duck, a mono caption. Quiet."""
    duck = load("svg/station.svg", shadow="#001640")
    if phone:
        body = place(duck, w / 2, h * 0.62, h * 0.30)
        cap_y = h * 0.86
    else:
        body = place(duck, w * 0.5, h * 0.50, h * 0.46)
        cap_y = h * 0.90
    cap = text(w / 2, cap_y, "DUCK · 001", h * (0.016 if phone else 0.026), "#6f88c4", MONO, 500, "middle",
               'letter-spacing="6"')
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{NAVY}"/>{body}{cap}')


COLOURS = ["station", "navy", "red", "ink", "night", "pastel", "white", "mallard",
           "gold", "mint", "green", "purple", "pink", "brown", "invert", "duck"]
TILES = {"station": NAVY, "navy": YELLOW, "red": "#ffe6d5", "ink": "#ff6700", "night": "#ffdc00",
         "pastel": "#3d2c6b", "white": "#ff6f61", "mallard": "#f2d7a0", "gold": "#1d1d1d",
         "mint": "#ff8fb1", "green": "#ffe9a8", "purple": "#c6f05a", "pink": "#1f6f6b",
         "brown": "#9fd8f0", "invert": "#ffdc00", "duck": "#2a2a72"}


def popgrid(w, h, phone):
    """Pop-art grid: every colour duck on its own contrasting tile."""
    cols, rows = (3, 4) if phone else (8, 2)
    names = COLOURS[: cols * rows]
    if phone:  # top two rows stay plain so the clock reads
        top = h * 0.30
    else:
        top = 0
    cw, ch = w / cols, (h - top) / rows
    out = [f'<rect width="{w}" height="{h}" fill="{INK}"/>']
    if phone:
        out.append(text(w / 2, top * 0.93, "SAME DUCK, 12 COATS", w * 0.035, "#8b8b8b", MONO, 500, "middle",
                        'letter-spacing="8"'))
    for i, n in enumerate(names):
        r, c = divmod(i, cols)
        x, y = c * cw, top + r * ch
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw+1:.1f}" height="{ch+1:.1f}" fill="{TILES[n]}"/>')
        out.append(place(load(f"svg/{n}.svg", shadow="drop"), x + cw / 2, y + ch / 2, min(cw, ch) * 0.78,
                         flip=(r + c) % 2 == 1))
    return doc(w, h, "".join(out))


def macro(w, h, phone):
    """Extreme close-up of the head: blocks become abstract colour fields."""
    inner, _ = load("svg/duck.svg", shadow="drop")
    # Head + beak + eyes region in kit coords: x 169-460, y 0-297. Eye_r centre ~ (381, 160).
    fx, fy = 360, 175
    if phone:
        fx, fy = 345, 215
    k = (w / 175) if phone else (w / 330)
    body = f'<g transform="translate({w*0.5:.0f},{h*0.6 if phone else h*0.5:.0f}) scale({k:.3f}) translate({-fx},{-fy})">{inner}</g>'
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="#ffb000"/>{body}')


def flock(w, h, phone):
    """Isometric parade: rows of ducks on a diamond lattice, colour shifts row by row."""
    order = ["station", "gold", "duck", "red", "pink", "purple", "navy", "night", "mint", "green", "mallard"]
    ducks = {n: load(f"svg/{n}.svg", shadow="#00000022") for n in order}
    dh = (w / 5.2) if phone else (h / 6.5)
    sx, sy = dh * 0.95, dh * 0.55  # iso lattice steps
    out = [f'<rect width="{w}" height="{h}" fill="{PAPER}"/>']
    items = []
    for i in range(-30, 31):
        for j in range(-30, 31):
            x = w / 2 + (i - j) * sx
            y = h / 2 + (i + j) * sy
            if -dh < x < w + dh and -dh < y < h + dh:
                band = (i + j) // 2
                items.append((y, x, order[band % len(order)], (i % 5 == 2 and j % 4 == 1)))
    for y, x, n, odd in sorted(items):
        out.append(place(ducks[n], x, y, dh, flip=odd))
    return doc(w, h, "".join(out))


def aurora(w, h, phone):
    """Polar night: aurora curtains, stars, snow line, one winter duck."""
    rnd = random.Random(7)
    defs = ('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#02040f"/><stop offset=".6" stop-color="#0b1a3a"/>'
            '<stop offset="1" stop-color="#16325c"/></linearGradient>'
            '<filter id="b" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>'
            '<filter id="b2" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>')
    out = [f'<rect width="{w}" height="{h}" fill="url(#sky)"/>']
    for _ in range(260 if phone else 420):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h * 0.8)
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice([1.2,1.6,2.2,3])}" fill="#fff" opacity="{rnd.uniform(.3,.9):.2f}"/>')
    for k, (col, op, amp, base) in enumerate([("#3cff9e", .55, .07, .30), ("#22d3a6", .45, .05, .40),
                                               ("#a46bff", .30, .06, .22)]):
        pts = []
        for t in range(0, 41):
            x = w * t / 40
            y = h * (base + amp * math.sin(t / 40 * math.pi * (2.2 + k) + k))
            pts.append((x, y))
        top = " ".join(f"{x:.0f},{y - h*0.10:.0f}" for x, y in pts)
        bot = " ".join(f"{x:.0f},{y + h*0.03:.0f}" for x, y in reversed(pts))
        out.append(f'<polygon points="{top} {bot}" fill="{col}" opacity="{op}" filter="url(#b)"/>')
        line = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
        out.append(f'<polyline points="{line}" fill="none" stroke="{col}" stroke-width="{h*0.006:.0f}" opacity=".7" filter="url(#b2)"/>')
    snow_y = h * (0.80 if phone else 0.78)
    out.append(f'<path d="M0 {snow_y} Q{w*0.3} {snow_y - h*0.03} {w*0.55} {snow_y} T{w} {snow_y - h*0.01} V{h} H0Z" fill="#dfe8f5"/>')
    duck = load("svg/norway-winter.svg", shadow="#b8c6dc")
    dh = h * (0.17 if phone else 0.30)
    out.append(place(duck, w * (0.5 if phone else 0.62), snow_y - dh * 0.40, dh))
    return doc(w, h, "".join(out), defs)


BOM = [("HEAD", "head", 1, "PLUMAGE"), ("BEAK", "beak", 1, "BILL"), ("EYE", "eye_r", 2, "INK"),
       ("BODY", "body", 1, "PLUMAGE"), ("TAIL", "tail", 1, "PLUMAGE"), ("FOOT", "foot_l", 2, "BILL")]
BP_ANGLE = {"head": (-95, .30), "beak": (15, .22), "eye_r": (-35, .26), "body": (185, .40), "tail": (-150, .20),
            "foot_l": (150, .22)}


def arrow(x, y, ang, size, col):
    a = math.radians(ang)
    p1 = (x - size * math.cos(a - .35), y - size * math.sin(a - .35))
    p2 = (x - size * math.cos(a + .35), y - size * math.sin(a + .35))
    return f'<polygon points="{x:.1f},{y:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{col}"/>'


def dimension(x1, y1, x2, y2, label, col, fs, vertical):
    """Dimension line with two arrowheads and a centred label."""
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    gap = fs * 2.2
    if vertical:
        line = f'M{x1:.1f} {y1:.1f}V{my-gap:.1f}M{x1:.1f} {my+gap:.1f}V{y2:.1f}'
        lab = text(mx, my + fs * .35, label, fs, col, MONO, 500, "middle", f'transform="rotate(-90 {mx:.1f} {my:.1f})"')
    else:
        line = f'M{x1:.1f} {y1:.1f}H{mx-gap:.1f}M{mx+gap:.1f} {y1:.1f}H{x2:.1f}'
        lab = text(mx, my + fs * .35, label, fs, col, MONO, 500, "middle")
    return (f'<path d="{line}" stroke="{col}" stroke-width="{fs*.08:.1f}" fill="none"/>' + lab
            + arrow(x2, y2, ang, fs * .7, col) + arrow(x1, y1, ang + 180, fs * .7, col))


BP_THEMES = {
    # dark = white lines on blueprint blue; light = ink on drafting paper
    "dark": dict(line="#eef3ff", dim="#a9c0f0", paper="#123a7a", grid="#1c4689", grid5="#2a59a5",
                 v0=("#2a63b8", .55), v1=("#05214f", .6), fill="#1f4c96", head="#1d4a92"),
    "light": dict(line="#1d2733", dim="#6b7686", paper="#f3f0e8", grid="#e4dfd3", grid5="#d3ccbc",
                  v0=("#ffffff", .5), v1=("#c9c1ae", .35), fill="#dde5ee", head="#e4ddcd"),
}
BP_VIEWS = [("front", "A"), ("side", "B"), ("top", "C")]


def bp_paper(w, h, unit, T):
    """Drafting paper: fine grid, 5-unit grid, soft vignette. Returns (defs, elements)."""
    defs = (f'<pattern id="g" width="{unit}" height="{unit}" patternUnits="userSpaceOnUse">'
            f'<path d="M{unit} 0V{unit}H0" fill="none" stroke="{T["grid"]}" stroke-width="1.2"/></pattern>'
            f'<pattern id="G" width="{unit*5}" height="{unit*5}" patternUnits="userSpaceOnUse">'
            f'<path d="M{unit*5} 0V{unit*5}H0" fill="none" stroke="{T["grid5"]}" stroke-width="2"/></pattern>'
            f'<radialGradient id="v" cx=".45" cy=".45" r=".8"><stop offset="0" stop-color="{T["v0"][0]}" stop-opacity="{T["v0"][1]}"/>'
            f'<stop offset="1" stop-color="{T["v1"][0]}" stop-opacity="{T["v1"][1]}"/></radialGradient>')
    return defs, [f'<rect width="{w}" height="{h}" fill="{T["paper"]}"/>',
                  f'<rect width="{w}" height="{h}" fill="url(#g)"/><rect width="{w}" height="{h}" fill="url(#G)"/>',
                  f'<rect width="{w}" height="{h}" fill="url(#v)"/>']


def bp_view(name, letter, vx, vy, vh, unit, fs, T):
    """One orthographic view with centre lines and a label."""
    BP_LINE, BP_DIM = T["line"], T["dim"]
    inner, bb = load(f"views/duck-{name}.svg")
    inner = re.sub(r'fill="#[0-9a-f]+"', f'fill="{T["fill"]}"', inner)
    inner = re.sub(r'stroke="#[0-9a-f]+"', f'stroke="{BP_LINE}"', inner).replace('stroke-width="0.75"', 'stroke-width="2.6"')
    k = vh / (bb[3] - bb[1])
    hw = (bb[2] - bb[0]) * k / 2
    cl = f'stroke="{BP_DIM}" stroke-width="{fs*.05:.1f}" stroke-dasharray="{fs*1.2:.0f} {fs*.3:.0f} {fs*.2:.0f} {fs*.3:.0f}"'
    return (f'<path d="M{vx-hw-unit*.6:.0f} {vy:.0f}H{vx+hw+unit*.6:.0f}M{vx:.0f} {vy-vh/2-unit*.6:.0f}V{vy+vh/2+unit*.6:.0f}" {cl}/>'
            + place((inner, bb), vx, vy, vh)
            + text(vx, vy + vh / 2 + unit * 1.9, f"VIEW {letter}", fs * .9, BP_LINE, MONO, 600, "middle", 'letter-spacing="3"')
            + text(vx, vy + vh / 2 + unit * 1.9 + fs * 1.2, name.upper(), fs * .7, BP_DIM, MONO, 400, "middle", 'letter-spacing="3"'))


def blueprint_sheet(w, h, L):
    """Drafting sheet built from a layout dict L.

    L keys: unit, fs, zones (zx, zy), iso (cx, cy, dh) | None, dims ('w' and/or 'h'), balloons (bool),
    views [(x, y, vh), ...] | None, fold ('v', x) | ('h', y) | None, title (x0, yb, tb_w, sheet) | None, bom (bool).
    """
    T = BP_THEMES[L.get("theme", "dark")]
    line, dim, paper = T["line"], T["dim"], T["paper"]
    unit, fs = L["unit"], L["fs"]
    defs, o = bp_paper(w, h, unit, T)
    # zoned double border
    m1, m2 = unit * 1.0, unit * 1.9
    o.append(f'<rect x="{m1}" y="{m1}" width="{w-2*m1}" height="{h-2*m1}" fill="none" stroke="{line}" stroke-width="2"/>')
    o.append(f'<rect x="{m2}" y="{m2}" width="{w-2*m2}" height="{h-2*m2}" fill="none" stroke="{line}" stroke-width="4"/>')
    zx, zy = L["zones"]
    zf = fs * .7
    for i in range(zx):
        x = m2 + (w - 2 * m2) * (i + .5) / zx
        for y in (m1 + (m2 - m1) / 2, h - m1 - (m2 - m1) / 2):
            o.append(text(x, y + zf * .35, str(i + 1), zf, dim, MONO, 500, "middle"))
        if i:
            xx = m2 + (w - 2 * m2) * i / zx
            o.append(f'<path d="M{xx:.0f} {m1}V{m2}M{xx:.0f} {h-m2}V{h-m1}" stroke="{line}" stroke-width="2"/>')
    for j in range(zy):
        y = m2 + (h - 2 * m2) * (j + .5) / zy
        for x in (m1 + (m2 - m1) / 2, w - m1 - (m2 - m1) / 2):
            o.append(text(x, y + zf * .35, "ABCDEFGH"[j], zf, dim, MONO, 500, "middle"))
        if j:
            yy = m2 + (h - 2 * m2) * j / zy
            o.append(f'<path d="M{m1} {yy:.0f}H{m2}M{w-m2} {yy:.0f}H{w-m1}" stroke="{line}" stroke-width="2"/>')
    # fold / section line
    fold = L.get("fold")
    if fold:
        dash = 'stroke-width="2" stroke-dasharray="14 10"'
        if fold[0] == "v":
            o.append(f'<path d="M{fold[1]:.0f} {m2}V{h-m2}" stroke="{line}" {dash}/>')
        else:
            o.append(f'<path d="M{m2} {fold[1]:.0f}H{w-m2}" stroke="{line}" {dash}/>')
    # main iso drawing
    if L.get("iso"):
        iso = load("svg/blueprint/duck.svg")
        iso = (iso[0].replace('stroke="#00205b"', f'stroke="{line}"'), iso[1])
        cx, cy, dh = L["iso"]
        o.append(place(iso, cx, cy, dh))
        to = mapper(iso, cx, cy, dh)
        (x0, y0), (x1, y1) = to(iso[1][0], iso[1][1]), to(iso[1][2], iso[1][3])
        bw, bh = iso[1][2] - iso[1][0], iso[1][3] - iso[1][1]
        off = unit * 1.4
        ext = f'stroke="{dim}" stroke-width="{fs*.05:.1f}"'
        if "h" in L.get("dims", ""):
            o.append(f'<path d="M{x0-off*1.3:.0f} {y0:.0f}H{x0:.0f}M{x0-off*1.3:.0f} {y1:.0f}H{x0:.0f}" {ext}/>')
            o.append(dimension(x0 - off, y0, x0 - off, y1, f"{bh:.0f}", dim, fs, True))
        if "w" in L.get("dims", ""):
            o.append(f'<path d="M{x0:.0f} {y1:.0f}V{y1+off*1.3:.0f}M{x1:.0f} {y1:.0f}V{y1+off*1.3:.0f}" {ext}/>')
            o.append(dimension(x0, y1 + off, x1, y1 + off, f"{bw:.0f}", dim, fs, False))
        if L.get("balloons"):
            pc = parts("svg/blueprint/duck.svg")
            for n, (_, key, _, _) in enumerate(BOM, 1):
                ang, Ln = BP_ANGLE[key]
                px, py = to(*pc[key])
                bx, by = px + math.cos(math.radians(ang)) * dh * Ln, py + math.sin(math.radians(ang)) * dh * Ln
                o.append(balloon(n, px, py, bx, by, fs * .95, line, paper, fs))
    for (vx, vy, vh), (nm, lt) in zip(L.get("views") or [], BP_VIEWS):
        o.append(bp_view(nm, lt, vx, vy, vh, unit, fs, T))
    # title block (+ parts list)
    if L.get("title"):
        x0, yb, tb_w, sheet = L["title"]
        rh = unit * 1.9
        ty = yb - 2 * rh
        rows = [[("TITLE", "DUCK, ISOMETRIC ASSEMBLY", .68), ("DWG NO", "DUCK-001", .32)],
                [("SCALE", "1:1", .25), ("UNIT", "KIT PX", .25), ("DATE", "2026-12-05", .3), ("SHEET", sheet, .2)]]
        for r, row in enumerate(rows):
            x = x0
            for lab, val, frac in row:
                cw = tb_w * frac
                o.append(f'<rect x="{x:.0f}" y="{ty+r*rh:.0f}" width="{cw:.0f}" height="{rh:.0f}" fill="{paper}" stroke="{line}" stroke-width="2.5"/>'
                         + text(x + unit * .4, ty + r * rh + fs * .85, lab, fs * .55, dim, MONO, 500, "start", 'letter-spacing="2"')
                         + text(x + unit * .4, ty + r * rh + rh - fs * .55, val, fs, line, MONO, 600))
                x += cw
    if L.get("bom"):
        rh = unit * 1.9
        prh = rh * .62
        if L["bom"] is True:
            bx0, bw = L["title"][0], L["title"][2]
            top = L["title"][1] - 2 * rh - prh * (len(BOM) + 1) - unit * .6
        else:
            bx0, bottom, bw = L["bom"]
            top = bottom - prh * (len(BOM) + 1)
        cols = [("ITEM", .14), ("PART", .36), ("QTY", .14), ("MATERIAL", .36)]
        for r in range(len(BOM) + 1):
            y = top + r * prh
            x = bx0
            vals = ["ITEM", "PART", "QTY", "MATERIAL"] if r == 0 else [str(r), BOM[r - 1][0], str(BOM[r - 1][2]), BOM[r - 1][3]]
            for (_, frac), val in zip(cols, vals):
                o.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{bw*frac:.0f}" height="{prh:.0f}" fill="{paper if r else T["head"]}" stroke="{line}" stroke-width="2"/>')
                o.append(text(x + unit * .4, y + prh * .68, val, fs * (.6 if r == 0 else .75), dim if r == 0 else line, MONO, 500))
                x += bw * frac
    return doc(w, h, "".join(o), defs)


def blueprint(w, h, phone, extra=None):
    """Drafting sheet: zoned border, dimensioned iso drawing, balloons, three views, parts list, title block."""
    unit = w / 26 if phone else h / 45
    m2 = unit * 1.9
    if phone:  # on the phone the height dimension collides with balloon 4
        tb_w = w - 2 * m2 - unit * 2
        L = dict(zones=(4, 8), iso=(w * .5, h * .52, h * .27), dims="w",
                 views=[(w * (.22 + .28 * i), h * .735, h * .055) for i in range(3)],
                 title=(w - m2 - unit - tb_w, h * .895, tb_w, "1/1"))
    else:
        tb_w = w * .34
        L = dict(zones=(8, 4), iso=(w * .31, h * .52, h * .62), dims="wh", fold=("v", w * .6),
                 views=[(w * (.66 + .105 * i), h * .27, h * .19) for i in range(3)],
                 title=(w - m2 - unit * 1.2 - tb_w, h - m2 - unit * 1.2, tb_w, "1/1"), bom=True)
    L.update(unit=unit, fs=unit * (.62 if phone else .78), balloons=True)
    L.update(extra or {})
    return blueprint_sheet(w, h, L)


EX_ORDER = [("tail", "TAIL", -150, 45), ("head", "HEAD", -118, 110), ("eye_l", "EYE, LEFT", -72, 100),
            ("eye_r", "EYE, RIGHT", -35, 62), ("beak", "BEAK", 20, 50), ("body", "BODY", 185, 120),
            ("foot_r", "FOOT, RIGHT", 25, 55), ("foot_l", "FOOT, LEFT", 165, 50)]
EX_ACC, EX_INK, EX_MUTE, EX_BG = "#ffdc00", "#ececec", "#7d828c", "#17191d"


def exploded_sheet(w, h, L):
    """Graphite sheet with the duck, exploded or assembled, built from a layout dict L.

    L keys: duck (cx, cy, dh), fs, explode (bool), legend None | ('column', x, y, width) | ('grid', x, y, col_w),
    caption None | (x, y, title, subtitle, anchor).
    """
    fs = L["fs"]
    rel = "svg/exploded.svg" if L.get("explode", True) else "svg/duck.svg"
    duck = load(rel, shadow="drop")
    cx, cy, dh = L["duck"]
    dots = (f'<pattern id="d" width="{fs*1.6:.0f}" height="{fs*1.6:.0f}" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.8" fill="#2a2e35"/></pattern>')
    o = [f'<rect width="{w}" height="{h}" fill="{EX_BG}"/>', f'<rect width="{w}" height="{h}" fill="url(#d)"/>']
    if L.get("explode", True):
        pc = parts(rel)
        to = mapper(duck, cx, cy, dh)
        k = dh / (duck[1][3] - duck[1][1])
        bxc, byc = to(*pc["body"])
        for key, *_ in EX_ORDER:  # assembly axes behind the parts
            if key != "body":
                px, py = to(*pc[key])
                o.append(f'<path d="M{bxc:.0f} {byc:.0f}L{px:.0f} {py:.0f}" stroke="#4a505a" stroke-width="{fs*.08:.1f}" '
                         f'stroke-dasharray="{fs*.5:.0f} {fs*.35:.0f}"/>')
        o.append(place(duck, cx, cy, dh))
        for n, (key, _, ang, Ln) in enumerate(EX_ORDER, 1):
            px, py = to(*pc[key])
            bx, by = px + math.cos(math.radians(ang)) * Ln * k, py + math.sin(math.radians(ang)) * Ln * k
            o.append(balloon(f"{n:02d}", px, py, bx, by, fs * 1.05, EX_ACC, EX_BG, fs * .8))
    else:
        o.append(place(duck, cx, cy, dh))
    lg = L.get("legend")
    if lg and lg[0] == "grid":
        _, x0, y0, colw = lg
        o.append(text(x0, y0, "FIG. 1", fs * 1.6, EX_INK, MONO, 700))
        o.append(text(x0, y0 + fs * 1.4, "DUCK, EXPLODED VIEW · 8 PARTS", fs * .75, EX_MUTE, MONO, 500, "start", 'letter-spacing="2"'))
        for n, (_, lab, *_r) in enumerate(EX_ORDER):
            c, r = divmod(n, 4)
            x, y = x0 + colw * c, y0 + fs * 2.9 + r * fs * 1.5
            o.append(text(x, y, f"{n+1:02d}", fs * .85, EX_ACC, MONO, 700) + text(x + fs * 2.2, y, lab, fs * .85, EX_INK, MONO, 500))
    elif lg and lg[0] == "column":
        _, lx, ly, lw = lg
        o.append(text(lx, ly, "FIG. 1", fs * 3.2, EX_INK, MONO, 700))
        o.append(text(lx, ly + fs * 1.8, "DUCK, EXPLODED VIEW", fs * 1.0, EX_MUTE, MONO, 500, "start", 'letter-spacing="4"'))
        rh = fs * 2.3
        y0 = ly + fs * 4.5
        for n, (_, lab, *_r) in enumerate(EX_ORDER):
            y = y0 + n * rh
            o.append(f'<path d="M{lx:.0f} {y+rh*.35:.0f}H{lx+lw:.0f}" stroke="#30343b" stroke-width="2"/>')
            o.append(text(lx, y, f"{n+1:02d}", fs * 1.1, EX_ACC, MONO, 700) + text(lx + fs * 3, y, lab, fs * 1.1, EX_INK, MONO, 500)
                     + text(lx + lw, y, "×1", fs * .9, EX_MUTE, MONO, 500, "end"))
        o.append(text(lx, y0 + 8 * rh + fs * .8, "8 PARTS · 1 DUCK · NO GLUE", fs * .8, EX_MUTE, MONO, 500, "start", 'letter-spacing="3"'))
    cap = L.get("caption")
    if cap:
        x, y, title, sub, anchor = cap
        o.append(text(x, y, title, fs * 1.6, EX_INK, MONO, 700, anchor))
        o.append(text(x, y + fs * 1.4, sub, fs * .75, EX_MUTE, MONO, 500, anchor, 'letter-spacing="2"'))
    return doc(w, h, "".join(o), dots)


def exploded(w, h, phone):
    """Exploded view on graphite: assembly axes, numbered balloons, parts legend."""
    if phone:
        fs = w * .03
        L = dict(duck=(w * .5, h * .52, h * .40), legend=("grid", w * .08, h * .775, w * .46))
    else:
        fs = h * .022
        L = dict(duck=(w * .38, h * .53, h * .80), legend=("column", w * .72, h * .2, w * .22))
    L["fs"] = fs
    return exploded_sheet(w, h, L)


def water(w, h, seed, defs_id="w"):
    """Teal water: radial depth gradient plus short iso-angled glints."""
    rnd = random.Random(seed)
    defs = (f'<radialGradient id="{defs_id}" cx=".5" cy=".55" r=".8"><stop offset="0" stop-color="#36b9b4"/>'
            '<stop offset=".6" stop-color="#17717a"/><stop offset="1" stop-color="#0a3442"/></radialGradient>')
    o = [f'<rect width="{w}" height="{h}" fill="url(#{defs_id})"/>']
    n = 140 if h > w else 220
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        L = rnd.uniform(.012, .04) * max(w, h)
        sgn = rnd.choice([1, -1])
        o.append(f'<path d="M{x:.0f} {y:.0f}l{L:.0f} {sgn*L*.577:.0f}" stroke="#c9fff7" stroke-width="{rnd.uniform(2,4):.1f}" '
                 f'stroke-linecap="round" opacity="{rnd.uniform(.05,.16):.2f}"/>')
    return defs, o


def ripples(cx, cy, a0, n, grow=.62, col="#d8fff9"):
    o = []
    for i in range(n):
        a = a0 * (1 + i * grow) ** 1.12
        op = max(.04, .55 - i * .055)
        sw = max(2.0, 9 - i * .7)
        o.append(diamond(cx, cy + sw * .9, a, fill="none", stroke="#0a3a45", stroke_width=f"{sw:.1f}", opacity=f"{op*.6:.2f}"))
        o.append(diamond(cx, cy, a, fill="none", stroke=col, stroke_width=f"{sw:.1f}", opacity=f"{op:.2f}",
                         stroke_linejoin="round"))
    return "".join(o)


def pond_scene(w, h, cx, cy, dh, seed=3, extra=""):
    """Swimming duck sitting in the water: iso waterline, ripple rings, submerged tint, reflection.
    extra = SVG drawn on the water before the duck (e.g. lily pads)."""
    defs, o = water(w, h, seed)
    rel = "svg/swimming.svg"
    duck = load(rel, drop=("water_ring",))
    to = mapper(duck, cx, cy, dh)
    k = dh / (duck[1][3] - duck[1][1])
    body = re.search(r'<g id="body">(.*?)</g>', (KIT / rel).read_text()).group(1)
    n = [float(x) for x in re.findall(r"-?\d+\.?\d*", " ".join(re.findall(r'points="([^"]+)"', body)))]
    pts = list(zip(n[0::2], n[1::2]))
    bx, by = max(pts, key=lambda p: p[1])
    half = (max(n[0::2]) - min(n[0::2])) / 2
    vx, vy = to(bx, by - 38)           # front corner of the waterline
    hw = half * k
    t = .577
    big = w + h
    above = f"M{vx-big:.0f} {vy-big*t-big:.0f}L{vx-big:.0f} {vy-big*t:.0f}L{vx:.0f} {vy:.0f}L{vx+big:.0f} {vy-big*t:.0f}L{vx+big:.0f} {vy-big*t-big:.0f}Z"
    below = f"M{vx-big:.0f} {vy-big*t:.0f}L{vx:.0f} {vy:.0f}L{vx+big:.0f} {vy-big*t:.0f}L{vx+big:.0f} {vy+big:.0f}L{vx-big:.0f} {vy+big:.0f}Z"
    defs += (f'<clipPath id="up"><path d="{above}"/></clipPath><clipPath id="dn"><path d="{below}"/></clipPath>'
             '<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".45"/>'
             '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
             f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="{vy-hw:.0f}" width="{w}" height="{dh*1.2:.0f}">'
             f'<rect x="0" y="{vy-hw*t*2:.0f}" width="{w}" height="{dh*1.1:.0f}" fill="url(#fade)"/></mask>')
    rc = (vx, vy - hw * t)              # centre of the waterline diamond
    o.append(ripples(rc[0], rc[1], hw * 1.35, 12, grow=.55))
    o.append(extra)
    placed = place(duck, cx, cy, dh)
    mirror = placed.replace('transform="', f'transform="translate(0,{2*vy:.1f}) scale(1,-1) ', 1)
    o.append(f'<g mask="url(#m)" clip-path="url(#dn)" opacity=".5">{mirror}</g>')
    o.append(f'<g clip-path="url(#dn)" opacity=".28">{placed}</g>')
    o.append(f'<path d="M{vx-hw:.0f} {vy-hw*t:.0f}L{vx:.0f} {vy:.0f}L{vx+hw:.0f} {vy-hw*t:.0f}" fill="none" stroke="#e6fffb" '
             f'stroke-width="{dh*.012:.1f}" stroke-linejoin="round" opacity=".8"/>')
    o.append(f'<g clip-path="url(#up)">{placed}</g>')
    return doc(w, h, "".join(o), defs)


def pond(w, h, phone):
    """Swimming duck sitting in the water: iso waterline, ripple rings, submerged tint, reflection."""
    cx, cy, dh = (w * .5, h * .6, h * .20) if phone else (w * .5, h * .5, h * .30)
    return pond_scene(w, h, cx, cy, dh)


def sky(w, h, phone):
    """Flying duck high above the water; its soft shadow straight below, speed lines behind."""
    defs, o = water(w, h, 5)
    duck = load("svg/flying.svg", shadow="drop")
    if phone:
        cx, cy, dh, drop = w * .5, h * .50, h * .16, h * .28
    else:
        cx, cy, dh, drop = w * .55, h * .36, h * .36, h * .46
    defs += '<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>'
    o.append(f'<g filter="url(#soft)" opacity=".35">{diamond(cx, cy + drop, dh*.36, fill="#05222b")}</g>')
    o.append(ripples(cx, cy + drop, dh * .5, 3, grow=.7))
    # speed lines run back along the flight axis (up-left), behind the tail
    for i, (dx, dy, L) in enumerate([(-.55, -.05, .55), (-.62, .12, .75), (-.5, .26, .45)]):
        x0, y0 = cx + dx * dh, cy + dy * dh
        o.append(f'<path d="M{x0:.0f} {y0:.0f}l{-L*dh:.0f} {-L*dh*.577:.0f}" stroke="#effffb" stroke-width="{dh*.018:.1f}" '
                 f'stroke-linecap="round" opacity="{.6 - i*.12:.2f}"/>')
    o.append(place(duck, cx, cy, dh))
    return doc(w, h, "".join(o), defs)


def pair_style(w, h, phone):
    """Diagonal split yellow / navy; the navy duck stands on yellow, the station duck on navy."""
    a, b = load("svg/navy.svg", shadow="#e0c000"), load("svg/station.svg", shadow="#001640")
    if phone:
        split = f'<polygon points="0,{h*0.48} {w},{h*0.38} {w},{h} 0,{h}" fill="{NAVY}"/>'
        body = place(a, w * 0.68, h * 0.40 - h*0.06, h * 0.12, flip=True) + place(b, w * 0.34, h * 0.68, h * 0.22)
    else:
        split = f'<polygon points="{w*0.58},0 {w},0 {w},{h} {w*0.42},{h}" fill="{NAVY}"/>'
        body = place(a, w * 0.26, h * 0.54, h * 0.52) + place(b, w * 0.76, h * 0.54, h * 0.52, flip=True)
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{YELLOW}"/>{split}{body}')


STYLES = {f.__name__: f for f in (solo, blueprint, popgrid, macro, flock, aurora, exploded, pond, sky, pair_style)}
STYLES["pair"] = STYLES.pop("pair_style")


# ---------- iPhone pair set (ordinary iPhone; "duo" is kept for the iPhone Duo foldable) ----------
# Each pair = (duck A, background A, duck B, background B). A sits on B's colour family and the reverse.
PAIR_COLOURS = {
    "classic": ("navy", YELLOW, "station", NAVY),
    "red-mint": ("red", "#bdf0d8", "mint", "#8a1030"),
    "purple-gold": ("purple", "#ffb000", "gold", "#3d2c6b"),
    "pink-green": ("pink", "#d9f2c4", "green", "#9c1458"),
    "ink-white": ("ink", "#f4f1ea", "white", "#22252b"),
    "mallard-teal": ("mallard", "#f2e6c9", "brown", "#0f4c4c"),
}
ISO = 0.577  # slope of the kit's isometric axes

# Story pairs: (from duck, from background, to duck, to background). Variant ducks keep the yellow plumage,
# so the backgrounds carry the place or the job.
STORY_PAIRS = {
    "dentist-data-engineer": ("dentist", "#cfeee6", "data-engineer", NAVY),
    # Country rule: if one duck holds a flag, the other does too. Norway ducks always hold one.
    # Myanmar flag ducks come with the current and the former flag; both are made.
    "myanmar-norway": ("burmese-flag", "#efe0bf", "norway", "#0b2e4f"),
    "myanmar-oldflag-norway": ("burmese-flag-old", "#efe0bf", "norway", "#0b2e4f"),
    "myanmar-thailand": ("burmese-longyi", "#efe0bf", "thai", "#2d2a4a"),
    "myanmar-thailand-flags": ("burmese-flag", "#efe0bf", "thai-flag", "#2d2a4a"),
    "myanmar-oldflag-thailand-flags": ("burmese-flag-old", "#efe0bf", "thai-flag", "#2d2a4a"),
    "thailand-norway": ("thai-flag", "#2d2a4a", "norway-winter", "#e6edf5"),
    "epidemiologist-data-engineer": ("epidemiologist", "#d8ecf7", "data-engineer", NAVY),
    "phd-student-phd-defended": ("phd-student", "#ece6d8", "phd-defended", "#7a1f2b"),
}


def pal(pair):
    """A pair is a key of PAIR_COLOURS or STORY_PAIRS, or a 4-tuple."""
    if isinstance(pair, tuple):
        return pair
    return PAIR_COLOURS.get(pair) or STORY_PAIRS[pair]



def shade(hexcol, f):
    """Mix a colour toward black (f < 1) for a shadow on that background."""
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def pair_diagonal(w, h, pair):
    """Steep split; two equal ducks face each other across the line."""
    da, ba, db, bb = pal(pair)
    a, b = load(f"svg/{da}.svg", shadow=shade(ba, .85)), load(f"svg/{db}.svg", shadow=shade(bb, .7))
    split = f'<polygon points="0,{h*.80:.0f} {w},{h*.36:.0f} {w},{h} 0,{h}" fill="{bb}"/>'
    body = place(a, w * .66, h * .43, h * .16, flip=True) + place(b, w * .34, h * .76, h * .16)
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{ba}"/>{split}{body}')


def pair_mirror(w, h, pair, line_at=.64, size=.19):
    """Mirror world: duck A stands on the line, duck B hangs upside down below it."""
    da, ba, db, bb = pal(pair)
    line, dh = h * line_at, h * size
    a, b = load(f"svg/{da}.svg", shadow="drop"), load(f"svg/{db}.svg", shadow="drop")
    def stand(duck, rel):
        # Put the feet (bottom of the shadow), not the bbox, on the line: props such as flag poles hang lower.
        g = ground(rel)
        _, (x0, y0, x1, y1) = duck
        k = dh / (y1 - y0)
        return place(duck, w * .5, line - (g - (y0 + y1) / 2) * k, dh)
    top = stand(a, f"svg/{da}.svg")
    low = stand(b, f"svg/{db}.svg")
    low = f'<g transform="translate(0,{2*line:.1f}) scale(1,-1)">{low}</g>'
    # Each duck stays in its own half, so props below the feet (flag poles, props on foot bases) do not cross the line.
    clips = (f'<clipPath id="ct"><rect width="{w}" height="{line:.1f}"/></clipPath>'
             f'<clipPath id="cb"><rect y="{line:.1f}" width="{w}" height="{h-line:.1f}"/></clipPath>')
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{ba}"/>'
                     f'<rect y="{line:.0f}" width="{w}" height="{h-line:.0f}" fill="{bb}"/>'
                     f'<g clip-path="url(#ct)">{top}</g><g clip-path="url(#cb)">{low}</g>', clips)


def pair_iso(w, h, pair):
    """Split along the 30-degree iso axis; both ducks walk the same way, parallel to the line."""
    da, ba, db, bb = pal(pair)
    a, b = load(f"svg/{da}.svg", shadow=shade(ba, .85)), load(f"svg/{db}.svg", shadow=shade(bb, .7))
    y0 = h * .44                     # line height at x = 0; it falls to the right
    split = f'<polygon points="0,{y0:.0f} {w},{y0 + w*ISO:.0f} {w},{h} 0,{h}" fill="{bb}"/>'
    body = place(a, w * .30, h * .40, h * .15) + place(b, w * .66, h * .72, h * .17)
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{ba}"/>{split}{body}')


def pair_stack(w, h, pair):
    """A small duck A rides on the head of a big duck B. The split sits at the big duck's head."""
    da, ba, db, bb = pal(pair)
    big = load(f"svg/{db}.svg", shadow=shade(bb, .7))
    small = load(f"svg/{da}.svg", shadow="drop")
    cx, cy, dh = w * .5, h * .70, h * .26
    to = mapper(big, cx, cy, dh)
    hx, hy = to(288, 69)             # centre of the head's top face (kit coords)
    k_big = dh / (big[1][3] - big[1][1])
    k = k_big * .5
    sx, sy = 247, 462                # ground point between the small duck's feet (kit coords)
    rider = f'<g transform="translate({hx - sx*k:.1f},{hy - sy*k:.1f}) scale({k:.4f})">{small[0]}</g>'
    line = hy + dh * .05
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{ba}"/><rect y="{line:.0f}" width="{w}" height="{h-line:.0f}" fill="{bb}"/>'
                     + place(big, cx, cy, dh) + rider)


def bubble(x, y, label, fs, fill, ink, tail_right):
    """Rounded speech bubble whose tail tip is at (x, y)."""
    bw, bh = fs * (len(label) * .62 + 1.6), fs * 1.9
    bx = x - bw * (.8 if tail_right else .2)
    by = y - bh - fs * .9
    tx = x - fs * (.2 if tail_right else -.2)
    t1, t2 = (tx - fs * .9, tx - fs * .1) if tail_right else (tx + fs * .1, tx + fs * .9)
    return (f'<rect x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh:.0f}" rx="{bh*.5:.0f}" fill="{fill}"/>'
            f'<polygon points="{t1:.0f},{by+bh-2:.0f} {t2:.0f},{by+bh-2:.0f} {x:.0f},{y:.0f}" fill="{fill}"/>'
            + text(bx + bw / 2, by + bh * .68, label, fs, ink, MONO, 700, "middle", 'letter-spacing="2"'))


def pair_talk(w, h, pair):
    """The diagonal layout with a short conversation."""
    da, ba, db, bb = pal(pair)
    base = pair_diagonal(w, h, pair)
    fs = w * .068
    talk = (bubble(w * .52, h * .375, "QUACK?", fs, bb, ba, True)
            + bubble(w * .48, h * .695, "QUACK!", fs, ba, bb, False))
    return base.replace("</svg>", talk + "</svg>")


def pair_floor(w, h, pair):
    """Isometric tile floor: rows of colour A in the back, rows of colour B in the front."""
    da, ba, db, bb = pal(pair)
    a = w / 7                         # half-width of one tile
    b = a * ISO
    o = [f'<rect width="{w}" height="{h}" fill="{ba}"/>']
    cut = h * .56
    for j in range(-2, int(h / b) + 3):
        for i in range(-1, 9):
            cx = i * 2 * a + (j % 2) * a
            cy = j * b
            back = cy < cut
            # In an iso checkerboard every horizontal row of diamonds has one colour.
            col = (ba if j % 2 else shade(ba, .92)) if back else (bb if j % 2 else shade(bb, .82))
            o.append(diamond(cx, cy, a + .6, fill=col))
    o.append(place(load(f"svg/{da}.svg", shadow=shade(ba, .8)), w * .5 - a, cut - b * 3.2, h * .15))
    o.append(place(load(f"svg/{db}.svg", shadow=shade(bb, .6)), w * .5 + a, cut + b * 5.5, h * .17))
    return doc(w, h, "".join(o))


def pair_portal(w, h, pair):
    """A round window of colour A in a field of colour B. Duck A is inside; duck B looks up at it."""
    da, ba, db, bb = pal(pair)
    r, cx, cy = w * .40, w * .5, h * .47
    o = [f'<rect width="{w}" height="{h}" fill="{bb}"/>',
         f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r*1.06:.0f}" fill="none" stroke="{ba}" stroke-width="{w*.006:.1f}" opacity=".5"/>',
         f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="{ba}"/>',
         place(load(f"svg/{da}.svg", shadow=shade(ba, .85)), cx, cy + r * .05, r * 1.15),
         place(load(f"svg/{db}.svg", shadow=shade(bb, .7)), w * .68, h * .78, h * .14, flip=True)]
    return doc(w, h, "".join(o))


def pair_lock(w, h, pair):
    """Lock screen of a pair: duck A on background A."""
    da, ba, _, _ = pal(pair)
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{ba}"/>'
               + place(load(f"svg/{da}.svg", shadow=shade(ba, .85)), w * .5, h * .62, h * .26))


def pair_home(w, h, pair):
    """Home screen of a pair: the colours swap and the duck turns round. Duck sits low, between the icon rows and the dock."""
    _, _, db, bb = pal(pair)
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{bb}"/>'
               + place(load(f"svg/{db}.svg", shadow=shade(bb, .7)), w * .5, h * .62, h * .26, flip=True))


PAIR_LAYOUTS = (pair_diagonal, pair_iso, pair_mirror, pair_stack, pair_talk, pair_floor, pair_portal, pair_lock, pair_home)


def story_set():
    """Journey pairs in the mirror, floor and portal layouts.
    mirror: 'to' stands upright, 'from' is the reflection. floor: 'from' at the back. portal: 'to' in the window."""
    w, h = SIZES["iphone"]
    for key, (fa, fb, ta, tb) in STORY_PAIRS.items():
        for layout, pair in ((pair_mirror, (ta, tb, fa, fb)), (pair_floor, key), (pair_portal, (ta, tb, fa, fb))):
            name = f"story-{layout.__name__.split('_')[1]}-{key}-iphone"
            svg, png = out_paths("iphone", name)
            svg.write_text(layout(w, h, pair))
            subprocess.run(["resvg", str(svg), str(png)], check=True)
            print("ok", png.name)


def pair_set():
    w, h = SIZES["iphone"]
    for layout in PAIR_LAYOUTS:
        for pair in PAIR_COLOURS:
            name = f"{layout.__name__.replace('_', '-')}-{pair}-iphone"
            svg, png = out_paths("iphone", name)
            svg.write_text(layout(w, h, pair))
            subprocess.run(["resvg", str(svg), str(png)], check=True)
            print("ok", png.name)


# ---------- Apple iPhone Duo (foldable) ----------
# Screen sizes come from Apple's own wallpaper files (no spec sheet). The open screen is landscape with a
# vertical crease at the centre; held upright, the crease runs across the middle. Nothing important sits on
# the crease: each design keeps the subject in one half and lets only soft things (ripples, a colour edge,
# a fold line that is part of the drawing) cross it.
DUO_SCREENS = {"closed": (1398, 2034), "open": (2670, 1878), "upright": (1878, 2670)}


def lily_pad(cx, cy, a):
    """A flat iso lily pad: dark side slab plus a lighter top with a notch."""
    b, t = a * ISO, a * .12
    top = (f'M{cx-a:.0f} {cy:.0f}L{cx:.0f} {cy-b:.0f}L{cx+a:.0f} {cy:.0f}L{cx:.0f} {cy+b:.0f}Z')
    notch = f'M{cx:.0f} {cy:.0f}L{cx+a*.55:.0f} {cy+b*.45:.0f}L{cx+a*.2:.0f} {cy+b*.8:.0f}Z'
    return (diamond(cx, cy + t, a, fill="#1f5a3a") + f'<path d="{top}" fill="#3f8f3f"/>'
            + f'<path d="{notch}" fill="#17717a" opacity=".85"/>'
            + diamond(cx - a * .2, cy - b * .1, a * .35, fill="#5aa85a", opacity=".6"))


def closed_from_open(svg):
    """The closed (outer) screen shows the right half of the open wallpaper, scaled to fill.
    Re-frame the open SVG on its right half so the closed file is exactly that crop."""
    ow, oh = DUO_SCREENS["open"]
    cw, ch = DUO_SCREENS["closed"]
    return re.sub(r'<svg xmlns="http://www.w3.org/2000/svg" width="[^"]+" height="[^"]+" viewBox="[^"]+">',
                  f'<svg xmlns="http://www.w3.org/2000/svg" width="{cw}" height="{ch}" viewBox="{ow/2:.0f} 0 {ow/2:.0f} {oh}" '
                  'preserveAspectRatio="xMidYMid slice">', svg, count=1)


# Open-screen rule: the right half must work alone, because it becomes the closed screen.
# Keep the right-half subject below the closed screen's clock (about the top 30 %).

def duo_exploded(screen, w, h):
    """Exploded duck in the right half (so it is also the closed screen); parts legend in the left half."""
    if screen == "open":
        fs = h * .022
        return exploded_sheet(w, h, dict(fs=fs, duck=(w * .75, h * .62, h * .58),
                                         legend=("column", w * .10, h * .24, w * .28)))
    fs = w * .028
    return exploded_sheet(w, h, dict(fs=fs, duck=(w * .5, h * .735, h * .40),
                                     legend=("grid", w * .14, h * .325, w * .40)))


def duo_blueprint(screen, w, h):
    """Iso drawing and title block in the right half (the closed screen); views and parts list in the left half.
    The section line of the drawing sits on the crease, so the fold reads as part of the sheet."""
    if screen == "open":
        unit = h / 45
        m2 = unit * 1.9
        tb_w = w * .40
        return blueprint_sheet(w, h, dict(unit=unit, fs=unit * .78, zones=(8, 4), iso=(w * .75, h * .52, h * .44),
                                          dims="w", balloons=True, fold=("v", w / 2),
                                          views=[(w * (.11 + .135 * i), h * .36, h * .15) for i in range(3)],
                                          title=(w - m2 - unit * 1.2 - tb_w, h - m2 - unit * 1.2, tb_w, "1/1"),
                                          bom=(m2 + unit * 1.2, h - m2 - unit * 1.2, tb_w)))
    unit = h / 56
    m2 = unit * 1.9
    tb_w = w - 2 * m2 - unit * 2
    return blueprint_sheet(w, h, dict(unit=unit, fs=unit * .7, zones=(6, 8), iso=(w * .5, h * .685, h * .28),
                                      dims="w", balloons=True, fold=("h", h / 2),
                                      views=[(w * (.22 + .28 * i), h * .38, h * .09) for i in range(3)],
                                      title=(m2 + unit, h - m2 - unit * .8, tb_w, "1/1")))


def duo_two(screen, w, h):
    """Open: the colour edge sits on the crease; the yellow duck on navy is the right half (closed screen).
    Upright: yellow above the crease, navy below."""
    a, b = load("svg/navy.svg", shadow=shade(YELLOW, .85)), load("svg/station.svg", shadow=shade(NAVY, .7))
    if screen == "open":
        return doc(w, h, f'<rect width="{w}" height="{h}" fill="{YELLOW}"/><rect x="{w/2:.0f}" width="{w/2:.0f}" height="{h}" fill="{NAVY}"/>'
                   + place(a, w * .25, h * .60, h * .48) + place(b, w * .75, h * .60, h * .48, flip=True))
    return doc(w, h, f'<rect width="{w}" height="{h}" fill="{YELLOW}"/><rect y="{h/2:.0f}" width="{w}" height="{h/2:.0f}" fill="{NAVY}"/>'
               + place(a, w * .5, h * .41, h * .16) + place(b, w * .5, h * .73, h * .26, flip=True))


def duo_pond(screen, w, h):
    """Open: the duck swims in the right half (the closed screen); the pond widens to the left with lily pads."""
    if screen == "open":
        pads = lily_pad(w * .30, h * .32, w * .045) + lily_pad(w * .14, h * .60, w * .06) + lily_pad(w * .36, h * .80, w * .035)
        return pond_scene(w, h, w * .74, h * .60, h * .32, extra=pads)
    pads = lily_pad(w * .28, h * .38, w * .07) + lily_pad(w * .74, h * .44, w * .05)
    return pond_scene(w, h, w * .5, h * .72, h * .21, extra=pads)


def duo_mirror(screen, w, h, pair):
    """The crease is the mirror. Open: the new stage stands in the right half (the closed screen) and faces the
    crease; the old stage is its mirror image in the left half. Upright: new stage on top, old stage reflected below."""
    fa, fb, ta, tb = pal(pair)
    if screen == "upright":
        return pair_mirror(w, h, (ta, tb, fa, fb), line_at=.5, size=.17)
    dh, base = h * .50, h * .86          # duck height; ground line for both ducks
    def stand(rel, bg, cx, flip):
        duck = load(rel, shadow=shade(bg, .8 if bg in ("#cfeee6", "#d8ecf7", "#ece6d8", "#efe0bf", "#e6edf5", YELLOW) else .7))
        _, (x0, y0, x1, y1) = duck
        k = dh / (y1 - y0)
        return place(duck, cx, base - (ground(rel) - (y0 + y1) / 2) * k, dh, flip=flip)
    old = stand(f"svg/{fa}.svg", fb, w * .25, False)
    new = stand(f"svg/{ta}.svg", tb, w * .75, True)
    clips = (f'<clipPath id="cl"><rect width="{w/2:.1f}" height="{h}"/></clipPath>'
             f'<clipPath id="cr"><rect x="{w/2:.1f}" width="{w/2:.1f}" height="{h}"/></clipPath>')
    return doc(w, h, f'<rect width="{w/2:.0f}" height="{h}" fill="{fb}"/><rect x="{w/2:.0f}" width="{w/2:.0f}" height="{h}" fill="{tb}"/>'
                     f'<g clip-path="url(#cl)">{old}</g><g clip-path="url(#cr)">{new}</g>', clips)


DUO_MIRROR_PAIRS = ("classic",) + tuple(STORY_PAIRS)


DUO_DESIGNS = (duo_exploded, duo_blueprint, duo_two, duo_pond)


def duo_set():
    """iPhone Duo: each design as open (inner, landscape), closed (outer = right half of open) and upright."""
    base = HERE / "duo"
    (base / "svg").mkdir(parents=True, exist_ok=True)
    (base / "png").mkdir(parents=True, exist_ok=True)
    jobs = [(d.__name__.replace("_", "-"), lambda scr, w, h, d=d: d(scr, w, h)) for d in DUO_DESIGNS]
    jobs += [(f"duo-mirror-{p}", lambda scr, w, h, p=p: duo_mirror(scr, w, h, p)) for p in DUO_MIRROR_PAIRS]
    for stem, make in jobs:
        files = {"open": make("open", *DUO_SCREENS["open"]), "upright": make("upright", *DUO_SCREENS["upright"])}
        files["closed"] = closed_from_open(files["open"])
        for screen, svg_text in files.items():
            svg, png = base / "svg" / f"{stem}-{screen}.svg", base / "png" / f"{stem}-{screen}.png"
            svg.write_text(svg_text)
            subprocess.run(["resvg", str(svg), str(png)], check=True)
            print("ok", png.name)

# ---------- desktop-only set ----------

JOURNEY_WORK = [("dentist", "DENTIST"), ("data-engineer", "DATA ENGINEER"), ("data-janitor", "DATA JANITOR"),
                ("epidemiologist", "EPIDEMIOLOGIST"),
                ("phd-student", "PHD STUDENT")]   # one example route: edit freely
JOURNEY_PLACES = [("burmese-flag", "MYANMAR", "#efe0bf"), ("thai-flag", "THAILAND", "#2d2a4a"), ("norway", "NORWAY", "#0b2e4f")]


def journey(w, h, stops, bg, ink, mute, stone, caption):
    """Ducks walk an isometric stepping-stone path from top left to bottom right (their own facing direction).
    stops = [(duck, label, stone colour or None)]. Feet sit on the centre of each stone."""
    n = len(stops)
    dx = w * .50
    x0, y0 = w * .25, h * (.27 if n > 3 else .31)
    dh = h * (.23 if n > 3 else .25)
    fs = h * .024
    a = dh * .42
    pts = [(x0 + dx * i / (n - 1), y0 + dx * i / (n - 1) * ISO) for i in range(n)]
    o = [f'<rect width="{w}" height="{h}" fill="{bg}"/>']
    # dashed route, then small footprint diamonds between the stones
    o.append(f'<path d="M{pts[0][0]:.0f} {pts[0][1]:.0f}L{pts[-1][0]:.0f} {pts[-1][1]:.0f}" stroke="{mute}" '
             f'stroke-width="{fs*.15:.1f}" stroke-dasharray="{fs*.6:.0f} {fs*.6:.0f}" opacity=".6"/>')
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        for t in (.33, .5, .67):
            o.append(diamond(xa + (xb - xa) * t, ya + (yb - ya) * t, a * .12, fill=mute, opacity=".45"))
    for (x, y), (duck, label, col) in zip(pts, stops):
        col = col or shade(bg, .88)
        o.append(diamond(x, y + a * .12, a, fill=shade(col, .7)) + diamond(x, y, a, fill=col))
        rel = f"svg/{duck}.svg"
        d = load(rel, shadow=shade(col, .75))
        _, (bx0, by0, bx1, by1) = d
        k = dh / (by1 - by0)
        o.append(place(d, x, y - (ground(rel) - (by0 + by1) / 2) * k - a * .05, dh))
        o.append(text(x - a * 1.25, y + a * .75, label, fs, ink, MONO, 600, "end", 'letter-spacing="4"'))
    o.append(text(w * .05, h * .92, caption, fs * .8, mute, MONO, 500, "start", 'letter-spacing="5"'))
    return doc(w, h, "".join(o))


def journey_work(w, h):
    return journey(w, h, [(d, l, None) for d, l in JOURNEY_WORK], PAPER, "#2b2b2b", "#9a9486", None,
                   f"ROUTE · {len(JOURNEY_WORK)} STOPS")


def journey_places(w, h, old_flag=False):
    stops = [((d + "-old" if old_flag and d == "burmese-flag" else d), l, c) for d, l, c in JOURNEY_PLACES]
    return journey(w, h, stops, "#e9eef4", "#22303f", "#8a97a8", None, "MYANMAR · THAILAND · NORWAY")


def drawing(w, h):
    """The desktop blueprint as ink on drafting paper."""
    return blueprint(w, h, False, {"theme": "light"})


def exploded_blueprint(w, h):
    """The exploded duck drawn on blueprint paper: blue tones for the faces, white lines on every edge."""
    T = BP_THEMES["dark"]
    unit = h / 45
    defs, o = bp_paper(w, h, unit, T)
    fs = h * .022
    duck = load("svg/exploded.svg", shadow="drop")
    tones = {}
    def tone(m):
        c = m.group(2)
        r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
        lum = .3 * r + .59 * g + .11 * b
        col = "#5590dc" if lum > 190 else "#3567b8" if lum > 120 else "#21508f"
        return f'{m.group(1)}="{col}"'
    filled = re.sub(r'(fill|stroke)="(#[0-9a-f]{6})"', tone, duck[0])
    lines = recolour_lines(duck[0], T["line"], 1.6)
    cx, cy, dh = w * .38, h * .53, h * .80
    o.append(place((filled, duck[1]), cx, cy, dh) + place((lines, duck[1]), cx, cy, dh))
    pc = parts("svg/exploded.svg")
    to = mapper(duck, cx, cy, dh)
    k = dh / (duck[1][3] - duck[1][1])
    for n, (key, _, ang, Ln) in enumerate(EX_ORDER, 1):
        px, py = to(*pc[key])
        bx, by = px + math.cos(math.radians(ang)) * Ln * k, py + math.sin(math.radians(ang)) * Ln * k
        o.append(balloon(f"{n:02d}", px, py, bx, by, fs * 1.05, T["line"], T["paper"], fs * .8))
    lx, ly, lw = w * .72, h * .2, w * .22
    o.append(text(lx, ly, "FIG. 1", fs * 3.2, T["line"], MONO, 700))
    o.append(text(lx, ly + fs * 1.8, "DUCK, EXPLODED VIEW", fs, T["dim"], MONO, 500, "start", 'letter-spacing="4"'))
    rh = fs * 2.3
    for n, (_, lab, *_r) in enumerate(EX_ORDER):
        y = ly + fs * 4.5 + n * rh
        o.append(f'<path d="M{lx:.0f} {y+rh*.35:.0f}H{lx+lw:.0f}" stroke="{T["grid5"]}" stroke-width="2"/>')
        o.append(text(lx, y, f"{n+1:02d}", fs * 1.1, T["line"], MONO, 700) + text(lx + fs * 3, y, lab, fs * 1.1, T["line"], MONO, 500)
                 + text(lx + lw, y, "×1", fs * .9, T["dim"], MONO, 500, "end"))
    return doc(w, h, "".join(o), defs)


def kit_group(name):
    """Variant names of one kit group, in manifest order."""
    import json
    m = json.loads((KIT / "manifest.json").read_text())["variants"]
    return [k for k, v in m.items() if v["group"] == name]


TILE_CYCLE = ["#00205b", "#cfeee6", "#3d2c6b", "#ff6f61", "#0f4c4c", "#efe0bf", "#7a1f2b", "#9fd8f0", "#2a2a72", "#d9f2c4"]


def grid_shape(n, w, h):
    """Columns and rows for n tiles on a w x h screen: tiles near square, few spare tiles.
    The kit keeps adding ducks, so the grid follows the count."""
    import math
    best = None
    for rows in range(1, n + 1):
        cols = math.ceil(n / rows)
        spare = cols * rows - n
        score = abs(math.log((w / cols) / (h / rows))) + 0.08 * spare
        if best is None or score < best[0]:
            best = (score, cols, rows)
    return best[1], best[2]


def tile_grid(w, h, names, tile_colour, title, sub):
    """Pop-art grid. The first tile holds the title; any spare tiles stay plain ink."""
    cols, rows = grid_shape(len(names) + 1, w, h)
    cw, ch = w / cols, h / rows
    o = [f'<rect width="{w}" height="{h}" fill="{INK}"/>']
    cells = [None] + list(names)
    for i in range(cols * rows):
        r, c = divmod(i, cols)
        x, y = c * cw, r * ch
        if i < len(cells) and cells[i]:
            n = cells[i]
            col = tile_colour(i - 1, n)
            o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw+1:.1f}" height="{ch+1:.1f}" fill="{col}"/>')
            o.append(place(load(f"svg/{n}.svg", shadow="drop"), x + cw / 2, y + ch / 2, min(cw, ch) * .80))
        elif i == 0:
            # Fit both lines inside the tile: mono glyphs are about 0.6 em wide, plus 3 px letter spacing on the sub line.
            room = cw * .76
            fs = min(ch * .11, room / (len(title) * .62))
            fs2 = min(fs * .42, (room - 3 * len(sub)) / (len(sub) * .62))
            o.append(text(x + cw * .12, y + ch * .55, title, fs, "#f2f2f2", MONO, 700))
            o.append(text(x + cw * .12, y + ch * .55 + fs * .6 + fs2 * 1.6, sub, fs2, "#8b8b8b", MONO, 500, "start", 'letter-spacing="3"'))
    return doc(w, h, "".join(o))


def hats(w, h):
    names = kit_group("Work")
    return tile_grid(w, h, names, lambda i, n: TILE_CYCLE[i % len(TILE_CYCLE)], f"{len(names)} HATS", "ONE DUCK, MANY JOBS")


def places(w, h):
    names = kit_group("Places")
    return tile_grid(w, h, names, lambda i, n: TILE_CYCLE[i % len(TILE_CYCLE)], "PLACES", f"{len(names)} DUCKS")


def seasons(w, h):
    # Kit rule: Seasons ducks use non-yellow palettes because they sit on yellow tiles.
    names = kit_group("Seasons")
    return tile_grid(w, h, names, lambda i, n: YELLOW if i % 2 == 0 else "#ffc800", "SEASONS", f"{len(names)} DUCKS")


DESKTOP_STYLES = {"journey-work": journey_work, "journey-places": journey_places,
                  "journey-places-oldflag": lambda w, h: journey_places(w, h, old_flag=True),
                  "drawing": drawing, "exploded-blueprint": exploded_blueprint,
                  "hats": hats, "places": places, "seasons": seasons}


FOLDERS = {"iphone": "phone", "desktop": "desktop", "mac": "mac"}


def out_paths(dev, name, preview=False):
    """phone/ and desktop/ each hold svg/ and png/. Drafts (preview=True) go to preview/ (gitignored),
    so the duck-picker watcher on desktop/png/ never sees them."""
    base = HERE / ("preview" if preview else FOLDERS[dev])
    (base / "svg").mkdir(parents=True, exist_ok=True)
    (base / "png").mkdir(parents=True, exist_ok=True)
    return base / "svg" / f"{name}.svg", base / "png" / f"{name}.png"


def main(names):
    import mac_classic                    # Mac OS X homages; imported here because it imports make
    import weather
    DESKTOP_STYLES.update(mac_classic.STYLES)
    DESKTOP_STYLES.update(weather.STYLES)
    preview = "--preview" in names
    names = [n for n in names if n != "--preview"]
    if preview:                           # drafts: desktop-only styles named on the command line, nothing else
        for name in names:
            for dev in ("desktop", "mac"):
                w, h = SIZES[dev]
                svg, png = out_paths(dev, f"{name}-{dev}", preview=True)
                svg.write_text(DESKTOP_STYLES[name](w, h))
                subprocess.run(["resvg", str(svg), str(png)], check=True)
                print("preview", png.name)
        return
    if not names or "pair-set" in names:
        pair_set()
    if not names or "story-set" in names:
        story_set()
    if not names or "duo-set" in names:
        duo_set()
    for name in [n for n in names if n in DESKTOP_STYLES] or (DESKTOP_STYLES if not names else []):
        for dev in ("desktop", "mac"):
            w, h = SIZES[dev]
            svg, png = out_paths(dev, f"{name}-{dev}")
            svg.write_text(DESKTOP_STYLES[name](w, h))
            subprocess.run(["resvg", str(svg), str(png)], check=True)
            print("ok", png.name)
    for name in [n for n in names if n not in ("pair-set", "story-set", "duo-set") and n not in DESKTOP_STYLES] or (STYLES if not names else []):
        for dev, (w, h) in SIZES.items():
            svg, png = out_paths(dev, f"{name}-{dev}")
            svg.write_text(STYLES[name](w, h, dev == "iphone"))
            subprocess.run(["resvg", str(svg), str(png)], check=True)
            print("ok", png.name)


IMAGE_DIRS = ("phone", "desktop", "mac", "duo")   # tracked art; preview/ and ops/ stay out of the stamp


def write_stamp():
    """wallpapers/stamp.json (format stamp/1, ../tools/STAMP.md): one item per tracked image (the device
    folders + the contact sheets), input duck-mascot = the kit stamp the images were built from."""
    sys.path.insert(0, str(HERE.parent / "tools"))
    import stamp
    files = [f for d in IMAGE_DIRS for f in (HERE / d).rglob("*") if f.is_file()] + list(HERE.glob("sheet-*.png"))
    items = {f.relative_to(HERE).as_posix(): stamp.item_hash(f.read_bytes()) for f in files}
    st = stamp.write_stamp(HERE / "stamp.json", "duck-screens-wallpapers", items,
                           {"duck-mascot": find_kit() / "out" / "stamp.json"})
    print(f"stamp {st['hash']} ({st['count']} files, kit {st['inputs']['duck-mascot']['hash']})")
    return st


if __name__ == "__main__":
    main(sys.argv[1:])
    if "--preview" not in sys.argv:
        write_stamp()
