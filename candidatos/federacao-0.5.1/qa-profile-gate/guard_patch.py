"""Build only a source QA candidate; no broad import, compile or package operation."""
from pathlib import Path
import ast,argparse,hashlib,json
EXPECTED="5deb2fd4ef84619548263b19331921ebdd5504a855f9e856ed5b87e0692cadc3"
NEEDLE="from federation_host import attach,BASE"
GUARD='''# QA branch is deliberately before any broad package import or real BASE lookup.
if __name__ == "__main__" and "--qa-profile" in sys.argv[1:]:
 if sys.argv[1:] != ["--qa-profile"]: raise SystemExit(2)
 from qa_profile import main as _qa_main
 raise SystemExit(_qa_main())
'''
def build(source,out):
    source=Path(source).resolve(strict=True);out=Path(out).resolve()
    if out==source or out.exists():raise ValueError("new isolated output required")
    old=source.read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(old).hexdigest()!=EXPECTED:raise ValueError("exact local historical source not matched")
    text=old.decode("utf8")
    if text.count(NEEDLE)!=1:raise ValueError("anchor changed")
    new=text.replace(NEEDLE,GUARD+NEEDLE)
    tree=ast.parse(new)
    idx=next(i for i,x in enumerate(tree.body) if isinstance(x,ast.ImportFrom) and x.module=="federation_host")
    if not isinstance(tree.body[idx-1],ast.If) or new.replace(GUARD,"")!=text:raise ValueError("static guard mismatch")
    with out.open("x",encoding="utf8",newline="\n") as f:f.write(new)
    return {"source_only":True,"exact_old_sha256":EXPECTED,"candidate_sha256":hashlib.sha256(new.encode()).hexdigest(),"guard_before_broad_import":True,"original_rest_exact":True}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    print(json.dumps(build(a.source,a.output),sort_keys=True))

