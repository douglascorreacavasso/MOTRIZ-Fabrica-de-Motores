"""L2-03 virtual geometric object association from provided boxes only."""
from rastreio3d import SpatialTracker
def executar(e,p=None):
    p=p or {}
    if not isinstance(e,dict) or not isinstance(e.get('quadros'),list) or not 1<=len(e['quadros'])<=200:return {'erro':'Quadros de caixas esperados'}
    try:
        tr=SpatialTracker(fixed_camera=False,max_gap=float(p.get('max_gap',1)),gate_px=float(p.get('gate_px',80)))
        out=[]
        for f in e['quadros']:
            if not isinstance(f,dict) or not isinstance(f.get('caixas'),list) or len(f['caixas'])>100:return {'erro':'Caixas inválidas'}
            # Existing OTA schema requires photo/camera token; here it's a schema label only,
            # no images/camera are used. No semantic identity or metric velocity.
            rows=tr.update({'source':'photo','mode':'relative','regions':[{'bbox_px':box} for box in f['caixas']]},f['timestamp'])
            out.append({'timestamp':f['timestamp'],'observacoes':rows})
        return {'quadros':out,'scope':'associacao_geometrica_nao_identidade'}
    except (ValueError,TypeError,KeyError) as ex:return {'erro':str(ex)}

