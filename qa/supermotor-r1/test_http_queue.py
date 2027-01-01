"""Synthetic HTTP/API fixture; no host installation, no hardware, no user data."""
import pathlib,tempfile,sys,json,urllib.request,urllib.error,threading
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
from motriz.servico import Fabrica
from motriz.servidor import criar
def main():
 with tempfile.TemporaryDirectory(prefix="motriz-supermotor-ci-") as td:
  root=pathlib.Path(td);(root/"dados").mkdir();(root/"dados/motores_conhecidos.json").write_text("[]");(root/"dados/config.json").write_text('{"motores_embarcados_autorizados":[]}')
  fab=Fabrica(str(root));srv=ThreadingHTTPServer(("127.0.0.1",0),criar(fab));threading.Thread(target=srv.serve_forever,daemon=True).start()
  base=f"http://127.0.0.1:{srv.server_address[1]}"
  try:
   def get(path):return json.load(urllib.request.urlopen(base+path,timeout=10))
   j=get("/api/supermotor/status");assert len(j["stages"])==3 and not j["registered"] and j["queue"]["total"]==0
   token=j["token"]
   def post(path,d,origin=base,t=token):
    req=urllib.request.Request(base+path,data=json.dumps(d).encode(),headers={"Content-Type":"application/json","Origin":origin,"X-CAIN-CSRF":t})
    try:
     with urllib.request.urlopen(req,timeout=10) as r:return r.status,json.load(r)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
   assert post("/api/supermotor/importar-fila",{"confirmed":True},origin="http://untrusted.invalid")[0]==403
   assert post("/api/supermotor/importar-fila",{"confirmed":True},t="wrong")[0]==403
   q=root/"dados/fila_experiencias";q.mkdir()
   fixture={"sha256":"a"*64,"receipt_sha256":"b"*64,"kind":"metadata","label":"fixture","category":"test","origin":"proprio","authorized":True,"protected":False,"priority":100,"source_status":"extracted"}
   (q/"inbox.json").write_text(json.dumps({"schema":"motriz-experience-inbox/1","records":[fixture]}))
   a=post("/api/supermotor/importar-fila",{"confirmed":True});b=post("/api/supermotor/importar-fila",{"confirmed":True})
   assert a[0]==b[0]==200 and a[1]["added"]==1 and b[1]["duplicates"]==1
   a=post("/api/supermotor/selecionar-p0",{"confirmed":True});b=post("/api/supermotor/selecionar-p0",{"confirmed":True});assert a[1]["selected"]==1 and b[1]["selected"]==0
   assert get("/api/supermotor/status")["queue"]["counts"]["selecionado"]==1
   proc=get("/api/supermotor/processor/status");assert proc["audited_pending"]==0 and proc["bim_authorized"] is False
   assert post("/api/supermotor/processor/start",{"confirmed":True,"mode":"auditado","batch_size":1,"source":"bim"})[0]==409
   assert post("/api/supermotor/processor/bim-authorize",{"confirmed":True,"enabled":True})[0]==200
   assert post("/api/supermotor/processor/start",{"confirmed":True,"mode":"triagem","batch_size":1,"source":"bim"})[0]==409
   assert post("/api/supermotor/preparar",{"confirmed":True,"stages":["wrong","order","here"]})[0]==409
   print("HTTP source candidate: GET status, CSRF origin/token, inbox replay, P0 replay, typed stage refusal PASS; no activation")
  finally:srv.shutdown();srv.server_close();fab.b.con.close()
if __name__=="__main__":main()
