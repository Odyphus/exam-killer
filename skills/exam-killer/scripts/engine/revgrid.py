from revbase import *
def grid(cv,x,y,rows,wd=452,rh=20,rel=None,top=True,side=True,fs=9,shade=True,heavy=(),em=()):
    n=len(rows[0]); m=len(rows)
    assert all(len(row)==n for row in rows),rows
    rel=rel or [1]*n
    assert len(rel)==n
    widths=[wd*v/sum(rel) for v in rel]
    xx=[x]+[x+sum(widths[:i]) for i in range(1,n+1)]
    ys=[y]
    for row in rows:
        cells=''.join(str(t) for t in row)
        h=max(rh,eq.layout(cells,fs,rh)[1]+2) if any(eq.iseq(c) for c in cells) else rh
        ys.append(ys[-1]+h)
    if top and shade:rect(cv,x,y,wd,ys[1]-y,.943)
    for i,row in enumerate(rows):
        yp=ys[i];hh=ys[i+1]-ys[i]
        for j,cell in enumerate(row):
            if (i,j) in em:
                rect(cv,xx[j],yp,widths[j],hh,.883)
            if cell in ('',None):continue
            face='cn' if top and not i or side and not j else 'lt'
            s=str(cell); pt=min(fs,fs*(widths[j]-4)/max(width(s,fs,face),1))
            assert pt>6.4,(pt,s,widths[j],rows)
            draw(cv,xx[j]+widths[j]/2,yp+hh/2+eq.mid(s,pt),s,pt,face,.10 if face=='cn' else 0,'c')
    for j,xc in enumerate(xx):
        bold=j==1 and side or j in (0,n)
        line(cv,xc,y,xc,ys[-1],.47 if bold else .67,.48 if bold else .38)
    for i in range(m+1):
        yp=ys[i]; bold=i in heavy or i==1 and top or i in (0,m)
        line(cv,x,yp,x+wd,yp,.37 if bold else .65,.58 if bold else .4)
    return ys[-1]

def empty(cols,rows):
    return [list(cols)]+[[k]+['']*(len(cols)-1) for k in rows]
def badge(cv,x,y,s):
    draw(cv,x,y+9,s,8.75,'cn',.19)
    return y+14
# Rule spacing is consistent across initial prints, selections and reprints.
from edition import RULES
OR_RULES={n:(count,7.6*mm,10.) for n,count in RULES.items()}
def ruled_working_space(cv,y,n):
    count,pitch,padding=OR_RULES[n]
    if cv is not None:
        for i in range(1,count+1):
            baseline = y+5+i*pitch
            line(cv,78,baseline,right-4,baseline,.785,.50)
    return y+padding+count*pitch

def worksheet(cv,it,y):
    c=it['subject'];n=it['n'];x=78
    if it.get('rows'):
        for i in range(1,it['rows']+1):
            baseline=y+5+i*7.6*mm
            line(cv,78,baseline,right-4,baseline,.785,.50)
        return y+10+it['rows']*7.6*mm
    if c=='or' and n in OR_RULES:
        return ruled_working_space(cv,y,n)
    if c=='ds':
        if n==69:
            return grid(cv,x,y+5,empty(['起点']+list('123456')+['出边表','入度','出度'],list('123456')),453,20,rel=[1]+[.78]*6+[3.4,1,1])+4
        if n==81:
            p=grid(cv,x,y+4,empty(['事件']+list('ABCDEF'),['最早时刻','最迟时刻']),452,20,rel=[1.8]+[1]*6)
            return grid(cv,x,p+6,empty(['活动']+'AB AC BD BE CD CE DF EF'.split(),['最早开始','最迟开始']),452,20,rel=[2.4]+[1]*8)+4
        if n in [83,84]:
            vv=list('bcdefg' if n==83 else 'SABCDE')
            return grid(cv,x,y+4,empty(['确定点']+vv,['']*(7 if n==83 else 6)),442,19)+4
        if n in [86,98,99,100]:
            labels=list('1234' if n==86 else 'abcdefgh' if n==98 else '123456')
            return grid(cv,x,y+5,empty(['']+labels,labels),{86:215,98:350}.get(n,278),19)+4
        if n in [111,118,123]:
            count={111:18,118:7,123:10}[n]
            w=min(465,41+count*39)
            return grid(cv,x,y+5,empty(['地址']+[str(i) for i in range(count)],['值']),w,20,rel=[1.55]+[1]*count)+4
        if n==124:
            return grid(cv,x,y+4,empty(['算法','插入','希尔','冒泡','快速','选择','堆','归并'],['稳定性','最坏时间']),458,24,rel=[1.45]+[1]*7)+5
        if n in [126,128,129,137,139,143,148]:
            label,row,seq={
            126:('趟次',list('1234'),'4 2 5 1 3'),
            128:('增量',list('531'),'16 25 12 30 47 11 23 36 9 18 31'),
            129:('增量',list('531'),'12 2 16 30 28 10 16* 20 6 18'),
            137:('操作',['i＝2','i＝1','i＝0','出堆'],'3 1 6 5 2 4'),
            139:('趟次',list('123'),'7 3a 5 2 3b 8 1'),
            143:('支点',['']*6,'25 84 21 47 15 27 68 35 20'),
            148:('支点',['']*6,'12 2 16 30 28 10 16* 20 6 18')
            }[n]
            keys=seq.split()
            return grid(cv,x,y+4,empty([label]+keys,row),min(455,56+45*len(keys)),20,rel=[1.4]+[1]*len(keys))+4
    return y
