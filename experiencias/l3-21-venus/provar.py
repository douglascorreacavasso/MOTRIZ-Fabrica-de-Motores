from pathlib import Path
import sys,json,hashlib,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;CIS=BASE/'L2-02-cis-calor-erro'/'perfil'/'motores'/'mapa-de-calor-do-erro'/'0.1.0';VID=BASE/'L2-17-criticos-refazer'
sys.path[:0]=[str(CIS),str(BASE/'deps-numpy-audit'),str(BASE/'L2-25-contador-tentativas')]
from motor import executar
from auditoria_temporal import placar
import numpy as np
def main():
    x=np.zeros((32,32,3),np.uint8);y=x.copy();y[8:16,8:16]=100
    a=executar({'original':x.tolist(),'reconstruida':x.tolist()});b=executar({'original':x.tolist(),'reconstruida':y.tolist()})
    v=json.loads((VID/'receipt-l2-17.json').read_text(encoding='utf8'))
    def review(m,vid):return {'review':bool(np.count_nonzero(m['mapa_erro']) or vid['refazer']),'automatic_rebuild':False}
    good=review(a,v['same']);bad=review(b,v['different'])
    checks={'zero_no_review':not good['review'],'known_area':int(np.count_nonzero(b['mapa_erro']))==64,'changed_review':bad['review'],'no_rebuild':not good['automatic_rebuild'] and not bad['automatic_rebuild'],'critic_counterexample_preserved':v['native_score_duplicate']==1 and v['candidate_score_duplicate']<1}
    r=placar([int(not good['review']),int(bad['review'])],[int(not v['same']['refazer']),int(v['different']['refazer'])])
    rec={'checks':checks,'pass_fixture':all(checks.values()),'good':good,'bad':bad,'mrc_descriptive':r,'critic_receipt_sha':hashlib.sha256((VID/'receipt-l2-17.json').read_bytes()).hexdigest(),'scope':'actual CIS aligned artificial pixel diff, prior synthetic VID&A critic result, MRC descriptive comparison, no video generation/rebuild/user data, threshold not calibrated'}
    (ROOT/'receipt-l3-21.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
