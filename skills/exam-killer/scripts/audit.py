"""Validate the delivered bytes, not just generator diagnostics."""
import base64, zlib, math, io
from contextlib import closing
from common import *
from pypdf import PdfReader
import pypdfium2 as pdfium
from PIL import Image, ImageOps, ImageChops
from engine import check_worksheet as worksheet

def pdfcheck(path,ref=None):
    need(path.is_file(),'缺少 '+str(path.name))
    with pdfium.PdfDocument(path) as doc:
        count=len(doc)
        need(count>0 and (ref is None or len(ref)==count),path.name+' 页数不符。')
        for i,page in enumerate(doc):
            label=f'{path.name} 第 {i+1} 页'
            with closing(page),closing(page.render(scale=2))as bmp:
                w,h=page.get_size()
                need(abs(w-595.276)<0.2 and abs(h-841.89)<0.2,label+' 不是 A4。')
                img=bmp.to_pil().convert('RGB')
                r,g,b=img.split()
                need(not ImageChops.difference(r,g).getbbox() and not ImageChops.difference(g,b).getbbox(),label+' 有彩色对象。')
                rect=ImageOps.invert(r).getbbox()
                need(rect and min(rect[0],img.width-rect[2])>=54 and min(rect[1],img.height-rect[3])>=23,label+' 空白或超出安全边距。')
                if ref is not None:
                    with closing(page.render(scale=2,grayscale=True))as gray:
                        need(digest(gray.to_pil().tobytes())==ref[i],label+' 画面与确认版不同。')
        return count

def numbers(path):
    return [int(n)for pg in PdfReader(path).pages for n in re.findall(r'(?m)^\s*(\d{3})\.\s*$',pg.extract_text())]

def in_page_order(path,rows):
    # Read the printed labels, independently of the source and the crop index.
    with pdfium.PdfDocument(path) as doc:
        for i,page in enumerate(doc,1):
            with closing(page),closing(page.get_textpage()) as text:
                labels=[int(n) for n in re.findall(r'(?m)^\s*([0-9]{3})\.(?!\d)',text.get_text_bounded())]
            expected=[r['n'] for r in rows if r['page']==i]
            if labels!=expected:
                # An option or formula can start with a decimal or share a text line.
                labels=[int(n)for n in re.findall(r'(?m)^\s*(\d{3})\.\s*$',PdfReader(path).pages[i-1].extract_text())]
            need(labels==expected,f'{path.name} 第 {i} 页题号或顺序与版面记录不符。')

def checklist(path,groups,fixed):
    reader=PdfReader(path)
    allnums={k:[]for k in groups}
    for i,page in enumerate(reader.pages,1):
        text=page.extract_text()
        head=text.splitlines()[0].strip()
        match=[c for c,unit in groups.items()if head==unit['name']]
        need(len(match)==1,f'勾题单第 {i} 页无法确定课程。')
        c=match[0]
        nums=[int(n)for n in re.findall(r'(?m)^([0-9]{3})\s*$',text)]
        need(nums,f'勾题单第 {i} 页未读到题号。')
        allnums[c].extend(nums)
    for c,unit in groups.items():
        expected=[q['n']for q in unit['items']]
        got=allnums[c]
        need(sorted(got)==sorted(expected) if fixed else got==expected,unit['name']+' 勾题单题号缺失、重复或次序有误。')

def verify_rule_lines(pdf,items,labels):
    expected={z['n']:z.get('rows',0)for z in items}
    if not any(expected.values()):return 0
    n=0
    for pn,pg in enumerate(PdfReader(pdf).pages,1):
        onpage=[int(z['id'][:-1])for z in labels if z['page']==pn]
        stream=pg.get_contents().get_data()
        ys=[float(k)for k in re.findall(rb'\.785 G\s+n 78 ([\d.]+) m 548 \1 l S',stream)]
        need(len(ys)==sum(expected[k]for k in onpage),f'{pdf.name} 第 {pn} 页横线数不符。')
        n+=len(ys)
        for k in onpage:
            block,ys=ys[:expected[k]],ys[expected[k]:]
            need(all(abs((u-v)*25.4/72-7.6)<.003 for u,v in zip(block,block[1:])),f'{pdf.name} {k:03d} 横线间距不符。')
    return n

def parse_selector(path):
    tree=path.read_text('utf8')
    need('const books=' in tree and not re.search(r'<(?:script|link|img)\b[^>]*(?:src|href)\s*=\s*["\'](?:https?:)?//',tree,re.I),'二刷文件缺少题库，或依赖网络资源。')
    groups=json.JSONDecoder().raw_decode(tree.split('const books=',1)[1])[0]
    blobs={k:base64.b64decode(v,validate=True) for k,v in re.findall(r'<script type="application/octet-stream" id="src-([^"]+)">([^<]+)</script>',tree)}
    need(len(groups)==len({b['code'] for b in groups}) and len(blobs)==len(groups)*2,'二刷课程重复或缺少题面、答案切片。')
    return {b['code']:b for b in groups},blobs

def crop_compare(path,blob,refs,questions,answer):
    """Re-render each real page once. Compare every embedded pixel to its origin."""
    with pdfium.PdfDocument(path) as doc, pdfium.PdfDocument(blob) as sliced:
        need(len(sliced)==len(refs)==len(questions),path.name+' 二刷裁片数量不符。')
        prev=None
        for i,(q,ref) in enumerate(zip(questions,refs)):
            obj=q['answer'] if answer else q
            label=f"{path.name} {ref['n']:03d}"
            need(obj['n']==q['n']==ref['n'] and obj['i']==i and ref['page']==q['apage' if answer else 'page'],label+' 二刷索引、页码或题号不符。')
            need(abs(float(ref['space'])-obj['space'])<.01 and obj['h']+obj['space']*72/25.4<717.9,label+' 二刷 A4 排不下。')
            need(abs(obj['h']-ref['bottom']+ref['top'])<.01,label+' 裁切范围不符。')
            if ref['page']!=prev:
                prev=ref['page']
                with closing(doc[prev-1])as page,closing(page.render(scale=300/72,grayscale=True))as bmp:
                    im=bmp.to_pil().convert('L').copy()
                    sx=im.width/page.get_width();sy=im.height/page.get_height()
            iw,ih,pos,length=obj['img']
            rect=(math.floor(38*sx),math.floor(ref['top']*sy),math.ceil(557*sx),math.ceil(ref['bottom']*sy))
            cut=im.crop(rect)
            need(cut.size==(iw,ih)and cut.getextrema()[0]<249,label+' 裁切的宽高不符或内容为空。')
            data=zlib.decompress(blob[pos:pos+length])
            need(len(data)==(iw+1)*ih and not any(data[::iw+1]),label+' 图像压缩格式无效。')
            # Strip the zero filter prefix on each row. Keep the test independent
            # of the function that originally compressed the crop.
            image=Image.frombytes('L',(iw+1,ih),data).crop((1,0,iw+1,ih))
            need(ImageChops.difference(cut,image).getbbox() is None,label+' 裁片与印刷原页不符。')
            with closing(sliced[i])as sp:
                need(abs(sp.get_height()-obj['h'])<.02 and abs(sp.get_width()-519)<.02,label+' 内嵌 PDF 尺寸不符。')

def validate_selector(unit,b,base):
    name=unit['name'];qs=b['qs'];ids=[z['n'] for z in unit['items']]
    need(b['name']==name and b['key']==unit['key'],name+' 二刷版本不对应。')
    need([q['n']for q in qs]==ids,name+' 二刷顺序有变化。')
    need(set(b['first'])<=set(ids) and len(set(b['first']))==len(b['first']),name+' 首轮题号错误。')
    need({z['n'] for z in qs if z['rank']=='A'}<=set(b['first']),name+' 首轮遗漏了基础题。')
    need({q['topic']for q in qs}=={q['topic']for q in qs if q['n']in b['first']},name+' 首轮缺少考点。')
    if base is not None:
        contract=base['题目'][b['code']]
        need(b['first']==contract['首轮'] and [[z['n'],z['page'],z['apage'],z['space']]for z in qs]==contract['题页答页留白'],name+' 首轮、页码或留白发生变化。')
    for q,src in zip(qs,unit['items']):
        msg=f"{name} {src['n']:03d}"
        for key in ('n','rank','chap','sec','form','topic','old','src','hint'):
            need(q[key]==src[key],msg+' 元数据不同 '+key)
        need(q['readQ'] and q['readA'] and q['why'].strip() and 'katex-error' not in q['why']and 'FORMULATOKEN' not in q['why'],msg+' 手机题面、答案或解析缺失。')
        need(q['sec'] in b['paper'] and set(q['rel'])<=set(ids) and q['n']not in q['rel'],msg+' 二刷导航或同考点链接错误。')
        if base is None:
            need(q['rel']==src['related'],msg+' 关联题顺序不符。')
            if 'training' in src:need(q.get('training')==src['training'],msg+' 全练标记不一致。')
            if src.get('diagram'):need('data:image/png' in q['readQ'],msg+' 题图缺失。')
    if b['code']=='ph':
        need(len(b.get('sets',[]))==4 and len(set(sum(b['sets'],[])))==100,'大物四套卷的题数或重复题有误。')
        need(len(b['supp'])==14 and sorted(b['supp'])==list(range(281,295)),'大物补题号有误。')
        ch=[q for q in qs if q['chap'].startswith('第14章')]
        need([q['n']for q in ch]==[53,54,281,282,55,56] and all((q['form'],q['page'],q['apage'])==('选择',16,4)for q in ch),'大物第 14 章顺序、题型或页码不符。')

def validate_books(stage,info,base=None):
    books=stage/'成品';audit=stage/'核验'
    source=info['groups']
    stats={'页数':{},'横线':0,'题数':0,'裁片':0,'首轮':{}}
    if base:
        expected=base['文件']
        need(set(expected)=={f.relative_to(books).as_posix()for f in books.rglob('*')if f.is_file()},'公开样例文件列表不正确。')
    groups,blobs=parse_selector(books/'二刷选题.html')
    need(list(groups)==list(source),'二刷的科目列表或顺序有误。')
    for path in sorted(books.rglob('*.pdf')):
        name=path.relative_to(books).as_posix()
        stats['页数'][path.name]=pdfcheck(path,base['页面'][name] if base else None)
    checklist(books/'二刷勾题单.pdf',source,base is not None)
    for c,unit in source.items():
        name=unit['name'];items=unit['items'];nums=[q['n'] for q in items]
        stats['题数']+=len(items)
        b=groups[c]
        validate_selector(unit,b,base)
        stats['首轮'][name]=len(b['first'])
        md=(books/name/('03_'+name+'_解析册.md')).read_text('utf8')
        labels=[int(n)for n in re.findall(r'<a id="q(\d{3})"></a>',md)]
        need(nums==labels and all(int(n)in nums for n in re.findall(r'\]\(#q(\d+)\)',md)),name+' 解析册题号、顺序或链接不符。')
        for q in b['qs']:
            text=f"习题册 p.{q['page']}　·　答案册 p.{q['apage']}"
            start=md.index(f"""<a id="q{q['n']:03d}"></a>""")
            need(text in md[start:start+500],name+f" {q['n']:03d} 解析册页码错位。")
        for k,post in [('q','retry'),('a','key')]:
            ans=k=='a'
            layout=load(audit/f'rev{c}_{k}_layout.json')
            doc=load(audit/f'rev{c}_{post}.json')
            rows=doc['questions'];file=real_file(stage,doc['file'])
            need(file.parent==books/name and file.name.startswith('02_' if ans else '01_'),name+' 题答册文件不对应。')
            need([(int(z['id'][:-1]),z['page']) for z in layout['questions']]==[(t['n'],t['page']) for t in rows] and [r['n']for r in rows]==nums,name+' 排版清单错位。')
            if not base and info['cfg'].get('编号方式')=='按书序':
                expected=list(range(1,len(items)+1))
                in_page_order(file,rows)
                need(nums==expected,file.name+' 正文题号必须按页内阅读顺序从 001 连续递增。请重查筛选与版序。')
                if not ans:
                    order=[(r['page'],r['top']) for r in rows]
                    need(order==sorted(order) and len(set(order))==len(order),file.name+' 题目位置与册号顺序不一致。')
                    ids=load(audit/'源号与册号.json').get(c)
                    need(ids==[{'源号':q['source_n'],'册号':q['n']} for q in items],name+' 题号对照与成品不符。')
            count,err=worksheet.check(file,layout)
            need(not err,file.name+'　'+'　'.join(err[:6]))
            need(count==stats['页数'][file.name],name+' 阅读器之间页数不符。')
            if not ans:
                stats['横线']+=verify_rule_lines(file,items,layout['questions'])
            crop_compare(file,blobs[c+('-key'if ans else '')],rows,b['qs'],ans)
            stats['裁片']+=len(rows)
        print(f"  {name}　{len(nums)} 题，逐题题答、页码与二刷裁片一致。",flush=True)
    if base:
        compare(base['文件'],manifest(books),'公开样例成品')
    stats['总页数']=sum(stats['页数'].values())
    return stats
