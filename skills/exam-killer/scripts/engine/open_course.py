"""Free-pagination counterpart of the frozen editorial layout. Supports sparse tiers."""
from revbook import *
from revmd import fmtanswer, preview_math, qlink
from design.plan import select_pages
from design.front import heading
from audit590.marks import add, LEFT, RIGHT

def fit(s,face,pt,w,minimum=8):
    size=min(pt,w/max(width(s,1,face),.0001))
    if size<minimum:
        raise ValueError('请用更短的名称，完整说法写在解析册中。当前为 '+s)
    return size

def geometry(items,ans):
    chapters=list(dict.fromkeys(z['chap'] for z in items))
    step=24 if ans else 27
    per=22
    first=115+step*len(chapters)+(17 if ans else 48)
    # Keep the first exercise below the index if it fits without squeezing.
    pages=None
    if len(chapters)<=per and first+32+question(None,items[0],0,ans)+(6 if ans else items[0]['space']*mm+2)<bottom:
        pages=select_pages(items,ans,question,sections,first)
        offset=0
    if pages is None:
        pages=select_pages(items,ans,question,sections,57)
        offset=math.ceil(len(chapters)/per)
    seq=[[] for _ in range(offset)]+pages
    indices=[chapters[i:i+per]for i in range(0,len(chapters),per)]
    pos={t['n']:pn for pn,page in enumerate(seq,1) for t,*_ in page}
    return seq,indices,pos

def label(group):
    nums=[q['n']for q in group]
    if nums==list(range(nums[0],nums[0]+len(nums))):return describe(group)
    if len(nums)<=3:return '、'.join(f'{n:03d}' for n in nums)
    return f"{nums[0]:03d} 起 · {len(nums)} 题"

def toc(cv,code,ans,items,pages,indices,pn,where,man,groups):
    name=names[code]
    heading(cv,code,ans,items,len(pages))
    if len(indices)>1:
        draw(cv,right,73,'目录   '+str(pn)+' / '+str(len(indices)),10,'cn',.22,'r')
    rowh=24 if ans else 27
    xs=193; col=(right-xs+16)/3
    line(cv,left,87,right,87,.09,1)
    draw(cv,left+2,105,'章  节',10.15,'bd',.16)
    for j,k in enumerate('ABC'):
        x=xs+j*col
        draw(cv,x,105,k,12.7,'tier',.05)
        draw(cv,x+16,105,ranks[k],10.15,'bd',.14)
        draw(cv,x+col-16,105,'页',9,'cn',.23,'r')
    y=115
    line(cv,left,y,right,y,.3,.5)
    for i,ch in enumerate(indices[pn-1]):
        no,title=ch.split(' ',1)
        baseline=y+rowh*.5+3.65
        draw(cv,left+1,baseline,no[1:-1].zfill(2),10.3,'nf',.34)
        draw(cv,left+25,baseline,title,fit(title,'title',10.5,xs-left-34,7.7),'title',.04)
        for j,r in enumerate('ABC'):
            x=xs+col*j
            if (ch,r) not in groups:
                draw(cv,x,baseline,'—',10,'cn',.48)
                continue
            idx,g=groups[ch,r]
            text=label(g);p=where[g[0]['n']]
            sz=fit(text,'cn',10,col-41,7.7) if width(text,7.7,'cn')<=col-41 else None
            if sz is None:text=f"{len(g)} 题";sz=10
            draw(cv,x,baseline,text,sz,'cn',.18)
            draw(cv,x+col-16,baseline,str(p),11,'nf',.02,'r')
            cv.linkRect('',f'sec{idx}',(x-4,H-y-rowh+.5,x+col-10,H-y-.25),thickness=0,relative=0)
            man['toc']['entries'].append({'label':text,'page':p})
        y+=rowh
        last=i==len(indices[pn-1])-1
        line(cv,left,y,right,y,.27 if last else .79,.58 if last else .37)
    if not ans and pn==len(indices):
        extra=rounds.additional(items)
        s='先做各章 A 组。'
        if extra:
            s='先做各章 A 组，再做 '+'、'.join(f'{v:03d}'for v in extra)+'。'
            if width(s,8.2,'cn')>405:s='先做各章 A 组，再做勾题单上带下划线的题。'
        if not any(z['rank']=='A' for z in items):s='先做勾题单上带下划线的题。'
        draw(cv,left+1,y+15,f'首轮 {len(rounds.suggest(items))} 题',9.5,'bd',.09)
        draw(cv,left+72,y+15,s,fit(s,'cn',9.5,right-left-76,8.2),'cn',.14)
        draw(cv,left+1,y+30,'做题标记',9.5,'bd',.09)
        marks='直接圈题号。做错标 ×，没把握标 △。'
        if any(z.get('training') for z in items):marks+='　“全”写出全部步骤，“练”先做关键步骤。'
        draw(cv,left+72,y+30,marks,9.4,'cn',.18)

def paper(code,items,folder,ans,layouts):
    name=names[code]
    kind='答案册' if ans else '习题册'
    fname=folder/(('02_'if ans else '01_')+name+'_'+kind+'.pdf')
    pages,indices,where=layouts[ans];pair=layouts[not ans][2]
    cv=Canvas(str(fname),pagesize=A4,pageCompression=1,invariant=True)
    cv.setTitle(name+' · '+kind);cv.setAuthor('期末复习')
    groups={key:(i,list(g)) for i,(key,g) in enumerate(groupby(items,key=lambda t:(t['chap'],t['rank'])))}
    man={'questions':[],'toc':{'pages':list(range(1,len(indices)+1)),'entries':[],'return_page':1},'bottom_mm':15}
    retry=[];opened=set()
    for pn,page in enumerate(pages,1):
        cv.bookmarkPage('p'+str(pn))
        if pn<=len(indices):
            toc(cv,code,ans,items,pages,indices,pn,where,man,groups)
        else:
            topbar(cv,page[0][0],ans,end=page[-1][0])
        prev_chap=None if pn<=len(indices) or page[0][0]['chap']!=page[-1][0]['chap'] else page[0][0]['chap']
        for j,(it,y,e,g,show) in enumerate(page):
            n=it['n'];s=it['sec'];rank=it['rank'];ch=it['chap']
            idx,group=groups[ch,rank]
            if show:
                if group[0]['n']==n:
                    cv.bookmarkPage('sec'+str(idx),fit='XYZ',left=0,top=H-y+39,zoom=0)
                    if ch not in opened:
                        cv.bookmarkPage('chap'+str(idx),fit='XYZ',left=0,top=H-y+39,zoom=0)
                        cv.addOutlineEntry(ch,'chap'+str(idx),level=0)
                        opened.add(ch)
                    cv.addOutlineEntry(rank+'  '+ranks[rank],'sec'+str(idx),level=1)
                section(cv,it,y,prev_chap!=ch)
            prev_chap=ch
            end=question(cv,it,y,ans)
            assert abs(end-e)<.01 and end+g<=bottom+.05,(n,end,g)
            if ans and j+1<len(page) and page[j+1][0]['sec']==s:
                line(cv,78,end+g*.35,right-2,end+g*.35,.815,.36)
            blk=0 if ans else it['space']
            assert g+.03>=blk*mm
            man['questions'].append(dict(id=f'{n:03d}.',page=pn,slots=int(not ans and answer_slot(it)),blank_mm=blk))
            retry.append(dict(n=n,sec=s,chap=ch,rank=rank,old=0,form=it['form'],page=pn,top=round(y-2,1),bottom=round(end+.5,1),space=blk))
        if page:
            lo,hi=pair[page[0][0]['n']],pair[page[-1][0]['n']]
            foot(cv,pn,len(pages),str(lo)+('–'+str(hi) if lo!=hi else ''),ans)
        else:
            line(cv,left,H-37,right,H-37,.63,.45)
            draw(cv,left,H-23,'目录',8.7,'cn',.22)
            draw(cv,W/2,H-22,str(pn),11.2,'nf',.06,'c')
            draw(cv,right,H-23,'返回目录',8.7,'cn',.23,'r')
        cv.linkRect('','p1',(right-53,15,right+2,34),thickness=0,relative=0)
        cv.showPage()
    cv.save()
    suffix='a' if ans else 'q'
    savej(root/('rev'+code+'_'+suffix+'_layout.json'),man)
    savej(root/('rev'+code+('_key.json'if ans else '_retry.json')),dict(name=name,code=code,file=fname.relative_to(root.parent).as_posix(),questions=retry))
    return where

def notes(code,items,folder,qp,ap):
    name=names[code]
    first=rounds.suggest(items)
    info=iojson(root/('revised'+code+'.json'))
    out=['# '+name+' · 解析册',f"共 {len(items)} 题。按课本考点顺序编排，题号用于两次练习之间的对应。",info['scope'],
         '<a id="index"></a>\n\n## 首轮与二刷',
         f"首轮建议 {len(first)} 题，先做基础题，再补未覆盖的考点。做错、靠提示或超时都圈出题号。二刷时先独立重做，隔天再做一道同考点的变式。",
         '**A 以外的首轮题**　'+('、'.join(qlink(n) for n in rounds.additional(items)) or '无'),
         '首轮题号　'+'、'.join(qlink(n) for n in first),'## 考点索引']
    if any(z.get('training') for z in items):
        out.insert(-1,'**练习要求**　“全”要算到结论。“练”可以先做关键步骤。同类题第一次做、做错或中途卡住都要补全。')
    for ch,group in groupby(items,key=lambda x:x['chap']):
        chunk=list(group)
        lines=['| 考点 | A | B | C |','|---|---|---|---|']
        for topic in sorted(set(z['topic'] for z in chunk),key=lambda t:next(z['order'] for z in chunk if z['topic']==t)):
            lines.append('| '+topic+' | '+' | '.join('、'.join(qlink(z['n'])for z in chunk if z['topic']==topic and z['rank']==k) or '—' for k in 'ABC')+' |')
        out+=[f'**{ch}**','\n'.join(lines)]
    for sec,group in groupby(items,key=lambda z:z['sec']):
        out+=['## '+sec]
        for z in group:
            n=z['n']
            out+=[f'<a id="q{n:03d}"></a>\n\n### {n:03d}　'+z['title'],
                  f"习题册 p.{qp[n]}　·　答案册 p.{ap[n]}　·　{z['form']}",
                  '**出处**　'+z['src'],'**考点**　'+z.get('lesson_point',z['topic']),
                  *(['**'+z['training']+' · 练习要求**　'+z['practice']] if z.get('training') else []),
                  '**先想一步**　'+z['hint'],'**解题过程**\n\n'+z['why'].replace('。\n','。\n\n').replace('\n\n\n','\n\n'),
                  *(['**'+z['tool_label']+'**　'+z['tool_note']] if z.get('tool_label') else []),
                  '**答案**　'+fmtanswer(z['a']),
                  ('同考点　'+'、'.join(qlink(t) for t in z['related'])+'　·　' if z['related'] else '')+'[返回索引](#index)']
    txt=preview_math('\n\n'.join(out)+'\n')
    (folder/('03_'+name+'_解析册.md')).write_text(txt,encoding='utf8')

def build(code):
    items=make(code);folder=out/names[code];folder.mkdir(exist_ok=True,parents=True)
    savej(root/'formula'/('revisedDisplay'+code+'.json'),dict(items=[{'n':it['n'],'why':it['why']}for it in items]))
    layouts=[geometry(items,a)for a in [False,True]]
    q,a=[paper(code,items,folder,k,layouts)for k in [False,True]]
    notes(code,items,folder,q,a)
    print(names[code],len(items),'题',len(layouts[0][0]),'页习题',len(layouts[1][0]),'页答案')

def checklist(names,path):
    cv=Canvas(str(path),pagesize=A4,pageCompression=1,invariant=True)
    cv.setTitle('二刷勾题单');cv.setAuthor('期末复习')
    all_pages=[]
    for c,name in names.items():
        items=make(c)
        # A chapter with many similar questions can span several lines but never
        # reduces the target area around an individual number.
        rows=[]
        for ch,g in groupby(items,key=lambda z:z['chap']):
            group=list(g)
            for k,v in groupby(group,key=lambda z:z['rank']):
                seq=list(v)
                for idx in range(0,len(seq),9):
                    rows.append((ch,k,seq[idx:idx+9]))
        count=math.ceil(len(rows)/18)
        chunk=math.ceil(len(rows)/count)
        for j in range(0,len(rows),chunk):all_pages.append((c,name,rows[j:j+chunk]))
    firsts={c:set(rounds.suggest(make(c))) for c in names}
    for pg,(code,name,rows) in enumerate(all_pages,1):
        cv.bookmarkPage('s'+str(pg));cv.addOutlineEntry(name+' · '+str(pg),'s'+str(pg),level=0)
        add(cv,LEFT,53,name,23,'title')
        add(cv,RIGHT,52,'二刷勾题单',15,'ser',.12,'r')
        add(cv,LEFT,75,f"本页 {sum(len(s)for _,_,s in rows)} 题    ·    直接圈题号，做错标 ×，没把握标 △。",10,'cn',.17)
        line(cv,LEFT,93,RIGHT,93,.1,1)
        add(cv,LEFT+3,116,'章  节',10.5,'bd',.15)
        add(cv,LEFT+143,116,'组',10.5,'bd',.15,'c')
        add(cv,LEFT+179,116,'按习题册顺序圈选',10.5,'bd',.15)
        step=min(49,645/len(rows));y=129
        prev=''
        for ch,k,seq in rows:
            line(cv,LEFT,y,RIGHT,y,.38 if ch!=prev else .81,.52 if ch!=prev else .32)
            cy=y+step*.5
            if ch!=prev:
                add(cv,LEFT+3,cy+3.5,ch,10.5,'title',.14,lim=121)
            add(cv,LEFT+143,cy+4,k,13.0,'tier',.12,'c')
            for i,z in enumerate(seq):
                cx=LEFT+180+i*40.5
                if k!='A' and z['n'] in firsts[code]:line(cv,cx-11,cy+8.5,cx+11,cy+8.5,.43,.55)
                add(cv,cx,cy+4.3,f"{z['n']:03d}",13.3,'num',.05,'c')
            y+=step;prev=ch
        line(cv,LEFT,y,RIGHT,y,.33,.55)
        if y<670:
            add(cv,LEFT+2,y+28,'下次先做',10,'cn',.32)
            line(cv,LEFT+69,y+31,RIGHT,y+31,.72,.45)
        add(cv,LEFT,798,'拍照时保留科目名、章节和题号。下划线标出首轮要补的 B、C 题。',9.5,'cn',.18)
        add(cv,RIGHT,798,f'{pg} / {len(all_pages)}',10,'nf',.12,'r')
        cv.showPage()
    cv.save()
