from pathlib import Path
import json,hashlib,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
P={'garimpo':'L3-24-garimpo/receipt-l3-24.json','identity':'L2-23-identidade-produto/receipt-l2-23.json','snapshot':'L2-26-vigia-pagina/receipt-l2-26.json','calendar':'L3-13-kairos/receipt-l3-13.json'}
def main():
    start=time.perf_counter();raw={k:(BASE/n).read_bytes() for k,n in P.items()};v={k:json.loads(b) for k,b in raw.items()}
    checks={'declared_urls_dedup':v['garimpo']['unique_labels']==1,'identity_review_only':not v['identity']['same']['automatic_merge'],'conflict_blocks':v['identity']['metadata_conflict']['decision']=='abstain','snapshot_not_fetched':not v['snapshot']['model']['fetched'],'calendar_only':v['calendar']['j2000']==2451545,'unchanged_receipts':all((BASE/n).read_bytes()==raw[k] for k,n in P.items())}
    rec={'checks':checks,'pass_review':all(checks.values()),'state':'blocked_real_research','receipt_sha':{k:hashlib.sha256(b).hexdigest() for k,b in raw.items()},'latency_ms':(time.perf_counter()-start)*1000,'scope':'prior artificial URL labels, identity veto, simulated snapshot and calendar receipts only; no downloads, market search, public or personal data, price advice, targeting or merge'}
    (ROOT/'receipt-l4-06.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
