from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'fonemas-e-entonacao'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    t=np.arange(16000)/16000;results=[]
    for hz in (200,300):
        q=executar({'origem':'sintetica','signal':(.3*np.sin(2*np.pi*hz*t)).tolist(),'labels':[['tone-a',.1],['tone-b',.4]]})
        v=np.asarray(q['f0_hz']);nz=v[v>0];med=float(np.median(nz)) if len(nz) else 0
        results.append({'hz':hz,'median_f0':med,'frames':q['frames'],'cepstra':len(q['mfcc'][0]),'labels_aligned':q['aligned_supplied_labels'][10]=='tone-a','pass':abs(med-hz)/hz<.1 and np.isfinite(q['mfcc']).all() and len(q['mfcc'][0])==13 and q['aligned_supplied_labels'][10]=='tone-a'})
    z=executar({'origem':'sintetica','signal':[0]*16000});sil=not any(z['f0_hz']) and z['phoneme_recognition'] is None
    rejected=bool(executar({'signal':[0]*400}).get('erro'))
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('fonemas-e-entonacao',con,'0.1.0',str(P),estado='candidata')
    j=f.provar('fonemas-e-entonacao','0.1.0')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    t=f.trabalhos[j];pf=t.get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('fonemas-e-entonacao',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'HEM selected pure acoustic functions only, non-speech synthetic tones, no person/model/graph or persuasion, no recognizer','results':[{**x,'pass':bool(x['pass']),'labels_aligned':bool(x['labels_aligned'])} for x in results],'silence_no_f0':sil,'undeclared_source_rejected':rejected,'gate_direct':all(x['pass'] for x in results) and sil and rejected,'native_proof':pf,'gate_native':bool(pf.get('aprovado')),'active':active,'source_manifest':json.loads((ROOT/'source-manifest.json').read_text())}
    rec['gate_direct']=bool(rec['gate_direct']);(ROOT/'receipt-l2-10.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

