"""Chapter maps for guided practice. Keep exercises and solutions out of the map."""
import json
import re
from pathlib import Path

from common import APP, HOME, batch, choose_course, load, need, nonempty, project, publish, safe_name, settings

ASSETS = APP.parent / 'assets'


def register(sub):
    cmd = sub.add_parser('mindmap', help='按章导出离线思维导图，不含题干和答案')
    cmd.add_argument('project', nargs='?', help='当前题源项目或已选样例')
    cmd.add_argument('course', nargs='?', help='课程名或代号')
    cmd.add_argument('--chapter', help='首次打开时定位到该章，仍可切换其他章')
    cmd.add_argument('--outline', help='只有讲义或照片时使用的已核实单章提纲 JSON')
    cmd.add_argument('--out', help='导图的输出父目录，默认在工作区的生成结果中')


def plain(value, label):
    need(nonempty(value) and not re.search(r'[\x00-\x1f$]|<\s*/?[A-Za-z]', value),
         label+' 请用单行纯文字，不放标记、公式源码或网页标签。')
    return value.strip()


def branches(data, topics, label):
    """All topics must be reachable exactly once, even on a one-topic chapter."""
    need(isinstance(data,list) and data,label+' 请提供至少一个导图分支。')
    result, seen = [], set()
    for i,row in enumerate(data,1):
        where = f'{label} 导图分支 {i}'
        need(isinstance(row,dict),where+' 应当是对象。')
        question = plain(row.get('问题'),where+' 问题')
        note = plain(row.get('要点'),where+' 要点')
        group = row.get('考点')
        need(isinstance(group,list) and group,where+' 缺少考点。')
        names = [plain(v,where+' 考点') for v in group]
        for name in names:
            need(name not in seen,where+' 重复了考点 '+name)
            seen.add(name)
        entry = {'问题':question,'要点':note,'考点':names}
        if '直观解释' in row:
            gloss = row['直观解释']
            need(isinstance(gloss,dict) and set(gloss)==set(names),
                 where+' 的直观解释请按本分支的考点原名逐个填写，不多写或漏写。')
            entry['直观解释'] = {name:plain(gloss[name],where+' '+name+' 的直观解释') for name in names}
        result.append(entry)
    if topics is not None:
        missing = [v for v in topics if v not in seen]
        extra = sorted(seen-set(topics))
        need(not missing and not extra,label+' 的导图考点与章节不一致。请补齐或更正 '+'、'.join(missing+extra))
    return result


def chapter(title, guide, groups, items):
    lookup = {}
    for item in items:
        lookup.setdefault(item['topic'],{}).setdefault(item['rank'],[]).append(item['n'])
    rows = []
    for group in groups:
        points = []
        for name in group['考点']:
            point = {'name':name,'ids':lookup.get(name,{})}
            if '直观解释' in group:
                point['explain'] = group['直观解释'][name]
            points.append(point)
        rows.append(dict(question=group['问题'],note=group['要点'],topics=points))
    return dict(title=title,summary=guide.get('脉络',''),test=guide.get('自测',''),groups=rows)


def from_project(folder, course):
    cfg = settings(folder)
    code = choose_course(cfg,course)
    fixed = cfg['模式']=='定稿复现'
    name = cfg['课程'][code]
    if fixed:
        version = load(folder/'定稿指纹.json')['题目'][code]['记录标识']
        items = load(folder/'数据'/f'revised{code}.json')['items']
        notes = load(ASSETS/'chapters.json')[code]
        maps = load(ASSETS/'mindmaps.json')[code]
        need(set(maps)==set(notes)=={q['chap'] for q in items},name+' 的样例章节和导图不一致。')
        outline = [(title,guide,maps[title],list(dict.fromkeys(q['topic'] for q in items if q['chap']==title)))
                   for title,guide in notes.items()]
    else:
        from materials import index
        from source import data_course
        unit = data_course(folder,code,name,{s['文件']:s for s in index(folder)})
        version, items = unit['key'],unit['items']
        outline = [(c['name'],c['guide'],c.get('branches'),c['topics']) for c in unit['chapters'].values()]
    chapters = []
    for title,guide,data,topics in outline:
        relevant = [q for q in items if q['chap']==title]
        if data is not None:
            groups = branches(data,topics,title)
        else:
            # Older projects carry no conceptual grouping. Do not invent relationships.
            groups = [{'问题':'本章考点','要点':'','考点':topics}]
        chapters.append(chapter(title,guide,groups,relevant))
    return dict(course=name,source='样例' if fixed else '题册',version=version,chapters=chapters)


def from_outline(path):
    obj = load(path)
    need(isinstance(obj,dict),'提纲应包含课程、章和导图。')
    name = plain(obj.get('课程'),'课程')
    title = plain(obj.get('章'),'章名')
    guide = {k:plain(obj[k],k) for k in ('脉络','自测') if k in obj}
    groups = branches(obj.get('导图'),None,title)
    return dict(course=name,source='提纲',version='',chapters=[chapter(title,guide,groups,[])])


def render(data, first=None):
    from study import chapter_name
    titles = [ch['title'] for ch in data['chapters']]
    start = 0
    if first is not None:
        target = chapter_name(first,[{'chap':name} for name in titles])
        start = titles.index(target)
    # Data is inert JSON, then textContent only. No exercise text, local paths or answer fields.
    content = json.dumps(dict(data,start=start),ensure_ascii=False,separators=(',',':'))
    content = content.replace('&',r'\u0026').replace('<',r'\u003c').replace('>',r'\u003e')
    template = (APP/'mindmap.html').read_text('utf8')
    need(template.count('<!--MAP_DATA-->')==1,'导图模板缺少数据位置。')
    return template.replace('<!--MAP_DATA-->',content)


def run(args):
    out = Path(args.out).resolve() if args.out else HOME/'生成结果'
    need(not out.is_relative_to(APP.parent.resolve()),'请在技能目录外生成导图。')
    if args.outline:
        need(not (args.project or args.course),'指定提纲时请不要同时指定题库。')
        data = from_outline(Path(args.outline))
    else:
        need(args.project and args.course,'请给出当前项目和课程，或用 --outline 提供单章提纲。')
        folder = project(args.project)
        need(not out.is_relative_to(folder.resolve()),'请在题源项目目录外生成导图。')
        data = from_project(folder,args.course)
    page = render(data,args.chapter)
    filename = safe_name(data['course'])+'_章节思维导图'
    with batch(out) as (_,stage):
        (stage/(filename+'.html')).write_text(page,encoding='utf8',newline='\n')
        return publish(stage,out,filename)/(filename+'.html')
