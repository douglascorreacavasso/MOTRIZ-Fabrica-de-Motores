"""MÉTRON 0.1.1 candidate receipt composition; preserve the old interface."""
import math
from metron_base import executar as old
EXPECTED=('audio','video','imagem','3d')
def executar(e,p=None):
    if not isinstance(e,dict) or e.get('tipo')!='multimodal_recibos':return old(e,p)
    d=e.get('dado')
    if not isinstance(d,list) or len(d)>4:return {'erro':'lista de ate quatro recibos'}
    by={}
    for q in d:
        if not isinstance(q,dict) or q.get('filho') not in EXPECTED or q['filho'] in by:return {'erro':'filho invalido ou repetido'}
        sha=q.get('sha256')
        if not isinstance(sha,str) or len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):return {'erro':'digest invalido'}
        mode=q.get('estado')
        if mode not in ('native_escopo_limitado','direto_parcial','bloqueado'):return {'erro':'estado invalido'}
        m=q.get('medidas')
        if not isinstance(m,dict) or len(m)>32 or any(not isinstance(k,str) or len(k)>64 or type(v) not in (float,int) or not math.isfinite(v) for k,v in m.items()):return {'erro':'medidas nao finitas ou invalidas'}
        by[q['filho']]={'estado':mode,'sha256_declarado':sha,'medidas':m,'verificado_externo':False}
    missing=[k for k in EXPECTED if k not in by]
    limits=[k for k in EXPECTED if k in by and by[k]['estado']!='native_escopo_limitado']
    return {'tipo':'multimodal_recibos','schema':'metron.receipts/1','filhos':by,'faltantes':missing,'limitados':limits,'estado':'incompleto' if missing else 'parcial' if limits else 'declarado_sem_verificacao_externa','homologado':False}
