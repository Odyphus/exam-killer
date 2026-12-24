from revgrid import *
def node(cv,x,y,s,r=10,fs=10):
    if cv is None:return
    cv.setFillGray(1);cv.setStrokeGray(.12);cv.setLineWidth(.7)
    cv.circle(x,H-y,r,fill=1,stroke=1)
    draw(cv,x,y+fs*.34,s,fs,'lt',0,'c')
def graph(cv,it,y,solution=False):
    n=it['n'];c=it['subject'];s=it['q'];arc=True
    if solution and c=='ph' and n in (18,29):
        from audit590.plots import wave
        return wave(cv,it,y)
    if c=='ds' and n in (90,91):
        maze=re.findall(r'[01]{4}',s)
        assert len(maze)==4 if n==90 else len(maze)==3
        grid(cv,82,y+5,[list(' 0123')]+[[str(i)]+['' if j=='0' else '■' for j in row] for i,row in enumerate(maze)],5*20,20,shade=False,fs=9.1)
        xx=204
        draw(cv,xx,y+28,'■  墙',9,'cn',.16)
        draw(cv,xx,y+47,'起点  (0, 0)      终点  ('+str(len(maze)-1)+', 3)',9,'cn',.16)
        return y+20*(1+len(maze))+9
    if (solution and c=='ds' and n in (2,68,70)) or c=='or' and n in (128,129) or c=='ds' and n in (77,78,79,80,81,82,83,84,95,96):
        align={}
        if c=='ds' and n==2:
            vertices=dict(zip('abcde',[(90,30),(0,0),(0,60),(180,60),(180,0)]))
            edges=[(u,v,'') for u,v in re.findall(r'\(([a-e]),([a-e])\)',s)]
            assert len(edges)==6
        elif c=='ds' and n==68:
            vertices=dict(zip('ABCDEF',[(0,0),(50,0),(100,0),(150,0),(200,0),(275,0)]))
            edges=[(u,v,'') for u,vs in re.findall(r'([A-F])→([A-F,]+)',s) for v in vs.split(',')]
            assert len(edges)==6
        elif c=='ds' and n==70:
            vertices=dict(zip('ABCDE',[(0,0),(0,58),(78,29),(158,29),(232,29)]))
            edges=[(u,v,'') for u,row in zip('ABCDE',re.findall(r'[01]{5}',s)) for v,w in zip('ABCDE',row) if w=='1']
            assert len(edges)==7
        elif c=='or' and n==129:
            vertices={'A':(0,47),'B₁':(80,19),'B₂':(80,75),'C₁':(170,0),'C₂':(170,47),'C₃':(170,94),'D₁':(260,19),'D₂':(260,75),'E':(340,47)}
            edges=[]
            for ln in s.splitlines()[2:]:
                u,rest=ln[1:-1].split('|')
                for v,w in re.findall(r'([A-Z][₁₂₃]?)\((\d+)\)',rest):edges.append((u,v,w))
            assert len(edges)==12,edges
        elif c=='or' or n in (81,82):
            labels=('A B₁ B₂ C₁ C₂ G' if c=='or' else ('A B C D E F' if n==81 else 'S A B C D T')).split()
            vertices=dict(zip(labels,[(0,34),(85,0),(85,68),(215,0),(215,68),(300,34)]))
            edges=re.findall(r'([A-Z][₁₂]?)→([A-Z][₁₂]?)\((\d+)\)',s)
            assert len(edges)==8,edges
            align[labels[1]+labels[4]]=align[labels[2]+labels[3]]=.25
        elif n in (77,78,95):
            if n==77:vertices=dict(zip('ABCDEF',[(0,0),(140,0),(205,47),(140,94),(0,94),(99,47)]))
            elif n==78:vertices=dict(zip('ABCDE',[(0,41),(80,0),(80,82),(165,0),(180,82)]))
            else:vertices=dict(zip('ABCD',[(0,36),(102,0),(102,72),(204,36)]))
            edges=re.findall(r'([A-Z])([A-Z])=(\d+)',s)
            assert len(edges)=={77:9,78:7,95:5}[n]
            arc=False
        elif n in (79,80):
            if n==79:vertices=dict(zip('ABCDE',[(0,42),(110,0),(110,42),(110,84),(220,42)]))
            else:vertices=dict(zip('ABCDEF',[(0,18),(0,74),(100,0),(100,46),(100,92),(210,46)]))
            edges=[(u,v,'') for u,v in re.findall(r'([A-Z])→([A-Z])',s.split('。')[0])]
            assert len(edges)=={79:8,80:7}[n]
        elif n in (83,84,96):
            if n==83:
                vertices=dict(zip('abcdefg',[(0,75),(117,0),(76,70),(204,150),(179,53),(149,98),(322,40)]))
                align={'gb':.33,'be':.50,'cf':.54}
            elif n==84:vertices=dict(zip('SABCDE',[(70,38),(146,0),(146,76),(222,50),(303,0),(0,38)]))
            else:vertices=dict(zip('SABT',[(0,32),(103,0),(103,64),(206,32)]))
            edges=re.findall(r'([a-zA-Z])→([a-zA-Z])\(([−\d]+)\)',s)
            assert len(edges)=={83:11,84:7,96:4}[n]
        x0=305-max(p[0] for p in vertices.values())/2
        y0=y+16; rr=11
        for u,v,w in edges:
            a,b=vertices[u];d,e=vertices[v]
            dx,dy=d-a,e-b;length=math.hypot(dx,dy)
            ux=dx/length;uy=dy/length
            xo,yo=x0+a,y0+b
            xe,ye=x0+d-ux*(rr+.45),y0+e-uy*(rr+.45)
            line(cv,xo,yo,xe,ye,.11,.8)
            if arc:
                for sign in (1,-1):line(cv,xe,ye,xe-ux*5.4+sign*uy*2.3,ye-uy*5.4-sign*ux*2.3,.08,1.1)
        for u,v,w in edges:
            if not w:continue
            a,b=vertices[u];d,e=vertices[v];t=align.get(u+v,.50)
            xm=x0+a+(d-a)*t;ym=y0+b+(e-b)*t
            ww=width(w,10.55,'lt')
            rect(cv,xm-ww/2-2,ym-5.6,ww+4,11.2,1)
            draw(cv,xm,ym+3.45,w,10.55,'lt',0,'c')
        for lab,(a,b) in vertices.items():node(cv,x0+a,y0+b,lab,rr)
        return y0+max(b for a,b in vertices.values())+16
    return y
def text_for_print(it):
    s=it['q'];n=it['n'];c=it['subject']
    if c=='ds' and n==37:
        h,*ls=s.splitlines()
        return h+'\n'+'\n'.join('    '+''.join(f'{int(v):4d}' for v in ln.split()) for ln in ls)
    if c=='or' and n in (128,129):
        return s.splitlines()[0].replace('弧的方向和费用如下，括号内为费用','弧上的数字为费用').replace('下表列出各点及其可直接到达的下一层节点，括号内为该弧费用','图中弧上的数字为费用')
    if c=='ds' and n in (90,91):
        return re.sub(r'迷宫各行依次为 [01、]+，0 表示通路，1 (?:为|表示)墙','迷宫如图，空白格为通路',s)
    return s
