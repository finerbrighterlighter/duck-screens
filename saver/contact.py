"""Tile screenshots into one review image: python3 contact.py out.png a.png b.png ..."""
import subprocess, sys
out, files = sys.argv[1], sys.argv[2:]
cols, tw, th = 3, 640, 360
rows = -(-len(files) // cols)
body = [f'<rect width="{cols*tw}" height="{rows*(th+24)}" fill="#222"/>']
for i, f in enumerate(files):
    r, c = divmod(i, cols)
    body.append(f'<text x="{c*tw+6}" y="{r*(th+24)+17}" font-family="JetBrains Mono" font-size="14" fill="#ddd">{f.split("/")[-1]}</text>')
    body.append(f'<image href="{f}" x="{c*tw}" y="{r*(th+24)+24}" width="{tw}" height="{th}"/>')
tmp = out + ".svg"
open(tmp, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{cols*tw}" height="{rows*(th+24)}">{"".join(body)}</svg>')
subprocess.run(["resvg", tmp, out], check=True)
import os; os.remove(tmp)
