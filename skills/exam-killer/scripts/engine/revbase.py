from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from PIL import Image
from collections import Counter
from functools import lru_cache
from itertools import groupby
import sys,json,math,re,io
import fonts as local_fonts
from formula import typeset as eq
root=Path(__file__).resolve().parent
import os
out=root.parent/'outputs'/os.environ.get('STUDY_PDF_FOLDER','精排版')
W,H=A4
left,right=43,552
bottom=H-49
head=53
ranks={'A':'基础必做','B':'巩固变式','C':'综合提高'}
short={'or':79,'ph':100,'ds':70}
def ck(x):return int(re.search(r'\d+',x['chap'])[0]),x['rank'],x['order']
names={'or':'运筹学','ph':'大学物理','ds':'数据结构与算法'}
for key,path in [('cn','msyh.ttc'),('bd','msyhbd.ttc'),('ss','simsun.ttc'),('lt','cambria.ttc'),('ab','arialbd.ttf'),('mt','seguisym.ttf'),('mono','consola.ttf')]:
 style=os.environ.get("PRINT_STYLE","book")
 if style in ('book','clean') and key in ('ss','bd','cn'):
  face={'ss':'serif435' if style=='book' else 'sans375','bd':'sans620','cn':'sans375'}[key]
  pm.registerFont(TTFont(key,str(root/'design'/(face+'.ttf'))))
 else:pm.registerFont(TTFont(key,local_fonts.face(path)))
builtin=frozenset(names)
if (root/'courses.json').is_file():
 names=json.loads((root/'courses.json').read_text('utf8'))
 for c in names:short.setdefault(c,0)
for alias,file in [('cjk_body','simsun.ttc'),('cjk_head','msyhbd.ttc'),('cjk_ui','msyh.ttc')]:
 pm.registerFont(TTFont(alias,local_fonts.face(file)))
missing=set()
@lru_cache(None)
def choose(c,mode):
 if eq.iseq(c):return "math"
 if mode=='ss' and ord(c)<0x2e80 and c not in '、。，！？：《》【】（）':
  fonts=['lt','ss','cn','mt']
 elif mode=='cn' and ord(c)<0x2e80 and not c.isspace():fonts=['cn','lt','mt','ss']
 else:fonts=[mode,'cn','lt','mt','ss']
 fonts+=['cjk_head' if mode in ('bd','dark','title') else 'cjk_ui' if mode=='cn' else 'cjk_body','cjk_ui']
 for font in fonts:
  if ord(c) in pm.getFont(font).face.charWidths:return font
 missing.add(c);return 'cn'
@lru_cache(None)
def cw(c,mode):
 if eq.iseq(c):return eq.metrics(c)[0]
 return pm.getFont(choose(c,mode)).face.charWidths.get(ord(c),1000)/1000
def width(s,pt,mode='ss'):return sum(cw(c,mode) for c in s)*pt
def draw(cv,x,y,s,pt,mode='ss',color=0,align='l'):
 if cv is None:return
 cv.setFillGray(color)
 if align!='l':x-=width(s,pt,mode)*(1 if align=='r' else .5)
 for f,g in groupby(s,key=lambda c:choose(c,mode)):
  if f=='math':
   for c in g:
    eq.paint(cv,x,H-y,c,pt,color)
    x+=cw(c,mode)*pt
   continue
  st=''.join(g);cv.setFont(f,pt);cv.drawString(x,H-y,st);x+=pm.stringWidth(st,f,pt)
def line(cv,x,y,x2,y2,col=.65,w=.45):
 if cv is None:return
 cv.setLineWidth(w);cv.setStrokeGray(col);cv.line(x,H-y,x2,H-y2)
def rect(cv,x,y,w,h,g):
 if cv is not None:cv.setFillGray(g);cv.rect(x,H-y-h,w,h,stroke=0,fill=1)
def wrap(s,avail,pt,mode):
 if mode=='mono' or not s:return _plainwrap(s,avail,pt,mode)
 # Keep blanks, compact mathematical expressions, units, and their punctuation together.
 part=r'(?:\d+(?:\.\d+)? (?:rad/s|m/s²|m/s|cm/s|nm|μm|mm|cm|km|m|ms|s|Hz|rad|V|A|W|J|kg|Ω|N|T)(?![a-zA-Z])|\d+→\d+\([−\d]+\)|[（(\[][a-zA-Z\d₀-₉,，.−/＋+~／·α-ωΑ-Ω一-鿿]{1,16}[）)\]]|_{3,}(?: 问题)?|[a-zA-Z0-9α-ωΑ-Ω⁰-₟⁻²³¹]+(?:[./][a-zA-Z0-9α-ωΑ-Ω⁰-₟⁻²³¹]+)*|.)'
 raw=re.findall(part,s)
 units=[];op='“‘（(《【[√';cl='，。、；：！）》】？,.):;”’]％%°'
 for a in raw:
  if units and (a in cl or units[-1][-1] in op):
   units[-1]+=a
  else:units.append(a)
 if any(width(a,pt,mode)>avail-.1 for a in units):return _plainwrap(s,avail,pt,mode)
 lines=[];current='';ln=0
 for a in units:
  w=width(a,pt,mode)
  if current.strip() and ln+w>avail-.1:
   lines.append(current.rstrip());current='';ln=0
   if a.isspace():continue
  current+=a;ln+=w
 if current.strip() or not lines:lines.append(current.rstrip())
 # For a lonely syllable or last word bring the rest of its clause down as well.
 if len(lines)>1 and 0<len(lines[-1])<4:
  prev=lines[-2];tail=lines[-1]
  cuts=[p.end() for p in re.finditer('[，。？！、；： ]',prev) if 3<=len(prev)-p.end()<=18]
  cut=cuts[-1] if cuts else max(0,len(prev)-5)
  if cut>0 and prev[cut] not in cl and prev[cut-1] not in op and not re.search(r'[_a-zA-Z\d₀-₉+−÷×/]',prev[cut-1:cut+1]) and width(prev[cut:]+tail,pt,mode)<avail-1:
   lines[-2]=prev[:cut].rstrip();lines[-1]=prev[cut:]+tail
 return lines
def _plainwrap(s,avail,pt,mode):
 lines=[];buff='';ln=0
 for a in re.findall(r"\d+(?:\.\d+)? (?:rad/s|m/s²|m/s|cm/s|nm|μm|mm|cm|km|m|ms|s|Hz|rad|V|A|W|J|kg|Ω|N|T)(?![a-zA-Z])|[a-zA-Z0-9_α-ωΑ-Ω⁰-₟⁻²³¹]+(?:\.[0-9]+)?|.",s):
  w=width(a,pt,mode)
  if w>avail:
   if buff.strip():lines.append(buff.rstrip())
   buff='';ln=0
   for c in a:
    if ln+cw(c,mode)*pt>avail:lines.append(buff);ln=0;buff=''
    buff+=c;ln+=cw(c,mode)*pt
   continue
  if ln+w>avail-.1 and buff.strip() and not (a in '，。、；：！）》】？,.):;”’' and ln+w<avail+3.7):
   tail=''
   if a in '，。、；：！）》】？,.):;”’' or buff[-1] in '“‘（(《【':tail=buff[-1];buff=buff[:-1]
   lines.append(buff.rstrip());buff=tail;ln=width(tail,pt,mode)
   if a.isspace():continue
  buff+=a;ln+=w
 return lines+[buff.rstrip()]
def paragraph(cv,x,y,s,total,pt,md,lh):
 lines=s.replace('\t','    ').split('\n')
 i=0
 while i<len(lines):
  st=lines[i];i+=1
  if st.startswith('|') and st.endswith('|'):
   rows=[st]
   while i<len(lines) and lines[i].startswith('|') and lines[i].endswith('|'):
    rows.append(lines[i]);i+=1
   vv=[[z.strip() for z in t[1:-1].split('|')] for t in rows if not re.fullmatch(r'[\-\| :]+',t)]
   n=max(len(t) for t in vv)
   ww=[max([width(t[j],pt,'lt') for t in vv if j<len(t)]+[14])+12 for j in range(n)]
   tw=min(total,max(sum(ww),min(315,67*n))); widths=[tw*w/sum(ww) for w in ww]
   ty=pt*min(.93,(tw-14*n)/max(1,sum(ww)-12*n));ty=max(8.5,ty)
   rowheight=ty*1.55
   y+=3;line(cv,x,y,x+tw,y,.1,.65)
   for rid,row in enumerate(vv):
    h=max(rowheight,eq.layout("".join(row),ty,rowheight)[1]+(1.8 if any(eq.iseq(z) for z in "".join(row)) else 0))
    xx=x
    for j,v in enumerate(row):
     size=min(ty,ty*(widths[j]-4)/max(1,width(v,ty,'ss')))
     draw(cv,xx+widths[j]/2,y+.5*h+eq.mid(v,size),v,size,'ss',0,'c');xx+=widths[j]
    y+=h;line(cv,x,y,x+tw,y,.22 if rid in (0,len(vv)-1) else .8)
   y+=4
   continue
  code=(st.startswith('    ') or not re.search(r'[\u3400-\u9fff]',st) and re.search(r'(?:\bint |\bstruct |\bvoid |\bbool |->|;[{} ]*$|^}$)',st))
  fm='mono' if code else md
  dx=12 if code and not re.fullmatch(r'[ \d]+',st) else 0
  fs=max(pt*.801,min(pt*.922,(total-dx-.8)/max(1,width(st,1,'mono')))) if code else pt
  lines_out=wrap(st,total-dx,fs,fm)
  for ln in lines_out:
   b,h=eq.layout(ln,fs,lh if not code else lh*.91)
   if dx:line(cv,x+1,y,x+1,y+h,.67,.86)
   if width(ln,fs,fm)>total-dx+4:
    raise ValueError('一行放不下，请将长公式拆成两行，或用独立一行书写')
   draw(cv,x+dx,y+b,ln,fs,fm)
   y+=h
 return y
# Keep the approved XObject labels independent of the installation path.
image_names=json.loads((root/'image_names.json').read_text('utf8')) if (root/'image_names.json').is_file() else {}
def pic(cv,f,x,y,w):
 im=Image.open(root/'pic'/f)
 h=im.height*w/im.width;im.close()
 if cv is not None:
  if f in image_names:
   from reportlab.pdfbase.pdfdoc import PDFImageXObject
   label=image_names[f]
   if not cv.hasForm(label):
    obj=PDFImageXObject(label,str(root/'pic'/f))
    cv._doc.addForm(label,obj)
   cv._currentPageHasImages=1
   cv.saveState();cv.translate(x,H-y-h);cv.scale(w,h);cv.doForm(label);cv.restoreState()
  else:cv.drawImage('pic/'+f,x,H-y-h,w,h)
 return y+h
