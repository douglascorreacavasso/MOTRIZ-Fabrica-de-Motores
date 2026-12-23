from pathlib import Path
import csv,json,hashlib,collections
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
rows=list(csv.DictReader((BASE/'receitas-L1-L7.csv').open(encoding='utf-8-sig',newline='')))
L1blocked={2,3,6,7,9,10,11,18};L1reject={1,8,15};L2native={2,10,11,12,13,22};L2blocked={9,16,21};L3native={1,2,5}
L4specific={1,2,5,9,10,16,17,18,19,22,26,27,30,31,32,33,34,35,36,37,38}
L5specific={1,2,3,4,6,7,10,11,12,13,14,15,17,20,26,31,32,33,34}
def one_prefix(rid):
 d=sorted(BASE.glob(rid+'-*'))
 return d[0] if len(d)==1 else None
def receipt(rid):
 n=int(rid[-2:]);level=int(rid[1]);s=rid.lower()
 if level in (1,2,3):
    d=one_prefix(rid)
    if not d:return []
    p=d/f'receipt-{s}.json'
    if level==1 and n==1:p=d/'receipt-l1-01-v2.json'
    if level==1 and n==12:p=d/'receipt-l1-12-node.json'
    if level==1 and not p.is_file():p=d/f'receipt-{s}-fixture.json'
    if level==2 and n==8:return [d/'receipt-l2-08-independent.json',d/'receipt-l2-08-node.json',d/'receipt-l2-08-python.json']
    if level==2 and n==9:p=d/'receipt-l2-09-fixture.json'
    if level==2 and n==15:return [p,d/'receipt-union.json',d/'receipt-regression-union.json']
    return [p] if p.is_file() else []
 if level==4:
    if n<=6:return [one_prefix(rid)/f'receipt-{s}.json']
    if n<=31:
      gate=BASE/'L4-07-31-dependency-review'/f'{s}-dependency-review.json'
      group='L4-09-10-specific' if n in (9,10) else 'L4-16-19-specific' if n in (16,17,18,19) else 'L4-22-31-specific' if n in (22,26,27,30,31) else None
      return [gate]+([BASE/group/f'receipt-{s}-specific.json'] if group else [])
    return [BASE/('L4-32-35-fabricas' if n<=35 else 'L4-36-38-specific')/f'receipt-{s}.json']
 if level==5:
    if n==1:return [BASE/'L5-01-4fabricas'/'receipt-l5-01.json']
    gate=BASE/'L5-02-34-dependency-review'/f'{s}-dependency-review.json'
    group='L5-02-15-specific' if n in L5specific and n<=15 else 'L5-17-34-specific' if n in L5specific else None
    return [gate]+([BASE/group/f'receipt-{s}-specific.json'] if group else [])
 if level==6:return [BASE/'L6-dependency-review'/f'{s}-dependency-review.json',BASE/'L6-specific'/f'receipt-{s}-specific.json']
 if level==7:return [BASE/'L7-megazords-review'/f'receipt-{s}.json']
def primary(level,n):
 if level==1:return 'bloqueada_fonte' if n in L1blocked else 'rejeitada' if n in L1reject else 'prova_direta_parcial'
 if level==2:return 'native_gate_escopo_limitado' if n in L2native else 'bloqueada_fonte_ou_dependencia' if n in L2blocked else 'prova_direta_parcial'
 if level==3:return 'native_gate_wrapper_limitado' if n in L3native else 'prova_direta_parcial'
 if level==4:return 'prova_direta_parcial' if n in L4specific else 'bloqueada_dependencia_ou_integracao'
 if level==5:return 'prova_direta_parcial' if n in L5specific else 'bloqueada_dependencia_ou_integracao'
 if level==6:return 'prova_direta_parcial'
 return 'bloqueada_dependencia_ou_integracao' if n==1 else 'prova_direta_parcial'
def blockers(level,n,raw):
 if level==1:
    if n in L1blocked:return 'fonte_principal_indisponivel_ou_incompleta'
    if n in L1reject:return 'candidato_rejeitado_preservado'
 if level==2 and n in L2blocked:return 'funcao_principal_bloqueada_fixture_nao_substitui'
 if level in (4,5,6,7):
    for r in raw:
        v=r.get('gate',r)
        if isinstance(v,dict) and v.get('state')=='blocked_main':return 'bloqueio_principal_herdado'
    if level==4 and n in (3,4,6,28):return 'capacidade_principal_indisponivel'
 return 'escopo_parcial_sem_homologacao_produtiva'
def main():
 out=[]
 for rr in rows:
    rid=rr['id'];level=int(rr['camada']);n=int(rid[-2:])
    paths=receipt(rid);assert paths and all(p.is_file() for p in paths),(rid,paths)
    raw=[json.loads(p.read_bytes()) for p in paths];sha=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    out.append({'id':rid,'nivel':level,'resultado':rr['resultado'],'classificacao':primary(level,n),'gate_principal':blockers(level,n,raw),'recibos_sha256':sha,'recibos_nomes':[p.name for p in paths],'homologado_produtivo':False,'promovido':False})
 assert len(out)==154 and len({x['id'] for x in out})==154
 counts=dict(collections.Counter(x['classificacao'] for x in out));levels={str(i):dict(collections.Counter(x['classificacao'] for x in out if x['nivel']==i)) for i in range(1,8)}
 summary={'receitas_examinadas':len(out),'classificacao_counts':counts,'por_nivel':levels,'homologacoes_produtivas':0,'promocoes':0,'records':out,'scope':'classification of strongest verified evidence in each recipe. Some direct fixtures use earlier receipts and pure component code; does not imply target integration. Each source/child blocker retained in individual receipts.'}
 (ROOT/'matriz-final-154.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
 with (ROOT/'matriz-final-154.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
 print(json.dumps({k:v for k,v in summary.items() if k!='records'},ensure_ascii=True))
if __name__=='__main__':main()

