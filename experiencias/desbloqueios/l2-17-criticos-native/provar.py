from pathlib import Path
import sys,json,time,itertools
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'criticos-de-video'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motor import executar,time_f1
from motriz import contrato as C
from motriz.servico import Fabrica
def brute(a,b):
    if not a:return float(not b)
    if not b:return 0.
    m=0
    for z in range(1,min(len(a),len(b))+1):
        if any(all(abs(x-y)<=.35 for x,y in zip(xs,ys)) for xs in itertools.combinations(a,z) for ys in itertools.permutations(b,z)):m=z
    return 2*m/(len(a)+len(b))
def main():
    a={'dif':[0,2,40,0,3],'fps':4,'events':[.5]};st={'dif':[0]*5,'fps':4,'events':[]};bad={'dif':[0]*12,'fps':4,'events':[]};dup=dict(a,events=[.4,.6])
    def req(t,s):return {'origem':'sintetica','target':t,'candidate':s}
    e=req(a,dup);r=executar(e)
    subsets=[list(x) for n in range(5) for x in itertools.combinations([0.,.2,.5,.8],n)]
    maxerr=max(abs(time_f1(x,y)-brute(x,y)) for x in subsets for y in subsets)
    checks={'same':not executar(req(a,a))['refazer'],'static':not executar(req(st,st))['refazer'],'wrong_duration':executar(req(a,bad))['refazer'],'dup_penalized':abs(r['scores']['c_tempo_trocas']-2/3)<1e-10 and r['refazer'],'false_positive_event':time_f1([],[.5])==0,'256_f1_optima':maxerr<1e-10,'reject_unsorted':bool(executar(req(a,dict(a,events=[.6,.4]))).get('erro')),'reject_wrong_source':bool(executar(dict(e,origem='real')).get('erro')),'no_action':not r['action_executed'] and not r['homologado']}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('criticos-de-video',con,'0.1.0',str(P),estado='candidata');j=f.provar('criticos-de-video','0.1.0')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    proof=f.trabalhos[j].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('criticos-de-video',))[0]['versao_ativa'];f.b.con.close()
    native=C.rodar(str(P),[{'entrada':e,'parametros':{}}]);n=native.get('resultados',[{}])[0]
    rec={'checks':checks,'direct':all(checks.values()),'native':proof,'native_positive':bool(n.get('ok') and n.get('saida')==r),'active':active,'max_f1_error':maxerr,'duplicate':r,'scope':'four VID&A numeric metrics, corrected F1 and static equality only; no video generated, no autonomous action, threshold not calibrated'}
    (ROOT/'receipt-l2-17-cpu.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
