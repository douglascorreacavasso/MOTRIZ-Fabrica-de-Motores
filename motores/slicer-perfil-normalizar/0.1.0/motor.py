"""Original, independent profile schema mapping. No files, execution, machine commands or profile changes."""
import math,re
ALIASES={"altura_mm":("printable_height","max_print_height"),"bico_mm":("nozzle_diameter",),
 "filamento_mm":("filament_diameter",),"retracao_mm":("retraction_length","retract_length"),
 "retracao_mm_s":("retraction_speed","retract_speed"),"firmware":("gcode_flavor",)}
def scalar(value):
    if isinstance(value,list):
        if len(value)!=1:raise ValueError("perfil não monoextrusor")
        value=value[0]
    if type(value) is bool or type(value) not in (str,int,float):raise ValueError("tipo inválido")
    v=float(value)
    if not math.isfinite(v):raise ValueError("não finito")
    return v
def bounds(value):
    if isinstance(value,str):value=value.split(",")
    if not isinstance(value,list) or not 3<=len(value)<=100:raise ValueError("polígono inválido")
    points=[]
    for item in value:
        if isinstance(item,str):item=item.lower().split("x")
        if not isinstance(item,list) or len(item)!=2:raise ValueError("ponto inválido")
        points.append([scalar(t) for t in item])
    if any(abs(x)>100000 for p in points for x in p):raise ValueError("coordenada excedida")
    lo=[min(p[i] for p in points) for i in (0,1)];hi=[max(p[i] for p in points) for i in (0,1)]
    if any(hi[i]<=lo[i] for i in (0,1)):raise ValueError("envelope degenerado")
    # Envelope only, never certify a nonrectangular bed.
    return {"min_xy":lo,"max_xy":hi,"tamanho_xy":[hi[i]-lo[i] for i in (0,1)]}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict) or not isinstance(entrada.get("perfil"),dict):return {"erro":"perfil precisa ser objeto"}
    p=entrada["perfil"]
    if not p or len(p)>5000:return {"erro":"perfil vazio ou extenso"}
    values={};sources={};alerts=[]
    def put(name,keys,parse):
        seen=[k for k in keys if k in p]
        if not seen:alerts.append(name+": ausente");return
        try:
            parsed=[parse(p[k]) for k in seen]
            if any(v!=parsed[0] for v in parsed[1:]):raise ValueError("aliases divergentes")
            values[name]=parsed[0];sources[name]=seen
        except (ValueError,TypeError,OverflowError):alerts.append(name+": inválido, ambíguo ou não suportado")
    put("envelope_xy",("printable_area","bed_shape"),bounds)
    for name,keys in ALIASES.items():
        def parse(value,name=name):
            if name=="firmware":
                if not isinstance(value,str) or not re.fullmatch(r"[a-zA-Z0-9 _.-]{1,40}",value):raise ValueError()
                return value.strip().casefold()
            x=scalar(value)
            if x<0 or (name!="retracao_mm" and x==0) or x>100000:raise ValueError()
            return x
        put(name,keys,parse)
    return {"normalizado":values,"fontes":sources,"ressalvas":alerts,"completo":not alerts,
            "validacao_fisica":False,"permitir_envio":False}
