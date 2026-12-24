from pathlib import Path
import re,json,html
from functools import lru_cache
from reportlab.pdfgen.pathobject import PDFPathObject
base=Path(__file__).resolve().parent
db=json.loads((base/'vectors.json').read_text('utf8')) if (base/'vectors.json').exists() else {'forms':{},'glyphs':[]}
forms=db['forms']
chars={tex:chr(0xe000+i) for i,tex in enumerate(forms)}
index={t:tex for tex,t in chars.items()}
assert len(chars)<6400
inline=re.compile(r'\$([^$\n]+?)\$')
def encode(s):
    if '$' not in s:return s
    return inline.sub(lambda m: chars[m[1]],s)
def mobile(s):
    return inline.sub(lambda m: forms[m[1]][2],html.escape(str(s),quote=True)) if not '$' in str(s) else ''.join(forms[t][2] if i%2 else html.escape(t,quote=True) for i,t in enumerate(inline.split(str(s))))
def iseq(ch):return ch in index
FACTOR=1.008
PAD=.11
LIFT=.08
@lru_cache(None)
def metrics(ch):
    x,y,w,h=forms[index[ch]][0]
    return w*FACTOR/1000+2*PAD, -y*FACTOR/1000+LIFT,(y+h)*FACTOR/1000-LIFT
def layout(s,pt,lh):
    asc,desc=pt,lh-pt
    for c in s:
        if c in index:
            _,a,d=metrics(c)
            asc=max(asc,(a+.145)*pt);desc=max(desc,(d+.20)*pt)
    return asc,asc+desc
def mid(s,pt):
    a,d=.83,.17
    for c in s:
        if c in index:
            _,t,b=metrics(c)
            a=max(a,t);d=max(b,d)
    return (a-d)*pt*.5
@lru_cache(None)
def glyph(n):
    path=PDFPathObject()
    for op,*p in db['glyphs'][n][1]:
        if op=='M':
            x,y=ox,oy=p;path.moveTo(x,y)
        elif op=='L':
            x,y=p;path.lineTo(x,y)
        elif op=='H':
            x=p[0];path.lineTo(x,y)
        elif op=='V':
            y=p[0];path.lineTo(x,y)
        elif op=='Q':
            u,v,a,b=p
            path.curveTo((x+2*u)/3,(y+2*v)/3,(a+2*u)/3,(b+2*v)/3,a,b)
            x,y=a,b
        elif op=='C':
            path.curveTo(*p);x,y=p[-2:]
        elif op=='Z':
            path.close();x,y=ox,oy
        else:raise ValueError(op)
    return path
def paint(cv,x,baseline,ch,pt,color):
    (bx,by,w,h),ops,_=forms[index[ch]]
    name='Equation'+str(ord(ch))
    if not cv.hasForm(name):
        cv.beginForm(name,bx-40,by-40,bx+w+40,by+h+40)
        for op,*p in ops:
            if op=='s':cv.saveState()
            elif op=='e':cv.restoreState()
            elif op=='t':cv.translate(*p)
            elif op=='z':cv.scale(*p)
            elif op=='m':cv.transform(*p)
            elif op=='p':cv.drawPath(glyph(p[0]),fill=1,stroke=0,fillMode=1)
            elif op=='r':cv.rect(*p,fill=1,stroke=0)
            else:raise ValueError(op)
        cv.endForm()
    cv.saveState();cv.setFillGray(color)
    cv.translate(x+PAD*pt,baseline+LIFT*pt)
    cv.scale(pt*FACTOR/1000,-pt*FACTOR/1000)
    cv.doForm(name);cv.restoreState()
