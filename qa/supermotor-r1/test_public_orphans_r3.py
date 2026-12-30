"""Revalidate already-public orphan packages on frozen executor. No network or live profile."""
import argparse,pathlib,sys,json,subprocess,tempfile,shutil,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from motriz import contrato,provas
def main():
 p=argparse.ArgumentParser();p.add_argument("--payload",required=True,type=pathlib.Path);p.add_argument("--out",required=True,type=pathlib.Path);a=p.parse_args();exe=(a.payload/"MOTRIZ.exe").resolve();assert exe.is_file()
 def frozen(folder,lote,limite_s=30):
  r=subprocess.run([str(exe),"--motriz-executor",str(folder)],input=json.dumps({"lote":lote}),encoding="utf8",capture_output=True,timeout=limite_s,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
  try:return json.loads(r.stdout.strip().splitlines()[-1])
  except:return {"erro_carga":(r.stderr or r.stdout)[-500:]}
 contrato.rodar=frozen;out=[]
 with tempfile.TemporaryDirectory() as tmp:
  for slug in ("garimpo","clone-fala","comparador-audio","comparar-temporizacao-fala","preparar-referencia-vocal","separador-faixas"):
   dst=pathlib.Path(tmp)/slug;shutil.copytree(ROOT/"motores"/slug/"0.1.0",dst);pr=provas.rodar_provas(str(dst))
   out.append({"slug":slug,"proof":pr,"frozen":True,"scope":"public contract fixtures only; no voice generation/recording, audio output, network, or live profile"})
 report={"exe_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),"approved":all(x["proof"]["aprovado"] for x in out),"results":out,"no_activation":True}
 a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8");print(json.dumps({"approved":report["approved"],"motors":[(x["slug"],x["proof"]["aprovado"]) for x in out]},ensure_ascii=True));assert report["approved"]
if __name__=="__main__":main()
