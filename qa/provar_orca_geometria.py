"""Real external provider regression on benign synthetic cuboids only."""
import argparse,json,math,pathlib,struct,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ferramentas"))
from orca_geometry_worker import Provider, flags
def box(dims,open_top=False):
    x,y,z=dims;v=[(0,0,0),(x,0,0),(x,y,0),(0,y,0),(0,0,z),(x,0,z),(x,y,z),(0,y,z)]
    f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    if open_top:f=[q for i,q in enumerate(f) if i not in (2,3)]
    return b"MOTRIZ synthetic cuboid".ljust(80,b" ")+struct.pack("<I",len(f))+b"".join(struct.pack("<12fH",0,0,0,*(q for i in face for q in v[i]),0) for face in f)
def main():
    p=argparse.ArgumentParser();p.add_argument("--appimage",type=pathlib.Path,required=True);p.add_argument("--report",type=pathlib.Path,required=True);a=p.parse_args()
    cuboid=box((10,5,4));open_cube=box((20,20,20),True);cases={}
    def verified(result,dims,volume):
        v=result["diagnostico"]["after"]
        assert v["dimensoes_mm"]==list(dims) and v["triangulos"]==12 and v["arestas_fronteira"]==0 and v["fechamento_combinatorio"]
        assert math.isclose(v["volume_assinado_mm3"],volume,abs_tol=.001)
        assert not result["diagnostico"]["validacao_fisica"] and not result["diagnostico"]["permitir_envio"]
    with Provider(a.appimage) as worker:
        for label,operation,value,dims,volume in (
          ("scale","scale",2,(20,10,8),1600),("rotate","rotate",{"axis":"x","degrees":90},(10,4,5),200),
          ("face_normal","ground_normal",[1,0,0],(4,5,10),200),("face_point","ground_point",[10,2.5,2],(4,5,10),200),
          ("project_roundtrip","project_roundtrip",None,(10,5,4),200)):
            r=worker.operate(cuboid,operation,value);verified(r,dims,volume)
            if operation!="project_roundtrip":assert abs(r["diagnostico"]["after"]["bbox_min_mm"][2])<=1e-6
            cases[label]=r["diagnostico"]
            if operation=="rotate":rotated=r["bytes"]
        r=worker.operate(rotated,"ground_largest");verified(r,(10,5,4),200)
        assert abs(r["diagnostico"]["after"]["bbox_min_mm"][2])<=1e-6;cases["largest_face"]=r["diagnostico"]
        control=worker.operate(open_cube,"export_stl");v=control["diagnostico"]["after"]
        assert v["triangulos"]==10 and v["arestas_fronteira"]==4 and not v["fechamento_combinatorio"];cases["unrepaired_control"]=control["diagnostico"]
        repaired=worker.operate(open_cube,"repair");verified(repaired,(20,20,20),8000);cases["repair"]=repaired["diagnostico"]
        try:worker.operate(cuboid,"ground_point",[100,100,100])
        except RuntimeError as exc:cases["invalid_face"]={"rejected":True,"reason":str(exc)}
        else:raise AssertionError("out of face accepted")
        try:worker.operate(b"invalid","repair")
        except ValueError as exc:cases["invalid_stl"]={"rejected":True,"reason":str(exc)}
        else:raise AssertionError("invalid STL accepted")
        for op,val in (("scale",0),("rotate",{"axis":"q","degrees":90}),("ground_normal",[0,0,0]),("slice",None)):
            try:flags(op,val)
            except ValueError as exc:cases["invalid_"+op]={"rejected":True,"reason":str(exc)}
            else:raise AssertionError("invalid operation accepted")
    out={"schema":"motriz.orca.geometry-witness.v1","cases":cases,"physical_validation":False,"dispatch":False,"notes":"Exported actual STL topology/volume audited by own motor; 3MF actually re-exported; no print output."}
    a.report.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n");print(len(cases),"controls passed")
if __name__=="__main__":main()
