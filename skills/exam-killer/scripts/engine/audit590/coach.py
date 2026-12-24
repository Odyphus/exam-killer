CORE={}
MORE={34: ('练习分数消元', '写出第一阶段第一次换基后的表。下一轮哪些行可以参加比值检验？')}
ALL=dict(sorted({**CORE,**MORE}.items()))
def tag(n):
 return '计算器'+('跟练' if n in CORE else '选练')
def label(n):
 return f'{tag(n)}   ·   {ALL[n][0]}      对话里发“带我做运筹 {n:03d}”'
def detail(n):
 return f'**{tag(n)} · {ALL[n][0]}**　对话里发“带我做运筹 {n:03d}”。{ALL[n][1]}'
