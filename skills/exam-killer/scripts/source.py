"""Course schema, selection, coverage, blind review, stable numbering."""
from common import *
from materials import index
from PIL import Image, ImageOps, ImageChops
import io
from decimal import Decimal, localcontext

INLINE=re.compile(r'\$([^$\n]+?)\$')
EQUATIONS=re.compile(r'\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$')
TAG=re.compile(r'[\ue000-\uf8ff]|<\s*/?\s*[a-zA-Z][^>\n]*>|!\[.*?\]\(|\]\((?:https?:|javascript:|data:)|FORMULATOKEN\d+END',re.I)
DENY=re.compile(r'\\(?:href|url|includegraphics|html\w*|require|class|style|cssId|def|gdef|newcommand|renewcommand|let|input|write|read|openout)\b')
def safe(s,label):
    need(nonempty(s),f'{label} 不能为空。')
    s=s.strip()
    need(not TAG.search(s) and '\x00' not in s,f'{label} 中有特殊占位符或网页标签，请改用纯文本和数学公式。')
    return s
def form_check(s,label,display=False):
    p=EQUATIONS if display else INLINE
    body=p.sub('',s)
    need('$' not in body and not re.search(r'\\[A-Za-z]{2,}|\\[\[\]()]',body),f'{label} 中公式未正确包在两个 $ 之间。独立的双 $ 公式只用于解析。')
    need(not DENY.search(s),f'{label} 中有不支持的公式指令，请改为普通数学表达式。')
    for m in p.finditer(s):
        expr=(m[1] or m[2]) if display else m[1]
        need(expr.strip() and len(expr)<1600 and '/' not in expr,
             f'{label} 的分数请使用 '+r'$\frac{分子}{分母}$，单位可改用负指数或放在公式外。')
        need(expr.count('{')==expr.count('}'),f'{label} 中的公式大括号不成对。')
    if not display:
        need(not re.search(r'(?<![\w])\d+\s*/\s*\d+(?!\w)',body),f'{label} 中的分数请排成横线分式，例如 '+r'$\frac{1}{2}$。')
def require_fields(obj,keys,label):
    need(isinstance(obj,dict),label+' 应用一对花括号。')
    for k in keys.split():need(k in obj and obj[k] not in ('',None),label+' 缺少“'+k+'”。')
def clean_text(s,label):
    s=safe(s,label)
    need('\n' not in s and '$' not in s and '|' not in s,label+' 请用单行纯文字。')
    return s
def image_data(path,label):
    with Image.open(path)as im:
        need(im.width>=32 and im.height>=32 and im.width*im.height<32_000_000,label+' 图像过小或过大，请裁出清晰题图。')
        g=ImageOps.exif_transpose(im).convert('RGBA')
        base=Image.new('RGBA',g.size,'white')
        base.alpha_composite(g)
        gray=base.convert('L')
        a,b=gray.getextrema()
        need(b-a>30,label+' 附图接近空白，请核对原图。')
        buf=io.BytesIO();gray.save(buf,'PNG')
    return buf.getvalue()
def chapter_map(data,label):
    require_fields(data,'范围依据 章节 题目',label)
    scope=clean_text(data['范围依据'],label+' 范围依据')
    need(isinstance(data['章节'],list) and data['章节'],label+' 尚无章节。先按教材和课件登记章节、考点及允许的题型。')
    chapters={}
    for i,ch in enumerate(data['章节'],1):
        key=f'{label} 第 {i} 个章节'
        require_fields(ch,'章 名称 考点',key)
        n=ch['章']
        need(type(n)==int and 0<=n<=999 and n not in chapters,key+' 的章号需要唯一，范围 0 到 999。')
        title=clean_text(ch['名称'],key+' 名称')
        need(len(title)<=26,key+' 章名过长，请精简到 26 字以内。')
        points=ch.get('分值',{})
        need(isinstance(points,dict)and all(type(v)in(int,float) and 0<=v<=1000 for v in points.values()),key+' 的分值需为非负数。')
        forms=ch.get('题型',[k for k,v in points.items() if v>0])
        topics=ch['考点']
        for field,ls in [('考点',topics),('题型',forms)]:
            need(isinstance(ls,list) and ls and all(nonempty(x) and x==x.strip()for x in ls)and len(ls)==len(set(ls)),key+' 的'+field+'请按顺序列出，不能留空或重复。')
            for t in ls:clean_text(t,key+' '+field)
        if points:need(set(forms)=={k for k,v in points.items() if v>0},key+' 的题型与分值表冲突，检查零分项。')
        guide={k:clean_text(ch[k],key+' '+k) for k in ('脉络','自测') if k in ch}
        chapters[n]=dict(name=f'第{n}章 '+title,forms=forms,topics=topics,points=points,guide=guide)
        if '导图' in ch:
            from mindmap import branches
            chapters[n]['branches']=branches(ch['导图'],topics,key)
    need(isinstance(data['题目'],list),label+' 的题目应为列表。')
    return scope,chapters
PLAIN_VALUE=re.compile(r'[+-]?[0-9]{1,80}(?:[.][0-9]{1,80})?')
def attempt_stamp(z,graphic):
    # The print number alone is never an identifier. Changes to a note, hint,
    # explanation or page pointer do not change what the student solved.
    definition={k:z.get(k) for k in ('subject','n','form','q','opts','a','tolerance')}
    return signature(definition | {'附图':digest(graphic)})

def fingerprint(z,source_hash,graphic):
    return signature({k:z.get(k) for k in ('subject','n','chap','topic','form','title','q','opts','a','why','hint','src')}|
                     {'原文件':source_hash,'附图':digest(graphic)} | ({'数值容差':z['tolerance']} if 'tolerance' in z else {}))
def version(code,items):
    # An exact question identity is preserved across reordering or typesetting.
    return signature([code,sorted((z['n'],z['stamp'])for z in items)])[:16]
def ledger(p,code):
    path=p/f'{code}.复核.json'
    if not path.exists():return {}
    rows=load(path)
    need(isinstance(rows,list) and all(isinstance(x,dict) and type(x.get('题号'))==int for x in rows),path.name+' 请使用导出的复核表。')
    result={z['题号']:z for z in rows}
    need(len(rows)==len(result),path.name+' 有重复题号。')
    return result
def review_status(rec,z):
    if not rec:return '待独立作答'
    if rec.get('校验码')!=z['stamp']:return '题目、依据或解答已变，需复核'
    if not nonempty(rec.get('独立结果')):return '缺独立结果'
    if rec.get('结论')!='通过' or not nonempty(rec.get('核对依据')):return '待比对答案与解析'
    if z.get('opts') and rec['独立结果'].strip().upper()!=z['a'].strip().upper():
        return '独立选择与给定答案不同'
    if not z.get('opts'):
        results=[v.strip().rstrip('。').strip() for v in (rec['独立结果'],z['a'])]
        both=all(PLAIN_VALUE.fullmatch(v) for v in results)
        if 'tolerance' in z and not both:
            return '已指定数值容差，独立结果应为相同单位的十进制数'
        if both:
            with localcontext() as ctx:
                ctx.prec=170
                if abs(Decimal(results[0])-Decimal(results[1]))>Decimal(str(z.get('tolerance',0))):
                    return '独立数值与给定答案不同'
    return '记录齐全'
def apply_order(selected,raw,book_order,reports):
    # Preserve the source identity used by review ledgers and progress. Public
    # numbers, related questions and edition keys belong to the printed order.
    by_source={q['题号']:q for q in raw['题目']}
    numbers={z['n']:i if book_order else z['n'] for i,z in enumerate(selected,1)}
    for rec in reports:rec['册号']=numbers.get(rec['编号'])
    for z in selected:
        sid=z['n']
        if book_order:
            z['source_n']=sid
            z['n']=numbers[sid]
        q=by_source[sid]
        if 'q' not in z:continue
        # Explicit links only. Never edit an external page, exercise number or formula.
        refs=q.get('题号引用',{})
        keys={'出处':'src','解析':'why','提示':'hint','练习要求':'practice'}
        need(isinstance(refs,dict) and set(refs)<=keys.keys(),f'源号 {sid} 题号引用字段有误。')
        for field,tokens in refs.items():
            k=keys[field]
            need(k in z and isinstance(tokens,list) and tokens and all(nonempty(t) for t in tokens),f'源号 {sid} 缺少引用内容。')
            repl={}
            for token in tokens:
                hits=re.findall(r'(?<![0-9])[0-9]{3}(?![0-9])',token)
                need(len(hits)==1 and int(hits[0]) in numbers and token in z[k],f'源号 {sid} 的引用 {token} 不在本版或原文中，请核对。')
                repl[token]=token.replace(hits[0],format(numbers[int(hits[0])],'03d'))
            z[k]=re.sub('|'.join(map(re.escape,sorted(repl,key=len,reverse=True))),lambda m:repl[m[0]],z[k])
    return numbers

def coverage(raw,chapters,numbers,label):
    rows=raw.get('考法核对',[])
    need(isinstance(rows,list),label+' 的考法核对应为列表。')
    out=[];seen=set()
    for row in rows:
        require_fields(row,'章 考法 依据 覆盖 题号 说明',label+' 考法核对')
        ch,ids,level=row['章'],row['题号'],row['覆盖']
        title=clean_text(row['考法'],label+' 考法')
        need(type(ch)==int and ch in chapters and (ch,title) not in seen,label+' 章号有误或考法重复 '+title)
        seen.add((ch,title))
        need(level in ('直接','部分','无','排除'),title+' 请选择直接、部分、无或排除。')
        need(isinstance(ids,list) and all(type(n)==int and n in numbers for n in ids) and len(ids)==len(set(ids)),title+' 的题源号重复或未入册。')
        need(bool(ids)==(level in ('直接','部分')),title+' 的覆盖结论与入册题不一致。')
        out.append(dict(章=ch,考法=title,依据=clean_text(row['依据'],title),覆盖=level,
                        册号=sorted(numbers[n] for n in ids),说明=clean_text(row['说明'],title)))
    return out

def data_course(p,c,name,stock,outline=False,book_order=None):
    if book_order is None:
        book_order=(p/'项目.json').exists() and settings(p).get('编号方式')=='按书序'

    raw=load(p/(c+'.json'))
    scope,chapters=chapter_map(raw,name)
    reports=[];selected=[];ids=set();seen={};figs={};problems=[]
    ledger_map={} if outline else ledger(p,c)
    for i,q in enumerate(raw['题目'],1):
        label=f'{name} 题目列表第 {i} 条'
        require_fields(q,'题号 章 考点 题型 出处 理由',label)
        n,ch=q['题号'],q['章']
        need(type(n)==int and 1<=n<=999,label+' 请用 1–999 之间的整数题号。')
        label=f'{name} {n:03d}'
        need(n not in ids,label+' 题号重复。补题请分配未使用的新题号。')
        ids.add(n)
        aim=q.get('去向','入册')
        need(aim in ('入册','备选','仅了解','排除'),label+' 去向应为入册、备选、仅了解或排除。')
        reason=safe(q['理由'],label+' 理由')
        source=clean_text(q['出处'],label+' 出处')
        topic=clean_text(q['考点'],label+' 考点')
        form=clean_text(q['题型'],label+' 题型')
        need(type(ch)==int,label+' 章号请用整数。')
        report={'编号':n,'章':ch,'考点':topic,'题型':form,'去向':aim,'理由':reason,'出处':source}
        reports.append(report)
        if aim!='入册':continue
        need(ch in chapters,label+' 不在本次范围内。请核对章号或改为备选。')
        meta=chapters[ch]
        need(form in meta['forms'],label+' 的题型“'+form+'”不在本章考试范围内。')
        need(topic in meta['topics'],label+' 的考点未在本章登记。')
        require_fields(q,'层',label)
        level=q['层'];difficulty=q.get('难度',2)
        need(level in RANKS,label+' 的层次请填 A、B 或 C。')
        need(type(difficulty)==int and 1<=difficulty<=5,label+' 的难度请填 1 至 5。')
        if outline:
            selected.append(dict(n=n,chap=meta['name'],rank=level,topic=topic,form=form,order=meta['topics'].index(topic),difficulty=difficulty))
            report.update(层=level,难度=difficulty)
            continue
        require_fields(q,'题干 答案 提示 解析',label)
        fields={}
        for field,key in [('题干','q'),('答案','a'),('提示','hint'),('解析','why')]:
            val=safe(q[field],label+' '+field)
            if key=='hint':
                need('$' not in val and not re.search(r'\\[a-zA-Z]+',val),label+' 提示请用文字，公式放到解析中。')
            else:form_check(val,label+' '+field,display=key=='why')
            fields[key]=val
        opts=q.get('选项',[])
        need(isinstance(opts,list),label+' 的选项需要列表。')
        if form in ('选择','单选','单选题','选择题') or opts:
            need(2<=len(opts)<=8,label+' 单选题须有 2 至 8 个选项。')
            # The page already provides a right-aligned answer slot. Only strip
            # an explicit trailing Chinese blank, never programming calls like f().
            fields['q']=re.sub(r'[ \t　]*（[ \t　]*）[ \t　]*[。.]?$', '',fields['q']).rstrip()
            need(fields['q'],label+' 选择题需要完整题干。')
            opts=[safe(s,label+' 选项') for s in opts]
            need(len(set(re.sub(r'\s+','',s)for s in opts))==len(opts),label+' 存在重复选项。')
            for s in opts:form_check(s,label+' 选项')
            need(fields['a'] in list('ABCDEFGH'[:len(opts)]),label+' 单选答案须是与选项对应的一个大写字母。')
        # Each standalone true/false statement gets one printed answer slot.
        # Keep grouped questions and mathematical parentheses intact.
        judgment=form in ('判断','判断题','是非题','正误题') and not opts
        if judgment:
            fields['q']=re.sub(r'[ \t　]*（[ \t　]*）([。.]?)$',r'\1',fields['q']).rstrip()
            need(fields['q'],label+' 判断题需要完整题干。')
        if form.startswith('填空'):need('___' in fields['q'],label+' 填空题未留填答位置，请至少用三个下划线。')
        file=q.get('文件','')
        file_hash=''
        if file:
            need(isinstance(file,str),label+' 文件名请使用文字。')
            need(file in stock,label+' 找不到材料 '+str(file)+'，请放入入库材料目录。')
            src=stock[file];file_hash=src['SHA256']
            if src.get('异常'):problems.append(label+' 引用文件解析失败，请核对。')
            pg=q.get('页码')
            if pg is not None:
                need(type(pg)==int and pg>=1 and (src['页数'] is None or pg<=src['页数']),label+' 引用页码越界。')
            if src['页数'] and pg is None:problems.append(label+' 缺少原件页码。')
            source+=f'（{file}'+(f' 第 {pg} 页' if pg else '')+'）'
        elif not any(s in source for s in ('自编','自拟','原创')):problems.append(label+' 缺少来源文件，自编题请注明自编。')
        blank=q.get('留白毫米',4 if judgment else 6 if opts else 9 if form.startswith('填空') else 36)
        ruled=q.get('横线数',0)
        need(type(blank)in(int,float) and 0<=blank<=215 and type(ruled)==int and 0<=ruled<=30,label+' 留白应为 0 到 215 毫米，横线数应为 0 到 30 的整数。')
        title=clean_text(q.get('标题',topic),label+' 标题')
        z=dict(n=n,subject=c,chap=meta['name'],rank=level,topic=topic,form=form,
               sec=meta['name']+'    '+level+'  '+RANKS[level],opts=opts,old=0,choice=bool(opts),judgment=judgment,
               order=meta['topics'].index(topic),difficulty=difficulty,space=blank,rows=ruled,
               first=q.get('首轮',False),title=title,src=source,reason=reason,**fields)
        need(isinstance(z['first'],bool),label+' 首轮应填 true 或 false。')
        if '取材' in q:
            need(q['取材'] in ('原题','原题节选','改编','自编'),label+' 请区分原题、原题节选、改编和自编。')
            if q['取材'] in ('原题','原题节选'):
                need(file and not any(w in source for w in ('自编','自拟','改编')),label+' 请核对原题出处和原件。')
            elif q['取材'] not in source: problems.append(label+' 请在出处明确标明取材方式。')
            report['取材']=q['取材']
        if '训练' in q or '练习要求' in q:
            need(q.get('训练') in ('全','练'),label+' 训练只填“全”或“练”。')
            z['training']=q['训练']
            z['practice']=clean_text(q.get('练习要求'),label+' 练习要求')
            report['训练']=z['training']
        if '讲解考点' in q:
            z['lesson_point']=clean_text(q['讲解考点'],label+' 讲解考点')
        if '工具提示' in q or '工具用法' in q:
            z['tool_label']=clean_text(q.get('工具提示'),label+' 工具提示')
            need(len(z['tool_label'])<=35,label+' 工具提示请缩至 35 字以内。')
            z['tool_note']=clean_text(q.get('工具用法'),label+' 工具用法')
        graphic=b""
        if q.get('附图'):
            image_path=real_file(p/'附图',q['附图'])
            need(image_path.suffix.lower()in ('.png','.jpg','.jpeg','.webp','.bmp'),label+' 仅使用 PNG、JPG、WebP 或 BMP 题图。')
            graphic=image_data(image_path,label)
            w=q.get('图宽毫米',68)
            need(type(w)in(int,float) and 18<=w<=162,label+' 图宽应为 18 到 162 毫米。')
            img=f'{c}_{n:03d}.png';figs[img]=graphic
            z.update(diagram=img,below=True,side=w*72/25.4)
        identity=signature([re.sub(r'\s+','',fields['q']),opts,digest(graphic)])
        need(identity not in seen,label+f' 与第 {seen.get(identity)} 题题干、选项及附图重复。')
        seen[identity]=n
        if '数值容差' in q:
            tol=q['数值容差']
            need(type(tol) in (int,float) and 0<=tol<float('inf') and not opts and
                 PLAIN_VALUE.fullmatch(z['a']),label+' 数值容差只用于纯十进制数的答案，须为非负有限数字。')
            z['tolerance']=tol
        z['attempt_stamp']=attempt_stamp(z,graphic)
        z['stamp']=fingerprint(z,file_hash,graphic)
        z['review']=review_status(ledger_map.get(n),z)
        if z['review']!='记录齐全':problems.append(label+' '+z['review'])
        report.update(层=level,难度=difficulty,复核=z['review'])
        selected.append(z)
    by_ch={ch['name']:i for i,ch in enumerate(chapters.values())}
    selected.sort(key=lambda z:(by_ch[z['chap']],z['rank'],z['order'],z['difficulty'],z['n']))
    numbers=apply_order(selected,raw,book_order,reports)
    checks=coverage(raw,chapters,numbers,name)
    for z in selected:
        z['related']=[t['n']for t in selected if t['chap']==z['chap']and t['topic']==z['topic']and t['n']!=z['n']][:8]
    if '待核对' in scope:problems.append(name+' 需说明本次考试范围依据。')
    for ch,meta in chapters.items():
        batch=[z for z in selected if z['chap']==meta['name']]
        for t in meta['topics']:
            if not any(z['topic']==t for z in batch):problems.append(name+' '+meta['name']+' 未覆盖考点 '+t)
        for f in meta['forms']:
            if not any(z['form']==f for z in batch):problems.append(name+' '+meta['name']+' 未覆盖题型 '+f)
    return dict(items=selected,checks=checks,media=figs,problems=problems,scope=scope,chapters=chapters,log=reports,key=None if outline else version(c,selected))

def collect(p,cfg,outline=False):
    if cfg['模式']=='定稿复现':
        fixed=load(p/'定稿指纹.json')
        return {c:dict(items=load(p/'数据'/f'revised{c}.json')['items'],media={},problems=[],scope='沿用已确认的公开样例',key=fixed['题目'][c]['记录标识']) for c in cfg['课程']},[]
    rows=index(p)
    mapping={r['文件']:r for r in rows}
    return {c:data_course(p,c,name,mapping,outline,cfg.get('编号方式')=='按书序') for c,name in cfg['课程'].items()},rows

def problems(data):
    return [msg for pack in data.values() for msg in pack['problems']]
def review_rows(items):
    return [{'题号':z.get('source_n',z['n']),'校验码':z['stamp'],'独立结果':'','核对依据':'','结论':''}for z in items]
