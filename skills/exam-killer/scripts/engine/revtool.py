"""Build an offline review page from the current edition and its crop records."""
import argparse
from html import escape
from audit590.route import ROUTE,FULL,validate as check_route,advice
from audit590 import coach,rounds
from formula import notation
import base64
from contextlib import closing
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LIB = HERE / 'vendor/pdf-lib'
import pypdfium2 as pdfium
from PIL import Image

LEFT, RIGHT = 38, 557
WIDTH = RIGHT - LEFT


def png_gray(im):
    """One PNG IDAT stream doubles as the grayscale PDF image stream."""
    w, h = im.size
    packed = bytearray((w + 1) * h)
    buf = memoryview(im.tobytes())
    for row in range(h):
        start = row * (w + 1) + 1
        packed[start : start + w] = buf[row * w : (row + 1) * w]
    return zlib.compress(packed, 5)


def sanitized_pdf(src, questions, dpi):
    """Crop rendered source pixels *before* packing, including for print and previews.

    Each source page is rasterized once. No source objects, links, or neighboring
    questions are copied into the resulting practice bank. One crop per page.
    """
    doc = pdfium.PdfDocument(src)
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    positions = [0]
    def add(body, data=None):
        positions.append(len(out))
        out.extend(f"{len(positions)-1} 0 obj\n{body}".encode("ascii"))
        if data is not None:
            out.extend(b"\nstream\n")
            start = len(out)
            out.extend(data)
            out.extend(b"\nendstream")
        out.extend(b"\nendobj\n")
        return start if data is not None else None

    add("<< /Type /Catalog /Pages 2 0 R >>")
    count = len(questions)
    kids = " ".join(f"{3 + 3*i} 0 R" for i in range(count))
    add(f"<< /Type /Pages /Count {count} /Kids [{kids}] >>")
    prev_pg = None
    info = []
    try:
        for j, q in enumerate(questions):
            num, page = int(q["n"]), int(q["page"])
            top, bottom = float(q["top"]), float(q["bottom"])
            blank = float(q["space"])
            if not 1 <= page <= len(doc) or num < 1 or not 0 <= blank <= 245:
                raise ValueError(f"{src} Q{num} 无效页码或留白：{q}")
            if page != prev_pg:
                with closing(doc[page-1]) as p:
                    pw, ph = p.get_size()
                    bmp = p.render(scale=dpi / 72, grayscale=True)
                    image = bmp.to_pil().convert("L").copy()
                    bmp.close()
                    sx, sy = image.width / pw, image.height / ph
                prev_pg = page
            if not (0 <= top < bottom <= ph + 0.1 and pw >= RIGHT):
                raise ValueError(f"{src} Q{num} 裁切超出页面：{q}")
            rect = (math.floor(LEFT*sx), math.floor(top*sy), math.ceil(RIGHT*sx), math.ceil(bottom*sy))
            im = image.crop(rect)
            if im.getextrema()[0] >= 249:
                raise ValueError(f"{src} Q{num} 原题裁切为空：{q}")
            iw, ih = im.size
            height = round(bottom-top, 4)
            stream = png_gray(im)
            idx = 3 + j*3
            add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {WIDTH} {height}] "
                f"/Resources << /XObject << /Q {idx+2} 0 R >> >> /Contents {idx+1} 0 R >>")
            paint = f"q {WIDTH} 0 0 {height} 0 0 cm /Q Do Q".encode("ascii")
            add(f"<< /Length {len(paint)} >>", paint)
            pos = add(f"<< /Type /XObject /Subtype /Image /ColorSpace /DeviceGray "
                      f"/Width {iw} /Height {ih} /BitsPerComponent 8 /Filter /FlateDecode "
                      f"/DecodeParms << /Predictor 15 /Colors 1 /BitsPerComponent 8 /Columns {iw} >> "
                      f"/Length {len(stream)} >>", stream)
            info.append(dict(n=num, sec=str(q["sec"]).strip() or "综合练习", space=blank,
                             rank=q['rank'],chap=q['chap'],form=q['form'],old=q['old'],h=height, i=j, img=[iw, ih, pos, len(stream)]))
    finally:
        doc.close()
    xref = len(out)
    out.extend(f"xref\n0 {len(positions)}\n0000000000 65535 f \n".encode())
    for pos in positions[1:]:
        out.extend(f"{pos:010d} 00000 n \n".encode())
    out.extend(f"trailer\n<< /Root 1 0 R /Size {len(positions)} >>\nstartxref\n{xref}\n%%EOF\n".encode())
    # Verify the compact PDF is parseable and that the crop reader's coordinates agree.
    with closing(pdfium.PdfDocument(bytes(out))) as check:
        assert len(check) == len(info)
        for i in {0, len(info)//2, len(info)-1}:
            with closing(check[i]) as page:
                assert abs(page.get_height()-info[i]["h"]) < 0.02
                bitmap = page.render(scale=0.6, grayscale=True)
                if bitmap.to_pil().getextrema()[0] >= 250:
                    raise ValueError(f"{src} Q{info[i]['n']} 封装后为空")
                bitmap.close()
    return out, info


def cropped(code,src,questions,dpi):
    tag=hashlib.sha256(src.read_bytes()+json.dumps(questions).encode()+str(dpi).encode()).hexdigest()
    crop=HERE/('revcrop'+code+'.bin');layout=crop.with_suffix('.json')
    if crop.exists() and layout.exists():
        v=json.loads(layout.read_text('utf8'))
        if tag==v['tag']:return crop.read_bytes(),v['data']
    pb,data=sanitized_pdf(src,questions,dpi)
    crop.write_bytes(pb);layout.write_text(json.dumps(dict(tag=tag,data=data)),'utf8')
    return pb,data

def build(input_file, output_file, dpi=300):
    src_data = json.loads(input_file.read_text(encoding="utf-8-sig"))
    books = []
    encoded = []
    for b in src_data:
        code, name = str(b["code"]), str(b["name"])
        qs = b["questions"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", code) or code in [e["code"] for e in books]:
            raise ValueError(f"科目代号重复或无效：{code}")
        if not qs or len({int(q["n"]) for q in qs}) != len(qs):
            raise ValueError(f"{name} 无题或题号不唯一")
        src = (ROOT / b["file"]).resolve()
        packaged, data = cropped(code,src,qs,dpi)
        af=json.loads((HERE/('rev'+code+'_key.json')).read_text('utf8'))
        a_pdf,answers=cropped(code+'-key', ROOT/af['file'],af['questions'],dpi)
        encoded.append(f'<script type="application/octet-stream" id="src-{code}-key">'+base64.b64encode(a_pdf).decode("ascii")+"</script>")
        items=json.loads((HERE/('revised'+code+'.json')).read_text('utf8'))['items']
        explanations=json.loads((HERE/('revhtml'+code+'.json')).read_text('utf8'))
        mobile=json.loads((HERE/('revMobile'+code+'.json')).read_text('utf8'))
        assert len(items)==len(answers)==len(explanations)==len(data)==len(mobile)
        for pos,(q,a,it,expl) in enumerate(zip(data,answers,items,explanations)):
            assert it['n']==q['n']==a['n']
            assert a['i']==q['i']==pos and {'rank','chap','sec','old','form'}<=q.keys()
            q['supplement']=bool(it.get('supplement'))
            if it.get('training'):
                q['training']=it['training']
                qprefix='<small>'+escape(it['training'])+'</small>'
                mobile[pos][0]=qprefix+mobile[pos][0]
                expl='<p><b>练习要求</b>　'+escape(it['practice'])+'</p>'+expl
            if it.get('tool_label'):
                expl+='<p><b>'+escape(it['tool_label'])+'</b>　'+escape(it['tool_note'])+'</p>'
            if it.get('lesson_point'):
                expl='<p><b>对应考点</b>　'+escape(it['lesson_point'])+'</p>'+expl
            q.update(extra=[notation.browser(it,v) for v in it['extra']] if it.get('extra') else None,topic=it['topic'],title=notation.convert(code,it['n'],it['title'],'title'),hint=it['hint'],readQ=mobile[pos][0],readA=mobile[pos][1],src=it['src'],rel=it['related'],why=expl,
                     page=qs[pos]['page'],apage=af['questions'][pos]['page'],answer={k:a[k] for k in ['i','n','h','img','space']})
        if code=='or':
            assert check_route(items)==(20,23)
            for n in ROUTE:
                data[n-1]['why']='<p><strong>'+advice(n).replace('**','',1).replace('**','</strong>')+'</p>'+data[n-1]['why']
            for n in coach.ALL:
                data[n-1]['why']='<p><strong>'+coach.detail(n).replace('**','',1).replace('**','</strong>')+'</p>'+data[n-1]['why']
        print(code, 'answer',len(a_pdf))
        key = hashlib.sha256(json.dumps([(q["n"],q["sec"]) for q in data], ensure_ascii=False).encode()).hexdigest()[:12]
        if code not in ('or','ph','ds'):
            # A change in meaning must not silently inherit an old mistake record.
            key=json.loads((HERE/'versions.json').read_text('utf8'))[code]
        books.append({"code":code, "name":name, "qs":data, "key":key,"first":rounds.suggest(items)})
        from design.furniture import make_paper
        books[-1]['paper']=make_paper(code,items)
        if code=='or':
            books[-1]['route']=[FULL,[k for k in ROUTE if k not in FULL]]
        if code == "ph" and len(data)>=100:
            # The old selection file used numbers 1..280. Only accept its key
            # after verifying this exact list of original IDs and sections is intact.
            bynum={q["n"]:q for q in data}
            oldseq=[(q['n'],q['sec']) for q in data if not q['supplement']]
            oldkey=hashlib.sha256(json.dumps(oldseq,ensure_ascii=False).encode()).hexdigest()[:12]
            assert [n for n,_ in oldseq]==list(range(1,281)) and oldkey=='a7625202d767'
            books[-1].update(prevKey=oldkey,supp=[q['n'] for q in data if q['supplement']])
            ph=json.loads((HERE/"ph.json").read_text("utf-8"))
            sets=[[int(t) for t in line.split(", ")] for line in re.findall(r"卷　`([0-9, ]+)`",ph["intro"])]
            assert len(sets)==4 and all(len(x)==25 for x in sets)
            assert sorted(sum(sets,[]))==list(range(1,101))
            for ns in sets:
                assert [sum(ph["items"][n-1]["form"]==k for n in ns) for k in ["选择","填空","计算"]]==[12,10,3]
            newids={q["old"]:q["n"] for q in data if q["old"]}
            converted=[[newids[n] for n in ls] for ls in sets]
            assert len(set(sum(converted,[])))==100
            full=json.loads((HERE/"fullph.json").read_text("utf8"))
            assert converted==[[int(t) for t in line.split(", ")] for line in re.findall(r"卷　.([0-9, ]+).",full["intro"])]
            expected=[(2,3,1),(1,0,0),(3,2,0),(4,1,0),(2,2,1),(0,2,1)]
            for ls in converted:
                for ch,tup in enumerate(expected,13):
                    assert tuple(sum(bynum[i]['chap'].startswith('第'+str(ch)+'章') and bynum[i]['form']==f for i in ls) for f in ['选择','填空','计算'])==tup
            books[-1]["sets"]=[sorted(ls,key=lambda i:(["选择","填空","计算"].index(bynum[i]["form"]),i)) for ls in converted]
        encoded.append(f'<script type="application/octet-stream" id="src-{code}">'+
                       base64.b64encode(packaged).decode("ascii")+"</script>")
        print(f"{name}: {len(qs)} questions, {len(packaged)/1048576:.2f} MiB", flush=True)
    if not books:
        raise ValueError("没有题库")
    lib = (LIB/"dist/pdf-lib.min.js").read_text("utf-8")
    lib = re.sub(r"(?m)^//# sourceMappingURL=.*$", "", lib)
    license_text = (LIB/"LICENSE.md").read_text("utf-8")
    template = (HERE/"revtemplate.html").read_text("utf-8")
    if all(b['code'] not in ('or','ph','ds') for b in books):
        # Keep the fixed edition byte-identical. New books can open the
        # explanation independently and show the final result afterwards.
        template=template.replace("if(k==='showWhy'&&yes)reveal('showKey',true,false);","")
        template=re.sub(r'(<button [^>]*id="showKey"[^>]*>[^<]*</button>)(<button [^>]*id="showWhy"[^>]*>[^<]*</button>)',r'\2\1',template)
        template=re.sub(r'(?m)^(<div id="key" hidden>.*\n)(<div id="detail" hidden>.*\n<section id="extra".*\n)',r'\2\1',template)
        template=(template.replace('parsed.books.length!==3','parsed.books.length!==books.length')
          .replace('</style>', 'nav{overflow-x:auto;gap:20px;justify-content:flex-start}nav button{flex:none;max-width:95vw;white-space:normal}.leg[hidden],select[hidden]{display:none!important}</style>')
          .replace('请导入本版或上一版打印工具导出的 JSON 文件。','请核对题库版本。补题后可用工具目录内的进度迁移命令。')
          .replace('f.size>2500000','f.size>8000000')
          .replace('例如 2、5、8-12','用逗号或短横线分隔')
          .replace('三科进度','刷题进度').replace('三科的选题','各科选题')
          .replace("supp.hidden=!b.supp;", "supp.hidden=!b.supp;src.hidden=true;$('legacy').parentElement.hidden=true;")
          .replace("+' · '+(q.old?'精简版 '+q.old:q.supplement?'本次补题':'精简版以外')","+' · '+q.topic")
          .replace('已选本册全部 A 题和首页指定的题目','已选全部 A 题和补齐考点的题目')
          .replace('if(b-a>book.qs.length)', 'if(b-a>999)'))
    meta = json.dumps(books, ensure_ascii=False, separators=(",",":")).replace("<","\\u003c")
    text = (template.replace("/*__PDFLIB__*/", "/* pdf-lib\n"+license_text+"\n*/\n"+lib)
            .replace("/*__BOOKS__*/", meta).replace("<!--__PDFS__-->", "\n".join(encoded)))
    output_file.write_text(text, encoding="utf-8")
    print(f"{output_file} ({output_file.stat().st_size / 1048576:.1f} MiB)", flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=HERE/"revretry_input.json")
    parser.add_argument("--output", type=Path, default=ROOT/"outputs"/os.environ.get("STUDY_PDF_FOLDER","精排版")/"二刷选题.html")
    parser.add_argument("--dpi", type=int, default=300)
    options = parser.parse_args()
    if not 144 <= options.dpi <= 450:
        parser.error("dpi must be between 144 and 450")
    build(options.input, options.output, options.dpi)
