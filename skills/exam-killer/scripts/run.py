
"""Small stdlib launcher. Run with Python 3.11+ from the student's workspace."""
from __future__ import annotations
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CACHE=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies'
# Only a previously created venv marked by this launcher is considered.
LOCAL=Path.home()/'.cache/exam-bank/v1'
ENV_PY=Path('Scripts/python.exe' if os.name=='nt' else 'bin/python')
PROBE='import sys;assert sys.version_info>=(3,11);import pypdf,pypdfium2,PIL,reportlab'
ENV={k:v for k,v in os.environ.items() if k not in (
    'PYTHONPATH','PYTHONHOME','NODE_OPTIONS','NODE_PATH','PYTHONOPTIMIZE')}

def candidates():
    if os.environ.get('BANK_PYTHON'):
        yield Path(os.environ['BANK_PYTHON'])
    yield CACHE/'python/python.exe'
    yield CACHE/'python/bin/python3'
    if (LOCAL/'exam-bank.ok').is_file():
        yield LOCAL/ENV_PY
    yield Path(sys.executable)
    for name in ('python3','python'):
        path=shutil.which(name)
        if path and 'WindowsApps' not in path:
            yield Path(path)

def locate():
    for path in dict.fromkeys(candidates()):
        if not path.is_file():continue
        try:
            check=subprocess.run([str(path),'-I','-B','-X','utf8','-c',PROBE],
                capture_output=True,env=ENV,timeout=20)
            if check.returncode==0:return path
        except (OSError,subprocess.TimeoutExpired):
            continue

def setup():
    import venv
    if sys.version_info<(3,11):
        raise ValueError('请改用 Python 3.11 或更新版本。')
    if LOCAL.exists() and not (LOCAL/'exam-bank.pending').exists():
        raise ValueError(f'环境已存在。请先检查 {LOCAL}，也可用 BANK_PYTHON 指向可用的 Python。')
    LOCAL.mkdir(parents=True,exist_ok=True)
    (LOCAL/'exam-bank.pending').touch()
    venv.EnvBuilder(with_pip=True).create(LOCAL)
    py=LOCAL/ENV_PY
    subprocess.run([str(py),'-I','-m','pip','install','--disable-pip-version-check',
                    '-r',str(ROOT/'requirements.txt')],check=True,env=ENV)
    subprocess.run([str(py),'-I','-B','-c',PROBE],check=True,env=ENV)
    (LOCAL/'exam-bank.pending').rename(LOCAL/'exam-bank.ok')
    return py

def main():
    args=sys.argv[1:]
    if not args or args==['guide']:
        print((ROOT.parent/'references/materials.md').read_text('utf-8-sig'))
        return 0
    # The built-in coaching path only reads signed-off data and plain JSON.
    # Skip PDF dependency probes for each small batch of exercises.
    bundled = (args[:2] in (['coach','公开样例'],['mindmap','公开样例']) or
               (args[0]=='mindmap' and '--outline' in args)) and sys.version_info >= (3,11)
    python=Path(sys.executable) if bundled else locate()
    if args==['setup']:
        python=python or setup()
        args=['doctor']
    if not python:
        raise ValueError('未找到可用的 Python 环境。可让 Codex 运行本脚本的 setup，'
                         '它仅在缺包时联网安装到用户缓存目录，不改系统 Python。')
    cmd=[str(python),'-I','-B','-X','utf8','-u',str(ROOT/'tool.py'),*args]
    return subprocess.call(cmd,env=ENV)

if __name__=='__main__':
    try:
        if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
        sys.exit(main())
    except (OSError,ValueError,subprocess.SubprocessError) as err:
        print(str(err),file=sys.stderr)
        sys.exit(2)
