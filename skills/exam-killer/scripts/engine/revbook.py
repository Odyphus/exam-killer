from design.style import *
from design.plan import planning,floor
from design.front import start as start_page
def iojson(f):return json.loads(f.read_text('utf-8-sig'))
def savej(f,d):f.write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf-8')
def sections(items):
 sec=[]
 for s,chunk in groupby(items,key=lambda t:t['sec']):
  li=list(chunk);sec.append((s,li[0]['n'],li[-1]['n']))
 return sec
def plan(items,ans):return planning(items,ans,question,sections)
def writebook(name,code,items,ans,folder):
 kind='答案册' if ans else '习题册'
 fname=folder/(('02_' if ans else '01_')+name+'_'+kind+'.pdf')
 pages=plan(items,ans);np=len(pages)
 pair={it['n']:i for i,pg in enumerate(plan(items,not ans),1) for it,*_ in pg}
 cv=Canvas(str(fname),pagesize=A4,pageCompression=1,invariant=True)
 cv.setTitle(name+' · '+kind);cv.setAuthor('期末复习')
 se=sections(items);ids={s:i for i,(s,_,_) in enumerate(se)}
 itemmap=byid(items)
 labels={s:describe(g) for s,g in groupby(items,key=lambda z:z['sec'])}
 where={it['n']:pn for pn,page in enumerate(pages,1) for it,*_ in page}
 man={'questions':[],'toc':{'pages':[1],'entries':[],'return_page':1},'bottom_mm':15}
 retry=[]
 for pn,page in enumerate(pages,1):
  cv.bookmarkPage('p'+str(pn))
  if pn==1:
   start_page(cv,code,ans,items,pages,where,man,labels)
  else:
   topbar(cv,page[0][0],ans,end=page[-1][0])
  prev_chap=None if pn==1 or page[0][0]['chap']!=page[-1][0]['chap'] else page[0][0]['chap']
  for j,(it,y,e,g,show) in enumerate(page):
   n=it['n'];s=it['sec'];idx=ids[s]
   if show:
    if n==se[idx][1]:
     cv.bookmarkPage('sec'+str(idx),fit='XYZ',left=0,top=H-y+39,zoom=0)
     if it['rank']=='A':
      cv.bookmarkPage('chap'+str(idx),fit='XYZ',left=0,top=H-y+39,zoom=0)
      cv.addOutlineEntry(it['chap'],'chap'+str(idx),level=0)
     cv.addOutlineEntry(it['rank']+'  '+ranks[it['rank']],'sec'+str(idx),level=1)
    section(cv,it,y,prev_chap!=it['chap'])
   prev_chap=it['chap']
   end=question(cv,it,y,ans)
   assert abs(end-e)<.01 and end+g<bottom+5.1,(n,end,g)
   if ans and j+1<len(page) and page[j+1][0]['sec']==s:
    line(cv,78,end+g*.35,right-2,end+g*.35,.815,.36)
   blk=0 if ans else floor(code)[n]
   assert g+.03>=blk*mm
   man['questions'].append(dict(id=str(n).zfill(3)+'.',page=pn,slots=0 if ans else int(bool(it.get('choice') or it.get('opts'))),blank_mm=blk))
   retry.append(dict(n=n,sec=s,chap=it["chap"],rank=it["rank"],old=it["old"],form=it["form"],page=pn,top=round(y-2,1),bottom=round(end+.5,1),space=blk))
  lo,hi=pair[page[0][0]['n']],pair[page[-1][0]['n']]
  pairtext=str(lo)+('–'+str(hi) if lo!=hi else '')
  foot(cv,pn,np,pairtext,ans)
  cv.linkRect('','p1',(right-53,15,right+2,34),thickness=0,relative=0)
  cv.showPage()
 cv.save()
 suffix='a' if ans else 'q'
 savej(root/('rev'+code+'_'+suffix+'_layout.json'),man)
 savej(root/('rev'+code+('_key.json' if ans else '_retry.json')),dict(name=name,code=code,file=fname.relative_to(root.parent).as_posix(),questions=retry))
 print(fname.name,np,'pages',len(items),'items',len(se),'sections')
 return where

def build(code):
 from revmd import buildmd
 if code not in builtin:
  import open_course
  return open_course.build(code)
 items=make(code);name=names[code];folder=out/name;folder.mkdir(exist_ok=True,parents=True)
 assert sorted(it['old']for it in items if it['old'])==list(range(1,short[code]+1))
 savej(root/('revised'+code+'.json'),dict(items=items))
 savej(root/'formula'/('revisedDisplay'+code+'.json'),dict(items=[
  {'n':z['n'],'why':notation.convert(code,z['n'],z['why'],'why')}for z in items]))
 qpages=writebook(name,code,items,False,folder)
 apages=writebook(name,code,items,True,folder)
 buildmd(code,name,items,folder,qpages,apages,iojson(root/('full'+code+'.json'))['intro'])
if __name__=='__main__':
 for code in sys.argv[1:] or names:build(code)
 if missing:raise ValueError(sorted(missing))
 savej(root/'revretry_input.json',[iojson(root/('rev'+code+'_retry.json')) for code in names if (root/('rev'+code+'_retry.json')).exists()])
