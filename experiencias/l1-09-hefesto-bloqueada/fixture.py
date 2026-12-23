"""L1-09 standalone ESFORCO N0 numerical fixture for a virtual rectangular plastic sample.
No real structural qualification, no HEFESTO execution, no hardware."""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
def run(F,h):
    return native('esforco',{'caixa_mm':[30,6,6],'casa_mm':h,'preso_em':'x-','forcas':[{'onde':'x+','newtons':[F,0,0]}]},
      {'rigidez_mpa':2300,'resistencia_mpa':45,'cola_entre_camadas':1,'poisson':0,'camadas_em':'z','folga_de_seguranca':2})
def main():
    rows=[]
    # Uniform axial test piece with nu=0. Analytical expected F*L/(A*E).
    for h,F in ((2,50),(2,100),(1,100),(1,200)):
        r=run(F,h);expected=F*30/(36*2300);stress=F/36
        er=abs(r['entorta_mm']-expected)/expected
        se=abs(r['esforco_max_mpa']-stress)/stress
        rows.append({'mesh_mm':h,'load_N':F,'actual_displacement_mm':r['entorta_mm'],'analytical_mm':expected,'displacement_rel_error':er,'stress_rel_error':se,'residual':r['erro_da_conta'],'cells':r['casas'],'pass':er<=.10 and se<=.10 and r['erro_da_conta']<1e-5})
    linear=[abs(rows[1]['actual_displacement_mm']-2*rows[0]['actual_displacement_mm'])<=.00003,
            abs(rows[3]['actual_displacement_mm']-2*rows[2]['actual_displacement_mm'])<=.00003]
    try:native('esforco',{'caixa_mm':[30,6,6],'preso_em':'x-','forcas':[]},{})
    except RuntimeError:bad=True
    else:bad=False
    rec={'scope':'standalone numerical ESFORCO N0, no HEFESTO source execution; virtual plastic sample only, not qualified engineering advice','cases':rows,'load_linearity':linear,'empty_force_rejected':bad,'gate':all(r['pass'] for r in rows) and all(linear) and bad}
    (ROOT/'receipt-l1-09-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()

