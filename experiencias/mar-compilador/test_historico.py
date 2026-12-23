import sys,json,os
from pathlib import Path
D=Path(__file__).resolve().parent;r=D.parent;sys.path.insert(0,str(r))
from motriz.laboratorio import Laboratorio
from motriz.compilador import Compilador
manifest=json.loads((D/"historico-manifest.json").read_text(encoding="utf-8"))
src=Path(os.environ["MAR_HISTORICAL_RECEIPTS"])
lab=Laboratorio(r/"historical-copy.sqlite",src,manifest);lab.verify()
comp=Compilador(lab,[]);state=comp.snapshot()
checks={"five_receipts":len(state["rows"])==5,"historical_not_compiled":not state["knowledge"],"no_eligible":not any(x["state"]=="eligible" for x in state["rows"]),"reject_gaia_pacto":all(x["state"]=="rejected" for x in state["rows"] if x["id"] in ("GAIA-H3","PACTO-HIST")),"no_activation":not state["activation"]}
out={"checks":checks,"gate":all(checks.values()),"rows":state["rows"],"scope":"historical pinned byte receipts only; not rerunning or approving experiments"}
(D/"historico-receipt.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8");print(json.dumps(out,ensure_ascii=True,indent=2));assert out["gate"]
