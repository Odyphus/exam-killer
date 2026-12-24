"""从聊天中的题号生成两册。如 reprint.py 运筹学 '3、5、7、16、18–21' 。按原顺序，保留题号。"""
from pathlib import Path
import sys, re, unicodedata, argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from revbook import *
from pypdf import PdfReader
def course(s):
 d={v:k for k,v in names.items()}
 d.update({k:k for k in names})
 d.update({'大物':'ph','物理':'ph','数构':'ds','数据结构':'ds','运筹':'or'})
 return d[s.strip().lower()]
def pick(raw,n):
 s=unicodedata.normalize('NFKC',raw).replace('第','').replace('题','')
 s=re.sub(r'\s*(?:至|到|[-~～–—−])\s*','-',s.strip())
 if not s:raise ValueError('题号为空')
 nums=set()
 for r in re.split(r'[，,;；、。/\s]+',s.strip(' \n,;、。')):
  if not re.fullmatch(r'[0-9]+(?:-[0-9]+)?',r):raise ValueError('无法识别题号 '+r)
  a,*b=map(int,r.split('-'));b=b[0] if b else a
  if not 1<=a<=b<=n:raise ValueError(f'{r} 超出 1–{n} 或顺序有误')
  nums.update(range(a,b+1))
 if not nums:raise ValueError('未选题')
 return sorted(nums)
def pageref(lo,hi):
 return str(lo)+('–'+str(hi) if lo!=hi else '')+' 页'
def selection(code,raw,legacy=False):
 rows=make(code)
 if legacy:
  lookup={z['old']:z['n'] for z in rows if z['old']}
  assert set(lookup)==set(range(1,short[code]+1))
  nums=sorted(lookup[n] for n in pick(raw,len(lookup)))
 else:
  nums=pick(raw,max(q['n'] for q in rows))
  lost=sorted(set(nums)-{q['n']for q in rows})
  if lost:raise ValueError('本版没有题号 '+str(lost))
 wanted=set(nums)
 return [z for z in rows if z['n'] in wanted]
def print_set(code,raw,folder,legacy=False,*,supplement=False):
 name=names[code];selected=selection(code,raw,legacy);nums=[z['n'] for z in selected]
 assert [it['n'] for it in selected]==nums
 if supplement:
  # Use a single chapter heading in the short insert.
  selected=[dict(z,sec=z['chap']) for z in selected]
 pgs=[planning(selected,a,question,sections,57) for a in [False,True]]
 pos=[{it['n']:p for p,pg in enumerate(pages,1) for it,*_ in pg} for pages in pgs]
 folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
 mark='补题' if supplement else '二刷'
 if supplement:assert code=='ph' and all(t.get('supplement') for t in selected)
 files=[folder/(key+'_'+name+'_'+mark+kind+'.pdf') for key,kind in [('01','习题册'),('02','答案册')]]
 if any(f.exists() for f in files):raise FileExistsError('已有文件，请指定新的文件夹')
 buffers=[]
 for ans,(pages,f) in enumerate(zip(pgs,files)):
  kind='答案册' if ans else '习题册';np=len(pages);buf=io.BytesIO()
  cv=Canvas(buf,pagesize=A4,pageCompression=1,invariant=True);cv.setAuthor('期末复习');cv.setTitle(name+' · '+mark+kind)
  for pn,page in enumerate(pages,1):
   draw(cv,left,43,name,17.5,'title')
   draw(cv,left+width(name,17.5,'title')+14,42,mark+kind,11.5,'cn',.15)
   draw(cv,right,41,f'共 {len(nums)} 题    ·    '+('精简版已转为原题号' if legacy else '281–294，按章节排列' if supplement else '保留原题号'),9.45,'cn',.2,'r')
   line(cv,left,53,right,53,.17,.65)
   last=None
   for idx,(it,y,e,g,show) in enumerate(page):
    n=it['n'];s=it['sec']
    if show:
     if pn==1 or it!=page[0][0] or pages[pn-2][-1][0]['sec']!=s:
      cv.bookmarkPage('s'+str(n),fit='XYZ',left=0,top=H-y+33,zoom=0)
      cv.addOutlineEntry(s,'s'+str(n),level=0)
     if supplement:
      no,t=split(it);lbl=f'第 {no} 章    {t}'
      draw(cv,left,y-13.5,lbl,12.35,'title')
      line(cv,left+width(lbl,12.35,'title')+14,y-17.8,right,y-17.8,.69,.43)
     else:section(cv,it,y,last!=it['chap'])
    last=it['chap']
    assert abs(question(cv,it,y,ans)-e)<.02 and e+g<=bottom+.2,(n,pn,e,g)
    if ans and idx+1<len(page)and page[idx+1][0]['sec']==s:line(cv,78,e+g*.35,right-2,e+g*.35,.815,.36)
   line(cv,left,H-37,right,H-37,.63,.45)
   draw(cv,left,H-23,('对应习题    ' if ans else '本页答案    ')+pageref(*(pos[1-ans][pg[0]['n']] for pg in (page[0],page[-1]))),8.7,'cn',.22)
   draw(cv,W/2,H-22,str(pn),11.2,'nf',.06,'c')
   draw(cv,right,H-23,'共 '+str(np)+' 页',8.7,'cn',.23,'r')
   cv.showPage()
  cv.save()
  rd=PdfReader(io.BytesIO(buf.getvalue()))
  assert len(rd.pages)==np and not missing,missing
  for page,pdf in zip(pages,rd.pages):
   lines=pdf.extract_text().splitlines()
   labels=[s.strip() for s in lines if re.fullmatch(r'\d{3}\.',s.strip())]
   assert labels==[f"{it['n']:03d}." for it,*_ in page],(labels,[it['n'] for it,*_ in page])
  buffers.append(buf.getvalue())
 for f,b in zip(files,buffers):f.write_bytes(b)
 print(folder,name,len(nums),'题',len(pgs[0]),'页习题',len(pgs[1]),'页答案',nums if len(nums)<=30 else '')
 return files
if __name__=='__main__':
 pa=argparse.ArgumentParser()
 pa.add_argument('subject',type=course)
 pa.add_argument('ids',nargs='+')
 pa.add_argument('--dir',type=Path)
 pa.add_argument('--legacy',action='store_true')
 ar=pa.parse_args()
 from datetime import datetime
 print_set(ar.subject,' '.join(ar.ids),ar.dir or (out/'二刷'/f"{names[ar.subject]}_{datetime.now():%Y%m%d_%H%M%S}"),legacy=ar.legacy)
