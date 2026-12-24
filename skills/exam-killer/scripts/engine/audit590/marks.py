"""A4 checklist for the three reference books."""
from pathlib import Path
import sys,io,math,re,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from design.style import *
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader
import pypdfium2 as pdfium
from PIL import ImageChops,ImageOps
base=Path(__file__).resolve().parent
for key,path in [('num','segoeui.ttf'),('med','seguisb.ttf')]:
 pm.registerFont(TTFont(key,local_fonts.face(path)))
LEFT=34
RIGHT=W-LEFT
cl=RIGHT-LEFT
def add(cv,x,y,s,pt=11,f='cn',ink=0,align='l',lim=None):
 if lim and width(s,pt,f)>lim:pt*=lim/width(s,pt,f)
 pos=x-width(s,pt,f)*(0 if align=='l' else 1 if align=='r' else .5)
 assert LEFT-1<pos and pos+width(s,pt,f)<RIGHT+1,(x,s)
 draw(cv,x,y,s,pt,f,ink,align)
def badge(cv,code):
 cv.saveState()
 cv.translate(RIGHT-105,H-79)
 cv.setLineCap(1);cv.setLineJoin(1)
 def seg(a,b,c=.12,w=1):
  cv.setStrokeGray(c);cv.setLineWidth(w);cv.line(*a,*b)
 def dot(a,r,c=0,fill=1,w=1):
  cv.setStrokeGray(c);cv.setLineWidth(w);cv.setFillGray(fill);cv.circle(*a,r,stroke=1,fill=1)
 def poly(pts,w=1,g=.15,fill=None):
  p=cv.beginPath();p.moveTo(*pts[0])
  for xy in pts[1:]:p.lineTo(*xy)
  cv.setLineWidth(w);cv.setStrokeGray(g)
  if fill is not None:p.close();cv.setFillGray(fill)
  cv.drawPath(p,stroke=1,fill=int(fill is not None))
 if code=='or':
  poly([(11,5),(11,34),(51,44),(83,18),(83,5)],1.05,.16,.92)
  seg((5,5),(101,5),.35,.64);seg((11,1),(11,53),.35,.64)
  seg((11,34),(77,50.5),.45,.7);seg((41,52.1),(96,7.4),.45,.7)
  cv.setDash(3,2.5);seg((16,51),(91,36),.14,.9);cv.setDash()
  seg((51,44),(54,52),.06,.93);poly([(51.4,50),(54,52),(54.5,48.9)],.93)
  for p in [(11,5),(11,34),(83,18),(83,5)]:dot(p,2.05,.1,1,1)
  dot((51,44),3,.06,.06)
 elif code in ['ph1','ph2']:
  seg((2,27),(103,27),.57,.62)
  if code=='ph1':
   pts=[(4+i,27+18*math.sin(i*math.pi/24))for i in range(97)]
   cv.setDash(2,2);poly([(4+i,27+18*math.cos(i*math.pi/24))for i in range(97)],.84,.48);cv.setDash()
   poly(pts,1.45,.12)
   for j in (12,60):dot(pts[j],2.6,.1,1,1.1)
  else:
   pts=[(53+i,27+19*math.cos(i*math.pi/12)*math.cos(i*math.pi/100))for i in range(-49,50)]
   for k in (1,-1):
    cv.setDash(2.2,2.4);poly([(53+i,27+k*19*math.cos(i*math.pi/100))for i in range(-49,50)],.7,.45);cv.setDash()
   poly(pts,1.25,.11);dot((53,46),2.5,.08,.08)
 elif code=='ds':
  points=[(55,46),(29,27),(81,27),(16,8),(42,8),(68,8),(94,8)]
  for i in range(1,7):seg(points[(i-1)//2],points[i],.18,1.1)
  for i,p in enumerate(points):dot(p,4.35,.08,.07 if i in [0,1,4] else 1,1.12)
 cv.restoreState()
def header(cv,subject,tag,lo,hi,k,items):
 name=names[subject]
 add(cv,LEFT,53,name,24,'title')
 x=LEFT+width(name,24,'title')+14
 line(cv,x,36,x,54,.55,.54)
 add(cv,x+13,52,'二刷勾题单',15.25,'ser',.12)
 label=('第 13–15 章' if k==3 else '第 16–18 章') if subject=='ph' else f"{len(set(z['chap']for z in items))} 章"
 add(cv,LEFT,75,label+f'    ·    {len(items)} 题',10.25,'cn',.19)
 badge(cv,tag)
 line(cv,LEFT,94,RIGHT,94,.09,.95)
def footer(cv,k):
 line(cv,LEFT,779,RIGHT,779,.39,.58)
 add(cv,LEFT,801,'圈出要重做的题号，拍照时保留科目名。',9.55,'cn',.14)
 add(cv,W/2,802,str(k),11.4,'nf',.05,'c')
 add(cv,RIGHT,801,'281–294 为补题' if k>2 else '按原题号勾选',9.3,'cn',.23,'r')
def page(cv,k,s,lo,hi):
 items=[z for z in make(s) if s!='ph' or (int(z['chap'][1:3])<16)==(k==3)]; tag=s if s!='ph' else 'ph'+str(k-2)
 label=names[s]+(' · 第 13–15 章' if k==3 else ' · 第 16–18 章' if k==4 else '')
 cv.bookmarkPage(tag,fit='Fit')
 cv.addOutlineEntry(label,tag,level=0)
 header(cv,s,tag,lo,hi,k,items)
 chapters=[(name,list(g)) for name,g in groupby(items,key=lambda t:t['chap'])]
 cols={1:[6,4,2],2:[6,4,2],3:[4,4,2],4:[5,4,2]}[k]
 font='num';pt={1:13.4,2:13.4,3:14.0,4:13.6}[k]
 labelwidth=100 if s!='ph' else 88
 splitgap=9.5
 dx=(cl-labelwidth-splitgap*2)/sum(cols)
 xs=[LEFT+labelwidth+sum(cols[:j])*dx+j*splitgap for j in range(3)]
 xdiv=[xs[j]-splitgap/2 for j in range(3)]
 top=130;end=779
 add(cv,LEFT+4,116,'章  节',10.3,'bd',.22)
 for j,(l,subl) in enumerate(zip('ABC',['基础','变式','综合'])):
  cx=xs[j]+cols[j]*dx*.5
  add(cv,cx-20,117,l,13.4,'tier',.02)
  add(cv,cx-5,116.4,subl,10.9,'bd',.08)
  line(cv,xdiv[j],top+1,xdiv[j],end-1,.795,.39)
 line(cv,LEFT,top,RIGHT,top,.24,.65)
 nr=[]
 for ch,group in chapters:
  bylevel=[[z for z in group if z['rank']==r] for r in 'ABC']
  nr.append(max(math.ceil(len(g)/c)for g,c in zip(bylevel,cols)))
 pady={1:15,2:13.5,3:26,4:16}[k]
 y=top;dy=(end-top-pady*len(nr))/sum(nr)
 print(tag,cols,round(dx,2),round(dy,2),nr)
 marks=[]
 for i,((ch,group),nrows) in enumerate(zip(chapters,nr)):
  if i:line(cv,LEFT,y,RIGHT,y,.62,.55)
  index,title=ch.split(' ',1)
  no=re.search(r'[0-9]+',index)[0]
  ypos=y+pady/2+dy/2
  baseY=y+(dy*nrows+pady)/2
  add(cv,LEFT+4,baseY-4.6,'第 '+no+' 章',9.25,'cn',.32)
  add(cv,LEFT+4,baseY+12,title,11.4,'title',.04,lim=labelwidth-16)
  for j,l in enumerate('ABC'):
   g=[t for t in group if t['rank']==l]
   for idx,z in enumerate(g):
    u,v=divmod(idx,cols[j])
    cx=xs[j]+(v+.5)*dx
    cy=ypos+u*dy
    n=z['n'];txt=f'{n:03d}'
    add(cv,cx,cy+pt*.35,txt,pt,font,.055,'c')
    marks.append((n,cx,cy,dx,dy,l,ch))
  y+=pady+dy*nrows
 assert abs(y-end)<.1
 assert [m[0]for m in marks]==[q['n'] for q in items]
 assert [q['n'] for q in items if not q.get('supplement')]==list(range(lo,hi+1))
 footer(cv,k)
 cv.showPage()
 return marks
plan=[('or',1,150),('ds',1,160),('ph',1,106),('ph',107,280)]
def build():
 buf=io.BytesIO()
 cv=Canvas(buf,pagesize=A4,pageCompression=1,invariant=True)
 cv.setAuthor('期末复习');cv.setTitle('二刷勾题单 · 分章版')
 slots=[page(cv,k,s,a,b) for k,(s,a,b) in enumerate(plan,1)]
 cv.save()
 data=buf.getvalue();rd=PdfReader(io.BytesIO(data))
 assert len(rd.pages)==4 and len(rd.outline)==4 and not missing,missing
 assert [rd.get_destination_page_number(t)for t in rd.outline]==list(range(4))
 expected={code:json.loads((root/('revised'+code+'.json')).read_text('utf8'))['items']for code in names}
 seen=set()
 total=sum(len(r) for r in expected.values())
 assert sum(map(len,slots))==total==604
 doc=pdfium.PdfDocument(data)
 for ix,pg in enumerate(doc):
  m=slots[ix]
  im=pg.render(scale=2.5).to_pil().convert('RGB')
  r,g,b=im.split()
  assert not ImageChops.difference(r,g).getbbox() and not ImageChops.difference(r,b).getbbox()
  s,lo,hi=plan[ix]
  text=rd.pages[ix].extract_text()
  assert names[s] in text and '\ufffd' not in text
  assert re.findall(r'(?m)^([0-9]{3})\s*$',text)==[f'{t[0]:03d}'for t in m]
  assert all(abs(v-t)<.05 for v,t in zip(pg.get_size(),A4))
  bb=ImageOps.invert(r).getbbox()
  assert bb[0]/2.5>=33 and bb[1]/2.5>=23 and bb[2]/2.5<W-33 and bb[3]/2.5<H-30
  for n,cx,cy,dx,dy,rank,ch in m:
   assert (s,n) not in seen
   z=byid(expected[s])[n]
   assert (n,rank,ch)==(z['n'],z['rank'],z['chap'])
   seen.add((s,n))
   assert dx>34 and dy>27,(dx,dy)
   crop=lambda w,h:r.crop(tuple(round(v*2.5) for v in (cx-w/2,cy-h/2,cx+w/2,cy+h/2)))
   cell=crop(32,23)
   box=ImageOps.invert(cell).getbbox()
   assert box and min(box[:2])>=8 and cell.width-box[2]>=8 and cell.height-box[3]>=8,(s,n,box)
   assert cell.getextrema()[0]<55
  im.thumbnail((851,1204))
  im.save(base/f'marks{ix+1}.png')
  pg.close()
 doc.close()
 assert seen=={(c,z['n']) for c,arr in expected.items() for z in arr}
 (base/'marks_preflight.pdf').write_bytes(data)
 (out/'二刷勾题单.pdf').write_bytes(data)
 return data
