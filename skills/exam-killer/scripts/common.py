"""Boring, explicit contracts shared by the menu, packager and regression tests."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import os, sys, re, json, hashlib, shutil, subprocess, tempfile, zipfile, unicodedata
from contextlib import contextmanager

APP=Path(__file__).resolve().parent
HOME=Path.cwd().resolve()
PROJECTS=HOME/'项目'
LOCK=APP.parent/'assets/公开样例'
RELEASE='1.3.0'
APPROVED='d730427d270f25abde210cf52f127389d9e555b020680e7d6de4ad137c852121'
DEFAULT={'习题册':2,'答案册':1,'勾题单':2,'习题装订':'分别胶装','答案装订':'每册左侧订两钉'}
RANKS={'A':'基础必做','B':'巩固变式','C':'综合提高'}
SPECIAL={'or': '运筹学', 'ph': '大学物理', 'ds': '数据结构与算法', 'cx': '复变函数与积分变换'}
COURSE_ALIASES={'复变函数与积分变换':('复变函数','复变'),'大学物理':('大物','物理'),'数据结构与算法':('数构','数据结构'),'运筹学':('运筹',)}
BUNDLE=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies'
class Stop(ValueError):
    """A user-fixable error. CLI displays only the explanation."""
def need(value,message):
    if not value: raise Stop(message)
def distinct(pairs):
    data={}
    for k,v in pairs:
        need(k not in data,f'同一对象里重复了字段“{k}”。请合并或改名。')
        data[k]=v
    return data
def load(p):
    try:
        return json.loads(p.read_text('utf-8-sig'),object_pairs_hook=distinct)
    except json.JSONDecodeError as exc:
        raise Stop(f'{p.name} 第 {exc.lineno} 行第 {exc.colno} 列的 JSON 格式有误，检查引号、逗号和反斜杠。') from exc
    except Stop as exc:
        raise Stop(f'{p.name}　{exc}') from exc
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def txt(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(s.rstrip()+'\n',encoding='utf8')
def digest(b):return hashlib.sha256(b).hexdigest()
def signature(d):
    return digest(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def sha(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def manifest(d,skip=()):
    return {p.relative_to(d).as_posix():sha(p) for p in sorted(d.rglob('*')) if p.is_file() and p.relative_to(d).as_posix() not in skip}
def compare(expected,actual,label):
    bad=[k for k in sorted(set(actual)|set(expected)) if actual.get(k)!=expected.get(k)]
    need(not bad,label+'有变化，请核对 '+'、'.join(bad[:5]))
def real_file(directory,ref):
    need(isinstance(ref,str),'文件名请使用相对路径。')
    rel=Path(ref)
    need(not rel.is_absolute() and '..' not in rel.parts and ':' not in ref and '\\' not in ref and ref==rel.as_posix(),f'请用目录内的相对文件名，子目录用 / 分开。当前为 {ref}')
    p=(directory/rel).resolve()
    need(p.is_relative_to(directory.resolve()) and p.is_file(),f'缺文件或路径越界　{directory.name}/{ref}')
    return p
def safe_name(name,limit=24):
    need(isinstance(name,str) and name==name.strip(' .') and 0<len(name)<=limit and not re.search(r'[<>:"/\\|?*\x00-\x1f$]',name)
          and not re.fullmatch(r'(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?',name,re.I),f'名称“{name}”不可用。请用 1 到 {limit} 个普通字符，去掉路径和文件名特殊符号。')
    return name
def nonempty(s):return isinstance(s,str) and bool(s.strip())
def project(value):
    if str(value)=="公开样例":return LOCK
    raw=Path(value)
    p=raw.resolve() if (raw/'项目.json').is_file() else (PROJECTS/raw).resolve()
    need((p/'项目.json').is_file(),'找不到项目。请传项目名或含“项目.json”的目录。')
    return p
def settings(p):
    cfg=load(p/'项目.json')
    need(isinstance(cfg,dict),'项目.json 最外层应当是一对花括号。')
    safe_name(cfg.get('名称'))
    mode=cfg.get('模式','新课')
    need(mode in ('定稿复现','新课'),'模式请填“新课”或“定稿复现”。')
    need(cfg.get('编号方式','沿用') in ('按书序','沿用'),'编号方式请填“按书序”或“沿用”。')
    fixed=mode=='定稿复现'
    names=cfg.get('课程')
    need(isinstance(names,dict) and names,'至少登记一门课，参照 references/schema.md。')
    if fixed:
        need(p.resolve()==LOCK.resolve(),"使用内置定稿请指定“公开样例”。")
        need(sha(p/'定稿指纹.json')==APPROVED,'定稿指纹已变化。请从工具包中还原“assets/公开样例”，或另建新项目。')
        base=load(p/'定稿指纹.json')
        compare(base['输入'],manifest(p,{'定稿指纹.json'}),'定稿输入')
        need(names==SPECIAL,'定稿课程列表有变化。')
    else:
        for code,name in names.items():
            need(re.fullmatch('[a-z][a-z0-9_]{0,15}',code) and code not in ('or','ph','ds','constructor','prototype'),f'课程代号 {code} 不可用。用小写英文字母开头，最多 16 位。三科旧代号保留。')
            safe_name(name,14)
        need(len({s.casefold() for s in names.values()})==len(names),'有重名课程，请区分科目。')
    profile=cfg.get('打印',{})
    need(isinstance(profile,dict) and set(profile)<=set(DEFAULT),'打印配置字段不正确，参照示例。')
    cfg['打印']=DEFAULT|profile
    for n,v in cfg['打印'].items():
        if n in ('习题册','答案册','勾题单'):
            need(type(v)==int and 1<=v<=50,n+'份数须为 1 到 50 的整数。')
        else: need(nonempty(v) and len(v)<=32 and '\n' not in v,n+'请写简短的装订要求。')
    cfg['模式']=mode
    return cfg
def choose_course(cfg,value):
    names=cfg['课程']
    aliases={alias:code for code,name in names.items() for alias in COURSE_ALIASES.get(name,())}
    aliases.update({name:code for code,name in names.items()})
    c=value.strip().lower()
    if c not in names:c=aliases.get(value.strip())
    need(c in names,'找不到课程。可选 '+'、'.join(names.values()))
    return c

def parse_ids(raw,available):
    s=unicodedata.normalize('NFKC',raw).replace('第','').replace('题','')
    s=re.sub(r'\s*(?:至|到|[-~～–—−])\s*','-',s.strip())
    need(s,'请至少输入一个题号。')
    ids=set()
    for term in re.split(r'[，,;；、。/\s]+',s.strip(' \n,;、。')):
        need(re.fullmatch(r'[0-9]{1,3}(?:-[0-9]{1,3})?',term),'无法识别的题号 '+term)
        a,*b=map(int,term.split('-'));end=b[0] if b else a
        need(1<=a<=end,term+' 范围倒置或含 0。')
        ids.update(range(a,end+1))
    bad=ids-set(available)
    need(not bad,'本版没有这些题号　'+'、'.join(f'{n:03d}'for n in sorted(bad)[:10]))
    return ids

def node():
    candidates=[os.environ.get('BANK_NODE'),BUNDLE/'node/bin/node.exe',BUNDLE/'node/bin/node',shutil.which('node')]
    for path in candidates:
        if path and Path(path).is_file():return str(Path(path).resolve())
    raise Stop('未找到 Node。请使用随 Codex 安装的本地运行环境或在此窗口指定 BANK_NODE。')
def invoke(args,cwd,timeout=300):
    env=os.environ.copy()
    for k in ('NODE_OPTIONS','NODE_PATH','PYTHONPATH','PYTHONHOME','PRINT_STYLE','STUDY_PDF_FOLDER'):env.pop(k,None)
    env['BANK_NODE']=node()
    job=subprocess.run(list(map(str,args)),env=env,cwd=cwd,timeout=timeout,capture_output=True,encoding='utf8',errors='replace')
    if job.returncode:
        message=(job.stderr or job.stdout).strip().splitlines()
        raise Stop('处理没有完成，原版本已保留。\n'+'\n'.join(message[-7:])[-1450:])
    return job.stdout
@contextmanager
def batch(root):
    # Each run stages in its own newly created directory on the same volume.
    # Publish by rename only after all validators return successfully.
    root=Path(root).resolve()
    root.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='.临时-',dir=root) as s:
        tmp=Path(s)
        target=tmp/'版本'
        target.mkdir()
        yield tmp,target
def publish(stage,outdir,caption):
    out=Path(outdir).resolve()
    token=datetime.now().strftime('%Y%m%d-%H%M%S-%f')[:-3]
    final=out/(token+'_'+caption)
    need(final.parent==out and not final.exists(),'输出名称冲突，请稍后重试。')
    stage.rename(final)
    return final
def print_zip(mapping,dest):
    with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,p in mapping.items():
            entry=zipfile.ZipInfo(n,(2026,1,1,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(entry,p.read_bytes())
    verify_zip(dest,{n:sha(p) for n,p in mapping.items()})
def verify_zip(path,expected):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        need(len(names)==len(set(names)) and set(names)==set(expected),f'{path.name} 多文件、少文件或重名。必须恰好包含 {len(expected)} 个指定文件。')
        for n in names:
            need(digest(z.read(n))==expected[n],f'{path.name} 里的 {n} 与原件不同。')
