
"""Behavioral checks against a fresh, isolated course, independent of the sample packs."""
import io
import json
import random
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'skills/exam-killer/scripts'))

from common import Stop, load, manifest, save, settings, txt
from flow import flow, merge_reviews
from intake import start, source_text
from source import collect, review_status
from workflow import proof, reprint, verify, parse_ids
from progress import transfer
from audit import numbers
from study import window
import tool


class Course(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base=Path(t.name)
        self.original=self.base/'资料 1'
        self.original.mkdir()
        self.out=self.base/'结果'
        self.home=self.base/'本地 项目'
        txt(self.original/'范围.txt','本次考试范围 第1章，题型为填空。作业例题中有讲义的参考答案。')
        txt(self.original/'相同.txt',(self.original/'范围.txt').read_text('utf8'))
        txt(self.original/'.ignore.txt','一个不应导入的文件')
        txt(self.original/'打开.exe','仅用于测试的文字')
        self.files=manifest(self.original)

    def prepare(self):
        p=start(['数学','数据结构'],[self.original],self.home)
        self.assertEqual(self.files,manifest(self.original))
        self.assertEqual(len(load(p/'资料目录.json')),1)
        ref=load(p/'资料目录.json')[0]
        self.assertTrue((p/ref['文字索引']).is_file())
        self.assertEqual(set(ref['可能用途']),{'课上内容','范围与题型','练习题源','答案和讲解'})
        for i,(name,key,text,answer) in enumerate([
              ('数的运算','加法','已知 $x=2$，则 $x+1$ 等于 _____。','3'),
              ('线性结构','栈','空栈先后压入甲、乙，第一次弹出 _____。','乙')],1):
            doc={'范围依据':'指定第 1 章','章节':[{'章':1,'名称':name,'考点':[key],'题型':['填空']}],
                 '题目':[{'题号':1,'章':1,'层':'A','考点':key,'题型':'填空','出处':'自编回归题',
                           '理由':'覆盖基本性质','题干':text,'答案':answer,'提示':'按定义代入',
                           '解析':'把 2 与 1 相加得到 3。' if i==1 else '后进先出，乙在栈顶。'}]}
            save(p/f'c{i:02}.json',doc)
        return p

    def reviewed(self,p):
        r=flow(p,self.out)
        self.assertFalse((r/'打印店').exists())
        d=r/'独立复算'
        for code,answer,reason in [('c01','3','二的后继是三。'),('c02','乙','乙最后入，栈顶先出。')]:
            f=d/(code+'.复核.json')
            rows=load(f)
            self.assertEqual(rows[0]['独立结果'],'')
            rows[0].update(独立结果=answer,核对依据=reason,结论='通过')
            save(f,rows)
        return d

    def test_all_courses_review_print_and_retry(self):
        p=self.prepare()
        with self.assertRaisesRegex(Stop,'已有同名项目'):
            start(['数学','数据结构'],[self.original],self.home)
        d=self.reviewed(p)
        v=flow(p,self.out,d)
        self.assertTrue(v.name.endswith('正式'))
        self.assertEqual(verify(v)['裁片'],4)
        with zipfile.ZipFile(next((v/'打印店').glob('*.zip'))) as z:
            self.assertEqual(len(z.namelist()),5)
            self.assertTrue(all(s.endswith('.pdf') for s in z.namelist()))
        pair=reprint(p,self.out,'数据结构','第１题、1')
        self.assertEqual([numbers(f) for f in sorted((pair/'成品').glob('*.pdf'))],[[1],[1]])
        self.assertEqual(self.files,manifest(self.original))

    def test_student_project_precedes_examples_in_menu_and_shortcuts(self):
        p=start(['管理学','运筹学'],[self.original],self.home)
        save(p/'c02.json',{'范围依据':'本班讲义第 1 章',
            '章节':[{'章':1,'名称':'建模','考点':['利润'],'题型':['填空']}],
            '题目':[{'题号':1,'章':1,'层':'A','考点':'利润','题型':'填空','出处':'自编回归题',
                     '理由':'核对同名课的个人题号','题干':'每件利润为 7 元，销售 4 件的利润为 _____ 元。',
                     '答案':'28','提示':'区分单位利润与总利润。','解析':'将单件利润乘以销售件数。'}]})
        with patch.object(tool,'PROJECTS',self.home), redirect_stdout(io.StringIO()):
            with patch('builtins.input',return_value=''):
                self.assertEqual(Path(tool.ask_project()),p)
            self.assertEqual(window(p,'运筹',mode='checklist',ids='1、1')['待重练题数'],1)
            self.assertIn('每件利润',window(p,'运筹学',mode='quiz')['题目'][0]['题干'])
            with self.assertRaisesRegex(Stop,'没有这些题号'):
                window(p,'运筹',mode='checklist',ids='15')
            for query in ('运筹学 1','运筹 1'):
                self.assertEqual(tool.shortcut(query),(p,'c02','1'))
            with patch('builtins.input',return_value='2'):
                self.assertEqual(tool.ask_project(),'公开样例')
            with patch('builtins.input',side_effect=['运筹 1']),patch.object(tool,'action') as action:
                tool.menu()
                req=action.call_args.args[0]
                self.assertEqual((Path(req.project),req.course,req.ids),(p,'c02',['1']))
            start(['运筹学'],[self.original],self.home,'另一版')
            with self.assertRaisesRegex(Stop,'同名'):
                tool.shortcut('运筹 1')
            with patch('builtins.input',return_value=''), self.assertRaises(Stop):
                tool.ask_project()

    def test_examples_need_a_choice_when_no_student_project_exists(self):
        with patch.object(tool,'PROJECTS',self.home), redirect_stdout(io.StringIO()) as out:
            with patch('builtins.input',return_value=''), self.assertRaises(Stop):
                tool.ask_project()
            with patch('builtins.input',return_value='1'):
                self.assertEqual(tool.ask_project(),'公开样例')
            self.assertIn('样例',out.getvalue())
            with patch('builtins.input',side_effect=['运筹 17','']),patch.object(tool,'action') as action:
                tool.menu()
                action.assert_not_called()
            with patch('builtins.input',side_effect=['运筹 17','1']),patch.object(tool,'action') as action:
                tool.menu()
                self.assertEqual(action.call_args.args[0].course,'or')

    def test_mismatched_review_rejects_whole_batch(self):
        p=self.prepare()
        d=self.reviewed(p)
        f=d/'c02.复核.json'
        bad=load(f)
        bad[0]['校验码']='wrong';save(f,bad)
        with self.assertRaisesRegex(Stop,'需复核'):
            flow(p,self.out,d)
        self.assertEqual(list(p.glob('*.复核.json')),[])

    def test_only_changed_question_needs_recheck(self):
        p=self.prepare();cfg=settings(p)
        merge_reviews(p,collect(p,cfg)[0],self.reviewed(p))
        before=proof(cfg,collect(p,cfg)[0])['groups']
        def new_version(field,content):
            doc=load(p/'c01.json')
            doc['题目'][0][field]=content
            save(p/'c01.json',doc)
            return proof(cfg,collect(p,cfg)[0])['groups']
        after=new_version('提示','先代入，再加一。')
        pending=flow(p,self.out)
        self.assertEqual([f.name for f in (pending/'独立复算').glob('*.复核.json')],['c01.复核.json'])
        src={'version':'review-2026.2','active':'c01','books':[
             {'code':code,'key':b['key'],'s':[1],'f':{'1':'u'},'notes':{'1':'再练一次'},'seed':0,'order':'sec'}
             for code,b in before.items()]}
        migrated,_=transfer(before,after,src)
        self.assertEqual(migrated['books'][0]['notes'],{'1':'再练一次'})
        revised=new_version('答案','4')
        migrated,_=transfer(before,revised,src)
        self.assertEqual(migrated['books'][0]['s'],[])
        self.assertEqual(migrated['books'][1]['s'],[1])
        self.assertEqual(src['books'][0]['s'],[1])

    def test_lesson_point_follows_print_number_and_stays_out_of_quizzes(self):
        p=self.prepare()
        self.assertEqual(settings(p)['编号方式'],'按书序')
        doc=load(p/'c01.json')
        q=doc['题目'][0]
        q.update(题号=17,讲解考点='K01 代入已知量')
        save(p/'c01.json',doc)
        merge_reviews(p,collect(p,settings(p))[0],self.reviewed(p))
        doc['题目'].append(dict(q,题号=6,层='B',题干='2 加 2 等于 _____。',
                                答案='4',解析='两组各两个，共四个。',讲解考点='K02 合并数量'))
        save(p/'c01.json',doc)
        lesson=window(p,'数学',mode='lesson',start=1)
        self.assertEqual(lesson['题目'][0]['对应考点'],'K01 代入已知量')
        self.assertEqual(lesson['下一道原题']['题号'],2)
        self.assertNotIn('对应考点',lesson['下一道原题'])
        for mode in ('quiz','hint'):
            self.assertNotIn('对应考点',window(p,'数学',mode=mode,start=1)['题目'][0])
        pending=window(p,'数学',mode='lesson',start=2)['题目'][0]
        self.assertIn('待核对',pending)
        self.assertNotIn('对应考点',pending)

    def test_own_chapters_and_pending_review(self):
        p=self.prepare()
        doc=load(p/'c02.json')
        doc['章节'][0].update(脉络='观察元素进入和离开的两端。',自测='栈顶指针指向谁？')
        doc['题目'][0]['提示']='画出每次操作后栈顶所在的位置。'
        save(p/'c02.json',doc)
        pending=window(p,'数据结构',chapter='线性结构')
        lesson=window(p,'数据结构',chapter='线性结构',mode='lesson')
        self.assertEqual(lesson['题目'],pending['题目'])
        self.assertIsNone(lesson['下一道原题'])
        self.assertEqual(lesson['本章题数'],1)
        self.assertEqual(pending['范围内题数'],1)
        self.assertTrue(pending['到章末'])
        marks=window(p,'数据结构',mode='checklist',ids=str(pending['题目'][0]['题号']))
        self.assertEqual(marks['待重练题数'],1)
        self.assertEqual(marks['按书序题号'],[pending['题目'][0]['题号']])
        self.assertEqual(pending['脉络'],doc['章节'][0]['脉络'])
        self.assertEqual(pending['自测'],doc['章节'][0]['自测'])
        q=pending['题目'][0]
        self.assertIn('待核对',q)
        self.assertNotIn('答案',q)
        self.assertEqual(q['提示'],doc['题目'][0]['提示'])
        self.assertNotIn('脉络',window(p,'数学'))
        self.assertNotIn('自测',window(p,'数据结构',mode='quiz'))
        merge_reviews(p,collect(p,settings(p))[0],self.reviewed(p))
        self.assertEqual(window(p,'数据结构',first=True)['题目'][0]['答案'],'乙')
        # An unfinished sibling must not prevent using the completed book.
        save(p/'c01.json',{})
        self.assertEqual(window(p,'数据结构')['题目'][0]['答案'],'乙')
        # A changed answer can never inherit the completed status.
        doc['题目'][0]['答案']='甲'
        save(p/'c02.json',doc)
        self.assertNotIn('答案',window(p,'数据结构')['题目'][0])
        doc['章节'][0]['脉络']='<b>粗体</b>'
        save(p/'c02.json',doc)
        with self.assertRaisesRegex(Stop,'脉络'):window(p,'数据结构')

    def test_tolerance_and_stress(self):
        p=self.prepare();cfg=settings(p)
        path=p/'c01.json';doc=load(path)
        doc['题目'][0].update(答案='3.2',数值容差=0.01)
        save(path,doc)
        q=collect(p,cfg)[0]['c01']['items'][0]
        def check(v):
            row={'校验码':q['stamp'],'独立结果':str(v),'核对依据':'验算','结论':'通过'}
            return review_status(row,q)=='记录齐全'
        for value in ('3.19','3.21','3.2'):self.assertTrue(check(value))
        for value in ('3.18999','3.21001','NaN','3.2米',''):self.assertFalse(check(value))
        rng=random.Random(73)
        for _ in range(500):
            k=rng.randrange(3160,3241)
            self.assertEqual(check(f'{k//1000}.{k%1000:03d}'),abs(k-3200)<=10)
            i,j=sorted(rng.sample(range(1,1000),2))
            n=rng.randint(1,999)
            self.assertEqual(parse_ids(f'第{i}–{j}题，{n}、{i}',range(1,1000)),set(range(i,j+1))|{n})
        doc['题目'][0]['数值容差']=-0.1;save(path,doc)
        with self.assertRaisesRegex(Stop,'数值容差'):collect(p,cfg)

    def test_read_slides_in_display_order(self):
        slides=self.original/'讲义.pptx'
        with zipfile.ZipFile(slides,'w')as z:
            z.writestr('ppt/presentation.xml','<p:presentation xmlns:p="test" xmlns:r="rel"><p:sldIdLst><p:sldId id="10" r:id="s2"/><p:sldId id="11" r:id="s1"/></p:sldIdLst></p:presentation>')
            z.writestr('ppt/_rels/presentation.xml.rels','<Relationships><Relationship Id="s1" Target="slides/slide1.xml"/><Relationship Id="s2" Target="slides/slide2.xml"/></Relationships>')
            for i in [1,2]:z.writestr(f'ppt/slides/slide{i}.xml',f'<a:p xmlns:a="test"><a:t>示例{i}</a:t></a:p>')
        self.assertEqual(list(source_text(slides)),[('第 1 张','示例2'),('第 2 张','示例1')])

    def test_choice_has_one_slot_only(self):
        p=self.prepare()
        path=p/'c01.json'
        doc=load(path)
        doc['章节'][0]['题型']=['选择']
        q=doc['题目'][0]
        q.update(题型='选择',题干='函数 f() 的返回值是（ ）。',选项=['甲','乙'],答案='B')
        save(path,doc)
        self.assertEqual(collect(p,settings(p))[0]['c01']['items'][0]['q'],'函数 f() 的返回值是')
        q['题干']='调用 f()'
        save(path,doc)
        self.assertEqual(collect(p,settings(p))[0]['c01']['items'][0]['q'],'调用 f()')

    def test_empty_input_keeps_user_files(self):
        with self.assertRaisesRegex(Stop,'没有可直接读取'):
            start(['甲'],[self.original/'打开.exe'],self.home)
        self.assertFalse(self.home.exists())
        self.assertEqual(self.files,manifest(self.original))


if __name__=='__main__':
    unittest.main()
