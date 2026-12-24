"""Assemble public releases from the tested Git commit, never from a workspace glob."""
import hashlib, io, subprocess, sys, zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def git(*args):return subprocess.check_output(['git','-C',str(root),*args])
def bundle():
    assert not git('status','--porcelain').strip(),'Commit or set aside local edits before packaging.'
    subprocess.run([sys.executable,'-B',str(root/'tests/check_examples.py')],cwd=root,check=True)
    dist=root/'dist';dist.mkdir(exist_ok=True)
    names={'or':'运筹学','ph':'大学物理','ds':'数据结构与算法','cx':'复变函数与积分变换'}
    files={'exercises.pdf':'01_习题册.pdf','answers.pdf':'02_答案册.pdf','checklist.pdf':'03_勾题单.pdf','solutions.md':'04_解析册.md','retry.html':'05_二刷选题.html','mindmap.html':'06_章节思维导图.html'}
    with zipfile.ZipFile(io.BytesIO(git('archive','--format=zip','HEAD','skills/exam-killer','docs/samples','NOTICE.md')), 'r') as source:
        skill={n:n.removeprefix('skills/') for n in source.namelist() if n.startswith('skills/exam-killer/') and not n.endswith('/')}
        samples={};full={}
        for code,folder in names.items():
            for f,new in files.items():
                src=f'docs/samples/{code}/{f}'
                if code=='cx':full[src]=folder+'/'+new
                elif f not in ('retry.html','checklist.pdf'):samples[src]=folder+'（节选）/'+new
        hashes=[]
        for name,pack in [('exam-killer.zip',skill),('complex-analysis.zip',full),('sample-pages.zip',samples)]:
            if pack is not skill:pack['NOTICE.md']='NOTICE.md'
            target=dist/name
            with zipfile.ZipFile(target,'w') as z:
                for n,out in sorted(pack.items()):
                    data=source.read(n)
                    assert data==(root/n).read_bytes(),n
                    info=zipfile.ZipInfo(out,source.getinfo(n).date_time)
                    info.external_attr=0o100644<<16
                    z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
            with zipfile.ZipFile(target) as z:
                assert z.testzip() is None and set(z.namelist())==set(pack.values())
                for n,out in pack.items():assert z.read(out)==source.read(n)
            hashes.append(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+name)
            print(name,len(pack),target.stat().st_size,flush=True)
        (dist/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n',encoding='ascii',newline='\n')
if __name__=='__main__':bundle()
