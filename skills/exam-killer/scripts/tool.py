"""Local, single-run workflow. Use python tool.py --help."""
from pathlib import Path
import os,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import argparse,importlib.metadata as md
from common import *

def health(deep=False):
    need(sys.version_info>=(3,11),'需要 Python 3.11 或更新版本。')
    need(__debug__,'请关闭 Python 的 -O 优化模式，确保排版检查生效。')
    results=['Python '+sys.version.split()[0],subprocess.check_output([node(),'-v'],encoding='utf8').strip()]
    major=results[1].lstrip('v').split('.')[0]
    need(major.isdigit() and int(major)>=20,'需要 Node.js 20 或更新版本，可通过 BANK_NODE 选择已有运行环境。')
    for dep in ('pypdf','pypdfium2','Pillow','reportlab'):results.append(dep+' '+md.version(dep))
    from engine.fonts import exact, face, SYSTEM
    for f in SYSTEM:need(Path(face(f)).is_file(),'找不到字体 '+f)
    results.append('Windows 字体' if exact() else '随包字体')
    for f in ['vendor/pdf-lib/dist/pdf-lib.min.js','vendor/mathjax.zip','vendor/katex/dist/katex.js','vendor/marked/lib/marked.cjs','design/serif435.ttf','design/serif705.ttf','revtemplate.html']:
        need((APP/'engine'/f).is_file(),'工具包缺失 '+f)
    if deep:
        settings(LOCK)
        print(' · '.join(results))
        print('运行环境、字体、离线组件和随附样例已核对。')
    return results

def output(root,p,caption,fn):
    with batch(root)as(_,stage):
        fn(stage)
        return publish(stage,root,p.name+'_'+caption)
def action(args):
    job=args.action
    if job=='mindmap':
        import mindmap
        return mindmap.run(args)
    if job=='coach':
        from study import window
        result=window(project(args.project),args.course,start=args.start,chapter=args.chapter,tier=args.tier,
                      first=args.first,ids=args.ids,mode=args.mode,size=args.size)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    import materials
    from workflow import build, verify, reprint, collect, store_plan
    from selection import blind
    if job=='doctor':
        health(True);return
    if job=='test':
        import regression
        regression.main();return
    if job=='start':
        from intake import start
        return start(args.course,args.source,args.root,args.name)
    if job=='init':
        return materials.create(args.name,args.code,Path(args.root).resolve()if args.root else PROJECTS)
    if job=='verify':
        result=verify(Path(args.dir))
        print('核验通过。',json.dumps(result,ensure_ascii=False))
        return
    if job=='migrate':
        from progress import migrate
        return migrate(Path(args.old),Path(args.new),Path(args.file),Path(args.out).resolve() if args.out else HOME/'生成结果')
    if job=='menu':return menu()
    p=project(args.project)
    if p==LOCK:
        need(job=='reprint','内置示例支持讲题、导图和按原题号重印。整册 PDF 请从项目主页下载。编写自己的题库请先用 start。')
        need(not args.legacy,'公开样例只接受公开版原题号。')
    dr=Path(args.out).resolve()if args.out else HOME/'生成结果'
    need(not dr.is_relative_to(p),'生成结果需要保存在题源项目目录之外，以免混入输入文件。')
    if job=='inventory':
        def run(stage):
            stock=materials.index(p)
            txt(stage/'资料盘点.md',materials.document(stock));save(stage/'资料目录.json',stock)
        return output(dr,p,'盘点',run)
    if job in ('plan','blind'):
        cfg=settings(p);data,stock=collect(p,cfg,outline=job=='plan')
        if job=='plan':
            return output(dr,p,'选题',lambda stage:store_plan(p,cfg,data,stock,stage))
        return output(dr,p,'独立复算',lambda stage:blind(cfg,data,stage,args.pending))
    health()
    if job=='flow':
        from flow import flow
        return flow(p,dr,args.review)
    if job=='build':
        return build(p,dr,args.draft)
    if job=='reprint':
        return reprint(p,dr,args.course,' '.join(args.ids),args.legacy,Path(args.progress) if args.progress else None,args.mode)
    raise Stop('未知操作，请用 --help 查看命令。')

def choose(choices,prompt='请选择',default=0):
    need(choices,'没有可选项目。')
    if len(choices)==1 and default is not None:return choices[0]
    for i,s in enumerate(choices,1):print(f'  {i}  {s}')
    suffix='' if default is None else f'，回车选 {default+1}'
    raw=input(prompt+suffix+'  > ').strip()
    index=int(raw)-1 if raw.isdigit() else default if not raw else -1
    need(index is not None and 0<=index<len(choices),'请填写列表中的数字。')
    return choices[index]
def ask_project():
    projects=[p for p in sorted(PROJECTS.glob('*')) if (p/'项目.json').is_file() and p.name!='公开样例']
    labels={f'我的题库 · {p.name}':str(p.resolve()) for p in projects}
    labels['随附样例 · '+'、'.join(SPECIAL.values())]='公开样例'
    if not projects:print('还没有个人项目。可回到第 4 项新建课程，也可输入 1 试做样例。')
    return labels[choose(list(labels),'选择项目',0 if len(projects)==1 else None)]
def path_input(question):
    return input(question+'，可将文件拖进窗口 > ').strip().strip('"')
def shortcut(raw):
    value=unicodedata.normalize('NFKC',raw.strip())
    if value.isdigit():return None
    matches=[]
    for folder in [LOCK,*PROJECTS.glob('*')]:
        if not (folder/'项目.json').is_file():continue
        try:cfg=load(folder/'项目.json')
        except (ValueError,OSError):continue
        if not isinstance(cfg,dict) or not isinstance(cfg.get('课程'),dict):continue
        for code,name in cfg['课程'].items():
            if not isinstance(name,str):continue
            for key in (name,code,*COURSE_ALIASES.get(name,())):
                m=re.fullmatch(re.escape(key)+r'[\s:：]*((?:第\s*)?[0-9].*)',value,flags=re.I)
                if m:matches.append(((folder!=LOCK,len(key),key in (name,code)),folder,code,m[1]))
    if not matches:return None
    top=max(x[0]for x in matches)
    choices=list(dict.fromkeys((d,c,s)for n,d,c,s in matches if n==top))
    need(len(choices)==1,'有同名科目，请用第 1 项选定具体项目。')
    return choices[0]
def menu():
    print('\n期末题库工具　·　教材版\n')
    print('  1  圈题后二刷，生成习题和答案\n  2  整套生成，检查通过后打包给打印店\n  3  从网页导出的进度生成二刷\n  4  新建课程\n  5  盘点材料、看选题、独立复算或预览\n  6  复查已生成的版本\n  7  检查运行环境\n  8  换版后迁移二刷进度\n  0  退出\n')
    print('也可直接输入自己的科目和题号，例如 概率论 17、23、34-36')
    opt=input('菜单编号或题号，回车选 1 > ').strip()or '1'
    route=shortcut(opt)
    if route:
        p,code,ids=route
        if p==LOCK:
            if input(f'个人项目中没有匹配的课程。输入 1 使用随附的《{SPECIAL[code]}》样例，回车取消 > ').strip()!='1':
                return
        return action(parse(['reprint',str(p),code,ids]))
    if opt=='0':return
    if opt=='7':
        health(True);return
    if opt=='8':
        old=path_input('旧版整套生成目录')
        new=path_input('新版整套生成目录')
        file=path_input('旧版导出的进度 JSON')
        return action(parse(['migrate',old,new,file]))
    if opt=='4':
        name=input('课程名称 > ').strip()
        code=input('课程代号，用小写字母，如 prob > ').strip()
        return materials.create(name,code,PROJECTS)
    if opt=='6':
        folder=path_input('输入一次生成的版本目录')
        return action(parse(['verify',folder]))
    need(opt in ('1','2','3','5'),'请输入菜单编号。')
    p=ask_project()
    if opt=='2':return action(parse(['build',p]))
    if opt=='5':
        cmd=choose(['盘点入库材料','选题与覆盖','导出无答案题面','仅导出待复核题','预览排版'])
        args={'盘点入库材料':['inventory',p],'选题与覆盖':['plan',p],'导出无答案题面':['blind',p],
              '仅导出待复核题':['blind',p,'--pending'],'预览排版':['build',p,'--draft']}[cmd]
        return action(parse(args))
    cfg=settings(project(p))
    name=choose(list(cfg['课程'].values()),'选择课程')
    if opt=='1':
        raw=input('按打印版输入题号，如 17、23、34–36 > ').strip()
        return action(parse(['reprint',p,name,raw]))
    path=path_input('选择二刷进度 JSON')
    scope=choose(['错题和不稳','错题','不稳','已选'],'勾选范围')
    return action(parse(['reprint',p,name,'--progress',path,'--mode',scope]))

def parse(values):
    parser=argparse.ArgumentParser(description='教材版题库 · 盘点、选题、复核、排版、带刷、二刷和送印')
    sub=parser.add_subparsers(dest='action',required=True)
    import study, mindmap
    study.register(sub)
    mindmap.register(sub)
    sub.add_parser('menu',help='中文菜单')
    sub.add_parser('doctor',help='检查运行环境及定稿指纹')
    sub.add_parser('test',help='运行本地故障样例和新课端到端测试')
    q=sub.add_parser('start',help='从选定文件或目录创建一科或多科项目，提取带定位的文字并提示缺口')
    q.add_argument('--course',action='append',required=True,help='课程名，多科可重复')
    q.add_argument('--source',action='append',required=True,help='文件或课程目录，可重复')
    q.add_argument('--name',help='项目名，默认取课程名或多科题库')
    q.add_argument('--root',help='项目父目录')
    q=sub.add_parser('flow',help='自动检查题源，导出待复核题，或生成整套并重验')
    q.add_argument('project')
    q.add_argument('--review',help='本次已完成的独立复算目录，合并前自动核对并备份')
    q.add_argument('--out',help='生成目录')
    q=sub.add_parser('init',help='从空目录创建题源项目')
    q.add_argument('name');q.add_argument('code');q.add_argument('--root')
    for job,desc in [('inventory','盘点材料'),('plan','选题和覆盖'),('blind','无答案独立复核单'),('build','生成并验收'),('reprint','纸质二刷')]:
        q=sub.add_parser(job,help=desc)
        q.add_argument('project',help='项目名或目录')
        q.add_argument('--out',help='输出到另一个目录，自动分版本')
        if job=='build':q.add_argument('--draft',action='store_true',help='只预览，不打送印包')
        if job=='blind':q.add_argument('--pending',action='store_true')
        if job=='reprint':
            q.add_argument('course',help='课程名或代号')
            q.add_argument('ids',nargs='*')
            q.add_argument('--legacy',action='store_true',help='旧版兼容参数，公开样例使用原题号')
            q.add_argument('--progress',help='二刷网页导出的进度文件')
            q.add_argument('--mode',choices=['错题','不稳','错题和不稳','已选'],default='错题和不稳')
    q=sub.add_parser('migrate',help='只把内容未变的错题与笔记转到新版')
    for k in ['old','new','file']:q.add_argument(k)
    q.add_argument('--out')
    q=sub.add_parser('verify',help='复查生成目录的实际成品');q.add_argument('dir')
    return parser.parse_args(values or ['menu'])
def main():
    args=parse(sys.argv[1:])
    try:
        need(__debug__,'请不要以 -O 模式运行。')
        path=action(args)
        if path:
            print('\n位置　'+str(path),flush=True)
            if args.action=='menu' and os.name=='nt' and not os.environ.get('BANK_NO_OPEN'):
                os.startfile(str(path))
        return 0
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,AssertionError,OSError,zipfile.BadZipFile,subprocess.SubprocessError) as exc:
        if os.environ.get('BANK_DEBUG'):raise
        print('\n未完成。'+(str(exc)or type(exc).__name__),file=sys.stderr)
        return 2
    except (KeyboardInterrupt,EOFError):
        print('已取消。');return 130
if __name__=='__main__':sys.exit(main())
