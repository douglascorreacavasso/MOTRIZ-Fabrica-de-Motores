from pathlib import Path
import sys,json,time,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'manequim-de-movimento'/'0.1.1'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    frames=[]
    for i in range(12):
        a=math.radians(15+3*i);q=[[28,28,4,4],[28+20*math.cos(a),28+20*math.sin(a),4,4]]
        frames.append({'t':i*.1,'caixas':q if i%2==0 else q[::-1]})
    e={'quadros':frames};r=executar(e);keys=r['clip']['keys']
    angular=max(abs(q['rotation'][2]-(15+3*i)) for i,q in enumerate(keys))
    missing=frames[:3]+[{'t':.3,'caixas':[[28,28,4,4]]}];bad=frames[:3]+[frames[2]]
    wrong=frames[:3]+[{'t':.3,'caixas':[[28,28,4,4],[47,35,4,4]]}]
    wrong[-1]['caixas'][1]=[44,34,4,4]
    checks={'twelve_keys':len(keys)==12,'angular_error':angular<1e-9,'occluded_abstention':executar({'quadros':missing})['estado']=='abster','duplicate_timestamp_rejected':bool(executar({'quadros':bad}).get('erro')),'length_abstain':executar({'quadros':wrong}).get('estado')=='abster','single_axis_only':all(q['rotation'][:2]==[0,0] for q in keys)}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('manequim-de-movimento',con,'0.1.1',str(P),estado='candidata');j=f.provar('manequim-de-movimento','0.1.1')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    proof=f.trabalhos[j].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('manequim-de-movimento',))[0]['versao_ativa'];f.b.con.close()
    native=C.rodar(str(P),[{'entrada':e,'parametros':{}}]);n=native.get('resultados',[{}])[0]
    nr=n.get('saida',{});positive=bool(n.get('ok') and nr==r)
    (ROOT/'clip-fixture-native.json').write_text(json.dumps(nr,indent=2))
    rec={'checks':checks,'direct':all(checks.values()),'native':proof,'native_positive':positive,'active':active,'max_angle_error_degrees':angular,'scope':'synthetic virtual single-axis marker linkage only; not human pose, camera or physical hardware'}
    (ROOT/'receipt-l2-08-011.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
