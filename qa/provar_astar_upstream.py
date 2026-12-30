"""Independent native witness for the upstream generic A* algorithm.
No third-party source or resulting binary is redistributed. Synthetic abstract graph only.
"""
import argparse, json, subprocess, tempfile, pathlib, hashlib, os
PINS={"orca": "3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a", "prusa": "9d6d12461f0ac466fa3f923a266a6ba818ef464a", "prusa_embedded": "9a583bd438b195856f3bcf7ea99b69ba4003a961"}
FILES=["src/libslic3r/AStar.hpp","src/libslic3r/MutablePriorityQueue.hpp"]
HARNESS=r'''
#include <algorithm>
#include <cassert>
#include <iostream>
#include <iterator>
#include <vector>
#include <map>
#include <utility>
#include "libslic3r/AStar.hpp"
struct Graph {
 using Node=int;
 std::vector<std::map<int,float>> neighbors;
 int goal;
 template<class Fn> void foreach_reachable(int n,Fn fn) const { for(auto e: neighbors.at(n)) fn(e.first); }
 float distance(int a,int b) const { return neighbors.at(a).at(b); }
 float goal_heuristic(int n) const { return n==goal ? -1.f : 0.f; }
 size_t unique_id(int n) const { return static_cast<size_t>(n); }
};
int main() {
 int passed=0;
 Graph g{{{{1,9.f},{2,1.f}},{{3,1.f}},{{1,1.f},{3,8.f}},{}},3};
 std::vector<int> path;
 bool found=Slic3r::astar::search_route(g,0,std::back_inserter(path));
 bool optimal=found && path==std::vector<int>{3,1,2};
 std::cout<<"weighted optimal expected 3 1 2; observed:";
 for(int n:path) std::cout<<" "<<n;
 std::cout<<" | "<<(optimal?"pass":"fail")<<"\n";
 passed+=optimal;
 g.neighbors={{{1,1.f}},{{2,1.f}},{},{}};
 g.goal=2; path.clear();
 bool simple=Slic3r::astar::search_route(g,0,std::back_inserter(path)) && path==std::vector<int>{2,1};
 std::cout<<"simple chain: "<<(simple?"pass":"fail")<<"\n"; passed+=simple;
 g.goal=0; path.clear();
 bool source=Slic3r::astar::search_route(g,0,std::back_inserter(path)) && path.empty();
 std::cout<<"source is goal: "<<(source?"pass":"fail")<<"\n"; passed+=source;
 g.goal=3; g.neighbors[0].clear(); path.clear();
 bool disconnected=!Slic3r::astar::search_route(g,0,std::back_inserter(path)) && path.empty();
 std::cout<<"disconnected: "<<(disconnected?"pass":"fail")<<"\n"; passed+=disconnected;
 std::cout<<passed<<"/4\n";
 return passed==4?0:1;
}
'''
def git(repo,*args):
 return subprocess.check_output(["git","-C",str(repo),*args],timeout=120)
def prove(label,repo):
 assert git(repo,"rev-parse","HEAD").decode().strip()==PINS[label]
 with tempfile.TemporaryDirectory(prefix="motriz-astar-native-") as d:
  root=pathlib.Path(d); files={}
  for file in FILES:
   data=git(repo,"show","HEAD:"+file)
   dest=root/file;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
   files[file]={"sha256":hashlib.sha256(data).hexdigest(),"git_blob":git(repo,"rev-parse","HEAD:"+file).decode().strip()}
  harness=root/"witness.cpp";harness.write_text(HARNESS)
  exe=root/"witness"
  r=subprocess.run(["g++","-std=c++17","-O2","-I",str(root/"src"),str(harness),"-o",str(exe)],capture_output=True,text=True,timeout=60)
  if r.returncode: return {"status":"compile_failed","diagnostic":r.stderr[-2500:],"source":files}
  runs=[subprocess.run([str(exe)],cwd=root,capture_output=True,text=True,timeout=5) for i in range(2)]
  return {"status":"pass" if all(x.returncode==0 for x in runs) and runs[0].stdout==runs[1].stdout else "fail","source":files,"runs":[{"returncode":x.returncode,"stdout":x.stdout,"stderr":x.stderr} for x in runs]}
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for label in PINS: p.add_argument("--"+label.replace("_","-"),required=True,type=pathlib.Path)
 p.add_argument("--proof",required=True,type=pathlib.Path)
 a=p.parse_args()
 evidence={"schema":"motriz.native-astar-witness.v1","compiler":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],"pins":PINS,"results":{label:prove(label,getattr(a,label)) for label in PINS},"scope":"Graph pathfinding native source witness, not slicer travel or physical print; no hardware."}
 a.proof.write_text(json.dumps(evidence,indent=2)+"\n")
 print({k:(v["status"],v.get("runs",v.get("diagnostic"))) for k,v in evidence["results"].items()})
