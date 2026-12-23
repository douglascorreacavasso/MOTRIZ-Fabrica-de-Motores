from pathlib import Path
import sys,json,time,math,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'medidor-de-audio'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    t=np.arange(16000)/16000;a=.5*np.sin(2*np.pi*440*t)
    r=executar({'origem':'sintetica','signal':a.tolist()})
    b=executar({'origem':'sintetica','signal':(.5*a).tolist()})
    peak=abs(r['pico']-.5)<1e-6;rm=abs(r['rms']-.5/math.sqrt(2))<1e-6
    chroma=int(np.argmax(np.mean(np.asarray(r['chroma']),axis=0)))
    checks={'duration_exact':r['duracao_s']==1,'peak_exact':peak,'rms_exact':rm,'amplitude_scale':abs(b['rms']-r['rms']/2)<1e-6,'chroma_A':chroma==9,
     'silence_abstain':executar({'origem':'sintetica','signal':[0]*8000})['estado']=='abster','short_abstain':executar({'origem':'sintetica','signal':[0.2]*100})['estado']=='abster','nan_rejected':bool(executar({'origem':'sintetica','signal':[float('nan')]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('medidor-de-audio',con,'0.1.0',str(P),estado='candidata')
    j=f.provar('medidor-de-audio','0.1.0')['trabalho']
    while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[j].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('medidor-de-audio',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'ORFEU describe actual pure excerpt, synthetic sine only, no voice identity or files','checks':checks,'duration_s':r['duracao_s'],'peak':r['pico'],'rms':r['rms'],'chroma_index':chroma,'gate_direct':all(checks.values()),'native_proof':pf,'gate_native':bool(pf.get('aprovado')),'active':active,'source_sha256':hashlib.sha256((P/'orfeu_sinal.py').read_bytes()).hexdigest()}
    (ROOT/'receipt-l2-12.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(rec,ensure_ascii=True))
if __name__=='__main__':main()

