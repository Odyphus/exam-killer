"""Single source for full editions, filtered print pairs, checklists and browser export."""
from common import *
from source import collect,problems,INLINE
from selection import store_plan

def engine(p,cfg,units,temp):
    dest=temp/'engine'
    shutil.copytree(APP/'engine',dest,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    save(dest/'courses.json',cfg['课程'])
    if cfg['模式']=='定稿复现' and 'cx' not in units:
        # Only whitelisted data files ever enter the rendering process.
        for name in load(p/'定稿指纹.json')['输入']:
            if not name.startswith('数据/'):continue
            ref=Path(name).relative_to('数据')
            if ref.name.startswith('revised') and ref.stem[7:] not in units:continue
            need(ref.suffix in ('.json','.png'),'定稿文件类型不符。')
            out=dest/ref;out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p/name,out)
        return dest
    forms={}
    save(dest/'versions.json',{c:unit['key']for c,unit in units.items()})
    for c,u in units.items():
        rows=u['items']
        need(rows,cfg['课程'][c]+' 还没有入册题。')
        save(dest/f'revised{c}.json',dict(items=rows,scope=u['scope']))
        for f,data in u['media'].items():
            (dest/'pic').mkdir(exist_ok=True)
            (dest/'pic'/f).write_bytes(data)
        for item in rows:
            for s in (item['q'],item['a'],*item['opts']):
                for tex in INLINE.findall(s):forms.setdefault(tex,[]).append(f"{cfg['课程'][c]} {item['n']:03d}")
    if forms:
        need(len(forms)<6400,'单次排版公式过多。请按课程分开生成。')
        with zipfile.ZipFile(dest/'vendor/mathjax.zip') as z:
            z.extractall(dest/'mathlib/node_modules')
        save(dest/'formula/list.json',list(forms))
        try:invoke([node(),'formula/compile.cjs'],dest,120)
        except Stop as exc:
            related=[', '.join(v)for k,v in forms.items() if k in str(exc)]
            raise Stop('公式转换失败，请检查 '+('、'.join(related)[:180] or '题面或答案')+'\n'+str(exc))from exc
    return dest

def render(dest,*args):
    return invoke([sys.executable,'-X','utf8','-B','-I','-u',dest/'render.py',*args],dest,600)
def materialize(p,cfg,data,temp,stage,args=()):
    d=engine(p,cfg,data,temp)
    render(d,*args)
    books=temp/'outputs/成品'
    if not args and cfg['模式']=='定稿复现':
        for key in load(p/'定稿指纹.json')['输入']:
            if key.startswith('附件/'):
                shutil.copyfile(p/key,books/Path(key).relative_to('附件'))
    target=stage/'成品'
    books.rename(target)
    return d,target
def print_files(folder,names):
    pairs={}
    for code,name in names.items():
        for k,word in enumerate(['习题册','答案册'],1):
            pairs[word+'/'+name+'_'+word+'.pdf']=folder/name/f'0{k}_{name}_{word}.pdf'
    pairs['勾题单/二刷勾题单.pdf']=folder/'二刷勾题单.pdf'
    return pairs
def receipt(mapping,profile,pages):
    specs=[];sides=0;sheets=0
    for f,p in mapping.items():
        kind=f.split('/')[0]
        length=pages[p.name]
        copies=profile[kind]
        single=kind=='勾题单'
        n=length if single else (length+1)//2
        specs.append({'文件':f,'页':length,'份':copies,'方式':'单面' if single else '双面','张':n*copies})
        sheets+=n*copies;sides+=length*copies
    return dict(文件数=len(mapping),印面=sides,纸张=sheets,明细=specs)
def pack(folder,stage,cfg,pages):
    pairs=print_files(folder,cfg['课程'])
    dest=stage/'打印店';dest.mkdir()
    profile=cfg['打印']
    stats=receipt(pairs,profile,pages)
    q,a,m=[profile[k] for k in ('习题册','答案册','勾题单')]
    total=len(cfg['课程'])
    message=f"""老板您好，压缩包里一共 {len(pairs)} 个 PDF，麻烦按文件夹打印。全部 A4 黑白，原尺寸，每面一页。双面都按长边翻页。

1. 习题册每科 {q} 份，双面，{profile['习题装订']}，共 {q*total} 本。
2. 答案册每科 {a} 份，双面，{profile['答案装订']}，共 {a*total} 本。
3. 二刷勾题单整份印 {m} 套，单面，散页，不装订。

每个文件单独起印，各科和各份分开装订。麻烦先报个总价，谢谢！"""
    txt(dest/'发给老板.txt',message)
    lines=['# 用纸明细',f"按文件分别起印，预计 {stats['印面']} 个印面、{stats['纸张']} 张 A4 纸。未计封面和店内试印。",'','| 文件 | 页数 | 份数 | 方式 | 张数 |','|---|---:|---:|---|---:|']
    for rec in stats['明细']:lines.append('| '+' | '.join(map(str,rec.values()))+' |')
    txt(stage/'核验/用纸明细.md','\n'.join(lines))
    print_zip(pairs,dest/f'仅打印_{len(pairs)}个PDF.zip')
    return stats
def pack_render(p,cfg,units,tmp,stage):
    print('正在排版习题、答案和解析，生成勾题单与离线二刷。',flush=True)
    engine_dir,books=materialize(p,cfg,units,tmp,stage)
    audit_dir=stage/'核验'
    audit_dir.mkdir(exist_ok=True)
    for c in cfg['课程']:
        for kind in ('q','a'):
            f=f'rev{c}_{kind}_layout.json'
            shutil.copyfile(engine_dir/f,audit_dir/f)
        for suffix in ('_retry','_key'):
            f=f'rev{c}{suffix}.json'
            info=load(engine_dir/f)
            info['file']=str(Path(info['file']).relative_to('outputs')).replace('\\','/')
            save(audit_dir/f,info)
    return books
