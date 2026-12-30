"""External upstream CLI witness; not a MOTRIZ executor and never dispatches.
Only official hash-pinned Linux package and generated benign test meshes.
No remote assets fetched by this script. No source/binary redistributed.
"""
import argparse, hashlib, json, os, pathlib, struct, subprocess, tempfile
SHA="9b54233d2d9bea7f670a5a80db4b4c27c8368e9f07950832caf476ea811586d6"
SIZE=202275320
URL="https://github.com/OrcaSlicer/OrcaSlicer/releases/download/v2.5.5/OrcaSlicer_Linux_AppImage_Ubuntu2404_V2.5.5.AppImage"
def digest(p):
 with p.open("rb") as h:return hashlib.file_digest(h,"sha256").hexdigest()
def fixture(p,dims):
 x,y,z=dims
 v=[(0,0,0),(x,0,0),(x,y,0),(0,y,0),(0,0,z),(x,0,z),(x,y,z),(0,y,z)]
 f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
 p.write_bytes(b"MOTRIZ synthetic cube".ljust(80,b" ")+struct.pack("<I",len(f))+b"".join(struct.pack("<12fH",0,0,0,*(q for i in face for q in v[i]),0) for face in f))
def main():
 p=argparse.ArgumentParser();p.add_argument("--appimage",type=pathlib.Path,required=True);p.add_argument("--report",type=pathlib.Path,required=True);args=p.parse_args()
 package=args.appimage.resolve()
 if package.stat().st_size!=SIZE or digest(package)!=SHA:raise ValueError("pacote oficial divergente")
 if not os.access(package,os.X_OK):raise ValueError("pacote não executável; use cópia temporária")
 with tempfile.TemporaryDirectory(prefix="motriz-orca-inspection-") as tmp:
  root=pathlib.Path(tmp);env=dict(os.environ)
  for k,n in (("HOME","home"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache")):
   folder=root/n;folder.mkdir();env[k]=str(folder)
  subprocess.run([str(package),"--appimage-extract"],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True,timeout=90)
  app=root/"squashfs-root"/"AppRun"
  def run(flag,path):
   r=subprocess.run([str(app),"--datadir",str(root/"config"),flag,str(path)],cwd=root,env=env,capture_output=True,timeout=35)
   raw=r.stdout
   if len(raw)>2_000_000:raise ValueError("resposta excede limite")
   # Keep only actual output JSON with its source paths removed (not user data).
   payload=json.loads(raw) if r.returncode==0 else None
   if payload is not None:payload.pop("sources",None)
   return {"exit_code":r.returncode,"stdout_sha256":hashlib.sha256(raw).hexdigest(),"fixture_sha256":digest(path),"payload":payload}
  output={"schema":"motriz.orca.inspection.witness.v1","upstream_url":URL,"package_sha256":SHA,"version":"2.5.5","cases":{},"physical_validation":False,"dispatch":False}
  for name,dims,areas in (("cube",(20,20,20),[400]*6),("cuboid",(10,5,4),[20,20,40,40,50,50])):
   model=root/(name+".stl");fixture(model,dims);case=run("--inspect-mesh",model)
   assert case["exit_code"]==0
   obj=case["payload"]["objects"][0]
   assert len(case["payload"]["objects"])==1 and obj["bbox_object"]["size"]==list(dims)
   assert obj["triangle_count"]==12 and obj["plane_count"]==6 and sorted(p["area_mm2"] for p in obj["planes"])==areas
   output["cases"][name]=case
  bad=root/"invalid.stl";bad.write_text("not an STL");case=run("--inspect-mesh",bad);assert case["exit_code"]!=0
  output["cases"]["invalid"]=case
  paint=run("--inspect-paint",root/"cube.stl");assert paint["exit_code"]==0
  vol=paint["payload"]["objects"][0]["volumes"][0]
  assert vol["n_facets"]==12 and vol["painted_facets_total"]==0 and all(mark["empty"] for mark in vol["paints"].values())
  output["cases"]["unpainted"]=paint
  args.report.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n")
  print("4/4 upstream controls")
if __name__=="__main__":main()
