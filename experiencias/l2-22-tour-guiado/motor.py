"""Tour guided pure transition, no side effects or device control."""
def executar(e,p=None):
    if not isinstance(e,dict):return {'erro':'entrada'}
    steps=e.get('steps');pos=e.get('pos');action=e.get('action')
    if not isinstance(steps,list) or not 1<=len(steps)<=100 or any(not isinstance(x,str) or not 1<=len(x)<=240 for x in steps):return {'erro':'passos'}
    if type(pos)!=int or not 0<=pos<len(steps):return {'erro':'posicao'}
    if action not in ('next','back','reset','show'):return {'erro':'acao'}
    nxt=min(pos+1,len(steps)-1) if action=='next' else max(0,pos-1) if action=='back' else 0 if action=='reset' else pos
    return {'schema':'tour/1','pos':nxt,'step':steps[nxt],'total':len(steps),'done':nxt==len(steps)-1,'boundary':nxt==pos and action in ('next','back'),'executed_action':False}
