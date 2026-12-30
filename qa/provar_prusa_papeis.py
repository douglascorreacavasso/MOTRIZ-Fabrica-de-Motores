"""Build original upstream Prusa extrusion-role classifier in a scratch directory.
No upstream files or binaries are shipped; no G-code or hardware communication.
"""
import argparse,hashlib,json,pathlib,subprocess,tempfile
PINS={"current":"9d6d12461f0ac466fa3f923a266a6ba818ef464a","embedded":"9a583bd438b195856f3bcf7ea99b69ba4003a961"}
FILES=("ExtrusionRole.hpp","ExtrusionRole.cpp","enum_bitmask.hpp","I18N.hpp")
HARNESS=r'''
#include <iostream>
#include <string>
#include "ExtrusionRole.hpp"
using namespace Slic3r;
int main(int argc,char **argv) {
    if(argc==2 && std::string(argv[1])=="--selftest"){
      int n=0;
      for(int k=0;k<(int)GCodeExtrusionRole::Count;++k) {
        auto role=(GCodeExtrusionRole)k;
        if(string_to_gcode_extrusion_role(gcode_extrusion_role_to_string(role))!=role)return 1;
        ++n;
      }
      if(string_to_gcode_extrusion_role("Skirt")!=GCodeExtrusionRole::Skirt)return 2;++n;
      if(string_to_gcode_extrusion_role("fictional role")!=GCodeExtrusionRole::None)return 3;++n;
      if(extrusion_role_to_gcode_extrusion_role(ExtrusionRole{ExtrusionRole::ExternalPerimeter})!=GCodeExtrusionRole::ExternalPerimeter)return 4;++n;
      if(extrusion_role_to_gcode_extrusion_role(ExtrusionRole{ExtrusionRole::OverhangPerimeter})!=GCodeExtrusionRole::OverhangPerimeter)return 5;++n;
      if(extrusion_role_to_gcode_extrusion_role(ExtrusionRole{ExtrusionRole::InfillOverBridge})!=GCodeExtrusionRole::SolidInfill)return 6;++n;
      if(extrusion_role_to_gcode_extrusion_role(ExtrusionRole{ExtrusionRole::SupportMaterialInterface})!=GCodeExtrusionRole::SupportMaterialInterface)return 7;++n;
      std::cout<<n<<" controls passed\n";return 0;
    }
    std::string line;
    for(int n=0;n<100 && std::getline(std::cin,line);++n){
      if(line.size()>256)return 8;
      auto role=string_to_gcode_extrusion_role(line);
      std::cout<<(int)role<<"\t"<<gcode_extrusion_role_to_string(role)<<"\n";
    }
}
'''
def git(repo,*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=120)
def prove(repo,pin):
 if git(repo,"rev-parse","HEAD").decode().strip()!=pin:raise ValueError("commit divergente")
 with tempfile.TemporaryDirectory(prefix="motriz-prusa-roles-") as t:
  root=pathlib.Path(t);files={}
  for f in FILES:
   path="src/libslic3r/"+f;data=git(repo,"show","HEAD:"+path)
   (root/f).write_bytes(data);files[path]={"sha256":hashlib.sha256(data).hexdigest(),"blob":git(repo,"rev-parse","HEAD:"+path).decode().strip()}
  harness=root/"witness.cpp";harness.write_text(HARNESS);exe=root/"roles"
  c=subprocess.run(["g++","-std=c++17","-O2","-I",str(root),str(root/"ExtrusionRole.cpp"),str(harness),"-o",str(exe)],capture_output=True,text=True,timeout=60)
  if c.returncode: return {"status":"compile_failed","stderr":c.stderr[-3000:],"files":files}
  selftest=subprocess.run([str(exe),"--selftest"],capture_output=True,text=True,timeout=5)
  runs=[subprocess.run([str(exe)],input="External perimeter\nInternal infill\nSkirt\nfictional role\n",capture_output=True,text=True,timeout=5) for _ in range(2)]
  expected="2\tExternal perimeter\n4\tInternal infill\n10\tSkirt/Brim\n0\tUnknown\n"
  ok=selftest.returncode==0 and all(r.returncode==0 and r.stdout==expected for r in runs)
  return {"status":"pass" if ok else "fail","files":files,"selftest":{"code":selftest.returncode,"stdout":selftest.stdout,"stderr":selftest.stderr},"runs":[{"code":r.returncode,"stdout":r.stdout,"stderr":r.stderr} for r in runs]}
def main():
 p=argparse.ArgumentParser();p.add_argument("--current",required=True,type=pathlib.Path);p.add_argument("--embedded",required=True,type=pathlib.Path);p.add_argument("--report",required=True,type=pathlib.Path);a=p.parse_args()
 out={"schema":"motriz.prusa.native-extrusion-roles.v1","compiler":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],"pins":PINS,"results":{k:prove(getattr(a,k),v) for k,v in PINS.items()},"physical_validation":False,"dispatch":False}
 a.report.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n");print({k:(v["status"],v.get("selftest",v.get("stderr"))) for k,v in out["results"].items()})
if __name__=="__main__":main()
