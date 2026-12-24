from revtrees import *
from formula import notation

def mdtable(it):
    tabs=[]
    for part in it['why'].split('\n\n'):
        if part.startswith('|') and '\n|-' in part:
            tabs.append([[e.strip() for e in l[1:-1].split('|')] for l in part.splitlines() if l.startswith('|') and not l.startswith('|-')])
    return tabs
def rows(s):
    return [line.strip().split() for line in s.strip().splitlines()]
def answer_table(it):
    n=it['n'];c=it['subject']
    if c=='or':
        if n in [17,34,74,78,85,142,149]:
            tabs=mdtable(it)
            if n==17:
                table=tabs[0]
                table[0].append('θ')
                for i,z in enumerate(['4','—','3','—','2','4','—','—','—','4','12','—','—','—','—','—'],1):
                    table[i].append(z)
                return table,[1]*9,[5,9,13],[(3,4),(5,3),(10,7)],407
            if n==34:return tabs[-1],None,[],[],378
            if n==142:
                table=tabs[0];table[0].append('最大后悔值')
                for i in range(1,4):table[i].append(tabs[1][i][-1])
                return table,[1]*5+[1.55],[],[(2,1),(3,2),(3,3),(1,4),(1,5)],392
            if n==149:
                table=tabs[0];table[0].append('期望损失')
                for r in table[1:]:r.append(str(3420-int(r[-2])))
                return table,None,[],[(3,5),(3,6)],445
            if n==78:return tabs[0],[1.4]+[1]*6+[1.4],[],[(4,5)],375
            if n==74:
                table=tabs[0];table[0][0]='初始检验数'
                return table,[1.85]+[1]*4,[],[(2,2)],303
            if n==85:
                table=tabs[0];table[0][0]='调整后检验数'
                return table,[2.5]+[1]*5,[],[],371
        if n==75:return rows('工厂 B₁ B₂ B₃ B₄\nA₁ 1＋t 0 3 1−t\nA₂ 6−t 0 0 t\nA₃ 0 4 0 5'),None,[],[],282
    if c!='ds':return None
    if n==69:
        mat=[[0]*6 for _ in range(6)]
        for a,b in re.findall(r'(\d)→(\d)',it['q']):mat[int(a)-1][int(b)-1]=1
        tbl=[['起点']+list('123456')+['出边表','入度','出度']]
        for i,r in enumerate(mat):tbl.append([i+1,*r,','.join(str(j+1) for j,v in enumerate(r) if v) or '∅',sum(t[i] for t in mat),sum(r)])
        return tbl,[1.22]+[.8]*6+[2.1,1.1,1.1],[],[],388
    if n==81:
        tab=rows('活动 AB AC BD BE CD CE DF EF\n最早开始 0 0 3 3 2 2 6 6\n最迟开始 1 0 4 4 2 6 6 7')
        return tab,[1.9]+[1]*8,[],[(2,j)for j in (2,5,7)],412
    if n==83:
        tab=[['确定点',*'bcdefg']]+rows(it['why'].split(chr(96)*3)[1])
        return tab,[1.6]+[1]*6,[],[(i,'abcdefg'.index(row[0])) for i,row in enumerate(tab) if i>1],315
    if n==86:
        return rows('起点 1 2 3 4\n1 0 0 5 ∞\n2 ∞ 0 ∞ −1\n3 ∞ 2 0 ∞\n4 ∞ ∞ ∞ 0'),None,[],[(1,2)],198
    if n==98:
        a,b=it['why'].split(chr(96)*3)[1].strip().split('\n\n')
        tbl=[['起点',*'abcdefgh','邻接表']]
        for row1,row2 in zip(rows(a),rows(b)[1:]):
            assert row1[0]==row2[0]
            tbl.append(row2+['   '.join(row1[1:])])
        return tbl,[1.4]+[1]*8+[5.7],[],[],444
    if n in [99,100]:
        pairs=re.findall(r'\((\d)(\d),(\d+)\)',it['q']) if n==99 else re.findall(r'(\d)→(\d)\((\d+)\)',it['q'])
        N=6;d=[[0 if a==b else 9999 for b in range(N)] for a in range(N)]
        for a,b,w in pairs:
            i,j=int(a)-1,int(b)-1
            d[i][j]=int(w)
            if n==99:d[j][i]=int(w)
        changes=[]
        for k in range(N):
            now=[]
            for i in range(N):
                for j in range(N):
                    if d[i][k]+d[k][j]<d[i][j]:
                        d[i][j]=d[i][k]+d[k][j]
                        if n==100 or i<j:now.append(str(i+1)+str(j+1)+'='+str(d[i][j]))
            changes.append(now)
        for i,s in enumerate(re.findall(r'(?m)^- k=\d，(.+?)。',it['why'])):
            assert re.findall(r'\d+=\d+',s.replace('(','='))==changes[i],(n,i,changes[i],s)
        assert all(' '.join(map(str,v)) in it['a'] for v in d)
        tbl=[['起点',*'123456']]+[[i+1,*row] for i,row in enumerate(d)]
        return tbl,[1.34]+[1]*6,[],[],244
    if n in (110,154):
        size,cap=((5,0) if n==110 else (7,3))
        bins=[[] for _ in range(size)]
        lst=max(re.findall(r'\d+(?:[、,]\d+)+',it['q']),key=len)
        for s in re.split('[、,]',lst):
            b=bins[int(s)%size]
            if n==110:b.insert(0,s)
            else:b.append(s)
        table=[['桶号']+list(map(str,range(size)))]
        if n==110:table.append(['链']+['→'.join(b) or '∅' for b in bins])
        else:
            table.append(['基桶']+[','.join(b[:cap]) or '∅' for b in bins])
            table.append(['溢出桶']+[','.join(b[cap:]) or '—' for b in bins])
        return table,([1.1,1.5,.85,1.8,.85,.85] if n==110 else [1.1,1,1,1.15,.69,1.15,1.2,.88]),[],[],310 if n==110 else 448
    if n in (111,118,123):
        l={111:18,118:7,123:10}[n]
        val={111:'32 17 63 49 — — — — 24 40 10 — — — 30 31 46 47',118:'11 — — 10 17 24 3',123:'14 1 9 23 — 27 55 20 — 84'}[n].split()
        return [['地址',*list(range(l))],['值',*val]],[1.5]+[1]*l,[],[],min(458,38*(1.5+l))
    if n==124:
        return rows('算法 插入 希尔 冒泡 快速 选择 堆 归并\n稳定性 是 否 是 否 否 否 是\n最坏时间 O(n²) 依增量而定 O(n²) O(n²) O(n²) O(n·log₂n) O(n·log₂n)'),[1.32,1,1.56,1,1,1,1.5,1.5],[],[],458
    if n in (126,128,129,137,143,148):
        label,s={126:('趟次','1 2 4 5 1 3\n2 2 4 5 1 3\n3 1 2 4 5 3\n4 1 2 3 4 5'),
        137:('操作','i＝2 3 1 6 5 2 4\ni＝1 3 5 6 1 2 4\ni＝0 6 5 4 1 2 3\n出堆 5 3 4 1 2 6'),
        143:('支点','25 20 15 21 25 47 27 68 35 84\n20 15 20 21 25 47 27 68 35 84\n47 15 20 21 25 35 27 47 68 84\n35 15 20 21 25 27 35 47 68 84\n68 15 20 21 25 27 35 47 68 84')}.get(n,('支点' if n==148 else '增量',it['a'].split('。')[0].replace(' → ',' ')))
        tab=rows(s)
        if n==148:tab[-1]=['16*']+tab[-2][1:]
        keys={126:'4 2 5 1 3',128:'16 25 12 30 47 11 23 36 9 18 31',129:'12 2 16 30 28 10 16* 20 6 18',137:'3 1 6 5 2 4',143:'25 84 21 47 15 27 68 35 20',148:'12 2 16 30 28 10 16* 20 6 18'}[n].split()
        em=[(i,r.index(r[0],1)) for i,r in enumerate(tab,1)] if n in (143,148) else []
        return [[label]+keys]+tab,[1.5]+[1]*len(keys),[],em,min(446,37*(1.5+len(keys)))
    return None
def floyd_text(it):
    n=it['n']
    steps=re.findall(r'(?m)^- (k=\d，.+?。)',it['why'])
    assert len(steps)==6 and n in (99,100)
    return ('只计无序点对，括号内为新距离。' if n==99 else '按有向点对记录。5→4→6→1→2 长 19。')+'\n'+'\n'.join(steps)
def compact_text(it):
    c=it['subject'];n=it['n'];s=it['a']
    if c=='ph' and n==291:
        return '（1）'+s.replace('（$j=k,k+5$）。','，其中 $j=k,k+5$。　（2）')
    if c=='or':
        if n==17:return s+' 各轮 σ 行的右端记 −z，阴影为主元。'
        if n==34:return s+' 第二阶段终表如下。'
        if n==74:return '沿 B乙＋、B甲−、A甲＋、A乙− 调整 25。'+s[s.index('新方案'):]
        if n==75:return '最低运费 69。表中 0≤t≤1，t＝0 对应伏格尔法初始方案。'
        if n==78:return '最低运费 90。虚列为留存量，四戊为零运量基格。'
        if n==149:return '概率依次为 0.2、0.3、0.4、0.1。两种准则均选日产 120 盒，各金额单位为元。'
    if c=='ds':
        return {
        52:s.split('。')[-2]+'。' if n==52 else '',
        53:s.split('。')[-2]+'。' if n==53 else '',
        54:s.split('。')[-2]+'。' if n==54 else '',
        60:'先序 * − a * b c + d / e f。后序 a b c * − d e f / + *。',
        61:'不能唯一确定。下面两棵树的中序分别为 C B A D、B C A D。',
        65:'森林后根序列为 3 1 2 0 5 7 6 4。对应二叉树的叶子为 3、2、7，共 3 个。',
        69:'矩阵行表示起点，列表示终点。入度与出度之和各为 11。',
        71:s.split('按顶点')[0],
        81:'事件 A～F 最早为 0,3,2,6,6,9，最迟为 0,4,2,6,7,9。工期 9，关键路径 A→C→D→F。',
        86:'会漏掉权值为 0 的弧 1→2，并把权值标为 ∞ 的无弧项当成弧。',
        99:floyd_text(it) if n==99 else '',
        100:floyd_text(it) if n==100 else '',
        110:'各项按输入次序分别比较 3、2、2、1、1 次。加权平均比较 2 次。',
        154:'每个溢出桶只接在同一列的基桶后。横线表示没有溢出桶。',
        111:s.partition('。')[2],
        113:'等概率成功平均比较 14/6 次，失败平均比较 20/7 次。',
        114:'用 50 接替 40。删除后查找 60 的路径为 50→70→60。',
        115:'从下往上最先失衡的是 20，属于 RL 型。',
        118:s.partition('。')[2],
        121:'插入 45 时先提升 40，再提升 30。删除 60 时父键 80 下移，右兄弟的 90 上移。同框内的竖线分隔两个键。',
        122:'各次分裂都提升中间关键字。删除 49 后该叶仍有 53，无须借位或合并。',
        123:'等概率成功时，ASL＝14/8＝1.75。横线表示空槽。',
        124:'按题设的常规数组实现，希尔排序的最坏时间由增量序列决定。',
        126:'关键字比较 8 次，已有项右移 6 次。',
        128:'最后取增量 1，保证全表有序。',
        129:'星号仅表示记录身份。各趟结束后的序列如下。',
        137:'从下标 2 向前下滤。末行最后一个元素已出堆。',
        143:'每行对应一次划分。阴影标出本趟归位的支点，最后一趟序列未变。',
        148:'每行对应一次划分。阴影标出本趟归位的支点，最后一趟序列未变。'
        }.get(n,s)
    return s
def answer(cv,it,y,pt,lh):
    text=notation.pdf(it,compact_text(it))
    if (it.get('choice') or it.get('opts')) and re.match(r'^[A-E][。　]',text):
        content=text[2:]
        base=eq.layout(wrap(content.split('\\n')[0],right-100,pt,'ss')[0],pt,lh)[0]
        draw(cv,78,y+base,text[0],pt*1.02,'nf')
        y=paragraph(cv,97,y,content,right-100,pt,'ss',lh)
    else:
        y=paragraph(cv,78,y,text,right-81,pt,'ss',lh)
    tb=answer_table(it)
    if tb:
        rows_,rel,bold,em,w=tb
        if it['subject']=='or':rows_=[[notation.pdf(it,str(cell)) for cell in row] for row in rows_]
        y=grid(cv,78,y+2,rows_,w,16,rel,True,True,9.25,True,bold,em)+4
    y=panels(cv,y,it)
    return y+2
