# -*- coding: utf-8 -*-
"""打印模板 docx 的结构：段落样式/文本、表格、节、页眉页脚、图片。"""
import sys
from docx import Document
from docx.shared import Emu

path = sys.argv[1]
doc = Document(path)

print("=== 节 ===")
for i, sec in enumerate(doc.sections):
    print(f"[{i}] page {sec.page_width.cm:.1f}x{sec.page_height.cm:.1f}cm "
          f"margins L{sec.left_margin.cm:.1f} R{sec.right_margin.cm:.1f} "
          f"T{sec.top_margin.cm:.1f} B{sec.bottom_margin.cm:.1f}")
    for part_name, part in (("header", sec.header), ("footer", sec.footer)):
        texts = [p.text for p in part.paragraphs if p.text.strip()]
        if texts:
            print(f"   {part_name}: {texts}")

print("=== 段落（前 120 个非空）===")
n = 0
for i, p in enumerate(doc.paragraphs):
    if not p.text.strip():
        continue
    n += 1
    if n > 120:
        break
    runs = [r.text for r in p.runs]
    print(f"[{i}] style={p.style.name!r} align={p.alignment} text={p.text[:110]!r}")

print("=== 表格 ===")
for ti, tbl in enumerate(doc.tables):
    print(f"table[{ti}] rows={len(tbl.rows)} cols={len(tbl.columns)} style={tbl.style.name if tbl.style else None}")
    for r in tbl.rows[:6]:
        print("   |", " | ".join(c.text.replace("\n", " ")[:30] for c in r.cells))

print("=== 图片/内联形状 ===")
rels = doc.part.rels
for rid, rel in rels.items():
    if "image" in rel.reltype:
        print("image rel", rid, rel.target_ref)

print("=== 段落样式清单 ===")
for s in doc.styles:
    try:
        if s.type == 1:  # paragraph
            print(" -", s.name)
    except Exception:
        pass
