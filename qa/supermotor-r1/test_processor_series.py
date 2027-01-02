"""Real R24 native generator through Processor, source candidate; only measured resource availability mocked for hosted fixture."""
import pathlib,sys,tempfile,shutil,json,time
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from motriz.servico import Fabrica
from motriz.criativo import Criativo
from motriz.geracao_r24 import Gerador
from motriz.supermotor_serial import Workshop
from motriz.processador_fila import Processor
def main():
 with tempfile.TemporaryDirectory(prefix="motriz-series-processor-") as t:
  root=pathlib.Path(t);(root/"dados").mkdir()
  for n in ("base_aprendida.json","motores_conhecidos.json","icones_motores.json"):shutil.copy2(ROOT/"dados"/n,root/"dados"/n)
  for slug,ver in (("eco","0.1.0"),("limiar","0.1.1")):
   dest=root/"motores"/slug/ver;dest.mkdir(parents=True)
   for n in ("motor.py","motor.json"):shutil.copy2(ROOT/"motores"/slug/ver/n,dest/n)
  fab=Fabrica(str(root));serial=Workshop(fab);proc=Processor(serial,Gerador(Criativo(fab)));before=fab.b.q("SELECT COUNT(*) n FROM motores")[0]["n"]
  fixture={"ram_gib":16,"cpu_pct":10,"fixture":True}
  with patch("motriz.processador_fila.guard",return_value=fixture),patch("motriz.geracao_r24.guard",return_value=fixture):
   proc.start({"confirmed":True,"mode":"series-r24","batch_size":1,"seed":4381})
   deadline=time.monotonic()+120
   while proc.worker.is_alive() and time.monotonic()<deadline:time.sleep(.2)
   assert not proc.worker.is_alive()
  s=proc.status()["processor"];assert s["state"]=="completed",s
  result=s["completed"][0]["result"];assert result["approved_fixture"]>=1,result
  assert any(x["state"]=="factory_source_pass_pending_frozen_runtime" for x in result["full_reports"]),result
  assert fab.b.q("SELECT COUNT(*) n FROM motores")[0]["n"]==before,"source fixture cannot register unverified frozen runtime"
  assert not (root/"dados/cain_r24_geracao").exists(),"existing R24 workspace not touched"
  print(json.dumps({"autonomous_native_generation":True,"seed":4381,"resource_fixture_only":True,"result":result},ensure_ascii=True),flush=True)
  fab.b.con.close()
if __name__=="__main__":main()
