"""Bounded native contract review processor candidate.
Grant receives exactly one candidate; proof runner is a trusted, independently pinned
native sandbox operation, not an arbitrary callable or request-provided source.
No code mutation, registration, activation, publication, or campaign authorization.
"""
import hashlib,json,os,re,time
from pathlib import Path
from .fila_experiencias import digest,hashok
SCHEMA="motriz-contract-review-grant/1"
SLUG=re.compile(r"[a-z0-9_-]{1,80}\Z");VER=re.compile(r"\d+\.\d+\.\d+\Z")
def sha(b):return hashlib.sha256(b).hexdigest()
def git_blob(b):return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def safe_file(path,root,limit=256000):
 p=Path(path)
 if not p.is_file() or p.resolve(strict=True)!=p or root not in p.parents or p.is_symlink() or getattr(p.lstat(),'st_file_attributes',0)&0x400 or not 0<p.stat().st_size<=limit:
  raise ValueError("arquivo de candidatura fora do cache")
 return p.read_bytes()
def review_one(fila,evidence,grant,bundle_root,folder,suite,*,verify_rights,verify_catalog_clear,verify_runner,run_native_fixture,now=None):
 now=time.time() if now is None else now
 if not isinstance(evidence,dict) or not isinstance(grant,dict) or not isinstance(suite,dict):raise ValueError("contrato de revisão")
 sid=evidence.get("identity");slug=evidence.get("slug");ver=evidence.get("version")
 allowed={"schema","approved","candidate_id","native_receipt_sha256","source_sha256","contract_sha256","suite_sha256","runner_sha256","expires","review_only","activation","publication"}
 if set(grant)!=allowed or grant.get("schema")!=SCHEMA or grant.get("approved") is not True or grant.get("candidate_id")!=sid or not hashok(sid) or not isinstance(slug,str) or not SLUG.fullmatch(slug) or not isinstance(ver,str) or not VER.fullmatch(ver):
  raise ValueError("grant individual obrigatório")
 if grant.get("review_only") is not True or grant.get("activation") is not False or grant.get("publication") is not False or type(grant.get("expires")) not in (int,float) or not now<grant["expires"]<=now+3600:
  raise ValueError("grant vencido ou escopo inválido")
 if not all(hashok(grant.get(k)) for k in ("native_receipt_sha256","source_sha256","contract_sha256","suite_sha256","runner_sha256")):raise ValueError("hashes do grant")
 if digest(evidence)!=grant["native_receipt_sha256"]:raise ValueError("recibo do contrato")
 with fila.lock:
  d=fila._read();rows=fila._replay(d);row=rows.get(sid)
  if not row or row["state"] not in ("descoberto","selecionado") or row["metadata"].get("kind")!="contract" or row["metadata"].get("receipt_sha256")!=grant["native_receipt_sha256"]:raise ValueError("candidato indisponível ou já revisado")
  head=d["events"][-1]["event_sha256"] if d["events"] else "0"*64
 if not callable(verify_rights) or verify_rights(evidence) is not True:raise ValueError("proveniência/direitos")
 if not callable(verify_catalog_clear) or verify_catalog_clear(slug,ver) is not True:raise ValueError("colisão de catálogo/pasta ou dependência")
 if not callable(verify_runner) or verify_runner(grant["runner_sha256"]) is not True:raise ValueError("executor nativo não comprovado")
 root=Path(bundle_root);f=Path(folder)
 if root.resolve(strict=True)!=root or f.resolve(strict=True)!=f or root not in f.parents or any(x.is_symlink() or getattr(x.lstat(),'st_file_attributes',0)&0x400 for x in (root,f)):raise ValueError("cache inválido")
 c=safe_file(f/"motor.json",root);m=safe_file(f/"motor.py",root)
 if sha(c)!=grant["contract_sha256"] or sha(m)!=grant["source_sha256"]:raise ValueError("hash do candidato alterado")
 # Both older Git receipts and new exact source-hash receipts are supported.
 if evidence.get("contract_sha256") is not None and evidence["contract_sha256"]!=sha(c):raise ValueError("contrato/prova divergente")
 if evidence.get("source_sha256") is not None and evidence["source_sha256"]!=sha(m):raise ValueError("fonte/prova divergente")
 if evidence.get("contract_sha256") is None and evidence.get("contract_git_blob")!=git_blob(c):raise ValueError("blob contrato divergente")
 if evidence.get("source_sha256") is None and evidence.get("source_git_blob")!=git_blob(m):raise ValueError("blob fonte divergente")
 aux=evidence.get("auxiliary_source_sha256",{})
 if not isinstance(aux,dict) or len(aux)>16:raise ValueError("auxiliares inválidos")
 expected={"motor.json","motor.py"}|set(aux)
 if {x.name for x in f.iterdir()}!=expected:raise ValueError("arquivo não autorizado no cache")
 for name,h in aux.items():
  if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9_-]+\.py",name) or not hashok(h) or sha(safe_file(f/name,root))!=h:raise ValueError("auxiliar divergente")
 contract=json.loads(c.decode('utf8'))
 if contract.get("versao")!=ver or not isinstance(contract.get("licenca"),str):raise ValueError("contrato inválido")
 if digest(suite)!=grant["suite_sha256"] or suite.get("schema")!="motriz-native-fixture-suite/1" or not isinstance(suite.get("cases"),list) or not 1<=len(suite["cases"])<=64:raise ValueError("fixtures não autorizadas")
 if not callable(run_native_fixture):raise ValueError("executor indisponível")
 proof=run_native_fixture(f,contract,suite)
 if not isinstance(proof,dict) or type(proof.get("checks")) is not int or type(proof.get("passed_checks")) is not int or proof["checks"]!=len(suite["cases"]) or not 0<=proof["passed_checks"]<=proof["checks"] or proof.get("fixture_only") is not True:raise ValueError("resultado nativo inválido")
 # No native source modification is accepted by this review-only operation.
 if sha(safe_file(f/"motor.json",root))!=grant["contract_sha256"] or sha(safe_file(f/"motor.py",root))!=grant["source_sha256"] or any(sha(safe_file(f/n,root))!=h for n,h in aux.items()) or {x.name for x in f.iterdir()}!=expected:
  raise ValueError("candidato mudou durante revisão")
 if verify_catalog_clear(slug,ver) is not True or time.time()>=grant["expires"]:raise ValueError("precondição alterada antes do commit")
 receipt={"schema":"motriz-contract-review-receipt/1","candidate_id":sid,"authorization_sha256":digest(grant),"native_receipt_sha256":grant["native_receipt_sha256"],"source_sha256":sha(m),"contract_sha256":sha(c),"suite_sha256":digest(suite),"runner_sha256":grant["runner_sha256"],"checks":proof["checks"],"passed_checks":proof["passed_checks"],"fixture_only":True,"proof_result_sha256":digest(proof),"registered":False,"activated":False,"published":False}
 selection={"receipt_sha256":grant["native_receipt_sha256"],"authorization_sha256":digest(grant),"review_only":True,"reason":"verified_contract_review"}
 result={"receipt_sha256":digest(receipt),"review_only":True,"fixture_only":True,"factory_verified":proof["passed_checks"]==proof["checks"],"checks":proof["checks"],"passed_checks":proof["passed_checks"],"reason":"native_fixture_passed" if proof["passed_checks"]==proof["checks"] else "native_fixture_failed","review_receipt":receipt}
 commit=fila.commit_contract_review(sid,head,grant["native_receipt_sha256"],selection,result)
 return {"receipt":receipt,"native":commit,"proof":proof}
