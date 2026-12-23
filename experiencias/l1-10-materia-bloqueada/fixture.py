"""L1-10 fixture CAMADA N0 parser, virtual path strings only, no printing."""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
def code(relative=True,shift=0,initial=.2,layers=2):
    l=['G21','G90','M83' if relative else 'M82'];e=0
    for k in range(layers):
        x=shift*k; z=initial+.2*k
        l.extend([f'G0 Z{z:.2f} F600',f'G0 X{x} Y0 F6000'])
        for px,py in ((x+10,0),(x+10,10),(x,10),(x,0)):
            e+=.5;l.append(f'G1 X{px} Y{py} E{.5 if relative else e:.3f} F1200')
    return '\n'.join(l)+'\n'
def run(c):
    return native('camada',{'gcode':c},{'filamento_mm':1.75,'tempo_min_camada_s':0})
def main():
    rel=run(code());ab=run(code(False));shifted=run(code(shift=25));high=run(code(initial=5,layers=1))
    v=math.pi*1.75**2/4*4
    cases=[{'case':'volume','actual':rel['volume_mm3'],'expected':v,'pass':abs(rel['volume_mm3']-v)<=.0051},
           {'case':'absolute_relative_equivalence','pass':all(rel[k]==ab[k] for k in ('volume_mm3','camadas','tempo_min','filamento_m','no_ar_mm'))},
           {'case':'stacked_layer_supported','pass':rel['camadas']==2 and rel['no_ar_mm']==0},
           {'case':'displaced_layer_warning','pass':bool(shifted['camadas_no_ar']) and shifted['no_ar_mm']>30},
           {'case':'first_layer_air_warning','pass':bool(high['camadas_no_ar']) or any('ar' in x for x in high['problemas'])}]
    try:run('G21\nG90\nG0 X10 Y10 F1200\n')
    except RuntimeError:invalid=True
    else:invalid=False
    cases.append({'case':'no_extrusion_invalid','pass':invalid})
    rec={'scope':'virtual G-code text parser CAMADA N0; not printing, not MATERIA; source original unavailable',
         'cases':cases,'outputs':{'relative':rel,'absolute':ab,'displaced':shifted,'high_first_layer':high},
         'gate':all(x['pass'] for x in cases),'notes':'first layer at 5mm should warn absent declared support/bed, unless homing/offset external information available; fixture assumes bed at z=0'}
    (ROOT/'receipt-l1-10-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps({k:v for k,v in rec.items() if k!='outputs'}))
if __name__=='__main__':main()

