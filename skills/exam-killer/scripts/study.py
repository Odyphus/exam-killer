"""Small, read-only windows in print order. The conversation owns navigation."""
import re
import sys
import unicodedata

from common import APP, choose_course, load, need, parse_ids, real_file, settings

ASSETS = APP.parent / 'assets'
MODES = ('teach', 'lesson', 'quiz', 'hint', 'checklist')
# Use exactly the same first pass and calculator checkpoints as the books.
sys.path.insert(0, str(APP / 'engine'))
try:
    from audit590 import rounds, coach, route
finally:
    sys.path.pop(0)


def register(sub):
    cmd = sub.add_parser('coach', help='按书页顺序准备当前题和随后几题，支持先答、提示与对照讲解')
    cmd.add_argument('project')
    cmd.add_argument('course')
    cmd.add_argument('--chapter', help='原章号或完整章名')
    cmd.add_argument('--from', type=int, dest='start', help='本次从这个纸质题号开始，含本题')
    cmd.add_argument('--ids', help='只练指定的圈题，按题册顺序')
    cmd.add_argument('--tier', choices=list('ABC'))
    cmd.add_argument('--first', action='store_true', help='只用解析册建议的首轮题')
    cmd.add_argument('--mode', choices=MODES, default='teach',
                     help='lesson 只讲一题并预览下道原题。checklist 汇总勾题单，须配合 --ids')
    cmd.add_argument('--size', type=int, choices=range(1,6), default=3, help='每批 1 至 5 题')


def chapter_name(value, items):
    if value is None:
        return None
    value = unicodedata.normalize('NFKC', value.strip())
    names = list(dict.fromkeys(x['chap'] for x in items))
    match = re.fullmatch(r'第?\s*(\d+)\s*章?', value)
    choices = [n for n in names if (n.startswith(f'第{int(match[1])}章 ') if match else
               value in (n, n.partition(' ')[2]))]
    need(len(choices) == 1, '请核对章号或完整章名。可选 ' + '、'.join(names))
    return choices[0]


def window(p, course, *, start=None, chapter=None, tier=None, ids=None,
           first=False, mode='teach', size=3):
    """Never infer n+1, and never mix sample and student data for matching names."""
    cfg = settings(p)
    c = choose_course(cfg, course)
    name = cfg['课程'][c]
    fixed = cfg['模式']=='定稿复现'
    need(mode in MODES and size in range(1,6), '模式或批量不正确。')
    solutions = mode in ('teach', 'lesson')
    if mode=='checklist':
        need(ids is not None, '请用 --ids 提供已经辨认清楚的题号，不能把空白勾题单当整本。')
        need(start is None and chapter is None and tier is None and not first,
             '统计勾题单时只传课程和 --ids，避免筛选条件漏掉圈题。')
    if fixed:
        meta = load(p/'定稿指纹.json')['题目'][c]
        items = load(p/'数据'/f'revised{c}.json')['items']
        key = meta['记录标识']
        pages = {n: [q,a] for n,q,a,*_ in meta['题页答页留白']}
        notes = load(ASSETS/'chapters.json')[c] if solutions else {}
        prompts = load(ASSETS/'prompts'/f'{c}.json') if solutions or mode == 'hint' else {}
    else:
        from source import data_course
        from materials import index
        # Reading a finished course must not require the other courses to be ready.
        unit = data_course(p, c, name, {s['文件']:s for s in index(p)})
        items, key = unit['items'], unit['key']
        raw = load(p/f'{c}.json')
        figures = {q['题号']:q['附图'] for q in raw['题目'] if q.get('附图')}
        notes = {ch['name']:ch['guide'] for ch in unit['chapters'].values()}

    need(items, '这门课没有入册题。请先用该课现有的题册或补齐题源。')
    section = chapter_name(chapter, items)
    allowed = parse_ids(ids, [x['n'] for x in items]) if ids is not None else None
    # Vision stays in the conversation. Validate only confirmed, course-specific IDs.
    if mode=='checklist':
        chapters, order = {}, []
        counts = dict.fromkeys('ABC', 0)
        for x in items:
            if x['n'] not in allowed:
                continue
            row = chapters.setdefault(x['chap'], {'题数':0, 'A':[], 'B':[], 'C':[]})
            row[x['rank']].append(x['n'])
            row['题数'] += 1
            counts[x['rank']] += 1
            order.append(x['n'])
        need(len(order)==len(allowed), '请检查题册的题号是否重复或缺失。')
        return {'课程':name, '版本':key, '待重练题数':len(order), '分层题数':counts,
                '分章清单':chapters, '按书序题号':order}
    recommended = set(rounds.suggest(items)) if first else None
    # Preserve the printed sequence even when new IDs were inserted between old numbers.
    seq = [x for x in items if (section is None or x['chap'] == section)
           and (tier is None or x['rank'] == tier)
           and (allowed is None or x['n'] in allowed)
           and (recommended is None or x['n'] in recommended)]
    need(seq, '该范围没有题。请核对章节、层次、圈题或首轮条件。')
    pos = 0 if start is None else next((i for i,x in enumerate(seq) if x['n'] == start), -1)
    need(pos >= 0, '起点题号不在本次范围内，请核对科目、版本、筛选条件和原题号。')
    here = seq[pos]['chap']
    # Quiz and next-question preview share a positive list of student-visible fields.
    def question(x):
        n = x['n']
        row = {'题号':n, '层':x['rank'], '题型':x['form'], '题干':x['q']}
        if x.get('opts'):
            row['选项'] = x['opts']
        if fixed:
            row['习题页'] = pages[n][0]
            prefix = f'{c}-{n:03d}-'
            pics = sorted((ASSETS/'study').glob(prefix+'Q*.png'))
            if not pics and x.get('diagram'):
                pics = [real_file(p/'数据/pic', x['diagram'])]
        else:
            pics = [real_file(p/'附图',figures[x.get('source_n',n)])] if x.get('diagram') else []
        if pics:
            row['题图'] = [str(f) for f in pics]
        return row

    batch = []
    limit = 1 if mode in ('hint','lesson') else size
    for x in seq[pos:pos+limit]:
        if x['chap'] != here:
            break
        row = question(x)
        n = x['n']
        if mode != 'quiz':
            row['提示'] = prompts[str(n)] if fixed else x['hint']
        if solutions:
            if x.get('review','记录齐全') != '记录齐全':
                row['待核对'] = x['review']
            else:
                row.update(考点=x['topic'], 答案=x['a'], 解析=x['why'], 出处=x['src'])
                if x.get('lesson_point'):
                    row['对应考点'] = x['lesson_point']
                if fixed:
                    row['答案页'] = pages[n][1]
                    if x.get('err'):
                        row['订正'] = x['err']
                    if x.get('extra'):
                        row['变式'] = {'题干':x['extra'][0], '解析':x['extra'][1]}
                    diagrams = sorted((ASSETS/'study').glob(f'{c}-{n:03d}-A*.png'))
                    if diagrams:
                        row['答图'] = [str(f) for f in diagrams]
                if x.get('training'):
                    row['书写建议']=x['training']+' · '+x['practice']
                if x.get('tool_label'):
                    row['工具跟练']=x['tool_label']+' · '+x['tool_note']
                if fixed and c == 'or':
                    if n in coach.ALL:
                        row['计算器跟练'] = coach.ALL[n]
                    if n in route.ROUTE:
                        row['书写建议'] = route.advice(n)
        batch.append(row)
    end = pos + len(batch)
    out = {'课程':name, '版本':key, '章':here, '范围内题数':len(seq), '当前序位':pos+1,
           '本章题数':sum(x['chap']==here for x in items),
           '本章选中题数':sum(x['chap']==here for x in seq),
           '题目':batch, '下一批从':seq[end]['n'] if end < len(seq) else None,
           '到章末':end == len(seq) or seq[end]['chap'] != here}
    if mode == 'lesson':
        # Preview never advances the cursor. Start the next chapter with its own map.
        out['下一道原题'] = None if out['到章末'] else question(seq[end])
    if solutions:
        out['章内考点'] = list(dict.fromkeys(x['topic'] for x in items if x['chap']==here))
        out.update(notes[here])
    return out
