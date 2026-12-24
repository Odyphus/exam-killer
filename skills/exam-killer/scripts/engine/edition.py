"""Print revision. Keep the stable ID independent of the physical position."""
import json, re
from pathlib import Path

D=Path(__file__).resolve().parent
# Each blank rule is one writing baseline. The student supplies headings/columns.
# Single-tableau rows include a heading, constraints and reduced-cost line.
# Leave a separate, unruled finish area for the result.
RULES={
 17:24, 18:19, 23:24, 34:21, 44:17, 48:14, 50:12, 53:9, 61:20, 65:23, 66:16,
 74:14, 75:14, 78:17, 85:16, 118:18, 129:8, 136:13, 142:11, 145:10, 149:15, 150:12,
}
# Minimum remaining clear space in millimetres for unruled calculations and drawings.
SPACE={4:94,7:65,25:99,27:91,43:76,55:81,64:91,91:86,92:91,97:92,98:96,
 106:120,109:138,110:72,112:112,116:70,117:112,128:84,130:99,132:91,135:108}
FINISH={i:10 for i in RULES}
FINISH.update({23:11,34:10,61:14,65:12,66:14,74:15,75:13,78:14,85:15,118:14,129:14,136:13,142:13,145:12,149:13,150:12})
# Allow handwritten work to use between a comfortable target and its tested floor.
# Plotting/branching exercises stay unruled.
MINSPACE={4:80,7:55,25:80,27:86,43:74,55:78,64:77,91:80,92:80,97:77,98:75,
 106:100,109:110,110:61,112:90,116:59,117:95,128:65,130:80,132:74,135:90}
def make(c):
 return json.loads((D/('revised'+c+'.json')).read_text('utf8'))['items']

def byid(items):return {z['n']:z for z in items}
def ranges(nums):
 nums=sorted(nums)
 parts=[];a=b=nums[0]
 for x in nums[1:]+[None]:
  if x==b+1:b=x;continue
  parts.append(f'{a:03d}'+(f'–{b:03d}' if a!=b else ''))
  if x is not None:a=b=x
 return '、'.join(parts)
def describe(chunk):
 rows=list(chunk)
 main=[q['n'] for q in rows if not q.get('supplement')]
 live=[q['n'] for q in rows if q.get('supplement')]
 return '、'.join(ranges(a) for a in (main,live) if a)
def rowcount(items):return sum(bool(t.get('supplement')) for t in items)
