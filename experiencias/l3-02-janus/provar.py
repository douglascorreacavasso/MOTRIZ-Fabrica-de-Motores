from pathlib import Path
import sys,json,time,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'janus'/'0.1.1'
paths={'heat':BASE/'L2-01-calor-bordas'/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.0','error':BASE/'L2-02-cis-calor-erro'/'perfil'/'motores'/'mapa-de-calor-do-erro'/'0.1.0','contour':BASE/'L2-04-contorno'/'perfil'/'motores'/'contorno-de-objeto'/'0.1.0'}
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
sys.path.append(r'C:\Python314\Lib\site-packages');sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
import numpy as np
from motor import executar
from janus_base import executar as old
from motriz import contrato as C
from motriz.servico import Fabrica
def load(n):
    root=paths[n];sys.path.insert(0,str(root))
    try:
        s=importlib.util.spec_from_file_location('child_'+n,root/'motor.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.executar
    finally:sys.path.remove(str(root))
heat,error,contour=(load(x) for x in ('heat','error','contour'))
def compare(a,b):
    a=a.tolist();b=b.tolist()
    c=[contour({'imagem':x}) for x in (a,b)]
    hs=[heat({'imagem':x}) for x in (a,b)]
    q=error({'original':a,'reconstruida':b})
    if any('erro' in x for x in c+hs+[q]) or any(x.get('estado')!='contorno_candidato' for x in c):raise ValueError('child lacks result')
    d={'original':[{'id':'shape','caixa':c[0]['bbox']}],'copia':[{'id':'shape','caixa':c[1]['bbox']}]}
    base=old(d)
    ev={'changed_pixels':int(np.count_nonzero(q['mapa_erro'])),'edge_changed':int(np.count_nonzero(np.abs(np.array(hs[0]['edge'])-np.array(hs[1]['edge']))>.01)),'contour_count':2}
    d['visual_evidence']=ev
    return base,executar(d)
def main():
    a=np.zeros((64,64,3),np.uint8);a[16:40,16:40]=180
    shifted=np.zeros_like(a);shifted[21:45,16:40]=180
    tinted=a.copy();tinted[22:30,22:30]=220
    x,xx=compare(a,a);y,yy=compare(a,shifted);z,zz=compare(a,tinted)
    legacy={'original':[{'id':'a','caixa':[0,0,10,10]}],'copia':[{'id':'a','caixa':[0,0,10,10]}]}
    checks={'legacy_equal':executar(legacy)==old(legacy),'identity':x['igual'] and not xx['visual_review'],'shift_detected':not y['igual'] and yy['visual_review'],'interior_change_baseline_missed':z['igual'] and zz['visual_review'] and zz['visual_evidence']['changed_pixels']==64,'partial_never_approved':not zz['homologado'],'bad_visual_rejected':bool(executar(dict(legacy,visual_evidence={'changed_pixels':-1})).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('janus',con,'0.1.1',str(P),estado='candidata')
    job=f.provar('janus','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('janus',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'direct':all(checks.values()),'native':pf,'active':active,'same':xx,'shifted':yy,'interior_changed':zz,'base_hashes':{n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ('janus_base.py','p_caixa.py','p_txt.py')},'scope':'three L2 child modules directly executed on same synthetic pairs; wrapper native only, CV2/SciPy children remain not native; no promotion'}
    (ROOT/'receipt-l3-02.json').write_text(json.dumps(rec,indent=2,default=str),encoding='utf8');print(json.dumps(rec,default=str))
if __name__=='__main__':main()
