"""Vertical layout. Preserve measured handwriting space across editions."""
from revbase import *
from edition import RULES
folio=json.loads((root/'design/folios.json').read_text('utf8')) if (root/'design/folios.json').exists() else {}
for code in names:
 if code not in builtin:
  row=json.loads((root/('revised'+code+'.json')).read_text('utf8'))
  folio[code]={'space':{x['n']:x['space'] for x in row['items']}}
def floor(code):return {int(k):v for k,v in folio[code]['space'].items()}
def front_end(items,ans):
 return (138 if ans else 164)+len(set(x['chap']for x in items))*(24 if ans else 27)
def select_pages(items,ans,question,sections,first_y=57):
 c=items[0]['subject']
 mins=floor(c)
 m=len(items)
 first=front_end(items,ans) if first_y is None else first_y
 h=[question(None,t,0,ans) for t in items]
 gap=[5.3 if ans else mins[it['n']]*mm+1.6 for it in items]
 br=[j==0 or row['sec']!=items[j-1]['sec'] for j,row in enumerate(items)]
 newch=[j==0 or row['chap']!=items[j-1]['chap'] for j,row in enumerate(items)]
 def cost(j,i):
  if j==i:return 29 if ans else 32
  if br[j]:return (35 if ans else 42) if newch[j] else (30 if ans else 34)
  return 0
 def top(i):return first if not i else 57
 best={m:(0,None)}
 for i in range(m-1,-1,-1):
  y=top(i);opts=[]
  for j in range(i,m):
   y+=cost(j,i)+h[j]+gap[j]
   if y>bottom+.02:break
   # Prefer chapter changes and topic boundaries as page breaks.
   slack=bottom-y
   score=best[j+1][0]+165+slack*slack/(1780 if ans else 1380)
   if j+1<m:
    if not newch[j+1] and not ans:
     score+=7
    if not br[j+1]:
     if br[j]and h[j]+gap[j]<160:score+=40 if not ans else 15
     if items[j]['topic']==items[j+1]['topic']:score+=5 if not ans else 2
    if not ans and newch[j] and i!=j and h[j]+gap[j]<175:score+=22
   if i==j and h[j]+gap[j]<310:score+=45
   if j+1==m:score-=slack**2/3600
   opts.append((score,j+1))
  if not opts:raise ValueError(f"{names[c]} {items[i]['n']:03d} {'答案' if ans else '题目'}本页放不下。请拆分长题、缩小附图或调整留白。")
  best[i]=min(opts)
 pages=[];i=0
 while i<m:
  end=best[i][1];pg=[]
  y=top(i)
  for j in range(i,end):
   headcost=cost(j,i);y+=headcost
   pg.append([items[j],y,y+h[j],gap[j],headcost!=0]);y+=h[j]+gap[j]
  spare=max(0,bottom-y)
  weights=[(1 if ans else min(105,max(23,r[3]))) for r in pg]
  delta=0
  for k,r in enumerate(pg):
   r[1]+=delta;r[2]+=delta
   add=min(spare*weights[k]/sum(weights), 3.3 if ans else max(23,r[3]*.75))
   r[3]+=add;delta+=add
  assert pg[-1][2]+pg[-1][3]<=bottom+.03
  pages.append(pg);i=end
 return pages

def planning(items,ans,question,sections,first_y=None):
 if first_y is not None:return select_pages(items,ans,question,sections,first_y)
 c=items[0]['subject']
 grid=folio[c]['key' if ans else 'retry'];lookup={it['n']:it for it in items}
 assert [it['n'] for it in items]==sum(grid,[]),'Question order has changed. Refresh folios before printing.'
 minimum=floor(c);out=[]
 for pn,nums in enumerate(grid,1):
  bunch=[lookup[n]for n in nums]
  cap=bottom+5
  first=front_end(items,ans) if pn==1 else 57
  minstart=first-(14 if pn==1 else 3)
  h=[question(None,t,0,ans) for t in bunch]
  heads=[i==0 or t['sec']!=bunch[i-1]['sec']for i,t in enumerate(bunch)]
  change=[i!=0 and t['chap']!=bunch[i-1]['chap']for i,t in enumerate(bunch)]
  floor_heads=[(26 if ans else 29) if q else 0 for q in heads]
  ideal_heads=[((35 if ans else 42) if diff else (30 if ans else 33)) if q else 0 for q,diff in zip(heads,change)]
  floor_gap=[3.7 if ans else minimum[n]*mm for n in nums]
  target_gap=[6.6 if ans else z+2 for z in floor_gap]
  base=minstart+sum(h)+sum(floor_gap)+sum(floor_heads)
  ideal=first+sum(h)+sum(target_gap)+sum(ideal_heads)
  assert base<=cap+.02,(c,pn,ans,base,cap)
  # Lock page numbers and every measured minimum. Compress only excess leading.
  alpha=min(1,max(0,(cap-base)/(ideal-base)))
  mix=lambda a,b:a+(b-a)*alpha
  y=mix(minstart,first)
  slack=max(0,bottom-ideal)
  weights=[1 if ans else max(20,min(140,r)) for r in target_gap]
  if not ans and len(weights)>1:weights[-1]*=.78
  pg=[]
  for j,it in enumerate(bunch):
   hh=mix(floor_heads[j],ideal_heads[j])
   y+=hh
   extra=min(slack*weights[j]/sum(weights),4.4 if ans else max(24,target_gap[j]*.8))
   gap=mix(floor_gap[j],target_gap[j])+extra
   pg.append([it,y,y+h[j],gap,heads[j]])
   y+=h[j]+gap
  assert y<=cap+.025
  out.append(pg)
 return out
