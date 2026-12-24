"""Replot labelled mathematical data on paper and in the local reader."""
from revbase import *
from audit590.plots import arrow
import pypdfium2 as pdfium
sizes={281:(102,89),291:(132,106),13:(146,89),29:(184,100),36:(157,99),67:(135,120),78:(147,89),84:(160,96),132:(130,71),155:(155,98),175:(194,119),177:(177,113)}
def select(it):return it['subject']=='ph' and it['n'] in sizes
class Drawing:
 def __init__(self,c):self.c=c
 def label(self,x,y,s,pt=10,a='c'):
  s=eq.encode(s)
  draw(self.c,x,y+eq.mid(s,pt),s,pt,'lt',.02,a)
 def ln(self,x,y,x1,y1,wt=.78):line(self.c,x,y,x1,y1,.03,wt)
 def arr(self,x,y,x1,y1,wt=.74,sz=4.2):arrow(self.c,x,y,x1,y1,sz,wt)
 def dash(self,x,y,x1,y1):
  self.c.saveState();self.c.setDash(2.25,1.75);line(self.c,x,y,x1,y1,.14,.59);self.c.restoreState()
 def curve(self,x,y,w,A,cycles,f=math.sin,dash=False):
  c=self.c;c.saveState();c.setLineWidth(.96);c.setStrokeGray(.025)
  if dash:c.setDash(4,2)
  p=c.beginPath()
  for i in range(301):
   t=cycles*i/300
   (p.lineTo if i else p.moveTo)(x+w*t,H-y+A*f(t*2*math.pi))
  c.drawPath(p);c.restoreState()
 def axis(self,x,y,right,top,bottom,ver,hor):
  self.arr(x-3,y,right,y);self.arr(x,bottom,x,top)
  self.label(x-3,y+6,'O',9,'r')
  self.label(x+4,top+5,ver,9.4,'l')
  if hor:self.label(right,y+6.5,hor,9.6,'r')
 def dot(self,x,y):self.c.setFillGray(.015);self.c.circle(x,H-y,1.28,fill=1,stroke=0)
 def displacement(self):
  c=self.c;x=50;y=44;r=39
  c.setStrokeGray(.06);c.setLineWidth(.86)
  c.circle(x,H-y,r,stroke=1,fill=0)
  for a,b in [(-13,-26),(13,-26),(-26,-12),(0,-12),(26,-12),(-26,12),(0,12),(26,12),(-13,26),(13,26)]:
   u,v=x+a,y+b
   self.ln(u-2.5,v-2.5,u+2.5,v+2.5,.79)
   self.ln(u-2.5,v+2.5,u+2.5,v-2.5,.79)
  self.ln(x,y,x+23,y,.67);self.dot(x,y);self.dot(x+23,y)
  self.label(x-7,y,'O',10.9);self.label(x+29.5,y,'P',10.9)
 def chords(self):
  c=self.c;x=53;y=52;r=46;ri=r/math.sqrt(2)
  # Set the height so that the two chords have the measured 3 : 4.6 ratio.
  q=(3/4.6)**2
  h=math.sqrt((ri*ri-q*r*r)/(1-q))
  c.setStrokeGray(.06);c.setLineWidth(.74)
  for R in (r,ri):
   c.circle(x,H-y,R,stroke=1,fill=0)
   a=math.sqrt(R*R-h*h)
   for u in (x-a,x+a):self.dot(u,y+h)
  self.ln(2,y+h,107,y+h)
  self.dash(x,y,x,y+h)
  self.ln(x,y+h-4,x+4,y+h-4,.61);self.ln(x+4,y+h-4,x+4,y+h,.61)
  self.dot(x,y);self.label(x-7,y-3,'O',10.2);self.label(x-6,y+9,'h',9.6)
  for R,theta,tag in [(ri,-.31,'k'),(r,-.77,'k + 5')]:
   a=x+R*math.cos(theta);b=y+R*math.sin(theta)
   self.ln(a,b,105,b-4,.54)
   self.label(108,b-4,tag,9.2,'l')
 def rod(self,n):
  c=self.c; a=11; b=135 if n==13 else 146
  x=a+(b-a)*(.2 if n==13 else 2/3)
  rect(c,a,40,b-a,4,.96);c.setLineWidth(.84);c.setStrokeGray(0);c.rect(a,H-44,b-a,4,fill=0,stroke=1)
  self.dash(x,6,x,80 if n==13 else 90);self.dot(x,42)
  if n==13:
   for xx,yy,s in [(5,42,'a'),(141,42,'b'),(x+9,8,'O₁'),(x+9,81,'O₂'),(x+8,50,'O')]:self.label(xx,yy,s)
   self.arr(107,33,107,10)
   self.label(120,18,r'$\vec B$',11)
   self.arr(x-10,32,x-10,11)
   self.label(x-19,18,r'$\omega$',11)
   self.ln(a,46,a,60,.53);self.ln(x,53,x,60,.53)
   self.arr(a+12,56,a,56,.6,3.6);self.arr(a+12,56,x,56,.6,3.6)
   self.label((a+x)/2,73,r'$\frac{L}{5}$',9.6)
  else:
   for xx,yy,s in [(a,34,'A'),(b,34,'B'),(x-8,34,'C'),(x+7,8,'O'),(x+10,90,'O′')]:self.label(xx,yy,s,10.1)
   for l,r,t in [(a,x,r'$\frac{2L}{3}$'),(x,b,r'$\frac{L}{3}$')]:
    m=(l+r)/2
    for i in (l,r):self.ln(i,49,i,72,.46)
    self.arr(m-11,60,l,60,.62,3.3);self.arr(m+11,60,r,60,.62,3.3)
    self.label(m,60,t,9.65)
   for xc,t in [(45,r'$\vec B$'),(76,r'$\omega$')]:
    self.arr(xc,32,xc,9);self.label(xc-10,18,t,10.5)
 def current(self):
  x=29;y=51;d=24;h=35
  self.arr(x,96,x,2);self.arr(x-3,y,182,y)
  self.label(x+7,8,'i',11);self.label(177,43,'t',11)
  for j,v,lab in [(1,-1,r'$I_m$'),(3,1,r'$-I_m$')]:
   self.dash(x,y+v*h,x+j*d,y+v*h)
   self.dash(x+j*d,y+v*h,x+j*d,y)
   self.label(x-4,y+v*h,lab,10.5,'r')
  corners=[(0,0),(1,-1),(3,1),(5,-1),(6,0)]
  for (a,b),(u,v) in zip(corners,corners[1:]):
   self.ln(x+d*a,y+b*h,x+d*u,y+v*h,1.16)
  for j,t in enumerate([r'$\frac{T}{4}$',r'$\frac{T}{2}$',r'$\frac{3T}{4}$','T'],1):
   self.ln(x+j*d,y-2,x+j*d,y+2,.75)
   self.label(x+j*d,y+(-16 if j in (2,3) else 16),t,9.1)
 def angle(self):
  x,y,r=57,65,50
  c=self.c;c.setLineWidth(.89);c.setStrokeGray(.015);c.circle(x,H-y,r,fill=0,stroke=1)
  self.arr(x,y,133,y);self.label(127,55,'x',11);self.label(x,y+9,'O',10.6)
  def pt(a,v):return x+v*math.cos(a*math.pi/180),y-v*math.sin(a*math.pi/180)
  for a in [45,130]:
   self.arr(x,y,*pt(a,r),1.12,5)
   self.arr(*pt(a-11,r+5),*pt(a+10,r+5),.89,4)
   self.label(*pt(a+5,r+13),r'$\omega$',10)
  self.label(105,9,r'$t=0$',10.4);self.label(17,9,'时刻 t',9.3)
  for a,b,v in [(0,45,17),(45,130,23)]:
   for t in range(a,b,5):self.ln(*pt(t,v),*pt(t+5,v),.76)
   self.arr(*pt(b-7,v),*pt(b,v),.76,3.2)
  self.label(86,54,r'$\frac{\pi}{4}$',8.35)
  self.label(59,31,r'$\pi t$',9)
 def amplitude(self):
  x=25;y=45;d=85
  self.axis(x,y,144,4,87,'x','t')
  self.curve(x,y,d,-30,1.29,math.cos);self.curve(x,y,d,15,1.29,math.cos,True)
  self.dash(x,y-15,x+d,y-15);self.dash(x,y+30,x+d,y+30)
  self.label(x-5,y-15,r'$\frac{A}{2}$',9.45,'r');self.label(x-4,y+30,'−A',9.6,'r')
  self.label(x+d*.5+8,10,'x₁',10.5);self.label(x+d+6,24,'x₂',10.5)
 def velocity(self):
  x=29;y=52;d=70;h=27
  self.axis(x,y,157,3,94,r'$v\,(\mathrm{m\,s^{-1}})$','t (s)')
  self.curve(x,y,d,h,1.66,lambda t:math.sin(t+math.pi/6))
  self.dash(x,y-h,x+d/6,y-h)
  self.label(x-5,y-h-5,'vₘ',9.75,'r')
  self.label(x-4,y-h/2,r'$\frac{v_m}{2}$',8.78,'r')
 def sources(self):
  self.ln(3,47,127,47,1)
  for x,t in [(22,'P'),(78,'S₁'),(114,'S₂')]:
   self.ln(x,43,x,51);self.label(x,61,t,11.6)
  for x in (78,114):self.ln(x,26,x,41,.65)
  self.arr(96,33,78,33);self.arr(96,33,114,33)
  self.label(96,14,r'$\frac{\lambda}{4}$',9.6)
 def quarter(self):
  x=19;y=61;d=92
  self.axis(x,y,152,28,97,'y','x')
  self.ln(15,14,31,14,1.05);self.label(49,14,r'$t=0$',9.7)
  self.dash(83,14,102,14)
  self.label(126,14,r'$t=\frac{T}{4}$',9.3)
  self.curve(x,y,d,24,1.32);self.curve(x,y,d,-24,1.32,math.cos,True)
  self.label(x-4,y-24,'A',10,'r');self.label(x-3,y+24,'−A',10,'r')
  self.dash(x,y-24,x+d*.5,y-24);self.dash(x+d*.5,y-24,x+d*.5,y)
  self.dot(x+d*.5,y);self.dot(x+d*.5,y-24);self.label(x+d*.5-1,y+10,'x₁',10,'r')
 def wave(self,n):
  x=32;y=60;h=39
  if n==175:
   d=88;self.axis(x,y,192,2,117,'y (m)','x (m)');self.curve(x,y,d,h,1.665)
   self.dash(x,y-h,x+d/4,y-h);self.dash(x,y-h/2,x+5*d/12,y-h/2);self.dash(x+5*d/12,y,x+5*d/12,y-h/2)
   self.label(x-2,y-h,'0.01',9.6,'r');self.label(x-2,y-h/2,'0.005',9.6,'r')
   self.label(x+5*d/12,y+9,'P',10.45)
   for k in [1,1.5]:
    self.dash(x+d*k,y,x+d*k,y+21)
    self.arr(x+1.25*d,y+20,x+d*k,y+20)
   self.label(x+1.25*d,y+29,'100',9.8)
   self.label(125,9,r'$u=200\,\mathrm{m\,s^{-1}}$',9.5)
   self.arr(114,18,95,18,.86,4.15)
  else:
   d=76;self.axis(x,y,175,2,111,'y (m)','x (m)');self.curve(x,y,d,-h,1.65)
   for k in range(1,8):
    self.ln(x+k*d/4,y,x+k*d/4,y-2.8)
    if k<=4:self.label(x+k*d/4+(3.5 if k==2 else 0),y+(-8 if k==1 else 9),str(k),9.5)
   self.dash(x,y+h,x+d/4,y+h);self.dash(x+d/4,y,x+d/4,y+h)
   self.label(x-3,y+h,'−0.10',9.55,'r')
   self.label(136,9,r'$u=330\,\mathrm{m\,s^{-1}}$',9.55)
   self.arr(115,18,135,18,.88,4.35)
def render(c,n,x,y,w):
 a,b=sizes[n];z=w/a
 if c is not None:
  c.saveState();c.translate(x,H-y-H*z);c.scale(z,z)
  d=Drawing(c)
  if n==281:d.displacement()
  elif n==291:d.chords()
  elif n in (13,36):d.rod(n)
  elif n in (175,177):d.wave(n)
  else:{29:d.current,67:d.angle,78:d.amplitude,84:d.velocity,132:d.sources,155:d.quarter}[n]()
  c.restoreState()
 return y+z*b
def png(n,scale=4):
 a,b=sizes[n];buf=io.BytesIO()
 cv=Canvas(buf,pagesize=(a,b),invariant=True);cv.translate(0,b-H);render(cv,n,0,0,a);cv.save()
 doc=pdfium.PdfDocument(buf.getvalue());p=doc[0]
 out=io.BytesIO();p.render(scale=scale,grayscale=True).to_pil().save(out,format='PNG')
 p.close();doc.close()
 return out.getvalue()
