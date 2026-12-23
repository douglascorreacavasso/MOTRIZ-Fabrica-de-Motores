from pathlib import Path
import sys,json,ast,hashlib
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;MERC=BASE/'L1-14-mercurio-candidato';PESQ=BASE/'L2-24-leitor-datasheet'/'pesquisador-source.py'
sys.path[:0]=[str(MERC),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from adapter_mercurio import offer,assess,M
ns={'urlsplit':urlsplit,'urlunsplit':urlunsplit,'parse_qsl':parse_qsl,'urlencode':urlencode}
node=next(n for n in ast.parse(PESQ.read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name=='canonical_url')
exec(compile(ast.Module(body=[node],type_ignores=[]),'selected_pure','exec'),ns)
def compare(a,b,url0,url1):
    u=ns['canonical_url'](url0);v=ns['canonical_url'](url1)
    if u!=v:return {'state':'different_page_abstain','alert':False}
    r=assess(a,b,M)
    # Compare only declared noncommercial synthetic attributes, no remote access.
    fields=('title','model','variant','condition','unit')
    changed=[n for n in fields if getattr(a,n)!=getattr(b,n)]
    return {'state':'review' if changed else 'unchanged','alert':bool(changed),'changed':changed,'identity_decision':r['decision'],'fetched':False}
def main():
    a=offer(0,'Demo blue cube','A1');same=offer(1,'Demo blue cube','A1')
    diff=offer(2,'Demo blue cube','B1');variant=offer(3,'Demo red cube','A1',variant='red')
    url='https://example.invalid/demo';x=compare(a,same,url,url+'?utm_source=synthetic#x');y=compare(a,diff,url,url);z=compare(a,variant,url,url);other=compare(a,diff,url,url+'/other')
    try:compare(a,offer(9,'Demo cube','X1',demo=False),url,url)
    except ValueError:reject=True
    else:reject=False
    checks={'unchanged_no_alert':not x['alert'],'model_changed_alert':y['alert'] and y['changed']==['model'],'variant_alert':z['alert'] and 'variant' in z['changed'],'other_page_abstains':other['state']=='different_page_abstain','real_offer_rejected':reject,'no_fetch':all(not i['fetched'] for i in (x,y,z))}
    rec={'checks':checks,'pass_fixture':all(checks.values()),'same':x,'model':y,'variant':z,'other':other,'scope':'synthetic page snapshot comparison, MERCURIO partial advisory and Pesquisador pure canonical URL, no network, scraping, pricing, real monitoring or merges, gate partial','source_sha':hashlib.sha256(PESQ.read_bytes()).hexdigest()}
    (ROOT/'receipt-l2-26.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
