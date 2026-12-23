from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
def read(p):return json.loads(p.read_bytes().decode('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    cis=BASE/'L5-02-cis-versioned-edit'/'receipt-l5-02-cis-versioned.json'
    rip=BASE/'L6-03-rip-verified-clone'/'receipt-l6-03-demo-replay.json'
    fs=BASE/'FUSAO-Studio-R1'/'experimentos'/'fusao-studio-r1'
    paths={'CIS':cis,'RIP':rip,'FUSAO':fs/'receipt-fusion-r1.json','MOTRIZ_visual':fs/'receipt-fusion-motriz.json','PACTO_replay':BASE/'L6-07-discovery-exact-replay'/'receipt-pacto-replay-chain.json'}
    ca,ri,fu,mo,pa=[read(paths[k]) for k in paths]
    inherited={i:read(BASE/'L5-02-34-dependency-review'/f'l5-{i}-dependency-review.json') for i in ('02','03','04')}
    checks={'CIS_actual_source_edit':ca['gate'] and ca['legacy_lost_updates']==1 and ca['candidate_lost_updates']==0,'RIP_actual_source_clone':ri['gate'] and ri['rollback']['restored'] and ri['temporaries_removed'],'FUSAO_actual_semantic_merge':fu['gate'] and fu['checks']['rip_contract'] and fu['checks']['retry_feedback_improves'],'MOTRIZ_new_visual_raster':mo['gate'] and mo['candidate']['changed_pixels']==0 and mo['baseline']['changed_pixels']>0,'PACTO_producer_replayed':pa['gate'],'inherited_preserved':all(r['state']=='blocked_main' and not r['homologated'] for r in inherited.values())}
    out={'checks':checks,'review_pass':all(checks.values()),'direct_progress':{'L5-02':'actual CIS versioned source edit, stale conflict+merge+export+restore; FUSÃO semantic annotated layout and native visual measurement','L5-03':'actual RIP verified source clone, FUSÃO static proposal and bounded retry','L5-04':'actual RIP project contract and FUSÃO static visual synthesis only'},'remaining_inherited':{f'L5-{i}':{'blocked':r['blocked_or_rejected'],'limited':r['limited'],'whole_homologated':False} for i,r in inherited.items()},'L7-02_direct_component_gate':'partial_dependency_review','L7-02_whole_system_gate':'blocked_main_inherited','raw_receipt_sha256':{k:sha(v) for k,v in paths.items()},'commits':{'CIS':'6e0c104dcb1c707efd949ff42f5918777da4ddec','RIP':'904fd9beb650942b97985192655ba1ed650ec3cf','FUSAO':'6e911b3dc077d30d4d466806120fe9c3f2856139','PACTO_replay':'737b2c9b6c4517bed1251ddabf91e97f489dc7e5','PACTO_independent':'b86f2c48385dcc4993be582a9830fcb679f4d6e1'},'whole_system_homologated':False,'activated':False}
    (ROOT/'receipt-l5-02-04-fusion-overlay.json').write_bytes(json.dumps(out,indent=2).encode());print(json.dumps(out))
if __name__=='__main__':main()
