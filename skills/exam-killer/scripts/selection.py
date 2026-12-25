"""Plans remain readable outside the tool, including before the books exist."""
from common import *
from itertools import groupby
from source import review_rows
from materials import document

def joint(items):
    cnt=Counter(z['form'] for z in items)
    return '、'.join(k+str(v) for k,v in cnt.items()) or '—'
def ids(items):
    return '、'.join(f"{z['n']:03d}" for z in items) or '—'
def bar(value):return str(value).replace('|','｜').replace('\n',' ')
def selection(cfg,data):
    doc=['# 选题与覆盖','A 练基本概念和标准做法。B 改变条件，检查能否迁移。C 需要串联考点或独立完成较长步骤。','']
    for c,unit in data.items():
        rows=unit['items']
        doc.extend(['## '+cfg['课程'][c],unit['scope'].rstrip('。')+'。',f"本册 {len(rows)} 题。{joint(rows)}。",'',
                    '| 章节 | 考点 | A 基础 | B 变式 | C 综合 |','|---|---|---|---|---|'])
        hist={}
        if 'chapters' in unit:
            hist={ch['name']:ch['topics'] for ch in unit['chapters'].values()}
        else:
            for ch,seq in groupby(rows,key=lambda z:z['chap']):
                hist[ch]=list(dict.fromkeys(z['topic']for z in seq))
        for ch,topics in hist.items():
            for topic in topics:
                group=[z for z in rows if z['chap']==ch and z['topic']==topic]
                doc.append('| '+bar(ch)+' | '+bar(topic)+' | '+' | '.join(ids(t for t in group if t['rank']==r)for r in RANKS)+' |')
        if 'chapters' in unit:
            doc+=['','| 章节 | 本次题型和分值 | 实际入册题数 |','|---|---|---|']
            for ch in unit['chapters'].values():
                count=joint([z for z in rows if z['chap']==ch['name']])
                expected='、'.join(k+(f" {ch['points'][k]} 分" if ch['points']else '')for k in ch['forms'])
                doc+=['| '+ch['name']+' | '+expected+' | '+count+' |']
            if unit.get('checks'):
                doc+=['','### 课件与考法核对','','按考法统计。仅在解析出现或能绕过指定方法的题不能算直接覆盖。','',
                     '| 章 | 具体考法 | 依据 | 覆盖 | 册号 | 说明 |','|---|---|---|---|---|---|']
                for r in unit['checks']:
                    ns='、'.join(f'{n:03d}' for n in r['册号']) or '—'
                    doc.append('| '+' | '.join(bar(x) for x in (r['章'],r['考法'],r['依据'],r['覆盖'],ns,r['说明']))+' |')
            else:
                doc+=['','本次未登记独立考法清单，以上仅统计题库已有标签，不能据此认定考试范围已覆盖。']
            doc+=['','### 逐题取舍','原始取舍理由中的编号为题源号，备选和排除项没有册号。',
                  '| 源号 | 册号 | 去向 | 考点 | 依据 | 来源 |','|---:|---:|---|---|---|---|']
            for rec in unit['log']:
                printed=format(rec['册号'],'03d') if rec.get('册号') else '—'
                doc.append(f"| {rec['编号']:03d} | {printed} | "+' | '.join(bar(rec[k])for k in ('去向','考点','理由','出处'))+' |')
        doc+=['']
        if unit['problems']:
            doc+=['### 待处理']+['- '+x for x in unit['problems']]+['']
    return '\n'.join(doc)
def blind(cfg,data,dest,only_pending=False):
    need(cfg['模式']=='新课','三科内置样例已定稿，可直接用习题册。新课可另导出无答案题面。')
    dest.mkdir(parents=True,exist_ok=True)
    count=0
    for c,unit in data.items():
        tasks=[t for t in unit['items'] if not only_pending or t['review']!='记录齐全']
        if not tasks:continue
        count+=len(tasks)
        text=['# '+cfg['课程'][c]+' · 独立复算','先做题，把结论及关键过程记下来。完成后再看原答案和解析。']
        for t in tasks:
            text+=['',f"## {t.get('source_n',t['n']):03d}　{t['form']}"+(f"　（册号 {t['n']:03d}）" if 'source_n' in t else ''),'',t['q'],'']
            for j,x in enumerate(t['opts']):text.append(chr(65+j)+'. '+x+'  ')
            if t.get('diagram'):
                name=t['diagram']
                (dest/name).write_bytes(unit['media'][name])
                text+=['',f'![本题附图]({name})']
        txt(dest/(c+'.独立题面.md'),'\n'.join(text))
        save(dest/f'{c}.复核.json',review_rows(tasks))
    need(count,'没有符合条件的入册题目。')
    txt(dest/'记录方法.txt','先只看独立题面，复核表填独立结果。单选题只写一个字母。对照原答案后在核对依据中写关键推理、数值、条件或反例。发现问题先改题源，再导出最新复核表。核对无误填“通过”。\n将本次已核对的记录按复核表中的题源号合并进对应项目的同名复核表，保留其他题和旧版记录。校验码由工具生成，不要手改。')
    return count
def store_plan(p,cfg,data,stock,dest):
    txt(dest/'选题与覆盖.md',selection(cfg,data))
    if cfg['模式']=='新课':
        txt(dest/'资料盘点.md',document(stock))
        save(dest/'资料目录.json',stock)
        if cfg.get('编号方式')=='按书序':
            save(dest/'源号与册号.json',{c:[{'源号':z['source_n'],'册号':z['n']} for z in u['items']] for c,u in data.items()})
        save(dest/'逐题取舍.json',{c:u['log'] for c,u in data.items()})
