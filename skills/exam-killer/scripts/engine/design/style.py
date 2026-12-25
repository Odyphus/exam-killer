from pathlib import Path
import os,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
os.environ.setdefault('PRINT_STYLE','book')
from revanswer import *
from edition import make,describe,byid,rowcount
from audit590.route import ROUTE
from audit590 import coach,rounds
from formula import notation,figures
def illustration(cv,it,x,y,wd):
 if figures.select(it):return figures.render(cv,it['n'],x,y,wd)
 return pic(cv,it['diagram'],x,y,wd)
import revbase
import fonts as local_fonts
T=os.getenv('PRINT_STYLE','book')
book=T=='book'
def fonts():
 for k,src in [('title','serif705' if book else 'sans800'),('nf','C:/Windows/Fonts/cambriab.ttf' if book else 'sans620'),('tier','C:/Windows/Fonts/cambriai.ttf' if book else 'sans800'),('ser','serif435'),('dark','sans800')]:
  pm.registerFont(TTFont(k,local_fonts.face(Path(src).name) if ':' in src else str(D/(src+'.ttf'))))
 choose.cache_clear();cw.cache_clear()
fonts()
def split(z):
 ch,desc=z['chap'].split(' ',1)
 return re.search(r'\d+',ch)[0],desc
def topbar(cv,z,ans=False,mark='',end=None):
 num,title=split(z)
 w=names[z['subject']]
 kind=mark+('答案册' if ans else '习题册')
 if end and end['chap']!=z['chap']:
  endnum=split(end)[0]
  draw(cv,left,43,w,17.4,'title')
  draw(cv,right,41,f'第 {num}–{endnum} 章    ·    '+kind,9.5,'cn',.24,'r')
  line(cv,left,53,right,53,.17,.65)
  return
 if book:
  draw(cv,left,42,'第 '+num+' 章',11.25,'ser',.14)
  line(cv,left+50,29,left+50,43,.37,.6)
  draw(cv,left+63,43,title,17.8,'title')
  draw(cv,right,41,w+'    ·    '+kind,9.5,'cn',.24,'r')
  line(cv,left,53,right,53,.17,.65)
 else:
  n=f'{int(num):02d}'
  draw(cv,left-1,45,n,25,'dark')
  draw(cv,left+40,43,title,17.3,'title')
  draw(cv,right,41,w+'    /    '+kind,9.6,'bd',.19,'r')
  line(cv,left,55,right,55,.085,1.2)
def section(cv,z,y,change=False,**kw):
 k=z['rank'];s=ranks[k];tail=''
 if change:
  num,title=split(z);tail=f'第 {num} 章    {title}'
 if tail:
  size=12.35
  draw(cv,left,y-13.5,tail,size,'title')
  x=left+width(tail,size,'title')+13
  line(cv,x,y-23,x,y-12,.54,.52)
  draw(cv,x+12,y-13.1,k,13.8,'tier',.035)
  draw(cv,x+31,y-13.8,s,10.35,'bd',.12)
  line(cv,x+84,y-17.8,right,y-17.8,.69,.43)
  return
 if book:
  draw(cv,left+10.5,y-13.3,k,14.5,'tier',.05,'c')
  draw(cv,78,y-14,s,10.45,'bd',.10)
  line(cv,133,y-17.5,right,y-17.5,.69,.43)
 else:
  rect(cv,left+1,y-26,17,16,.10)
  draw(cv,left+9.5,y-14.6,k,10,'bd',1,'c')
  label=(tail+'    ' if tail else '')+s
  draw(cv,78,y-14.6,label,11.2,'bd')
  line(cv,90+width(label,11.2,'bd'),y-18.4,right,y-18.4,.72,.5)
def foot(cv,pn,np,pair,ans=False):
 h=H-24
 line(cv,left,h-13,right,h-13,.63,.45)
 draw(cv,left,h+1,('对应习题' if ans else '本页答案')+'    '+pair+' 页',8.7,'cn',.22)
 if book:
  draw(cv,W/2,h+2,str(pn),11.2,'nf',.06,'c')
 else:
  draw(cv,W/2,h+1,f'{pn:02d}    /    {np:02d}',9.6,'bd',.08,'c')
 draw(cv,right,h+1,'返回目录',8.7,'cn',.23,'r')
def number(cv,it,start,baseline,ans):
 n=it['n']
 size=(11.45 if book else 10.65) if not ans else 10.35
 draw(cv,left,start+baseline,f'{n:03d}.',size,'nf',.04)
 if not ans and not book:
  if cv:
   cv.setStrokeGray(.53);cv.setLineWidth(.6);cv.rect(left+1,H-start-baseline-14,8,8,fill=0,stroke=1)
 if not ans and it.get('training'):
  draw(cv,left+(5 if book else 12),start+baseline+14,it['training'],8.6,'bd',.15)
 elif not ans and it['subject']=='or' and n in ROUTE:
  draw(cv,left+(5 if book else 12),start+baseline+14,ROUTE[n][0],8.6,'bd',.15)
def option_grid(cv,it,x,y,w,vv,fs,lh):
 def textwidth(v,f):
  return max(width(a,f) for a in v.split('\n'))
 def fits(k,fs):
  return all(textwidth(a,fs)<w/k-26.5 for a in vv)
 for k in dict.fromkeys((len(vv),2,1)):
  if k==1 or fits(k,fs):break
  if k==2 and fits(k,fs*.902):
   fs=max(10.25,min(fs,(w/2-27)/max(textwidth(t,1)for t in vv)));break
 indent=15.8
 for b in range(0,len(vv),k):
  row=vv[b:b+k]
  compact=all('\n' not in t and width(t,fs)<w/k-17 for t in row)
  dz=lh if fs>11.2 else lh-.6
  base,h=eq.layout(''.join(row),fs,dz)
  last=y
  for j,v in enumerate(row):
   xx=x+j*w/k
   if compact:
    draw(cv,xx+indent,y+base,v,fs);last=y+h;bl=base
   else:
    last=max(last,paragraph(cv,xx+indent,y,v,w/k-indent-3,fs,'ss',dz))
    bl=eq.layout(wrap(v.split('\n')[0],w/k-indent-3,fs,'ss')[0],fs,dz)[0]
   draw(cv,xx,y+bl,chr(65+b+j)+'.',fs*.90,'nf',.13)
  y=last
 return y
def answer_slot(it):
 return bool(it.get('choice') or it.get('opts') or it.get('judgment'))
def question(cv,it,y,ans=False):
 start=y;num=it['n'];choice=answer_slot(it)
 em=not ans and it['subject']=='ph' and it['chap'].startswith('第14章')
 pt,lh=(10.85,16.6) if ans else (11.85,18.9) if not em else (11.6,18.3)
 x=78
 if ans:
  lead=notation.pdf(it,compact_text(it)).split('\n')[0]
  base_a=eq.layout(wrap(lead,right-81,pt,'ss')[0],pt,lh)[0]
  number(cv,it,y,base_a,ans)
  return answer(cv,it,y,pt,lh)
 print_q=notation.pdf(it,text_for_print(it))
 side=it.get('side',0) if not it.get('below') else 0
 if em and side:side=94
 total=right-x-3-(side+12 if side else 0)
 firstwidth=total if not choice or side else total-73
 first=wrap(print_q.split('\n')[0],firstwidth,pt,'ss')[0]
 base=eq.layout(first,pt,lh)[0] if not it.get('photo') else pt
 number(cv,it,start,base,ans)
 if choice:draw(cv,right-1,y+base+2.45,'（　　　　）',11.65,'ss',.12,'r')
 if it.get('photo'):
  name=it['photo']
  with Image.open(root/'pic'/name) as im:
   wd=min(right-x-3,im.width/4*(.952 if it['orig'] in ['2183','5159'] else (1.03 if it['sec'].startswith('13') else .94)))
  if choice and wd>right-x-77:y+=16
  y=pic(cv,name,x,y+1,wd)
 else:
  if choice and not side:
   buff=print_q.split('\n')
   old=buff.pop(0)
   baseline,hl=eq.layout(first,pt,lh)
   draw(cv,x,y+baseline,first,pt)
   body=old[len(first):].lstrip()
   if body:buff.insert(0,body)
   y1=paragraph(cv,x,y+hl,'\n'.join(buff),total,pt,'ss',lh) if buff else y+hl
  else:y1=paragraph(cv,x,y,print_q,total,pt,'ss',lh)
  if side:
   yi=illustration(cv,it,right-3-side,y+(18.5 if choice else 2),side)
   if not it.get('opts') or yi-y1<21:y1=max(y1,yi);side=0
  y=y1
  if it.get('opts'):
   vv=[notation.pdf(it,a) for a in it['opts']]
   av=right-x-2-(side+12 if side else 0)
   y=option_grid(cv,it,x,y+3,av,vv,(11.62 if not em else 11.35),(18.45 if not em else 17.7))
   if side:y=max(y,yi)
  if it.get('below'):
   ww=min(it['side'],right-x-3)
   y=illustration(cv,it,x+(right-x-ww)/2,y+2,ww)
 y=graph(cv,it,y)
 if it.get('tool_label') or it['subject']=='or' and num in coach.ALL:
  hint=it.get('tool_label') or coach.label(num)
  draw(cv,x,y+13.5,hint,8.95,'cn',.26)
  y+=17
 y=worksheet(cv,it,y)
 return max(y+3,start+(26 if not book or it.get('training') or it['subject']=='or' and num in ROUTE else 0))
