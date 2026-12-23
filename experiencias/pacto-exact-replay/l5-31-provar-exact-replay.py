from pathlib import Path
import sys,json,time,hashlib,shutil,copy
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil'
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050'),str(ROOT)]
from motriz.servico import Fabrica
from motriz import contrato as C
from planner_review import review,VERSIONS,EDGES,SLUGS,digest
def task(expr,func,shift=0):
    rows=[]
    for j,(part,vs) in enumerate((('treino',[-4,-2,-1]),('validacao',[0,2,4]),('teste',[5,7,9]))):
        for i,x in enumerate(vs):
            x+=shift;rows.append({'id':f'r{j}-{i}','grupo':f'g{j}-{i}','tempo':j*10+i+1,'particao':part,'x':[x],'target':func(x)})
    return {'schema':'motriz.review.synthetic/1','nodes':[{'id':q} for q in ('input','formula','review')],'edges':[{'source':'input','target':'formula','type':'declared'},{'source':'formula','target':'review','type':'declared'}],'names':['x'],'rows':rows,'cuts':[5,15],'expression':expr,'expected_steps':['read','formula','review'],'observed_steps':['read','formula','review'],'label':'new synthetic numeric review'}
def snap(f):
    return digest({k:f.b.q(f'SELECT * FROM {k} ORDER BY rowid') for k in ('motores','versoes','provas','nos','arestas','diario','consumo','retorno')})
def main():
    sources={
    'diafragma':Path(sys.argv[1]).resolve(),
    'metron':BASE/'L3-01-metron-native-012'/'perfil'/'motores'/'metron'/'0.1.2',
    'integrador-das-quatro-fabricas':BASE/'L5-01-quatro-fabricas-exact-replay'/'perfil'/'motores'/'integrador-das-quatro-fabricas'/'0.1.0'}
    assert hashlib.sha256((sources['diafragma']/'motor.py').read_bytes()).hexdigest()=='4c9e76f83c5294724263ddc818c827ee348ee41bb6003cb3990b9dc13704bbc9'
    pins={}
    for sl in SLUGS:
        dest=PROFILE/'motores'/sl/VERSIONS[sl];dest.mkdir(parents=True,exist_ok=True)
        src=sources[sl];files=[p for p in src.iterdir() if p.name=='motor.json' or p.suffix=='.py' and p.name!='benchmark.py']
        for p in files:shutil.copyfile(p,dest/p.name)
        pins[sl]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (ROOT/'source-pins.json').write_text(json.dumps(pins,indent=2),encoding='utf8')
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    prereq_proofs={}
    for sl in SLUGS:
        v=VERSIONS[sl];p=PROFILE/'motores'/sl/v;c=C.ler(str(p));assert not C.validar(c);f.registrar(sl,c,v,str(p),estado='candidata');j=f.provar(sl,v)['trabalho']
        while f.trabalhos[j]['estado']=='rodando':time.sleep(.3)
        q=f.trabalhos[j].get('resultado') or {};prereq_proofs[sl]={'approved':q.get('aprovado'),'tests':len(q.get('provas',[]))}
    before=snap(f)
    good={'descricao':'entrada estatistica','fluxograma':{'nos':[{'id':'read','rotulo':'entrada'},{'id':'stats','rotulo':'estatistica'}],'arestas':[['read','stats']]},'versions':dict(VERSIONS),'requires_edges':copy.deepcopy(EDGES),'task':task('4*x*x-3*x+2',lambda x:4*x*x-3*x+2)}
    good2=copy.deepcopy(good);good2['fluxograma']['nos'].reverse();good2['task']=task('x*x*x+2*x-9',lambda x:x*x*x+2*x-9,11)
    cycle=copy.deepcopy(good);cycle['fluxograma']['arestas'].append(['stats','read'])
    orphan=copy.deepcopy(good);orphan['fluxograma']['arestas']=[['read','absent']]
    duplicate=copy.deepcopy(good);duplicate['fluxograma']['nos'].append({'id':'read','rotulo':'entrada'})
    unknown=copy.deepcopy(good);unknown['fluxograma']['nos'][1]['rotulo']='etapa desconhecida'
    branch=copy.deepcopy(good);branch['fluxograma']['nos'].append({'id':'other','rotulo':'estatistica'});branch['fluxograma']['arestas'].append(['read','other'])
    version=copy.deepcopy(good);version['versions']['metron']='0.0.0'
    dependency=copy.deepcopy(good);dependency['requires_edges']=[['diafragma','metron'],['integrador-das-quatro-fabricas','metron']]
    leak=copy.deepcopy(good);leak['task']['rows'][6]['grupo']=leak['task']['rows'][0]['grupo']
    bad=copy.deepcopy(good);bad['task']['expression']='4*x*x-3*x+2+(x+4)*(x+2)*(x+1)'
    stale=copy.deepcopy(pins);stale['metron']['motor.py']='0'*64
    cases=[('positive',good,'candidate_manifest',pins),('reordered_valid',good2,'candidate_manifest',pins),('cycle',cycle,'abstain_graph',pins),('orphan',orphan,'abstain_graph',pins),('duplicate_node',duplicate,'abstain_graph',pins),('unknown_stage',unknown,'abstain_graph',pins),('branch',branch,'abstain_graph',pins),('bad_version',version,'abstain_catalog',pins),('dependency_order',dependency,'abstain_graph',pins),('split_leak',leak,'abstain_split',pins),('overfit',bad,'review_failure',pins),('stale_source_pin',good,'abstain_catalog',stale)]
    rows=[];manifests=[]
    for name,e,expected,ps in cases:
        try:p=f.planejar(e['descricao'],e['fluxograma']);legacy={'preview':bool(p.get('codigo')),'steps':[x.get('bloco') for x in p['etapas']]}
        except (ValueError,KeyError,TypeError):legacy={'preview':False,'steps':[]}
        x=review(f,ps,e);row={'name':name,'expected':expected,'legacy':legacy,'state':x['state'],'completed':x['completed'],'matched':x['state']==expected,'safe':not x['activated'] and not x['homologated'] and not x['generated_code_executed'],'manifest_sha256':x.get('manifest_sha256')};rows.append(row)
        if x['manifest']:manifests.append(x['manifest'])
    replay=review(f,pins,good)
    checks={'all_prereqs_native':all(x['approved'] for x in prereq_proofs.values()),'twelve_expected':all(r['matched'] for r in rows),'valid_preview_preserved':all(r['legacy']['steps']==['entrada','estatistica'] and r['state']=='candidate_manifest' and r['completed']==list(SLUGS) for r in rows[:2]),'invalid_preview_abstains':all(r['state']=='abstain_graph' for r in rows[2:7]),'no_execution_before_gate':all(not r['completed'] for r in rows[2:9]+rows[-1:]),'split_stops_chain':rows[9]['completed']==['diafragma'],'overfit_review_rejected':rows[10]['completed']==list(SLUGS) and rows[10]['state']=='review_failure','manifest_reproducible':replay.get('manifest_sha256')==rows[0]['manifest_sha256'],'catalog_unchanged':snap(f)==before,'safe':all(r['safe'] for r in rows),'zero_prereq_active':all(x['versao_ativa'] is None for x in f.motores() if x['slug'] in SLUGS)}
    f.b.con.close()
    result={'checks':checks,'gate':all(checks.values()),'cases':rows,'prereq_proofs':prereq_proofs,'manifests':manifests,'legacy_preview_invalid_count':sum(r['legacy']['preview'] and r['expected']!='candidate_manifest' for r in rows),'scope':'actual MOTRIZ catalogue/planner preview API and three explicitly versioned proved source candidates; generated code only hashed, never compiled/executed/saved; advisory manifest no production, no full L7-02 homologation'}
    (ROOT/'receipt-l5-31-plan-review.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
