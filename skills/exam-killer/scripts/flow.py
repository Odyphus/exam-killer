
"""Resume a project after authoring. Never infer a positive review from an answer."""
from pathlib import Path
import os
import shutil
import tempfile

from common import Stop, load, save, txt, need, settings, batch, publish
from source import collect, problems, review_status, ledger
from selection import blind, store_plan
from workflow import build, verify


def merge_reviews(p,units,directory):
    directory=Path(directory).resolve()
    need(directory!=p and directory.is_dir(),'请指定本轮独立复算目录，不能直接将原项目当作复核输入。')
    files=sorted(directory.glob('*.复核.json'))
    need(files,'复核目录应有一个或多个由 blind 或 flow 生成并已完成的 .复核.json 文件。')
    replacements={}
    for f in files:
        code=f.name.removesuffix('.复核.json')
        need(code in units,f'复核文件 {f.name} 与本项目科目不符。')
        items={q.get('source_n',q['n']):q for q in units[code]['items']}
        patches=ledger(directory,code)
        need(patches,f'{f.name} 没有任何复核行。')
        existing=ledger(p,code)
        for n,row in patches.items():
            need(n in items,f'{f.name} 的题号 {n} 不在当前入册范围。')
            error=review_status(row,items[n])
            need(error=='记录齐全',f'{f.name} 第 {n} 题　{error}。先核对题面和过程，再合并。')
            existing[n]=row
        replacements[f.name]=[existing[n] for n in sorted(existing)]
    # Preflight every course before writing any ledger. Back up only changed entries.
    changes={n:rows for n,rows in replacements.items() if not (p/n).exists() or rows!=load(p/n)}
    if not changes:return
    history=p/'复核历史'
    history.mkdir(exist_ok=True)
    backup=Path(tempfile.mkdtemp(prefix='合并前-',dir=history))
    with tempfile.TemporaryDirectory(dir=p,prefix='.合并-') as tmp:
        stage=Path(tmp)
        for name,rows in changes.items():
            dest=p/name
            need(not dest.is_symlink(),'不写入链接指向的复核表。')
            if dest.is_file():shutil.copyfile(dest,backup/name)
            save(stage/name,rows)
        done=[]
        try:
            for name in changes:
                os.replace(stage/name,p/name)
                done.append(name)
        except OSError:
            for name in done:
                if (backup/name).is_file():shutil.copyfile(backup/name,p/name)
                else:os.replace(p/name,stage/name)
            raise
    print('已合并复核记录，其他题原样保留。')


def flow(p,dr,review=None):
    cfg=settings(p)
    need(not dr.resolve().is_relative_to(p.resolve()),'生成目录应在题源项目之外。')
    if cfg['模式']=='新课':
        missing=[]
        for c,name in cfg['课程'].items():
            raw=load(p/f'{c}.json')
            if not raw.get('章节') or not raw.get('题目'):
                missing.append(f'{name}（{c}.json）')
        if missing:
            raise Stop('以下课程还需要 Codex 根据资料写章节和题目　'+'、'.join(missing)+
                       '。参照 references/schema.md，不需要使用者填表。')
        data,stock=collect(p,cfg)
        if review:
            merge_reviews(p,data,review)
            data,stock=collect(p,cfg)
        todo=problems(data)
        if todo:
            with batch(dr) as (_,stage):
                store_plan(p,cfg,data,stock,stage)
                pending=[t for u in data.values() for t in u['items'] if t['review']!='记录齐全']
                if pending:
                    blind(cfg,data,stage/'独立复算',True)
                txt(stage/'待办.md','# 编题未完成\n\n'+'\n'.join('- '+t for t in todo))
                result=publish(stage,dr,cfg['名称']+'_待核对')
            print(f'待核对 {len(todo)} 项，未生成送印包。')
            print('\n'.join(todo[:6]))
            if pending:
                print(f'由 Codex 独立求解 {len(pending)} 题，在“独立复算”内完成记录，再用 flow 原项目 --review 该目录。')
            print('还有范围、考点或来源问题时，先改题源再处理新复核表。')
            return result
    else:
        need(not review,'内置样例只用于复现及二刷。')
        from engine.fonts import exact
        need(exact(),'复现内置定稿的字节需要原 Windows 字体。可直接打开公开样例或用随包字体制作新课。')
    result=build(p,dr)
    counts=verify(result)
    print(f"已从磁盘重新读取并验证 {counts['题数']} 道题，成品与打印店文件夹可分别使用。")
    return result
