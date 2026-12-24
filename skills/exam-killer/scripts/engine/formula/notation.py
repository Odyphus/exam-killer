"""Display formulae without changing source solutions or programming syntax."""
import re,json,html
from pathlib import Path
here=Path(__file__).resolve().parent
mathpat=re.compile(r'\$\$([\s\S]+?)\$\$|\$([^$\n]+?)\$')
piece=re.compile(r'[^\u3400-\u9fff，。；：！？、\n　“”【】（）]+')
def read_json(f):
 return json.loads((here/f).read_text('utf8'))
def compact(s):
 return re.sub(r'\\frac\s*([A-Za-z0-9])([A-Za-z0-9])(?![0-9])',r'\\frac{\1}{\2}',s)
def marked(s):return '$'+compact(s.strip())+'$'
def load_map(name):
 raw=read_json(name+'_runs.json')
 result={}
 for line in (here/(name+'_math.txt')).read_text('utf8').splitlines():
  if not line or line.startswith('#'):continue
  i,s=line.split(' ',1)
  assert int(i)<len(raw) and raw[int(i)] not in result
  result[raw[int(i)]]=''.join(marked(t) if t and not j%2 else t for j,t in enumerate(s.split('@')))
 assert len(result)==len(raw)
 return result
phmap=load_map('ph')
phmap['∮ Eₖ·dl＝−dΦ/dt']=marked(r'\oint\mathbf E_k\cdot\mathrm d\mathbf l=-\frac{\mathrm d\Phi}{\mathrm dt}')
phmap['μ₀a ln 2 · ∣λ dv/dt∣/(2πR)']=marked(r'|i(t)|=\frac{\mu_0 a\ln 2}{2\pi R}\left|\lambda\frac{\mathrm d v}{\mathrm d t}\right|')
for orig,tex in {'v＝v(t₂)+g(t−t₂)':'v=v(t_2)+g(t-t_2)','v＝gt':'v=gt','i＝0 A':r'i=0\,\mathrm A','λt < 1':r'\lambda t<1','λt = 1':r'\lambda t=1','λt > 1':r'\lambda t>1','k₂＝(n＋1)k':'k_2=(n+1)k','x＝0.006 cos(πt−π) m':r'x=0.006\cos(\pi t-\pi)\,\mathrm m'}.items():phmap[orig]=marked(tex)
def physics(s):
 if s=='约 916 条/mm。':return '每毫米约 916 条。'
 if s.startswith('(√(') and '，' in s:
  first,second=s[1:-1].split('，')
  return marked(r'\left('+phmap['('+first][2:-1]+r',\, '+(phmap[second][1:-1] if second!='0' else '0')+r'\right)')
 if s in ('(nk，(n＋1)k)','((n＋1)k，k/n)','((n＋1)k/n，(n＋1)k)','(nk/(n＋1)，k/(n＋1))'):
  parts={'nk':'nk','(n＋1)k':'(n+1)k','k/n':r'\frac{k}{n}','(n＋1)k/n':r'\frac{(n+1)k}{n}','nk/(n＋1)':r'\frac{nk}{n+1}','k/(n＋1)':r'\frac{k}{n+1}'}
  return marked(r'\left('+r',\,'.join(parts[v] for v in s[1:-1].split('，'))+r'\right)')
 def sub(m):
  t=m[0];z=t.strip()
  return t.replace(z,phmap[z]) if z in phmap else t
 return piece.sub(sub,s)
# OR expressions are short except for these terms; protect entire numerators first.
OR={
'3/(1/4)':r'\frac{3}{\frac14}','(15a＋3)/4':r'\frac{15a+3}{4}',
'σⱼ/(−aᵣⱼ)':r'\frac{\sigma_j}{-a_{rj}}','(6＋9)/3':r'\frac{6+9}{3}',
'yₖ/λ':r'\frac{y_k}{\lambda}','xᵢⱼ＝aᵢbⱼ/Q':r'x_{ij}=\frac{a_i b_j}{Q}',
'(s₁＋s₂)/3':r'\frac{s_1+s_2}{3}',
'(c/n)ⁿ':r'\left(\frac{c}{n}\right)^n','c/n':r'\frac{c}{n}',
't(48−t)²/4':r'\frac{t(48-t)^2}{4}','(48−t)(48−3t)/4':r'\frac{(48-t)(48-3t)}{4}',
'[r/(k−1)]ᵏ⁻¹':r'\left[\frac{r}{k-1}\right]^{k-1}','(s/k)ᵏ':r'\left(\frac{s}{k}\right)^k',
's/k':r'\frac{s}{k}','4t(s−3t)³/27':r'\frac{4t(s-3t)^3}{27}',
'4(s−3t)²(s−12t)/27':r'\frac{4(s-3t)^2(s-12t)}{27}',
'(27/4)/3':r'\frac{\frac{27}{4}}{3}','1/n':r'\frac1n','(6−2＋8)/3':r'\frac{6-2+8}{3}',
'x₁＋(9/14)x₂≤51/14':r'x_1+\frac{9}{14}x_2\le \frac{51}{14}',
'−2x₁＋x₂≤1/3':r'-2x_1+x_2\le \frac{1}{3}',
'x₁＋(2/3)s₁−(1/3)s₂＝7/3':r'x_1+\frac{2}{3}s_1-\frac{1}{3}s_2=\frac{7}{3}',
'f(−7/3)':r'f\!\left(-\frac{7}{3}\right)',
'(5−t/8,30−5t/4,t)':r'\left(5-\frac t8,30-\frac{5t}{4},t\right)',
}
DS={
'(k+1)(k+2)/2':r'\frac{(k+1)(k+2)}{2}','(n+…+0)/(n+1)':r'\frac{n+\cdots+0}{n+1}',
'(n−1)/3':r'\frac{n-1}{3}','2i/[n(n+1)]':r'\frac{2i}{n(n+1)}',
'n(n+1)(n−1)/6':r'\frac{n(n+1)(n-1)}{6}','(n−1)/2':r'\frac{n-1}{2}',
'18/(4−1)−2×(3+1)':r'\frac{18}{4-1}-2\times(3+1)',
'i(i−1)/2+j−1':r'\frac{i(i-1)}2+j-1','n(n+1)/2':r'\frac{n(n+1)}2',
'B[1…n(n+1)/2]':r'B\!\left[1\,\ldots\,\frac{n(n+1)}2\right]',
'(i−1)(2n−i+2)/2 + j−i+1':r'\frac{(i-1)(2n-i+2)}{2}+j-i+1',
'(a−b×c)×(d+e/f)':r'(a-b\times c)\times\left(d+\frac{e}{f}\right)',
'n(n−1)/2':r'\frac{n(n-1)}2','n/2−1':r'\left\lfloor\frac{n}{2}\right\rfloor-1',
'n/2+n%2':r'\left\lceil\frac{n}{2}\right\rceil','n/10':r'\left\lfloor\frac n{10}\right\rfloor',
'T(n)=T(n/2)+Θ(1)':r'T(n)=T\!\left(\frac n2\right)+\Theta(1)',
'T(n)=2T(n/2)+Θ(n)':r'T(n)=2T\!\left(\frac n2\right)+\Theta(n)',
'n/2':r'\frac n2'}
MATH_RX={k:re.compile('|'.join(re.escape(t) for t in sorted(d,key=len,reverse=True))) for k,d in [('or',OR),('ds',DS)]}
DIV=re.compile(r'(?:(?:\d*(?:[xsaMtzy][₀-₉²³⁴]?))|\d+)/(\d+)')
def simple(m):
 u,v=m[0].split('/')
 u=re.sub(r'[₀-₉]',lambda a:'_'+str(ord(a[0])-8320),u)
 for ch,d in zip('²³⁴','234'):u=u.replace(ch,'^'+d)
 return marked(r'\frac{'+u+'}{'+v+'}')
def other(c,n,s):
 if '/' not in s:return s
 if c=='ds':
  if n in (69,99,100):return re.sub('[ 　]+/[ 　]+','；',s)
  if n==27:s=s.replace('前 n/2 个','前 '+marked(r'\left\lfloor\frac{n}{2}\right\rfloor')+' 个')
 if s.startswith('    ') and c=='ds':return s
 s=MATH_RX[c].sub(lambda m:marked((OR if c=='or' else DS)[m[0]]),s)
 s=DIV.sub(simple,s)
 # Treat numeric tuples as a unit; make fences as tall as the fractions.
 def wrap_env(m):
  a,t,b=m.groups()
  if '$' not in t:return m[0]
  if not re.fullmatch(r'(?:(?:\$[^$]+\$)|[0-9,\s−＋+\-｜])+',t):return m[0]
  t=t.replace('$','').replace('−','-').replace('＋','+').replace('｜',r'\mid ')
  return marked(r'\left'+a+t+r'\right'+b)
 return re.sub(r'([(\[])([^()\[\]\n]+)([)\]])',wrap_env,s)
from formula.explain import explain
def convert(c,n,s,field='text'):
 # Revised items are already fully typeset at authoring. Do not translate their TeX twice.
 if c not in ('or','ph','ds') or (c=='ph' and n>280):return s
 if field=='why':
  return explain(s,lambda t:convert(c,n,t))
 if c=='ph' and n==117 and field=='title':
  return '已知相位差求两点间距'
 if c=='ph':return physics(s)
 if c=='ds' and chr(96)*3 in s:
  return (chr(96)*3).join(t if j%2 else other(c,n,t) for j,t in enumerate(s.split(chr(96)*3)))
 return other(c,n,s)
def pdf(it,s):
 from formula.typeset import encode
 return encode(convert(it['subject'],it['n'],s))
def browser(it,s):
 from formula.typeset import mobile
 return mobile(convert(it['subject'],it['n'],str(s)))
