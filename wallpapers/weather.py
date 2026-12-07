"""Weather wallpapers (desktop + mac sizes): the weather grid and one scene per weather duck.

The scenes are only to look at; they do not follow the real weather.
Spec: notes/2026-12-06-weather-wallpapers-design.md. make.py merges STYLES into DESKTOP_STYLES.
"""
import math
import random
import re

from make import KIT, MONO, doc, ground, load, place, text, tile_grid

WEATHER = ["rain", "snow", "hot", "heat", "cold", "storm", "haze", "fog", "sleet", "windy", "icy"]
TILE = {"rain": "#3f6e9a", "snow": "#0b1a3a", "hot": "#4aa8e0", "heat": "#9b1c1c", "cold": "#cfe6f5",
        "storm": "#2b3140", "haze": "#8a8072", "fog": "#c9ced3", "sleet": "#6f7b86", "windy": "#9fd8f0",
        "icy": "#a9d6ea"}
# Grid order: picked by a seeded search so that no two touching tiles (title tile included) have close colours.
# The table order put windy beside icy (colour distance 3.9 CIELAB) and they read as one blob; the worst pair is now 41.
GRID_ORDER = ["fog", "rain", "windy", "hot", "storm", "icy", "heat", "haze", "cold", "snow", "sleet"]
FACE_GROUPS = ("head", "beak", "eye_l", "eye_r")
GROUND_Y = .78      # ground line, share of the height
DUCK_X, DUCK_H = .66, .30


def check_kit(names):
    """Stop with a clear message when a weather duck is missing from the kit (for example after a rename)."""
    gone = [n for n in names if not (KIT / "svg" / f"{n}.svg").exists()]
    if gone:
        raise SystemExit(f"weather ducks missing from the kit: {', '.join(gone)}")


def weather_grid(w, h, names=None):
    names = names or GRID_ORDER
    check_kit(names)
    return tile_grid(w, h, names, lambda i, n: TILE[n], "WEATHER", f"{len(names)} DUCKS")


# ---------- geometry ----------

def _nums(s):
    return [float(x) for x in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", s)]


def group_box(rel, ids):
    """Bounding box of the named groups of a kit SVG, in kit coordinates."""
    s = (KIT / rel).read_text()
    n = []
    for gid, blob in re.findall(r'<g id="([^"]+)">(.*?)</g>', s):
        if gid in ids:
            for p in re.findall(r'(?:points|d)="([^"]+)"', blob):
                n += _nums(p)
    xs, ys = n[0::2], n[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def _frame(w, h, name):
    """(duck, cx, cy, dh): the duck stands on the ground line at the right third."""
    rel = f"svg/{name}.svg"
    duck = load(rel, shadow="#00000030")
    _, (x0, y0, x1, y1) = duck
    dh = h * DUCK_H
    k = dh / (y1 - y0)
    cx = w * DUCK_X
    cy = h * GROUND_Y - (ground(rel) - (y0 + y1) / 2) * k
    return duck, cx, cy, dh


def _to_canvas(w, h, name, box):
    duck, cx, cy, dh = _frame(w, h, name)
    _, (x0, y0, x1, y1) = duck
    k = dh / (y1 - y0)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    bx0, by0, bx1, by1 = box
    return cx + (bx0 - mx) * k, cy + (by0 - my) * k, cx + (bx1 - mx) * k, cy + (by1 - my) * k


def duck_box(w, h, name):
    return _to_canvas(w, h, name, load(f"svg/{name}.svg")[1])


def face_box(w, h, name, pad=.04):
    """Head, beak and eyes on the canvas, plus a margin of pad x the screen height."""
    x0, y0, x1, y1 = _to_canvas(w, h, name, group_box(f"svg/{name}.svg", FACE_GROUPS))
    p = h * pad
    return x0 - p, y0 - p, x1 + p, y1 + p


def element_box(el):
    """Rough box of one SVG element string (points, d, x/y/width/height, cx/cy/r(x/y), x1..y2)."""
    a = dict(re.findall(r'\b([a-z0-9-]+)="([^"]*)"', el))
    xs, ys = [], []
    for key in ("points", "d"):
        if key in a:
            n = _nums(a[key])
            xs += n[0::2]
            ys += n[1::2]
    if "cx" in a:
        rx = float(a.get("rx", a.get("r", 0)))
        ry = float(a.get("ry", a.get("r", 0)))
        xs += [float(a["cx"]) - rx, float(a["cx"]) + rx]
        ys += [float(a["cy"]) - ry, float(a["cy"]) + ry]
    if "x1" in a:
        xs += [float(a["x1"]), float(a["x2"])]
        ys += [float(a["y1"]), float(a["y2"])]
    if "width" in a and "x" in a:
        xs += [float(a["x"]), float(a["x"]) + float(a["width"])]
        ys += [float(a["y"]), float(a["y"]) + float(a["height"])]
    sw = float(a.get("stroke-width", 0)) / 2
    return min(xs) - sw, min(ys) - sw, max(xs) + sw, max(ys) + sw


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ---------- drawing helpers ----------

def sky(stops):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">{s}</linearGradient>'


BLUR = ('<filter id="b" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="{0}"/></filter>'
        '<filter id="b2" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="{1}"/></filter>')


def ridge(w, h, base, amp, col, rnd, steps=9, op=1):
    """Far low-poly hills: a jagged line above y = base, filled down to the ground line."""
    pts = [(0, base)]
    for i in range(1, steps):
        pts.append((w * i / steps + rnd.uniform(-w * .03, w * .03), base - rnd.uniform(.2, 1) * amp))
    pts.append((w, base))
    gy = h * GROUND_Y + h * .03   # below the lowest dip of the ground band, so no sky shows
    s = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    return f'<polygon points="{s} {w},{gy:.0f} 0,{gy:.0f}" fill="{col}" opacity="{op}"/>'


def ground_band(w, h, top, front, wave=.012):
    gy = h * GROUND_Y
    return (f'<path d="M0 {gy + h*wave:.0f} Q{w*.25:.0f} {gy - h*wave:.0f} {w*.5:.0f} {gy:.0f} '
            f'T{w} {gy - h*wave*.5:.0f} V{h} H0Z" fill="{top}"/>'
            f'<rect x="0" y="{h*.90:.0f}" width="{w}" height="{h*.10+1:.0f}" fill="{front}" opacity=".35"/>')


def streaks(w, h, rnd, n, y0, y1, ln, ang, col, sw, op):
    """Straight streaks (rain, sleet), ang in degrees from vertical."""
    dx, dy = math.sin(math.radians(ang)) * ln, math.cos(math.radians(ang)) * ln
    o = []
    for _ in range(n):
        x, y = rnd.uniform(-w * .05, w * 1.05), rnd.uniform(y0, y1)
        o.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x+dx:.0f}" y2="{y+dy:.0f}" stroke="{col}" '
                 f'stroke-width="{sw:.1f}" stroke-linecap="round" opacity="{rnd.uniform(op*.5, op):.2f}"/>')
    return o


def flake(x, y, r, col, sw, op=1):
    """The kit's snowflake cross: one + and one smaller x."""
    s = r * .6
    d = (f"M{x-r:.0f} {y:.0f}H{x+r:.0f}M{x:.0f} {y-r:.0f}V{y+r:.0f}"
         f"M{x-s:.0f} {y-s:.0f}L{x+s:.0f} {y+s:.0f}M{x-s:.0f} {y+s:.0f}L{x+s:.0f} {y-s:.0f}")
    return f'<path d="{d}" stroke="{col}" stroke-width="{sw:.1f}" stroke-linecap="round" fill="none" opacity="{op:.2f}"/>'


def crystal(x, y, r, col, sw, rot=0):
    """Six-armed frost crystal with side twigs."""
    d = []
    for i in range(6):
        a = math.radians(rot + i * 60)
        ex, ey = x + math.cos(a) * r, y + math.sin(a) * r
        d.append(f"M{x:.0f} {y:.0f}L{ex:.0f} {ey:.0f}")
        for t, tl in ((.45, .28), (.7, .2)):
            px, py = x + math.cos(a) * r * t, y + math.sin(a) * r * t
            for s in (-1, 1):
                b = a + s * math.radians(45)
                d.append(f"M{px:.0f} {py:.0f}L{px + math.cos(b)*r*tl:.0f} {py + math.sin(b)*r*tl:.0f}")
    return f'<path d="{"".join(d)}" stroke="{col}" stroke-width="{sw:.1f}" stroke-linecap="round" fill="none"/>'


def iso_ring(cx, cy, a, col, sw, op):
    return (f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{a:.0f}" ry="{a*.577:.0f}" fill="none" stroke="{col}" '
            f'stroke-width="{sw:.1f}" opacity="{op:.2f}"/>')


def sun(cx, cy, r, col, rays=0, ray_col=None, op=1):
    o = []
    for i in range(rays):
        a = math.radians(i * 360 / rays)
        a1, a2 = a - math.radians(4), a + math.radians(4)
        p = [(cx + math.cos(a1) * r * 1.2, cy + math.sin(a1) * r * 1.2), (cx + math.cos(a) * r * 1.65, cy + math.sin(a) * r * 1.65),
             (cx + math.cos(a2) * r * 1.2, cy + math.sin(a2) * r * 1.2)]
        o.append(f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in p)}" fill="{ray_col or col}" opacity="{op:.2f}"/>')
    o.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="{col}" opacity="{op:.2f}"/>')
    return o


def wave_line(x, y, ln, amp, n, col, sw, op, vertical=False):
    """Zig-zag line (heat, wind)."""
    pts = []
    for i in range(n * 2 + 1):
        t = ln * i / (n * 2)
        off = amp * (1 if i % 2 else -1) if 0 < i < n * 2 else 0
        pts.append((x + off, y - t) if vertical else (x + t, y + off))
    s = " ".join(f"{px:.0f},{py:.0f}" for px, py in pts)
    return (f'<polyline points="{s}" fill="none" stroke="{col}" stroke-width="{sw:.1f}" stroke-linejoin="round" '
            f'stroke-linecap="round" opacity="{op:.2f}"/>')


def cloud(cx, cy, r, col, op=1, filt=""):
    o = []
    for dx, dy, k in ((-1.1, .15, .7), (-.45, -.25, .95), (.35, -.35, 1.05), (1.1, .05, .75), (0, .25, .9)):
        o.append(f'<ellipse cx="{cx + dx*r:.0f}" cy="{cy + dy*r:.0f}" rx="{r*k:.0f}" ry="{r*k*.62:.0f}" fill="{col}" '
                 f'opacity="{op:.2f}" {filt}/>')
    return o


def bolt(x, y, s, col):
    p = [(0, 0), (.42, 0), (.22, .42), (.5, .42), (-.05, 1.15), (.1, .58), (-.18, .58)]
    return f'<polygon points="{" ".join(f"{x + px*s:.0f},{y + py*s:.0f}" for px, py in p)}" fill="{col}"/>'


# ---------- scenes ----------
# Each scene: dict with sky stops, ground colours, and back/front effect functions (w, h, rnd, ctx) -> [svg].
# ctx holds the duck's feet point and box. Front elements that touch the face box are dropped by scene().

def rain_back(w, h, rnd, c):
    o = ridge(w, h, h * .66, h * .08, "#4d6f8f", rnd), ridge(w, h, h * .72, h * .05, "#3f5f7d", rnd)
    return list(o) + streaks(w, h, rnd, 520, -h * .1, h * .8, h * .06, 12, "#dbe8f5", h * .0022, .5)


def rain_ground(w, h, rnd, c):
    fx, fy = c["feet"]
    o = []
    for px, py, a in ((fx - w * .05, fy + h * .05, w * .085), (w * .22, h * .86, w * .07), (w * .45, h * .93, w * .05),
                      (w * .88, h * .9, w * .045)):
        o.append(f'<ellipse cx="{px:.0f}" cy="{py:.0f}" rx="{a:.0f}" ry="{a*.3:.0f}" fill="#5f88b0" opacity=".85"/>')
        for k in (.35, .65, .95):
            o.append(f'<ellipse cx="{px:.0f}" cy="{py:.0f}" rx="{a*k:.0f}" ry="{a*k*.3:.0f}" fill="none" '
                     f'stroke="#cfe2f3" stroke-width="{h*.0025:.1f}" opacity="{1.1-k:.2f}"/>')
    return o


def rain_front(w, h, rnd, c):
    return streaks(w, h, rnd, 160, -h * .1, h * .95, h * .11, 12, "#eef5fc", h * .0035, .7)


def snow_back(w, h, rnd, c):
    o = [f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, h*.6):.0f}" r="{rnd.choice([1.5, 2, 3])}" fill="#fff" '
         f'opacity="{rnd.uniform(.2, .6):.2f}"/>' for _ in range(160)]
    o += [ridge(w, h, h * .70, h * .10, "#1c3560", rnd), ridge(w, h, h * .75, h * .05, "#2a4a7a", rnd)]
    for _ in range(320):
        r = rnd.uniform(h * .003, h * .007)
        o.append(flake(rnd.uniform(0, w), rnd.uniform(0, h * .85), r, "#e8f1ff", r * .25, rnd.uniform(.35, .8)))
    return o


def snow_ground(w, h, rnd, c):
    gy = h * GROUND_Y
    return [f'<path d="M0 {gy - h*.02:.0f} Q{w*.18:.0f} {gy - h*.06:.0f} {w*.36:.0f} {gy - h*.01:.0f} T{w*.8:.0f} {gy + h*.01:.0f} '
            f'T{w} {gy - h*.03:.0f} V{h} H0Z" fill="#ffffff"/>',
            f'<path d="M0 {h*.9:.0f} Q{w*.3:.0f} {h*.85:.0f} {w*.6:.0f} {h*.9:.0f} T{w} {h*.88:.0f} V{h} H0Z" fill="#cfdcef"/>']


def snow_front(w, h, rnd, c):
    o = []
    for _ in range(60):
        r = rnd.uniform(h * .009, h * .016)
        o.append(flake(rnd.uniform(0, w), rnd.uniform(0, h * .95), r, "#ffffff", r * .22, rnd.uniform(.6, .95)))
    return o


def flat_sun(cx, cy, r, core, halo, rings=3):
    """Flat sun in the kit's style: a disc inside stepped halo rings (no rays, no blur)."""
    o = [f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r * (1 + .32 * k):.0f}" fill="{halo}" opacity="{.16 + .1 * (rings - k):.2f}"/>'
         for k in range(rings, 0, -1)]
    return o + [f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="{core}"/>']


def dunes(w, h, rnd, base, amp, light, dark, n=6):
    """Low-poly dunes: a long lit slope up to the crest, then a short steep shade slope (the slip face)."""
    o = []
    gy = h * GROUND_Y + h * .03   # below the lowest dip of the ground band, so no sky shows
    for i in range(n):
        wd = w * rnd.uniform(.26, .36)
        x0 = w * i / (n - 1) - wd * .6 + rnd.uniform(-w * .03, w * .03)
        cx, cy = x0 + wd * .72, base - amp * rnd.uniform(.45, 1)
        o.append(f'<polygon points="{x0:.0f},{gy:.0f} {cx:.0f},{cy:.0f} {x0 + wd:.0f},{gy:.0f}" fill="{light}"/>')
        o.append(f'<polygon points="{cx:.0f},{cy:.0f} {x0 + wd:.0f},{gy:.0f} {cx + wd*.04:.0f},{gy:.0f}" fill="{dark}"/>')
    return o


def shimmer(x, y, ln, amp, col, sw, op):
    """Rising heat shimmer: a vertical zig-zag in a gradient that fades to the top (gradient id hw)."""
    return wave_line(x, y, ln, amp, 4, "url(#hw)", sw, op, vertical=True)


def hot_back(w, h, rnd, c):
    o = flat_sun(w * .22, h * .26, h * .09, "#ffe14d", "#ffffff")
    o += cloud(w * .48, h * .15, h * .03, "#ffffff", .85) + cloud(w * .88, h * .3, h * .024, "#ffffff", .75)
    o += dunes(w, h, rnd, h * .76, h * .07, "#f3d08b", "#d9a656")
    return o


def hot_front(w, h, rnd, c):
    o = []
    for _ in range(8):
        x, y = rnd.uniform(0, w), rnd.uniform(h * .84, h * .97)
        o.append(shimmer(x, y, h * .05, h * .005, "#fff7d6", h * .003, .7))
    return o


def heat_back(w, h, rnd, c):
    o = flat_sun(w * .18, h * .64, h * .12, "#ff7a2e", "#ff9a4d", 2)
    o += [ridge(w, h, h * .70, h * .07, "#5a1530", rnd), ridge(w, h, h * .75, h * .04, "#6e1a1a", rnd)]
    # heat rises in a few columns off the hot ground: three zig-zags side by side, fading to the top
    for cx in (.08, .3, .44, .86, .97):
        base = h * rnd.uniform(.66, .72)
        ln = h * rnd.uniform(.22, .32)
        for k in (-1, 0, 1):
            o.append(shimmer(w * cx + k * h * .022, base, ln * (1 - .15 * abs(k)), h * .008, "#ff9a4d", h * .004, .75))
    return o


def heat_ground(w, h, rnd, c):
    fx, fy = c["feet"]
    return [f'<ellipse cx="{fx - w*.045:.0f}" cy="{fy + h*.035:.0f}" rx="{w*.06:.0f}" ry="{h*.02:.0f}" fill="#ff5fa2" opacity=".9"/>',
            f'<ellipse cx="{fx - w*.09:.0f}" cy="{fy + h*.05:.0f}" rx="{w*.02:.0f}" ry="{h*.007:.0f}" fill="#ff5fa2" opacity=".9"/>',
            f'<ellipse cx="{fx - w*.05:.0f}" cy="{fy + h*.03:.0f}" rx="{w*.025:.0f}" ry="{h*.006:.0f}" fill="#ffb3d3" opacity=".8"/>']


def cold_back(w, h, rnd, c):
    """Cold, still morning: low pink-white sun, far hills, a frozen lake that mirrors them, bare birches."""
    o = flat_sun(w * .28, h * .5, h * .05, "#fff6ec", "#ffe3d6", 2)
    o += [ridge(w, h, h * .70, h * .10, "#c7cde3", rnd), ridge(w, h, h * .74, h * .05, "#b3bbd8", rnd)]
    return o


def cold_ground(w, h, rnd, c):
    gy = h * GROUND_Y
    lake = f'<ellipse cx="{w*.3:.0f}" cy="{gy + h*.08:.0f}" rx="{w*.26:.0f}" ry="{h*.06:.0f}" fill="#dfe6f4"/>'
    o = [lake, f'<ellipse cx="{w*.3:.0f}" cy="{gy + h*.08:.0f}" rx="{w*.26:.0f}" ry="{h*.06:.0f}" fill="none" stroke="#ffffff" stroke-width="{h*.004:.1f}"/>']
    for k in range(3):   # flat shine on the lake ice
        x = w * (.18 + k * .09)
        o.append(f'<line x1="{x:.0f}" y1="{gy + h*.1:.0f}" x2="{x + w*.04:.0f}" y2="{gy + h*.077:.0f}" stroke="#ffffff" '
                 f'stroke-width="{h*.004:.1f}" stroke-linecap="round" opacity=".9"/>')
    for x in (.05, .09, .52, .56, .93):   # bare birches: thin trunks, a few bare twigs
        bx, top = w * x, gy - h * rnd.uniform(.25, .38)
        d = [f"M{bx:.0f} {gy:.0f}V{top:.0f}"]
        for t in (.3, .5, .7):
            y = gy - (gy - top) * t
            s = 1 if rnd.random() < .5 else -1
            d.append(f"M{bx:.0f} {y:.0f}l{s*h*.03:.0f} {-h*.03:.0f}")
        o.append(f'<path d="{"".join(d)}" stroke="#eef0f6" stroke-width="{h*.006:.1f}" stroke-linecap="round" fill="none"/>')
        for t in (.2, .45, .62, .8):
            y = gy - (gy - top) * t
            o.append(f'<rect x="{bx - h*.003:.0f}" y="{y:.0f}" width="{h*.006:.1f}" height="{h*.006:.1f}" fill="#4b4f5c"/>')
    return o


def cold_front(w, h, rnd, c):
    o = []
    for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):
        for _ in range(9):
            r = rnd.uniform(h * .035, h * .08)
            x = cx + (1 if cx == 0 else -1) * rnd.uniform(0, w * .12)
            y = cy + (1 if cy == 0 else -1) * rnd.uniform(0, h * .2)
            o.append(crystal(x, y, r, "#ffffff", h * .003, rnd.uniform(0, 60)))
    return o


def storm_back(w, h, rnd, c):
    o = []
    for x, y, k in ((.08, .46, .16), (.34, .5, .12), (.93, .44, .14)):   # far bolts that strike the hills
        o.append(bolt(w * x, h * y, h * k, "#ffe14d").replace("/>", ' opacity=".85"/>'))
        o.append(f'<circle cx="{w*x:.0f}" cy="{h*(y+.03):.0f}" r="{h*.09:.0f}" fill="#ffe9a0" opacity=".12" filter="url(#b)"/>')
    for _ in range(22):   # low cloud bank across the top
        o += cloud(rnd.uniform(-w * .05, w * 1.05), rnd.uniform(h * .02, h * .3), h * rnd.uniform(.07, .12),
                   rnd.choice(["#141824", "#323a4d", "#232938"]), .95, 'filter="url(#b2)"')
    o += [ridge(w, h, h * .71, h * .06, "#1c2130", rnd)]
    o += streaks(w, h, rnd, 700, h * .05, h * .8, h * .08, 18, "#9aa7bf", h * .0022, .55)
    return o


def storm_front(w, h, rnd, c):
    return streaks(w, h, rnd, 220, 0, h * .95, h * .13, 18, "#c3cde0", h * .0035, .65)


def haze_back(w, h, rnd, c):
    o = sun(w * .3, h * .3, h * .07, "#f0c98a", 0, op=.55)
    for k, (y, col, op) in enumerate([(.2, "#a39684", .5), (.38, "#9a8d7a", .55), (.55, "#8f826e", .6)]):
        o.append(f'<rect x="{-w*.1:.0f}" y="{h*y:.0f}" width="{w*1.2:.0f}" height="{h*.09:.0f}" fill="{col}" opacity="{op}" filter="url(#b)"/>')
    for i in range(14):   # far city blocks in smog
        x = w * i / 14 + rnd.uniform(0, w * .02)
        bh = h * rnd.uniform(.08, .2)
        o.append(f'<rect x="{x:.0f}" y="{h*.74 - bh:.0f}" width="{w*rnd.uniform(.03,.06):.0f}" height="{bh+h*.05:.0f}" fill="#6f6558" opacity=".55"/>')
    return o


def haze_front(w, h, rnd, c):
    return [f'<rect x="{-w*.1:.0f}" y="{h*.82:.0f}" width="{w*1.2:.0f}" height="{h*.08:.0f}" fill="#b2a58f" opacity=".55" filter="url(#b)"/>']


def fog_back(w, h, rnd, c):
    o = []
    for i in range(16):    # fir trees fading into the fog
        x, s = rnd.uniform(0, w), h * rnd.uniform(.1, .22)
        b = h * GROUND_Y - h * .02
        o.append(f'<polygon points="{x:.0f},{b - s:.0f} {x + s*.28:.0f},{b:.0f} {x - s*.28:.0f},{b:.0f}" fill="#a7afb7" opacity="{rnd.uniform(.35, .7):.2f}"/>')
    for y in (.3, .48, .62, .72):
        o.append(f'<rect x="{-w*.1:.0f}" y="{h*y:.0f}" width="{w*1.2:.0f}" height="{h*.07:.0f}" fill="#eef1f3" opacity=".7" filter="url(#b)"/>')
    return o


def fog_front(w, h, rnd, c):
    return [f'<rect x="{-w*.1:.0f}" y="{h*y:.0f}" width="{w*1.2:.0f}" height="{h*.05:.0f}" fill="#f4f6f7" opacity="{op}" filter="url(#b)"/>'
            for y, op in ((.79, .75), (.9, .6), (.14, .4))]


def sleet_back(w, h, rnd, c):
    o = [ridge(w, h, h * .70, h * .07, "#5d6973", rnd)]
    o += streaks(w, h, rnd, 300, 0, h * .8, h * .035, 10, "#dfe7ee", h * .0025, .55)
    for _ in range(160):
        r = rnd.uniform(h * .003, h * .006)
        o.append(flake(rnd.uniform(0, w), rnd.uniform(0, h * .8), r, "#f2f6fa", r * .25, rnd.uniform(.4, .8)))
    return o


def sleet_ground(w, h, rnd, c):
    o = []
    for _ in range(30):
        x, y = rnd.uniform(0, w), rnd.uniform(h * .8, h * .98)
        a = w * rnd.uniform(.015, .04)
        o.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{a:.0f}" ry="{a*.3:.0f}" fill="{rnd.choice(["#d9e0e6", "#9aa6b0", "#bcc6ce"])}" opacity=".9"/>')
    return o


def sleet_front(w, h, rnd, c):
    o = streaks(w, h, rnd, 80, 0, h * .95, h * .06, 10, "#eef3f7", h * .004, .7)
    for _ in range(30):
        r = rnd.uniform(h * .008, h * .013)
        o.append(flake(rnd.uniform(0, w), rnd.uniform(0, h * .95), r, "#ffffff", r * .22, .85))
    return o


def windy_back(w, h, rnd, c):
    o = cloud(w * .2, h * .18, h * .04, "#ffffff", .85) + cloud(w * .55, h * .12, h * .03, "#ffffff", .75)
    o += [ridge(w, h, h * .72, h * .05, "#6aa95a", rnd)]
    for _ in range(18):
        x, y = rnd.uniform(-w * .1, w), rnd.uniform(h * .1, h * .7)
        ln = w * rnd.uniform(.12, .3)
        o.append(f'<path d="M{x:.0f} {y:.0f}q{ln*.5:.0f} {-h*.03:.0f} {ln:.0f} 0t{ln*.3:.0f} {-h*.04:.0f}" fill="none" stroke="#ffffff" '
                 f'stroke-width="{h*.004:.1f}" stroke-linecap="round" opacity="{rnd.uniform(.4, .8):.2f}"/>')
    return o


def leaf(x, y, s, col, rot):
    return (f'<path d="M{-s:.1f} 0Q0 {-s*.6:.1f} {s:.1f} 0Q0 {s*.6:.1f} {-s:.1f} 0Z" fill="{col}" '
            f'transform="translate({x:.0f},{y:.0f}) rotate({rot:.0f})"/>').replace('d="', f'data-box="{x-s:.0f} {y-s:.0f} {x+s:.0f} {y+s:.0f}" d="', 1)


def windy_front(w, h, rnd, c):
    o = []
    for _ in range(34):
        o.append(leaf(rnd.uniform(0, w), rnd.uniform(h * .05, h * .95), h * rnd.uniform(.014, .026),
                      rnd.choice(["#e8892b", "#d24b2a", "#f2c230", "#7fb04a"]), rnd.uniform(0, 360)))
    for _ in range(6):
        x, y = rnd.uniform(-w * .1, w), rnd.uniform(h * .82, h * .97)
        ln = w * rnd.uniform(.15, .3)
        o.append(f'<path d="M{x:.0f} {y:.0f}q{ln*.5:.0f} {-h*.02:.0f} {ln:.0f} 0" fill="none" stroke="#ffffff" '
                 f'stroke-width="{h*.005:.1f}" stroke-linecap="round" opacity=".7"/>')
    return o


def iceberg(x, base, wd, ht, light, dark, top):
    """Faceted ice block: a lit left face, a shade right face, a pale top."""
    px = x + wd * .45
    return [f'<polygon points="{x:.0f},{base:.0f} {x + wd*.1:.0f},{base - ht*.75:.0f} {px:.0f},{base - ht:.0f} {px:.0f},{base:.0f}" fill="{light}"/>',
            f'<polygon points="{px:.0f},{base - ht:.0f} {x + wd*.9:.0f},{base - ht*.7:.0f} {x + wd:.0f},{base:.0f} {px:.0f},{base:.0f}" fill="{dark}"/>',
            f'<polygon points="{x + wd*.1:.0f},{base - ht*.75:.0f} {px:.0f},{base - ht:.0f} {x + wd*.9:.0f},{base - ht*.7:.0f} {px:.0f},{base - ht*.82:.0f}" fill="{top}"/>']


def icy_back(w, h, rnd, c):
    """Glacier: faceted ice blocks on the horizon under a clear deep-blue sky."""
    o = []
    gy = h * GROUND_Y + h * .03   # below the lowest dip of the ground band, so no sky shows
    for x, wd, ht in ((-.02, .2, .2), (.16, .14, .13), (.38, .22, .24), (.78, .18, .17), (.9, .16, .22)):
        o += iceberg(w * x, gy, w * wd, h * ht, "#e9f6fc", "#9ccde4", "#ffffff")
    return o


def icy_ground(w, h, rnd, c):
    """Frozen ground: a few star cracks (branching from one point) and pairs of shine lines on the iso axis."""
    o = []
    for x, y in ((w * .18, h * .88), (w * .42, h * .95), (w * .86, h * .9)):
        for i in range(5):
            a = math.radians(rnd.uniform(0, 360))
            px, py, pts = x, y, [(x, y)]
            for _ in range(3):
                a += rnd.uniform(-.5, .5)
                step = w * rnd.uniform(.015, .03)
                px, py = px + math.cos(a) * step, py + math.sin(a) * step * .5
                pts.append((px, py))
            o.append(f'<polyline points="{" ".join(f"{u:.0f},{v:.0f}" for u, v in pts)}" fill="none" stroke="#7fb3cf" '
                     f'stroke-width="{h*.0028:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')
    for _ in range(9):
        x, y = rnd.uniform(w * .02, w * .95), rnd.uniform(h * .83, h * .97)
        ln = w * rnd.uniform(.03, .05)
        for k, f in ((0, 1), (1, .6)):
            dx, dy = k * h * .012, k * h * .012
            o.append(f'<line x1="{x + dx:.0f}" y1="{y + dy:.0f}" x2="{x + dx + ln*f:.0f}" y2="{y + dy - ln*f*.577:.0f}" '
                     f'stroke="#ffffff" stroke-width="{h*.005:.1f}" stroke-linecap="round" opacity=".85"/>')
    return o


SCENES = {
    "rain": dict(sky=[(0, "#4d6a88"), (1, "#8fa8c0")], ground=("#2f4f6b", "#203a52"), back=rain_back, low=rain_ground, front=rain_front),
    "snow": dict(sky=[(0, "#02040f"), (.6, "#0b1a3a"), (1, "#16325c")], ground=("#dfe8f5", "#b8c6dc"), back=snow_back,
                 low=snow_ground, front=snow_front),
    "hot": dict(sky=[(0, "#2f8fd6"), (1, "#bfe6ff")], ground=("#f1d18a", "#d9a94f"), back=hot_back, front=hot_front,
                hw=("#fff7d6", "#fff7d6")),
    "heat": dict(sky=[(0, "#2a1240"), (.55, "#6b1a3e"), (1, "#c2361f")], ground=("#4a1010", "#2e0808"), back=heat_back,
                 low=heat_ground, hw=("#ff9a4d", "#ff7a2e")),
    "cold": dict(sky=[(0, "#b9c4e0"), (.7, "#e9e4ef"), (1, "#f8e6df")], ground=("#f3f4f9", "#d4d8e8"), back=cold_back,
                 low=cold_ground, front=cold_front),
    "storm": dict(sky=[(0, "#141824"), (.6, "#2b3140"), (1, "#424a5e")], ground=("#1f2430", "#12151d"), back=storm_back,
                  front=storm_front),
    "haze": dict(sky=[(0, "#7a7062"), (1, "#b3a792")], ground=("#7d725f", "#5e5546"), back=haze_back, front=haze_front),
    "fog": dict(sky=[(0, "#c9ced3"), (1, "#e3e6e9")], ground=("#b3b9bf", "#9aa1a8"), back=fog_back, front=fog_front),
    "sleet": dict(sky=[(0, "#56616b"), (1, "#8f9ba6")], ground=("#aab4bd", "#7d8892"), back=sleet_back, low=sleet_ground,
                  front=sleet_front),
    "windy": dict(sky=[(0, "#6fc3ea"), (1, "#cdeefa")], ground=("#8ccf74", "#5f9e4b"), back=windy_back, front=windy_front),
    "icy": dict(sky=[(0, "#1f78b4"), (.7, "#7cc0e4"), (1, "#bfe3f3")], ground=("#d6eef8", "#a9d6ea"), back=icy_back, low=icy_ground),
}
SEEDS = {n: 101 + i for i, n in enumerate(WEATHER)}


def front_layer(w, h, name):
    """Front effect elements with the ones that touch the face box removed."""
    S = SCENES[name]
    if "front" not in S:
        return []
    rnd = random.Random(SEEDS[name] * 7)
    fb = face_box(w, h, name)
    return [e for e in S["front"](w, h, rnd, ctx(w, h, name)) if not overlaps(box_of(e), fb)]


def box_of(el):
    m = re.search(r'data-box="([^"]+)"', el)
    return tuple(_nums(m.group(1))) if m else element_box(el)


def ctx(w, h, name):
    _, cx, cy, dh = _frame(w, h, name)
    return {"feet": (cx, h * GROUND_Y), "duck": duck_box(w, h, name)}


def scene(w, h, name):
    """Sky, back effects, ground, low ground effects, the duck, front effects, caption."""
    check_kit([name])
    S = SCENES[name]
    rnd = random.Random(SEEDS[name])
    c = ctx(w, h, name)
    o = [f'<rect width="{w}" height="{h}" fill="url(#sky)"/>']
    o += S["back"](w, h, rnd, c)
    o.append(ground_band(w, h, *S["ground"]))
    if "low" in S:
        o += S["low"](w, h, rnd, c)
    duck, cx, cy, dh = _frame(w, h, name)
    o.append(place(duck, cx, cy, dh))
    o += front_layer(w, h, name)
    ink = "#ffffff" if name in ("snow", "storm", "heat", "rain", "sleet", "haze") else "#1d2a38"
    o.append(text(w * .05, h * .92, f"WEATHER · {name.upper()}", h * .019, ink, MONO, 500, "start",
                  'letter-spacing="5" opacity=".7"'))
    hw = S.get("hw", ("#fff", "#fff"))
    grad = (f'<linearGradient id="hw" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{hw[1]}"/>'
            f'<stop offset="1" stop-color="{hw[0]}" stop-opacity="0"/></linearGradient>')
    return doc(w, h, "".join(o), sky(S["sky"]) + BLUR.format(h * .02, h * .007) + grad)


STYLES = {"weather": weather_grid}
STYLES.update({f"weather-{n}": (lambda n: lambda w, h: scene(w, h, n))(n) for n in WEATHER})
