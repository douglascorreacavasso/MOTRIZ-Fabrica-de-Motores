from pathlib import Path
import sys,json,time,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'rastreio-de-objeto'/'0.1.1';OLD=BASE/'L2-03-ota-rastreio'/'perfil'/'motores'/'rastreio-de-objeto'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')];sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np
from scipy.optimize import linear_sum_assignment as baseline
from assignment_cpu import linear_sum_assignment
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    rng=np.random.default_rng(91862);errors=[]
    for i in range(30):
        n=int(rng.integers(2,15));m=int(rng.integers(2,15));a=rng.uniform(0,10,(n,m));rr,cc=baseline(a);r,c=linear_sum_assignment(a)
        errors.append(abs(float(a[rr,cc].sum()-a[r,c].sum())))
    tie=np.ones((4,3));r,c=linear_sum_assignment(tie);r2,c2=linear_sum_assignment(tie)
    f0=[{'timestamp':0,'caixas':[[0,0,8,8],[40,20,8,8]]},{'timestamp':.2,'caixas':[[42,20,8,8],[2,0,8,8]]},{'timestamp':.4,'caixas':[[4,0,8,8]]},{'timestamp':.6,'caixas':[]},{'timestamp':.8,'caixas':[[8,0,8,8]]},{'timestamp':2.,'caixas':[[10,0,8,8]]}]
    x=executar({'quadros':f0},{'max_gap':1,'gate_px':12});ids=[[v['track_id'] for v in t['observacoes']] for t in x['quadros']]
    try:linear_sum_assignment(np.ones((201,1)))
    except ValueError:cap=True
    else:cap=False
    checks={'30_rectangular_optima':max(errors)<1e-8,'tie_deterministic':bool(np.array_equal(r,r2) and np.array_equal(c,c2) and tie[r,c].sum()==3),'track_expected':ids[:5]==[[1,2],[2,1],[1],[],[1]],'gap_new':ids[5][0] not in (1,2),'no_metric':all(v['center_xyz_m'] is None and v['speed_m_s'] is None for t in x['quadros'] for v in t['observacoes']),'budget_reject':cap,'timestamp_reject':bool(executar({'quadros':[f0[0],f0[0]]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('rastreio-de-objeto',con,'0.1.1',str(P),estado='candidata');job=f.provar('rastreio-de-objeto','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('rastreio-de-objeto',))[0]['versao_ativa'];f.b.con.close()
    positive=C.rodar(str(P),[{'entrada':{'quadros':f0},'parametros':{'max_gap':1,'gate_px':12}}])['resultados'][0];native_ids=[[v['track_id'] for v in t['observacoes']] for t in positive.get('saida',{}).get('quadros',[])]
    rec={'checks':checks,'direct':all(checks.values()),'native':pf,'native_positive':bool(positive.get('ok') and native_ids==ids),'active':active,'max_assignment_cost_error':max(errors),'ids':ids,'old_sha':hashlib.sha256((OLD/'rastreio3d.py').read_bytes()).hexdigest(),'scope':'only virtual supplied geometric boxes, exact old OTA track code except independent bounded cost solver, SciPy comparison outside guard; no camera/person identity/metric motion/physical control'}
    (ROOT/'receipt-l2-03-011.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
