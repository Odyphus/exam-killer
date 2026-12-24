"""Compare downloaded PDF objects to the exact data that the offline page used."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from audit import parse_selector, pdfcheck
from pypdf import PdfReader

def check(version,folder):
    groups,blob=parse_selector(version/'成品/二刷选题.html')
    for width in [1365,390]:
        progress=load(folder/f'{width}_progress.json')
        entry=next(b for b in progress['books']if b['code']==progress['active'])
        code=entry['code'];group=groups[code]
        ids=[q['n']for q in group['qs']if q['n']in entry['s']]
        pair=[]
        for key,filename in [(False,'questions'),(True,'answers')]:
            pdf=folder/f'{width}_{filename}.pdf'
            book=PdfReader(pdf);received=[]
            pdfcheck(pdf)
            pair.append(book.metadata.title.split(" · ")[-1])
            data=blob[code+('-key' if key else '')]
            images={}
            for item in group['qs']:
                q=item['answer'] if key else item
                w,h,idx,n=q['img']
                images[digest(data[idx:idx+n])]=q
            for page in book.pages:
                resources=page['/Resources']['/XObject']
                positions=[]
                for op in page.get_contents().get_data().split(b'Q\n'):
                    if b'EmbeddedPdfPage-' not in op:continue
                    name=re.search(rb'(/EmbeddedPdfPage-\d+) Do',op)[1].decode()
                    image=resources[name]['/Resources']['/XObject']['/Q']
                    need(image['/ColorSpace']=='/DeviceGray','导出出现非灰度图片。')
                    q=images[digest(image._data)]
                    received.append(q['n'])
                    matrices=re.findall(rb'([\d.]+) 0 0 ([\d.]+) ([\d.]+) ([\d.]+) cm',op)
                    y=float(matrices[0][3]);scale=float(matrices[2][1])
                    need(y>=q['space']*72/25.4+36.9 and y+q['h']*scale<790,'导出页边或答题空间不足。')
                    if positions:
                        py,space=positions[-1]
                        need(py-y-q['h']*scale>=space*72/25.4+(6.9 if key else 11.9),'题间空间不足。')
                    positions.append((y,q['space']))
                need(positions,'导出出现空页。')
            need(received==ids,'二刷导出题号或顺序不符。')
        need(pair[0]==pair[1]and pair[0].startswith(code.upper()+'-'),'题册和答案配对码不一致。')
        print(width,code,len(ids),'道题的导出、黑白、图像、空间和配对码均符合要求。')
if __name__=='__main__':
    check(Path(sys.argv[1]),Path(sys.argv[2]))
