
"""Check printable label order, writing space and real PDF destinations."""
from collections import defaultdict
from contextlib import closing
import re

import pypdfium2 as pdfium
from pypdfium2 import raw
from pypdf import PdfReader

MM = 72 / 25.4
ZOOM = 1.75


def link_map(book):
    pages = {p.indirect_reference.idnum: n for n,p in enumerate(book.pages,1)}
    targets = defaultdict(list)
    for number, sheet in enumerate(book.pages,1):
        for annotation in sheet.get("/Annots", []):
            entry=annotation.get_object()
            if entry.get("/Subtype") != "/Link":
                continue
            goal=entry.get("/Dest", entry.get("/A",{}).get("/D"))
            if isinstance(goal,str) and goal in book.named_destinations:
                dest=book.get_destination_page_number(book.named_destinations[goal])+1
            elif isinstance(goal,list) and goal:
                dest=pages.get(getattr(goal[0],"idnum",None))
            else:
                continue
            targets[number].append((dest,goal,tuple(map(float,entry["/Rect"]))))
    return targets


def measure(page, expected, footer, issues):
    with closing(page.get_textpage()) as chars:
        # PDFium's ordinary string may drop characters. Map glyphs one by one
        # so coordinates continue to refer to the same indices as the text.
        raw_text=''.join(map(chr,(raw.FPDFText_GetUnicode(chars.raw,j)
                                  for j in range(chars.count_chars()))))
        labels=[(m.group(),chars.get_charbox(m.start()))
                for m in re.finditer(r"(?<!\S)\d{3}\.(?!\d)",raw_text)
                if chars.get_charbox(m.start())[0]<83]
        if [v[0] for v in labels] != [q["id"] for q in expected]:
            issues.append(f"题号顺序不符。实测 {[x[0] for x in labels][:16]}")
            return raw_text
        if not expected:
            return raw_text
        width,height=page.get_size()
        # PDF text extraction hides vector maths. Reuse the actual printed ink
        # for both bracket interiors and vertical writing-space checks.
        with closing(page.render(scale=ZOOM,grayscale=True)) as bm:
            raster=bm.to_pil().convert("L").point(lambda b: 1 if b<224 else 0)
        slots=[]
        for pair in re.finditer(r"（[ \t　]*）|\([ \t　]*\)",raw_text):
            left=chars.get_charbox(pair.start())
            right=chars.get_charbox(pair.end()-1)
            gap=(right[0]-left[2])/MM
            if gap>=10 and abs(right[1]-left[1])<=3:
                interior=(left[2]+2,height-min(left[3],right[3]),right[0]-2,height-max(left[1],right[1]))
                # The renderer's explicit full-width spaces identify a real
                # answer field even when a diagram sits close underneath.
                if '　　' not in pair.group() and raster.crop(tuple(round(v*ZOOM) for v in interior)).getbbox():
                    continue
                slots.append((right[3],gap,(width-right[2])/MM))
        if slots and (min(x[2] for x in slots)<8 or max(x[2] for x in slots)>30
                      or max(x[2] for x in slots)-min(x[2] for x in slots)>2):
            issues.append("作答括号需在右侧对齐")
    ink=bytes(raster.getprojection()[1])
    bounds=[box[3] for _,box in labels]+[footer*MM]
    for q,top,low in zip(expected,bounds,bounds[1:]):
        found=sum(low<=y<=top+2 and 14<=w<=24 for y,w,_ in slots)
        if found!=q["slots"]:
            issues.append(f"{q['id']} 应有 {q['slots']} 个作答括号，实际 {found} 个")
        if q.get("blank_mm",0):
            segment=ink[max(0,round((height-top)*ZOOM)):round((height-low)*ZOOM)]
            gap=max(map(len,segment.split(b'\1')))/ZOOM/MM
            if gap+2<q["blank_mm"]:
                issues.append(f"{q['id']} 留白只有 {gap:.1f} 毫米，预期 {q['blank_mm']} 毫米")
    return raw_text


def check(pdf_path,manifest):
    book=PdfReader(pdf_path)
    marks=defaultdict(list)
    for q in manifest['questions']:
        marks[q['page']].append(q)
    errors=[]
    texts={}
    with pdfium.PdfDocument(pdf_path) as pdf:
        for number,sheet in enumerate(pdf,1):
            page_errors=[]
            with closing(sheet):
                texts[number]=measure(sheet,marks[number],manifest.get('bottom_mm',16),page_errors)
            errors.extend(f'第 {number} 页 {e}' for e in page_errors)
    toc=manifest.get("toc")
    if toc:
        targets=link_map(book)
        for row in toc["entries"]:
            def present(page):
                return row['label'] in texts.get(page,"") and any(
                    n==row['page'] and ('destination' not in row or row['destination']==anchor)
                    for n,anchor,_ in targets[page])
            if not any(map(present,toc["pages"])):
                errors.append(f"目录 {row['label']} 未指向第 {row['page']} 页")
        if 'return_page' in toc:
            for page in texts:
                if not any(n==toc['return_page'] and box[0]>380 and box[1]<45
                           for n,_,box in targets[page]):
                    errors.append(f"第 {page} 页返回目录按钮缺失或失效")
    return len(book.pages),errors
