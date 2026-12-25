"""Offline regression suite with actual temporary projects and deliberately broken artifacts."""
from common import *
from source import collect
from selection import blind
from workflow import build,verify,parse_ids,reprint,proof,progress_ids
from progress import transfer
from materials import create,inventory
from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from audit import numbers
from pypdf import PdfReader

def main():
    total=0
    def ok(label,condition):
        nonlocal total
        if not condition:raise AssertionError(label)
        total+=1
        print(f'  {total:02d}　{label}')
    def blocked(label,fn,why):
        try:fn()
        except Stop as exc:
            ok(label,why in str(exc));return
        raise AssertionError('未拦截 '+label)
    from tool import shortcut
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as empty,patch('tool.PROJECTS',Path(empty)):
        ok('样例科目和题号的解析不受个人项目影响',shortcut('大物 53–56、281、282')==(LOCK,'ph','53–56、281、282') and shortcut('运筹学：17、23')==(LOCK,'or','17、23') and shortcut('数据结构4、8')==(LOCK,'ds','4、8'))
    health=APP/'tests/fixture'
    target=HOME/'生成结果'
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.试验-',dir=target)as tmp:
        tmp=Path(tmp)
        p=tmp/'测试 项目';dr=tmp/'本地 成品'
        shutil.copytree(health,p)
        cfg=settings(p);src=p/'prob.json';original=load(src)
        sample=collect(p,cfg)[0]['prob']
        qnums=[x['n'] for x in sample['items']]
        ok('补题不改原编号，同组按课本考点排序',qnums==[1,2,3,11,4,5,6,8,7,9,10])
        ok('留作备选和仅了解的题不入册',len(sample['log'])==13 and len(qnums)==11)
        ok('有记录的样例可正式排版',not sample['problems'])
        # Check the arithmetic independently of the sample authoring script.
        flips=list(product('HT',repeat=3));red=['甲','甲','乙']
        dist=[F(1,4),F(1,2),F(1,4)]
        mean=sum(i*p for i,p in enumerate(dist))
        var=sum((i-mean)**2*p for i,p in enumerate(dist))
        ok('样例的补事件、条件概率和独立重复试验',1-F(1,4)==F(3,4) and F(12,30)==F(2,5) and F(sum('H'in x for x in flips),len(flips))==F(7,8) and F(red.count('甲'),len(red))==F(2,3))
        ok('样例的分布律、均值和方差',sum(dist)==1 and sum(dist[1:])==F(3,4) and mean==1 and var==F(1,2) and 4*(7-2**2)==12 and F(2,4)==F(1,2))
        ok('全角、范围和重复号解析',parse_ids('第００１题，3—5、3、7到8',range(1,10))=={1,3,4,5,7,8})
        blocked('拒绝倒序范围',lambda:parse_ids('3-2',[1,2,3]),'倒置')
        blocked('拒绝未知题号',lambda:parse_ids('99',qnums),'没有这些题号')
        blocked('拒绝未知字符',lambda:parse_ids('A1',qnums),'无法识别')
        blocked('保留同名旧项目',lambda:create(p.name,'abc',tmp),'已存在')
        fresh=create('新科','newcourse',tmp)
        ok('空模板创建成功且不扫描整个工作区',inventory(fresh/'入库材料')==[])
        blocked('拒绝扫描项目根目录',lambda:inventory(fresh),'入库材料')
        edited=deepcopy(original)
        del edited['题目'][0]['答案']
        save(src,edited)
        ok('未写答案前可先看选题计划',len(collect(p,cfg,True)[0]['prob']['items'])==11)
        for title,patch,msg in [
          ('题号重复',{'题号':2},'题号重复'),
          ('必填项遗漏',{'答案':''},'缺少“答案”'),
          ('单选题答案超出选项',{'答案':'E'},'大写字母'),
          ('相同选项',{'选项':['甲','乙','甲']},'重复选项'),
          ('考点不在范围内',{'考点':'未登记'},'考点未在本章'),
          ('题型不在范围内',{'题型':'简答'},'不在本章'),
          ('层次错误',{'层':'D'},'层次'),
          ('附图缺失',{'附图':'不存在.png'},'缺文件'),
          ('附图路径越界',{'附图':'../prob.json'},'相对文件名'),
          ('原件缺失',{'文件':'缺件.pdf'},'找不到材料'),
          ('公式没有收尾',{'题干':'计算 $x+2'},'公式未正确'),
          ('斜线分数',{'题干':'计算 1/2 的平方'},'横线分式'),
          ('网页标记',{'解析':'<script>invalid</script>'},'网页标签'),
          ('留白不合理',{'横线数':50},'留白')]:
            edited=deepcopy(original);edited['题目'][0].update(patch);save(src,edited)
            blocked('拦截'+title,lambda:collect(p,cfg),msg)
        edited=deepcopy(original);edited['题目'].append(dict(edited['题目'][0],题号=24));save(src,edited)
        blocked('拦截换号重复题',lambda:collect(p,cfg),'附图重复')
        edited=deepcopy(original);edited['题目'][0]['答案']='B';save(src,edited)
        units,_=collect(p,cfg)
        blocked('改答后旧复核失效',lambda:build(p,dr),'需复核')
        blind(cfg,units,tmp/'盲解',True)
        ok('只导出改动题，无提示、答案和解析',len(load(tmp/'盲解/prob.复核.json'))==1 and original['题目'][0]['解析'] not in (tmp/'盲解/prob.独立题面.md').read_text('utf8'))
        old=proof(cfg,{'prob':sample})['groups']
        new=proof(cfg,units)['groups']
        backup=dict(version='review-2026.2',active='prob',books=[dict(code='prob',key=sample['key'],s=[1,2,3],f={'1':'w','2':'u','3':'m'},notes={'1':'错','3':'问'},order='sec',seed=12)])
        save(tmp/'进度.json',backup)
        ok('只重印错题和不稳题',progress_ids(tmp/'进度.json','prob',sample,'错题和不稳')=={1,2})
        other=deepcopy(backup);other['books'][0]['key']='different'
        save(tmp/'错版.json',other)
        blocked('异版进度不可直接串用',lambda:progress_ids(tmp/'错版.json','prob',sample,'已选'),'不同题库')
        shifted=deepcopy(new)
        ok('修改答案后直接导入的进度版本也会更新',new['prob']['key']!=old['prob']['key'])
        migrated,report=transfer(old,shifted,backup)
        current=migrated['books'][0]
        ok('换版只迁移未改动题，保留原进度',current['s']==[2,3]and current['notes']=={'3':'问'}and current['f']=={'2':'u','3':'m'}and backup['books'][0]['s']==[1,2,3]and '001' in '\n'.join(report))
        # A printed number is a position. References, ledgers and notes must
        # follow their own source even when that position is reused.
        ordered=cfg|{'编号方式':'按书序'}
        testdata=deepcopy(original)
        testdata['题目'][2].update(训练='全',练习要求='对照第011题',题号引用={'练习要求':['第011题']})
        check=dict(章=1,考法='列出独立事件',依据='示例原页',覆盖='部分',题号=[11],说明='未要求证明')
        testdata['考法核对']=[check]
        testdata['题目'][2]['讲解考点']='K03 识别事件'
        save(src,testdata)
        courses,_=collect(p,ordered)
        ordered_items=courses['prob']['items']
        ok('讲解考点随原题重排且不影响复核',[(x['source_n'],x['lesson_point']) for x in ordered_items if x.get('lesson_point')]==[(3,'K03 识别事件')] and not courses['prob']['problems'])
        mapping={q['source_n']:q['n']for q in ordered_items}
        ok('按书序连号，排除备选，复核身份不变',list(mapping.values())==list(range(1,12)) and mapping[11]!=11 and not courses['prob']['problems'])
        ok('交叉引用和考法表均使用册号',courses['prob']['checks'][0]['册号']==[mapping[11]] and ordered_items[mapping[3]-1]['practice']==f'对照第{mapping[11]:03d}题')
        testmark=deepcopy(backup)
        testmark['books'][0].update(s=[11,4],f={'11':'w'},notes={'4':'笔记'})
        converted,_=transfer(old,proof(ordered,courses)['groups'],testmark)
        moved=converted['books'][0]
        ok('跨号迁移勾选、记录和笔记',moved['s']==[mapping[11],mapping[4]] and moved['f']=={str(mapping[11]):'w'} and moved['notes']=={str(mapping[4]):'笔记'})
        testdata['考法核对'][0]['题号']=[12]
        save(src,testdata)
        blocked('禁止用未入册的题冒充考法覆盖',lambda:collect(p,ordered),'未入册')
        testdata['考法核对'][0]['题号']=[11]
        testdata['题目'][2]['训练']='练'
        del testdata['题目'][2]['练习要求']
        save(src,testdata)
        blocked('练习必须写明关键步骤',lambda:collect(p,ordered),'练习要求')
        save(src,edited)
        rr=load(p/'prob.复核.json')
        rr[0]['校验码']=units['prob']['items'][0]['stamp']
        save(p/'prob.复核.json',rr)
        blocked('选择题复算结果与答案冲突',lambda:build(p,dr),'选择与给定答案不同')
        shutil.copyfile(health/'prob.复核.json',p/'prob.复核.json')
        save(src,original)
        before=manifest(p)
        result=build(p,dr)
        stats=verify(result)
        ok('正式发布后从磁盘再次核验',stats['题数']==11 and stats['裁片']==22 and stats['横线']==7 and stats['首轮']=={'概率论示例':6})
        saved=load(result/'核验/版本.json')
        ok('三页题册按文件双面向上取整',saved['shop']['纸张']==7 and saved['shop']['印面']==9)
        zip_path=next((result/'打印店').glob('*.zip'))
        with zipfile.ZipFile(zip_path)as f:
            hashes={n:digest(f.read(n))for n in f.namelist()}
        ok('送印只含三个指定 PDF',len(hashes)==3 and all(n.endswith('.pdf')for n in hashes))
        with zipfile.ZipFile(zip_path,'a')as f:f.writestr('不应带入.md','test')
        blocked('拦截额外文件',lambda:verify_zip(zip_path,hashes),'多文件')
        blocked('送印包改动后验收失败',lambda:verify(result),'版本中文件')
        pair=reprint(p,dr,'prob','11、003、3、4')
        ok('二刷习题与答案保持册内顺序',all(numbers(f)==[3,11,4]for f in (pair/'成品').glob('*.pdf'))and len(verify(pair))==2)
        ok('建册和二刷不会改动输入',manifest(p)==before)
        edited=deepcopy(original)
        edited['章节'][0]['分值']['判断']=2
        for number,stem in [(21,'互斥事件一定独立。 （　　）'),(22,r'任意两个概率相同的事件（$0<p<1$）都互斥。')]:
            edited['题目'].append(dict(题号=number,章=1,层='A',考点='对立事件',题型='判断',
                题干=stem,答案='错',解析='取同一个概率为一半的事件即可检查相应条件。' if number==22 else '互斥的两个正概率事件交集概率为零，概率乘积为正。',
                提示='比较交集概率和概率之积。',理由='区分互斥与独立',出处='自编'))
        save(src,edited)
        statements=collect(p,cfg)[0]['prob']['items']
        picked={v['n']:v for v in statements if v['n'] in (21,22)}
        ok('判断题只去掉空白尾括号，保留公式，不冒充单选',set(picked)=={21,22} and picked[21]['q']=='互斥事件一定独立。' and '（$0<p<1$）' in picked[22]['q'] and all(v.get('judgment') and not v['choice'] and v['space']==4 for v in picked.values()))
        trial=build(p,dr,True)
        slots=lambda kind: [q['slots'] for q in load(trial/f'核验/revprob_{kind}_layout.json')['questions'] if q['id'] in ('021.','022.')]
        ok('长短判断题与选择题在实际习题页右侧各留一格，答案页不留格',slots('q')==[1,1] and slots('a')==[0,0])
        edited['题目'][-1]['题干']='前面一处（　　　　）是错位的空白作答框。'
        save(src,edited)
        blocked('公式括号内有印迹才可忽略，真正的空白错位仍拦截',lambda:build(p,dr,True),'作答括号需在右侧对齐')
        edited=deepcopy(original)
        edited['题目'][0]['题干']=r'题面含未知指令 $\NoSuchMathCommand{2}$。'
        save(src,edited);dirs=set(dr.iterdir())
        blocked('未知公式阻止生成',lambda:build(p,dr,True),'公式转换失败')
        ok('失败时旧版本完整，临时版本未发布',set(dr.iterdir())==dirs and len(verify(pair))==2)
        edited=deepcopy(original)
        edited['题目'][0]['题干']='长题。'*800
        save(src,edited)
        blocked('超长题不跨页截断',lambda:build(p,dr,True),'放不下')
        ok('失败后目录干净',set(dr.iterdir())==dirs)
    print(f'通过 {total} 项测试。临时试验只使用单独的示例副本。')
