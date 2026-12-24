from collections import Counter
from itertools import groupby
def current_intro(items,intro):
 _,old=intro.split('清华原题按本次题型筛出的',1)
 rest='题干采用'+old.split('题干采用',1)[1]
 cnt=Counter(t['form'] for t in items)
 part=f"共 {cnt['选择']} 道选择、{cnt['填空']} 道填空、{cnt['计算']} 道计算。清华原题按本次题型筛出的 228 个题号全部保留，另有 {len(items)-228} 道分章题和同考点改编题。"
 new='**本次补题**　281–294 插在相应章节里。第 14 章共 6 道选择题。已经刷过旧册，可在二刷工具中选“本次补题”，只练下面这 14 道。'
 return part+rest.split('## 先练哪几类')[0].strip()+'\n\n'+new+'\n\n'+supp_table(items)+'\n\n## 先练哪几类'+rest.split('## 先练哪几类',1)[1]
def supp_table(items,links=True):
 lines=['| 章节 | 补题 | 重点 |','|---|---|---|']
 for name,g in groupby(items,key=lambda t:t['chap']):
  supp=[t for t in g if t.get('supplement')]
  nums='、'.join(f"[{t['n']}](#q{t['n']})" if links else str(t['n']) for t in supp)
  lines.append('| '+name+' | '+nums+' | '+'、'.join(t['title'] for t in supp)+' |')
 return '\n'.join(lines)
