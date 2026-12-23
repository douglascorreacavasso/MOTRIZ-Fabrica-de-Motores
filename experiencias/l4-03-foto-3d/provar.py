from pathlib import Path
import json,hashlib,time,sys
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sources={'voxel':BASE/'L2-06-replica-angulos'/'receipt-l2-06.json','geom':BASE/'L2-05-geometria'/'receipt-l2-05.json','janus':BASE/'L3-02-janus-candidato'/'receipt-l3-02.json'}
def main():
    t=time.perf_counter();raw={k:p.read_bytes() for k,p in sources.items()};v={k:json.loads(x) for k,x in raw.items()}
    checks={'voxel_geometry_heldout_fixture':v['voxel']['iou_two_views']==1 and v['voxel']['occupied_count']==v['voxel']['expected_count'],'one_view_lower':v['voxel']['iou_one_view']<v['voxel']['iou_two_views'],'janus_not_homologated':not v['janus']['interior_changed']['homologado'],'child_hashes_preserved':all(p.read_bytes()==raw[k] for k,p in sources.items()),'negative_native_gate_preserved':not v['voxel']['native_single_ok']}
    rec={'checks':checks,'pass_review':all(checks.values()),'receipt_sha':{k:hashlib.sha256(x).hexdigest() for k,x in raw.items()},'latency_ms':(time.perf_counter()-t)*1000,'voxel_iou':v['voxel']['iou_two_views'],'state':'blocked_main','blockers':['MIMESIS complete source/COLMAP absent','no full mesh in L2-06','geometry track temporal unverified','JANUS wrapper not media homologation'],'scope':'review previous synthetic evidence only; no photo or reconstruction run, no full integration, no source modifications'}
    (ROOT/'receipt-l4-03.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
