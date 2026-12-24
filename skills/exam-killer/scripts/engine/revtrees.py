from revgraph import *
import heapq
def parse_tree(s):
    stream=iter(re.findall(r'[^(),\s]+|[(),]',s))
    st=list(stream)
    def parse():
        k=st.pop(0)
        if k in ('-','∅'):return None
        kids=[]
        if st and st[0]=='(':
            st.pop(0)
            while True:
                kids.append(parse())
                if st.pop(0)==')':break
        return (k,*kids)
    t=parse();assert not st,(s,st)
    return t

def huffman(n):
    weights={55:[11,35,25,10,6,5,19],56:[5,8,10,9,15,7],66:[30,7,10,3,20,6,22,2]}[n]
    ids='abcdefgh' if n==56 else 'ABCDEFGH'
    h=[(w,i,(ids[i],)) for i,w in enumerate(weights)]
    heapq.heapify(h);idx=len(h);su=0
    while len(h)>1:
        a,_,ta=heapq.heappop(h);b,_,tb=heapq.heappop(h);su+=a+b
        name=str(a+b) if n==56 else f'{(a+b)/100:.2f}'
        heapq.heappush(h,(a+b,idx,(name,ta,tb)));idx+=1
    assert su=={55:284,56:137,66:261}[n]
    return h[0][2]

def tidy(t,block=False):
    min_gap=9 if not block else 7
    def layout(node):
        name=node[0];w=max(17.6,width(name,9,'lt')+7.8)
        dots=[(0,0,name,w)];lines=[]
        children=[(i,layout(it)) for i,it in enumerate(node[1:]) if it]
        if not children:return dots,lines
        offsets=[0.]
        for j in range(1,len(children)):
            c=children[j][1][0]; best=0.
            for i in range(j):
                left=children[i][1][0]
                best=max(best,offsets[i]+max(a+wa/2-b+wb/2+min_gap for a,la,_,wa in left for b,lb,_,wb in c if la==lb))
            offsets.append(best)
        midpoint=(offsets[0]+offsets[-1])/2
        if len(children)==1 and len(node)==3:midpoint=18 if children[0][0]==0 else -18
        for (ix,(d,e)),off in zip(children,offsets):
            off-=midpoint
            dots.extend((a+off,l+1,label,wd) for a,l,label,wd in d)
            lines.append((0,0,off,1))
            lines.extend((a+off,l+1,b+off,k+1) for a,l,b,k in e)
        return dots,lines
    return layout(t)
def tree(cv,x,y,avail,t,caption='',block=False):
    if type(t)==str:t=parse_tree(t)
    dots,edges=tidy(t,block)
    lo=min(a-w/2 for a,d,s,w in dots);hi=max(a+w/2 for a,d,s,w in dots)
    high=max(d for a,d,s,w in dots)
    scale=min(1.,(avail-6)/(hi-lo))
    assert scale>.79,(caption,scale,t)
    dy=(31 if block else 28)*scale
    if caption:
        draw(cv,x+avail/2,y+9,caption,8.9,'cn',.18,'c');y+=14
    center=x+avail/2-(lo+hi)*scale/2
    start=y+11
    for a,b,d,e in edges:
        line(cv,center+a*scale,start+b*dy,center+d*scale,start+e*dy,.12,.72)
    for a,b,s,w in dots:
        if cv is None:continue
        xc=center+a*scale;yc=start+b*dy
        ww=w*scale;hh=16.5*scale
        cv.setFillGray(1);cv.setLineWidth(.66);cv.setStrokeGray(.12)
        cv.roundRect(xc-ww/2,H-yc-hh/2,ww,hh,1.6 if block else hh/2,stroke=1,fill=1)
        if block and '·' in s:
            line(cv,xc,yc-hh/2,xc,yc+hh/2,.15,.55)
            for xx,value in zip((xc-ww/4,xc+ww/4),s.split('·')):
                draw(cv,xx,yc+3*scale,value,9*scale,'lt',0,'c')
        else:
            draw(cv,xc,yc+3*scale,s,9.45*scale,'lt',0,'c')
    return start+dy*high+13
def paneldata(it):
    if it['subject']!='ds':return []
    n=it['n'];x=78;w=464
    groups={
    52:[('','A(B(-,D(F,-)),C(E(G,H),-))')],
    53:[('','A(B(D(-,F),-),C(-,E(G,-)))')],
    54:[('','A(B(E,C(F(H(-,I(-,J)),-),D(G,-))),-)')],
    60:[('','*(−(a,*(b,c)),+(d,/(e,f)))')],
    61:[('C 是左孩子','A(B(C,-),D)'),('C 是右孩子','A(B(-,C),D)')],
    62:[('第一棵','A(B,C)'),('第二棵','D(E)')],
    65:[('','0(1(3,2),4(5(-,6(7,-)),-))')],
    71:[('深度优先生成树','1(7(3(4(5(6(2),10),9),8)))'),('广度优先生成树','1(7(3(4,8),10(6(2))),9(5))')],
    95:[('Prim','A(B(C(D)))'),('Dijkstra','A(B,C(D))')],
    113:[('','30(10(-,20),50(40,60))')],
    114:[('插入完成','40(20(10,30),70(50(-,60),90))'),('删除 40 后','50(20(10,30),70(60,90))')],
    115:[('第一步   右旋 30','50(20(10,25(-,30(27,35))),80(70,90))'),('第二步   左旋 20','50(25(20(10,-),30(27,35)),80(70,90))')],
    121:[('插入 90','50(30(8·20,35·40),80(60,90·100))'),('插入 25','50(20·30(8,25,35·40),80(60,90·100))'),('插入 45','30·50(20(8,25),40(35,45),80(60,90·100))'),('删除 60','30·50(20(8,25),40(35,45),90(80,100))')],
    122:[('插入 70','60(45(24,53),90(70,100))'),('全部插完','60(20·45(15,24·35,49·53),90(70,100))'),('删除 49','60(20·45(15,24·35,53),90(70,100))')]
    }
    if n in (55,56,66):groups[n]=[('左 0，右 1',huffman(n))]
    if n==120:
        ss=it['why'].split(chr(96)*3)[1].strip().splitlines()
        groups[n]=[(cap,t.split()[-1])for cap,t in zip(['普通二叉排序树','折半判定树','AVL 树'],ss)]
    return groups.get(n,[])
def panels(cv,y,it):
    if (it['subject']=='ds' and it['n'] in (2,68,70)) or (it['subject']=='ph' and it['n'] in (18,29)):return graph(cv,it,y,True)
    v=paneldata(it)
    if not v:return y
    n=it['n'];x=78;w=464
    cnt=min(2,len(v)) if n not in (120,122) else 3
    wd=w/cnt
    for i in range(0,len(v),cnt):
        y=max(tree(cv,x+wd*j,y+3,wd,t,caption,n in [121,122]) for j,(caption,t) in enumerate(v[i:i+cnt]))
    return y+2
