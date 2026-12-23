from pathlib import Path
import sys,json,hashlib,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-19-cerberus-fixture'))
from cerberus.core import strict_json
paths={'heureka':BASE/'L2-25-contador-tentativas'/'receipt-l2-25.json','ocr':BASE/'L2-24-leitor-datasheet'/'receipt-l2-24.json','ariadne':BASE/'L3-16-ariadne'/'receipt-l3-16.json'}
def main():
    t=time.perf_counter();raw={k:p.read_bytes() for k,p in paths.items()};v={k:strict_json(b) for k,b in raw.items()}
    h,o,a=v['heureka'],v['ocr'],v['ariadne']
    verified=h['audit']['status_cientifico']!='retrospectivo' and not o['facts'][0]['ocr_supplied'] and a['result']['verified']
    checks={'failed_attempts_preserved':sum(not x['candidate_pass'] for x in h['attempts'])==20,'ocr_declared':o['facts'][0]['ocr_supplied'],'references_unverified':not a['result']['verified'],'no_false_evidence':not verified,'rollback_input_hashes':all(p.read_bytes()==raw[k] for k,p in paths.items())}
    rec={'checks':checks,'pass_review':all(checks.values()),'scientific_claim_eligible':verified,'state':'abstain_unverified','receipt_sha':{k:hashlib.sha256(x).hexdigest() for k,x in raw.items()},'latency_ms':(time.perf_counter()-t)*1000,'scope':'review of prior synthetic scientific/metadata/URL receipts with strict JSON, not real research, causal proof, OCR or external verification'}
    (ROOT/'receipt-l4-04.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
