"""Carry marks across a change in coverage while isolating edits in meaning."""
from common import *
def meta(path):
    version=path/'核验/版本.json'
    key=load(path/'核验/文件指纹.json').get('核验/版本.json')
    need(key and key==sha(version),'版本记录已被修改，请使用原始版本文件夹。')
    info=load(version).get('info')
    need(info and not info['draft'],'请选择整套正式版文件夹。')
    return info['groups']

def transfer(old,new,src):
    need(src.get('version')=='review-2026.2' and isinstance(src.get('books'),list),'请用网页导出的进度文件。')
    prior={row['code']:row for row in src['books']}
    need(set(prior)==set(old) and len(prior)==len(src['books']),'进度与旧版课程不匹配。')
    booklist=[];report=[];shared=0
    for code,b in old.items():
        rec=prior[code]
        need(rec['key']==b['key'],b['name']+' 的进度来自另一个版本，请核对旧版目录。')
        known={q['n']:q for q in b['items']}
        need(isinstance(rec['s'],list) and all(type(n)==int and n in known for n in rec['s']) and len(set(rec['s']))==len(rec['s']),'选题号超出旧版范围。')
        for t in ['f','notes']:
            need(isinstance(rec[t],dict) and all(str(int(n))==n and int(n)in known for n in rec[t]),'标记中存在未知题号。')
        need(all(x in ('w','u','m')for x in rec['f'].values())and all(isinstance(v,str) and len(v)<=500 for v in rec['notes'].values()),'标记或笔记内容格式有误。')
        need(type(rec['seed'])==int and 0<=rec['seed']<=4294967295 and rec['order']in ('random','num','sec'),'出题顺序格式有误。')
        if code in new:
            def unchanged(q):
                before=known.get(q['n'])
                if not before or new[code]['name']!=b['name']:return False
                if before['stamp']==q['stamp']:return True
                return bool(before.get('attempt_stamp') and before['attempt_stamp']==q.get('attempt_stamp'))
            keep={q['n'] for q in new[code]['items'] if unchanged(q)}
            shared+=len(keep)
            record=dict(code=code,key=new[code]['key'],seed=rec['seed'],order=rec['order'],
                        s=[n for n in rec['s']if n in keep],f={k:v for k,v in rec['f'].items()if int(k)in keep},
                        notes={k:v for k,v in rec['notes'].items()if int(k)in keep})
            booklist.append(record)
        else:keep=set()
        used=set(rec['s'])|set(map(int,rec['f']))|set(map(int,rec['notes']))
        dropped=used-keep
        report.append(f"## {b['name']}\n\n沿用 {len(keep&used)} 题的记录。")
        if dropped:report.append('以下题号内容发生变化或已移除，记录留在原文件中，请单独核对。\n\n'+'、'.join(f'{x:03d}'for x in sorted(dropped)))
    need(shared,'两个版本间没有内容一致的原题。没有生成空进度。')
    for code,b in new.items():
        if code not in prior:booklist.append(dict(code=code,key=b['key'],seed=1,order='sec',s=[],f={},notes={}))
    active=src['active'] if src['active']in new else next(iter(new))
    return dict(version='review-2026.2',saved=datetime.now().astimezone().isoformat(),active=active,books=booklist),report

def migrate(old,new,progress,dr):
    need(progress.stat().st_size<=8_000_000,'文件过大，请选择网页导出的进度 JSON。')
    result,report=transfer(meta(old),meta(new),load(progress))
    with batch(dr)as(_,stage):
        save(stage/'新版进度.json',result)
        txt(stage/'迁移说明.md','# 二刷进度迁移\n\n保留科目、题号、题型、题干、选项、附图及答案未变的记录。仅补充提示、解析或出处不清空进度。新增题从空白开始。原文件未改动。\n\n'+'\n\n'.join(report))
        return publish(stage,dr,'二刷进度迁移')
