"""Single-axis decorated virtual linkage from synthetic marker boxes only."""
import math
from rastreio3d import SpatialTracker
def executar(e,p=None):
    if not isinstance(e,dict) or not isinstance(e.get('quadros'),list) or not 2<=len(e['quadros'])<=120:return {'erro':'quadros sint�ticos esperados'}
    try:
        tracker=SpatialTracker(fixed_camera=False,max_gap=.5,gate_px=15);keys=[];expected=[];first=None;last=None
        for fr in e['quadros']:
            t=float(fr['t']);boxes=fr['caixas']
            if not isinstance(boxes,list) or len(boxes)!=2:return {'estado':'abster','reason':'marcador_ausente'}
            tracks=tracker.update({'source':'photo','mode':'relative','regions':[{'bbox_px':q} for q in boxes]},t)
            if first is None:
                first=t;ids=[x['track_id'] for x in tracks]
            by={x['track_id']:x['center_px'] for x in tracks}
            if any(i not in by for i in ids):return {'estado':'abster','reason':'associacao_perdida'}
            a,b=by[ids[0]],by[ids[1]];dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
            if abs(length-20)>.5:return {'estado':'abster','reason':'comprimento_inconsistente'}
            angle=math.degrees(math.atan2(dy,dx))
            keys.append({'bone':'base','t':t-first,'rotation':[0,0,angle]})
            expected.append([dx/20,dy/20,0]);last=t
        return {'estado':'candidate_clip','clip':{'schema':'anima.clip/1','name':'virtual_linkage','duration':last-first,'keys':keys},'expected_normalized':expected,'scope':'single_axis_virtual_markers_not_human_pose'}
    except (ValueError,TypeError,KeyError) as x:return {'erro':str(x)}

