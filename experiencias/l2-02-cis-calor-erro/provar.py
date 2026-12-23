from pathlib import Path
import sys,json,hashlib,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'mapa-de-calor-do-erro'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    a=np.zeros((19,23,3),np.int16);b=a.copy();b[4:9,7:13,0]=100;b[12:14,4:6,1]=15
    r=executar({'original':a.tolist(),'reconstruida':b.tolist()});m=np.asarray(r['mapa_erro']);truth=np.abs(a-b).max(2)
    check={'map_exact':bool(np.array_equal(m,truth)),'mae_matches':abs(r['mae_rgb_0_255']-np.abs(a-b).mean())<.00006,
       'regional_partition':sum(q['caixa_px'][2]*q['caixa_px'][3] for q in r['regioes'])==19*23,
       'regional_count':sum(q['pixels_desvio_maior_que_20'] for q in r['regioes'])==30,
       'identical_zero':executar({'original':a.tolist(),'reconstruida':a.tolist()})['mae_rgb_0_255']==0,
       'invalid_dimensions_rejected':bool(executar({'original':a.tolist(),'reconstruida':b[:3].tolist()}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    contract=C.ler(str(P));assert not C.validar(contract)
    f.registrar('mapa-de-calor-do-erro',contract,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':contract['exemplos'][0]['entrada'],'parametros':{}}]);q=(n.get('resultados') or [{}])[0];native_ok=bool(q.get('ok') and q['saida']['pixels_diferentes_pct']==100)
    pf=None
    if native_ok:
        j=f.provar('mapa-de-calor-do-erro','0.1.0')['trabalho']
        while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
        t=f.trabalhos[j];v=t.get('resultado') or {};pf={'approved':v.get('aprovado',False),'checks':v.get('provas',[]),'error':t.get('erro')}
    status=f.b.q('select versao_ativa from motores where slug=?',('mapa-de-calor-do-erro',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'CIS _medir actual local source, synthetic RGB arrays only, no screenshots/website capture','checks':check,'gate_direct':all(check.values()),'native_single_ok':native_ok,'native_proof':pf,'candidate_active':status,'gate_native':bool(native_ok and pf and pf['approved'] and status is None),'source_hashes':{k.name:hashlib.sha256(k.read_bytes()).hexdigest() for k in P.glob('*.py')}}
    (ROOT/'receipt-l2-02.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8')
    if not native_ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

