"""Validate an offline review queue proposal against the native evidence contract.
Does not verify external CI origins, execute, post, mutate DB/graph, learn or grant.
"""
from __future__ import annotations
from .evidence_review import validate, identity, digest, InvalidEvidence, parse_json, canonical
import json
MAX_QUEUE_BYTES=128*1024
FALSE_FLAGS=("actual_submission","origin_verified_by_native","trained","graph_mutated","motor_created","promoted","physical_test")
def read_candidate_queue(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise InvalidEvidence("duplicate queue field")
            d[k]=v
        return d
    if not isinstance(raw,bytes) or not raw or len(raw)>MAX_QUEUE_BYTES:raise InvalidEvidence("queue size invalid")
    try:doc=json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(InvalidEvidence("nonfinite")))
    except (ValueError,UnicodeError,RecursionError) as exc:raise InvalidEvidence("invalid queue JSON") from exc
    return validate_candidate_queue(doc)
def validate_candidate_queue(doc):
    if not isinstance(doc,dict) or doc.get("schema")!="motriz.review-evidence-queue-candidate/1":raise InvalidEvidence("queue schema invalid")
    if any(doc.get("flags",{}).get(k) is not False for k in FALSE_FLAGS):raise InvalidEvidence("no production effect permitted")
    contract=doc.get("native_contract",{})
    if contract.get("human_confirmation_required") is not True or contract.get("confirmation_omitted") is not True or contract.get("actual_submission") is not False:raise InvalidEvidence("human gate retained")
    items=doc.get("records")
    if not isinstance(items,list) or not 1<=len(items)<=20:raise InvalidEvidence("records bounded")
    seen=set();rows=[]
    for entry in items:
        if not isinstance(entry,dict) or entry.get("review_state")!="candidate_not_submitted":raise InvalidEvidence("not a candidate")
        record=validate(entry.get("record"));fixture=entry.get("fixture");proof=entry.get("proof")
        if not isinstance(fixture,dict) or not isinstance(proof,dict) or fixture.get("schema")!="motriz.fixture-source-pins/1" or proof.get("schema")!="motriz.github-ci-observation/1":raise InvalidEvidence("missing pins")
        if len(canonical(record).encode("ascii"))>4096:raise InvalidEvidence("native body limit")
        if digest(fixture)!=record["fixture_sha256"] or digest(proof)!=record["proof_sha256"] or fixture.get("repo")!=proof.get("repo") or fixture.get("revision")!=record["revision"] or proof.get("revision")!=record["revision"] or proof.get("run_id")!=record["ci_run_id"]:raise InvalidEvidence("provenance correlation failed")
        if proof.get("run_conclusion")!="success" or proof.get("artifact_bytes_reverified") is not False:raise InvalidEvidence("unsupported proof scope")
        commands=proof.get("selected_successful_commands")
        if not isinstance(commands,list) or not commands or any(x.get("conclusion")!="success" for x in commands) or len({(x.get("job_id"),x.get("step")) for x in commands})!=len(commands):raise InvalidEvidence("invalid check units")
        expected_repo=proof.get("repo","").split("/")[-1]
        direct={"PLAYER":"PLAYER---criar-jogos","ROBOFICINA":"ROBOFICINA"}
        if record["program"] in direct:
            if expected_repo!=direct[record["program"]] or record["outcome"]!="passed" or record["checks_passed"]!=len(commands) or record["checks_total"]!=len(commands):raise InvalidEvidence("direct program observation mismatch")
        elif record["program"]=="BIM":
            # An adjacent RIP contract alone cannot certify native BIM bridge operation.
            if expected_repo!="RIP-STUDIO-Planejamento-da-arquitetura-unificada" or record["capability"]!="review-bridge" or record["outcome"]!="blocked" or record["checks_total"]!=1 or record["checks_passed"]!=0 or not proof.get("missing_required_check"):raise InvalidEvidence("cross-program proof cannot be promoted")
        ident=identity(record)
        if ident in seen:raise InvalidEvidence("duplicate review identity")
        seen.add(ident);rows.append({"id":entry["id"],"identity_sha256":ident,"records":dict(record),"state":"candidate_not_submitted","requires_human_confirmation":True})
    for r in doc.get("mini_factories",[]):
        if r.get("state") not in ("candidate_recipe_not_executed","candidate_recipe_blocked"):raise InvalidEvidence("factory not executed")
        for binding in r.get("reuse",[]):
            if doc["bindings"].get(binding,{}).get("binding_status")!="candidate_reuse_not_executed":raise InvalidEvidence("unverified binding")
    return {"schema":"motriz.review-queue-validation/1","state":"review_only_candidate","entries":rows,**{k:False for k in FALSE_FLAGS}}
