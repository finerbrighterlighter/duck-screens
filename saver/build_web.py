"""Build the web showcase of the screensaver: web/animation.html + web/animation/ (static files only).

The page is the preview with its control bar (set, previous, pause, next, speed). A site serves it by
copying both items into the folder that holds its pages, so the page answers at /animation.html and its
scripts at /animation/*.js (relative paths: any folder works).

Usage: python3 build_web.py        (runs build_assets.py first when preview/assets.js or kit.json is missing)

web/animation/kit.json is the kit stamp (see build_assets.py): a site runs
`python3 build_assets.py --check <site>/animation/kit.json` to see if its copy is behind the kit.
"""
import gzip
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "preview"
OUT = HERE / "web"
SUB = "animation"


def main():
    if not all((SRC / f).exists() for f in ("assets.js", "assets-boxes.js", "assets-bp.js", "kit.json")):
        subprocess.run([sys.executable, str(HERE / "build_assets.py")], check=True)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / SUB / "modes").mkdir(parents=True)
    for f in ["assets.js", "assets-boxes.js", "assets-bp.js", "kit.json", "lib.js", "core.js"]:
        shutil.copy2(SRC / f, OUT / SUB / f)
    page = (SRC / "index.html").read_text()
    used = re.findall(r'<script src="modes/([^"]+)"></script>', page)
    for f in used:
        shutil.copy2(SRC / "modes" / f, OUT / SUB / "modes" / f)
    page = re.sub(r'<script src="(?!http)([^"]+)"></script>', rf'<script src="{SUB}/\1"></script>', page)
    page = page.replace("<title>Duck saver preview</title>",
                        "<title>Duck screensavers</title>\n"
                        '<meta name="description" content="23 screensaver modes made from the duck mascot kit: '
                        'duck modes, classic Windows homages and classic Mac OS X homages.">\n'
                        )
    (OUT / "animation.html").write_text(page)
    raw = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    gz = sum(len(gzip.compress(p.read_bytes(), 9)) for p in OUT.rglob("*") if p.is_file())
    print(f"web/animation.html + web/{SUB}/ ({len(used)} mode files): {raw // 1024} KB raw, {gz // 1024} KB gzip")


if __name__ == "__main__":
    main()
