"""Use the actual question order in both public selections and student editions."""
def suggest(items):
    selected={(x['chap'],x['topic']) for x in items if x['rank']=='A' or x.get('first') or x.get('training')=='全'}
    order=[]
    for x in items:
        point=(x['chap'],x['topic'])
        if x['rank']=='A' or x.get('first') or x.get('training')=='全' or point not in selected:
            order.append(x['n'])
            selected.add(point)
    return order

def additional(items):
    chosen=set(suggest(items))
    return [x['n'] for x in items if x['n'] in chosen and x['rank']!='A']

def shortline(items):
    return f'首轮建议   {len(suggest(items))} 题     从 A 题开始，补齐各章考点'

def prose(items,link):
    return '**首轮建议**　'+'、'.join(link(n) for n in suggest(items))+'。先试基础题，再练还没覆盖的考点。'
