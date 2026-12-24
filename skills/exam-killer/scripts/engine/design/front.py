from design.style import *
from design.plan import front_end
def heading(cv,code,ans,items,npage):
 from audit590.marks import badge
 name=names[code]
 draw(cv,left,52,name,24,'title')
 x=left+width(name,24,'title')+14
 line(cv,x,35,x,53,.55,.54)
 draw(cv,x+13,51,'答案册' if ans else '习题册',15.25,'ser' if book else 'bd',.12)
 draw(cv,left,74,f"{len(set(z['chap'] for z in items))} 章    ·    {len(items)} 题    ·    {npage} 页",10.3,'cn',.24)
 cv.saveState();cv.translate(-8,1);badge(cv,'ph2' if code=='ph' and ans else 'ph1' if code=='ph' else code);cv.restoreState()
def start(cv,code,ans,items,pages,where,man,labels):
 heading(cv,code,ans,items,len(pages))
 rowh=24 if ans else 27
 n=len(labels)//3
 x0=181 if code!='ph' else 154
 col=(right-x0+23)/3
 pos=[x0+i*col for i in range(3)]
 rightedge=[t+col-24 for t in pos]
 y0=115
 line(cv,left,87,right,87,.09,1)
 draw(cv,left+2,105,'章  节',10.15,'bd',.16)
 for j,k in enumerate('ABC'):
  draw(cv,pos[j],105,k,12.7,'tier',.05)
  draw(cv,pos[j]+16,105,ranks[k],10.15,'bd',.14)
  draw(cv,rightedge[j],105,'页',9,'cn',.23,'r')
 line(cv,left,y0,right,y0,.3,.5)
 for i,(sec,g) in enumerate(groupby(items,key=lambda it:it['sec'])):
  group=list(g);it=group[0]
  row,j=divmod(i,3);y=y0+rowh*row
  baseline=y+rowh*.5+3.65
  if not j:
   num,title=split(it)
   draw(cv,left+1,baseline,num.zfill(2),10.3,'nf',.34)
   draw(cv,left+24,baseline,title,10.5,'bd' if not book else 'title',.04)
   assert width(title,10.5,'title')<x0-left-24-5,(title,x0)
   line(cv,left,y+rowh,right,y+rowh,.27 if row+1==n else .79,.58 if row+1==n else .37)
  label=labels[sec];p=where[it['n']]
  usable=rightedge[j]-pos[j]-21
  fs=min(10,usable/width(label,1,'cn'))
  assert fs>8.55,(label,usable,fs)
  draw(cv,pos[j],baseline,label,fs,'cn',.22)
  draw(cv,rightedge[j],baseline,str(p),11,'nf',.02,'r')
  cv.linkRect('',f'sec{i}',(pos[j]-4,H-y-rowh+.5,rightedge[j]+5,H-y-.25),thickness=0,relative=0)
  man['toc']['entries'].append({'label':label,'page':p})
 y=y0+n*rowh
 if ans:
  return
 line1='做完各章 A 组，再做 '+'、'.join(f'{k:03d}' for k in rounds.additional(items))+'。'
 draw(cv,left+1,y+15,'首轮 '+str(len(rounds.suggest(items)))+' 题',9.5,'bd',.09)
 draw(cv,left+72,y+15,line1,9.5,'cn',.14)
 second={'ph':'281–294 为补题，按考点插在各章。','ds':'','or':'“全”写出全部步骤，“练”先做关键步骤。'}[code]
 draw(cv,left+1,y+30,'做题标记',9.5,'bd',.09)
 draw(cv,left+72,y+30,'直接圈题号。做错标 ×，没把握标 △。    '+second,9.4,'cn',.18)
