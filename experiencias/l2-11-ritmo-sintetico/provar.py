from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'ritmo-da-fala'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    sr=16000;t=np.arange(3*sr)/sr;x=np.zeros_like(t);expected=[(.1,.65),(1.,1.55),(1.9,2.45)]
    for a,b in expected:
        m=(t>=a)&(t<b);x[m]=.35*np.sin(2*np.pi*220*t[m])
    same=executar({'origem':'sintetica','signal':x.tolist(),'reference':x.tolist()})
    shifted=np.roll(x,int(.18*sr));other=executar({'origem':'sintetica','signal':shifted.tolist(),'reference':x.tolist()})
    cuts=same['bursts_s'];ok=len(cuts)==len(expected) and all(max(abs(a-c),abs(b-d))<.06 for (a,b),(c,d) in zip(cuts,expected))
    checks={'burst_timing':ok,'identical_fixed_time':same['comparison']['pcm_identico'] and same['comparison']['correlacao_ataques']>.99,
            'shift_detected':not other['comparison']['pcm_identico'] and other['comparison']['correlacao_ataques']<.5,
            'silence_abstain':executar({'origem':'sintetica','signal':[0]*400})['estado']=='abster',
            'undeclared_rejected':bool(executar({'signal':[0]*400}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('ritmo-da-fala',con,'0.1.0',str(P),estado='candidata')
    j=f.provar('ritmo-da-fala','0.1.0')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[j].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('ritmo-da-fala',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'HEM pure timing + ORFEU pure compare/describe from original source; non-speech synthetic tone pulses only; no speech analysis or persuasion','checks':checks,'expected_bursts':expected,'actual_bursts':cuts,'identical':same['comparison'],'shifted':other['comparison'],'gate_direct':all(checks.values()),'native_proof':pf,'gate_native':bool(pf.get('aprovado')),'active':active}
    (ROOT/'receipt-l2-11.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

