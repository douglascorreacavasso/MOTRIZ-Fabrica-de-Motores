"""Idempotent native graph seed, for the MOTRIZ source/API and public RoboDK R1 packages.
No network, no hardware, no historical user DB export. Existing rows are never replaced."""
from pathlib import Path
import argparse, json, hashlib, sqlite3
from motriz.banco import Banco
def plan(seed):
    if seed.get("schema")!="motriz-experiencia-seed/1" or seed.get("trained") is not False or seed.get("activated") is not False: raise ValueError("invalid schema")
    if len(seed["motors"])!=6: raise ValueError("expected six public candidates")
    sid=seed["id"]; exp=("experiencia_publica",sid)
    recipe=("receita_publica",sid+":composicao-cain-r24")
    nodes={exp:{"source":seed["source"],"origin":seed["origin"],"training":False},
           recipe:{"source":seed["source"],"result":seed["cain"],"training":False}}
    edges=[(exp,recipe,"avaliou_composicao")]
    for m in seed["motors"]:
        name=m["slug"]+"@"+m["version"]; mo=("candidato_publico",name)
        ev=("evidencia_publica",sid+":"+name)
        nodes[mo]={"slug":m["slug"],"version":m["version"],"active":False,"source":seed["source"]}
        nodes[ev]={"source":seed["source"],"factory_gates":m["gate_count"],"examples":m["examples"],"stress":m["stress"],"independent_cases":m["independent_cases"]}
        edges.extend([(exp,mo,"produziu_candidato"),(mo,ev,"possui_evidencia"),(recipe,mo,"composicao_candidata")])
    return nodes,edges
def apply(db,seed):
    b=Banco(str(db));nodes,edges=plan(seed);ids={};addn=0;adde=0
    try:
        for m in seed["motors"]:
            if not b.q("SELECT 1 FROM versoes WHERE slug=? AND versao=?",(m["slug"],m["version"])):raise ValueError("public contract must be registered before seed: "+m["slug"])
        # preflight all collisions before writing
        for k,data in nodes.items():
            r=b.q("SELECT id,dados FROM nos WHERE tipo=? AND nome=?",k)
            if len(r)>1 or (r and json.loads(r[0]["dados"] or "{}")!=data):raise ValueError("existing node conflict: "+str(k))
            if r:ids[k]=r[0]["id"]
        for k,data in nodes.items():
            if k not in ids:
                ids[k]=b.no(*k,data);addn+=1
        for a,z,kind in edges:
            r=b.q("SELECT 1 FROM arestas WHERE origem=? AND destino=? AND tipo=?",(ids[a],ids[z],kind))
            if not r:b.liga(ids[a],ids[z],kind,1);adde+=1
        return {"nodes_added":addn,"edges_added":adde,"nodes_expected":len(nodes),"edges_expected":len(edges),"trained":False,"activated":False}
    finally:b.con.close()
def install_bundle(root, bundle, seed):
    """Register only verified public packages, without activation or replacing existing files."""
    from motriz.servico import Fabrica
    from motriz import contrato as C
    import shutil
    root=Path(root).resolve(); bundle=Path(bundle).resolve()
    expected={m['slug']:'0.1.0' for m in seed['motors']}
    permitted={f"motores/{s}/0.1.0/{n}" for s in expected for n in ("motor.py","motor.json","prova_de_fabrica.json")}
    hashes={x['path']:x['git_blob'] for x in seed['packages']}
    if set(hashes)!=permitted:raise ValueError("bundle manifest mismatch")
    def blob(f):
        b=f.read_bytes();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    for path,digest in hashes.items():
        f=bundle/path
        if not f.is_file() or f.resolve()!=f or blob(f)!=digest:raise ValueError("public blob mismatch: "+path)
    f=Fabrica.__new__(Fabrica);f.raiz=str(root);f.dir_motores=str(root/'motores');f.dir_locais=str(root/'motores_locais');f.dir_dados=str(root/'dados');f.cfg={};f.b=Banco(str(root/'dados/motriz.db'));f.trabalhos={}
    new=[];already=[];preseeded=set()
    try:
        for s,v in expected.items():
            folder=root/'motores'/s/v
            rows=f.b.q("SELECT versao,estado FROM versoes WHERE slug=?",(s,))
            if rows:
                if not any(x['versao']==v for x in rows):raise ValueError("existing slug version conflict: "+s)
                if any(not (folder/n).is_file() or blob(folder/n)!=hashes[f"motores/{s}/{v}/{n}"] for n in ("motor.py","motor.json")):raise ValueError("existing bytes conflict: "+s)
                already.append(s);continue
            if folder.exists():
                if not folder.is_dir() or folder.resolve()!=folder or {x.name for x in folder.iterdir()}!={"motor.py","motor.json","prova_de_fabrica.json"} or any(blob(folder/n)!=hashes[f"motores/{s}/{v}/{n}"] for n in ("motor.py","motor.json","prova_de_fabrica.json")):raise ValueError("unregistered folder conflict: "+s)
                preseeded.add(s)
            contract=C.ler(str(bundle/'motores'/s/v))
            if C.validar(contract):raise ValueError("invalid contract: "+s)
            pr=json.loads((bundle/'motores'/s/v/'prova_de_fabrica.json').read_text(encoding="utf8"))
            if pr.get("aprovado") is not True or len(pr.get("provas",[]))!=6 or not all(x.get("ok") is True for x in pr['provas']):raise ValueError("public receipt not approved: "+s)
            new.append(s)
        # No existing version writes; use native opt-in candidate import.
        for s in new:
            v=expected[s];folder=root/'motores'/s/v
            if s not in preseeded:shutil.copytree(bundle/'motores'/s/v,folder)
            proof=folder/'prova_de_fabrica.json';original=proof.read_bytes()
            (folder/'prova_de_fabrica_origem_git.json').write_bytes(original)
            pr=json.loads(original);pr['estado_distribuicao']='candidata';pr['importacao_prova']={'origem':'public receipt, not locally replayed','git_blob':hashes[f"motores/{s}/{v}/prova_de_fabrica.json"]}
            proof.write_text(json.dumps(pr,ensure_ascii=False,indent=2),encoding="utf8")
        f.cfg={'motores_embarcados_autorizados':[{'slug':s,'versao':expected[s]} for s in new]}
        result=f.registrar_embarcados()
        if set(result)!=set(new):raise RuntimeError("native registration incomplete: "+str(result))
        return {'registered':len(new),'already_present':len(already),'activated':0}
    finally:f.b.con.close()


# Trusted, versioned seed bundled by instalador.json. No download/network, no automatic activation.
TRUSTED_SEED_BLOB = "4b6f92f1803517657f8571f8a8c94740a0f69c5d"
def bootstrap(fabrica):
    cfg=fabrica.cfg.get("experiencias_publicas_auto",True)
    if cfg is not True:return {"state":"disabled"}
    root=Path(fabrica.raiz).resolve()
    base=root/"experiencias"/"robodk-r1"
    seed_path=base/"seed.json";bundle=base/"bundle"
    if not seed_path.is_file() or not bundle.is_dir():return {"state":"not-bundled"}
    if seed_path.resolve()!=seed_path or bundle.resolve()!=bundle:return {"state":"held","reason":"redirected packaged seed"}
    raw=seed_path.read_bytes()
    digest=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if digest!=TRUSTED_SEED_BLOB:return {"state":"held","reason":"seed hash mismatch"}
    try:
        seed=json.loads(raw)
        result=install_bundle(root,bundle,seed)
        graph=apply(root/"dados"/"motriz.db",seed)
        return {"state":"ready","catalog":result,"graph":graph}
    except (OSError,ValueError,RuntimeError,sqlite3.Error) as exc:
        # Never hide packaging conflict or block the user's existing catalog.
        return {"state":"held","reason":type(exc).__name__+": "+str(exc)}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,required=True);p.add_argument("--seed",type=Path,required=True);p.add_argument("--bundle",type=Path);args=p.parse_args()
    if not args.db.is_file():p.error("existing native catalog database required")
    seed=json.loads(args.seed.read_text(encoding="utf-8-sig"))
    catalog=install_bundle(args.db.parent.parent,args.bundle,seed) if args.bundle else None
    print(json.dumps({"catalog":catalog,"graph":apply(args.db,seed)},ensure_ascii=True))
