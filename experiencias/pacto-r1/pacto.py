"""PACTO R1: static compatibility overlay; never executes/imports motor artifacts.
Input is bounded JSON + authorized fixture bytes; proofs are supplied by an independent authority.
No network, filesystem mutation, activation or automatic licensing decision.
"""
import base64, hashlib, json, re
TIPOS={"numero","inteiro","texto","lista","lista_numeros","objeto","booleano","qualquer"}
LIMIT_NODES=128; LIMIT_EDGES=512; LIMIT_ARTIFACT=65536; LIMIT_TOTAL=1048576
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def sha(x):return hashlib.sha256(canonical(x)).hexdigest()
def hash_bytes(x):return hashlib.sha256(x).hexdigest()
def is_sha(s):return isinstance(s,str) and re.fullmatch("[a-f0-9]{64}",s) is not None
def ver(s):
    if not isinstance(s,str) or not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)",s):raise ValueError("version")
    return tuple(map(int,s.split(".")))
def proof_digest(proof):return sha({k:v for k,v in proof.items() if k!="receipt_sha256"})
def valid_contract(c):
    if not isinstance(c,dict):return False
    if any(k not in c for k in ("nome","versao","categoria","descricao","entradas","saidas")):return False
    try:ver(c["versao"])
    except ValueError:return False
    for side in ("entradas","saidas"):
        fields=c[side]
        if not isinstance(fields,list):return False
        seen=set()
        for f in fields:
            if not isinstance(f,dict) or not isinstance(f.get("nome"),str) or not f["nome"] or f["nome"] in seen or f.get("tipo") not in TIPOS:return False
            seen.add(f["nome"])
    return True
def field(c,side,key):
    fields=c.get(side,[])
    return next((f for f in fields if isinstance(f,dict) and f.get("nome")==key),None) if isinstance(fields,list) else None
def artifact_hashes(blobs):
    if not isinstance(blobs,dict) or len(blobs)>LIMIT_NODES:raise ValueError("artifact inventory")
    verified=set();total=0
    for expected,val in blobs.items():
        if not is_sha(expected) or not isinstance(val,str) or len(val)>4*((LIMIT_ARTIFACT+2)//3):continue
        try:b=base64.b64decode(val,validate=True)
        except Exception:continue
        total+=len(b)
        if total>LIMIT_TOTAL:raise ValueError("artifact budget")
        if len(b)<=LIMIT_ARTIFACT and hash_bytes(b)==expected:verified.add(expected)
    return verified
def check_receipt(receipt,expected):
    return isinstance(receipt,dict) and is_sha(receipt.get("receipt_sha256")) and receipt["receipt_sha256"]==expected and sha({k:v for k,v in receipt.items() if k!="receipt_sha256"})==expected
def descendants(graph,roots):
    found=set(roots)
    while True:
        nxt=found|{consumer for consumer,deps in graph.items() if set(deps)&found}
        if nxt==found:return found
        found=nxt
def cycles(graph):
    visited=set();stack=[];active=set();out=set()
    def visit(k):
        if k in active:out.update(stack[stack.index(k):]);return
        if k in visited:return
        active.add(k);stack.append(k)
        for dep in sorted(graph[k]):
            if dep in graph:visit(dep)
        stack.pop();active.remove(k);visited.add(k)
    for k in sorted(graph):visit(k)
    return out
def evaluate(manifest,*,trusted_receipts,allowed_licenses,previous=None,previous_sha=None):
    """Resolve a candidate only. trusted_receipts/allowed_licenses come from caller policy, not artifact text."""
    if not isinstance(manifest,dict) or not isinstance(manifest.get("catalog"),list):raise ValueError("catalog")
    rows=manifest["catalog"]
    if len(rows)>LIMIT_NODES:raise ValueError("node budget")
    catalog={}
    for n in rows:
        if not isinstance(n,dict) or not isinstance(n.get("id"),str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",n["id"]) or n["id"] in catalog:raise ValueError("node id")
        catalog[n["id"]]=n
    if len(trusted_receipts)>1024 or not all(is_sha(x) for x in trusted_receipts):raise ValueError("receipt authority list")
    artifacts=artifact_hashes(manifest.get("artifact_blobs",{}))
    trust=set(trusted_receipts);licenses=set(allowed_licenses)
    reasons={k:set() for k in catalog};graph={k:set() for k in catalog};eligible_proofs={}
    contracts={};fingerprints={k:sha(n) for k,n in catalog.items()}
    for k,n in catalog.items():
        c=n.get("contract",{});contracts[k]=c if isinstance(c,dict) else {}
        if not valid_contract(c):reasons[k].add("contract_invalid")
        if n.get("runtime") not in ("python","node"):reasons[k].add("runtime_unsupported")
        if n.get("transport")!="json-value/1":reasons[k].add("transport_unverified")
        a=n.get("artifact_sha256")
        if not is_sha(a) or a not in artifacts:reasons[k].add("artifact_missing_or_hash_mismatch")
        if not isinstance(n.get("license"),str) or n["license"] not in licenses:reasons[k].add("license_missing_or_unapproved")
        good={}
        proofs=n.get("proofs",[])
        if not isinstance(proofs,list) or len(proofs)>64:raise ValueError("proof list")
        for p in proofs:
            if not isinstance(p,dict):continue
            h=p.get("receipt_sha256")
            if (is_sha(h) and h in trust and proof_digest(p)==h and p.get("status")=="verified_scope"
                and p.get("artifact_sha256")==a and p.get("contract_sha256")==sha(contracts[k])
                and isinstance(p.get("capability"),str) and p["capability"] and isinstance(p.get("scope"),str) and p["scope"]):
                good[h]=p
        eligible_proofs[k]=good
        if not good:reasons[k].add("no_trusted_scope_proof")
    count=0
    for k,n in catalog.items():
        deps=n.get("requires",[])
        if not isinstance(deps,list):raise ValueError("requires")
        count+=len(deps)
        if count>LIMIT_EDGES:raise ValueError("edge budget")
        for edge in deps:
            if not isinstance(edge,dict):reasons[k].add("edge_invalid");continue
            provider=edge.get("provider")
            if not isinstance(provider,str) or provider not in catalog:reasons[k].add("provider_missing");continue
            graph[k].add(provider);target=catalog[provider];pc=contracts[provider]
            try:
                version=ver(pc["versao"]);lo=ver(edge.get("min_version"));hi=ver(edge.get("max_exclusive"))
                if not lo<=version<hi:reasons[k].add("version_incompatible:"+provider)
            except (ValueError,KeyError):reasons[k].add("version_incompatible:"+provider)
            ph=edge.get("proof_sha256");proof=eligible_proofs[provider].get(ph) if isinstance(ph,str) else None
            if not proof or proof.get("scope")!=edge.get("scope") or proof.get("capability")!=edge.get("capability"):reasons[k].add("capability_scope_unproved:"+provider)
            if edge.get("artifact_sha256")!=target.get("artifact_sha256") or edge.get("contract_sha256")!=sha(pc):reasons[k].add("dependency_pin_mismatch:"+provider)
            if target.get("transport")!=n.get("transport") or target.get("transport")!="json-value/1":reasons[k].add("cross_runtime_transport:"+provider)
            mappings=edge.get("map")
            if not isinstance(mappings,list) or not mappings:reasons[k].add("semantic_mapping_missing:"+provider);continue
            for m in mappings:
                if not isinstance(m,dict):reasons[k].add("semantic_mapping_invalid:"+provider);continue
                a=field(pc,"saidas",m.get("from"));b=field(contracts[k],"entradas",m.get("to"))
                # Exact types + semantic schema/unit labels. No implicit conversion; unknown/any refused.
                if not a or not b or a.get("tipo")=="qualquer" or a.get("tipo")!=b.get("tipo") or not a.get("semantic") or a.get("semantic")!=b.get("semantic"):
                    reasons[k].add("semantic_incompatible:"+provider)
                elif a.get("tipo")=="inteiro" and "node" in (n.get("runtime"),target.get("runtime")):
                    # JSON integers crossing JS need evidenced safe range on both endpoints.
                    for f in (a,b):
                        value=f.get("max_abs")
                        if type(value) is not int or not 0<=value<=9007199254740991:reasons[k].add("integer_range_unproved:"+provider)
                    if type(a.get("max_abs")) is int and type(b.get("max_abs")) is int and a["max_abs"]>b["max_abs"]:reasons[k].add("integer_range_incompatible:"+provider)
    for k in cycles(graph):reasons[k].add("dependency_cycle")
    # Receipt comparison triggers requalification of altered nodes + all old/new descendants.
    requal=set();changed=set()
    if previous is not None:
        if not check_receipt(previous,previous_sha):raise ValueError("previous receipt hash mismatch")
        old=previous.get("fingerprints",{});old_graph=previous.get("graph",{})
        if not isinstance(old,dict) or not isinstance(old_graph,dict):raise ValueError("previous schema")
        changed={k for k in set(old)|set(fingerprints) if old.get(k)!=fingerprints.get(k)}
        union={k:set(graph.get(k,()))|set(old_graph.get(k,())) for k in set(graph)|set(old_graph)}
        requal=descendants(union,changed)&set(catalog)
        for k in requal:reasons[k].add("requalification_required")
    blocked={k for k,v in reasons.items() if v}
    all_blocked=descendants(graph,blocked)
    for k in all_blocked:
        for dep in sorted(graph[k]&all_blocked):reasons[k].add("dependency_blocked:"+dep)
    ready=set(catalog)-all_blocked;order=[]
    while ready:
        avail=sorted(k for k in ready if graph[k].issubset(set(order)))
        if not avail:raise ValueError("internal cycle")
        order.extend(avail);ready-=set(avail)
    targets=manifest.get("targets",sorted(catalog))
    if not isinstance(targets,list) or any(not isinstance(x,str) or x not in catalog for x in targets):raise ValueError("targets")
    record={"schema":"pacto.static-receipt/1","manifest_digest":sha(manifest),"policy_digest":sha({"trusted_receipts":sorted(trust),"allowed_licenses":sorted(licenses)}),"graph":{k:sorted(v) for k,v in sorted(graph.items())},"fingerprints":dict(sorted(fingerprints.items())),"nodes":{k:{"state":"abstain" if reasons[k] else "resolved_candidate","reasons":sorted(reasons[k])} for k in sorted(catalog)},"targets":{k:"abstain" if reasons[k] else "resolved_candidate" for k in sorted(set(targets))},"resolution_order":order,"changed":sorted(changed),"requalification_required":sorted(requal),"execution":False,"promotion":False}
    record["receipt_sha256"]=sha(record)
    return record
