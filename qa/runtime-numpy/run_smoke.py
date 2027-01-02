"""Candidate runtime smoke, no app or hardware connection. Only public synthetic contract examples."""
import argparse, importlib.metadata, json, os, pathlib, subprocess, sys, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from motriz.provas import nota
PIN="2.2.6"
def runner(exe,folder,items):
    p=subprocess.run([str(exe),"--motriz-executor",str(folder)],input=json.dumps({"lote":items},ensure_ascii=False).encode("utf8"),capture_output=True,timeout=30)
    if p.returncode!=0:raise RuntimeError(f"executor exit {p.returncode}")
    return json.loads(p.stdout.decode("utf8"))
def main():
    ar=argparse.ArgumentParser();ar.add_argument("--exe",type=pathlib.Path,required=True);ar.add_argument("--out",type=pathlib.Path,required=True);a=ar.parse_args()
    exe=a.exe.resolve();assert exe.is_file()
    result={"pin":PIN,"python":sys.version.split()[0],"scope":"frozen executable CPU synthetic smoke only","motors":{},"approved":False}
    try:
        import numpy as np
        import numpy._core._exceptions
        assert np.__version__==PIN
        dist=[d.name for d in exe.parent.glob("numpy-*.dist-info")]
        assert len(dist)==1 and PIN in dist[0],dist
        result["build_numpy_dist_info"]=dist
        with tempfile.TemporaryDirectory(prefix="motriz-numpy-") as td:
            folder=pathlib.Path(td)
            (folder/"motor.py").write_text("import numpy as np\nimport numpy._core._exceptions\ndef executar(e,p):\n    a=np.array([1,2,3],dtype=np.float64)\n    return {'numpy':np.__version__,'sum':float(a.sum()),'dot':float(a@a)}\n",encoding="utf8")
            o=runner(exe,folder,[{"entrada":{},"parametros":{}}])
            x=o["resultados"][0];assert x["ok"] and x["saida"]=={"numpy":PIN,"sum":6.0,"dot":14.0},o
            result["sentinel"]=x["saida"]
        for slug in ["esfinge","kairos","quimera","metron","comparador-audio","separador-faixas"]:
            folder=ROOT/"motores"/slug/"0.1.0";contract=json.loads((folder/"motor.json").read_text("utf8"));examples=contract.get("exemplos",[])
            if not examples:raise ValueError("no examples: "+slug)
            items=[{"entrada":e["entrada"],"parametros":e.get("parametros",{})} for e in examples]
            got=runner(exe,folder,items)
            if "erro_carga" in got:raise RuntimeError(slug+": "+got["erro_carga"])
            checks=[x.get("ok") is True and nota(x.get("saida"),y["esperado"])>=1-1e-9 for x,y in zip(got["resultados"],examples)]
            result["motors"][slug]={"example_count":len(examples),"passed":sum(checks),"all":len(checks)==len(examples) and all(checks)}
        result["approved"]=all(x["all"] for x in result["motors"].values()) and len(result["motors"])==6
        if not result["approved"]:raise RuntimeError("one or more representative checks failed")
    finally:
        a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
if __name__=="__main__":main()
