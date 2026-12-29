"""Create a package with only the explicitly approved 23 public versions."""
import hashlib,json,pathlib,shutil,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
VERSIONS={'ariadne':('0.1.1',),'blackboard-operacional':('0.1.0',),'composicao-visual':('0.1.0',),'convergencia-competencias':('0.1.0',),'coreldraw-render-raster':('0.1.0','0.1.1'),'coreldraw-vetor-editavel':('0.1.0','0.1.1'),'critica-visual':('0.1.0',),'desenho-estruturado':('0.1.0',),'direcao-estilo-criativo':('0.1.0',),'diretor-visual':('0.1.0','0.2.0'),'folha':('0.1.1',),'harmonia-cromatica':('0.1.0',),'identidade-visual':('0.1.0',),'ilustracao-procedural':('0.1.0',),'interoperabilidade-visual':('0.1.0',),'janus':('0.1.1',),'luz-material-visual':('0.1.0',),'perspectiva-artistica':('0.1.0',),'proteu':('0.1.1',),'texturas-procedurais':('0.1.0',)}
PIN='0229ca8'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def canonical_digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def build(dest):
 dest=pathlib.Path(dest).resolve()
 if dest.exists():raise ValueError('new staging directory required')
 dest.mkdir(parents=True);rows=[]
 for s,vs in VERSIONS.items():
  for v in vs:
   rel=pathlib.Path('motores')/s/v; src=ROOT/rel; target=dest/rel;target.mkdir(parents=True)
   paths=sorted(x for x in src.rglob('*') if x.is_file() and '__pycache__' not in x.parts and not x.name.endswith('.pyc'))
   files={}
   for f in paths:
    if f.is_symlink() or not f.resolve().is_relative_to(src.resolve()):raise ValueError('foreign tree')
    p=target/f.relative_to(src);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,p)
    files[p.relative_to(dest).as_posix()]=digest(p)
   c=json.loads((target/'motor.json').read_text('utf8'));proof=json.loads((target/'prova_de_fabrica.json').read_text('utf8'))
   assert c['versao']==v and proof['aprovado'] is True and proof['estado_distribuicao']=='candidata'
   assert proof['contract_sha256']==digest(target/'motor.json') and proof['motor_sha256']==digest(target/'motor.py')
   rows.append({'slug':s,'version':v,'contract_digest':canonical_digest(c),'files':files,'proof_sha':digest(target/'prova_de_fabrica.json'),'activation':False})
 assert len(rows)==23
 (dest/'manifest.json').write_text(json.dumps({'source_pin':PIN,'versions':rows},indent=2),encoding='utf8')
 return {'versions':len(rows),'slugs':len(VERSIONS),'manifest_sha':digest(dest/'manifest.json')}
if __name__=='__main__':print(build(sys.argv[1]))
