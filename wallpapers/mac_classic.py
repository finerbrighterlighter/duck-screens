"""Mac OS X classic homages (desktop + mac sizes).

Homage to the look of each era's default wallpaper, drawn from scratch. No Apple art, no logo.
make.py imports these and lists them in DESKTOP_STYLES.
"""
import math
import random

from make import load, place, doc


def aqua_duck(w, h):
    """Aqua era: deep blue field with big glassy sweeping arcs; a glossy yellow duck."""
    defs = ('<linearGradient id="aq" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#062a73"/>'
            '<stop offset=".55" stop-color="#1c63c9"/><stop offset="1" stop-color="#6fb6ff"/></linearGradient>'
            '<linearGradient id="arc" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="18"/></filter>'
            '<radialGradient id="gloss" cx=".5" cy=".3" r=".6"><stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    o = [f'<rect width="{w}" height="{h}" fill="url(#aq)"/>']
    for k, (cy, ry, sw, op) in enumerate([(1.15, .55, .16, .55), (1.05, .45, .05, .9), (1.25, .7, .30, .25),
                                           (.95, .38, .02, 1), (1.35, .85, .09, .5)]):
        o.append(f'<ellipse cx="{w*(.35+k*.08):.0f}" cy="{h*cy:.0f}" rx="{w*.95:.0f}" ry="{h*ry:.0f}" fill="none" '
                 f'stroke="url(#arc)" stroke-width="{h*sw:.0f}" opacity="{op}" filter="url(#soft)"/>')
    duck = load("svg/station.svg", shadow="#0a3a8f")
    dh = h * .36
    cx, cy = w * .72, h * .55
    o.append(place(duck, cx, cy, dh))
    o.append(f'<ellipse cx="{cx:.0f}" cy="{cy-dh*.22:.0f}" rx="{dh*.32:.0f}" ry="{dh*.16:.0f}" fill="url(#gloss)"/>')
    return doc(w, h, "".join(o), defs)


def leopard_duck(w, h):
    """Leopard era: deep space with a purple-magenta aurora band and stars; a small flying duck."""
    rnd = random.Random(11)
    defs = ('<radialGradient id="sp" cx=".5" cy=".55" r=".9"><stop offset="0" stop-color="#1a0d33"/>'
            '<stop offset="1" stop-color="#020208"/></radialGradient>'
            '<filter id="b" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="60"/></filter>'
            '<filter id="b2" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="16"/></filter>')
    o = [f'<rect width="{w}" height="{h}" fill="url(#sp)"/>']
    for _ in range(600):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice([.8, 1.2, 1.6, 2.4])}" fill="#fff" opacity="{rnd.uniform(.25, .9):.2f}"/>')
    for col, op, off, thick in [("#7a2cff", .55, 0, .16), ("#ff3fd2", .45, .05, .09), ("#4fd2ff", .30, -.06, .05)]:
        pts = [(w * t / 30, h * (.62 + off + .12 * math.sin(t / 30 * math.pi * 1.6 + 1))) for t in range(31)]
        d = "M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in pts)
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{h*thick:.0f}" opacity="{op}" filter="url(#b)"/>')
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{h*thick*.15:.0f}" opacity="{op}" filter="url(#b2)"/>')
    o.append(place(load("svg/flying.svg", shadow="drop"), w * .70, h * .30, h * .16))
    return doc(w, h, "".join(o), defs)


def galaxy_duck(w, h):
    """Lion era: a spiral galaxy of thousands of stars; a tiny flying duck crosses in front."""
    rnd = random.Random(5)
    cx, cy = w * .45, h * .52
    R = h * .62
    defs = ('<radialGradient id="core"><stop offset="0" stop-color="#fff6dc" stop-opacity=".95"/>'
            '<stop offset=".25" stop-color="#ffd38a" stop-opacity=".45"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>')
    o = [f'<rect width="{w}" height="{h}" fill="#03040a"/>']
    for _ in range(500):
        o.append(f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, h):.0f}" r="{rnd.choice([.7, 1, 1.4])}" fill="#fff" opacity="{rnd.uniform(.2, .7):.2f}"/>')
    tilt, ang = .42, -.35                       # galaxy seen at an angle: squash y, then rotate
    for arm in range(2):
        for _ in range(2600):
            u = rnd.random() ** .7
            th = u * 4.2 * math.pi + arm * math.pi + rnd.gauss(0, .28)
            r = R * u + rnd.gauss(0, R * .03)
            x, y = r * math.cos(th), r * math.sin(th) * tilt
            X = cx + x * math.cos(ang) - y * math.sin(ang)
            Y = cy + x * math.sin(ang) + y * math.cos(ang)
            col = rnd.choice(["#ffe9b8", "#ffffff", "#b9d4ff", "#ffc2e6"]) if u > .25 else "#ffe2a3"
            o.append(f'<circle cx="{X:.0f}" cy="{Y:.0f}" r="{rnd.uniform(.6, 2.2) * (1.4 - u):.1f}" fill="{col}" opacity="{rnd.uniform(.25, .85):.2f}"/>')
    o.append(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{R*.42:.0f}" ry="{R*.42*tilt*1.2:.0f}" fill="url(#core)" transform="rotate(-20 {cx:.0f} {cy:.0f})"/>')
    o.append(place(load("svg/flying.svg", shadow="drop"), w * .80, h * .74, h * .11))
    return doc(w, h, "".join(o), defs)


def dune_duck(w, h):
    """Desert era: layered dunes at golden hour; a small duck walks a crest with a long shadow."""
    defs = ('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b4a7a"/>'
            '<stop offset=".55" stop-color="#e9a36b"/><stop offset="1" stop-color="#f6d2a0"/></linearGradient>')
    o = [f'<rect width="{w}" height="{h}" fill="url(#sky)"/>',
         f'<circle cx="{w*.78:.0f}" cy="{h*.46:.0f}" r="{h*.06:.0f}" fill="#fff1d2" opacity=".9"/>']
    layers = [(.58, "#c9835a", "#a86445", 1.3), (.66, "#d99467", "#b5714d", 2.1), (.76, "#e7a676", "#c07a50", 1.7),
              (.88, "#f0b985", "#c98557", 2.6)]
    crest = None
    for n, (base, lit, lee_col, f) in enumerate(layers):
        pts = [(w * x / 60, h * (base - .07 * math.sin(x / 60 * math.pi * f + n) - .03 * math.sin(x / 60 * math.pi * 5 + n * 2)))
               for x in range(61)]
        top = " L".join(f"{x:.0f} {y:.0f}" for x, y in pts)
        o.append(f'<path d="M0 {h} L{top} L{w} {h}Z" fill="{lit}"/>')
        lee = " L".join(f"{x:.0f} {y + h * .035:.0f}" for x, y in pts)      # shaded band under each crest
        o.append(f'<path d="M0 {h} L{lee} L{w} {h}Z" fill="{lee_col}" opacity=".55"/>')
        if n == 2:
            crest = min(pts[18:40], key=lambda p: p[1])
    x, y = crest
    dh = h * .09
    o.append(f'<path d="M{x:.0f} {y:.0f} l{-dh*2.6:.0f} {dh*.35:.0f} l{dh*.3:.0f} {dh*.12:.0f}Z" fill="#7a4a30" opacity=".35"/>')
    o.append(place(load("svg/duck.svg", shadow="drop"), x, y - dh * .5, dh))
    return doc(w, h, "".join(o), defs)


STYLES = {"aqua-duck": aqua_duck, "leopard-duck": leopard_duck, "galaxy-duck": galaxy_duck, "dune-duck": dune_duck}
