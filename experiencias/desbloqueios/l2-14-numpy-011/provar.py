from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'medidor-de-imagem'/'0.1.1';OLD=BASE/'L2-14-medidor-imagem'/'perfil'/'motores'/'medidor-de-imagem'/'0.1.0'
sys.path[:0]=[str(P),str(OLD),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np
from numpy_fallback import rgb_lab,sharpness
from cis_math import ciede2000
from cis_cor_texto import _lab
from nitidez3d import sharpness as baseline_sharp
# Resolve candidate motor explicitly because OLD is on path for baseline functions.
import importlib.util
s=importlib.util.spec_from_file_location('new_motor',P/'motor.py');new=importlib.util.module_from_spec(s);s.loader.exec_module(new)
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    # Frozen fixtures and tolerances before running: Lab max .5, deltaE max .6,
    # mean deltaE difference .15; sharpness absolute difference .02.
    rng=np.random.default_rng(62113);pairs=[]
    for i in range(8):
        a=rng.integers(0,256,size=(32,32,3),dtype=np.uint8);b=a.copy();b[8:16,8:16]=rng.integers(0,256,size=(8,8,3),dtype=np.uint8)
        l=(rgb_lab(a),rgb_lab(b));orig=(_lab(a[:,:,::-1]),_lab(b[:,:,::-1]))
        de=ciede2000(*l);ref=ciede2000(*orig)
        pairs.append({'seed_index':i,'max_lab_error':float(max(np.max(abs(l[0]-orig[0])),np.max(abs(l[1]-orig[1])))),'max_delta_e_error':float(np.max(abs(de-ref))),'mean_delta_e_error':abs(float(de.mean()-ref.mean())),'sharpness_error':abs(sharpness(a)-baseline_sharp(a))})
    a=np.zeros((16,16,3),np.uint8);same=new.executar({'original':a.tolist(),'reconstruida':a.tolist()})
    diff=a.copy();diff[4:8,4:8]=255;d=new.executar({'original':a.tolist(),'reconstruida':diff.tolist()})
    checks={'lab_compat':all(x['max_lab_error']<.5 for x in pairs),'de_max_compat':all(x['max_delta_e_error']<.6 for x in pairs),'de_mean_compat':all(x['mean_delta_e_error']<.15 for x in pairs),'sharpness_compat':all(x['sharpness_error']<.02 for x in pairs),'identical_zero':same['delta_e_media']==0 and same['mae']==0,'uniform_low_texture':same['sharpness_original'] is None,'known_pixels':sum(x['pixels_desvio_maior_que_20'] for x in d['regioes'])==16,'reference_de':abs(float(ciede2000(np.array([50,2.6772,-79.7751]),np.array([50,0,-82.7485])))-2.0425)<.0001}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('medidor-de-imagem',con,'0.1.1',str(P),estado='candidata')
    job=f.provar('medidor-de-imagem','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('medidor-de-imagem',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'gate_direct':all(checks.values()),'pairs':pairs,'native':pf,'active':active,'original_hashes':{n:hashlib.sha256((OLD/n).read_bytes()).hexdigest() for n in ('motor.py','cis_cor_texto.py','nitidez3d.py','comparar_capturas.py')},'scope':'NumPy alternative candidate, exact CIS pure functions preserved, A/B against OpenCV outside guard on eight frozen artificial RGB pairs, no path mutation inside native sandbox, no OCR or real image homologation'}
    (ROOT/'receipt-l2-14-011.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
