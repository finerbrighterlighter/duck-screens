"""Build the small README preview images (media/*.jpg) from the contact sheets and saver frames.

Run after: wallpapers/make.py, wallpapers/sheet.py and one frame per mode in saver/shots/readme/ (see README).
Usage: python tools/make_media.py .   (needs Pillow)
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root = Path(sys.argv[1])
out = root / "media"
def save(img, name, width):
    img = img.convert("RGB")
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    img.save(out / name, "JPEG", quality=80, optimize=True, progressive=True)
    print(name, img.size, (out / name).stat().st_size // 1024, "KB")
w = root / "wallpapers"
save(Image.open(w / "sheet-desktop.png"), "wallpapers-desktop.jpg", 1400)
save(Image.open(w / "sheet-iphone.png"), "wallpapers-phone.jpg", 1400)
save(Image.open(w / "sheet-duo.png"), "wallpapers-iphone-duo.jpg", 1200)
# saver montage: 23 frames, 4 columns, labelled
frames = sorted((root / "saver/shots/readme").glob("*.png"))
order = ["assembly","parade","parade-night","blueprint","pond","bounce","voxel","day","flyover","clock","tour",
         "duck-maze","duck-text3d","duck-space","duck-mystify","duck-marquee","duck-xp","duck-bubbles","duck-ribbons","duck-flap",
         "duck-flurry","duck-name","duck-word"]
tw, th, pad, lab, cols = 400, 225, 8, 22, 4
rows = -(-len(order) // cols)
M = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad + lab) + pad), "#222")
d = ImageDraw.Draw(M)
try: font = ImageFont.truetype("/usr/share/fonts/TTF/JetBrainsMono-Regular.ttf", 14)
except Exception: font = ImageFont.load_default()
for i, n in enumerate(order):
    r, c = divmod(i, cols)
    x, y = pad + c * (tw + pad), pad + r * (th + pad + lab)
    d.text((x + 2, y + 3), n, fill="#dddddd", font=font)
    M.paste(Image.open(root / f"saver/shots/readme/{n}.png").convert("RGB").resize((tw, th), Image.LANCZOS), (x, y + lab))
save(M, "saver-modes.jpg", 1640)
