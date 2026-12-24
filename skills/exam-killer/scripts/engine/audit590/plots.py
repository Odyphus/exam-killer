from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from revbase import *
from formula.notation import phmap
def arrow(cv,x,y,x1,y1,s=4.6,w=.7):
 line(cv,x,y,x1,y1,.05,w)
 u,v=x1-x,y1-y;norm=math.hypot(u,v);u/=norm;v/=norm
 for k in [-1,1]:line(cv,x1,y1,x1-s*u+k*.42*s*v,y1-s*v-k*.42*s*u,.05,w)
def wave(cv,it,y):
 n=it['n'];assert n in (18,29)
 x=149;y0=y+(43 if n==29 else 33);scale=29 if n==29 else 19
 endy=y+(89 if n==29 else 70)
 ticks=['0','1','2','3','4','5','6'] if n==18 else ['0','T/4','T/2','3T/4','T']
 trans=[1,3,5] if n==18 else [1,3]
 end=len(ticks)-1
 dx=268/end
 if cv is None:return endy
 arrow(cv,x,y0+scale+10,x,y0-scale-10)
 arrow(cv,x-4,y0,x+end*dx+21,y0)
 draw(cv,x+8,y0-scale-2,'ε',11,'lt',0,'l')
 draw(cv,x+end*dx+25,y0+3,'t' if n==29 else 't（格）',9.6,'ss')
 for k in [1,-1]:
  draw(cv,x-7,y0-scale*k+3,('+' if k>0 else '−')+('E₀' if n==29 else 'ε₀'),9.25,'lt',0,'r')
  line(cv,x-2,y0-scale*k,x+2,y0-scale*k,.12,.5)
 for i,tag in enumerate(ticks):
  xx=x+dx*i
  line(cv,xx,y0-1.6,xx,y0+1.6,.12,.6)
  if '/' in tag:
   label=eq.encode(phmap[tag] if tag in phmap else r'$\frac{T}{2}$')
   draw(cv,xx-(4 if i in trans else 0),y0+15+eq.mid(label,9.1),label,9.1,'lt',0,'r' if i in trans else 'c')
  else:draw(cv,xx-4 if not i else xx,y0+11,tag,9.3,'lt',0,'c' if not i or i not in trans else 'r')
 for i in trans:
  xx=x+dx*i
  cv.saveState();cv.setDash(2,2)
  line(cv,xx,y0-scale,xx,y0+scale,.51,.6);cv.restoreState()
 pts=[0]+trans+[end]
 for j,(a,b) in enumerate(zip(pts,pts[1:])):
  yy=y0+(1 if j%2==0 else -1)*scale
  line(cv,x+dx*a,yy,x+dx*b,yy,0,1.55)
  for k in (a,b):
   if k in trans:
    cv.setLineWidth(.72);cv.setStrokeGray(0);cv.setFillGray(1)
    cv.circle(x+dx*k,H-yy,1.95,stroke=1,fill=1)
 return endy
def rod():
 # Original scale drawing from AB=3s, BC=s. Project the rotation axis through C.
 import pypdfium2 as pdfium
 b=io.BytesIO();w=148;h=82
 c=Canvas(b,pagesize=(w,h),invariant=True,pageCompression=0);c.translate(0,h-H)
 x1=11;x2=137;mid=x1+(x2-x1)*2/3
 assert x2-mid==(x2-x1)/3
 rect(c,x1,42,x2-x1,4,.95);c.setLineWidth(.8);c.setStrokeGray(0);c.rect(x1,H-46,x2-x1,4,fill=0,stroke=1)
 c.saveState();c.setDash(3,2);line(c,mid,12,mid,69,.08,.85);c.restoreState()
 c.setFillGray(0);c.circle(mid,H-44,1.5,stroke=0,fill=1)
 for x,y,t in [(x1,39,'A'),(x2,39,'B'),(mid-8,39,'C'),(mid,10,'O'),(mid,79,'O′')]:
  draw(c,x,y,t,10.8,'lt',0,'c')
 for left_,right_,tag in [(x1,mid,'2L/3'),(mid,x2,'L/3')]:
  for xx in (left_,right_):line(c,xx,50,xx,63,.37,.43)
  cx=(left_+right_)/2
  arrow(c,cx-12,58,left_,58,3.3,.56);arrow(c,cx+12,58,right_,58,3.3,.56)
  draw(c,cx,61,tag,9.5,'lt',.08,'c')
 draw(c,31,24,'B',11,'lt');arrow(c,43,34,43,9,5,.88)
 draw(c,63,24,'ω',11,'lt');arrow(c,76,34,76,9,5,.88)
 c.showPage();c.save();doc=pdfium.PdfDocument(b.getvalue())
 p=doc[0];img=p.render(scale=5,grayscale=True).to_pil().convert('L');p.close();doc.close()
 img.save(root/'pic'/'axis036.png')
if __name__=='__main__':rod()
