from pathlib import Path
import sys,json,time,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'mapa-de-calor-e-bordas'/'0.1.1';OLD=BASE/'L2-01-calor-bordas'/'perfil'/'motores'/'mapa-de-calor-e-bordas'/'0.1.0'
sys.path[:0]=[str(P),str(OLD),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np
from motor import executar
s=importlib.util.spec_from_file_location('old_motor',OLD/'motor.py');old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    rng=np.random.default_rng(63120);cases=[]
    for i in range(4):
        a=np.zeros((64,64,3),np.uint8);a[10+i:35+i,20:42]=230 if i<3 else 170
        if i==3:a=rng.integers(0,256,(64,64,3),dtype=np.uint8)
        r=executar({'imagem':a.tolist()});b=old.executar({'imagem':a.tolist()})
        cases.append({'i':i,'edge_max_diff':float(np.max(abs(np.array(r['edge'])-np.array(b['edge'])))),'heat_max_diff':float(np.max(abs(np.array(r['heat'])-np.array(b['heat'])))),'peak_relative_diff':abs(r['edge_peak']-b['edge_peak'])/max(1,b['edge_peak'])})
    blank=executar({'imagem':np.zeros((16,16,3),np.uint8).tolist()})
    d=executar({'imagem':a.tolist(),'depth':np.ones((64,64)).tolist(),'roi_confirmado':True})
    checks={'edge_compat':all(x['edge_max_diff']<.025 for x in cases),'heat_compat':all(x['heat_max_diff']<.025 for x in cases),'peak_compat':all(x['peak_relative_diff']<.01 for x in cases),'blank_zero':blank['edge_peak']==0 and not any(any(row) for row in blank['heat']),'unsupported_explicit':d['depth_state']=='unsupported_depth_abstain' and d['orientation_state']=='unsupported_orientation_abstain'}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('mapa-de-calor-e-bordas',con,'0.1.1',str(P),estado='candidata');job=f.provar('mapa-de-calor-e-bordas','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('mapa-de-calor-e-bordas',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'gate_direct':all(checks.values()),'cases':cases,'native':pf,'active':active,'old_sha':hashlib.sha256((OLD/'motor.py').read_bytes()).hexdigest(),'scope':'NumPy Gaussian/Sobel CPU substitute, A/B four fixed RGB artificial matrices; depth/orientation explicitly abstain, no guard changes, no semantic or camera/screen claim'}
    (ROOT/'receipt-l2-01-011.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
