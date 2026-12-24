"""Verify student-visible order, exercises, first steps, diagrams and quiz boundaries."""
import base64
import json
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT/'skills/exam-killer'
sys.path.insert(0, str(SKILL/'scripts'))

from common import LOCK, Stop, load, manifest, settings
from study import window


def ids(batch):
    return [item['题号'] for item in batch['题目']]


class Study(unittest.TestCase):
    def test_all_pages_and_pictures_in_book_order(self):
        """Read the same rolling batches as the chat, with gaps in numbering."""
        count = chapters = 0
        pictures = {'题图':0, '答图':0}
        for code, total in [('or', 21), ('ph', 21), ('ds', 20), ('cx', 372)]:
            ref = load(ROOT/'docs/samples'/code/'questions.json')['questions']
            hints = load(SKILL/'assets/prompts'/f'{code}.json')
            original = load(LOCK/'数据'/f'revised{code}.json')['items']
            start = ref[0]['n']
            at = 0
            while start is not None:
                packet = window(LOCK, code, start=start, size=5)
                self.assertEqual(packet['范围内题数'], total)
                self.assertEqual(packet['当前序位'], at+1)
                self.assertTrue(1 <= len(packet['题目']) <= 5)
                self.assertTrue(packet['脉络'] and packet['自测'].endswith('？'))
                self.assertEqual(ids(packet)[0], start)
                for item in packet['题目']:
                    q, old = ref[at], original[at]
                    self.assertEqual(packet['章'], q['chap'])
                    self.assertEqual([item[k] for k in ('题号','层','考点','习题页','答案页')],
                                     [q[k] for k in ('n','rank','topic','page','apage')])
                    self.assertEqual(item['提示'], hints[str(q['n'])])
                    self.assertEqual([item[k] for k in ('题干','答案','解析')],
                                     [old[k] for k in ('q','a','why')])
                    self.assertEqual(item.get('选项',[]), old.get('opts',[]))
                    for side,field in [('readQ','题图'),('readA','答图')]:
                        src = re.findall(r'<img[^>]*src="data:image/png;base64,([^"]+)"',q[side])
                        self.assertEqual([Path(x).read_bytes() for x in item.get(field,[])],
                                         [base64.b64decode(x,validate=True) for x in src])
                        pictures[field] += len(src)
                    count += 1
                    at += 1
                start = packet['下一批从']
                self.assertEqual(start, ref[at]['n'] if at<total else None)
                done = at==total or ref[at]['chap']!=packet['章']
                self.assertEqual(packet['到章末'], done)
                chapters += int(done)
            self.assertEqual(at,total)
        self.assertEqual((count, chapters), (434, 16))
        self.assertEqual(pictures, {'题图':8,'答图':4})

    def test_lesson_hides_next_solution_without_skipping_or_crossing_chapters(self):
        # Check this immutable fixture once instead of hashing every PDF for each ID.
        with patch('study.settings', return_value=settings(LOCK)), patch('study.load', lru_cache(None)(load)):
            self.check_lesson_order()

    def check_lesson_order(self):
        books = load(LOCK/'定稿指纹.json')['题目']
        previews = pictures = boundaries = jumps = 0
        for code in books:
            source = load(LOCK/'数据'/f'revised{code}.json')['items']
            for i, q in enumerate(source):
                nxt = source[i+1] if i+1 < len(source) else None
                same = bool(nxt and nxt['chap'] == q['chap'])
                lesson = window(LOCK, code, start=q['n'], size=5, mode='lesson')
                self.assertEqual(ids(lesson), [q['n']])
                self.assertEqual(lesson['当前序位'], i+1)
                self.assertEqual(lesson['题目'][0]['答案'], q['a'])
                self.assertEqual(lesson['本章题数'], sum(x['chap']==q['chap'] for x in source))
                self.assertEqual(lesson['本章选中题数'], lesson['本章题数'])
                self.assertEqual(lesson['下一批从'], nxt['n'] if nxt else None)
                self.assertEqual(lesson['到章末'], not same)
                if not same:
                    self.assertIsNone(lesson['下一道原题'])
                    boundaries += 1
                    continue
                preview = lesson['下一道原题']
                self.assertEqual(preview, window(LOCK, code, start=nxt['n'], size=1, mode='quiz')['题目'][0])
                self.assertEqual(preview['题干'], nxt['q'])
                self.assertTrue(set(preview) <= {'题号','层','题型','题干','选项','题图','习题页'})
                previews += 1
                pictures += int('题图' in preview)
                jumps += int(preview['题号'] != q['n']+1)
        self.assertTrue(previews and pictures and boundaries and jumps)

    def test_lesson_preserves_filter(self):
        book = load(LOCK/'数据/revisedor.json')['items']
        chapter = [x['n'] for x in book if x['chap'].startswith('第2章 ')]
        wanted = f'{chapter[-1]},{chapter[0]}'
        packet = window(LOCK,'运筹',ids=wanted,chapter='2',mode='lesson')
        self.assertEqual(packet['本章题数'],len(chapter))
        self.assertEqual(packet['本章选中题数'],2)
        self.assertEqual(ids(packet),[chapter[0]])
        self.assertEqual(packet['下一道原题']['题号'],chapter[-1])
        end=window(LOCK,'运筹',ids=wanted,start=packet['下一批从'],mode='lesson')
        self.assertIsNone(end['下一道原题'])
        self.assertIsNone(end['下一批从'])

    def test_number_is_not_position(self):
        a=window(LOCK,'大物',chapter='第１３章',start=34)
        self.assertEqual(ids(a),[34,35])
        self.assertTrue(a['到章末'])
        self.assertIn('题图',a['题目'][0])
        self.assertIsNone(a['下一批从'])
        b=window(LOCK,'运筹',start=15)
        self.assertEqual(ids(b),[15,16,30])
        self.assertEqual(b['下一批从'],31)
        self.assertEqual(ids(window(LOCK,'复变',start=372)),[372])
        with self.assertRaises(Stop):window(LOCK,'运筹',start=17)

    def test_just_one_step_and_no_answers_in_quiz(self):
        for course, n in [('大物',32),('运筹',4),('数据结构',17),('复变',220),('数构',87)]:
            quiz = window(LOCK,course,start=n,mode='quiz')
            self.assertTrue({'章内考点','脉络','自测'}.isdisjoint(quiz))
            for q in quiz['题目']:
                self.assertTrue(set(q) <= {'题号','层','题型','题干','选项','题图','习题页'})
            step = window(LOCK,course,start=n,mode='hint')
            self.assertEqual(ids(step),[n])
            self.assertEqual(step['题目'][0],quiz['题目'][0]|{'提示':step['题目'][0]['提示']})
        a=window(LOCK,'运筹',start=15)
        self.assertEqual(len({q['提示'] for q in a['题目']}),3)

    def test_first_round_circles_and_invalid_input(self):
        self.assertEqual(ids(window(LOCK,'大物',ids='69,68,70')),[68,69,70])
        self.assertIn(68,ids(window(LOCK,'大物',chapter='15',first=True)))
        for args in ({'ids':'999'}, {'ids':'55-51'}, {'ids':' '}, {'tier':'C','ids':'68'},
                     {'chapter':'4'}, {'size':6}, {'start':32,'chapter':'15'}, {'mode':'bad'}):
            with self.subTest(args=args),self.assertRaises(Stop):
                window(LOCK,'大物',**args)

    def test_marked_sheets_all_chapters_without_hints(self):
        result=window(LOCK,'运筹',mode='checklist',ids='34、4、３２、004')
        self.assertEqual(result['按书序题号'],[4,32,34])
        self.assertEqual(result['待重练题数'],3)
        self.assertEqual(result['分层题数'],{'A':1,'B':1,'C':1})
        self.assertEqual(result['分章清单']['第2章 线性规划']['B'],[32])
        for key in ['题干','答案','解析','提示']:
            self.assertNotIn(key,str(result))
        other=window(LOCK,'运筹',mode='checklist',ids='1,001,002–004')
        self.assertEqual(other['按书序题号'],[1,2,3,4])
        for args in ({},{'ids':''},{'ids':'999'},{'ids':'53?54'},{'ids':'55','chapter':'14'},
                     {'ids':'55','first':True},{'ids':'54','tier':'B'}, {'ids':'055','start':55}):
            with self.subTest(args=args),self.assertRaises(Stop):
                window(LOCK,'大物',mode='checklist',**args)

    def test_cli_from_empty_workspace(self):
        with tempfile.TemporaryDirectory() as home:
            before = manifest(Path(home))
            cmd = [sys.executable,'-B','-X','utf8',str(SKILL/'scripts/run.py'),
                   'coach','公开样例','大物','--from','68','--mode','quiz']
            run = subprocess.run(cmd,cwd=home,capture_output=True,check=True,timeout=30)
            self.assertEqual(ids(json.loads(run.stdout)),[68,69,70])
            self.assertNotIn('答案',run.stdout.decode('utf8'))
            bad = subprocess.run(cmd+['--chapter','13'],cwd=home,capture_output=True,timeout=30)
            self.assertNotEqual(bad.returncode,0)
            self.assertIn('起点题号',bad.stderr.decode('utf8'))
            marks=cmd[:cmd.index('--from')]+['--mode','checklist','--ids','068、034、068、032、069']
            run=subprocess.run(marks,cwd=home,capture_output=True,check=True,timeout=30)
            out=json.loads(run.stdout)
            self.assertEqual(out['按书序题号'],[32,34,68,69])
            self.assertEqual(out['分层题数'],{'A':2,'B':2,'C':0})
            self.assertEqual(before,manifest(Path(home)))


if __name__=='__main__':
    unittest.main()
