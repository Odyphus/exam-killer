from revbase import *
from formula.notation import convert,mathpat
from audit590 import coach,rounds
from audit590.route import validate as validate_route, advice as practice_advice, ROUTE as practice_route
def fmttext(s):
    return s.replace('*',r'\*').replace('<','&lt;').replace('>','&gt;').replace('\n','  \n')
def fmtanswer(s):
 out=[];pos=0
 for m in mathpat.finditer(s):
  out.append(fmttext(s[pos:m.start()]));out.append(m[0]);pos=m.end()
 return ''.join(out)+fmttext(s[pos:])
def preview_math(s):
    # Markdown parsers will treat '$' next to an ASCII letter as currency/text.
    # Protect the boundaries without changing the mathematical operators.
    s=re.sub(r'\$(\\left\([^$\n]+?\\right\))\$ᵀ',lambda m:'$'+m[1]+r'^{\mathsf T}$',s)
    def spaced(m):
        char=lambda k:0<=k<len(s) and s[k].isascii() and s[k].isalnum()
        return (' ' if char(m.start()-1) else '')+m[0]+(' ' if char(m.end()) else '')
    return mathpat.sub(spaced,s)
def qlink(n):return f'[{n:03d}](#q{n:03d})'
def keynotes(c):
    if c=='or':
        return ('**填空**　写完结论，回头看题目有没有写“基可行”“非退化”“只有一个”等条件。把其中一个条件去掉，试着找一个反例。\n\n'
                '**简答**　写明结论、依据和适用条件。遇到“如何处理”再补下一步。第 '+qlink(52)+' 题可用来练习区分新增变量、改右端、加约束。\n\n'
                '**综合**　先独立写完第一张表和第一次换基。错在后面时，按主元、比值、消元、检验数的顺序找第一处不一致。第 '+qlink(17)+' 题的答案表标了主元。')
    if c=='ds':
        return ('**手算**　先圈出下标起点、遍历次序、同权取舍、区间端点。核对树形时从根往下找第一条不同的边，核对排序时找第一趟不同的序列。\n\n'
                '**算法**　独立写完接口、初值、循环或递归、返回值，再用空输入、一个元素和含重复值的输入各走一次。第 '+qlink(104)+' 题适合检查“相等时往哪边继续找”。\n\n'
                '**画图**　答案册直接给出树形图。解析中的括号写法用于核对左右孩子，只有一个孩子时尤其要留意空位。')
    return ('**看图**　先标坐标正向、时间零点和运动方向。相位相差整周的结果等价，核对前先统一正弦或余弦写法。\n\n'
            '**计算**　给正方向或级次一个明确约定，保留符号推到最后再代入。光学题检查 nm、mm、cm 有没有换成同一单位，先判断求半宽、全宽还是两条纹间距。')
def buildmd(c,name,items,folder,qpages,apages,intro):
    from collections import defaultdict
    if c=='or':
        nf,nk=validate_route(items)
        intro=intro[:intro.index('**先做各章')]+'**单纯形法**　'+intro[intro.index('《人工变量法》'):]
        intro=intro.replace('计算器可用来复核分数与期望值。',f'本册综合题里，{nf} 道标“全”，要从头写到结论。{nk} 道标“练”，可以先做题解开头列出的关键步骤。如果同类题还没有完整算对过，或者这次做错、不知道怎样继续，就把这道题做完。考试按题面完整作答。')
        refs=lambda group:'、'.join(qlink(k) for k in sorted(group))
        intro+='\n\n**计算器跟练**　遇到题旁的小字，在原对话里发“带我做运筹 017”，把题号换成当前这一题。先读原题，一次只做一步。你写出这一步或报出屏幕结果，核对后再继续。可以随时跳过，不必另外读实训册。'
        intro+='\n\n先跟练 '+refs(coach.CORE)+'。需要补练时再选 '+refs(coach.MORE)+'。这些都是本册原题。'
        intro += '\n\n**草稿纸怎么用**　习题册写清模型、入基和出基的依据、每轮要交代的表，以及最终方案。草稿纸只用来算分数、代数验算和试画分支。017 可按每张表五行安排，四张表之外留四行写比值和结论。023 若两法换基次序相同，可共用约束行，两套目标行要分开写。横线不规定列数，按自己的习惯画列。'
        intro += '\n\n**换基练习**　[用 WPS 打开验算表](05_运筹学_换基验算.xlsx)，可练 017、018、023、034、048、050。先自己选主元，算一行，再按表头填写两个黄色格。普通单纯形法先选列，对偶单纯形法先选行。清空黄格即可重练。纸上完整做过同类题后，才用它代算重复行。'
    if c=='ph':
        from physplus import current_intro
        intro=current_intro(items,intro)
    bychap=defaultdict(lambda:defaultdict(list))
    for it in items:bychap[it['chap']][it['topic']].append(it)
    md=[f'# {name} · 打印版解析册',
        f'共 {len(items)} 题，{len(set(z["topic"] for z in items))} 个考点。题号与上一版完整版相同。用三位题号查找，也可以从[考点索引](#topics)跳到题解，或查看[精简版题号对照](#old)。',
        rounds.prose(items,qlink),
        '**怎样挑 B、C 题**　A 练基本方法。A 做错、用时太长或靠提示，就在下方考点索引的同一行找 B，换个条件再练。C 练综合题和特殊情况。字母用于安排练习，不代表分值。做错或没有头绪标 ×，看提示才会、靠猜或用时太长标 △。',
        '二刷时在原对话里发科目和题号，或把《二刷勾题单》圈好拍照发来，即可按原题号重排习题和答案。想自己选题时也可用《二刷选题》。隔天闭卷重做，再找一道同类题检查。',
        keynotes(c),intro.strip().replace('下列题号均已换算为完整版题号','以下为本版题号'),
        '<a id="topics"></a>\n\n## 考点索引',
        '题号可跳转到解析。A 练基础，B 练条件变化，C 练综合。横向看同一行，就能找到同类题。']
    if c=='ph':
        md[1]=md[1].replace('题号与上一版完整版相同。','原 001–280 题号不变，281–294 按考点穿插。')
    for ch,groups in bychap.items():
        table=['| 考点 | A | B | C |','|---|---|---|---|']
        for topic,l in groups.items():
            table.append('| '+topic+' | '+' | '.join('、'.join(qlink(z['n']) for z in l if z['rank']==r) or '—' for r in 'ABC')+' |')
        md.extend([f'**{ch}**','\n'.join(table)])
    for i,it in enumerate(items,1):
        if i==1 or it['sec']!=items[i-2]['sec']:md.append('## '+it['sec'])
        i=it['n']
        fmt=lambda key:convert(c,i,it[key],key)
        ref=f"精简版 {it['old']:03d}" if it['old'] else ('本次补题' if it.get('supplement') else '新增')
        md+=[f'<a id="q{i:03d}"></a>\n\n### {i:03d}　'+fmt('title'),
             f"习题册 p.{qpages[i]}　·　答案册 p.{apages[i]}　·　{it['form']}　·　{ref}　·　{it['src']}",
             *([practice_advice(i)] if c=='or' and i in practice_route else []),
             *([coach.detail(i)] if c=='or' and i in coach.ALL else []),
             '**先想一步**　'+fmt('hint'),
             '**答案**　'+fmtanswer(fmt('a')),fmt('why').strip()]
        see='[返回考点索引](#topics)'
        if it['related']:
            see='**'+it['topic']+'**　'+'、'.join(qlink(n) for n in it['related'])+'　·　'+see
        if it.get('extra'):
            md.extend(['**再试一次（自编）**　'+convert(c,i,it['extra'][0]), '**自测核对**　'+convert(c,i,it['extra'][1])])
        md+=[see]
    md+=['<a id="old"></a>\n\n## 精简版题号对照','左侧是精简版题号，右侧按相同顺序列出本版题号。二刷工具支持直接输入精简版题号。']
    idmap={x['old']:x['n'] for x in items if x['old']}
    md+=['| 精简版 | 打印版（依次对应） |\n|---|---|\n'+'\n'.join(f'| {i:03d}–{min(i+9,len(idmap)):03d} | '+ '、'.join(qlink(idmap[k]) for k in range(i,min(i+10,len(idmap)+1)))+' |' for i in range(1,len(idmap)+1))]
    (folder/('03_'+name+'_解析册.md')).write_text(preview_math('\n\n'.join(md)+'\n'),encoding='utf8')
