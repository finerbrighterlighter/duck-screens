"""Build preview/assets.js from the duck kit output (read only).

Every duck becomes {svg, attrs, bbox, ground, flag, groups:[{id, svg, bbox}]}, in kit pixel coordinates (512 canvas).
Usage: python3 build_assets.py

Kit stamp: each build also writes preview/kit.json with the kit's manifest `kit.hash`, `kit.count` and the
per-variant `hash` of every duck it used. build_web.py ships it as web/animation/kit.json, so a site copy
carries the stamp of the kit it was built from.

    python3 build_assets.py --check [stamp]

compares the kit on disk with a stamp (default preview/kit.json; a site passes its copy of animation/kit.json).
Same kit hash: exit 0. No stamp: exit 1. Else it lists the added, removed and replaced ducks and exits 1: rebuild and resync.
"""
import json
import re
import sys
from pathlib import Path


def find_kit():
    """The duck kit checkout: $DUCK_KIT, else a sibling duck-mascot (or duck_mascot) folder."""
    import os
    here = Path(__file__).resolve().parent
    for c in [os.environ.get("DUCK_KIT"), here.parent.parent / "duck-mascot", here.parent.parent / "duck_mascot"]:
        if c and (Path(c) / "duckgen").is_dir():
            return Path(c)
    raise SystemExit("duck kit not found: set DUCK_KIT to a duck-mascot checkout")


KIT_ROOT = find_kit()
sys.path.insert(0, str(KIT_ROOT))
from duckgen.colour import load_palettes, palette_tones  # noqa: E402  (kit renderer, used read only)
from duckgen.model import load_model  # noqa: E402
from duckgen.ops import apply_variant  # noqa: E402
from duckgen.render import _line_shapes, _shapes, items_of  # noqa: E402
from duckgen.sort import depth_order  # noqa: E402

KIT = KIT_ROOT / "out"
OUT = Path(__file__).resolve().parent / "preview" / "assets.js"
STAMP = OUT.with_name("kit.json")
NUM = re.compile(r"-?\d+\.?\d*")


def bbox(blob):
    n = [float(x) for x in NUM.findall(" ".join(re.findall(r'(?:points|d)="([^"]+)"', blob)))]
    if not n:
        return None
    xs, ys = n[0::2], n[1::2]
    return [min(xs), min(ys), max(xs), max(ys)]


def read(path):
    s = path.read_text()
    head = re.match(r"<svg[^>]*>", s).group(0)
    attrs = dict(re.findall(r'(fill|stroke|stroke-width|stroke-linejoin)="([^"]*)"', head))
    inner = s[len(head):s.rindex("</svg>")]
    groups = []
    for gid, body in re.findall(r'<g id="([^"]+)">(.*?)</g>', inner):
        groups.append({"id": gid, "svg": re.sub(r' id="[^"]*"', "", body), "bbox": bbox(body)})
    shadow = next((g for g in groups if g["id"] == "shadow"), None)
    box = bbox(inner)
    return {
        "attrs": attrs,
        "bbox": box,
        "ground": shadow["bbox"][3] if shadow else box[3],
        "flag": "_flag" in inner,
        "groups": groups,
    }


def kit_boxes():
    """Per-box SVG for every filled variant, in the kit's own depth order: [{part, svg}].
    The voxel mode drops these one by one; together they draw exactly the kit SVG."""
    base = load_model(KIT_ROOT / "model/duck.json")
    pals = load_palettes(KIT_ROOT / "model/palettes.json")
    lib = json.loads((KIT_ROOT / "model/parts_lib.json").read_text())
    variants = json.loads((KIT_ROOT / "model/variants.json").read_text())
    out = {}
    for name, spec in variants.items():
        v = apply_variant(name, spec, base, lib, pals)
        if v.style != "fill":
            continue
        tones = palette_tones(v.palette)
        items, flats = items_of(v.model)
        index = {id(it): i for i, it in enumerate(items)}
        boxes = []
        for it in depth_order(items):
            flat = flats.get(index[id(it)])
            if it.part in v.model.lines:
                shapes = _line_shapes(it, flat, v.model, tones["prop_dark"]["top0"])
            else:
                shapes = _shapes(it, flat, v.model, tones, v.style)
            boxes.append({"part": it.part, "svg": "".join(shapes)})
        out[name] = boxes
    return out


def stamp_of(m):
    """The kit stamp of a manifest: {hash, count, ducks: {name: variant hash}}."""
    kit = m.get("kit") or {}
    return {"hash": kit.get("hash", ""), "count": kit.get("count", len(m["variants"])),
            "ducks": {n: v.get("hash", "") for n, v in m["variants"].items()}}


def kit_change(old, new):
    """None when the kit hashes match; else the added, removed and replaced duck names."""
    if old.get("hash") and old.get("hash") == new["hash"]:
        return None
    a, b = old.get("ducks") or {}, new["ducks"]
    return {"added": sorted(set(b) - set(a)),
            "removed": sorted(set(a) - set(b)),
            "replaced": sorted(n for n in set(a) & set(b) if a[n] != b[n])}


def check(path):
    new = stamp_of(json.loads((KIT / "manifest.json").read_text()))
    if not path.is_file():
        print(f"screens: no kit stamp at {path}; run build_assets.py + build_web.py, then resync the site")
        return 1
    old = json.loads(path.read_text())
    change = kit_change(old, new)
    if change is None:
        print(f"screens: kit {new['hash']} is built ({path})")
        return 0
    print(f"screens: the kit changed ({old.get('hash') or 'none'} -> {new['hash']}, {new['count']} ducks); "
          "run build_assets.py + build_web.py, then resync the site")
    for k in ("added", "removed", "replaced"):
        if change[k]:
            print(f"  {k}: {', '.join(change[k])}")
    return 1


def main():
    m = json.loads((KIT / "manifest.json").read_text())
    ducks, meta = {}, {}
    for name, v in m["variants"].items():
        ducks[name] = read(KIT / v["files"]["svg"])
        meta[name] = {"group": v["group"], "role": v.get("role", "")}
        bp = v["files"].get("blueprint")
        if bp and (KIT / bp).exists():
            ducks["bp:" + name] = read(KIT / bp)
    for name, boxes in kit_boxes().items():
        if name in ducks:
            ducks[name]["boxes"] = boxes
    for view in ("front", "side", "top"):
        ducks["view:" + view] = read(KIT / "views" / f"duck-{view}.svg")
    OUT.write_text("// Generated by build_assets.py from the duck kit. Do not edit.\n"
                   f"const DUCKS = {json.dumps(ducks, separators=(',', ':'))};\n"
                   f"const DUCK_META = {json.dumps(meta, separators=(',', ':'))};\n")
    STAMP.write_text(json.dumps(stamp_of(m), indent=1, sort_keys=True) + "\n")
    print(f"{len(ducks)} ducks, {OUT.stat().st_size // 1024} KB -> {OUT}; kit {m.get('kit', {}).get('hash', '?')}")


if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        rest = [a for a in sys.argv[1:] if a != "--check"]
        sys.exit(check(Path(rest[0]) if rest else STAMP))
    main()
