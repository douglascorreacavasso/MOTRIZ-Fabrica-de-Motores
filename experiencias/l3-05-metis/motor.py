"""MÊTIS: optional review-only precondition on simulated declarative tasks."""
from metis_base import executar as old
def executar(e,p=None):
    if not isinstance(e,dict) or 'review_gate' not in e:return old(e,p)
    g=e['review_gate']
    if not isinstance(g,dict) or type(g.get('max_actions')) is not int or not 1<=g['max_actions']<=32:return {'erro':'gate invalido'}
    required=g.get('required');verified=g.get('verified')
    if not isinstance(required,list) or not isinstance(verified,list) or any(not isinstance(x,str) for x in required+verified) or len(required)>32 or len(set(required))!=len(required):return {'erro':'recibos invalidos'}
    missing=[x for x in required if x not in verified]
    if missing:return {'cumpriu':False,'estado':'abster_recibo','faltantes':missing,'simulado':False,'atlas':'bloqueado','homologado':False}
    if not isinstance(e.get('acoes'),list) or len(e['acoes'])>g['max_actions'] or not isinstance(e.get('fatos'),list) or len(e['fatos'])>32:return {'cumpriu':False,'estado':'abster_orcamento_entrada','simulado':False,'atlas':'bloqueado','homologado':False}
    r=old(e,p)
    return {**r,'estado':'simulacao_consultiva','simulado':True,'atlas':'bloqueado','homologado':False}
