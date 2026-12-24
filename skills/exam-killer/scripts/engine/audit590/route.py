ROUTE={4: ('全', '图解', '画两组边界，判断可行性。有可行点再比顶点、看射线。'), 7: ('全', '标准形', '写完变量替换、等式、初基和人工变量的初值。'), 34: ('练', '两阶段法', '写辅助目标、换基顺序和转入第二阶段时的检验数。')}
FULL=[n for n,(kind,*_) in ROUTE.items() if kind=='全']
def advice(n):
 kind,_,s=ROUTE[n]
 return ('**练习建议 · 完整做**　' if kind=='全' else '**练习建议 · 先做关键步骤**　')+s
def validate(items):
 assert list(ROUTE)==[it['n'] for it in items if it['form']=='综合']
 return len(FULL),len(ROUTE)-len(FULL)
