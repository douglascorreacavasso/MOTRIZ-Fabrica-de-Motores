"""L1-06 independent IMPACTO fixture. Game-like square falling onto a floor.
Not CINÉTICA integration. Checks time alignment against analytic free fall.
"""
from pathlib import Path
import sys,json,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
def run(body,T,dt=.02):
    return native('impacto',{'corpos':body,'segundos':T},{'passo_s':dt,'quadros':100,'voltas':12,'gravidade':[0,-9.80665]})
def main():
    free=[]
    for dt in (.02,.01,.005):
        t=.2;y=2.0
        r=run([{'nome':'bloco','tamanho':[1,1],'lugar':[0,y]}],t,dt)
        prediction=y-.5*9.80665*t*t
        frame=r['quadros'][-1]
        frame_y=frame['corpos'][0][1];end_y=r['fim'][0]['lugar'][1]
        free.append({'dt':dt,'t_requested':t,'last_frame_t':frame['t'],'analytic_y':prediction,'frame_y':frame_y,'fim_y':end_y,
          'frame_abs_error':abs(frame_y-prediction),'fim_abs_error':abs(end_y-prediction),'fim_minus_frame':end_y-frame_y})
    floor=run([{'nome':'chao','tamanho':[20,1],'lugar':[0,-.5],'fixo':True},{'nome':'bloco','tamanho':[1,1],'lugar':[0,.6]}],1.0,.01)
    box=floor['fim'][1]; fixed=floor['fim'][0]
    contact={'box':box,'floor':fixed,'lowest_center':min(q['corpos'][1][1] for q in floor['quadros']),
             'all_rest':floor['tudo_parado'],'contacts':len(floor['batidas'])}
    valid=abs(box['lugar'][1]-.5)<.03 and contact['lowest_center']>=.47 and floor['tudo_parado'] and fixed['lugar']==[0.,-.5]
    # Exact final sample must match the record at t=T; at most rounding mismatch.
    aligned=all(q['last_frame_t']==.2 and abs(q['fim_minus_frame'])<=.00006 for q in free)
    convergence=all(free[i+1]['frame_abs_error']<free[i]['frame_abs_error'] for i in range(2))
    try:run([{'nome':'bad','tamanho':[0,0],'lugar':[0,0]}],.2)
    except RuntimeError:invalid=True
    else:invalid=False
    rec={'scope':'IMPACTO N0 fixture only; no CINETICA source, no MuJoCo/Drake/SOFA execution',
      'free_fall':free,'contact':contact,'contact_pass':valid,'frame_convergence':convergence,'exact_final_alignment':aligned,
      'invalid_shape_rejected':invalid,'gate':valid and convergence and aligned and invalid,
      'diagnosis':'simular loops round(T/dt)+1 and integrates after final recorded time; fim may correspond to T+dt, not declared T. No change to source.'}
    (ROOT/'receipt-l1-06-fixture.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

