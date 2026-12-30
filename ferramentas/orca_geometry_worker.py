"""Hash-pinned external Orca geometry provider, off the MOTRIZ execution guard.
No slicing or G-code, no printer interface, no arbitrary CLI args, no installation.
Reuses own topology motor to audit actual output STL bytes. Linux only.
"""
import hashlib,importlib.util,json,math,os,pathlib,struct,subprocess,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=ROOT/"motores"/"malha-auditoria-topologica"/"0.1.0"/"motor.py"
_spec=importlib.util.spec_from_file_location("motriz_mesh_audit",SOURCE)
mesh_audit=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(mesh_audit)
SHA="9b54233d2d9bea7f670a5a80db4b4c27c8368e9f07950832caf476ea811586d6";SIZE=202275320
def sha(b):return hashlib.sha256(b).hexdigest()
def triangles(stl):
    if not isinstance(stl,bytes) or len(stl)<84:raise ValueError("STL binário esperado")
    n=struct.unpack_from("<I",stl,80)[0]
    if not 1<=n<=50000 or len(stl)!=84+50*n:raise ValueError("STL incompatível com limite")
    return [tuple(tuple(struct.unpack_from("<3f",stl,84+i*50+j)) for j in (12,24,36)) for i in range(n)]
def _num(x,lo,hi):
    if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi:raise ValueError("parâmetro fora de limite")
    return format(x,".10g")
def _vector(x,normal=False):
    if not isinstance(x,(tuple,list)) or len(x)!=3:raise ValueError("vetor")
    values=[_num(y,-1e6,1e6) for y in x]
    if normal and not any(float(y) for y in values):raise ValueError("normal nula")
    return ",".join(values)
def flags(operation,value):
    if operation=="scale":return ["--scale",_num(value,.01,100),"--ensure-on-bed"]
    if operation=="rotate":
        if not isinstance(value,dict) or set(value)!={"axis","degrees"} or value["axis"] not in ("x","y","z"):raise ValueError("rotação")
        flag={"x":"--rotate-x","y":"--rotate-y","z":"--rotate"}[value["axis"]]
        return [flag,_num(value["degrees"],-360,360),"--ensure-on-bed"]
    if operation=="ground_normal":return ["--ground-face-normal",_vector(value,True)]
    if operation=="ground_point":return ["--ground-face-point",_vector(value)]
    if operation in ("ground_largest","repair","project_roundtrip","export_stl") and value is None:
        return {"ground_largest":["--ground-largest-face"],"repair":["--repair"],"project_roundtrip":[],"export_stl":[]}[operation]
    raise ValueError("operação não autorizada")
class Provider:
    def __init__(self,appimage):self.package=pathlib.Path(appimage).resolve();self.tmp=None;self.root=None
    def __enter__(self):
        if self.package.stat().st_size!=SIZE:raise ValueError("tamanho pacote")
        with self.package.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=SHA:raise ValueError("hash pacote")
        self.tmp=tempfile.TemporaryDirectory(prefix="motriz-orca-geometry-")
        try:
            self.root=pathlib.Path(self.tmp.name);self.env=dict(os.environ)
            for k,n in (("HOME","home"),("XDG_CONFIG_HOME","config"),("XDG_CACHE_HOME","cache")):
                p=self.root/n;p.mkdir();self.env[k]=str(p)
            subprocess.run([str(self.package),"--appimage-extract"],cwd=self.root,env=self.env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True,timeout=90)
            self.app=self.root/"squashfs-root"/"AppRun"
            return self
        except BaseException:self.tmp.cleanup();raise
    def __exit__(self,*_):self.tmp.cleanup()
    def _run(self,argv,work):
        r=subprocess.run([str(self.app),"--datadir",str(self.root/"config"),*map(str,argv)],cwd=work,env=self.env,capture_output=True,timeout=45)
        if len(r.stdout)>2_000_000 or len(r.stderr)>2_000_000:raise ValueError("saída excedida")
        if r.returncode:raise RuntimeError("Orca rejeitou operação (código %d)"%r.returncode)
        return r.stdout
    def operate(self,stl,operation,value=None):
        opts=flags(operation,value)
        initial=mesh_audit.audit_triangles(triangles(stl))
        with tempfile.TemporaryDirectory(prefix="op-",dir=self.root) as d:
            work=pathlib.Path(d);model=work/"synthetic-input.stl";model.write_bytes(stl);out=work/"out";out.mkdir()
            if operation=="project_roundtrip":
                self._run(["--export-3mf","object.3mf","--outputdir",out,model],work)
                project=out/"object.3mf"
                if not project.is_file() or project.stat().st_size>30_000_000:raise RuntimeError("3MF ausente/excedido")
                raw=self._run(["--inspect-mesh",project],work)
                report=json.loads(raw);report.pop("sources",None)
                # Re-export from 3MF then audit actual STL roundtrip, not metadata alone.
                checked=work/"checked";checked.mkdir()
                self._run(["--export-stl","--outputdir",checked,project],work)
                files=list(checked.rglob("*.stl"));result=project.read_bytes()
                if len(files)!=1:raise RuntimeError("exportação não singular")
                stl_output=files[0].read_bytes()
            else:
                self._run([*opts,"--export-stl","--outputdir",out,model],work)
                files=list(out.rglob("*.stl"))
                if len(files)!=1:raise RuntimeError("exportação não singular")
                stl_output=files[0].read_bytes();result=stl_output;report=None
            final=mesh_audit.audit_triangles(triangles(stl_output))
            return {"bytes":result,"diagnostico":{"operation":operation,"source_sha256":sha(stl),"output_sha256":sha(result),
                     "audited_stl_sha256":sha(stl_output),"before":initial,"after":final,"inspect":report,
                     "upstream_sha256":SHA,"validacao_fisica":False,"permitir_envio":False}}
