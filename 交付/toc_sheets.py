# -*- coding: utf-8 -*-
"""把每页顶部区域拼成拼图，用于肉眼定位各章标题所在页码。"""
import glob
import os
from PIL import Image, ImageDraw

src = r"D:\dancijiyi\交付\toc-scan"
out = r"D:\dancijiyi\交付\toc-sheets"
os.makedirs(out, exist_ok=True)

files = sorted(glob.glob(os.path.join(src, "page-*.png")))
per_sheet = 8

for s in range(0, len(files), per_sheet):
    chunk = files[s:s + per_sheet]
    tiles = []
    for f in chunk:
        im = Image.open(f).convert("RGB")
        w, h = im.size
        crop = im.crop((0, 0, w, int(h * 0.28)))
        crop = crop.resize((760, int(crop.height * 760 / crop.width)))
        tiles.append((f, crop))
    cols, rows = 2, 4
    tw, th = tiles[0][1].width, tiles[0][1].height + 26
    sheet = Image.new("RGB", (tw * cols, th * rows), "white")
    d = ImageDraw.Draw(sheet)
    for i, (f, crop) in enumerate(tiles):
        cx, cy = (i % cols) * tw, (i // cols) * th
        d.text((cx + 6, cy + 4), os.path.basename(f), fill="red")
        sheet.paste(crop, (cx, cy + 22))
    path = os.path.join(out, f"sheet-{s // per_sheet + 1}.png")
    sheet.save(path)
    print(path, len(chunk))
