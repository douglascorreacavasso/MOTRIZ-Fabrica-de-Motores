from pathlib import Path
import sys,json,time,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'filtros-em-camadas'/'0.1.1';OLD=BASE/'L2-07-camadas'/'perfil'/'motores'/'filtros-em-camadas'/'0.1.0'
sys.path[:0]=[str(P),str(OLD),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')];sys.path.append(r'C:\Python314\Lib\site-packages')
import numpy as np
from motor import executar
from dilation_cpu import valid_background
import cv2
s=importlib.util.spec_from_file_location('baseline',OLD/'motor.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    y,x=np.indices((64,64));cases=[]
    for i in range(4):
        bg=np.stack([30+.2*x+.1*y,40+.1*x+.2*y,50+.1*x+.1*y],-1).round().astype(np.uint8)
        m=(x>=10+i*3)&(x<30+i*3)&(y>=12)&(y<34)
        a=bg.copy();a[m]=[230,100,70];sha=hashlib.sha256(a.tobytes()).hexdigest()
        r=executar({'imagem':a.tolist()});z=b.executar({'imagem':a.tolist()})
        cases.append({'i':i,'mask_same':r['mask']==z['mask'],'composite_same':r['composite']==z['composite'],'sample_count_same':r['amostras']==z['amostras'],'source_unchanged':sha==hashlib.sha256(a.tobytes()).hexdigest(),'dilation_exact':bool(np.array_equal(valid_background(m,5),cv2.dilate(m.astype(np.uint8),np.ones((11,11),np.uint8))==0))})
    blank=executar({'imagem':np.zeros((64,64,3),np.uint8).tolist()});bad=executar({'imagem':[[[0,0,0]]]})
    checks={k:all(x[k] for x in cases) for k in ('mask_same','composite_same','sample_count_same','source_unchanged','dilation_exact')};checks.update({'blank_abstains':blank['estado']=='abster','invalid_rejected':bool(bad.get('erro'))})
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('filtros-em-camadas',con,'0.1.1',str(P),estado='candidata');job=f.provar('filtros-em-camadas','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('filtros-em-camadas',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'gate_direct':all(checks.values()),'cases':cases,'native':pf,'active':active,'base_sha':hashlib.sha256((OLD/'background_v14.py').read_bytes()).hexdigest(),'scope':'actual OTA background polynomial preserved except independent exact binary dilation, reuse CPU Otsu, A/B four synthetic images, same masks/composites/sample count, no guard change, no hidden content inference or production activation'}
    (ROOT/'receipt-l2-07-011.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
if __name__=='__main__':main()
