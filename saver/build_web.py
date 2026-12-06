"""Build the web showcase of the screensaver: web/animation.html + web/animation/ (static files only).

The page is the preview with its control bar (set, previous, pause, next, speed). A site serves it by
copying both items into the folder that holds its pages, so the page answers at /animation.html and its
scripts at /animation/*.js (relative paths: any folder works).

Usage: python3 build_web.py        (runs build_assets.py first when preview/assets.js or kit.json is missing)

web/animation/stamp.json is the stamp (format stamp/1, tools/STAMP.md): one hash per file the site copies
(animation.html and animation/), with the duck kit as an input. A site keeps a lock of it
(`tools/stamp.py sync`) and runs `tools/stamp.py check` to see if its copy is behind the saver or the kit.
web/animation/kit.json (the older kit-only stamp, see build_assets.py) stays until the site has moved over.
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


def kit_stamp():
    """The duck kit's stamp: out/stamp.json, else out/manifest.json (read as a stamp, see tools/STAMP.md)."""
    import os
    for c in [os.environ.get("DUCK_KIT"), HERE.parent.parent / "duck-mascot", HERE.parent.parent / "duck_mascot"]:
        if c and (Path(c) / "out" / "manifest.json").is_file():
            out = Path(c) / "out"
            return out / "stamp.json" if (out / "stamp.json").is_file() else out / "manifest.json"
    raise SystemExit("duck kit not found: set DUCK_KIT to a duck-mascot checkout")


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
    sys.path.insert(0, str(HERE.parent / "tools"))
    import stamp
    kit = kit_stamp()
    st = stamp.make(OUT, OUT / SUB / "stamp.json", "duck-screens-saver", {"duck-mascot": kit})
    print(f"stamp {st['hash']} ({st['count']} files, kit {st['inputs']['duck-mascot']['hash']})")
    raw = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    gz = sum(len(gzip.compress(p.read_bytes(), 9)) for p in OUT.rglob("*") if p.is_file())
    print(f"web/animation.html + web/{SUB}/ ({len(used)} mode files): {raw // 1024} KB raw, {gz // 1024} KB gzip")


if __name__ == "__main__":
    main()
