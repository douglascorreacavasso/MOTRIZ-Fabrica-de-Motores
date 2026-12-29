"""CI proof for source or frozen executable, disposable fixture only."""
import json,pathlib,sqlite3,subprocess,sys,tempfile,contextlib
launcher=sys.argv[1]
cmd=[launcher] if launcher.lower().endswith('.exe') else [sys.executable,'-B',launcher]
report={}
with tempfile.TemporaryDirectory(prefix='motriz-fusao-ci-') as tmp:
 root=pathlib.Path(tmp);profile=root/'profile'
 def run(verb,p=profile,expected=0,extra=()):
  r=subprocess.run(cmd+[verb,'--profile',str(p)]+list(extra),capture_output=True,text=True,encoding='utf8',timeout=100)
  assert (r.returncode==0)==(expected==0),(verb,r.returncode,r.stdout[-1000:],r.stderr[-1000:])
  return json.loads(r.stdout.strip().splitlines()[-1]) if expected==0 else {'blocked':True}
 seed=run('qa-seed');report['seed']=seed
 def rows(p):
  with contextlib.closing(sqlite3.connect(p/'dados'/'motriz.db')) as c:
   return {t:c.execute('SELECT * FROM '+t).fetchall() for t in ('motores','versoes','provas','treinos','nos','arestas','programas','consumo','retorno','diario')}
 before=rows(profile)
 legacy=profile/'dados'/'legacy-catalog-index.sqlite'
 with contextlib.closing(sqlite3.connect(legacy)) as c,c:
  c.execute('CREATE TABLE contratos(slug TEXT,versao TEXT,contrato_sha256 TEXT,origens TEXT)')
  c.execute("INSERT INTO contratos VALUES('janus','0.1.0',?,'[\"lab-checkout\"]')",('a'*64,))
  c.execute("INSERT INTO contratos VALUES('unapproved-fixture','0.1.0',?,'[\"lab-checkout\"]')",('b'*64,))
 report['prepare']=run('prepare',extra=['--legacy-index',str(legacy)]);assert report['prepare']['new']==23 and report['prepare']['activated']==0
 after=rows(profile);assert all(x in after[t] for t in before for x in before[t])
 assert len(after['motores'])==20 and len(after['versoes'])==27 and sum(x[2]=='candidata' for x in after['versoes'])==23
 with contextlib.closing(sqlite3.connect(profile/'dados'/'fusao-catalogo.sqlite')) as c:assert c.execute('SELECT slug FROM legacy_metadata').fetchall()==[('janus',)]
 report['legacy_metadata_filtered']=True
 report['preserved_history']=True;report['replay']=run('prepare');assert report['replay']['new']==0
 report['smoke']=run('selftest');assert report['smoke']['native_executor'] and report['smoke']['http'] and report['smoke']['cain_status']
 if '--gui' in sys.argv:report['gui']=run('gui-selftest')
 report['rollback']=run('rollback');assert rows(profile)==before and not (profile/'motores'/'janus'/'0.1.1').exists()
 other=root/'conflict';run('qa-seed',other)
 with contextlib.closing(sqlite3.connect(other/'dados'/'motriz.db')) as c,c:c.execute("INSERT INTO versoes VALUES('proteu','0.1.1','ativa',NULL,'{}','{}','fixture collision',0)")
 original=rows(other);report['collision']=run('prepare',other,expected=1)
 assert rows(other)==original and not (other/'dados'/'fusao-rollback.sqlite').exists() and not list((other/'motores').iterdir())
 report['unmarked_path']=run('prepare',root/'not-a-profile',expected=1)
 print(json.dumps(report,ensure_ascii=False,indent=2))
 if len(sys.argv)>2 and sys.argv[2]!='--gui':pathlib.Path(sys.argv[2]).write_text(json.dumps(report,indent=2),encoding='utf8')
