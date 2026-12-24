"""Real chapter data, a same-name student book, a standalone outline and the installed CLI."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT/'skills/exam-killer'
sys.path.insert(0,str(SKILL/'scripts'))
from common import LOCK, Stop, load, manifest, save
import mindmap
from study import window


def extract(page):
    payload=re.search(r'id="map-data">(.*?)</script>',page,re.S)
    return json.loads(payload[1])


class Map(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)

    def test_original_book_numbers_by_topic(self):
        chapters=points=questions=0
        for code in ['or','ph','ds','cx']:
            expected=load(ROOT/'docs/samples'/code/'questions.json')['questions']
            page=mindmap.render(mindmap.from_project(LOCK,code))
            data=extract(page)
            self.assertEqual([ch['title'] for ch in data['chapters']],list(dict.fromkeys(q['chap'] for q in expected)))
            self.assertNotIn(str(LOCK),page)
            self.assertEqual(data['source'],'样例')
            for ch in data['chapters']:
                chapters+=1
                group=[q for q in expected if q['chap']==ch['title']]
                all_ids=[]
                for branch in ch['groups']:
                    self.assertTrue(branch['note'] and branch['question'])
                    for pt in branch['topics']:
                        points+=1
                        by_topic=[q for q in group if q['topic']==pt['name']]
                        self.assertTrue(by_topic)
                        self.assertEqual(set(pt),{'ids','name','explain'})
                        self.assertNotIn(pt['explain'],('',pt['name'],branch['note']))
                        self.assertTrue(branch['question'].endswith('？'))
                        for tier,ids in pt['ids'].items():
                            self.assertEqual([q['n'] for q in by_topic if q['rank']==tier],ids)
                            all_ids.extend(ids)
                self.assertCountEqual(all_ids,[q['n'] for q in group])
                questions+=len(all_ids)
        self.assertEqual((chapters,points,questions),(16,92,434))

    def test_own_book_and_legacy_project(self):
        p=self.base/'student'
        p.mkdir()
        (p/'入库材料').mkdir()
        save(p/'项目.json',{'名称':'个人题册','模式':'新课','课程':{'c01':'运筹学','c02':'未完成的课'}})
        ch={'章':2,'名称':'本班建模','考点':['决策变量','约束条件'],'题型':['填空'],'脉络':'先找出可控制的量。'}
        q={'题号':46,'章':2,'层':'A','题型':'填空','考点':'决策变量','题干':'本班题干 _____ 。','答案':'个人答案',
           '理由':'检查题号','提示':'个人提示','解析':'个人解析','出处':'自编回归题'}
        doc={'范围依据':'只考建模','章节':[ch],'题目':[q,dict(q,题号=11,层='C',考点='约束条件',题干='新条件 _____ 。')]}
        save(p/'c01.json',doc)
        old=mindmap.from_project(p,'运筹学')
        self.assertEqual([t['name'] for t in old['chapters'][0]['groups'][0]['topics']],ch['考点'])
        ch['导图']=[{'问题':'先找什么？','要点':'辨认可以控制的量。','考点':ch['考点']}]
        save(p/'c01.json',doc)
        source=manifest(p)
        page=mindmap.render(mindmap.from_project(p,'运筹'),'第２章')
        data=extract(page)
        self.assertEqual(data['source'],'题册')
        self.assertEqual(data['version'],window(p,'运筹学',mode='quiz')['版本'])
        self.assertEqual(data['chapters'][0]['groups'][0]['topics'][1],{'name':'约束条件','ids':{'C':[11]}})
        for text in ('个人答案','本班题干','个人解析','个人提示','单纯形迭代','未完成的课',str(p)):
            self.assertNotIn(text,page)
        self.assertEqual(manifest(p),source)
        with self.assertRaisesRegex(Stop,'章号'):mindmap.render(old,'1')
        for wrong in ([],['决策变量'],['决策变量','决策变量'],['约束条件','人工变量法']):
            ch['导图'][0]['考点']=wrong
            save(p/'c01.json',doc)
            with self.assertRaisesRegex(Stop,'考点'):mindmap.from_project(p,'运筹学')

    def test_outline_without_question_numbers(self):
        f=self.base/'提纲.json'
        info={'课程':'文学概论','章':'第1章 叙事','脉络':'从视角比较人物。','导图':[
            {'问题':'谁在讲故事？','要点':'分清叙述者和人物。','考点':['第一人称','第三人称']}]}
        save(f,info)
        page=mindmap.render(mindmap.from_outline(f))
        data=extract(page)
        self.assertEqual(data['source'],'提纲')
        self.assertTrue(all(not x['ids'] for x in data['chapters'][0]['groups'][0]['topics']))
        info['脉络']='</script><b>说明</b>'
        save(f,info)
        with self.assertRaisesRegex(Stop,'单行纯文字'):mindmap.from_outline(f)

    def test_explanations_use_topic_names_and_no_html(self):
        f=self.base/'讲义.json'
        group={'问题':'收了多少钱？','要点':'单价乘数量。','考点':['单价','数量']}
        def read(notes):
            group['直观解释']=notes
            save(f,{'课程':'数学','章':'购物','导图':[group]})
            return mindmap.from_outline(f)['chapters'][0]['groups'][0]['topics']
        tips=read({'数量':'买了几支笔。','单价':'一支笔多少钱。'})
        self.assertEqual(tips,[{'name':'单价','explain':'一支笔多少钱。','ids':{}},
                               {'name':'数量','explain':'买了几支笔。','ids':{}}])
        for bad in ([],{'单价':'少了一项'},{'数量':'甲','单价':'乙','总价':'多余'},
                    {'数量':'</script>','单价':'乙'},{'数量':'甲','单价':' '}):
            with self.assertRaisesRegex(Stop,'直观解释'):read(bad)

    def test_cli_fresh_and_versioned(self):
        def launch(ch):
            return subprocess.run([sys.executable,'-I','-B','-X','utf8',str(SKILL/'scripts/run.py'),
                                'mindmap','公开样例','运筹','--chapter',ch],cwd=self.base,capture_output=True,
                                encoding='utf8',timeout=30)
        result=launch('2')
        self.assertEqual(result.returncode,0,result.stderr)
        first=next(self.base.rglob('*.html'))
        data=extract(first.read_text('utf8'))
        self.assertEqual(data['chapters'][data['start']]['title'],'第2章 线性规划')
        self.assertEqual(launch('线性规划').returncode,0)
        items=list(self.base.rglob('*.html'))
        self.assertEqual(len(items),2)
        self.assertEqual(items[0].read_bytes(),items[1].read_bytes())
        self.assertNotEqual(launch('999').returncode,0)
        self.assertEqual(len(list(self.base.rglob('*.html'))),2)


if __name__=='__main__':
    unittest.main()
