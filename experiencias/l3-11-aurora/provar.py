from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;SRC=BASE/'L2-06-replica-angulos'/'receipt-l2-06.json'
sys.path.insert(0,str(BASE/'L2-25-contador-tentativas'))
from auditoria_temporal import placar
def main():
    r=json.loads(SRC.read_text(encoding='utf8'));a=r['iou_one_view'];b=r['iou_two_views']
    # Threshold fixed for illustrative known synthetic cuboid. One case cannot yield significance.
    score=placar([int(b>=.95)],[int(a>=.95)])
    checks={'known_fixture_improved':b>a,'occupancy_exact':r['occupied_count']==r['expected_count'],'mrc_single_case_gain':score['n']==1 and score['saldo']==1,'native_gate_not_passed':r['native_single_ok'] is False}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'source_receipt_sha':hashlib.sha256(SRC.read_bytes()).hexdigest(),'before_iou':a,'after_iou':b,'mrc_score':score,'scope':'OCROTA+SCAN3D prior known voxel fixture receipt and MRC pure single-case placar, no statistical inference, MIMESIS source partial COLMAP absent and meshing unverified, AURORA integration blocked'}
    (ROOT/'receipt-l3-11.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
