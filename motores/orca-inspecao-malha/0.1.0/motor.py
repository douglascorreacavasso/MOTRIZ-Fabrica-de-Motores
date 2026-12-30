"""Independent parser for an already produced Orca --inspect-mesh JSON.
No binary invocation in MOTRIZ; external pinned provider witness exists separately.
"""
import math
def number(v):return type(v) in (int,float) and math.isfinite(v)
def vec(v):return isinstance(v,list) and len(v)==3 and all(number(x) and abs(x)<1e9 for x in v)
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict) or not isinstance(entrada.get("resultado_orca"),dict):return {"erro":"resultado JSON Orca esperado"}
    objects=entrada["resultado_orca"].get("objects")
    if not isinstance(objects,list) or not 1<=len(objects)<=100:return {"erro":"objetos ausentes ou excedidos"}
    result=[]
    try:
        for o in objects:
            if not isinstance(o,dict):raise ValueError()
            box=o["bbox_object"];lo,hi,size=(box[x] for x in ("min","max","size"))
            if not all(vec(x) for x in (lo,hi,size)) or any(b<a or abs(b-a-c)>1e-5*max(1,abs(c)) for a,b,c in zip(lo,hi,size)):raise ValueError()
            facets=o["triangle_count"];planes=o["planes"]
            if type(facets) is not int or facets<1 or not isinstance(planes,list) or not 1<=len(planes)<=10000 or o["plane_count"]!=len(planes):raise ValueError()
            areas=[]
            for p in planes:
                area=p["area_mm2"];normal=p["normal"];center=p["center"]
                if not number(area) or not 0<area<1e18 or not vec(normal) or not vec(center):raise ValueError()
                if not math.isclose(sum(x*x for x in normal),1.,rel_tol=1e-4,abs_tol=1e-4):raise ValueError()
                areas.append(area)
            result.append({"dimensoes_objeto_mm":size,"triangulos":facets,"planos_convexos":len(planes),"maior_area_plano_mm2":max(areas),"areas_ordenadas_mm2":sorted(areas)})
    except (TypeError,KeyError,ValueError,OverflowError):return {"erro":"esquema ou geometria inválida"}
    return {"objetos":result,"validacao_fisica":False,"permitir_envio":False,"origem":"JSON declarado Orca; não autentica fornecedor por si só"}
