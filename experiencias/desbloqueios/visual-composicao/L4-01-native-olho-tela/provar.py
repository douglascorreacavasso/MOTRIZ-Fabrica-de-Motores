from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'olho-de-tela'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
import numpy as np
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    t=time.perf_counter();y,x=np.indices((64,64));a=np.stack([30+.2*x+.2*y,40+.1*x+.2*y,50+.2*x+.1*y],-1).round().astype(np.uint8);a[15:39,19:43]=[230,100,70]
    sha=hashlib.sha256(a.tobytes()).hexdigest();r=executar({'imagem':a.tolist()});z=executar({'imagem':a.tolist()});blank=executar({'imagem':np.zeros_like(a).tolist()})
    checks={'four_children':r['children']==['heat','contour','layers','measure'],'known_area_and_bbox':r['area']==576 and r['bbox']==[19,15,43,39] and r['layer_mask_area']==576,'foreground_preserved':r['foreground_preserved'],'deterministic':r==z,'input_unchanged':hashlib.sha256(a.tobytes()).hexdigest()==sha,'no_capture_or_homologation':not r['screen_capture'] and not r['homologado'],'blank_abstain':blank['estado']=='abster','budget_5s':(time.perf_counter()-t)<5}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('olho-de-tela',con,'0.1.0',str(P),estado='candidata');job=f.provar('olho-de-tela','0.1.0')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('olho-de-tela',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'gate_direct':all(checks.values()),'native':pf,'active':active,'direct_result':r,'children_hashes':{n.name:hashlib.sha256(n.read_bytes()).hexdigest() for n in P.glob('*.py') if n.name!='motor.py'},'scope':'actual composition four new guarded CPU implementations in same native candidate and same image array; not screen capture or production integration, no promotion'}
    (ROOT/'receipt-l4-01-native.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
