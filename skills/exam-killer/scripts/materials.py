"""Read-only material inventory. No OCR guesses or execution of embedded content."""
from common import *
from pypdf import PdfReader

def inventory(folder):
    folder=Path(folder).resolve()
    need(folder.name=='入库材料' and folder.is_dir(),'盘点需要一个名为“入库材料”的目录。未扫描其他文件夹。')
    rows=[]
    for path in sorted(folder.rglob('*')):
        if not path.is_file() or path.name.startswith(('~$','.')):continue
        ref=path.relative_to(folder).as_posix()
        real_file(folder,ref)
        ext=path.suffix.lower()
        rec={'文件':ref,'字节':path.stat().st_size,'SHA256':sha(path),'页数':None,'说明':'仅登记文件，内容需人工核对。'}
        try:
            if ext=='.pdf':
                with path.open('rb') as f:
                    doc=PdfReader(f)
                    count=len(doc.pages)
                    sampled=sorted({0,count//2,count-1}) if count else []
                    chars=sum(len((doc.pages[i].extract_text() or '').strip()) for i in sampled)
                    rec.update(页数=count,说明=f'抽查 {len(sampled)} 页，能提取文字。图、公式和题号仍需看原页。' if chars>=20 else '抽查文字很少，请看原页，必要时先识别扫描件。')
            elif ext in ('.pptx','.docx'):
                with zipfile.ZipFile(path) as z:
                    if ext=='.pptx':
                        slides=sum(bool(re.fullmatch(r'ppt/slides/slide\d+\.xml',n)) for n in z.namelist())
                        rec.update(页数=slides,说明='按幻灯片张数登记，核对隐藏页和老师的范围标记。')
                    else:
                        need('word/document.xml' in z.namelist(),'文档缺正文')
                        rec.update(说明='Word 文档请按章节或原题号引用，页码会随排版变化。')
            elif ext in {'.txt','.md','.csv','.json'}:
                rec.update(说明='文本材料，请用小节或原题号定位。')
            elif ext in {'.mp3','.wav','.m4a','.aac','.mp4'}:
                rec.update(说明='录音或视频请记录原话时间点，转写后回听。')
            elif ext in {'.jpg','.png','.jpeg','.webp'}:
                rec.update(说明='图片请人工核对题面、图标注和上下标。')
        except Exception as exc:
            rec['说明']='解析失败，需检查原件。'+type(exc).__name__
            rec['异常']=True
        rows.append(rec)
    return rows

def document(rows):
    result=['# 入库材料盘点',f'共 {len(rows)} 个文件。页数为空的材料请按题号、小节或时间点定位。','| 文件 | 页数 | 说明 |','|---|---:|---|']
    seen={}
    for r in rows:
        sha1=r['SHA256']
        note=r['说明']
        if sha1 in seen:note+=' 内容同 '+seen[sha1]+'，不要重复计题。'
        seen.setdefault(sha1,r['文件'])
        result.append('| '+r['文件'].replace('|','｜')+' | '+str(r['页数'] if r['页数'] is not None else '—')+' | '+note.replace('|','｜')+' |')
    if not rows:result.append('\n目前没有材料。将已整理的文件放进此项目的“入库材料”，保留原件。')
    return '\n'.join(result)

def index(p):
    return inventory(p/'入库材料') if (p/'入库材料').is_dir() else []

def create(name,code,root):
    safe_name(name,14)
    need(re.fullmatch('[a-z][a-z0-9_]{0,15}',code) and code not in (*SPECIAL,'constructor','prototype'),'请用小写字母开头的简短代号，例如 prob2。旧科目代号保留。')
    target=(root/name)
    need(not target.exists(),f'目录已存在，保留原项目。请换一个项目名。{target}')
    target.mkdir(parents=True)
    for d in ['入库材料','附图']:(target/d).mkdir()
    save(target/'项目.json',{'名称':name,'模式':'新课','编号方式':'按书序','课程':{code:name},'打印':DEFAULT})
    save(target/f'{code}.json',{'范围依据':'待核对','章节':[],'题目':[]})
    txt(target/'下一步.txt',f'把已确认的课件、考纲和历年题放入“入库材料”，插图放入“附图”。\n把这个目录发给 Codex，说明哪些是本次考试信息，哪些仅供参考。告诉它“帮我编题库”。它会按顺序处理取舍、编题、复核和出册。无需自己填表。')
    return target
