
"""Stage only the material explicitly selected for this task. Never execute its contents."""
from __future__ import annotations
import os
import re
import shutil
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from pypdf import PdfReader

from common import DEFAULT, PROJECTS, Stop, need, safe_name, save, sha, txt
from materials import document, inventory

SUPPORTED=set(('.pdf .docx .pptx .doc .ppt .xls .xlsx .csv .txt .md .rtf .epub .tex '
               '.mp3 .m4a .wav .mp4 .aac .flac .srt .vtt .jpg .jpeg .png .webp .bmp '
               '.tif .tiff .heic .odt .odp').split())
CATEGORIES={
    '范围与题型':r'考纲|考试大纲|复习大纲|考试范围|期末范围|考试说明|考试题型|分值|复习范围|考试重点|最后一[节课]|划重点|题型|复习提纲|不考|必考',
    '课上内容':r'课件|教材|讲义|课本|课后|授课|课堂|课程大纲|笔记|第[零一二三四五六七八九十百\d ]+[章节讲]|chapter\s*\d|ch\s*\d',
    '练习题源':r'作业|试卷|考试卷|卷子|例题|真题|习题|练习|回忆|模拟题|题库|样卷|练习册|期[中末]题|题目|思考题',
    '答案和讲解':r'答案|解答|解题|题解|解析|批改|评分标准|解法',
}
HINTS={
    '范围与题型':'一张划重点截图、分值表，或直接说考哪几章。有课件也能按已讲章节出练习，题型和分值不冒充考试要求。',
    '课上内容':'课件、教材对应章、课堂笔记任选一种。有完整试题时可以先按卷面顺序编。',
    '练习题源':'作业、课后题、往年卷、老师例题任选。有范围和讲义时可自编题，并标出依据。',
    '答案和讲解':'有老师答案、批改或讲评可用来比对。没有就独立求解，拿不准的题暂缓收录。',
}
SKIP={'node_modules','__pycache__','生成结果','打印店','核验','成品','入库材料备份','__MACOSX'}
PACKED={'.zip','.7z','.rar'}

def is_link(path):
    return path.is_symlink() or getattr(path,'is_junction',lambda:False)() or (
        os.name=='nt' and bool(getattr(path.lstat(),'st_file_attributes',0)&1024))

def scan_sources(raw):
    """Never follow symlinks, descend into other projects, or walk an entire volume."""
    picked=[]
    skipped=Counter()
    for value in raw:
        path=Path(value).expanduser()
        need(path.exists() and not is_link(path),f'找不到材料或该入口是链接，请直接选原件。{value}')
        path=path.resolve()
        need(path.parent!=path and path!=Path.home(), '请指定某门课的文件或文件夹。')
        if path.is_file():
            files=[path]
        else:
            files=[]
            for base,dirs,names in os.walk(path,followlinks=False):
                d=Path(base)
                dirs[:]=sorted(x for x in dirs if not x.startswith('.') and x not in SKIP
                               and not is_link(d/x) and not (d/x/'项目.json').exists())
                files.extend(d/name for name in sorted(names))
        for file in files:
            if file.name.startswith(('.','~$')) or not file.is_file() or is_link(file):
                continue
            ext=file.suffix.lower()
            if ext not in SUPPORTED:
                skipped[ext if ext in PACKED else '其他格式']+=1
                continue
            if not file.stat().st_size:
                skipped['空文件']+=1
                continue
            ref=file.relative_to(path).as_posix() if path.is_dir() else file.name
            if len(raw)>1 and path.is_dir():ref=path.name+'/'+ref
            picked.append((file,ref))
    return picked,skipped

def _xml(z,ref):
    need(z.getinfo(ref).file_size<32_000_000,'Office 文本过大，请分章读原件。')
    data=z.read(ref)
    need(b'<!ENTITY' not in data and b'<!DOCTYPE' not in data,'请用只读预览核对这份文档。')
    node=ET.fromstring(data)
    for par in node.iter():
        if par.tag.endswith('}p'):
            text=''.join(t.text or '' for t in par.iter() if t.tag.endswith('}t')).strip()
            if text:yield text

def source_text(f):
    ext=f.suffix.lower()
    if ext=='.pdf':
        with f.open('rb') as fd:
            pdf=PdfReader(fd)
            for number,page in enumerate(pdf.pages,1):
                try:content=page.extract_text() or ''
                except Exception:content=''
                yield f'第 {number} 页',content
    elif ext in ('.pptx','.docx'):
        with zipfile.ZipFile(f) as z:
            if ext=='.docx':
                yield '正文','\n'.join(_xml(z,'word/document.xml'))
            else:
                # Presentation order is not always slide1, slide2, ... after editing.
                from posixpath import normpath
                rels=ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
                ids={r.get('Id'):r.get('Target','') for r in rels if r.get('TargetMode')!='External'}
                manifest=ET.fromstring(z.read('ppt/presentation.xml'))
                for i,s in enumerate(manifest.findall('.//{*}sldIdLst/{*}sldId'),1):
                    key=next(v for k,v in s.attrib.items() if k.endswith('}id'))
                    item=ids[key]
                    ref=normpath('ppt/'+item) if not item.startswith('/') else item[1:]
                    need(re.fullmatch(r'ppt/slides/slide\d+\.xml',ref),'请在原课件查看页序。')
                    yield f'第 {i} 张','\n'.join(_xml(z,ref))
    elif ext in {'.txt','.csv','.md','.srt','.vtt','.tex'}:
        raw=f.read_bytes()
        for encoding in ['utf-8-sig','gb18030','utf-16']:
            try:
                yield '正文',raw.decode(encoding)
                break
            except UnicodeDecodeError:continue

def digest_page(path,row,seq,dest):
    fragments=[];sparse=[];short=[]
    try:
        for n,(label,content) in enumerate(source_text(path),1):
            content=content.replace('\x00','').strip()
            if not content or (path.suffix.lower()=='.pdf' and len(content)<18):
                sparse.append(n)
            if content:
                fragments.append(f'## {label}\n\n'+content)
                if sum(map(len,short))<50000:short.append(content[:5000])
    except Exception as exc:
        row['转录提示']='转录未完成，请看原件。'+type(exc).__name__
    if fragments:
        row['文字索引']=f'文字索引/{seq:04d}.md'
        txt(dest/row['文字索引'],'# '+row['文件']+'\n\n原材料摘录，仅作检索。图形、公式和范围以原件为准。\n\n'+'\n\n'.join(fragments))
    else:
        row.setdefault('转录提示','需看原图、原文或听录音，未凭文件名判断内容。')
    if sparse:row['少字页']=sparse
    text=row['文件']+'\n'+'\n'.join(short)
    row['可能用途']=[cat for cat,rx in CATEGORIES.items() if re.search(rx,text,re.I)]
    if path.suffix.lower() in ('.ppt','.pptx') and '课上内容' not in row['可能用途']:
        row['可能用途'].append('课上内容')

def describe(rows,skipped,duplicates):
    lines=['# 开始编题前','',f'入库 {len(rows)} 份材料，按内容合并 {duplicates} 份重复件。原件未改动。',
           '下面是按文件名和文字初筛的线索，编题时还要回看原页。一份材料可以同时满足几项。','']
    for key,hint in HINTS.items():
        choices=[row['文件'] for row in rows if key in row['可能用途']]
        lines.append(f'**{key}**　'+('、'.join(choices[:4])+(' 等' if len(choices)>4 else '') if choices else '尚未识别到。'+hint))
        lines.append('')
    if skipped:
        lines+=['未收录　'+'、'.join(f'{k} {v} 份' for k,v in skipped.items())+'。压缩包请先在单独目录检查并解压。','']
    for row in rows:
        flags=[]
        if row.get('少字页'):
            pages=row['少字页']
            flags.append('文字较少，回看第 '+ '、'.join(map(str,pages[:12]))+(' 等' if len(pages)>12 else '')+' 页')
        if row.get('转录提示'):flags.append(row['转录提示'])
        if flags:lines.append('- '+row['文件']+'　'+'。'.join(flags))
    return '\n'.join(lines)+'\n\n'+document(rows)

def start(courses,sources,root=None,name=None):
    courses=[safe_name(x,14) for x in courses]
    need(courses and len({c.casefold() for c in courses})==len(courses),'请给出各科名称，同名课请区分。')
    title=safe_name(name or (courses[0] if len(courses)==1 else '多科题库'))
    need(title!='公开样例','公开样例为内置样例，请另取项目名。')
    folder=(Path(root) if root else PROJECTS).resolve()
    target=folder/title
    need(not target.exists(),f'已有同名项目，不覆盖。请用 flow 继续处理 {target}，或指定另一个 --name。')
    picked,skipped=scan_sources(sources)
    if not picked:
        why='、'.join(f'{k} {v} 份' for k,v in skipped.items())
        raise Stop('没有可直接读取的材料。'+('跳过 '+why+'。' if why else '')+
                   '压缩包请先检查解压。可以给课件、教材章节、作业或试卷，附上本次范围更好。')
    folder.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder,prefix='.整理-') as temp:
        stage=Path(temp)/title
        inputs=stage/'入库材料'
        inputs.mkdir(parents=True)
        (stage/'附图').mkdir()
        codes={f'c{i:02d}':subject for i,subject in enumerate(courses,1)}
        save(stage/'项目.json',{'名称':title,'模式':'新课','编号方式':'按书序','课程':codes,'打印':DEFAULT})
        for code in codes:save(stage/f'{code}.json',{'范围依据':'待核对','章节':[],'题目':[]})
        used=set()
        for path,ref in picked:
            key=sha(path)
            if key in used:continue
            used.add(key)
            copy=inputs/ref
            need(copy.resolve().is_relative_to(inputs.resolve()) and '\\' not in ref and ':' not in ref,
                 '请先为包含反斜线或冒号的材料另存普通文件名。')
            copy.parent.mkdir(parents=True,exist_ok=True)
            i=1;original=copy
            while copy.exists():
                i+=1;copy=original.with_name(f'{original.stem} ({i}){original.suffix}')
            shutil.copyfile(path,copy)
            need(sha(copy)==key,'拷贝期间文件发生变化。请保存原件后再试。')
        rows=inventory(inputs)
        for seq,row in enumerate(rows,1):digest_page(inputs/row['文件'],row,seq,stage)
        intro=describe(rows,skipped,len(picked)-len(used))
        txt(stage/'资料提示.md',intro)
        save(stage/'资料目录.json',rows)
        need(not target.exists(),'同名项目刚刚创建。请用 flow 继续。')
        stage.rename(target)
    print('\n'.join(intro.splitlines()[:13]))
    print('课程　'+'、'.join(k+' '+v for k,v in codes.items()))
    print('下一步由 Codex 查看资料提示、文字索引及原件，按课写题源。')
    return target
