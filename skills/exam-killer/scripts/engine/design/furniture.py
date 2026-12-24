"""Reusable grayscale running titles for the offline A4 PDF export."""
from design.style import *
import base64
import pypdfium2 as pdfium
def make_paper(code,items):
 labels={}
 desc=names[code]
 def label(k,content):
  x=1
  for name,size,face,color,gap in content:
   x+=gap+width(name,size,face)
  labels[k]=[math.ceil(x)+2,content]
 for q in [False,True]:
  kind='答案' if q else '习题'
  label('a' if q else 'q',[(desc,16.4,'title',0,0),('二刷'+kind,11.2,'cn',.16,14)])
  label('origin' if q else 'check',[(('对应习题' if q else '本页答案'),8.7,'cn',.2,0)])
 for r,name in ranks.items():
  label(r,[(r,13.4,'tier',.05,5),(name,10.2,'bd',.13,21)])
 for sec,ch in groupby(items,key=lambda z:z['sec']):
  it=next(ch);n,name=split(it)
  label(sec,[(f'第 {n} 章    {name}',11.4,'title',.02,0),(it['rank'],12.4,'tier',.05,15),(ranks[it['rank']],10.0,'bd',.14,9)])
 buf=io.BytesIO()
 cv=Canvas(buf,pagesize=A4,pageCompression=1,invariant=True)
 for wd,content in labels.values():
  x=1
  for t,size,face,g,dx in content:
   x+=dx
   draw(cv,x,18,t,size,face,g);x+=width(t,size,face)
  cv.showPage()
 cv.save()
 doc=pdfium.PdfDocument(buf.getvalue());ret={}
 for i,k in enumerate(labels):
  pg=doc[i]
  wid=labels[k][0]
  bmp=pg.render(scale=5,grayscale=True,crop=(0,H-25,W-wid,0))
  im=bmp.to_pil().convert('L').copy()
  binary=io.BytesIO();im.save(binary,format='PNG',optimize=True)
  ret[k]=[wid,base64.b64encode(binary.getvalue()).decode('ascii')]
  bmp.close();pg.close()
 doc.close()
 assert not missing,missing
 return ret
