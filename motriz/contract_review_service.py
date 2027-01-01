"""Native process adapter candidate: only locally pre-approved records, no raw paths
or grants accepted over the request. Dynamic source execution needs a trusted
provider that enforces a pinned sandbox and independently verifies provenance.
"""
import json
from pathlib import Path
from .fila_experiencias import hashok,digest
from .contract_review_processor import review_one
def catalog_clear_fn(fab):
 """Trusted native catalog and direct physical identity collision guard."""
 root=Path(fab.raiz).resolve(strict=True)
 def clear(slug,version):
  if fab.b.q("SELECT 1 FROM versoes WHERE slug=? AND versao=?",(slug,version)):return False
  for base in ("motores","motores_locais"):
   p=root/base/slug/version
   if p.exists() or p.is_symlink():return False
  return True
 return clear
class ReviewService:
 def __init__(self,fila,root,*,verify_registry,verify_rights,verify_catalog_clear,proof_provider):
  self.fila=fila;self.root=Path(root).resolve(strict=True)
  self.verify_registry=verify_registry;self.verify_rights=verify_rights;self.verify_catalog_clear=verify_catalog_clear
  self.proof_provider=proof_provider
 def review(self,request):
  """POST payload: {confirmed:true,candidate_id:sha256}. No path/source/grant."""
  if not isinstance(request,dict) or set(request)!={"confirmed","candidate_id"} or request["confirmed"] is not True or not hashok(request["candidate_id"]):raise ValueError("pedido individual inválido")
  sid=request["candidate_id"]
  p=self.root/"authorizations"/(sid+".json")
  if not p.is_file() or p.resolve(strict=True)!=p or p.is_symlink() or getattr(p.lstat(),'st_file_attributes',0)&0x400 or not 0<p.stat().st_size<=256000:raise ValueError("autorização local ausente")
  obj=json.loads(p.read_text(encoding="utf8"))
  if not isinstance(obj,dict) or set(obj)!={"grant","evidence","suite"}:raise ValueError("registro de autorização inválido")
  if not callable(self.verify_registry) or self.verify_registry(sid,digest(obj)) is not True:raise ValueError("autorização não confirmada pelo host")
  if obj["grant"].get("candidate_id")!=sid or obj["evidence"].get("identity")!=sid:raise ValueError("registro divergente")
  provider=self.proof_provider
  if provider is None or not callable(getattr(provider,"verify",None)) or not callable(getattr(provider,"run",None)):raise ValueError("provedor nativo isolado indisponível")
  bundle_root=self.root/"bundles";folder=bundle_root/sid
  # Review authority must still exist after the independently bounded fixture runs.
  # No HTTP path/grant. The fixed record may be explicitly revoked by the trusted host.
  auth_digest=digest(obj)
  def authorized_catalog_clear(slug,version):
   try:
    if not p.is_file() or p.resolve(strict=True)!=p or p.is_symlink() or getattr(p.lstat(),'st_file_attributes',0)&0x400 or not 0<p.stat().st_size<=256000:return False
    current=json.loads(p.read_text(encoding="utf8"))
    if digest(current)!=auth_digest or self.verify_registry(sid,auth_digest) is not True:return False
    return self.verify_catalog_clear(slug,version) is True
   except (OSError,ValueError,TypeError):return False
  return review_one(self.fila,obj["evidence"],obj["grant"],bundle_root,folder,obj["suite"],verify_rights=self.verify_rights,verify_catalog_clear=authorized_catalog_clear,verify_runner=provider.verify,run_native_fixture=provider.run)
 def receipt(self,sid):
  """Recover exact successful/held review receipt after crash without replay."""
  if not hashok(sid):raise ValueError("identidade")
  with self.fila.lock:
   rows=self.fila._replay(self.fila._read());r=rows.get(sid)
   if not r or r["state"] not in ("testado","hold"):return {"state":"pending"}
   ev=r["last_evidence"];receipt=ev.get("review_receipt")
   if not isinstance(receipt,dict) or digest(receipt)!=ev.get("receipt_sha256") or receipt.get("candidate_id")!=sid:return {"state":"receipt_unavailable"}
   return {"state":r["state"],"receipt":receipt,"replayed":False}

class HostProfile:
 """Trusted internal startup profile: exact grants selected by native UI.
 Not constructed from HTTP input or a caller's arbitrary path."""
 def __init__(self,root,authorization_pins,verify_rights,proof_provider):
  self.root=Path(root).resolve(strict=True)
  if not isinstance(authorization_pins,dict) or len(authorization_pins)>100 or any(not hashok(k) or not hashok(v) for k,v in authorization_pins.items()):raise ValueError("pins de autorização inválidos")
  self.pins=dict(authorization_pins)
  self.rights=verify_rights
  self.provider=proof_provider
 def build(self,fila,fab):
  data=Path(fab.dir_dados).resolve(strict=True)
  if data not in self.root.parents or self.root.is_symlink() or getattr(self.root.lstat(),'st_file_attributes',0)&0x400:raise ValueError("cache de revisão fora dos dados nativos")
  return ReviewService(fila,self.root,verify_registry=lambda sid,h:self.pins.get(sid)==h,verify_rights=self.rights,verify_catalog_clear=catalog_clear_fn(fab),proof_provider=self.provider)
