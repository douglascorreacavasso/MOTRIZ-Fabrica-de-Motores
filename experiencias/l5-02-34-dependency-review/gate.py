"""Review-only evidence dependency gate. No execution or activation of children."""
import hashlib
def classify(deps, evidence):
    if len(deps)!=len(set(deps)):return {'state':'invalid_manifest','homologated':False}
    missing=[];blocked=[];limited=[]
    for dep in deps:
        row=evidence.get(dep)
        if not row or not isinstance(row.get('bytes'),bytes):
            missing.append(dep);continue
        if hashlib.sha256(row['bytes']).hexdigest()!=row.get('sha256'):
            missing.append(dep);continue
        state=row.get('state')
        if state in ('blocked','rejected'):blocked.append(dep)
        elif state in ('native_limited','partial'):limited.append(dep)
        else:missing.append(dep)
    return {'state':'blocked_main' if blocked or missing else 'partial_dependency_review','missing_or_invalid':missing,'blocked_or_rejected':blocked,'limited':limited,'homologated':False,'child_execution':False}
