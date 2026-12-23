"""Synthetic worksheet candidate only. No filesystem/network operations."""
import json,sys
CONFIG = {'facts': ['draft', 'blocked', 'reviewed', 'formatted', 'exported', 'pending', 'note'], 'actions': {'review': {'nome': 'review', 'requer': ['draft', 'note'], 'impede': ['blocked'], 'acrescenta': ['reviewed'], 'remove': []}, 'format': {'nome': 'format', 'requer': ['pending', 'reviewed'], 'impede': ['blocked'], 'acrescenta': ['formatted'], 'remove': ['pending']}, 'export': {'nome': 'export', 'requer': ['formatted', 'reviewed'], 'impede': ['blocked', 'pending'], 'acrescenta': ['exported'], 'remove': []}}, 'plan': ['review', 'format', 'export'], 'goal': ['exported', 'reviewed', 'formatted']}
def run(data):
    u=set(CONFIG['facts'])
    if type(data) is not dict or set(data)!=u or any(type(v) is not bool for v in data.values()):return {'state':'abstain-invalid'}
    s={k for k,v in data.items() if v};done=[]
    for name in CONFIG['plan']:
        a=CONFIG['actions'][name]
        if not set(a['requer'])<=s or set(a['impede'])&s:return {'state':'abstain-guard','steps':done}
        s=(s-set(a['remove']))|set(a['acrescenta']);done.append(name)
    if not set(CONFIG['goal'])<=s:return {'state':'abstain-goal','steps':done}
    return {'state':'candidate-success','steps':done,'score':2*len(done)+1,'result':{k:k in s for k in sorted(u)}}
if __name__=='__main__':
    try:r=run(json.loads(sys.stdin.read(8192)))
    except (ValueError,TypeError):r={'state':'abstain-invalid'}
    print(json.dumps(r,sort_keys=True))
