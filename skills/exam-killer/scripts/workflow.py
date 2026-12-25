"""User-facing workflow. All final versions are published in new folders."""
from common import *
from build import collect,pack_render,pack,store_plan,problems,materialize,print_files,receipt
from audit import validate_books, pdfcheck, numbers

def proof(cfg,data,draft=False):
    fixed=cfg['模式']=='定稿复现'
    if fixed:
        from engine.edition import RULES
    groups={}
    for c,name in cfg['课程'].items():
        items=[]
        for t in data[c]['items']:
            one={k:t[k] for k in ('n','rank','chap','sec','form','topic','old','src','hint','related')}
            one['rows']=RULES.get(t['n'],0) if c=='or' else t.get('rows',0)
            one['diagram']=bool(t.get('diagram'))
            if 'source_n' in t:one['source_n']=t['source_n']
            if 'training' in t:one['training']=t['training']
            one['stamp']=t.get('stamp',signature(t))
            one['attempt_stamp']=t.get('attempt_stamp',one['stamp'])
            items.append(one)
        groups[c]=dict(name=name,items=items,key=data[c]['key'])
    return dict(tool=RELEASE,cfg=cfg,groups=groups,draft=draft,issues=problems(data))

def fixed_data(cfg):
    if cfg['模式']!='定稿复现':return None
    need(sha(LOCK/'定稿指纹.json')==APPROVED,'原版指纹已变化，无法验证三科。')
    return load(LOCK/'定稿指纹.json')

def verify_shop(stage,cfg,stats,base,expected):
    files=print_files(stage/'成品',cfg['课程'])
    shadow={k:sha(f)for k,f in files.items()}
    if base is not None:
        compare(base['店用文件'],shadow,'打印店文件')
    names=[p.name for p in (stage/'打印店').iterdir()]
    expected_name=f'仅打印_{len(files)}个PDF.zip'
    need(set(names)=={'发给老板.txt',expected_name},'打印店文件夹应只含一个压缩包和一份文字说明。')
    verify_zip(stage/'打印店'/expected_name,shadow)
    calculated=receipt(files,cfg['打印'],stats['页数'])
    need(calculated==expected,'用纸明细与各册实际页数不符。')
    if base:need((calculated['文件数'],calculated['印面'],calculated['纸张'])==(7,338,175),'三科印量与定稿不符。')

def summary(stage,info,stats,shop):
    cfg=info['cfg'];fixed=cfg['模式']=='定稿复现'
    title=cfg['名称']+(' · 预览，未打包送印' if info['draft'] else ' · 生成与验收')
    lines=['# '+title,'',f"已检查 {stats['题数']} 道题、{stats['总页数']} 页 PDF、{stats['裁片']} 张二刷题答切片。",'',
           '| 课程 | 入册 | 首轮 | 习题页 | 答案页 |','|---|---:|---:|---:|---:|']
    for c,group in info['groups'].items():
        n=group['name']
        lines.append(f"| {n} | {len(group['items'])} | {stats['首轮'][n]} | {stats['页数']['01_'+n+'_习题册.pdf']} | {stats['页数']['02_'+n+'_答案册.pdf']} |")
    lines+=['','## 验证范围','',
            '逐页渲染检查 A4、黑白、页边、题号、填答括号、最少留白和目录跳转。按排版位置核对每张二刷切片与 300 dpi 原页。另查解析册锚点、页码、勾题单和首轮覆盖。']
    if stats['横线']:lines.append(f"逐页检查了 {stats['横线']} 条浅灰作答横线，行距 7.6 毫米。")
    if fixed:
        lines+=['','三科 12 件成品逐件与样例比对，同时在 144 dpi 下逐页比较灰度画面。共 189 页，含 185 页主册和 4 页勾题单。本次复现仅比对版本和排版。']
    else:
        lines+=['','复核表只证明登记了当前版本的独立结果和核对依据。单选答案另做字母比对。其余题目中的推理、单位、图意和原件含义，仍由编题者逐题判断。']
    if info['issues']:
        lines+=['','## 仍需处理','']+['- '+s for s in info['issues']]
    if shop:
        lines+=['','## 送印','',f"只发“打印店”内的压缩包和文字。已重新读取包内 {shop['文件数']} 个 PDF，逐一与主册比对。共 {shop['印面']} 个印面，预计 {shop['纸张']} 张纸。"]
    lines+=['','本次按文件内容验收。网页操作、实物打印和学科答案的人工复核需看对应的独立检查记录。']
    txt(stage/'核验/验收结果.md','\n'.join(lines))
    save(stage/'核验/版本.json',dict(info=info,stats=stats,shop=shop))

def seal(stage):
    save(stage/'核验/文件指纹.json',manifest(stage))
def confirm_inputs(p,cfg,units,stock):
    need(settings(p)==cfg,'生成时项目配置有变动。请重新运行。')
    if cfg['模式']!='定稿复现':
        new,files=collect(p,cfg)
        need(files==stock and units==new,'生成期间题源或复核记录有变，未同时发布两个版本，请重试。')
def build(p,dr,draft=False):
    cfg=settings(p);units,stock=collect(p,cfg)
    issues=problems(units)
    if issues and not draft:
        raise Stop(f'有 {len(issues)} 项待核对。可先用“预览”检查版面，或用“独立复算”生成无答案题面。\n'+'\n'.join(issues[:6]))
    base=fixed_data(cfg)
    info=proof(cfg,units,draft)
    with batch(dr)as(tmp,stage):
        books=pack_render(p,cfg,units,tmp,stage)
        store_plan(p,cfg,units,stock,stage/'核验')
        print('逐页检查版面，逐题比对两册、解析、勾题单和二刷切片。',flush=True)
        stats=validate_books(stage,info,base)
        shop=None
        if not draft:
            shop=pack(books,stage,cfg,stats['页数'])
            verify_shop(stage,cfg,stats,base,shop)
        else:
            txt(stage/'预览_不送印.txt','本目录用于试排。待核对清单见“核验/验收结果.md”。确认完后用正式生成。')
        if not base:
            snapshot(p,cfg,stage/'核验/题源快照')
        confirm_inputs(p,cfg,units,stock)
        summary(stage,info,stats,shop)
        seal(stage)
        print(f"已核对 {stats['题数']} 道题和 {stats['裁片']} 张二刷裁片。",flush=True)
        return publish(stage,dr,cfg['名称']+('_预览' if draft else '_正式'))

def verify(stage):
    stage=stage.resolve()
    need((stage/'核验/文件指纹.json').exists(),'请选择“生成结果”下面的一次正式版、预览版或二刷版目录。')
    compare(load(stage/'核验/文件指纹.json'),manifest(stage,{'核验/文件指纹.json'}),'版本中文件')
    saved=load(stage/'核验/版本.json')
    if 'reprint' in saved:
        return test_pair(stage,saved['reprint'])
    info=saved['info'];cfg=info['cfg']
    base=fixed_data(cfg)
    stats=validate_books(stage,info,base)
    need(stats==saved['stats'],'排版统计与记录不同。')
    if not info['draft']:
        verify_shop(stage,cfg,stats,base,saved['shop'])
    else:need(not (stage/'打印店').exists(),'预览版内混入了打印店目录。')
    return stats


def progress_ids(file,c,unit,mode):
    need(file.is_file() and file.stat().st_size<=8_000_000,'找不到进度文件或文件太大，请选择本工具导出的 JSON。')
    data=load(file)
    need(isinstance(data,dict) and data.get('version')=='review-2026.2' and isinstance(data.get('books'),list),'请使用二刷网页导出的进度 JSON。')
    matches=[x for x in data['books']if isinstance(x,dict)and x.get('code')==c]
    need(len(matches)==1,'进度里缺少所选课程或有重复课程。')
    entry=matches[0]
    older=c=='ph'and entry.get('key')=='a7625202d767'
    need(entry.get('key')==unit['key']or older,'进度来自不同题库版本，请先核对科目和题号。')
    available={z['n'] for z in unit['items']if not older or not z.get('supplement')}
    sel=entry.get('s');flags=entry.get('f')
    need(isinstance(sel,list) and all(type(n)==int and n in available for n in sel) and len(sel)==len(set(sel)),'进度里的已选题号越界或重复。')
    need(isinstance(flags,dict)and all(re.fullmatch(r'[1-9]\d{0,2}',k) and int(k)in available and v in ('w','u','m')for k,v in flags.items()),'进度里的标记或题号无效。')
    need(mode in ('错题','不稳','错题和不稳','已选'),'进度范围应为错题、不稳、错题和不稳或已选。')
    if mode=='已选':return set(sel)
    flags_allowed={'错题':'w','不稳':'u','错题和不稳':'wu'}[mode]
    return {int(k)for k,v in flags.items()if v in flags_allowed}

def test_pair(stage,ref):
    result={}
    for k in ('习题册','答案册'):
        path=stage/'成品'/ref[k]
        need(path.parent.resolve()==(stage/'成品').resolve(),'二刷文件应在成品目录内。')
        result[k]=pdfcheck(path)
        need(numbers(path)==ref['题号'],k+' 二刷题号与选择不一致。')
    return result
def reprint(p,dr,course,raw='',legacy=False,progress=None,mode='错题和不稳'):
    cfg=settings(p);units,stock=collect(p,cfg)
    code=choose_course(cfg,course);name=cfg['课程'][code];unit=units[code]
    need(not legacy or cfg['模式']=='定稿复现','新课没有精简版题号。')
    need(not progress or (not raw and not legacy),'进度文件、精简题号和直接输入只能选一种。')
    if progress:ids=progress_ids(progress,code,unit,mode)
    else:
        lookup={t['old' if legacy else 'n']:t['n']for t in unit['items'] if not legacy or t.get('old')}
        ids={lookup[k]for k in parse_ids(raw,lookup)}
    selected=[z for z in unit['items']if z['n']in ids]
    need(selected,'没有符合要求的题目，没有生成空白册。')
    need(all(t.get('review','记录齐全')=='记录齐全' for t in selected),'选中的题含未复核的改动。先预览、复核，防止重印错版。')
    nums=[t['n']for t in selected]
    with batch(dr)as(tmp,stage):
        # Any prefix conversion was completed above, so a legacy number cannot be applied twice.
        partial={code:unit}
        local=dict(cfg,课程={code:name})
        d,books=materialize(p,local,partial,tmp,stage,(code,','.join(map(str,nums))))
        ref={'课程':name,'版本':unit['key'],'题号':nums,'习题册':f'01_{name}_二刷习题册.pdf','答案册':f'02_{name}_二刷答案册.pdf'}
        result=test_pair(stage,ref)
        txt(stage/'核验/二刷题号.txt',name+f"　{len(nums)} 题，习题 {result['习题册']} 页，答案 {result['答案册']} 页。\n"+'、'.join(f'{n:03d}'for n in nums))
        save(stage/'核验/版本.json',dict(reprint=ref))
        seal(stage)
        print(f"{name}　{len(nums)} 道二刷题和答案均已核对。")
        return publish(stage,dr,name+'_二刷')


def snapshot(p,cfg,root):
    # Capture editable inputs only, not textbooks, students' answers or learning records.
    root.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(p/'项目.json',root/'项目.json')
    for c in cfg['课程']:
        for key in (f'{c}.json',f'{c}.复核.json'):
            f=p/key
            if f.is_file():shutil.copyfile(f,root/key)
        for z in load(root/f'{c}.json')['题目']:
            if z.get('附图') and z.get('去向','入册')=='入册':
                ref=z['附图']
                src=real_file(p/'附图',ref)
                target=root/'附图'/ref
                target.parent.mkdir(parents=True,exist_ok=True)
                if not target.exists():shutil.copyfile(src,target)
