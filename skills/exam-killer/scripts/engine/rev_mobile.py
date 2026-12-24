from revbook import *
import base64,html
import pypdfium2 as pdfium
def data_url(b):return 'data:image/png;base64,'+base64.b64encode(b).decode('ascii')
def vector(it,one=None):
    if one=='cycles':f=lambda cv,it,y:graph(cv,it,y,True)
    elif one:
        caption,t=one
        f=lambda cv,it,y:tree(cv,78,y,464,t,caption,it['n'] in (121,122))
    else:f=graph
    h=f(None,it,0)
    if h<1:return ''
    buf=io.BytesIO()
    cv=Canvas(buf,pagesize=A4,invariant=True)
    f(cv,it,4);cv.save()
    doc=pdfium.PdfDocument(buf.getvalue())
    page=doc[0]
    bounds=[o.get_bounds() for o in page.get_objects()]
    lo=min(t[0] for t in bounds)
    hi=max(t[2] for t in bounds)
    mid=(lo+hi)/2
    wid=max(211,hi-lo+17)
    im=page.render(scale=3,grayscale=True,crop=(max(0,mid-wid/2),H-h-8,max(0,W-mid-wid/2),0)).to_pil().convert('L')
    PNG=io.BytesIO();im.save(PNG,format='PNG')
    page.close();doc.close()
    return data_url(PNG.getvalue())
def esc(s):
    return html.escape(str(s),quote=True)
def tab(tt,em=(),it=None):
    return '<div class="scrolltable"><table>'+''.join('<tr>'+''.join('<td'+(' class="em"' if (i,j) in em else '')+'>'+(notation.browser(it,cell) if it else esc(cell))+'</td>'for j,cell in enumerate(r))+'</tr>' for i,r in enumerate(tt))+'</table></div>'
def text(it,s):
    out=[]
    for tables,l in groupby(s.splitlines(),key=lambda z: z.startswith('|') and z.endswith('|')):
        if tables:out.append(tab([row[1:-1].split('|')for row in l],it=it))
        else:
            for row in l:
                code='class="fixed"' if row.startswith('    ') or (';' in row and not re.search('[一-龥]',row))else ''
                out.append('<div '+code+'>'+notation.browser(it,row)+'</div>')
    return ''.join(out)
def media(url,t):
    if not url:return ''
    return '<div class="visual"><img alt="'+esc(t)+'" src="'+url+'"></div>'
def mobile(it):
    s=text_for_print(it)
    if it.get('diagram'):s=s.replace('右图中','图中').replace('如右图','如图')
    q=text(it,s)
    if it.get('diagram'):
        b=figures.png(it['n']) if figures.select(it) else (root/'pic'/it['diagram']).read_bytes()
        assert b.startswith(b'\x89PNG')
        q+=media(data_url(b),'本题所附图形和图中标注')
    else:q+=media(vector(it,False),'题目附图')
    if it.get('opts'):
        q+='<ol type="A">'+''.join('<li>'+notation.browser(it,x)+'</li>' for x in it['opts'])+'</ol>'
    if it['subject']=='or' and it['n'] in coach.ALL:
        q+='<div class="coach">'+esc(coach.label(it['n']))+'</div>'
    a=text(it,compact_text(it))
    if it['subject']=='ds' and it['n'] in (2,68,70):a+=media(vector(it,'cycles'),'有向图，双向箭头表示两条反向弧')
    if it['subject']=='ph' and it['n'] in (18,29):a+=media(vector(it,'cycles'),'电动势随时间的分段图，空心圆表示折点处导数不存在')
    table=answer_table(it)
    if table:a+=tab(table[0],table[3],it)
    for one in paneldata(it):a+=media(vector(it,one),one[0] or '答案示意图')
    return [q,a]
if __name__=='__main__':
    for c in names:
        data=[mobile(it) for it in make(c)]
        print(c,len(data),sum('data:image' in q for q,a in data),sum('data:image' in a for q,a in data))
        savej(root/('revMobile'+c+'.json'),data)
