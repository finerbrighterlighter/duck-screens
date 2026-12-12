"""Contact sheet of all wallpapers: sheet-desktop.png and sheet-iphone.png."""
import subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
LAYOUTS = ("pair-diagonal", "pair-iso", "pair-mirror", "pair-stack", "pair-talk", "pair-floor", "pair-portal", "pair-lock", "pair-home")
STORY = ("dentist-data-engineer", "epidemiologist-data-engineer", "phd-student-phd-defended",
         "myanmar-norway", "myanmar-oldflag-norway", "myanmar-thailand",
         "myanmar-thailand-flags", "myanmar-oldflag-thailand-flags", "thailand-norway")
PAIRS = ("classic", "red-mint", "purple-gold", "pink-green", "ink-white", "mallard-teal")
png = HERE / "phone" / "png"
groups = {
    "desktop": ((640, 360, 3), sorted((HERE / "desktop" / "png").glob("*-desktop.png"))),
    "mac": ((576, 360, 3), sorted((HERE / "mac" / "png").glob("*-mac.png"))),
    "iphone": ((240, 520, 5), sorted(f for f in png.glob("*-iphone.png") if not f.name.startswith(LAYOUTS + ("story-",)))),
    "pair-1": ((150, 325, 9), [png / f"{l}-{p}-iphone.png" for p in PAIRS[:3] for l in LAYOUTS]),
    "story": ((150, 325, 6), [png / f"story-{l}-{p}-iphone.png" for p in STORY for l in ("mirror", "floor", "portal")]),
    "pair-2": ((150, 325, 9), [png / f"{l}-{p}-iphone.png" for p in PAIRS[3:] for l in LAYOUTS]),
}
for dev, ((tw, th, cols), files) in groups.items():
    pad, lab = 16, 28
    rows = -(-len(files) // cols)
    W, H = cols * (tw + pad) + pad, rows * (th + pad + lab) + pad
    body = [f'<rect width="{W}" height="{H}" fill="#222"/>']
    for i, f in enumerate(files):
        r, c = divmod(i, cols)
        x, y = pad + c * (tw + pad), pad + r * (th + pad + lab)
        body.append(f'<text x="{x}" y="{y+18}" font-family="JetBrains Mono" font-size="{10 if tw < 200 else 16}" fill="#ddd">{f.stem.replace("-iphone", "").replace("story-", "")}</text>')
        body.append(f'<image href="{f}" x="{x}" y="{y+lab}" width="{tw}" height="{th}"/>')
    svg = HERE / f"sheet-{dev}.svg"
    svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}">{"".join(body)}</svg>')
    subprocess.run(["resvg", str(svg), str(HERE / f"sheet-{dev}.png")], check=True)
    svg.unlink()


def duo_sheet(out, designs):
    """iPhone Duo sheet: one row per design (closed, open, upright), same height.
    A thin red dashed line marks the crease; it is drawn on the sheet only, not in the wallpapers."""
    sizes = {"closed": (1398, 2034), "open": (2670, 1878), "upright": (1878, 2670)}
    th, pad, lab = 300, 16, 28
    rows = []
    for d in designs:
        row = []
        for scr, (sw, sh) in ((k, sizes[k]) for k in ("open", "closed", "upright")):
            row.append((HERE / "duo" / "png" / f"duo-{d}-{scr}.png", scr, th * sw / sh))
        rows.append((d, row))
    W = int(pad + max(sum(tw + pad for *_, tw in r) for _, r in rows))
    H = len(rows) * (th + pad + lab) + pad
    body = [f'<rect width="{W}" height="{H}" fill="#222"/>']
    for i, (d, row) in enumerate(rows):
        x, y = pad, pad + i * (th + pad + lab)
        for f, scr, tw in row:
            body.append(f'<text x="{x:.0f}" y="{y+18}" font-family="JetBrains Mono" font-size="16" fill="#ddd">{d} · {scr}</text>')
            body.append(f'<image href="{f}" x="{x:.0f}" y="{y+lab}" width="{tw:.0f}" height="{th}"/>')
            crease = {"open": f"M{x+tw/2:.0f} {y+lab}v{th}", "upright": f"M{x:.0f} {y+lab+th/2:.0f}h{tw:.0f}"}.get(scr)
            if crease:
                body.append(f'<path d="{crease}" stroke="#ff3b3b" stroke-width="1.5" stroke-dasharray="6 6" opacity=".8"/>')
            x += tw + pad
    svg = HERE / f"{out}.svg"
    svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{"".join(body)}</svg>')
    subprocess.run(["resvg", str(svg), str(HERE / f"{out}.png")], check=True)
    svg.unlink()


duo_sheet("sheet-duo", ("exploded", "blueprint", "two", "pond"))
duo_sheet("sheet-duo-mirror-1", ("mirror-classic", "mirror-dentist-data-engineer", "mirror-epidemiologist-data-engineer",
                                 "mirror-phd-student-phd-defended", "mirror-thailand-norway"))
duo_sheet("sheet-duo-mirror-2", ("mirror-myanmar-norway", "mirror-myanmar-oldflag-norway", "mirror-myanmar-thailand",
                                 "mirror-myanmar-thailand-flags", "mirror-myanmar-oldflag-thailand-flags"))

import make  # noqa: E402  (refresh the stamp: the sheets are items too)
make.write_stamp()
