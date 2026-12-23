from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motriz import contrato as C
import numpy as np
cases=[]
for name,slug in [('L2-14-image-numpy-011','medidor-de-imagem'),('L2-07-layers-numpy-011','filtros-em-camadas')]:
    P=BASE/name/'perfil'/'motores'/slug/'0.1.1';y,x=np.indices((32,32));a=np.stack([30+.2*x+.1*y,40+.1*x+.2*y,50+.1*x+.1*y],-1).round().astype(np.uint8);b=a.copy();b[12:20,12:20]=[230,100,70]
    e={'original':a.tolist(),'reconstruida':b.tolist()} if slug=='medidor-de-imagem' else {'imagem':b.tolist()}
    c=C.ler(str(P));r=C.rodar(str(P),[{'entrada':e,'parametros':C.parametros_padrao(c)}]);out=r['resultados'][0];z=out.get('saida',{})
    good=bool(out.get('ok') and (sum(q['pixels_desvio_maior_que_20'] for q in z.get('regioes',[]))==64 and z.get('delta_e_media',0)>0 if slug=='medidor-de-imagem' else z.get('estado')=='candidate_layers' and sum(sum(row) for row in z.get('mask',[]))==64 and z.get('amostras',0)>40))
    cases.append({'slug':slug,'native_positive':good,'summary':{'changed_px':64,'delta_e':z.get('delta_e_media'),'state':z.get('estado'),'samples':z.get('amostras')}})
rec={'cases':cases,'all_positive':all(x['native_positive'] for x in cases),'scope':'positive non-uniform synthetic examples via native executor C.rodar, separate from stress examples; no security changes or promotion'}
(ROOT/'receipt-native-positive-l214-l207.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec))
