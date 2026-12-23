"""Generated shape fixture only, never sensor input."""
import numpy as np
from heat_cpu import executar as heat
from contour_cpu import executar as contour
from tracker_cpu import executar as track
def executar(e,p=None):
    if not isinstance(e,dict) or set(e)!={'sequence'} or not isinstance(e['sequence'],list) or not 1<=len(e['sequence'])<=12:return {'erro':'fixture sequence 1-12 only'}
    frames=[];areas=[];peaks=[];boxes=[]
    yy,xx=np.indices((32,32))
    for i,q in enumerate(e['sequence']):
        a=np.zeros((32,32,3),np.uint8)
        if q is not None:
            if not isinstance(q,list) or len(q)!=3 or any(type(u) is not int for u in q):return {'erro':'circle fixture integers'}
            x,y,r=q
            if not 3<=r<=6 or not r+1<=x<31-r or not r+1<=y<31-r:return {'erro':'circle within fixture'}
            a[(xx-x)**2+(yy-y)**2<=r*r]=230
        h=heat({'imagem':a});c=contour({'imagem':a})
        peaks.append(h.get('edge_peak'))
        if q is None:b=[];areas.append(0);boxes.append(None)
        elif c.get('estado')=='contorno_candidato':
            x1,y1,x2,y2=c['bbox'];b=[[x1,y1,x2-x1,y2-y1]];areas.append(c['area']);boxes.append(c['bbox'])
        else:return {'erro':'contorno indeterminado'}
        frames.append({'timestamp':i*.2,'caixas':b})
    t=track({'quadros':frames},{'gate_px':12,'max_gap':1})
    if t.get('erro'):return t
    ids=[[r['track_id'] for r in q['observacoes']] for q in t['quadros']]
    no_metric=all(r['center_xyz_m'] is None and r['speed_m_s'] is None for q in t['quadros'] for r in q['observacoes'])
    return {'ids':ids,'areas':areas,'boxes':boxes,'edge_peaks':peaks,'no_metric':no_metric,'camera_used':False,'sonar_state':'unsupported','homologado':False,'scope':'internally_generated_single_circle_geometric_fixture'}
