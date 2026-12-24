"""The public edition is a positive list of original exercise IDs, including their order."""
from pathlib import Path
import json, re, sys, zipfile
import pypdfium2 as pdf
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]
site=ROOT/'docs'
skill=ROOT/'skills/exam-killer'
sys.path.insert(0,str(skill/'scripts'))
from common import LOCK,settings,load
from study import window
from mindmap import from_project,render
from audit590 import rounds
def span(a,b):return list(range(a,b+1))
allow={'or':span(1,16)+span(30,34),'ph':span(32,35)+span(68,73)+span(168,174)+span(243,246),
       'ds':span(17,24)+span(61,64)+span(87,90)+span(126,129),'cx':span(1,372)}
class SafeFragment(HTMLParser):
    def handle_starttag(self,tag,attrs):
        assert tag not in {'script','iframe','embed','object','link','form','style','base','video','audio','source'}
        for k,v in attrs:
            assert not k.startswith('on') and k not in {'href','srcdoc','xlink:href','action'}
            if k=='src':assert tag=='img' and v.startswith('data:image/png;base64,')
            if k=='style':assert 'url(' not in v.lower()
def check():
    a=skill/'assets'
    assert set(settings(LOCK)['课程'])==set(allow)
    assert {p.name for p in (site/'samples').iterdir()}==set(allow)
    assert {p.name for p in a.iterdir() if p.is_dir()}=={'公开样例','prompts','study'}
    assert {p.stem for p in (a/'prompts').glob('*.json')}==set(allow)
    for p in (a/'study').iterdir():
        c,n,tail=p.name.split('-',2)
        assert int(n) in allow[c] and tail.endswith('.png')
    assert {p.name for p in (LOCK/'数据').iterdir()}=={'pic','design','formula','image_names.json',*('revised'+c+'.json' for c in allow)}
    assert not any(p.suffix in {'.zip','.pdf','.xlsx','.bundle'} and p.name!='mathjax.zip' for p in skill.rglob('*'))
    art=set()
    for c,ids in allow.items():
        dr=site/'samples'/c
        names={'exercises.pdf','answers.pdf','solutions.md','mindmap.html','questions.json'}
        if c=='cx':names.update(['checklist.pdf','retry.html'])
        assert {p.name for p in dr.iterdir()}==names
        rows=load(dr/'questions.json')['questions']
        items=load(LOCK/'数据'/('revised'+c+'.json'))['items']
        assert [x['n'] for x in rows]==[x['n'] for x in items]==ids
        assert list(map(int,load(a/'prompts'/f'{c}.json')))==ids
        assert [int(n) for n in re.findall(r'<a id="q(\d+)"></a>',(dr/'solutions.md').read_text('utf8'))]==ids
        assert render(from_project(LOCK,c)).strip()==(dr/'mindmap.html').read_text('utf8').strip()
        assert set(rounds.suggest(items))<=set(ids)
        assert window(LOCK,c,first=True)['范围内题数']==len(rounds.suggest(items))
        for x in items:
            if x.get('diagram'):art.add(x['diagram'])
            assert set(x.get('related',[]))<=set(ids)
        for x in rows:
            for key in ['readQ','readA','why']:
                parser=SafeFragment();parser.feed(x[key]);parser.close()
        for what,key in [('exercises','page'),('answers','apage')]:
            found=[]
            with pdf.PdfDocument(dr/(what+'.pdf')) as doc:
                for i,page in enumerate(doc,1):
                    found.extend((int(n),i) for n in re.findall(r'(?m)^(\d{3})\.',page.get_textpage().get_text_bounded()))
            assert found==[(q['n'],q[key]) for q in rows],(c,key,len(found))
        print(c,len(ids),'public IDs, original order, PDF pages, solutions, hints and mind maps OK')
    assert {p.name for p in (LOCK/'数据/pic').iterdir()}==art
    s=(site/'samples/cx/retry.html').read_text('utf8')
    books=json.JSONDecoder().raw_decode(s.split('const books=',1)[1])[0]
    assert len(books)==1 and books[0]['code']=='cx'
    assert [q['n'] for q in books[0]['qs']]==allow['cx']
    assert books[0]['key']==load(LOCK/'定稿指纹.json')['题目']['cx']['记录标识']
    for p in [ROOT/'README.md',site/'index.html',skill/'references/courses.md']:
        s=p.read_text('utf8')
        for code,n in re.findall(r'course=(\w+)&(?:amp;)?n=(\d+)',s):
            assert int(n) in allow[code],(p,code,n)
        assert not any(x in s for x in ['three-courses.zip','print-only.zip','604 题','604 道题'])
    for p in (ROOT/'docs').rglob('*'):
        if p.suffix.lower() in {'.html','.js','.md','.json'}:
            assert not re.search(r'(?:file:/+|[A-Za-z]:[\\/]Users[\\/]|wxid_\w{5,})',p.read_text('utf8'),re.I),p.name
    print('Full example and offline reprint data verified.')
if __name__=='__main__':check()
