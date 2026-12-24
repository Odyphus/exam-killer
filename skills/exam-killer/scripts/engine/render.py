"""在隔离的版本目录中运行。上层负责数据校验、打包及验收。"""
from pathlib import Path
import json, os, subprocess, sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
os.environ['PRINT_STYLE']='book'
os.environ['STUDY_PDF_FOLDER']='成品'

def render():
    from revbook import build, names, out, root, make, builtin, iojson, savej, missing
    from audit590.reprint import print_set
    if len(sys.argv) > 1:
        print_set(sys.argv[1],sys.argv[2],out,legacy='--legacy' in sys.argv)
        return
    import rev_mobile, revtool
    for c in names:
        build(c)
        # Some approved reader diagrams predate the PDF font change.
        # Freeze only the affected mobile fragments in this exact edition.
        fixed=iojson(root/'mobile_fixed.json') if c in builtin else {}
        rows=[]
        for item in make(c):
            rows.append([fixed.get(f"{c}/{item['n']}/{j}",s) for j,s in enumerate(rev_mobile.mobile(item))])
        savej(root/('revMobile'+c+'.json'),rows)
    if missing:
        raise ValueError('字体不含这些字符，请用数学公式或附图表达 '+repr(sorted(missing)))
    j=root/'revretry_input.json'
    savej(j,[iojson(root/('rev'+c+'_retry.json')) for c in names])
    if set(names)==builtin:
        from audit590.marks import build as marks
        marks()
    else:
        from open_course import checklist
        checklist(names,out/'二刷勾题单.pdf')
    node=os.environ['BANK_NODE']
    subprocess.run([node,str(root/'rev_render.cjs')],check=True,cwd=root,timeout=150)
    revtool.build(j,out/'二刷选题.html')
    if missing:
        raise ValueError('以下字符字库缺失 '+repr(sorted(missing)))

if __name__=='__main__':
    render()
