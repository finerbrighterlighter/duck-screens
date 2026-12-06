"""Build preview/assets.js from the duck kit output (read only).

Every duck becomes {attrs, bbox, ground, flag, groups:[{id, svg, bbox}]}, in kit pixel coordinates (512 canvas).
Usage: python3 build_assets.py

Chunks (first-load budget): the page loads only preview/assets.js (filled ducks, views, DUCK_META). Two more
files load when a mode needs them (def.needs, see core.js): assets-boxes.js (voxel boxes) and assets-bp.js
(blueprint renders). Each calls Duck.add({...}).
Compact form, undone by lib.js: ` f="#x"` stands for ` fill="#x" stroke="#x"`; a box is [part, i, j, ...],
the indexes of its elements in the duck's groups (a box with an element the groups lack keeps {part, svg}).
The change stamp for sites is web/animation/stamp.json, written by build_web.py (tools/STAMP.md).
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
CHUNKS = {"boxes": OUT.with_name("assets-boxes.js"), "bp": OUT.with_name("assets-bp.js")}
SAME = re.compile(r' fill="(#[0-9a-fA-F]+)" stroke="\1"')
ELEM = re.compile(r"<[^>]+/>")
NUM = re.compile(r"-?\d+\.?\d*")


def bbox(blob):
    n = [float(x) for x in NUM.findall(" ".join(re.findall(r'(?:points|d)="([^"]+)"', blob)))]
    if not n:
        return None
    xs, ys = n[0::2], n[1::2]
    return [num(min(xs)), num(min(ys)), num(max(xs)), num(max(ys))]


def num(v):
    return int(v) if v == int(v) else v


def compact(svg):
    return SAME.sub(r' f="\1"', svg)


def box_refs(duck, boxes):
    """Boxes as [part, element indexes into the duck's groups]; a box the groups cannot rebuild keeps its svg."""
    index = {}
    for i, e in enumerate(e for g in duck["groups"] for e in ELEM.findall(g["svg"])):
        index.setdefault(e, i)
    out = []
    for b in boxes:
        svg = compact(b["svg"])
        es = ELEM.findall(svg)
        if "".join(es) == svg and all(e in index for e in es):
            out.append([b["part"], *(index[e] for e in es)])
        else:
            out.append({"part": b["part"], "svg": svg})
    return out


def read(path):
    s = path.read_text()
    head = re.match(r"<svg[^>]*>", s).group(0)
    attrs = dict(re.findall(r'(fill|stroke|stroke-width|stroke-linejoin)="([^"]*)"', head))
    inner = s[len(head):s.rindex("</svg>")]
    groups = []
    for gid, body in re.findall(r'<g id="([^"]+)">(.*?)</g>', inner):
        groups.append({"id": gid, "svg": compact(re.sub(r' id="[^"]*"', "", body)), "bbox": bbox(body)})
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


def main():
    m = json.loads((KIT / "manifest.json").read_text())
    ducks, meta, bps, boxes = {}, {}, {}, {}
    for name, v in m["variants"].items():
        ducks[name] = read(KIT / v["files"]["svg"])
        meta[name] = {"group": v["group"], "role": v.get("role", "")}
        bp = v["files"].get("blueprint")
        if bp and (KIT / bp).exists():
            bps["bp:" + name] = read(KIT / bp)
    for name, bx in kit_boxes().items():
        if name in ducks:
            boxes[name] = {"boxes": box_refs(ducks[name], bx)}
            meta[name]["filled"] = 1  # has boxes: modes can filter on it without the boxes chunk
    for view in ("front", "side", "top"):
        ducks["view:" + view] = read(KIT / "views" / f"duck-{view}.svg")
    js = lambda o: json.dumps(o, separators=(",", ":"))
    head = "// Generated by build_assets.py from the duck kit. Do not edit.\n"
    OUT.write_text(head + f"const DUCKS = {js(ducks)};\nconst DUCK_META = {js(meta)};\n")
    for key, data in (("boxes", boxes), ("bp", bps)):
        CHUNKS[key].write_text(head + f"Duck.add({js(data)});\n")
    kb = lambda p: p.stat().st_size // 1024
    print(f"{len(ducks)} ducks, {kb(OUT)} KB + boxes {kb(CHUNKS['boxes'])} KB + bp {kb(CHUNKS['bp'])} KB")


if __name__ == "__main__":
    main()
